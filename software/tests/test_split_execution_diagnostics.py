"""Actual split-solver diagnostics survive the adaptive driver and timing store."""
import csv
import json

import numpy as np
import pytest

from mrpc_sim.stage1_run.step_2_eqs_evolution import split_eqs
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import SlowRPCSimulation
from mrpc_sim.storage.timing_log import ExecutionTimingLog
from test_planar_eqs_verification import planar_spec


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_split_completed_advances_report_measured_work_and_balance(dimension, tmp_path, monkeypatch):
    point = planar_spec(dimension, 2, active=True)
    temporal = point.cfg[f"temporal{dimension.lower()}"]
    temporal["newton"] = {"potential_representation": "split"}
    temporal["adaptive_time"] = dict(dt_initial_s=0.0001, dt_min_s=0.0001, dt_max_s=0.0001)
    reference = SlowRPCSimulation(point).run_transient(end_time_s=0.0001)
    linear_reports = []
    original = split_eqs.solve_sparse_system

    def capture(*args, **kwargs):
        report = original(*args, **kwargs)
        linear_reports.append(report)
        return report

    monkeypatch.setattr(split_eqs, "solve_sparse_system", capture)
    path = tmp_path / "timing.csv"
    with ExecutionTimingLog(path, {}) as log:
        result = SlowRPCSimulation(point).run_transient(end_time_s=0.0001, timing_callback=log.write)
    assert result.completed
    np.testing.assert_array_equal(result.potential_reference_V, reference.potential_reference_V)
    np.testing.assert_array_equal(result.potential_correction_V, reference.potential_correction_V)
    with path.open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    attempts = [row for row in rows if row["event"] == "solver_attempt"]
    assert len(attempts) == 1 and attempts[0]["status"] == "accepted"
    details = json.loads(attempts[0]["details_json"])
    advances = details["implicit_advances"]
    assert [a["stage"] for a in advances] == ["full", "first_half", "second_half"]
    assert all(a["status"] == "completed" for a in advances)
    assert details["nonlinear_iterations"] == len(linear_reports) > 0
    assert details["nonlinear_krylov_iterations"] == sum(r.iterations for r in linear_reports)
    assert details["nonlinear_direct_fallbacks"] == sum(r.fallback_used for r in linear_reports)
    assert details["nonlinear_linear_relative_residual"] == max(r.relative_residual for r in linear_reports)
    for name in ("split_free_residual_inf_A", "split_max_normalized_current_error"):
        assert details[name] == max(a["solver"][name] for a in advances)
        assert np.isfinite(details[name])
    assert 0 <= details["split_max_normalized_current_error"] <= 1
    summary = next(row for row in rows if row["event"] == "point_profile_summary")
    assert int(summary["newton_iterations"]) == len(linear_reports)
    assert float(summary["max_linear_relative_residual"]) == details["nonlinear_linear_relative_residual"]
