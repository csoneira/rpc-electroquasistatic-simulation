from __future__ import annotations

from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
LAUNCHER = ROOT / "software" / "orchestration" / "run_proposal.py"
PROPOSAL_ROOT = ROOT / "configs" / "specific" / "proposals"


def _run(*args: str, input_text: str | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(LAUNCHER), *args],
        cwd=ROOT,
        input=input_text,
        text=True,
        capture_output=True,
        check=False,
    )


def _selected_experiment_args() -> tuple[str, ...]:
    return (
        "--proposal-root", str(PROPOSAL_ROOT),
        "--proposal", "passive_hv_turn_on",
        "--abstract-experiment", "direct_electrodes",
    )


def test_canonical_launcher_lists_discovered_proposals_without_execution():
    result = _run("--proposal-root", str(PROPOSAL_ROOT), "--list")
    assert result.returncode == 0, result.stderr
    assert "passive_hv_turn_on:" in result.stdout
    assert "lippmann_riegler:" in result.stdout


def test_canonical_launcher_plan_only_does_not_write_run(tmp_path: Path):
    output = tmp_path / "must_not_exist"
    result = _run(
        *_selected_experiment_args(), "--plan-only", "--output", str(output)
    )
    assert result.returncode == 0, result.stderr
    assert "proposal: passive_hv_turn_on" in result.stdout
    assert "direct_electrodes__p0001" in result.stdout
    assert "numerical policy:" in result.stdout
    assert "plan-only: no simulation executed and no output written" in result.stdout
    assert not output.exists()


def test_canonical_launcher_confirmation_can_abort_before_writing(tmp_path: Path):
    output = tmp_path / "must_not_exist"
    result = _run(
        *_selected_experiment_args(), "--ask-for-confirm", "--output", str(output),
        input_text="n\n",
    )
    assert result.returncode == 1, result.stderr
    assert "Proceed? [y/N]" in result.stdout
    assert "proposal run aborted; no fixed experiments were executed" in result.stderr
    assert not output.exists()


def _active_disk_args(dimension: str) -> tuple[str, ...]:
    return (
        "--proposal-root", str(PROPOSAL_ROOT),
        "--proposal", "disk_spacer_active_solver_assessment",
        "--abstract-experiment", "disk_spacers_direct",
        "--dimension", dimension,
    )


def test_native_2d_runtime_budget_preserves_physical_target(tmp_path: Path):
    output = tmp_path / "must_not_exist"
    result = _run(*_active_disk_args("2D"), "--plan-only", "--output", str(output))
    assert result.returncode == 0, result.stderr
    assert "stop: up to 180 wall-clock s per launch; physical target: fixed time 11000 s" in result.stdout
    assert "simulated safety horizon 11000 s" in result.stdout
    assert not output.exists()


def test_explicit_wall_budget_overrides_native_2d_budget(tmp_path: Path):
    output = tmp_path / "must_not_exist"
    result = _run(*_active_disk_args("2D"), "--stop-after-wall-seconds", "42",
                  "--plan-only", "--output", str(output))
    assert result.returncode == 0, result.stderr
    assert "stop: up to 42 wall-clock s per launch; physical target: fixed time 11000 s" in result.stdout
    assert not output.exists()


def test_explicit_step_limit_overrides_native_2d_budget(tmp_path: Path):
    output = tmp_path / "must_not_exist"
    result = _run(*_active_disk_args("2D"), "--stop-after-steps", "0",
                  "--plan-only", "--output", str(output))
    assert result.returncode == 0, result.stderr
    assert "stop: 0 accepted superstep(s), safety horizon 11000 s" in result.stdout
    assert not output.exists()


def test_native_3d_runtime_budget_preserved(tmp_path: Path):
    output = tmp_path / "must_not_exist"
    result = _run(*_active_disk_args("3D"), "--plan-only", "--output", str(output))
    assert result.returncode == 0, result.stderr
    assert "stop: up to 180 wall-clock s per launch; physical target: fixed time 11000 s" in result.stdout
    assert not output.exists()



def test_resume_cli_requires_explicit_target():
    result = _run(*_selected_experiment_args(), "--resume", "--yes")
    assert result.returncode == 2
    assert "--resume requires an explicit --output or --run-id" in result.stderr


def test_make_resume_requires_explicit_target():
    import os
    import shutil
    import pytest
    if shutil.which("make") is None:
        pytest.skip("GNU Make is not available")
    env = {k: v for k, v in os.environ.items()
           if k not in {"RUN", "PROPOSAL_RUN_DIR", "MAKEFLAGS", "MAKEOVERRIDES"}}
    result = subprocess.run(["make", "-n", "proposal-resume"], cwd=ROOT,
                            env=env, text=True, capture_output=True)
    assert result.returncode != 0
    assert "proposal-resume requires explicit RUN or PROPOSAL_RUN_DIR" in result.stderr
    explicit = subprocess.run(["make", "-n", "proposal-resume", "RUN=known-run"],
                              cwd=ROOT, env=env, text=True, capture_output=True)
    assert explicit.returncode == 0, explicit.stderr
    assert "--resume" in explicit.stdout and "known-run" in explicit.stdout


def test_cli_refuses_run_id_path_expression():
    result = _run(*_selected_experiment_args(), "--run-id", "../escape", "--plan-only")
    assert result.returncode == 2
    assert "run ID must be a non-empty single path component" in result.stderr


def test_user_example_plan_is_discoverable_and_non_evolving(tmp_path: Path):
    proposal = "example_01_rpc_irradiation"
    listing = _run("--proposal-root", str(PROPOSAL_ROOT), "--list")
    assert listing.returncode == 0, listing.stderr
    assert f"{proposal}:" in listing.stdout
    output = tmp_path / "must_not_exist"
    for dimension in ("2D", "all"):
        result = _run("--proposal-root", str(PROPOSAL_ROOT), "--proposal", proposal,
                      "--dimension", dimension, "--plan-only", "--output", str(output))
        assert result.returncode == 0, result.stderr
        assert f"proposal: {proposal}" in result.stdout
        assert "planar_rpc_2d__p0001" in result.stdout
        assert "planar_rpc_2d__p0002" not in result.stdout
        assert "200 s" in result.stdout
        assert "plan-only: no simulation executed and no output written" in result.stdout
        assert not output.exists()
