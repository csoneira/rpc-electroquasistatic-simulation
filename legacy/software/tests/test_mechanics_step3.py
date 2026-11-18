from __future__ import annotations

from copy import deepcopy

import numpy as np
import pytest

from mrpc_sim.shared.config import load_config
from mrpc_sim_legacy.mechanics_step import (
    OUTSIDE_WORLD_REGION_ID,
    estimate_beam_bending,
    plate_load_profiles,
    run_mechanical_diagnostics,
    run_step3_mechanics,
)
from mrpc_sim_legacy.frontends.two_d_nodal import build_operating_point_model


def _mechanical_cfg(*, internal_mbar=1013.0, external_mbar=1013.0):
    cfg = deepcopy(load_config("software/tests/fixtures/configs/validation/electromechanical/test_electromechanical_two_lines.json"))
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


def test_mechanical_diagnostics_are_strictly_unplugged_when_disabled():
    cfg = deepcopy(load_config("software/tests/fixtures/configs/validation/physics/test_physics_fast.json"))
    model = _model(cfg)
    result = run_mechanical_diagnostics(model, model.initial_state())

    assert not result.enabled
    assert result.reference_world is model.world
    assert result.load_map is None
    assert result.plate_loads == ()
    assert not hasattr(result, "geometry_updates")
    assert not hasattr(result, "remesh_required")
    assert not hasattr(result, "potential_transfer_required")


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

        # A solid spacer does not inherit gas pressure. Contact/support forces
        # remain a separate mechanical contribution.
        assert (
            np.max(
                np.abs(
                    profile.pressure_line_load_N_m[
                        active & spacer_contact
                    ]
                )
            )
            > 0.0
        )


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


def test_in_run_diagnostics_do_not_solve_or_apply_bending():
    model = _model(_mechanical_cfg())
    world_before = model.world
    V = model.initial_state().copy()
    result = run_mechanical_diagnostics(model, V)

    assert result.enabled
    assert result.reference_world is world_before
    assert model.world is world_before
    assert len(result.plate_loads) == 2
    assert not hasattr(result, "beam_responses")
    assert not hasattr(result, "geometry_updates")

    # The old Step-3 entry point is retained as a compatibility alias, but it
    # has the same diagnostic-only contract.
    compat = run_step3_mechanics(model, V)
    assert len(compat.plate_loads) == len(result.plate_loads)
    assert not hasattr(compat, "beam_responses")


def test_beam_bending_is_explicit_post_processing_only():
    model = _model(_mechanical_cfg())
    world_before = model.world
    diagnostics = run_mechanical_diagnostics(model, model.initial_state())
    responses = estimate_beam_bending(model, diagnostics)

    assert len(responses) == 2
    assert {response.plate_index for response in responses} == {0, 1}
    lower = next(response for response in responses if response.plate_index == 0)
    upper = next(response for response in responses if response.plate_index == 1)
    assert np.max(lower.selected.deflection_m) > 0.0
    assert np.min(upper.selected.deflection_m) < 0.0
    assert np.isclose(lower.selected.deflection_m[0], 0.0, atol=1e-18)
    assert np.isclose(lower.selected.deflection_m[-1], 0.0, atol=1e-18)

    # Post-processing never feeds its estimated displacement back into WORLD.
    assert model.world is world_before


def test_plate_at_world_boundary_reports_unmodelled_outside_medium():
    cfg = deepcopy(_mechanical_cfg())
    cfg["world"]["margin_z_bottom_mm"] = 0.0
    model = _model(cfg)
    _, profiles = plate_load_profiles(model, np.zeros(model.N), include_pressure=False)
    bottom = next(profile for profile in profiles if profile.plate_index == 0)
    center = int(np.argmin(np.abs(bottom.x_m - 0.010)))
    assert bottom.bottom_medium_region_id[center] == OUTSIDE_WORLD_REGION_ID
