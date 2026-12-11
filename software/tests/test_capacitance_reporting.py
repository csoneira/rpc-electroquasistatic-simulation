"""Operation-local capacitance reports preserve work across refinement solves."""
import json

import numpy as np
import pytest

from mrpc_sim.stage1_run.step_2_eqs_evolution import linear_solver
from mrpc_sim.stage1_run.step_2_eqs_evolution.capacitance_reporting import (
    CapacitanceSolveHistory, CapacitanceSolveReport,
)
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import SlowRPCSimulation
from test_electrostatic_initialization import _extreme_graph
from test_planar_eqs_verification import planar_spec


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_split_refinement_reports_fallback_then_cached_solve(dimension, monkeypatch):
    point = planar_spec(dimension, 1)
    point.cfg[f"temporal{dimension.lower()}"]["newton"] = {
        "potential_representation": "split", "capacitance_solver": "jacobi_cg",
    }
    model = SlowRPCSimulation(point).model
    _extreme_graph(model)
    calls = []

    def fail_cg(matrix, rhs, **kwargs):
        calls.append(rhs.copy())
        kwargs["callback"](np.zeros_like(rhs))
        return np.zeros_like(rhs), 1

    monkeypatch.setattr(linear_solver, "cg", fail_cg)
    report = model.initial_split_state_report()
    details = report.diagnostics
    rows = details["capacitance_solves"]
    assert details["initial_refinements"] == 1
    assert details["initial_free_charge_certified"] is True
    assert details["capacitance_solve_count"] == len(rows) == 2
    assert len(calls) == 1
    assert [row["capacitance_used_solver"] for row in rows] == [
        "direct_fallback", "direct_fallback_cached",
    ]
    assert details["capacitance_used_solver"] == "direct_fallback_cached"
    assert details["capacitance_direct_fallback"] is True
    assert details["capacitance_cg_iterations"] == 1
    for key in ("capacitance_factorization_s", "capacitance_solve_s"):
        assert details[key] == sum(row.get(key, 0.) for row in rows)
    assert details["capacitance_max_backward_error_inf"] == max(
        row["capacitance_backward_error_inf"] for row in rows)
    assert not hasattr(model, "_last_capacitance_solver_timing")
    assert not hasattr(model, "_capacitance_factorization_s")
    before = json.dumps(dict(details), sort_keys=True)
    no_op = model.apply_operations_report(hv_scale=1., flux_scale=0., potential_V=report.state)
    assert no_op.state is report.state
    assert "capacitance_solves" not in no_op.diagnostics
    assert "capacitance_used_solver" not in no_op.diagnostics
    model.apply_operations(hv_scale=0., flux_scale=0.)
    zero = model.initial_split_state_report()
    assert "capacitance_solves" not in zero.diagnostics
    assert "capacitance_used_solver" not in zero.diagnostics
    assert json.dumps(dict(details), sort_keys=True) == before


def test_history_does_not_infer_work_or_discard_earlier_residual():
    first = CapacitanceSolveReport(np.ones(1), {
        "capacitance_relative_residual": 2e-10,
        "capacitance_cg_iterations": 3,
        "capacitance_direct_fallback": True,
    })
    second = CapacitanceSolveReport(np.ones(1), {
        "capacitance_relative_residual": 1e-12,
        "capacitance_direct_fallback": False,
    })
    reports = iter([first, second])
    history = CapacitanceSolveHistory(lambda rhs: next(reports))
    assert history.diagnostics() == {}
    history(np.ones(1))
    history(np.ones(1))
    details = history.diagnostics()
    assert details["capacitance_relative_residual"] == 1e-12
    assert details["capacitance_max_relative_residual"] == 2e-10
    assert details["capacitance_cg_iterations"] == 3
    assert details["capacitance_direct_fallback"] is True
    details["capacitance_solves"][0]["capacitance_cg_iterations"] = 99
    assert history.diagnostics()["capacitance_solves"][0]["capacitance_cg_iterations"] == 3
