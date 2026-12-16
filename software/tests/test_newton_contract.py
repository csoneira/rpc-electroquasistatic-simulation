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
        # The full scripted trial violates balance; no provisional trial
        # may be attempted, even if the current iterate is balanced.
        assert caught.value.diagnostics["nonlinear_iterations"] == 1
        assert caught.value.diagnostics["nonlinear_linear_iterations"] == 1
        assert caught.value.diagnostics["newton_balanced_trial_attempted"] is False
        assert caught.value.diagnostics["newton_balanced_trial_certified"] is False
        assert caught.value.diagnostics["nonlinear_linear_residual_measured"] is True
    assert len(trials) == 8
    for trial in trials:
        residual = model.Gff @ trial[1:] - rhs - source_A
        assert np.max(np.abs(residual)) > abs(source_A)


def test_2d_line_search_resolves_weak_row_despite_stiff_row_roundoff(monkeypatch):
    """Scripted linear corrections isolate the merit, not physical accuracy."""
    from mrpc_sim.stage1_run.step_2_eqs_evolution import spatial_model_2d_linear_solver as solver
    from mrpc_sim.stage1_run.step_2_eqs_evolution.eqs_solver import (
        newton_current_balanced, newton_current_tolerance, normalized_newton_merit,
    )

    class Model(solver.RPC2DLinearSolverMixin):
        cfg = {}
        local_flux_Hz_cm2 = np.array([1.])
        free_idx = np.array([1, 2])
        fixed_idx = np.array([0])
        fixed_V = np.array([9000.])
        Cff = csc_matrix((2, 2))
        Gff = csc_matrix(np.diag([1e9, 1.]))
        Gfb = csc_matrix([[-1e9], [0.]])

        def deposition_result(self, V):
            return SimpleNamespace(current_A=np.array([-1e-6, 0., 1e-6]))

        def deposition_residual_jacobian(self, deposition):
            return csc_matrix((2, 2))

        def source_vector(self, V):
            trials.append(V.copy())
            return self.deposition_result(V).current_A, None

    model = Model()
    initial = np.array([9000., 9000., 0.])
    trials = []
    corrections = iter([np.array([np.spacing(9000.), 1e-6]), np.zeros(2)])
    monkeypatch.setattr(solver, "solve_sparse_system", lambda *args, **kwargs:
        SimpleNamespace(solution=next(corrections), solve_s=0.,
            factorization_s=0., preconditioner_setup_s=0., iterations=1,
            fallback_used=False, relative_residual=0.))
    rhs = -(model.Gfb @ model.fixed_V)
    current = model.deposition_result(initial).current_A[model.free_idx]
    F = model.Gff @ initial[1:] - rhs - current
    report = model.implicit_step_report(initial, 0.001)
    assert len(trials) == 2
    Ft = model.Gff @ trials[0][1:] - rhs - current
    scale = newton_current_tolerance(model.Gff, initial[1:], rhs, current)
    assert np.max(np.abs(Ft)) > np.max(np.abs(F))
    assert normalized_newton_merit(Ft, scale) < normalized_newton_merit(F, scale)
    assert not newton_current_balanced(model.Gff, initial[1:], rhs, current, F)
    assert newton_current_balanced(model.Gff, report.potential_V[1:], rhs, current, Ft)
    assert report.potential_V[2] == 1e-6
    assert report.diagnostics["nonlinear_iterations"] == 2


@pytest.mark.parametrize("residual, scale", [
    ([float("nan")], [1.]), ([1.], [float("inf")]), ([1.], [0.]),
])
def test_normalized_newton_merit_rejects_invalid_input(residual, scale):
    from mrpc_sim.stage1_run.step_2_eqs_evolution.eqs_solver import normalized_newton_merit
    assert np.isinf(normalized_newton_merit(np.array(residual), np.array(scale)))


@pytest.mark.parametrize("fresh_delta, fresh_source, max_iter, succeeds", [
    (1e-9, -1e-14, 2, True),
    (1e-6, -1e-14, 2, False),
    (1e-9, -1e-9, 2, False),
    (1e-9, -1e-14, 1, False),
])
def test_balanced_full_trial_requires_fresh_undamped_certification(
    monkeypatch, fresh_delta, fresh_source, max_iter, succeeds,
):
    """Scripted solver control test, with explicit recovery preconditions."""
    from mrpc_sim.backends.api import ImplicitStepFailure
    from mrpc_sim.stage1_run.step_2_eqs_evolution import spatial_model_2d_linear_solver as solver
    from mrpc_sim.stage1_run.step_2_eqs_evolution.eqs_solver import (
        newton_current_balanced, newton_current_tolerance, normalized_newton_merit,
    )

    class Model(solver.RPC2DLinearSolverMixin):
        cfg = {}
        local_flux_Hz_cm2 = np.array([1.])
        free_idx = np.array([1, 2])
        fixed_idx = np.array([0])
        fixed_V = np.array([9000.])
        Cff = csc_matrix((2, 2))
        Gff = csc_matrix(np.diag([1e9, 1e-8]))
        Gfb = csc_matrix([[-1e9], [0.]])

        def deposition_result(self, V):
            # Script a fresh source evaluation independently of line-search
            # evaluations to exercise the fresh-balance rejection branch.
            source = fresh_source if solves else -1e-14
            return SimpleNamespace(current_A=np.array([-source, 0., source]))

        def deposition_residual_jacobian(self, deposition):
            return csc_matrix((2, 2))

        def source_vector(self, V):
            trials.append(V.copy())
            return np.array([1e-14, 0., -1e-14]), None

    model = Model()
    initial = np.array([9000., 9000., 0.])
    first_delta = np.array([np.spacing(9000.), 1e-6])
    rhs = -(model.Gfb @ model.fixed_V)
    current = np.array([0., -1e-14])
    vf = initial[model.free_idx]
    F = model.Gff @ vf - rhs - current
    scale = newton_current_tolerance(model.Gff, vf, rhs, current)
    old_merit = normalized_newton_merit(F, scale)
    assert 0.0 < old_merit < 1.0
    assert np.max(np.abs(first_delta)) > 1e-7
    # Unlike a 1e-6 V correction on the stiff row, this scripted
    # high-contrast correction keeps all eight trials inside the envelope,
    # while every trial worsens the frozen merit. Check this explicitly.
    for k in range(8):
        ft = vf + 0.5**k * first_delta
        Ft = model.Gff @ ft - rhs - current
        assert old_merit < normalized_newton_merit(Ft, scale) <= 1.0
        assert newton_current_balanced(model.Gff, ft, rhs, current, Ft)

    solves, trials = [], []
    def solve(matrix, linear_rhs, **kwargs):
        correction = first_delta if not solves else np.array([0., fresh_delta])
        solves.append(np.asarray(linear_rhs).copy())
        return SimpleNamespace(solution=correction, solve_s=0.,
            factorization_s=0., preconditioner_setup_s=0., iterations=1,
            fallback_used=False, relative_residual=0.)

    monkeypatch.setattr(solver, "solve_sparse_system", solve)
    if succeeds:
        report = model.implicit_step_report(initial, 0.016, max_iter=max_iter)
        np.testing.assert_array_equal(report.potential_V, trials[0])
        assert report.diagnostics["newton_balanced_trial_attempted"] is True
        assert report.diagnostics["newton_balanced_trial_certified"] is True
        assert report.diagnostics["nonlinear_iterations"] == 2
    else:
        with pytest.raises(ImplicitStepFailure, match="line search failed") as caught:
            model.implicit_step_report(initial, 0.016, max_iter=max_iter)
        assert caught.value.diagnostics["newton_balanced_trial_attempted"] == (max_iter == 2)
        assert caught.value.diagnostics["newton_balanced_trial_certified"] is False
    assert len(trials) == 8
    assert len(solves) == max_iter
    np.testing.assert_array_equal(solves[0], -F)
    if max_iter == 2:
        fresh_current = np.array([0., fresh_source])
        fresh_residual = model.Gff @ trials[0][model.free_idx] - rhs - fresh_current
        np.testing.assert_array_equal(solves[1], -fresh_residual)
