"""Opt-in ordinary stationary coupling on actual native detector geometry."""
import numpy as np
import pytest

from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import DepositionError
from mrpc_sim.stage1_run.step_1_deposition.step_05_mandatory_local_eqs_output import LocalEQSOutputBinding
from mrpc_sim.stage1_run.step_2_eqs_evolution.eqs_solver import (
    solve_stationary_eqs, newton_current_balanced, StationarySolveError,
)
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import build_model
from test_planar_eqs_verification import planar_model, planar_spec, RHO_OHM_CM


@pytest.mark.parametrize("dimension", ["2D", "3D"])
@pytest.mark.parametrize("flux", [0., .5, 1.])
def test_ordinary_stationary_modular_equivalence(dimension, flux):
    m = planar_model(dimension, 1, active=True)
    m.apply_operations(hv_scale=1., flux_scale=flux)
    seed = m.initial_state()
    a = solve_stationary_eqs(m, seed)
    b = solve_stationary_eqs(m, seed, experimental_local_action=True)
    np.testing.assert_allclose(b.potential_V, a.potential_V, rtol=1e-10, atol=1e-7)
    np.testing.assert_array_equal(b.potential_V[m.fixed_idx], m.fixed_V)
    np.testing.assert_allclose(m.gap_effective_fields(b.potential_V),
                               m.gap_effective_fields(a.potential_V), rtol=1e-9, atol=1e-4)
    dep = m.deposition_result(b.potential_V)
    vf = b.potential_V[m.free_idx]
    rhs = -(m.Gfb @ m.fixed_V)
    current = dep.current_A[m.free_idx]
    residual = m.Gff @ vf - rhs - current
    assert newton_current_balanced(m.Gff, vf, rhs, current, residual)
    assert abs(np.sum(dep.current_A)) <= 1e-12*np.sum(np.abs(dep.current_A))+1e-24


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_ordinary_stationary_routing_and_structural_kernels(dimension, monkeypatch):
    m = planar_model(dimension, 1, active=True)
    seed = m.initial_state()
    calls, polarities = [], []
    original = LocalEQSOutputBinding.evaluate_action
    native = m.deposition_result

    def action(binding, state, *, with_jacobian=True):
        calls.append(with_jacobian)
        return original(binding, state, with_jacobian=with_jacobian)

    def structure(state, *, structural_polarity=None):
        assert structural_polarity in (-1, 1)
        polarities.append(structural_polarity)
        return native(state, structural_polarity=structural_polarity)

    def forbidden(*args, **kwargs):
        raise AssertionError("native numerical Jacobian used by opted-in solver")

    monkeypatch.setattr(LocalEQSOutputBinding, "evaluate_action", action)
    monkeypatch.setattr(m, "deposition_result", structure)
    monkeypatch.setattr(m, "deposition_residual_jacobian", forbidden)
    solve_stationary_eqs(m, seed, experimental_local_action=True)
    assert polarities == [-1, 1]
    assert True in calls and False in calls


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_ordinary_stationary_modular_rejects_flat_branch(dimension):
    spec = planar_spec(dimension, 1, active=True)
    spec.cfg["geometry"].update(n_gaps=2, stagger_offsets_mm=[0., 0.])
    spec.cfg["world"]["z_max_mm"] = 8.
    spec.cfg["electrical"]["plate_resistivity_ohm_cm"] = [RHO_OHM_CM]*3
    spec.cfg["rate_loading"]["tabulated_absolute_field"] = {
        "E_abs_V_m": [0., 4.8e6, 6e6], "q_pC": [0., 0., 30.],
    }
    m = build_model(spec)
    seed = m.initial_state()
    for enabled in (False, True):
        with pytest.raises(StationarySolveError, match="locally unanchored"):
            solve_stationary_eqs(m, seed, experimental_local_action=enabled)


def test_ordinary_stationary_rejects_nonlocal_and_invalid_flag():
    m = planar_model("2D", 1, active=True)
    with pytest.raises(ValueError, match="must be boolean"):
        solve_stationary_eqs(m, experimental_local_action=1)
    m.cfg["deposition"] = {"backend": "local_gap_column_qE_gaussian_species_spread"}
    with pytest.raises(DepositionError, match="zero-spread"):
        solve_stationary_eqs(m, experimental_local_action=True)
