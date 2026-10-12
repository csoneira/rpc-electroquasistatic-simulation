from __future__ import annotations

"""Canonical Step-2 numerical solvers and electrical diagnostics.

This module owns nonlinear/numerical EQS coupling. Step 1 supplies only physical
``I_dep(V)`` through the model's deposition interface. Any derivative used by
Newton is therefore a Step-2 numerical concern rather than part of the public
Step-1 physics contract.
"""

from dataclasses import dataclass

import numpy as np
from scipy.sparse.linalg import spsolve


@dataclass(frozen=True)
class StationaryEQSResult:
    """Result of the stationary nonlinear EQS solve ``G V = I_dep(V)``."""

    potential_V: np.ndarray
    iterations: int
    residual_inf_A: float


def stationary_residual_inf_A(model, potential_V) -> float:
    """Return the free-node stationary EQS residual infinity norm in amperes.

    This is a Step-2 numerical diagnostic for the physical stationary equation

        G V = I_dep(V).

    It is intentionally independent of any analysis choice and can therefore be
    used by the point executor as an equilibrium stopping criterion.
    """

    V = np.asarray(potential_V, dtype=float)
    if V.shape != (model.N,):
        raise ValueError("potential_V has incompatible shape")
    if np.any(~np.isfinite(V)):
        raise ValueError("potential_V must be finite")

    deposition = model.deposition_result(V)
    F = (
        model.Gff @ V[model.free_idx]
        + model.Gfb @ model.fixed_V
        - deposition.current_A[model.free_idx]
    )
    return float(np.max(np.abs(F))) if F.size else 0.0


def final_electrical_diagnostics(model, potential_V) -> dict[str, float]:
    """Return compact final-state diagnostics owned by the Step-2 solution.

    These are primitive numerical/charge-conservation diagnostics, not study
    metrics. They are suitable for persistence with every completed point so
    downstream validation never needs to rebuild or rerun the simulator merely
    to audit the final electrical state.
    """

    V = np.asarray(potential_V, dtype=float)
    if V.shape != (model.N,):
        raise ValueError("potential_V has incompatible shape")
    if np.any(~np.isfinite(V)):
        raise ValueError("potential_V must be finite")

    deposition = model.deposition_result(V)
    residual_inf_A = stationary_residual_inf_A(model, V)

    gap_j_A_cm2 = np.asarray(deposition.gap_current_density_A_cm2, dtype=float)
    gap_currents_A = np.sum(
        gap_j_A_cm2 * 1.0e4 * model.wx[None, :] * model.depth,
        axis=1,
    )

    gv = np.asarray(model.G @ V, dtype=float)
    bottom_nodes = np.asarray([model.node(0, i) for i in range(model.nx)], dtype=int)
    top_nodes = np.asarray(
        [model.node(model.nz - 1, i) for i in range(model.nx)], dtype=int
    )
    bottom_A = float(np.sum(gv[bottom_nodes]))
    top_A = float(np.sum(gv[top_nodes]))

    gap_scale = max(float(np.max(np.abs(gap_currents_A))), 1e-30)
    electrode_scale = max(abs(bottom_A), abs(top_A), 1e-30)
    mean_gap_abs_A = max(float(np.mean(np.abs(gap_currents_A))), 1e-30)

    return {
        "stationary_residual_inf_A": residual_inf_A,
        "stationary_residual_rel_gap_current": residual_inf_A / gap_scale,
        "net_deposition_current_A": float(np.sum(deposition.current_A)),
        "bottom_electrode_current_A_per_m_depth": abs(bottom_A),
        "top_electrode_current_A_per_m_depth": abs(top_A),
        "electrode_balance_rel": abs(bottom_A + top_A) / electrode_scale,
        "gap_current_spread_rel": float(
            (np.max(gap_currents_A) - np.min(gap_currents_A)) / mean_gap_abs_A
        ),
    }


def solve_stationary_eqs(
    model,
    initial_potential_V=None,
    *,
    tol_V: float = 1e-8,
    max_iter: int = 60,
    max_line_search_steps: int = 14,
) -> StationaryEQSResult:
    """Solve the stationary production EQS problem with canonical Newton logic.

    The residual is

        F(V_f) = G_ff V_f + G_fb V_b - I_dep,f(V)

    and the Jacobian correction associated with the field-dependent deposition
    current is obtained internally from the production model. This is strictly a
    Step-2 numerical operation; no Jacobian is required by the public Step-1
    deposition contract.
    """

    if tol_V <= 0.0 or not np.isfinite(tol_V):
        raise ValueError("tol_V must be finite and positive")
    if max_iter <= 0:
        raise ValueError("max_iter must be positive")
    if max_line_search_steps <= 0:
        raise ValueError("max_line_search_steps must be positive")

    if initial_potential_V is None:
        vf0 = spsolve(model.Gff, -model.Gfb @ model.fixed_V)
        V = model.full_from_free(vf0)
    else:
        V = np.asarray(initial_potential_V, dtype=float).copy()
        if V.shape != (model.N,):
            raise ValueError("initial_potential_V has incompatible shape")
        if np.any(~np.isfinite(V)):
            raise ValueError("initial_potential_V must be finite")
        V[model.fixed_idx] = model.fixed_V

    last_residual = float("inf")
    for iteration in range(1, max_iter + 1):
        vf = V[model.free_idx]
        deposition = model.deposition_result(V)
        I = deposition.current_A
        F = model.Gff @ vf + model.Gfb @ model.fixed_V - I[model.free_idx]
        last_residual = float(np.max(np.abs(F))) if F.size else 0.0

        J = model.Gff + model._source_jac(V, deposition)
        delta = spsolve(J, -F)
        if np.any(~np.isfinite(delta)):
            raise RuntimeError("stationary EQS Newton step is non-finite")

        if delta.size == 0 or float(np.max(np.abs(delta))) < tol_V:
            return StationaryEQSResult(V.copy(), iteration, last_residual)

        old = last_residual
        lam = 1.0
        accepted = False
        for _ in range(max_line_search_steps):
            trial = V.copy()
            trial[model.free_idx] = vf + lam * delta
            trial[model.fixed_idx] = model.fixed_V
            trial_deposition = model.deposition_result(trial)
            Ft = (
                model.Gff @ trial[model.free_idx]
                + model.Gfb @ model.fixed_V
                - trial_deposition.current_A[model.free_idx]
            )
            trial_residual = float(np.max(np.abs(Ft))) if Ft.size else 0.0
            if trial_residual <= old or lam <= 1.0 / 8192.0:
                V = trial
                last_residual = trial_residual
                accepted = True
                break
            lam *= 0.5

        if not accepted:
            raise RuntimeError("stationary EQS Newton line search failed")
        if float(np.max(np.abs(lam * delta))) < tol_V:
            return StationaryEQSResult(V.copy(), iteration, last_residual)

    raise RuntimeError(
        f"stationary EQS Newton did not converge after {max_iter} iterations; "
        f"residual_inf_A={last_residual:.6e}"
    )
