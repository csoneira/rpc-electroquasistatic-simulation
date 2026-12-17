"""Actual split EQS trajectories with optional modular local deposition."""
import numpy as np
import pytest

from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import DepositionError
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import (
    SplitEQSSolver, SplitVoltageState,
)
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import build_model
from mrpc_sim.stage1_run.step_2_eqs_evolution.eqs_solver import StationarySolveError
from test_planar_eqs_verification import planar_model, planar_spec, TAU_S, RHO_OHM_CM


def compare_result(native, modular):
    np.testing.assert_array_equal(modular.state.reference_V, native.state.reference_V)
    np.testing.assert_allclose(modular.state.correction_V, native.state.correction_V,
                               rtol=1e-9, atol=1e-8)
    for name in ("conductive_current_A", "displacement_current_A",
                 "deposition_current_A", "reaction_A"):
        np.testing.assert_allclose(getattr(modular, name), getattr(native, name),
                                   rtol=1e-8, atol=1e-15)
    assert native.max_normalized_current_error <= 1.
    assert modular.max_normalized_current_error <= 1.
    I = modular.deposition_current_A
    assert abs(np.sum(I)) <= 1e-12*np.sum(np.abs(I))+1e-24


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_split_modular_transient_and_stationary(dimension):
    a, b = (planar_model(dimension, 1, active=True) for _ in range(2))
    native = SplitEQSSolver(a)
    modular = SplitEQSSolver(b, experimental_local_action=True)
    sa = SplitVoltageState.from_reference(a.initial_state())
    sb = SplitVoltageState.from_reference(b.initial_state())
    for flux in (.25, 1., 0., .5):
        a.apply_operations(hv_scale=1., flux_scale=flux)
        b.apply_operations(hv_scale=1., flux_scale=flux)
        for dt in (TAU_S/20, TAU_S/10):
            ra, rb = native.step(sa, dt), modular.step(sb, dt)
            compare_result(ra, rb)
            sa, sb = ra.state, rb.state
            np.testing.assert_array_equal(sb.reference_V[b.fixed_idx], b.fixed_V)
            assert not np.any(sb.correction_V[b.fixed_idx])
            np.testing.assert_allclose(modular.fields(sb), native.fields(sa),
                                       rtol=1e-9, atol=1e-4)
    compare_result(native.solve_stationary(sa), modular.solve_stationary(sb))
    b.apply_operations(hv_scale=.5, flux_scale=.5)
    with pytest.raises(ValueError, match="unchanged prescribed voltages"):
        modular.step(sb, TAU_S/10)


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_split_modular_routing_retains_structural_kernels(dimension, monkeypatch):
    model = planar_model(dimension, 1, active=True)
    solver = SplitEQSSolver(model, experimental_local_action=True)
    seed = SplitVoltageState.from_reference(model.initial_state())
    calls, polarities = [], []
    original = solver._local_action.evaluate_action
    native = solver._deposition

    def action(state, *, with_jacobian=True):
        assert isinstance(state, SplitVoltageState)
        calls.append(with_jacobian)
        return original(state, with_jacobian=with_jacobian)

    def structure(state, structural_polarity=None):
        assert structural_polarity in (-1, 1)
        polarities.append(structural_polarity)
        return native(state, structural_polarity)

    def forbidden(*args, **kwargs):
        raise AssertionError("native numerical Jacobian used by opted-in solver")

    monkeypatch.setattr(solver._local_action, "evaluate_action", action)
    monkeypatch.setattr(solver, "_deposition", structure)
    monkeypatch.setattr(model, "deposition_residual_jacobian", forbidden)
    result = solver.solve_stationary(seed)
    assert result.max_normalized_current_error <= 1.
    assert polarities == [-1, 1]
    assert True in calls and False in calls


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_split_modular_flat_branch_continuation(dimension):
    def make():
        spec = planar_spec(dimension, 1, active=True)
        spec.cfg["geometry"].update(n_gaps=2, stagger_offsets_mm=[0., 0.])
        spec.cfg["world"]["z_max_mm"] = 8.
        spec.cfg["electrical"]["plate_resistivity_ohm_cm"] = [RHO_OHM_CM]*3
        spec.cfg["rate_loading"]["tabulated_absolute_field"] = {
            "E_abs_V_m": [0., 4.8e6, 6e6], "q_pC": [0., 0., 30.],
        }
        return build_model(spec)

    results = []
    for enabled in (False, True):
        m = make()
        solver = SplitEQSSolver(m, experimental_local_action=enabled)
        seed = SplitVoltageState.from_reference(m.initial_state())
        with pytest.raises(StationarySolveError, match="locally unanchored"):
            solver.solve_stationary(seed)
        result = solver.continue_stationary(seed, dt_s=.005, max_steps=40)
        assert 0 < result.continuation_steps <= 40
        results.append(result)
    compare_result(results[0].stationary, results[1].stationary)


def test_split_opt_in_rejects_nonlocal_and_invalid_flag():
    m = planar_model("2D", 1, active=True)
    with pytest.raises(ValueError, match="must be boolean"):
        SplitEQSSolver(m, experimental_local_action=1)
    m.cfg["deposition"] = {"backend": "local_gap_column_qE_gaussian_species_spread"}
    with pytest.raises(DepositionError, match="zero-spread"):
        SplitEQSSolver(m, experimental_local_action=True)
    assert SplitEQSSolver(m)._local_action is None
