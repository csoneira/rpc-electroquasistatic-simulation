#!/usr/bin/env python3
"""Compare DC edge-current balance with an ideal-conductor feed approximation.

This is a diagnostic of the small spatial pilot, not a production solver.
High-conductance connected components are set equipotential in the
reduced network. Terminal currents are evaluated across each reduced
component's boundary rather than from tiny voltage drops along the lead.
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix, triu
from scipy.sparse.csgraph import connected_components
from scipy.sparse.linalg import splu

from mrpc_sim.stage1_run.step_2_eqs_evolution.linear_solver import solve_sparse_system
from spatial_verification import FACTORS, build_pilot_model, points


def edge_balance(n, u, v, weights, voltage):
    """Sum pair currents using extended precision for the arithmetic."""
    potential = np.asarray(voltage, dtype=np.longdouble)
    current = np.asarray(weights, dtype=np.longdouble) * (potential[u] - potential[v])
    balances = np.zeros(n, dtype=np.longdouble)
    np.add.at(balances, u, current)
    np.add.at(balances, v, -current)
    return balances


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


def diagnose(model, threshold, u, v, weights):
    short = weights >= threshold
    graph = coo_matrix((np.ones(short.sum()), (u[short], v[short])),
                       shape=(model.N, model.N))
    n, groups = connected_components(graph, directed=False)
    fixed_voltages = {}
    for node, voltage in zip(model.fixed_idx, model.fixed_V):
        group = groups[node]
        if fixed_voltages.setdefault(group, voltage) != voltage:
            raise RuntimeError("contraction would short unequal prescribed voltages")
    fixed = np.array(sorted(fixed_voltages))
    fixed_voltage = np.array([fixed_voltages[group] for group in fixed])
    a, b = groups[u], groups[v]
    external = a != b
    a, b, values = a[external], b[external], weights[external]
    free = terminal_connected_free(n, a, b, fixed)
    matrix = coo_matrix((np.r_[values, values, -values, -values],
                         (np.r_[a, b, a, b], np.r_[a, b, b, a])),
                        shape=(n, n)).tocsc()
    rhs = -(matrix[free, :][:, fixed] @ fixed_voltage)
    report = solve_sparse_system(matrix[free, :][:, free], rhs)
    # Floating components have zero DC edge current at any constant voltage.
    voltage = np.zeros(n)
    voltage[fixed] = fixed_voltage
    voltage[free] = report.solution
    balance = edge_balance(n, a, b, values, voltage)
    return {
        "mode": "ideal_conductor", "short_threshold_S": threshold,
        "node_count": n, "shorted_edges": int(short.sum()),
        "max_remaining_edge_S": float(values.max(initial=0)),
        "linear_relative_residual": report.relative_residual,
        **measures(balance, fixed, fixed_voltage),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    name, point = next(points())
    assert name == "external_feed"
    rows = []
    for factor in FACTORS:
        model = build_pilot_model(point, factor, exterior_padding_mm=0.0)
        edges = triu(model.G, k=1, format="coo")
        keep = edges.data < 0
        u, v, weights = edges.row[keep], edges.col[keep], -edges.data[keep]
        if factor == FACTORS[0]:
            # Inspect the unchecked LU candidate once to locate the source
            # of the production rejection. Do not treat it as a valid solve.
            fixed = model.fixed_idx
            free = terminal_connected_free(model.N, u, v, fixed)
            matrix = model.G[free, :][:, free]
            rhs = -(model.G[free, :][:, fixed] @ model.fixed_V)
            row = {
                "mesh_factor": factor, "mode": "unchecked_finite_lead",
                "node_count": model.N,
            }
            try:
                voltage = np.zeros(model.N)
                voltage[fixed] = model.fixed_V
                voltage[free] = splu(matrix, permc_spec="MMD_AT_PLUS_A").solve(rhs)
            except RuntimeError as error:
                row["error"] = str(error)
            else:
                row["linear_relative_residual"] = (
                    np.linalg.norm(matrix @ voltage[free] - rhs) / np.linalg.norm(rhs)
                )
                balance = edge_balance(model.N, u, v, weights, voltage)
                row.update(measures(balance, fixed, model.fixed_V))
            rows.append(row)
        for threshold in (1e-4, 1e-2, 1.0):
            rows.append({"mesh_factor": factor, **diagnose(model, threshold, u, v, weights)})
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="") as stream:
        fields = list(dict.fromkeys(key for row in rows for key in row))
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
