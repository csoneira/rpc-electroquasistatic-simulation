"""End-user Example 01 doubles as a portable stored-result integration test."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
REFERENCE = ROOT / "results" / "example_01_rpc_irradiation" / "reference"
POINT = "planar_rpc_2d__p0001"


def _hashes(run):
    return {
        p.relative_to(run).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in run.rglob("*")
        if p.is_file() and "analysis" not in p.relative_to(run).parts
    }


def test_example_reference_analysis_is_portable_and_read_only(tmp_path):
    run = tmp_path / "relocated-reference"
    # Local users may already have generated analysis in the example directory.
    shutil.copytree(REFERENCE, run, ignore=shutil.ignore_patterns("analysis"))
    before = _hashes(run)
    region = json.loads((run / "region_manifest.json").read_text())
    manifest_path = run / "points" / POINT / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    assert region["proposal_id"] == "example_01_rpc_irradiation"
    assert region["point_order"] == [POINT]
    assert region["execution"]["status"] == "completed"
    assert manifest["execution"]["completed"] is True
    assert manifest["execution"]["stop_reason"] == "fixed_time_reached"
    assert len(before) == 6
    for name, digest in manifest["payload_sha256"].items():
        assert before[f"points/{POINT}/{name}"] == digest
    env = {**os.environ, "PYTHONPATH": str(ROOT / "software" / "src"),
           "MPLBACKEND": "Agg"}
    result = subprocess.run(
        [sys.executable, str(ROOT / "software/orchestration/analyze_proposal.py"),
         str(run)], cwd=tmp_path, env=env, text=True, capture_output=True,
        timeout=45,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "No simulation was executed." in result.stdout
    assert "requested field exceeds a contributing" not in result.stderr
    assert _hashes(run) == before
    product = run / "analysis" / "common" / "points" / POINT
    closure = json.loads((product / "charge_closure.json").read_text())
    assert closure["accepted_state_coverage_source"] == "accepted_potential_history"
    assert closure["field_above_support_accepted_state_samples"] == 0
    assert closure["field_below_support_accepted_state_samples"] == 0
    assert not closure["extrapolation_observed"]
    assert (run / "analysis" / "final-state" / "summary.csv").is_file()
