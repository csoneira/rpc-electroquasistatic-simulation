from types import SimpleNamespace

import numpy as np
import pytest
from scipy.sparse import csc_matrix

from mrpc_sim.stage1_run.step_2_eqs_evolution.eqs_solver import (
    solve_stationary_eqs, transient_newton_settings,
)


@pytest.mark.parametrize("jacobian_correction, error", [
    (1e15, "did not converge"),
    (-2.0, "line search failed"),
])
def test_stationary_newton_rejects_false_convergence(jacobian_correction, error):
    model = SimpleNamespace(
        cfg={}, N=2, fixed_idx=np.array([0]), free_idx=np.array([1]),
        fixed_V=np.array([0.0]), Gff=csc_matrix([[1.0]]), Gfb=csc_matrix([[0.0]]),
        deposition_result=lambda _: SimpleNamespace(current_A=np.array([0.0, 1.0])),
        deposition_residual_jacobian=lambda _: csc_matrix([[jacobian_correction]]),
    )
    with pytest.raises(RuntimeError, match=error):
        solve_stationary_eqs(model, np.zeros(2), max_iter=1)


@pytest.mark.parametrize("key", ["temporal2d", "temporal3d"])
def test_newton_settings_precedence(key):
    cfg = {key: {"newton": {"tol_V": 2e-6, "max_iter": 7}}}
    assert transient_newton_settings({}, key, None, None) == (1e-7, 20)
    assert transient_newton_settings(cfg, key, None, None) == (2e-6, 7)
    assert transient_newton_settings(cfg, key, 3e-6, 9) == (3e-6, 9)


@pytest.mark.parametrize("source_A, correction_V, converged", [
    (-1e-8, 1e-8, True),
    (-1., 1e-8, False),
    (-1e-8, 1e-6, False),
])
def test_2d_failed_descent_requires_existing_balance_and_full_small_correction(
    monkeypatch, source_A, correction_V, converged,
):
    """Isolate acceptance control from the linear solve in a stiff row.

    The scripted correction makes every trial increase the raw norm.
    This is a control-flow regression, not a physical Newton trajectory.
    The actual sparse residual and existing balance predicate are used.
    """
    from mrpc_sim.stage1_run.step_2_eqs_evolution import spatial_model_2d_linear_solver as solver
    from mrpc_sim.stage1_run.step_2_eqs_evolution.eqs_solver import newton_current_balanced

    class Model(solver.RPC2DLinearSolverMixin):
        cfg = {}
        local_flux_Hz_cm2 = np.array([1.])
        free_idx = np.array([1])
        fixed_idx = np.array([0])
        fixed_V = np.array([9000.])
        Cff = csc_matrix([[0.]])
        Gff = csc_matrix([[1e9]])
        Gfb = csc_matrix([[-1e9]])

        def deposition_result(self, V):
            return SimpleNamespace(current_A=np.array([-source_A, source_A]))

        def deposition_residual_jacobian(self, deposition):
            return csc_matrix([[0.]])

        def source_vector(self, V):
            trials.append(V.copy())
            return self.deposition_result(V).current_A, None

    model = Model()
    initial = np.array([9000., 9000.])
    trials = []
    monkeypatch.setattr(solver, "solve_sparse_system", lambda *args, **kwargs:
        SimpleNamespace(solution=np.array([correction_V]), solve_s=0.,
            factorization_s=0., preconditioner_setup_s=0., iterations=1,
            fallback_used=False, relative_residual=0.))
    rhs = -(model.Gfb @ model.fixed_V)
    assert newton_current_balanced(model.Gff, initial[1:], rhs,
        np.array([source_A]), np.array([-source_A])) == (abs(source_A) < 1.)
    if converged:
        report = model.implicit_step_report(initial, 0.00025)
        np.testing.assert_array_equal(report.potential_V, initial)
        assert report.diagnostics["newton_converged_without_descent"]
    else:
        from mrpc_sim.backends.api import ImplicitStepFailure

        with pytest.raises(ImplicitStepFailure, match="line search failed") as caught:
            model.implicit_step_report(initial, 0.00025)
        assert caught.value.diagnostics["nonlinear_iterations"] == 1
        assert caught.value.diagnostics["nonlinear_linear_iterations"] == 1
        assert caught.value.diagnostics["nonlinear_linear_residual_measured"] is True
    assert len(trials) == 8
    for trial in trials:
        residual = model.Gff @ trial[1:] - rhs - source_A
        assert np.max(np.abs(residual)) > abs(source_A)
