"""High-contrast passive DC current calculation.

This is a current-only stationary API. It does not construct an EQS initial
state or preserve the capacitive charge of disconnected components. Keep the
reference and correction separate when evaluating branch currents.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.sparse import coo_matrix, triu
from scipy.sparse.csgraph import connected_components

from mrpc_sim.stage1_run.step_2_eqs_evolution.linear_solver import solve_sparse_system


@dataclass(frozen=True)
class PassiveDCCurrentResult:
    reference_V: np.ndarray
    correction_V: np.ndarray
    edge_from: np.ndarray
    edge_to: np.ndarray
    edge_current_A: np.ndarray
    nodal_current_A: np.ndarray
    fixed_idx: np.ndarray
    relative_kcl_error: float
    linear_relative_residual: float

    @property
    def terminal_current_A(self):
        return self.nodal_current_A[self.fixed_idx]


def edge_balance(n, u, v, weights, voltage, correction=None):
    """Sum pair currents using extended precision for the arithmetic."""
    potential = np.asarray(voltage, dtype=np.longdouble)
    difference = potential[u] - potential[v]
    if correction is not None:
        delta = np.asarray(correction, dtype=np.longdouble)
        difference += delta[u] - delta[v]
    current = np.asarray(weights, dtype=np.longdouble) * difference
    balances = np.zeros(n, dtype=np.longdouble)
    np.add.at(balances, u, current)
    np.add.at(balances, v, -current)
    return balances


def laplacian_edge_balance(matrix, voltage, correction=None):
    """Nodal balance from each undirected edge, avoiding diagonal cancellation.

    The input is a symmetric graph Laplacian. This intentionally uses its
    off-diagonal conductances/capacitances rather than the rounded row sums.
    It cannot recover differences already lost in the stored voltage.
    """
    voltage = np.asarray(voltage)
    if voltage.shape != (matrix.shape[0],) or matrix.shape[0] != matrix.shape[1]:
        raise ValueError("incompatible Laplacian voltage vector")
    if not np.all(np.isfinite(voltage)):
        raise ValueError("Laplacian voltage must be finite")
    if correction is not None:
        correction = np.asarray(correction)
        if correction.shape != voltage.shape or not np.all(np.isfinite(correction)):
            raise ValueError("Laplacian correction must be finite and match voltage")
    edges = triu(matrix, k=1, format="coo")
    if np.any(edges.data > 0) or not np.all(np.isfinite(edges.data)):
        raise ValueError("expected finite nonnegative graph edge weights")
    keep = edges.data < 0
    return edge_balance(matrix.shape[0], edges.row[keep], edges.col[keep],
                        -edges.data[keep], voltage, correction)


def measures(balances, fixed, fixed_voltage):
    free = np.ones(balances.size, dtype=bool)
    free[fixed] = False
    return {
        "max_free_edge_imbalance_A": float(np.max(np.abs(balances[free]), initial=0.0)),
        "positive_terminal_A": float(balances[fixed[fixed_voltage > 0]].sum()),
        "return_terminal_A": float(balances[fixed[fixed_voltage <= 0]].sum()),
    }


def terminal_connected_free(n, u, v, fixed):
    graph = coo_matrix((np.ones(u.size), (u, v)), shape=(n, n))
    _, component = connected_components(graph, directed=False)
    anchored = np.flatnonzero(np.isin(component, component[fixed]))
    return np.setdiff1d(anchored, fixed)


def laplacian(n, a, b, values):
    return coo_matrix((np.r_[values, values, -values, -values],
                       (np.r_[a, b, a, b], np.r_[a, b, b, a])),
                      shape=(n, n)).tocsc()


def solve_split_voltage_currents(n, u, v, weights, fixed, fixed_voltage, reference,
                                 *, current_rtol=1e-6, current_atol_A=1e-30):
    """Solve the original finite-conductance edge network in split coordinates.

    Floating, terminal-disconnected passive components carry zero DC current;
    their voltage is set to an arbitrary constant, not a physical charge state.
    The reference is solely a numerical coordinate choice.
    """
    indices = tuple(np.asarray(a) for a in (u, v, fixed))
    if any(a.size and a.dtype.kind not in "iu" for a in indices):
        raise ValueError("passive DC node indices must be integers")
    # Check bounds before casting so out-of-range unsigned indices cannot wrap.
    if any(np.any((a < 0) | (a >= n)) for a in indices):
        raise ValueError("passive DC node indices are out of range")
    u, v, fixed = (a.astype(np.intp, copy=False) for a in indices)
    weights, fixed_voltage, reference = (np.asarray(a, dtype=float)
                                         for a in (weights, fixed_voltage, reference))
    if (u.ndim != 1 or v.shape != u.shape or weights.shape != u.shape
            or fixed.ndim != 1 or fixed_voltage.shape != fixed.shape
            or reference.shape != (n,) or not fixed.size
            or np.unique(fixed).size != fixed.size
            or np.any(u == v) or np.any(weights <= 0)
            or not all(np.all(np.isfinite(a)) for a in (weights, fixed_voltage, reference))
            or not np.isfinite(current_rtol) or not 0 < current_rtol < 1
            or not np.isfinite(current_atol_A) or current_atol_A < 0):
        raise ValueError("invalid passive DC network or tolerances")
    if not np.array_equal(reference[fixed], fixed_voltage):
        raise ValueError("the reference must satisfy the prescribed voltages")
    free = terminal_connected_free(n, u, v, fixed)
    connected = np.r_[fixed, free]
    reference = reference.copy()
    reference[np.setdiff1d(np.arange(n), connected)] = 0.0
    correction = np.zeros(n)
    linear_residual = 0.0
    if free.size:
        matrix = laplacian(n, u, v, weights)[free, :][:, free]
        rhs = -np.asarray(edge_balance(n, u, v, weights, reference)[free], dtype=float)
        if np.any(rhs):
            report = solve_sparse_system(matrix, rhs)
            correction[free] = report.solution
            linear_residual = report.relative_residual
    delta = np.asarray(reference, dtype=np.longdouble)
    small = np.asarray(correction, dtype=np.longdouble)
    currents = np.asarray(weights, dtype=np.longdouble) * (
        (delta[u] - delta[v]) + (small[u] - small[v])
    )
    balance = edge_balance(n, u, v, weights, reference, correction)
    scale = np.zeros(n, dtype=np.longdouble)
    np.add.at(scale, u, np.abs(currents))
    np.add.at(scale, v, np.abs(currents))
    all_free = np.setdiff1d(np.arange(n), fixed)
    terminal_scale = np.abs(balance[fixed]).sum()
    local_limit = current_atol_A + current_rtol * scale[all_free]
    terminal_limit = current_atol_A + current_rtol * terminal_scale
    if (not np.all(np.isfinite(currents)) or not np.all(np.isfinite(balance))
            or np.any(np.abs(balance[all_free]) > local_limit)
            or abs(balance[fixed].sum()) > terminal_limit):
        raise RuntimeError("split-voltage passive DC solution failed physical current balance")
    relative = float(max(
        np.max(np.abs(balance[all_free]) / np.maximum(scale[all_free], 1e-300), initial=0.0),
        abs(balance[fixed].sum()) / max(terminal_scale, 1e-300),
    ))
    return PassiveDCCurrentResult(reference, correction, u, v, currents,
                                  balance, fixed, relative, linear_residual)


def solve_finite_lead(n, u, v, weights, fixed, fixed_voltage, reference):
    """Compatibility summary for the spatial benchmark."""
    solved = solve_split_voltage_currents(n, u, v, weights, fixed, fixed_voltage, reference)
    return measures(solved.nodal_current_A, fixed, fixed_voltage) | {
        "linear_relative_residual": solved.linear_relative_residual,
        "max_voltage_correction_V": float(np.max(np.abs(solved.correction_V))),
    }


def solve_passive_dc_currents(model, reference_V, *, current_rtol=1e-6,
                              current_atol_A=1e-30):
    """Evaluate passive stationary currents on a production EQS network.

    A reference satisfying the terminal voltages is required (for example
    from an ideal-conductor reduced network). No conductivity is modified.
    The result is not a charge-conserving electrostatic state and must not
    be used to initialize a transient. Active deposition is unsupported.
    """
    if getattr(model, "_flux_Hz_cm2", None) != 0.0:
        raise ValueError("passive DC current solve requires zero irradiation")
    edges = triu(model.G, k=1, format="coo")
    if np.any(edges.data > 0) or not np.all(np.isfinite(edges.data)):
        raise ValueError("expected a finite conductance graph Laplacian")
    keep = edges.data < 0
    return solve_split_voltage_currents(
        model.N, edges.row[keep], edges.col[keep], -edges.data[keep],
        model.fixed_idx, model.fixed_V, reference_V,
        current_rtol=current_rtol, current_atol_A=current_atol_A,
    )
