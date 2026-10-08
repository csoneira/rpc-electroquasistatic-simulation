from __future__ import annotations

from copy import deepcopy

import numpy as np
import pytest

from mrpc_sim.config import load_config
from mrpc_sim.mechanics_step import (
    OUTSIDE_WORLD_REGION_ID,
    plate_load_profiles,
    run_step3_mechanics,
)
from mrpc_sim.runner2d_nodal_adaptive import build_operating_point_model


def _mechanical_cfg(*, internal_mbar=1013.0, external_mbar=1013.0):
    cfg = deepcopy(load_config("configs/test_electromechanical_two_lines.json"))
    cfg["world"] = {
        "world_id": "step3_test_world",
        "margin_x_mm": 0.0,
        "margin_z_bottom_mm": 0.5,
        "margin_z_top_mm": 0.5,
        "fill_material_id": "dry_air_passive",
        "exterior_dx_mm": 1.0,
        "exterior_dz_mm": 0.1,
    }
    cfg["environment"] = {
        "gas_mixture": {
            "status": "specified",
            "basis": "volume_fraction",
            "components": [
                {"species": "C2H2F4", "fraction": 0.95},
                {"species": "i-C4H10", "fraction": 0.05},
            ],
        },
        "external_gas_mixture": {
            "status": "specified",
            "basis": "volume_fraction",
            "components": [{"species": "dry_air", "fraction": 1.0}],
        },
        "internal_pressure_mbar": internal_mbar,
        "external_pressure_mbar": external_mbar,
        "temperature_K": 293.15,
        "sealed": True,
        "relative_humidity_percent": 0.0,
        "gas_flow_rate_sccm": 0.0,
    }
    cfg["mechanics"].update(
        {
            "enabled": True,
            "backend": "beam_2d",
            "load_model": "maxwell_plus_pressure",
            "beam_theory": "timoshenko",
            "small_deflection_limit_fraction_of_gap": 0.1,
        }
    )
    return cfg


def _model(cfg):
    return build_operating_point_model(
        cfg,
        rho_ohm_cm=2.1e10,
        rate_hz_cm2=0.0,
        layout="aligned",
        shape="fishing_line",
    )


def test_step3_is_strictly_unplugged_when_disabled():
    cfg = deepcopy(load_config("configs/test_physics_fast.json"))
    model = _model(cfg)
    result = run_step3_mechanics(model, model.initial_state())

    assert not result.enabled
    assert result.reference_world is model.world
    assert result.load_map is None
    assert result.geometry_updates == ()
    assert not result.remesh_required
    assert not result.potential_transfer_required


def test_equal_fluid_pressure_cancels_away_from_solid_spacer_contacts():
    model = _model(_mechanical_cfg())
    V = np.zeros(model.N)
    _, profiles = plate_load_profiles(model, V, include_pressure=True)

    assert len(profiles) == 2
    for profile in profiles:
        active = (
            (profile.x_m >= model.detector_x_min_m)
            & (profile.x_m <= model.detector_x_max_m)
        )
        spacer_contact = np.asarray(
            [
                str(bottom).startswith("rpc_spacer_")
                or str(top).startswith("rpc_spacer_")
                for bottom, top in zip(
                    profile.bottom_medium_region_id,
                    profile.top_medium_region_id,
                )
            ],
            dtype=bool,
        )
        fluid_span = active & ~spacer_contact

        assert np.any(fluid_span)
        assert np.any(active & spacer_contact)
        assert np.all(profile.pressure_known[active])
        assert np.max(np.abs(profile.pressure_line_load_N_m[fluid_span])) < 1e-9
        assert np.max(np.abs(profile.total_line_load_N_m[fluid_span])) < 1e-9

        # A solid spacer does not inherit the gas pressure.  Contact/support
        # forces are a separate mechanical contribution, so the local fluid
        # pressure term need not cancel at spacer-contact cells.
        assert np.max(np.abs(profile.pressure_line_load_N_m[active & spacer_contact])) > 0.0


def test_overpressure_pushes_outer_plates_apart_with_expected_sign():
    model = _model(_mechanical_cfg(internal_mbar=1050.0, external_mbar=1000.0))
    V = np.zeros(model.N)
    _, profiles = plate_load_profiles(model, V, include_pressure=True)
    by_index = {profile.plate_index: profile for profile in profiles}
    center = int(np.argmin(np.abs(by_index[0].x_m - 0.010)))

    expected = 5000.0 * model.depth
    assert by_index[0].pressure_line_load_N_m[center] == pytest.approx(-expected)
    assert by_index[1].pressure_line_load_N_m[center] == pytest.approx(+expected)
    assert by_index[0].bottom_medium_region_id[center] == "__world_fill__"
    assert by_index[1].top_medium_region_id[center] == "__world_fill__"


def test_nominal_electric_field_attracts_the_two_outer_plates_inward():
    model = _model(_mechanical_cfg())
    V = model.initial_state()
    _, profiles = plate_load_profiles(model, V, include_pressure=True)
    by_index = {profile.plate_index: profile for profile in profiles}
    center = int(np.argmin(np.abs(by_index[0].x_m - 0.010)))

    # Bottom plate is pulled upward (+z) and top plate downward (-z).
    assert by_index[0].electrostatic_line_load_N_m[center] > 0.0
    assert by_index[1].electrostatic_line_load_N_m[center] < 0.0


def test_step3_returns_piecewise_geometry_updates_and_remesh_contract():
    model = _model(_mechanical_cfg())
    result = run_step3_mechanics(model, model.initial_state())

    assert result.enabled
    assert len(result.beam_responses) == 2
    assert len(result.geometry_updates) == 2
    assert result.remesh_required
    assert result.potential_transfer_required
    assert {response.plate_index for response in result.beam_responses} == {0, 1}
    assert {update.region_id for update in result.geometry_updates} == {
        "rpc_plate_0",
        "rpc_plate_1",
    }
    lower = next(update for update in result.geometry_updates if update.region_id == "rpc_plate_0")
    upper = next(update for update in result.geometry_updates if update.region_id == "rpc_plate_1")
    assert np.max(lower.displacement_z_m) > 0.0
    assert np.min(upper.displacement_z_m) < 0.0
    assert lower.preserve_thickness and upper.preserve_thickness
    assert np.isclose(lower.displacement_z_m[0], 0.0, atol=1e-18)
    assert np.isclose(lower.displacement_z_m[-1], 0.0, atol=1e-18)


def test_plate_at_world_boundary_reports_unmodelled_outside_medium():
    cfg = deepcopy(_mechanical_cfg())
    cfg["world"]["margin_z_bottom_mm"] = 0.0
    model = _model(cfg)
    _, profiles = plate_load_profiles(model, np.zeros(model.N), include_pressure=False)
    bottom = next(profile for profile in profiles if profile.plate_index == 0)
    center = int(np.argmin(np.abs(bottom.x_m - 0.010)))
    assert bottom.bottom_medium_region_id[center] == OUTSIDE_WORLD_REGION_ID
