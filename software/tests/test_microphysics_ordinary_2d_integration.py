"""Opt-in ordinary 2D transient integration; native solver remains reference."""
import numpy as np
import pytest

from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import DepositionError
from mrpc_sim.stage1_run.step_2_eqs_evolution.eqs_solver import newton_current_balanced
from test_planar_eqs_verification import planar_model, TAU_S


@pytest.mark.parametrize("initial_sign", [-1., 1.])
@pytest.mark.parametrize("gap_cells", [1, 2])
def test_opt_in_ordinary_2d_trajectory(initial_sign, gap_cells):
    native = planar_model("2D", gap_cells, active=True)
    modular = planar_model("2D", gap_cells, active=True)
    modular.enable_experimental_local_action()
    assert native._experimental_local_action is None
    a, b = native.initial_state(), modular.initial_state()
    if initial_sign < 0:
        a[native.free_idx] *= -1.
        b[modular.free_idx] *= -1.
    for hv, flux in ((1., .25), (1., 1.), (1., 0.), (.5, .5)):
        a = native.apply_operations(hv_scale=hv, flux_scale=flux, potential_V=a)
        b = modular.apply_operations(hv_scale=hv, flux_scale=flux, potential_V=b)
        for dt in (TAU_S/20, TAU_S/10, TAU_S/5):
            old_b = b.copy()
            a = native.implicit_step(a, dt)
            b = modular.implicit_step(b, dt)
            np.testing.assert_allclose(b, a, rtol=1e-10, atol=1e-7)
            np.testing.assert_array_equal(b[modular.fixed_idx], modular.fixed_V)
            np.testing.assert_allclose(modular.gap_effective_fields(b),
                native.gap_effective_fields(a), rtol=1e-9, atol=1e-4)
            # Independent native current balance at the accepted modular state.
            dep = modular.deposition_result(b)
            vf = b[modular.free_idx]
            matrix = modular.Cff/dt + modular.Gff
            rhs = modular.Cff@old_b[modular.free_idx]/dt - modular.Gfb@modular.fixed_V
            current = dep.current_A[modular.free_idx]
            residual = matrix@vf-rhs-current
            assert newton_current_balanced(matrix, vf, rhs, current, residual)
            assert abs(np.sum(dep.current_A)) <= 1e-12*np.sum(np.abs(dep.current_A))+1e-24


def test_opt_in_calls_pair_and_current_only_and_restores_native(monkeypatch):
    m = planar_model("2D", 1, active=True)
    m.enable_experimental_local_action()
    original = m._experimental_local_action.evaluate_action
    calls = []
    def record(v, *, with_jacobian=True):
        calls.append(with_jacobian)
        return original(v, with_jacobian=with_jacobian)
    monkeypatch.setattr(m._experimental_local_action, "evaluate_action", record)
    v = m.initial_state()
    def forbidden(*args, **kwargs):
        raise AssertionError("native diagnostic evaluation inside opted-in Newton")
    with monkeypatch.context() as patch:
        patch.setattr(m, "deposition_result", forbidden)
        patch.setattr(m, "source_vector", forbidden)
        m.implicit_step(v, TAU_S/10)
    assert True in calls and False in calls
    m.disable_experimental_local_action()
    assert m._experimental_local_action is None
    m.implicit_step(v, TAU_S/10)


def test_opt_in_rejects_nonlocal_backend():
    m = planar_model("2D", 1, active=True)
    m.cfg["deposition"] = {"backend": "local_gap_column_qE_gaussian_species_spread"}
    with pytest.raises(DepositionError, match="zero-spread"):
        m.enable_experimental_local_action()
    assert m._experimental_local_action is None
