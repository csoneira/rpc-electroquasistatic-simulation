from __future__ import annotations

"""Common sparse linear solve interface for the Step-2 EQS algorithms."""

from dataclasses import dataclass
from time import perf_counter

import numpy as np
from scipy.sparse import issparse
from scipy.sparse.linalg import LinearOperator, cg, gmres, spilu, splu


DEFAULT_LINEAR_RTOL = 1e-8
DEFAULT_LINEAR_ATOL = 0.0
DEFAULT_GMRES_RESTART = 40
LINEAR_RESIDUAL_ACCEPTANCE_FACTOR = 1.05
DIRECT_PERMC_SPEC = "MMD_AT_PLUS_A"
NAMED_ILU_DROP_TOL = 1e-4
NAMED_ILU_FILL_FACTOR = 10


@dataclass(frozen=True)
class LinearSolveReport:
    """Linear-solve output plus inexpensive convergence/timing diagnostics."""

    solution: np.ndarray
    requested_method: str
    used_method: str
    preconditioner: str
    iterations: int
    info: int
    converged: bool
    fallback_used: bool
    preconditioner_setup_s: float
    factorization_s: float
    iterative_s: float
    solve_s: float
    relative_residual: float
    direct_factorization: object | None = None
    backward_error_inf: float = 0.0


def _symmetry_error(matrix) -> float:
    difference = matrix - matrix.T
    denominator = float(np.linalg.norm(matrix.data))
    numerator = float(np.linalg.norm(difference.data))
    return numerator / max(denominator, 1e-300)


def _make_preconditioner(matrix, kind: str):
    if kind in {"none", "identity"}:
        return None, 0.0
    started = perf_counter()
    diagonal = np.asarray(matrix.diagonal(), dtype=float)
    if kind == "jacobi":
        if np.any(~np.isfinite(diagonal)) or np.any(diagonal == 0.0):
            raise ValueError("Jacobi preconditioning requires a finite nonzero diagonal")
        operator = LinearOperator(
            matrix.shape, matvec=lambda value: value / diagonal, dtype=np.float64
        )
    elif kind == "ilu":
        factor = spilu(matrix.tocsc(), drop_tol=NAMED_ILU_DROP_TOL, fill_factor=NAMED_ILU_FILL_FACTOR)
        operator = LinearOperator(matrix.shape, matvec=factor.solve, dtype=np.float64)
    elif kind == "amg":
        try:
            import pyamg
        except ImportError as error:
            raise ImportError(
                "AMG preconditioning requires the optional 'pyamg' package"
            ) from error
        hierarchy = pyamg.smoothed_aggregation_solver(matrix)
        operator = hierarchy.aspreconditioner()
    else:
        raise ValueError("preconditioner must be none, jacobi, ilu, or amg")
    return operator, perf_counter() - started


def verify_linear_solution(matrix, rhs, solution, *, rtol=DEFAULT_LINEAR_RTOL, atol=DEFAULT_LINEAR_ATOL, context="direct"):
    """Validate a solution in original coordinates, including cached LU solves."""
    if not np.isfinite(rtol) or rtol <= 0 or not np.isfinite(atol) or atol < 0:
        raise ValueError("linear solution verification requires finite tolerances")
    residual_vector = matrix @ solution - rhs
    residual = float(np.linalg.norm(residual_vector))
    denominator = (
        np.max(np.asarray(abs(matrix).sum(axis=1)), initial=0.0)
        * np.max(np.abs(solution), initial=0.0)
        + np.max(np.abs(rhs), initial=0.0)
    )
    residual_inf = np.max(np.abs(residual_vector), initial=0.0)
    backward_error = float(residual_inf / denominator) if denominator else float(residual_inf)

    relative_residual = residual / max(float(np.linalg.norm(rhs)), 1e-300)
    threshold = max(atol, rtol * float(np.linalg.norm(rhs)))
    if (
        not np.all(np.isfinite(solution))
        or not np.isfinite(residual)
        or not np.isfinite(backward_error)
        or residual > threshold * LINEAR_RESIDUAL_ACCEPTANCE_FACTOR
    ):
        raise RuntimeError(
            f"{context} did not converge: relative residual={relative_residual:.6e}, "
            f"backward error={backward_error:.6e}"
        )
    return relative_residual, backward_error


def solve_sparse_system(
    matrix,
    rhs,
    *,
    method: str = "direct",
    preconditioner: str = "none",
    rtol: float = DEFAULT_LINEAR_RTOL,
    atol: float = DEFAULT_LINEAR_ATOL,
    maxiter: int | None = None,
    restart: int = DEFAULT_GMRES_RESTART,
    assume_spd: bool = False,
    fallback_to_direct: bool = True,
    preconditioner_operator=None,
) -> LinearSolveReport:
    """Solve ``matrix @ x = rhs`` without silently accepting failed Krylov solves.

    CG is permitted only when the caller explicitly supplies the mathematical
    SPD contract; this function also verifies sparse symmetry and a positive
    diagonal. Those inexpensive checks are necessary but do not prove positive
    definiteness. Newton Jacobians with deposition derivatives must use GMRES
    or the direct reference unless their structure is independently proven.

    ``preconditioner_operator`` supports reuse of a previously built passive
    matrix factor as a preconditioner (the existing 3D strategy). It takes
    precedence over the named preconditioner and is not rebuilt here.
    """

    if not issparse(matrix):
        raise TypeError("matrix must be a SciPy sparse matrix")
    rhs = np.asarray(rhs, dtype=float)
    if rhs.ndim != 1 or rhs.shape[0] != matrix.shape[0]:
        raise ValueError("rhs must be a vector compatible with matrix")
    if matrix.shape[0] != matrix.shape[1]:
        raise ValueError("matrix must be square")
    if np.any(~np.isfinite(rhs)):
        raise ValueError("rhs must contain only finite values")
    if not np.isfinite(rtol) or rtol <= 0.0:
        raise ValueError("rtol must be finite and positive")
    if not np.isfinite(atol) or atol < 0.0:
        raise ValueError("atol must be finite and non-negative")

    requested = str(method).lower()
    preconditioner = str(preconditioner).lower()
    if requested not in {"direct", "cg", "gmres"}:
        raise ValueError("method must be direct, cg, or gmres")
    if preconditioner not in {"none", "identity", "jacobi", "ilu", "amg"}:
        raise ValueError("preconditioner must be none, jacobi, ilu, or amg")
    if requested == "cg":
        if not assume_spd:
            raise ValueError("CG requires an explicit assume_spd=True contract")
        diagonal = np.asarray(matrix.diagonal(), dtype=float)
        if _symmetry_error(matrix) > 1e-12:
            raise ValueError("CG requires a symmetric matrix")
        if np.any(~np.isfinite(diagonal)) or np.any(diagonal <= 0.0):
            raise ValueError("CG requires a finite positive diagonal")
        if preconditioner not in {"none", "identity", "jacobi", "amg"}:
            raise ValueError("CG supports only none, jacobi, or AMG preconditioning")
    elif requested == "gmres":
        if assume_spd:
            # This is allowed but unnecessary; leaving it explicit helps callers
            # avoid accidentally classifying arbitrary Newton Jacobians as SPD.
            pass
    if preconditioner_operator is not None and preconditioner not in {"none", "identity"}:
        raise ValueError("choose either a supplied preconditioner operator or a named one")

    setup_s = 0.0
    factorization_s = 0.0
    iterative_s = 0.0
    iterations = 0
    info = 0
    solution = None
    direct_factorization = None
    used = requested
    fallback = False

    if requested == "direct":
        factor_start = perf_counter()
        factor = splu(matrix.tocsc(), permc_spec=DIRECT_PERMC_SPEC)
        direct_factorization = factor
        factorization_s = perf_counter() - factor_start
        solve_start = perf_counter()
        solution = factor.solve(rhs)
        solve_s = perf_counter() - solve_start
    else:
        operator = preconditioner_operator
        setup_failed = False
        if operator is None:
            try:
                operator, setup_s = _make_preconditioner(matrix, preconditioner)
            except (ValueError, RuntimeError):
                if not fallback_to_direct:
                    raise
                setup_failed = True
                fallback = True
                used = "direct_fallback"
                info = -1

        if setup_failed:
            factor_start = perf_counter()
            factor = splu(matrix.tocsc(), permc_spec=DIRECT_PERMC_SPEC)
            direct_factorization = factor
            factorization_s = perf_counter() - factor_start
            solve_start = perf_counter()
            solution = factor.solve(rhs)
            solve_s = perf_counter() - solve_start
        else:
            count = [0]

            def callback(_):
                count[0] += 1

            solve_start = perf_counter()
            if requested == "cg":
                solution, info = cg(
                    matrix,
                    rhs,
                    M=operator,
                    rtol=rtol,
                    atol=atol,
                    maxiter=maxiter,
                    callback=callback,
                )
            else:
                solution, info = gmres(
                    matrix,
                    rhs,
                    M=operator,
                    rtol=rtol,
                    atol=atol,
                    maxiter=maxiter,
                    restart=restart,
                    callback=callback,
                    callback_type="pr_norm",
                )
            solve_s = perf_counter() - solve_start
            iterative_s = solve_s
            iterations = count[0]
            residual = float(np.linalg.norm(matrix @ solution - rhs))
            threshold = max(atol, rtol * float(np.linalg.norm(rhs)))
            converged = info == 0 and np.isfinite(residual) and residual <= threshold * LINEAR_RESIDUAL_ACCEPTANCE_FACTOR
            if not converged and fallback_to_direct:
                fallback = True
                used = "direct_fallback"
                factor_start = perf_counter()
                factor = splu(matrix.tocsc(), permc_spec=DIRECT_PERMC_SPEC)
                direct_factorization = factor
                factorization_s = perf_counter() - factor_start
                solve_start = perf_counter()
                solution = factor.solve(rhs)
                solve_s += perf_counter() - solve_start
                info = int(info) if info else 1

    if info != 0 and used not in {"direct", "direct_fallback"}:
        raise RuntimeError(f"{requested} did not converge: info={info}")
    relative_residual, backward_error = verify_linear_solution(
        matrix, rhs, solution, rtol=rtol, atol=atol, context=used,
    )
    converged = True
    return LinearSolveReport(
        solution=np.asarray(solution, dtype=float),
        requested_method=requested,
        used_method=used,
        preconditioner=("external" if preconditioner_operator is not None else preconditioner),
        iterations=int(iterations),
        info=int(info),
        converged=converged,
        fallback_used=fallback,
        preconditioner_setup_s=float(setup_s),
        factorization_s=float(factorization_s),
        iterative_s=float(iterative_s),
        solve_s=float(solve_s),
        relative_residual=float(relative_residual),
        direct_factorization=direct_factorization,
        backward_error_inf=backward_error,
    )
