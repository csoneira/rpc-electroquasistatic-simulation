from __future__ import annotations

"""Nonlinear implicit EQS step for the 2D spatial model."""

from time import perf_counter
from functools import partial
from itertools import count
from uuid import uuid4

import numpy as np
from scipy.sparse.linalg import splu

from mrpc_sim.stage1_run.step_2_eqs_evolution.eqs_solver import (
    newton_current_balanced,
    newton_current_tolerance,
    normalized_newton_merit,
    transient_newton_settings,
    TRANSIENT_NEWTON_MAX_LINE_SEARCH_TRIALS,
    TRANSIENT_NEWTON_LINE_SEARCH_SHRINK_FACTOR,
    ordinary_step_report,
)
from mrpc_sim.stage1_run.step_2_eqs_evolution.linear_solver import (
    solve_sparse_system, verify_linear_solution, DIRECT_PERMC_SPEC,
)


from .ordinary_linear_policy import ordinary_2d_active_controls


from .capacitance_reporting import CapacitanceSolveReport
from .capacitance_policy import (
    capacitance_method, capacitance_cg_rtol, capacitance_cg_controls,
)


class RPC2DLinearSolverMixin:
    """Advance one coupled deposition/EQS superstep in x-z."""

    # The experimental action is optional for every consumer of this mixin,
    # including independent Newton contract models. Real detector instances
    # explicitly initialize and override this default when opting in.
    _experimental_local_action = None
    _experimental_delta_binding = None

    def _factorize_capacitance(self):
        """Factor the fixed capacitance block used by HV-boundary updates."""

        method = capacitance_method(self.cfg, "2D")
        self._capacitance_solver = method
        if method == "jacobi_cg":
            # Avoid building a direct factorization that the configured solver
            # will not use. The capacitance matrix is symmetric positive
            # definite after fixed-node elimination.
            self._factorized_capacitance = None
            return
        self._factorized_capacitance = splu(self.Cff, permc_spec=DIRECT_PERMC_SPEC)

    def _solve_capacitance(self, rhs):
        """Return the solution and diagnostics of this capacitance solve."""

        rtol = capacitance_cg_rtol(self.cfg, "2D")
        if self._capacitance_solver == "jacobi_cg":
            if self._factorized_capacitance is not None:
                solve_started = perf_counter()
                result = self._factorized_capacitance.solve(rhs)
                relative, backward = verify_linear_solution(self.Cff, rhs, result, rtol=rtol, context="cached 2D capacitance fallback")
                diagnostics = {
                    "capacitance_relative_residual": relative,
                    "capacitance_backward_error_inf": backward,
                    "capacitance_solver": "direct_fallback_cached",
                    "capacitance_used_solver": "direct_fallback_cached",
                    "capacitance_direct_fallback": True,
                    "capacitance_solve_s": perf_counter() - solve_started,
                }
                return CapacitanceSolveReport(result, diagnostics)
            report = solve_sparse_system(
                self.Cff,
                rhs,
                **capacitance_cg_controls(self.cfg, "2D"),
            )
            diagnostics = {
                "capacitance_solver": "jacobi_cg",
                "capacitance_used_solver": report.used_method,
                "capacitance_backward_error_inf": report.backward_error_inf,
                "capacitance_cg_iterations": report.iterations,
                "capacitance_direct_fallback": report.fallback_used,
                "capacitance_factorization_s": report.factorization_s,
                "capacitance_solve_s": report.solve_s,
                "capacitance_relative_residual": report.relative_residual,
            }
            if report.fallback_used:
                self._factorized_capacitance = report.direct_factorization
            return CapacitanceSolveReport(report.solution, diagnostics)

        solve_started = perf_counter()
        result = self._factorized_capacitance.solve(rhs)
        relative, backward = verify_linear_solution(self.Cff, rhs, result, context="2D capacitance")
        diagnostics = {
            "capacitance_relative_residual": relative,
            "capacitance_backward_error_inf": backward,
            "capacitance_solver": "direct",
            "capacitance_used_solver": "direct",
            "capacitance_solve_s": perf_counter() - solve_started,
            "capacitance_direct_fallback": False,
        }
        return CapacitanceSolveReport(result, diagnostics)

    def implicit_step(self, Vold, dt, tol=None, max_iter=None, *, deposition_time_s=None):
        """Return voltage; explicit end time required for the delta mode opt-in."""
        if deposition_time_s is None:
            return self._implicit_step(Vold, dt, tol, max_iter, {})
        return self._implicit_step(Vold, dt, tol, max_iter, {},
                                   deposition_time_s=deposition_time_s)

    def implicit_step_report(self, potential_V, dt, tol=None, max_iter=None, *,
                             deposition_time_s=None):
        advance = self._implicit_step
        if deposition_time_s is not None:
            advance = partial(advance, deposition_time_s=deposition_time_s)
        return ordinary_step_report(advance, potential_V, dt, tol, max_iter)

    def _implicit_step(self, Vold, dt, tol, max_iter, diagnostics, *, deposition_time_s=None):
        tol, max_iter = transient_newton_settings(self.cfg, "temporal2d", tol, max_iter)
        delta_binding = self._experimental_delta_binding
        if delta_binding is not None:
            if self._experimental_local_action is not None:
                raise ValueError("choose either local action or delta execution mode")
            if (deposition_time_s is None or isinstance(deposition_time_s,(bool,np.bool_))
                    or not np.isscalar(deposition_time_s)):
                raise ValueError("delta execution requires explicit deposition_time_s")
            deposition_time_s = float(deposition_time_s)
            if not np.isfinite(deposition_time_s) or deposition_time_s<0:
                raise ValueError("deposition_time_s must be finite and nonnegative")
            mode, delta_execution = delta_binding
            # Validate the selected geometry/operation even on a passive step,
            # without evaluating deposition or constructing trial snapshots.
            delta_execution._check()
            delta_execution._planar._check_mapping()
            delta_execution._planar._input._checked_voltage_arrays(Vold)
            trial_prefix = uuid4().hex
            evaluation_ids = count(1)

            def evaluate_delta(voltage, *, with_jacobian):
                return delta_execution.evaluate(
                    voltage, mode=mode, time_s=deposition_time_s,
                    state_id=f"ordinary2d-{trial_prefix}-{next(evaluation_ids)}",
                    state_kind="trial", with_jacobian=with_jacobian)

        passive = not np.any(self.local_flux_Hz_cm2)
        factorization_rebuilt = passive and self._step_factorization_dt != float(dt)
        factorization_s = 0.0
        if factorization_rebuilt:
            factorization_started = perf_counter()
            dt_key = float(dt)
            matrix = (self.Cff / dt_key + self.Gff).tocsc()
            self._step_factorization = splu(
                matrix,
                permc_spec=DIRECT_PERMC_SPEC,
            )
            self._step_factorization_dt = dt_key
            factorization_s = perf_counter() - factorization_started
        diagnostics.update({
            "factorization_rebuilt": factorization_rebuilt,
            "factorization_s": factorization_s,
        })

        dt_key = float(dt)
        vf_old = Vold[self.free_idx].copy()
        V = Vold.copy()
        base = self.Cff / dt_key + self.Gff
        rhs_const = (
            self.Cff @ vf_old
        ) / dt - self.Gfb @ self.fixed_V

        # With no incident flux there is no deposited-charge source, so the
        # EQS step is exactly linear. Solving that system directly avoids a
        # needless Newton iteration and is especially important for WORLDs
        # containing highly conductive external HV routing.
        if passive:
            solve_started = perf_counter()
            solution = self._step_factorization.solve(rhs_const)
            relative, backward = verify_linear_solution(
                base, rhs_const, solution, context="2D passive implicit step",
            )
            V[self.free_idx] = solution
            diagnostics.update(linear_relative_residual=relative,
                                          linear_backward_error_inf=backward)
            diagnostics["linear_solve_s"] = perf_counter() - solve_started
            V[self.fixed_idx] = self.fixed_V
            return V

        nonlinear_solve_s = 0.0
        nonlinear_factorization_s = 0.0
        nonlinear_preconditioner_setup_s = 0.0
        nonlinear_iterations = 0
        nonlinear_linear_iterations = 0
        nonlinear_direct_fallbacks = 0
        nonlinear_residual = None
        converged_without_descent = False
        balanced_trial_pending = False
        balanced_trial_certified = False
        deposition_evaluation_s = 0.0
        jacobian_assembly_s = 0.0
        line_search_s = 0.0
        linear_controls = ordinary_2d_active_controls(self.cfg)
        action = self._experimental_local_action
        try:
            for _ in range(max_iter):
                nonlinear_iterations += 1
                vf = V[self.free_idx]
                phase_started = perf_counter()
                if delta_binding is not None:
                    local = evaluate_delta(V, with_jacobian=True)
                    I = local.current_A
                elif action is None:
                    deposition = self.deposition_result(V)
                    I = deposition.current_A
                else:
                    # Combined current/Jacobian evaluation is timed here;
                    # the separate assembly timer below only adds the base.
                    local = action.evaluate_action(V, with_jacobian=True)
                    I = local.current_A
                deposition_evaluation_s += perf_counter() - phase_started
                F = (
                    base @ vf
                    - rhs_const
                    - I[self.free_idx]
                )
                phase_started = perf_counter()
                J = (
                    base
                    + (self.deposition_residual_jacobian(deposition)
                       if action is None and delta_binding is None
                       else local.residual_jacobian_S)
                )
                jacobian_assembly_s += perf_counter() - phase_started
                solve_report = solve_sparse_system(
                    J,
                    -F,
                    **linear_controls,
                )
                delta = solve_report.solution
                nonlinear_solve_s += solve_report.solve_s
                nonlinear_factorization_s += solve_report.factorization_s
                nonlinear_preconditioner_setup_s += solve_report.preconditioner_setup_s
                nonlinear_linear_iterations += solve_report.iterations
                nonlinear_direct_fallbacks += int(solve_report.fallback_used)
                nonlinear_residual = (solve_report.relative_residual if nonlinear_residual is None
                                      else max(nonlinear_residual, solve_report.relative_residual))
                old = float(
                    np.max(np.abs(F))
                )
                # Freeze the existing balance allowance at this iterate.
                # Large cancellation-sensitive feed rows must not obscure
                # descent in the weak-current detector rows.
                row_scale = newton_current_tolerance(base, vf, rhs_const, I[self.free_idx])
                old_merit = normalized_newton_merit(F, row_scale)
                if not np.isfinite(old_merit):
                    raise RuntimeError("2D nonlinear EQS Newton merit is nonfinite")
                if balanced_trial_pending:
                    # This is a fresh solve at the provisional full trial,
                    # not a damped step-size test or reuse of the old Jacobian.
                    if (np.max(np.abs(delta), initial=0.0) <= tol
                            and newton_current_balanced(base, vf, rhs_const, I[self.free_idx], F)):
                        balanced_trial_certified = True
                        return V
                    raise RuntimeError(
                        "2D nonlinear EQS Newton line search failed: "
                        "balanced full trial failed fresh convergence certification; "
                        f"normalized_merit={old_merit:.6e}; "
                        f"undamped_update_inf_V={np.max(np.abs(delta)):.6e}"
                    )
                lam = 1.0
                balanced_full_trial = None

                phase_started = perf_counter()
                accepted = False
                for _ in range(TRANSIENT_NEWTON_MAX_LINE_SEARCH_TRIALS):
                    trial = V.copy()
                    trial[self.free_idx] = (
                        vf + lam * delta
                    )
                    trial[
                        self.fixed_idx
                    ] = self.fixed_V
                    if delta_binding is not None:
                        It = evaluate_delta(trial, with_jacobian=False).current_A
                    elif action is None:
                        It, _ = self.source_vector(trial)
                    else:
                        It = action.evaluate_action(trial, with_jacobian=False).current_A
                    ft = trial[self.free_idx]
                    Ft = (
                        base @ ft
                        - rhs_const
                        - It[self.free_idx]
                    )
                    trial_merit = normalized_newton_merit(Ft, row_scale)
                    if (lam == 1.0 and old_merit <= 1.0 and trial_merit <= 1.0
                            and not np.array_equal(trial, V)
                            and newton_current_balanced(base, ft, rhs_const, It[self.free_idx], Ft)):
                        balanced_full_trial = trial
                    if np.isfinite(trial_merit) and trial_merit <= old_merit:
                        V = trial
                        accepted = True
                        break
                    lam *= TRANSIENT_NEWTON_LINE_SEARCH_SHRINK_FACTOR
                line_search_s += perf_counter() - phase_started

                # The undamped Newton correction and the existing balance
                # criterion can already certify numerical convergence even
                # when no trial reduces the fixed-scale residual norm.
                # Retain the current iterate in that case, not a rejected trial.
                converged_without_descent = (
                    not accepted and np.max(np.abs(delta)) <= tol
                    and newton_current_balanced(base, vf, rhs_const, I[self.free_idx], F)
                )
                if not accepted and not converged_without_descent:
                    if balanced_full_trial is not None and nonlinear_iterations < max_iter:
                        # Permit one provisional trial only inside the existing
                        # balance envelope. Require fresh full convergence at
                        # that trial on the next iteration or fail the advance.
                        V = balanced_full_trial
                        balanced_trial_pending = True
                        continue
                    raise RuntimeError(
                        f"2D nonlinear EQS Newton line search failed: residual_inf_A={old:.6e}; "
                        f"normalized_merit={old_merit:.6e}"
                    )
                if converged_without_descent or (
                    np.max(np.abs(lam * delta)) <= tol and newton_current_balanced(
                        base, ft, rhs_const, It[self.free_idx], Ft
                    )
                ):
                    return V
            raise RuntimeError(
                "nodal 2D Newton did not converge"
            )
        finally:
            diagnostics.update({
                "nonlinear_linear_solve_s": nonlinear_solve_s,
                "nonlinear_factorization_s": nonlinear_factorization_s,
                "nonlinear_preconditioner_setup_s": nonlinear_preconditioner_setup_s,
                "nonlinear_iterations": nonlinear_iterations,
                "nonlinear_linear_iterations": nonlinear_linear_iterations,
                "nonlinear_direct_fallbacks": nonlinear_direct_fallbacks,
                "deposition_evaluation_s": deposition_evaluation_s,
                "jacobian_assembly_s": jacobian_assembly_s,
                "line_search_s": line_search_s,
                "newton_converged_without_descent": bool(converged_without_descent),
                "newton_balanced_trial_attempted": balanced_trial_pending,
                "newton_balanced_trial_certified": balanced_trial_certified,
                "linear_solver": linear_controls["method"],
                "linear_preconditioner": linear_controls["preconditioner"],
            })
            if nonlinear_residual is not None:
                diagnostics.update(
                    nonlinear_linear_relative_residual=nonlinear_residual,
                    nonlinear_linear_residual_measured=True,
                )
