from __future__ import annotations

"""Cached sparse linear solves used by the 3D EQS evolution model."""

from collections import OrderedDict
from time import perf_counter

import numpy as np
from scipy.sparse import diags
from scipy.sparse.linalg import splu

from mrpc_sim.stage1_run.step_2_eqs_evolution.linear_solver import (
    solve_sparse_system, verify_linear_solution, DIRECT_PERMC_SPEC,
)


class _DiagonallyScaledFactor:
    """Sparse LU factorization equilibrated by the matrix diagonal."""

    def __init__(self, matrix):
        self.matrix = matrix.tocsc()
        diagonal = np.asarray(matrix.diagonal(), dtype=float)
        if not np.all(np.isfinite(diagonal)) or np.any(diagonal <= 0.0):
            raise RuntimeError("EQS matrix has a non-finite or non-positive diagonal")
        self.scale = 1.0 / np.sqrt(diagonal)
        scale_matrix = diags(self.scale, format="csc")
        equilibrated = (scale_matrix @ self.matrix @ scale_matrix).tocsc()
        self.factor = splu(equilibrated, permc_spec=DIRECT_PERMC_SPEC)

    def solve(self, rhs):
        rhs = np.asarray(rhs, dtype=float)
        return self.scale * self.factor.solve(self.scale * rhs)


from .capacitance_reporting import CapacitanceSolveReport
from .capacitance_policy import (
    capacitance_method, capacitance_cg_rtol, capacitance_cg_controls,
)


class RPC3DLinearSolverMixin:
    """Own capacitance solves and cached implicit-step matrix factorizations."""

    def _capacitance_solve(self, rhs):
        """Return the solution and diagnostics of this capacitance solve."""
        solver = capacitance_method(self.cfg, "3D")
        rtol = capacitance_cg_rtol(self.cfg, "3D")
        if solver == "jacobi_cg" and self._factorized_capacitance is not None:
            started = perf_counter()
            solution = self._factorized_capacitance.solve(rhs)
            solve_elapsed = perf_counter() - started
            relative, backward = verify_linear_solution(self.Cff, rhs, solution, rtol=rtol, context="cached 3D capacitance fallback")
            return CapacitanceSolveReport(solution, {
                "capacitance_linear_residual": relative,
                "capacitance_backward_error_inf": backward,
                "capacitance_solver": "direct_fallback_cached",
                "capacitance_used_solver": "direct_fallback_cached",
                "capacitance_cg_iterations": 0,
                "capacitance_direct_fallback": True,
                "capacitance_factorization_s": 0.0,
                "capacitance_solve_s": solve_elapsed,
            })
        if solver == "jacobi_cg":
            report = solve_sparse_system(
                self.Cff, rhs, **capacitance_cg_controls(self.cfg, "3D"),
            )
            if report.fallback_used:
                self._factorized_capacitance = report.direct_factorization
            return CapacitanceSolveReport(report.solution, {
                "capacitance_solver": "jacobi_cg",
                "capacitance_used_solver": report.used_method,
                "capacitance_backward_error_inf": report.backward_error_inf,
                "capacitance_cg_iterations": report.iterations,
                "capacitance_direct_fallback": report.fallback_used,
                "capacitance_linear_residual": report.relative_residual,
                "capacitance_factorization_s": report.factorization_s,
                "capacitance_solve_s": report.solve_s,
            })
        factorization_s = 0.0
        if self._factorized_capacitance is None:
            started = perf_counter()
            self._factorized_capacitance = _DiagonallyScaledFactor(self.Cff)
            factorization_s = perf_counter() - started
        started = perf_counter()
        solution = self._factorized_capacitance.solve(rhs)
        solve_elapsed = perf_counter() - started
        relative, backward = verify_linear_solution(self.Cff, rhs, solution, context="3D capacitance")
        return CapacitanceSolveReport(solution, {
            "capacitance_solver": "direct",
            "capacitance_used_solver": "direct",
            "capacitance_cg_iterations": 0,
            "capacitance_direct_fallback": False,
            "capacitance_linear_residual": relative,
            "capacitance_backward_error_inf": backward,
            "capacitance_cg_elapsed_s": 0.0,
            "capacitance_factorization_s": factorization_s,
            "capacitance_solve_s": solve_elapsed,
        })

    def _step_factor_for_dt(
        self, matrix, dt, cache_size, *, preconditioner_max_dt_ratio=1.0
    ):
        """Return an exact solve factor or a bounded stale GMRES preconditioner.

        A stale factor is only used as a preconditioner for GMRES operating on
        the current matrix. It never replaces the current matrix or its
        residual, so a converged solve still targets the exact current system.
        Passive direct solves leave the ratio at one and therefore stay exact.
        """
        key = float(dt)
        ratio_limit = float(preconditioner_max_dt_ratio)
        if not np.isfinite(ratio_limit) or ratio_limit < 1.0:
            raise ValueError("preconditioner_max_dt_ratio must be finite and at least 1")
        factor = self._step_factorizations.pop(key, None)
        if factor is not None:
            self._step_factorizations[key] = factor
            self._step_factorization_dt = key
            self._step_factorization = factor
            return factor, 0.0, False, key

        reusable = [
            cached_dt for cached_dt in self._step_factorizations
            if max(key / cached_dt, cached_dt / key) <= ratio_limit
        ]
        if reusable:
            cached_dt = min(
                reusable,
                key=lambda value: abs(np.log(key / value)),
            )
            factor = self._step_factorizations.pop(cached_dt)
            self._step_factorizations[cached_dt] = factor
            self._step_factorization_dt = cached_dt
            self._step_factorization = factor
            return factor, 0.0, False, cached_dt

        started = perf_counter()
        factor = _DiagonallyScaledFactor(matrix)
        elapsed = perf_counter() - started
        self._step_factorizations[key] = factor
        while len(self._step_factorizations) > cache_size:
            self._step_factorizations.popitem(last=False)
        self._step_factorization_dt = key
        self._step_factorization = factor
        return factor, elapsed, True, key
