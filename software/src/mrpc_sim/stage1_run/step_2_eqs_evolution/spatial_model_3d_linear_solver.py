from __future__ import annotations

"""Cached sparse linear solves used by the 3D EQS evolution model."""

from collections import OrderedDict
from time import perf_counter

import numpy as np
from scipy.sparse.linalg import LinearOperator, cg, splu


class RPC3DLinearSolverMixin:
    """Own capacitance solves and cached implicit-step matrix factorizations."""

    def _capacitance_solve(self, rhs):
        newton_cfg = self.cfg.get("temporal3d", {}).get("newton", {})
        solver = str(newton_cfg.get("capacitance_solver", "direct")).lower()
        cg_elapsed_s = 0.0
        if solver not in {"direct", "jacobi_cg"}:
            raise ValueError(
                "temporal3d.newton.capacitance_solver must be 'direct' or 'jacobi_cg'"
            )
        if solver == "jacobi_cg":
            self._last_capacitance_solver_timing = {
                "capacitance_solver": "jacobi_cg",
                "capacitance_cg_iterations": 0,
                "capacitance_direct_fallback": False,
            }
            rtol = float(newton_cfg.get("capacitance_cg_rtol", 1e-10))
            maxiter = int(newton_cfg.get("capacitance_cg_maxiter", 2000))
            if not np.isfinite(rtol) or rtol <= 0.0:
                raise ValueError(
                    "temporal3d.newton.capacitance_cg_rtol must be finite and positive"
                )
            if maxiter <= 0:
                raise ValueError("temporal3d.newton.capacitance_cg_maxiter must be positive")
            diagonal = np.asarray(self.Cff.diagonal(), dtype=float)
            if np.any(~np.isfinite(diagonal)) or np.any(diagonal <= 0.0):
                raise RuntimeError("capacitance matrix has a non-positive Jacobi diagonal")
            preconditioner = LinearOperator(
                self.Cff.shape,
                matvec=lambda value: value / diagonal,
                dtype=np.float64,
            )
            iteration_count = [0]

            def count_iteration(_):
                iteration_count[0] += 1

            started = perf_counter()
            solution, info = cg(
                self.Cff,
                rhs,
                M=preconditioner,
                rtol=rtol,
                atol=0.0,
                maxiter=maxiter,
                callback=count_iteration,
            )
            solve_elapsed = perf_counter() - started
            cg_elapsed_s = solve_elapsed
            self._last_capacitance_solver_timing[
                "capacitance_cg_iterations"
            ] = iteration_count[0]
            if info == 0:
                self._capacitance_factorization_s = 0.0
                return solution, solve_elapsed

            # Preserve correctness if CG does not converge for a future WORLD:
            # fall back to the cached direct factorization.
        else:
            self._last_capacitance_solver_timing = {
                "capacitance_solver": "direct",
                "capacitance_cg_iterations": 0,
                "capacitance_direct_fallback": False,
            }
        if self._factorized_capacitance is None:
            started = perf_counter()
            self._factorized_capacitance = splu(
                self.Cff,
                permc_spec="MMD_AT_PLUS_A",
            )
            self._capacitance_factorization_s = perf_counter() - started
        else:
            self._capacitance_factorization_s = 0.0
        started = perf_counter()
        solution = self._factorized_capacitance.solve(rhs)
        solve_elapsed = perf_counter() - started
        self._last_capacitance_solver_timing["capacitance_direct_fallback"] = (
            solver == "jacobi_cg"
        )
        self._last_capacitance_solver_timing["capacitance_cg_elapsed_s"] = (
            cg_elapsed_s
        )
        return solution, cg_elapsed_s + solve_elapsed

    def _step_factor_for_dt(self, matrix, dt, cache_size):
        """Return an exact timestep factor from a small least-recently-used cache."""
        key = float(dt)
        factor = self._step_factorizations.pop(key, None)
        if factor is not None:
            self._step_factorizations[key] = factor
            self._step_factorization_dt = key
            self._step_factorization = factor
            return factor, 0.0, False

        started = perf_counter()
        factor = splu(matrix, permc_spec="MMD_AT_PLUS_A")
        elapsed = perf_counter() - started
        self._step_factorizations[key] = factor
        while len(self._step_factorizations) > cache_size:
            self._step_factorizations.popitem(last=False)
        self._step_factorization_dt = key
        self._step_factorization = factor
        return factor, elapsed, True
