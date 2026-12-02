from __future__ import annotations

"""Cached sparse linear solves used by the 3D EQS evolution model."""

from collections import OrderedDict
from time import perf_counter

import numpy as np
from scipy.sparse import diags
from scipy.sparse.linalg import splu

from mrpc_sim.stage1_run.step_2_eqs_evolution.linear_solver import (
    solve_sparse_system, verify_linear_solution,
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
        self.factor = splu(equilibrated, permc_spec="MMD_AT_PLUS_A")

    def solve(self, rhs):
        rhs = np.asarray(rhs, dtype=float)
        return self.scale * self.factor.solve(self.scale * rhs)


class RPC3DLinearSolverMixin:
    """Own capacitance solves and cached implicit-step matrix factorizations."""

    def _capacitance_solve(self, rhs):
        newton_cfg = self.cfg.get("temporal3d", {}).get("newton", {})
        solver = str(newton_cfg.get("capacitance_solver", "direct")).lower()
        cg_elapsed_s = 0.0
        rtol = float(newton_cfg.get("capacitance_cg_rtol", 1e-10))
        if solver not in {"direct", "jacobi_cg"}:
            raise ValueError(
                "temporal3d.newton.capacitance_solver must be 'direct' or 'jacobi_cg'"
            )
        if solver == "jacobi_cg" and self._factorized_capacitance is not None:
            started = perf_counter()
            solution = self._factorized_capacitance.solve(rhs)
            solve_elapsed = perf_counter() - started
            relative, backward = verify_linear_solution(self.Cff, rhs, solution, rtol=rtol, context="cached 3D capacitance fallback")
            self._capacitance_factorization_s = 0.0
            self._last_capacitance_solver_timing = {
                "capacitance_linear_residual": relative,
                "capacitance_backward_error_inf": backward,
                "capacitance_solver": "direct_fallback_cached",
                "capacitance_cg_iterations": 0,
                "capacitance_direct_fallback": True,
            }
            return solution, solve_elapsed
        if solver == "jacobi_cg":
            maxiter = int(newton_cfg.get("capacitance_cg_maxiter", 2000))
            if not np.isfinite(rtol) or rtol <= 0.0:
                raise ValueError(
                    "temporal3d.newton.capacitance_cg_rtol must be finite and positive"
                )
            if maxiter <= 0:
                raise ValueError("temporal3d.newton.capacitance_cg_maxiter must be positive")
            report = solve_sparse_system(
                self.Cff,
                rhs,
                method="cg",
                preconditioner="jacobi",
                rtol=rtol,
                atol=0.0,
                maxiter=maxiter,
                assume_spd=True,
                fallback_to_direct=True,
            )
            solution = report.solution
            self._last_capacitance_solver_timing = {
                "capacitance_solver": "jacobi_cg",
                "capacitance_cg_iterations": report.iterations,
                "capacitance_direct_fallback": report.fallback_used,
                "capacitance_linear_residual": report.relative_residual,
            }
            self._capacitance_factorization_s = report.factorization_s
            if report.fallback_used:
                self._factorized_capacitance = report.direct_factorization
            return solution, report.solve_s
        else:
            self._last_capacitance_solver_timing = {
                "capacitance_solver": "direct",
                "capacitance_cg_iterations": 0,
                "capacitance_direct_fallback": False,
            }
        if self._factorized_capacitance is None:
            started = perf_counter()
            self._factorized_capacitance = _DiagonallyScaledFactor(self.Cff)
            self._capacitance_factorization_s = perf_counter() - started
        else:
            self._capacitance_factorization_s = 0.0
        started = perf_counter()
        solution = self._factorized_capacitance.solve(rhs)
        solve_elapsed = perf_counter() - started
        relative, backward = verify_linear_solution(self.Cff, rhs, solution, context="3D capacitance")
        self._last_capacitance_solver_timing.update(
            capacitance_linear_residual=relative, capacitance_backward_error_inf=backward,
        )
        self._last_capacitance_solver_timing["capacitance_direct_fallback"] = (
            solver == "jacobi_cg"
        )
        self._last_capacitance_solver_timing["capacitance_cg_elapsed_s"] = (
            cg_elapsed_s
        )
        return solution, cg_elapsed_s + solve_elapsed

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
