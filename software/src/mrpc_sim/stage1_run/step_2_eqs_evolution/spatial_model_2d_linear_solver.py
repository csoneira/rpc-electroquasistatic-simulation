from __future__ import annotations

"""Nonlinear implicit EQS step for the 2D spatial model."""

from time import perf_counter

import numpy as np
from scipy.sparse.linalg import splu, spsolve


class RPC2DLinearSolverMixin:
    """Advance one coupled deposition/EQS superstep in x-z."""

    def _factorize_capacitance(self):
        """Factor the fixed capacitance block used by HV-boundary updates."""

        self._factorized_capacitance = splu(
            self.Cff,
            permc_spec="MMD_AT_PLUS_A",
        )

    def implicit_step(
        self,
        Vold,
        dt,
        tol=1e-7,
        max_iter=20,
    ):
        factorization_rebuilt = self._step_factorization_dt != float(dt)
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
        self._last_step_timing = {
            "factorization_rebuilt": factorization_rebuilt,
            "factorization_s": factorization_s,
        }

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
        if not np.any(self.local_flux_Hz_cm2):
            solve_started = perf_counter()
            V[self.free_idx] = self._step_factorization.solve(rhs_const)
            self._last_step_timing["linear_solve_s"] = perf_counter() - solve_started
            V[self.fixed_idx] = self.fixed_V
            return V

        nonlinear_solve_s = 0.0
        for _ in range(max_iter):
            vf = V[self.free_idx]
            deposition = self.deposition_result(V)
            I = deposition.current_A
            F = (
                base @ vf
                - rhs_const
                - I[self.free_idx]
            )
            J = (
                base
                + self._source_jac(V, deposition)
            )
            solve_started = perf_counter()
            delta = spsolve(J, -F)
            nonlinear_solve_s += perf_counter() - solve_started
            old = float(
                np.max(np.abs(F))
            )
            lam = 1.0

            for _ in range(8):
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
                if (
                    np.max(np.abs(Ft))
                    <= old
                    or lam <= 1 / 128
                ):
                    V = trial
                    break
                lam *= 0.5

            if (
                np.max(
                    np.abs(lam * delta)
                )
                < tol
            ):
                self._last_step_timing["nonlinear_linear_solve_s"] = nonlinear_solve_s
                return V

        self._last_step_timing["nonlinear_linear_solve_s"] = nonlinear_solve_s
        raise RuntimeError(
            "nodal 2D Newton did not converge"
        )
