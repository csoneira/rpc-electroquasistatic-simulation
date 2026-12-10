from __future__ import annotations

"""Nonlinear implicit EQS step for the 2D spatial model."""

from time import perf_counter

import numpy as np
from scipy.sparse.linalg import splu

from mrpc_sim.stage1_run.step_2_eqs_evolution.eqs_solver import (
    newton_current_balanced,
    transient_newton_settings,
    TRANSIENT_NEWTON_MAX_LINE_SEARCH_TRIALS,
    TRANSIENT_NEWTON_LINE_SEARCH_SHRINK_FACTOR,
    ordinary_step_report,
)
from mrpc_sim.stage1_run.step_2_eqs_evolution.linear_solver import (
    solve_sparse_system, verify_linear_solution,
)


class RPC2DLinearSolverMixin:
    """Advance one coupled deposition/EQS superstep in x-z."""

    def _factorize_capacitance(self):
        """Factor the fixed capacitance block used by HV-boundary updates."""

        newton_cfg = self.cfg.get("temporal2d", {}).get("newton", {})
        method = str(newton_cfg.get("capacitance_solver", "direct")).lower()
        if method not in {"direct", "jacobi_cg"}:
            raise ValueError(
                "temporal2d.newton.capacitance_solver must be 'direct' or 'jacobi_cg'"
            )
        self._capacitance_solver = method
        self._last_capacitance_solver_timing = {}
        if method == "jacobi_cg":
            # Avoid building a direct factorization that the configured solver
            # will not use. The capacitance matrix is symmetric positive
            # definite after fixed-node elimination.
            self._factorized_capacitance = None
            return
        self._factorized_capacitance = splu(self.Cff, permc_spec="MMD_AT_PLUS_A")

    def _solve_capacitance(self, rhs):
        """Solve the fixed capacitance system and retain solver telemetry."""

        cfg = self.cfg.get("temporal2d", {}).get("newton", {})
        rtol = float(cfg.get("capacitance_cg_rtol", 1e-10))
        if self._capacitance_solver == "jacobi_cg":
            if self._factorized_capacitance is not None:
                solve_started = perf_counter()
                result = self._factorized_capacitance.solve(rhs)
                relative, backward = verify_linear_solution(self.Cff, rhs, result, rtol=rtol, context="cached 2D capacitance fallback")
                self._last_capacitance_solver_timing = {
                    "capacitance_relative_residual": relative,
                    "capacitance_backward_error_inf": backward,
                    "capacitance_solver": "direct_fallback_cached",
                    "capacitance_direct_fallback": True,
                    "capacitance_solve_s": perf_counter() - solve_started,
                }
                return result
            report = solve_sparse_system(
                self.Cff,
                rhs,
                method="cg",
                preconditioner="jacobi",
                rtol=rtol,
                maxiter=int(cfg.get("capacitance_cg_maxiter", 2000)),
                assume_spd=True,
                fallback_to_direct=True,
            )
            self._last_capacitance_solver_timing = {
                "capacitance_solver": "jacobi_cg",
                "capacitance_cg_iterations": report.iterations,
                "capacitance_direct_fallback": report.fallback_used,
                "capacitance_factorization_s": report.factorization_s,
                "capacitance_solve_s": report.solve_s,
                "capacitance_relative_residual": report.relative_residual,
            }
            if report.fallback_used:
                self._factorized_capacitance = report.direct_factorization
            return report.solution

        solve_started = perf_counter()
        result = self._factorized_capacitance.solve(rhs)
        relative, backward = verify_linear_solution(self.Cff, rhs, result, context="2D capacitance")
        self._last_capacitance_solver_timing = {
            "capacitance_relative_residual": relative,
            "capacitance_backward_error_inf": backward,
            "capacitance_solver": "direct",
            "capacitance_solve_s": perf_counter() - solve_started,
            "capacitance_direct_fallback": False,
        }
        return result

    def implicit_step(self, Vold, dt, tol=None, max_iter=None):
        """Return the voltage only (legacy array-returning API)."""
        return self._implicit_step(Vold, dt, tol, max_iter, {})

    def implicit_step_report(self, potential_V, dt, tol=None, max_iter=None):
        return ordinary_step_report(self._implicit_step, potential_V, dt, tol, max_iter)

    def _implicit_step(self, Vold, dt, tol, max_iter, diagnostics):
        tol, max_iter = transient_newton_settings(self.cfg, "temporal2d", tol, max_iter)
        passive = not np.any(self.local_flux_Hz_cm2)
        factorization_rebuilt = passive and self._step_factorization_dt != float(dt)
        factorization_s = 0.0
        if factorization_rebuilt:
            factorization_started = perf_counter()
            dt_key = float(dt)
            matrix = (self.Cff / dt_key + self.Gff).tocsc()
            self._step_factorization = splu(
                matrix,
                permc_spec="MMD_AT_PLUS_A",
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
        deposition_evaluation_s = 0.0
        jacobian_assembly_s = 0.0
        line_search_s = 0.0
        solver_cfg = (
            self.cfg.get("temporal2d", {}).get("newton", {})
            if isinstance(self.cfg, dict)
            else {}
        )
        linear_method = str(solver_cfg.get("linear_solver", "direct")).lower()
        linear_preconditioner = str(
            solver_cfg.get("linear_preconditioner", "jacobi")
        ).lower()
        linear_rtol = float(solver_cfg.get("linear_rtol", 1e-8))
        linear_maxiter = solver_cfg.get("linear_maxiter")
        if linear_maxiter is not None:
            linear_maxiter = int(linear_maxiter)
        linear_restart = int(solver_cfg.get("linear_restart", 40))
        try:
            for _ in range(max_iter):
                nonlinear_iterations += 1
                vf = V[self.free_idx]
                phase_started = perf_counter()
                deposition = self.deposition_result(V)
                deposition_evaluation_s += perf_counter() - phase_started
                I = deposition.current_A
                F = (
                    base @ vf
                    - rhs_const
                    - I[self.free_idx]
                )
                phase_started = perf_counter()
                J = (
                    base
                    + self.deposition_residual_jacobian(deposition)
                )
                jacobian_assembly_s += perf_counter() - phase_started
                solve_report = solve_sparse_system(
                    J,
                    -F,
                    method=linear_method,
                    preconditioner=linear_preconditioner,
                    rtol=linear_rtol,
                    maxiter=linear_maxiter,
                    restart=linear_restart,
                    # Deposition Jacobians may be nonsymmetric or indefinite.
                    assume_spd=False,
                    fallback_to_direct=True,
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
                lam = 1.0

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
                    It, _ = self.source_vector(
                        trial
                    )
                    ft = trial[self.free_idx]
                    Ft = (
                        base @ ft
                        - rhs_const
                        - It[self.free_idx]
                    )
                    if np.max(np.abs(Ft)) <= old:
                        V = trial
                        accepted = True
                        break
                    lam *= TRANSIENT_NEWTON_LINE_SEARCH_SHRINK_FACTOR
                line_search_s += perf_counter() - phase_started

                # The undamped Newton correction and the existing balance
                # criterion can already certify numerical convergence even
                # when no trial reduces the raw, cancellation-sensitive norm.
                # Retain the current iterate in that case, not a rejected trial.
                converged_without_descent = (
                    not accepted and np.max(np.abs(delta)) <= tol
                    and newton_current_balanced(base, vf, rhs_const, I[self.free_idx], F)
                )
                if not accepted and not converged_without_descent:
                    raise RuntimeError(f"2D nonlinear EQS Newton line search failed: residual_inf_A={old:.6e}")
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
                "newton_converged_without_descent": converged_without_descent,
                "linear_solver": linear_method,
                "linear_preconditioner": linear_preconditioner,
            })
            if nonlinear_residual is not None:
                diagnostics.update(
                    nonlinear_linear_relative_residual=nonlinear_residual,
                    nonlinear_linear_residual_measured=True,
                )
