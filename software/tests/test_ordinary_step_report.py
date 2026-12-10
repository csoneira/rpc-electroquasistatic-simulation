"""Ordinary EQS advancement reports are explicit, local and nonintrusive."""
import csv
import json

import numpy as np
import pytest

from mrpc_sim.backends.api import ImplicitStepFailure
from mrpc_sim.stage1_run.step_2_eqs_evolution import (
    spatial_model_2d_linear_solver, spatial_model_3d,
)
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import SlowRPCSimulation
from mrpc_sim.storage.timing_log import ExecutionTimingLog
from test_planar_eqs_verification import planar_model, planar_spec


@pytest.mark.parametrize("dimension", ["2D", "3D"])
@pytest.mark.parametrize("active", [False, True])
def test_report_matches_voltage_only_step_and_retains_own_diagnostics(dimension, active):
    model = planar_model(dimension, 2, active=active)
    initial = model.initial_state()
    expected = model.implicit_step(initial, 0.0001)
    report = model.implicit_step_report(initial, 0.0001)
    np.testing.assert_array_equal(report.potential_V, expected)
    diagnostics = dict(report.diagnostics)
    assert diagnostics
    model.implicit_step_report(initial, 0.0002)
    assert dict(report.diagnostics) == diagnostics
    assert not hasattr(model, "_last_step_timing")
    with pytest.raises(TypeError):
        report.diagnostics["nonlinear_iterations"] = 99
    if active:
        assert diagnostics["nonlinear_iterations"] > 0
        assert diagnostics["nonlinear_linear_residual_measured"] is True
    else:
        assert "linear_relative_residual" in diagnostics


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_driver_reports_actual_ordinary_linear_work(dimension, tmp_path, monkeypatch):
    point = planar_spec(dimension, 2, active=True)
    temporal = point.cfg[f"temporal{dimension.lower()}"]
    temporal["adaptive_time"] = dict(dt_initial_s=0.0001, dt_min_s=0.0001, dt_max_s=0.0001)
    temporal["newton"] = {"linear_solver": "direct"}
    reference = SlowRPCSimulation(point).run_transient(end_time_s=0.0001)
    module = spatial_model_2d_linear_solver if dimension == "2D" else spatial_model_3d
    linear_reports = []
    original = module.solve_sparse_system

    def capture(*args, **kwargs):
        report = original(*args, **kwargs)
        linear_reports.append(report)
        return report

    monkeypatch.setattr(module, "solve_sparse_system", capture)
    path = tmp_path / "timing.csv"
    with ExecutionTimingLog(path, {}) as log:
        result = SlowRPCSimulation(point).run_transient(end_time_s=0.0001, timing_callback=log.write)
    assert result.completed
    np.testing.assert_array_equal(result.V, reference.V)
    with path.open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    attempts = [row for row in rows if row["event"] == "solver_attempt"]
    assert len(attempts) == 1 and attempts[0]["status"] == "accepted"
    details = json.loads(attempts[0]["details_json"])
    assert [a["stage"] for a in details["implicit_advances"]] == ["full", "first_half", "second_half"]
    assert all(a["status"] == "completed" for a in details["implicit_advances"])
    assert details["nonlinear_iterations"] == len(linear_reports) > 0
    assert details["nonlinear_linear_relative_residual"] == max(r.relative_residual for r in linear_reports)
    summary = next(row for row in rows if row["event"] == "point_profile_summary")
    assert int(summary["newton_iterations"]) == len(linear_reports)
    assert float(summary["max_linear_relative_residual"]) == details["nonlinear_linear_relative_residual"]


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_failed_report_does_not_inherit_successful_residual(dimension, monkeypatch):
    model = planar_model(dimension, 2, active=True)
    initial = model.initial_state()
    report = model.implicit_step_report(initial, 0.0001)
    assert report.diagnostics["nonlinear_linear_residual_measured"] is True
    module = spatial_model_2d_linear_solver if dimension == "2D" else spatial_model_3d

    def fail(*args, **kwargs):
        raise RuntimeError("deliberate linear failure")

    monkeypatch.setattr(module, "solve_sparse_system", fail)
    with pytest.raises(ImplicitStepFailure, match="deliberate linear failure") as caught:
        model.implicit_step_report(initial, 0.0001)
    assert caught.value.diagnostics["nonlinear_iterations"] == 1
    assert "nonlinear_linear_relative_residual" not in caught.value.diagnostics
    assert not hasattr(caught.value, "potential_V")
    assert report.diagnostics["nonlinear_linear_residual_measured"] is True
