"""Analytical planar limits exercised through the production EQS backends."""

from pathlib import Path

import numpy as np
import pytest
from scipy.optimize import brentq

from mrpc_sim.shared.config import load_config
from mrpc_sim.shared.phase_space import WorldRPCSpec
from mrpc_sim.shared.physics import EPS0
from mrpc_sim.stage1_run.step_2_eqs_evolution.eqs_solver import solve_stationary_eqs
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import build_model

ROOT = Path(__file__).resolve().parents[2]
GAP_M = 1e-3
GLASS_M = 2e-3
RHO_OHM_CM = 2.1e10
HV = 6000.0
INITIAL_GAS_V = HV / (1 + 2 * GLASS_M / (7 * GAP_M))
TAU_S = RHO_OHM_CM / 100 * EPS0 * (7 + 2 * GLASS_M / GAP_M)


def planar_spec(dimension, gap_cells, *, active=False):
    cfg = load_config(ROOT / "configs/shared/physical/defaults/one_gap_rpc.json")
    cfg["geometry"].update(domain_mm=6.0, domain_y_mm=6.0, spacer_width_mm=0.0)
    cfg["world"] = {
        "x_min_mm": 0.0, "x_max_mm": 6.0, "z_min_mm": 0.0, "z_max_mm": 5.0,
        "detector_origin_x_mm": 0.0, "detector_origin_z_mm": 0.0,
    }
    cfg["world3d"] = {"y_min_mm": -3.0, "y_max_mm": 3.0}
    cfg["geometry3d"] = {"spacer_geometry": "none"}
    cfg["electrical"].update(
        epsilon_r_glass=7.0, epsilon_r_gas=1.0, sigma_gas_S_m=0.0,
        plate_resistivity_ohm_cm=[RHO_OHM_CM, RHO_OHM_CM],
    )
    gap_spacing = 1.0 / gap_cells
    cfg["temporal2d"] = {"mesh": {
        "x_fine_dx_mm": 2.0, "x_medium_dx_mm": 2.0, "x_coarse_dx_mm": 2.0,
        "x_fine_halfwidth_mm": 0.5, "x_medium_halfwidth_mm": 1.0,
        "z_gap_dz_mm": gap_spacing, "z_glass_dz_mm": 1.0,
    }}
    cfg["temporal3d"] = {"mesh": {
        "dx_mm": 2.0, "dy_mm": 2.0, "dz_gap_mm": gap_spacing,
        "dz_solid_mm": 1.0, "refine_local_features": False,
    }}
    cfg["rate_loading"] = {
        "deposited_charge_model": "tabulated_absolute_field" if active else "zero",
        "tabulated_absolute_field": {"E_abs_V_m": [0.0, 6e6], "q_pC": [0.0, 30.0]},
    }
    return WorldRPCSpec(
        cfg, "planar_benchmark", "Planar benchmark", RHO_OHM_CM,
        1000.0 if active else 0.0, "aligned", "disk", dimension,
    )


def planar_model(dimension, gap_cells, *, active=False):
    return build_model(planar_spec(dimension, gap_cells, active=active))


@pytest.mark.parametrize("dimension", ["2D", "3D"])
@pytest.mark.parametrize("gap_cells", [1, 2, 5])
def test_passive_planar_step_matches_series_rc_and_converges(dimension, gap_cells):
    model = planar_model(dimension, gap_cells)
    model.apply_operations(hv_scale=0.0, flux_scale=0.0)
    state = model.initial_state()
    state = model.apply_operations(hv_scale=1.0, flux_scale=0.0, potential_V=state)
    np.testing.assert_allclose(model.gap_effective_fields(state) * GAP_M,
                               INITIAL_GAS_V, rtol=2e-11)
    assert np.count_nonzero((model.z >= 2e-3 - 1e-12) & (model.z <= 3e-3 + 1e-12)) == gap_cells + 1
    errors = []
    for steps_per_tau in (10, 20, 40):
        voltage = state.copy()
        dt = TAU_S / steps_per_tau
        max_error = 0.0
        for step in range(1, 5 * steps_per_tau + 1):
            voltage = model.implicit_step(voltage, dt)
            gas_voltage = model.gap_effective_fields(voltage) * GAP_M
            backward_euler = HV + (INITIAL_GAS_V - HV) * (1 + dt / TAU_S) ** -step
            exact = HV + (INITIAL_GAS_V - HV) * np.exp(-step * dt / TAU_S)
            np.testing.assert_allclose(gas_voltage, backward_euler, rtol=2e-10)
            max_error = max(max_error, np.max(np.abs(gas_voltage - exact)))
        assert np.max(np.abs(gas_voltage - HV)) < 20.0
        errors.append(max_error)
    assert 1.9 < errors[0] / errors[1] < 2.1
    assert 1.9 < errors[1] / errors[2] < 2.1


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_active_planar_stationary_field_matches_scalar_voltage_sag(dimension):
    # A single gas interval keeps the conductive graph anchored via the
    # deposition Jacobian. Use the capacitive initial state as the seed.
    model = planar_model(dimension, 1, active=True)
    model.apply_operations(hv_scale=1.0, flux_scale=1.0)
    result = solve_stationary_eqs(model, model.initial_state())
    resistance_area = 2 * GLASS_M * RHO_OHM_CM / 100
    flux_m2 = 1000.0 * 1e4
    expected = brentq(
        lambda gas_v: gas_v + resistance_area * flux_m2 * (30e-12 * gas_v / HV) - HV,
        0.0, HV,
    )
    np.testing.assert_allclose(
        model.gap_effective_fields(result.potential_V) * GAP_M, expected, rtol=1e-10,
    )


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_split_field_metrics_preserve_native_spatial_shape(dimension):
    """The same physical state has identical public metric shapes and values."""
    from mrpc_analysis.shared.metrics import field_state_metrics
    from mrpc_analysis.shared.comparisons import compare_gap_fields
    from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitVoltageState

    model = planar_model(dimension, 1, active=True)
    model.apply_operations(hv_scale=1.0, flux_scale=1.0)
    voltage = model.initial_state()
    ordinary = field_state_metrics(model, voltage)
    state = SplitVoltageState.from_reference(voltage)
    split = field_state_metrics(model, state)
    shape = ((model.n_gaps, model.ny, model.nx) if dimension == "3D"
             else (model.n_gaps, model.nx))
    assert ordinary["effective_E_kVcm"].shape == split["effective_E_kVcm"].shape == shape
    assert ordinary["active"].shape == split["active"].shape == shape
    np.testing.assert_array_equal(ordinary["active"], split["active"])
    for key in ("effective_E_kVcm", "mean_E_kVcm", "median_E_kVcm",
                "std_E_kVcm", "min_E_kVcm", "max_E_kVcm", "mean_abs_loading_j_nAcm2"):
        np.testing.assert_allclose(split[key], ordinary[key], rtol=1e-12, atol=1e-10)
    comparison = compare_gap_fields(model, voltage, model, state)
    assert comparison.delta_E_kVcm.shape == shape
    assert comparison.max_abs_delta_E_kVcm <= 1e-10
    model.cfg.setdefault(f"temporal{dimension.lower()}", {}).setdefault("newton", {})[
        "potential_representation"] = "split"
    with pytest.raises(ValueError, match="authoritative SplitVoltageState"):
        field_state_metrics(model, voltage)
    np.testing.assert_allclose(field_state_metrics(model, state)["effective_E_kVcm"],
                               ordinary["effective_E_kVcm"], rtol=1e-12, atol=1e-10)
