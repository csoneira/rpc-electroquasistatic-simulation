from __future__ import annotations

"""Canonical sparse Step-2 numerical solvers and residual diagnostics.

This module owns nonlinear/numerical EQS coupling. Step 1 supplies only physical
``I_dep(V)`` through the model's deposition interface. Any derivative used by
Newton is therefore a Step-2 numerical concern rather than part of the public
Step-1 physics contract.
"""

from dataclasses import dataclass
from itertools import count
from uuid import uuid4

import numpy as np

from .configuration_keys import newton_settings, stationary_settings
from scipy.sparse import bmat, coo_matrix, csc_matrix, diags, triu
from scipy.sparse.csgraph import connected_components

from mrpc_sim.backends.api import ImplicitStepFailure, ImplicitStepReport
from mrpc_sim.stage1_run.step_2_eqs_evolution.linear_solver import solve_sparse_system


def ordinary_step_report(advance, potential_V, dt, tol, max_iter) -> ImplicitStepReport:
    """Call the numerical implementation with a fresh diagnostics sink."""
    diagnostics = {}
    try:
        potential = advance(potential_V, dt, tol, max_iter, diagnostics)
    except RuntimeError as error:
        raise ImplicitStepFailure(str(error), diagnostics) from error
    return ImplicitStepReport(potential, diagnostics)


NEWTON_CURRENT_ATOL_A = 1e-12
NEWTON_CURRENT_RTOL = 1e-8
NEWTON_CURRENT_ROUNDOFF_EPS_MULTIPLIER = 32
TRANSIENT_NEWTON_MAX_LINE_SEARCH_TRIALS = 8
TRANSIENT_NEWTON_LINE_SEARCH_SHRINK_FACTOR = 0.5


def newton_current_tolerance(matrix, voltage, rhs, current):
    """Existing row-wise current-balance allowance [A], not a new tolerance."""
    roundoff = NEWTON_CURRENT_ROUNDOFF_EPS_MULTIPLIER * np.finfo(float).eps * (
        abs(matrix) @ np.abs(voltage) + np.abs(rhs) + np.abs(current)
    )
    return NEWTON_CURRENT_ATOL_A + NEWTON_CURRENT_RTOL * np.abs(current) + roundoff


def newton_current_balanced(matrix, voltage, rhs, current, residual):
    """Check nodal current balance with a local floating-point allowance."""
    tolerance = newton_current_tolerance(matrix, voltage, rhs, current)
    return bool(np.all(np.isfinite(residual) & (np.abs(residual) <= tolerance)))


def normalized_newton_merit(residual, tolerance):
    """Infinity norm with fixed positive row scales for one line search."""
    if (not np.all(np.isfinite(tolerance)) or np.any(tolerance <= 0.0)
            or not np.all(np.isfinite(residual))):
        return float("inf")
    return float(np.max(np.abs(residual) / tolerance, initial=0.0))


def transient_newton_settings(cfg, temporal_key, tol, max_iter):
    settings = newton_settings(cfg, temporal_key)
    tol = float(settings.get("tol_V", 1e-7) if tol is None else tol)
    max_iter = int(settings.get("max_iter", 20) if max_iter is None else max_iter)
    if not np.isfinite(tol) or tol <= 0 or max_iter <= 0:
        raise ValueError(f"{temporal_key}.newton requires positive tol_V and max_iter")
    return tol, max_iter


def ordinary_transient_newton_controls(cfg, temporal_key):
    """Resolve common ordinary transient nonlinear controls, not linear policy."""
    tol, max_iter = transient_newton_settings(cfg, temporal_key, None, None)
    return {
        "tol_V": tol,
        "max_iter": max_iter,
        "current_atol_A": NEWTON_CURRENT_ATOL_A,
        "current_rtol": NEWTON_CURRENT_RTOL,
        "current_roundoff_eps_multiplier": NEWTON_CURRENT_ROUNDOFF_EPS_MULTIPLIER,
        "max_line_search_trials": TRANSIENT_NEWTON_MAX_LINE_SEARCH_TRIALS,
        "line_search_shrink_factor": TRANSIENT_NEWTON_LINE_SEARCH_SHRINK_FACTOR,
    }


class StationarySolveError(RuntimeError):
    """Stationary numerical failure; does not assert global nonexistence of a root."""

    def __init__(self, reason, *, iteration=None, residual_inf_A=None,
                 locally_unanchored_components=0, component_net_residual_inf_A=None):
        self.reason = reason
        self.iteration = iteration
        self.residual_inf_A = residual_inf_A
        self.locally_unanchored_components = locally_unanchored_components
        self.component_net_residual_inf_A = component_net_residual_inf_A
        super().__init__(
            f"stationary EQS {reason}; iteration={iteration}, "
            f"residual_inf_A={residual_inf_A}, "
            f"locally_unanchored_components={locally_unanchored_components}, "
            f"component_net_residual_inf_A={component_net_residual_inf_A}"
        )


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


def _conductive_components(model):
    graph = model.Gff.copy()
    graph.setdiag(0)
    graph.eliminate_zeros()
    component_count, labels = connected_components(graph, directed=False)
    boundary = model.Gfb.copy()
    boundary.eliminate_zeros()
    anchored = np.zeros(component_count, dtype=bool)
    anchored[labels[np.asarray(boundary.getnnz(axis=1)).ravel() > 0]] = True
    return labels, anchored


def _crossing_capacitance_rows(model, membership):
    """Free-voltage coefficients of total component charge from crossing edges.

    Internal capacitors contribute exactly zero, even when their weights dwarf
    the external coupling. The fixed-voltage term cancels between stationary
    states with the same prescribed values.
    """
    if not hasattr(model, "C"):
        # Compatibility for reduced-only model providers: the original
        # diagonal may already have lost weak boundary capacitances.
        return (membership.T @ model.Cff).tocsc()
    free_row = np.full(model.N, -1, dtype=int)
    free_row[model.free_idx] = np.arange(len(model.free_idx))
    component = np.full(model.N, -1, dtype=int)
    rows, cols = membership.nonzero()
    component[model.free_idx[rows]] = cols

    edges = triu(model.C, k=1, format="coo")
    if np.any(edges.data > 0) or not np.all(np.isfinite(edges.data)):
        raise ValueError("floating charge requires finite nonnegative capacitance edges")
    keep = (edges.data < 0) & (component[edges.row] != component[edges.col])
    u, v, weights = edges.row[keep], edges.col[keep], -edges.data[keep]
    out_rows, out_cols, out_values = [], [], []
    for source, target in ((u, v), (v, u)):
        owned = component[source] >= 0
        src, dst, w = source[owned], target[owned], weights[owned]
        out_rows.extend((component[src], component[src[free_row[dst] >= 0]]))
        out_cols.extend((free_row[src], free_row[dst[free_row[dst] >= 0]]))
        out_values.extend((w, -w[free_row[dst] >= 0]))
    charge = csc_matrix(
        (np.concatenate(out_values), (np.concatenate(out_rows), np.concatenate(out_cols))),
        shape=(membership.shape[1], membership.shape[0]),
    )
    charge.eliminate_zeros()
    return charge


def _floating_charge_constraints(model, structural_kernels=()):
    """Find individually or jointly charge-conserving floating components.

    Exact equal/opposite projected source pairs exchange charge internally.
    Join such components across both structural polarities. A group touching
    a prescribed conductive component, or any other nonzero source column,
    cannot be certified by this pairwise construction. General nonlocal
    weighted nullspace invariants are not inferred.
    """
    labels, anchored = _conductive_components(model)
    component_count = anchored.size
    pair_from, pair_to = [], []
    for kernel in structural_kernels:
        # Project each independent deposition source onto conductive components.
        free_row = np.full(model.N, -1, dtype=int)
        free_row[model.free_idx] = np.arange(labels.size)
        assembled = kernel.receiver_nodes >= 0
        receiver_rows = np.flatnonzero(assembled)
        receiver_free = free_row[kernel.receiver_nodes[receiver_rows]]
        keep = receiver_free >= 0
        receiver_rows, receiver_free = receiver_rows[keep], receiver_free[keep]
        projector = csc_matrix(
            (kernel.receiver_area_m2[receiver_rows], (labels[receiver_free], receiver_rows)),
            shape=(component_count, kernel.receiver_nodes.size),
        )
        net_source = (projector @ kernel.K_sigma_C_m2_per_event).tocsc()
        net_source.eliminate_zeros()
        # Pairwise balance must be exact for the represented operator:
        # no relative floor may erase a small but genuine external source.
        for col in np.flatnonzero(np.diff(net_source.indptr)):
            start, end = net_source.indptr[col:col+2]
            ids = net_source.indices[start:end]
            values = net_source.data[start:end]
            if len(ids) == 2 and values[0] == -values[1]:
                pair_from.append(ids[0])
                pair_to.append(ids[1])
            else:
                anchored[ids] = True
    if pair_from:
        graph = coo_matrix(
            (np.ones(len(pair_from)), (pair_from, pair_to)),
            shape=(component_count, component_count),
        )
        group_count, groups = connected_components(graph, directed=False)
        group_anchored = np.zeros(group_count, dtype=bool)
        group_anchored[groups[anchored]] = True
        labels = groups[labels]
        anchored = group_anchored
        component_count = group_count
    floating = np.flatnonzero(~anchored)
    if floating.size == 0:
        return None

    column_by_component = np.full(component_count, -1, dtype=int)
    column_by_component[floating] = np.arange(floating.size)
    columns = column_by_component[labels]
    rows = np.flatnonzero(columns >= 0)
    membership = csc_matrix(
        (np.ones(rows.size), (rows, columns[rows])),
        shape=(labels.size, floating.size),
    )
    # Cancel internal pairwise charges symbolically, before summation.
    charge = _crossing_capacitance_rows(model, membership)
    scales = np.asarray(abs(charge).sum(axis=1)).ravel()
    if np.any(scales <= 0):
        raise RuntimeError("floating EQS component has no capacitive charge constraint")
    charge = diags(1.0 / scales) @ charge
    return membership, charge


def _unconstrained_floating_membership(model, constraints):
    """Conductively floating components not covered by conservation constraints."""
    labels, anchored = _conductive_components(model)
    floating = ~anchored
    if constraints is not None:
        # A collective charge constraint removes only one mode of a group.
        # Its constituent conductive components still need a differential
        # source coupling; do not suppress the local flat-branch check.
        rows, cols = constraints[0].nonzero()
        pairs = np.unique(np.column_stack((labels[rows], cols)), axis=0)
        counts = np.bincount(pairs[:, 1], minlength=constraints[0].shape[1])
        individual = pairs[counts[pairs[:, 1]] == 1, 0]
        floating[individual] = False
    ids = np.flatnonzero(floating)
    if not ids.size:
        return None
    component_to_col = np.full(floating.size, -1, dtype=int)
    component_to_col[ids] = np.arange(ids.size)
    cols = component_to_col[labels]
    rows = np.flatnonzero(cols >= 0)
    return csc_matrix((np.ones(rows.size), (rows, cols[rows])),
                      shape=(labels.size, ids.size))


def _check_local_stationary_modes(membership, source_jacobian, residual, iteration):
    if membership is None:
        return
    # The sum of conductive equations of a floating component vanishes
    # identically. If the differential net deposition also vanishes, its
    # Newton equation has an exact left null row. An iterative solver can
    # otherwise return a zero correction for a singular homogeneous system.
    projected = (membership.T @ source_jacobian).tocsr()
    projected.eliminate_zeros()
    degenerate = np.asarray(projected.getnnz(axis=1)).ravel() == 0
    if np.any(degenerate):
        component_residual = np.asarray(membership.T @ residual).ravel()
        raise StationarySolveError(
            "locally unanchored Jacobian (net deposition derivative is zero)",
            iteration=iteration,
            residual_inf_A=float(np.max(np.abs(residual), initial=0.0)),
            locally_unanchored_components=int(np.count_nonzero(degenerate)),
            component_net_residual_inf_A=float(np.max(np.abs(component_residual[degenerate]))),
        )


def _augment_charge_constraints(matrix, rhs, constraints, charge_rhs):
    membership, charge = constraints
    scale = float(np.max(np.abs(matrix.diagonal()), initial=0.0)) or 1.0
    augmented = bmat([[matrix / scale, membership], [charge, None]], format="csc")
    return augmented, np.r_[rhs / scale, charge_rhs]


def _solve_passive_floating_components(model, seed):
    constraints = _floating_charge_constraints(model)
    if constraints is None:
        return None
    _, charge = constraints
    seed_free = seed[model.free_idx]
    rhs = -(model.Gfb @ model.fixed_V)
    matrix, augmented_rhs = _augment_charge_constraints(
        model.Gff, rhs, constraints, charge @ seed_free,
    )
    try:
        report = solve_sparse_system(matrix, augmented_rhs)
    except RuntimeError as error:
        raise StationarySolveError("passive charge-constrained linear solve failed",
                                   iteration=1) from error
    vf = report.solution[:seed_free.size]
    residual = model.Gff @ vf - rhs
    if not newton_current_balanced(model.Gff, vf, rhs, np.zeros_like(vf), residual):
        raise RuntimeError("charge-constrained stationary EQS failed current balance")
    if not np.allclose(charge @ vf, charge @ seed_free, rtol=0.0, atol=1e-8):
        raise RuntimeError("charge-constrained stationary EQS failed charge conservation")
    return StationaryEQSResult(
        model.full_from_free(vf), 1, float(np.max(np.abs(residual), initial=0.0)),
        linear_factorization_s=report.factorization_s, linear_solve_s=report.solve_s,
        linear_relative_residual=report.relative_residual,
    )


def scaled_stationary_current_balance(model, potential_V, *, density_atol, rtol, surface_atol=0.0, split_state=None):
    """Check stationarity against a local volume floor and edge-current scale."""
    voltage = np.asarray(potential_V, dtype=float)
    if not np.all(np.isfinite(voltage)):
        return False
    edges = model.G.tocoo()
    off = (edges.row != edges.col) & (edges.data != 0)
    rows, cols = edges.row[off], edges.col[off]
    currents = -edges.data[off] * (voltage[rows] - voltage[cols])
    if split_state is not None:
        currents = np.asarray(-edges.data[off] * split_state.difference(rows, cols), dtype=float)
    net = np.bincount(rows, weights=currents, minlength=model.N)
    scale = np.bincount(rows, weights=np.abs(currents), minlength=model.N)
    if split_state is None:
        deposition = model.deposition_result(voltage)
    else:
        geometry = model.deposition_geometry
        fields = split_state.difference(geometry.upper_nodes, geometry.lower_nodes) / model.gap
        deposition = model.deposition_from_gap_fields(np.asarray(fields, dtype=float))
    deposited = deposition.current_A
    residual = net - deposited

    def widths(nodes):
        half = np.diff(nodes) / 2
        return np.r_[half, 0.0] + np.r_[0.0, half]

    wx, wz = widths(model.x), widths(model.z)
    if hasattr(model, "y"):
        volume = wz[:, None, None] * widths(model.y)[None, :, None] * wx[None, None, :]
    else:
        volume = model.depth * wz[:, None] * wx[None, :]
    tolerance = density_atol * volume.ravel() + rtol * (scale + np.abs(deposited))
    if surface_atol:
        kernel = deposition.kernel
        present = np.asarray(kernel.K_sigma_C_m2_per_event.getnnz(axis=1)).ravel() > 0
        present &= kernel.receiver_nodes >= 0
        area = np.bincount(
            kernel.receiver_nodes[present], weights=kernel.receiver_area_m2[present],
            minlength=model.N,
        )
        tolerance += surface_atol * area
    free = model.free_idx
    return bool(np.all(np.isfinite(residual[free]) & (np.abs(residual[free]) <= tolerance[free])))


def solve_stationary_eqs(
    model,
    initial_potential_V=None,
    *,
    tol_V: float | None = None,
    max_iter: int | None = None,
    max_line_search_steps: int | None = None,
    experimental_local_action: bool = False,
    experimental_delta_mode: str | None = None,
    deposition_time_s: float | None = None,
) -> StationaryEQSResult:
    """Solve the stationary production EQS problem with canonical Newton logic.

    The residual is

        F(V_f) = G_ff V_f + G_fb V_b - I_dep,f(V)

    and the Jacobian correction associated with the field-dependent deposition
    current is obtained internally from the production model. This is strictly a
    Step-2 numerical operation; no Jacobian is required by the public Step-1
    deposition contract.

    The explicit experimental opt-in uses the matched zero-spread F–A
    binding for numerical evaluations only. Native structural kernels,
    passive charge constraints and the independent residual diagnostic
    are retained. The default supports the historical numerical interface.
    Alternatively experimental_delta_mode selects a verified matched planar
    3D delta path. This opt-in requires explicit physical deposition_time_s
    and assigns unique identities to numerical trial evaluations.
    """

    if not isinstance(experimental_local_action, bool):
        raise ValueError("experimental_local_action must be boolean")
    if experimental_local_action and experimental_delta_mode is not None:
        raise ValueError("choose either local action or delta execution mode")
    action = None
    delta_execution = None
    # Always bind trial metadata before constructing the evaluator. Native
    # and legacy local-action routes never consume a trial ID.
    trial_prefix = None
    evaluation_ids = count(1)
    if experimental_delta_mode is not None:
        from mrpc_sim.stage1_run.step_1_deposition.delta_execution import (
            DeltaExecution, MODES,
        )
        if experimental_delta_mode not in MODES:
            raise ValueError("unknown experimental delta mode")
        if (deposition_time_s is None or isinstance(deposition_time_s,(bool,np.bool_))
                or not np.isscalar(deposition_time_s)):
            raise ValueError("delta execution requires explicit deposition_time_s")
        deposition_time_s = float(deposition_time_s)
        if not np.isfinite(deposition_time_s) or deposition_time_s<0:
            raise ValueError("deposition_time_s must be finite and nonnegative")
        delta_execution = DeltaExecution(model)
        trial_prefix = uuid4().hex
    if experimental_local_action:
        from mrpc_sim.stage1_run.step_1_deposition.step_05_mandatory_local_eqs_output import (
            LocalEQSOutputBinding,
        )
        action = LocalEQSOutputBinding(model)

    def evaluate(voltage, *, with_jacobian):
        if delta_execution is not None:
            return delta_execution.evaluate(
                voltage, mode=experimental_delta_mode, time_s=deposition_time_s,
                state_id=f"stationary-{trial_prefix}-{next(evaluation_ids)}",
                state_kind="trial", with_jacobian=with_jacobian)
        if action is None:
            return model.deposition_result(voltage)
        return action.evaluate_action(voltage, with_jacobian=with_jacobian)

    cfg = getattr(model, "cfg", {})
    temporal_key = f"temporal{getattr(model, 'dimension', '2D').lower()}"
    solver_cfg = stationary_settings(cfg, temporal_key)
    tol_V = float(solver_cfg.get("tol_V", 1e-8) if tol_V is None else tol_V)
    max_iter = int(solver_cfg.get("max_iter", 60) if max_iter is None else max_iter)
    max_line_search_steps = int(
        solver_cfg.get("max_line_search_steps", 14)
        if max_line_search_steps is None else max_line_search_steps
    )
    if tol_V <= 0.0 or not np.isfinite(tol_V):
        raise ValueError("tol_V must be finite and positive")
    if max_iter <= 0:
        raise ValueError("max_iter must be positive")
    if max_line_search_steps <= 0:
        raise ValueError("max_line_search_steps must be positive")

    linear_method = str(solver_cfg.get("linear_solver", "direct")).lower()
    linear_preconditioner = str(solver_cfg.get("linear_preconditioner", "jacobi")).lower()
    if linear_method in {"base_preconditioned_gmres", "base_ilu_gmres"}:
        raise ValueError(
            f"{temporal_key}.stationary.linear_solver={linear_method!r} is transient-only; "
            "use 'direct' or 'gmres' for a stationary solve"
        )
    if linear_method not in {"direct", "gmres"}:
        raise ValueError(f"{temporal_key}.stationary.linear_solver must be direct or gmres for stationary EQS")
    linear_rtol = float(solver_cfg.get("linear_rtol", solver_cfg.get("gmres_rtol", 1e-8)))
    linear_maxiter = solver_cfg.get("linear_maxiter", solver_cfg.get("gmres_maxiter"))
    if linear_maxiter is not None:
        linear_maxiter = int(linear_maxiter)
    linear_iterations = 0
    linear_fallbacks = 0
    linear_factorization_s = 0.0
    linear_solve_s = 0.0
    linear_relative_residual = 0.0

    if model.free_idx.size == 0:
        return StationaryEQSResult(model.full_from_free(np.empty(0)), 0, 0.0)

    passive = (
        getattr(model, "flux_Hz_cm2", None) == 0.0
        or cfg.get("rate_loading", {}).get("deposited_charge_model") == "zero"
    )
    if passive:
        seed = model.initial_state() if initial_potential_V is None else np.asarray(
            initial_potential_V, dtype=float
        ).copy()
        if seed.shape != (model.N,) or not np.all(np.isfinite(seed)):
            raise ValueError("initial_potential_V must be finite and match the model")
        seed[model.fixed_idx] = model.fixed_V
        constrained = _solve_passive_floating_components(model, seed)
        if constrained is not None:
            return constrained

    if initial_potential_V is None and not passive and hasattr(model, "initial_state"):
        # The electrostatic seed exists even when the passive G matrix is
        # singular. The active Jacobian may still anchor the floating modes.
        initial_potential_V = model.initial_state()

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

    constraints = None
    target_charge = None
    first_deposition = evaluate(V, with_jacobian=True)
    # An opted-in binding certifies native local support but deliberately
    # does not materialize K. Structural kernels still come from the
    # independent native connectivity interface, for both polarities.
    kernel = getattr(first_deposition, "kernel", None)
    if not passive and (action is not None or delta_execution is not None or kernel is not None):
        constraints = _floating_charge_constraints(
            model, model.deposition_connectivity_kernels(V),
        )
        if constraints is not None:
            target_charge = constraints[1] @ V[model.free_idx]

    def charge_conserved(voltage):
        return constraints is None or np.allclose(
            constraints[1] @ voltage, target_charge, rtol=0.0, atol=1e-8,
        )

    floating_membership = _unconstrained_floating_membership(model, constraints)
    boundary_rhs = -(model.Gfb @ model.fixed_V)
    last_residual = float("inf")
    for iteration in range(1, max_iter + 1):
        vf = V[model.free_idx]
        deposition = (first_deposition if iteration == 1
                      else evaluate(V, with_jacobian=True))
        I = deposition.current_A
        F = model.Gff @ vf - boundary_rhs - I[model.free_idx]
        last_residual = float(np.max(np.abs(F))) if F.size else 0.0

        source_jacobian = (model.deposition_residual_jacobian(deposition)
                           if action is None and delta_execution is None
                           else deposition.residual_jacobian_S)
        _check_local_stationary_modes(floating_membership, source_jacobian, F, iteration)
        J = model.Gff + source_jacobian
        matrix, rhs = J, -F
        if constraints is not None:
            matrix, rhs = _augment_charge_constraints(
                J, -F, constraints, target_charge - constraints[1] @ vf,
            )
        try:
            linear_report = solve_sparse_system(
                matrix,
                rhs,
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
        except RuntimeError as error:
            raise StationarySolveError(
                "Newton linear solve failed", iteration=iteration,
                residual_inf_A=last_residual,
            ) from error
        delta = linear_report.solution[:vf.size]
        linear_iterations += linear_report.iterations
        linear_fallbacks += int(linear_report.fallback_used)
        linear_factorization_s += linear_report.factorization_s
        linear_solve_s += linear_report.solve_s
        linear_relative_residual = linear_report.relative_residual
        if np.any(~np.isfinite(delta)):
            raise RuntimeError("stationary EQS Newton step is non-finite")

        if np.max(np.abs(delta), initial=0.0) <= tol_V and newton_current_balanced(
            model.Gff, vf, boundary_rhs, I[model.free_idx], F
        ) and charge_conserved(vf):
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
            trial_deposition = evaluate(trial, with_jacobian=False)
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
        ) and charge_conserved(trial[model.free_idx]):
            return StationaryEQSResult(
                V.copy(), iteration, last_residual, linear_iterations,
                linear_fallbacks, linear_factorization_s, linear_solve_s,
                linear_relative_residual,
            )

    raise RuntimeError(
        f"stationary EQS Newton did not converge after {max_iter} iterations; "
        f"residual_inf_A={last_residual:.6e}"
    )
