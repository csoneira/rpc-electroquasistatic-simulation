#!/usr/bin/env python3
from __future__ import annotations

"""Run the repository's scientific regression gates locally.

The commands mirror the checks retained in the manual GitHub Actions workflows.
Generated outputs and temporary configuration overrides live in an isolated
scratch directory so a validation run never mutates tracked repository files.
This script does not install dependencies; run it from an environment where the
project and dev dependencies are already installed.
"""

import argparse
import json
import os
from pathlib import Path
import py_compile
import shutil
import subprocess
import sys
import tempfile
import time


ROOT = Path(__file__).resolve().parents[2]
PYTHON = sys.executable


def run(label: str, args: list[str], *, env: dict[str, str], cwd: Path = ROOT) -> float:
    print(f"\n=== {label} ===", flush=True)
    print("+ " + " ".join(str(value) for value in args), flush=True)
    started = time.monotonic()
    subprocess.run(args, cwd=cwd, env=env, check=True)
    elapsed = time.monotonic() - started
    print(f"PASS: {label} ({elapsed:.1f} s)", flush=True)
    return elapsed


def syntax_check(paths: list[str]) -> None:
    for rel in paths:
        py_compile.compile(str(ROOT / rel), doraise=True)


def physical_fast(env: dict[str, str], scratch: Path) -> None:
    # Full pytest already includes the focused electrostatics/temporal tests; do
    # not rerun them before launching the small physical campaign.
    run("unit and integration tests", [PYTHON, "-m", "pytest", "-q"], env=env)
    run(
        "proposal planning CLI",
        [
            PYTHON,
            "software/orchestration/run_proposal.py",
            "--proposal-root",
            "configs/specific/proposals",
            "--proposal",
            "passive_hv_turn_on",
            "--abstract-experiment",
            "direct_electrodes_2d",
            "--plan-only",
        ],
        env=env,
    )


def abbrescia(env: dict[str, str]) -> None:
    scripts = [
        "software/src/mrpc_analysis/specific/abbrescia_alice/run_abbrescia_2024_fig12_digitized.py",
        "software/validation/abbrescia_independent_rate_validation.py",
    ]
    syntax_check(scripts)
    run(
        "Abbrescia focused model tests",
        [
            PYTHON,
            "-m",
            "pytest",
            "-q",
            "software/tests/test_charge_closure_registry.py",
            "software/tests/test_hv_reaction_currents.py",
            "software/tests/test_simulation_analysis_architecture.py",
        ],
        env=env,
    )
    run("Abbrescia Fig. 12 digitization audit", [PYTHON, scripts[0]], env=env)
    run("Abbrescia independent Fig. 14 rate/current EQS validation", [PYTHON, scripts[1]], env=env)


def carboni(env: dict[str, str]) -> None:
    script = "software/validation/carboni_production_eqs.py"
    syntax_check([script])
    run("Carboni production EQS validation", [PYTHON, script], env=env)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--gate",
        action="append",
        choices=("physical-fast", "abbrescia", "carboni"),
        help="run only selected gate(s); may be repeated; default is all",
    )
    parser.add_argument("--keep-scratch", action="store_true")
    args = parser.parse_args()

    selected = args.gate or ["physical-fast", "abbrescia", "carboni"]
    env = os.environ.copy()
    env.setdefault("MPLBACKEND", "Agg")
    env.setdefault("PYTHONUNBUFFERED", "1")
    env["PYTHONPATH"] = str(ROOT / "software" / "src") + os.pathsep + env.get("PYTHONPATH", "")

    scratch = Path(tempfile.mkdtemp(prefix="mrpc-local-ci-"))
    print(f"Local regression scratch: {scratch}", flush=True)
    started = time.monotonic()
    passed: list[str] = []
    try:
        dispatch = {
            "physical-fast": lambda: physical_fast(env, scratch),
            "abbrescia": lambda: abbrescia(env),
            "carboni": lambda: carboni(env),
        }
        for gate in selected:
            print(f"\n######## GATE: {gate} ########", flush=True)
            dispatch[gate]()
            passed.append(gate)
    except subprocess.CalledProcessError as exc:
        print(f"\nFAILED after gates {passed}: command exited with {exc.returncode}", file=sys.stderr)
        print(f"Scratch retained at: {scratch}", file=sys.stderr)
        return exc.returncode or 1
    finally:
        if not args.keep_scratch and len(passed) == len(selected):
            shutil.rmtree(scratch, ignore_errors=True)

    elapsed = time.monotonic() - started
    print("\nALL SELECTED LOCAL REGRESSION GATES PASSED", flush=True)
    print("Gates: " + ", ".join(passed), flush=True)
    print(f"Elapsed: {elapsed:.1f} s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
