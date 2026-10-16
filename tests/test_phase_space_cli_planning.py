from __future__ import annotations

from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
LAUNCHER = ROOT / "scripts" / "01_phase_space" / "run_phase_space_region.py"


def _run(*args: str, input_text: str | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(LAUNCHER), *args],
        cwd=ROOT,
        input=input_text,
        text=True,
        capture_output=True,
        check=False,
    )


def test_canonical_launcher_lists_catalog_regions_without_execution():
    result = _run("--list")

    assert result.returncode == 0, result.stderr
    assert "test_physics_fast: 1 points" in result.stdout
    assert "rate_test: 28 points" in result.stdout


def test_canonical_launcher_plan_only_does_not_write_campaign(tmp_path: Path):
    output = tmp_path / "must_not_exist"
    result = _run(
        "--scan",
        "test_physics_fast",
        "--plan-only",
        "--output",
        str(output),
    )

    assert result.returncode == 0, result.stderr
    assert "region: test_physics_fast" in result.stdout
    assert "p0001" in result.stdout
    assert "numerical policy:" in result.stdout
    assert "plan-only: no simulation executed and no output written" in result.stdout
    assert not output.exists()


def test_canonical_launcher_dry_run_does_not_write_campaign(tmp_path: Path):
    output = tmp_path / "must_not_exist"
    result = _run(
        "--scan",
        "test_physics_fast",
        "--dry-run",
        "--output",
        str(output),
    )

    assert result.returncode == 0, result.stderr
    assert "dry-run: no simulation executed and no output written" in result.stdout
    assert not output.exists()


def test_canonical_launcher_confirmation_can_abort_before_writing(tmp_path: Path):
    output = tmp_path / "must_not_exist"
    result = _run(
        "--scan",
        "test_physics_fast",
        "--ask-for-confirm",
        "--output",
        str(output),
        input_text="n\n",
    )

    assert result.returncode == 0, result.stderr
    assert "Proceed? [Y/n]" in result.stdout
    assert "Simulation aborted; no phase-space points were executed." in result.stdout
    assert not output.exists()
