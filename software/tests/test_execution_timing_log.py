import csv
import json

import numpy as np
import pytest

from mrpc_sim.storage.timing_log import ExecutionTimingLog, TIMING_FIELDS


def test_timing_log_records_normalized_step_metrics_and_process_summary(tmp_path):
    path = tmp_path / "execution_timing.csv"
    context = {
        "proposal_id": "example",
        "run_id": "test-run",
        "point_id": "point-001",
        "dimension": "3D",
    }
    with ExecutionTimingLog(path, context) as log:
        log.write({
            "event": "model_build",
            "elapsed_s": 0.1,
            "details": {"unknowns": 1200, "free_unknowns": 1000},
        })
        log.write({
            "event": "solver_attempt",
            "step_index": 1,
            "elapsed_s": 0.02,
            "status": "accepted",
            "details": {
                "linear_solver": "base_preconditioned_gmres",
                "nonlinear_iterations": 2,
                "nonlinear_krylov_iterations": 3,
                "nonlinear_direct_fallbacks": 0,
                "nonlinear_linear_relative_residual": 1e-9,
            },
        })
        log.write({
            "event": "solver_attempt",
            "step_index": 2,
            "elapsed_s": 0.04,
            "status": "rejected_field_change",
            "details": {"linear_solver": "direct", "nonlinear_iterations": 1},
        })

    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)
        assert tuple(reader.fieldnames) == TIMING_FIELDS

    solver_rows = [row for row in rows if row["event"] == "solver_attempt"]
    assert solver_rows[0]["node_count"] == "1200"
    assert solver_rows[0]["free_unknown_count"] == "1000"
    assert float(solver_rows[0]["elapsed_s_per_1000_free_unknowns"]) == 0.02
    summary = next(row for row in rows if row["event"] == "point_profile_summary")
    assert int(summary["accepted_steps"]) == 1
    assert int(summary["rejected_attempts"]) == 1
    assert int(summary["newton_iterations"]) == 3
    assert int(summary["krylov_iterations"]) == 3
    assert int(summary["direct_fallbacks"]) == 0
    assert float(summary["max_linear_relative_residual"]) == 1e-9
    assert float(summary["median_step_s"]) == 0.02
    assert float(summary["p95_step_s"]) == 0.02
    assert float(summary["median_s_per_1000_free_unknowns"]) == 0.02
    assert float(summary["p95_s_per_1000_free_unknowns"]) == 0.02
    assert float(summary["rss_baseline_mib"]) > 0
    assert float(summary["peak_rss_mib"]) > 0
    assert float(summary["peak_rss_delta_mib"]) >= 0
    assert json.loads(summary["details_json"])["rss_measurement"].startswith("process high-water")


def test_timing_log_upgrades_existing_csv_schema(tmp_path):
    path = tmp_path / "execution_timing.csv"
    path.write_text(
        "proposal_id,run_id,event,elapsed_s,details_json\n"
        'example,old-run,model_build,0.1,"{""unknowns"":10}"\n',
        encoding="utf-8",
    )

    with ExecutionTimingLog(path, {"proposal_id": "example", "run_id": "new-run"}):
        pass

    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)
        assert tuple(reader.fieldnames) == TIMING_FIELDS
    assert rows[0]["run_id"] == "old-run"
    assert rows[0]["node_count"] == "10"
    assert rows[0]["free_unknown_count"] == ""
    assert rows[1]["event"] == "point_profile_summary"


def test_failed_solver_attempt_preserves_numpy_diagnostics_and_exception(tmp_path):
    path = tmp_path / "execution_timing.csv"
    with pytest.raises(RuntimeError, match="Newton line search failed"):
        with ExecutionTimingLog(path, {}) as log:
            try:
                raise RuntimeError("Newton line search failed")
            except RuntimeError as error:
                log.write({
                    "event": "solver_attempt",
                    "status": "solver_error",
                    "elapsed_s": 0.1,
                    "details": {
                        "error": str(error),
                        "nonlinear_iterations": np.int64(5),
                        "nonlinear_linear_residual_measured": np.bool_(True),
                        "nonlinear_linear_relative_residual": np.float32(0.125),
                        "implicit_advances": [{
                            "stage": "full", "status": "failed",
                            "solver": {"newton_converged_without_descent": np.bool_(False)},
                        }],
                    },
                })
                raise
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    attempt, summary = rows
    details = json.loads(attempt["details_json"])
    assert attempt["status"] == "solver_error"
    assert details["error"] == "Newton line search failed"
    assert details["implicit_advances"][0]["solver"]["newton_converged_without_descent"] is False
    assert details["nonlinear_linear_residual_measured"] is True
    assert details["nonlinear_iterations"] == 5
    assert float(summary["max_linear_relative_residual"]) == 0.125
    assert int(summary["rejected_attempts"]) == 1
    assert int(summary["newton_iterations"]) == 5
    assert summary["status"] == "exception"
