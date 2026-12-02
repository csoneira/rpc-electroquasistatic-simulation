from __future__ import annotations

"""Canonical sparse Step-2 numerical solvers and residual diagnostics.

This module owns nonlinear/numerical EQS coupling. Step 1 supplies only physical
``I_dep(V)`` through the model's deposition interface. Any derivative used by
Newton is therefore a Step-2 numerical concern rather than part of the public
Step-1 physics contract.
"""

from dataclasses import dataclass

import numpy as np

from mrpc_sim.stage1_run.step_2_eqs_evolution.linear_solver import solve_sparse_system


NEWTON_CURRENT_ATOL_A = 1e-12
NEWTON_CURRENT_RTOL = 1e-8


def newton_current_balanced(matrix, voltage, rhs, current, residual):
    """Check nodal current balance with a local floating-point allowance."""
    roundoff = 32 * np.finfo(float).eps * (
        abs(matrix) @ np.abs(voltage) + np.abs(rhs) + np.abs(current)
    )
    tolerance = NEWTON_CURRENT_ATOL_A + NEWTON_CURRENT_RTOL * np.abs(current) + roundoff
    return bool(np.all(np.isfinite(residual) & (np.abs(residual) <= tolerance)))


def transient_newton_settings(cfg, temporal_key, tol, max_iter):
    settings = cfg.get(temporal_key, {}).get("newton", {})
    tol = float(settings.get("tol_V", 1e-7) if tol is None else tol)
    max_iter = int(settings.get("max_iter", 20) if max_iter is None else max_iter)
    if not np.isfinite(tol) or tol <= 0 or max_iter <= 0:
        raise ValueError(f"{temporal_key}.newton requires positive tol_V and max_iter")
    return tol, max_iter


@dataclass(frozen=True)
class StationaryEQSResult:
    """Result of the stationary nonlinear EQS solve ``G V = I_dep(V)``."""

    potential_V: np.ndarray
    iterations: int
    residual_inf_A: float
    linear_iterations: int = 0
    linear_direct_fallbacks: int = 0
    linear_factorization_s: float = 0.0
    linear_solve_s: float = 0.0
    linear_relative_residual: float = 0.0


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

    cfg = getattr(model, "cfg", {})
    temporal_key = "temporal3d" if "temporal3d" in cfg else "temporal2d"
    solver_cfg = cfg.get(temporal_key, {}).get("newton", {})
    linear_method = str(solver_cfg.get("linear_solver", "direct")).lower()
    if linear_method == "base_preconditioned_gmres":
        linear_method = "gmres"
    linear_preconditioner = str(
        solver_cfg.get("linear_preconditioner", "jacobi")
    ).lower()
    linear_rtol = float(solver_cfg.get("linear_rtol", solver_cfg.get("gmres_rtol", 1e-8)))
    linear_maxiter = solver_cfg.get("linear_maxiter", solver_cfg.get("gmres_maxiter"))
    if linear_maxiter is not None:
        linear_maxiter = int(linear_maxiter)
    linear_iterations = 0
    linear_fallbacks = 0
    linear_factorization_s = 0.0
    linear_solve_s = 0.0
    linear_relative_residual = 0.0

    if initial_potential_V is None:
        initial_report = solve_sparse_system(
            model.Gff,
            -model.Gfb @ model.fixed_V,
            method="direct",
            fallback_to_direct=True,
        )
        vf0 = initial_report.solution
        linear_factorization_s += initial_report.factorization_s
        linear_solve_s += initial_report.solve_s
        linear_relative_residual = initial_report.relative_residual
        V = model.full_from_free(vf0)
    else:
        V = np.asarray(initial_potential_V, dtype=float).copy()
        if V.shape != (model.N,):
            raise ValueError("initial_potential_V has incompatible shape")
        if np.any(~np.isfinite(V)):
            raise ValueError("initial_potential_V must be finite")
        V[model.fixed_idx] = model.fixed_V

    boundary_rhs = -(model.Gfb @ model.fixed_V)
    last_residual = float("inf")
    for iteration in range(1, max_iter + 1):
        vf = V[model.free_idx]
        deposition = model.deposition_result(V)
        I = deposition.current_A
        F = model.Gff @ vf - boundary_rhs - I[model.free_idx]
        last_residual = float(np.max(np.abs(F))) if F.size else 0.0

        J = model.Gff + model._source_jac(V, deposition)
        linear_report = solve_sparse_system(
            J,
            -F,
            method=linear_method,
            preconditioner=linear_preconditioner,
            rtol=linear_rtol,
            maxiter=linear_maxiter,
            restart=int(solver_cfg.get("linear_restart", 40)),
            # A deposition Jacobian can be nonlocal, nonsymmetric, and
            # indefinite; never classify this Newton system as CG-safe.
            assume_spd=False,
            fallback_to_direct=True,
        )
        delta = linear_report.solution
        linear_iterations += linear_report.iterations
        linear_fallbacks += int(linear_report.fallback_used)
        linear_factorization_s += linear_report.factorization_s
        linear_solve_s += linear_report.solve_s
        linear_relative_residual = linear_report.relative_residual
        if np.any(~np.isfinite(delta)):
            raise RuntimeError("stationary EQS Newton step is non-finite")

        if np.max(np.abs(delta), initial=0.0) <= tol_V and newton_current_balanced(
            model.Gff, vf, boundary_rhs, I[model.free_idx], F
        ):
            return StationaryEQSResult(
                V.copy(), iteration, last_residual, linear_iterations,
                linear_fallbacks, linear_factorization_s, linear_solve_s,
                linear_relative_residual,
            )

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
                - boundary_rhs
                - trial_deposition.current_A[model.free_idx]
            )
            trial_residual = float(np.max(np.abs(Ft))) if Ft.size else 0.0
            if trial_residual <= old:
                V = trial
                last_residual = trial_residual
                accepted = True
                break
            lam *= 0.5

        if not accepted:
            raise RuntimeError("stationary EQS Newton line search failed")
        if np.max(np.abs(lam * delta), initial=0.0) <= tol_V and newton_current_balanced(
            model.Gff, trial[model.free_idx], boundary_rhs,
            trial_deposition.current_A[model.free_idx], Ft,
        ):
            return StationaryEQSResult(
                V.copy(), iteration, last_residual, linear_iterations,
                linear_fallbacks, linear_factorization_s, linear_solve_s,
                linear_relative_residual,
            )

    raise RuntimeError(
        f"stationary EQS Newton did not converge after {max_iter} iterations; "
        f"residual_inf_A={last_residual:.6e}"
    )
