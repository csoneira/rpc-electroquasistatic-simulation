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
        "--abstract-experiment", "direct_electrodes_2d",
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
    assert "direct_electrodes_2d__p0001" in result.stdout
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
    assert "Proceed? [Y/n]" in result.stdout
    assert "proposal run aborted; no fixed experiments were executed" in result.stderr
    assert not output.exists()
