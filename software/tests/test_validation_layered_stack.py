from __future__ import annotations

import numpy as np

from mrpc_sim.stage1_run.step_2_eqs_evolution.spatial_model_2d import REGION_GAS, REGION_GLASS
from mrpc_sim.stage1_run.step_2_eqs_evolution.validation_layered_stack import (
    LayeredGlassRPC2DSpatialModel,
    layered_stack_z_nodes_m,
    stack_resistance_area_ohm_cm2,
)


def _cfg():
    return {
        "geometry": {
            "n_gaps": 2,
            "gap_mm": 0.25,
            "glass_thickness_mm": 0.2,
            "domain_mm": 10.0,
            "spacer_width_mm": 0.1,
            "aligned_offset_mm": 1000.0,
            "stagger_offsets_mm": [1000.0, 1000.0],
        },
        "electrical": {
            "epsilon_r_glass": 7.0,
            "epsilon_r_gas": 1.0,
            "epsilon_r_spacer": 3.0,
            "sigma_gas_S_m": 0.0,
            "sigma_spacer_S_m": 0.0,
            "voltage_per_gap_V": 2500.0,
        },
        "temporal2d": {"fishing_line_diameter_mm": 0.25},
        "rate_loading": {"deposited_charge_model": "zero"},
        "avalanche": {},
    }


def test_layered_stack_nodes_and_resistance_area():
    thickness = [0.2, 0.3, 0.4]
    z = layered_stack_z_nodes_m(thickness, 0.25)
    np.testing.assert_allclose(
        z * 1e3,
        [0.0, 0.2, 0.45, 0.75, 1.0, 1.4],
        rtol=0.0,
        atol=1e-12,
    )
    ra = stack_resistance_area_ohm_cm2(
        thickness,
        [1.0e10, 2.0e10, 4.0e10],
    )
    expected = 1.0e10 * 0.02 + 2.0e10 * 0.03 + 4.0e10 * 0.04
    np.testing.assert_allclose(ra, expected, rtol=1e-14, atol=0.0)


def test_layered_stack_maps_plate_specific_conductivity_and_interfaces():
    cfg = _cfg()
    thickness = np.array([0.2, 0.3, 0.4])
    rho_cm = np.array([1.0e10, 2.0e10, 4.0e10])
    z = layered_stack_z_nodes_m(thickness, cfg["geometry"]["gap_mm"])
    model = LayeredGlassRPC2DSpatialModel(
        np.array([0.0, 0.01]),
        z,
        layout="aligned",
        spacer_shape="disk",
        plate_thicknesses_mm=thickness,
        plate_rho_ohm_cm=rho_cm,
        flux_Hz_cm2=0.0,
        cfg=cfg,
    )

    expected_regions = [REGION_GLASS, REGION_GAS, REGION_GLASS, REGION_GAS, REGION_GLASS]
    assert model.region_elem[:, 0].tolist() == expected_regions
    assert model.glass_plate_index_elem[:, 0].tolist() == [0, -1, 1, -1, 2]
    assert not model.blocked_columns.any()

    glass_rows = np.where(model.region_elem[:, 0] == REGION_GLASS)[0]
    sigma = model.sigma_elem[glass_rows, 0]
    expected_sigma = 1.0 / (rho_cm / 100.0)
    np.testing.assert_allclose(sigma, expected_sigma, rtol=1e-14, atol=0.0)

    np.testing.assert_allclose(
        model.z[model.lower_interface_rows] * 1e3,
        [0.2, 0.75],
        rtol=0.0,
        atol=1e-12,
    )
    np.testing.assert_allclose(
        model.z[model.upper_interface_rows] * 1e3,
        [0.45, 1.0],
        rtol=0.0,
        atol=1e-12,
    )

    V = model.initial_state()
    assert np.isfinite(V).all()
    assert V.shape == (model.N,)
