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


ROOT = Path(__file__).resolve().parents[1]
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
    campaign_root = scratch / "physical-fast"
    run(
        "fresh 300 s PHYSICAL FAST canonical campaign",
        [
            PYTHON,
            "scripts/01_phase_space/run_phase_space_region.py",
            "--scan",
            "test_physics_fast",
            "--output",
            str(campaign_root),
        ],
        env=env,
    )
    run(
        "PHYSICAL FAST canonical-campaign invariants",
        [PYTHON, "tools/check_physics_fast_campaign.py", str(campaign_root)],
        env=env,
    )


def spacer_k(env: dict[str, str], scratch: Path) -> None:
    """Run the historical K-width probe without modifying the checkout.

    The study intentionally keeps its original relative paths. Running it from
    a temporary working directory lets this gate provide a temporary
    ``configs/default.json`` while its relative ``artifacts/`` output also lands
    in scratch.
    """

    cfg = json.loads((ROOT / "configs/default.json").read_text(encoding="utf-8"))
    ctl = cfg["temporal2d"]["adaptive_time"]
    ctl.update(
        {
            "dt_min_s": 0.01,
            "dt_initial_s": 0.5,
            "dt_max_s": 300.0,
            "growth_factor": 5.0,
            "shrink_factor": 0.5,
            "max_gap_field_change_fraction": 0.20,
            "grow_below_fraction": 0.20,
        }
    )

    workspace = scratch / "spacer-k"
    config_dir = workspace / "configs"
    config_dir.mkdir(parents=True, exist_ok=True)
    (config_dir / "default.json").write_text(
        json.dumps(cfg, indent=2) + "\n",
        encoding="utf-8",
    )

    run(
        "finite-width versus diagonal K sensitivity",
        [PYTHON, str(ROOT / "scripts/studies/compare_spacer_k_width_vs_diagonal.py")],
        env=env,
        cwd=workspace,
    )


def long_time(env: dict[str, str], scratch: Path) -> None:
    out = scratch / "long_time" / "highR_cos_staggered_disk_long_time_probe.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    run(
        "accelerated matched long-time bulk leakage probe",
        [
            PYTHON,
            "legacy/compare_bulk_leakage_long_time.py",
            "--end-time-s",
            "1000000",
            "--dt-max-s",
            "5000",
            "--out",
            str(out),
        ],
        env=env,
    )


def mondal(env: dict[str, str]) -> None:
    scripts = [
        "scripts/validation/run_mondal_2022_gifpp.py",
        "scripts/validation/run_mondal_2022_qe_closures.py",
        "scripts/validation/run_mondal_2022_current_anchored_gamma.py",
        "scripts/validation/run_mondal_2022_bandwidth_diagnostic.py",
    ]
    syntax_check(scripts)
    run(
        "Mondal focused model tests",
        [
            PYTHON,
            "-m",
            "pytest",
            "-q",
            "tests/test_charge_closure_registry.py",
            "tests/test_hv_reaction_currents.py",
            "tests/test_lippmann_riegler_lut.py",
            "tests/test_simulation_analysis_architecture.py",
        ],
        env=env,
    )
    labels = [
        "Mondal baseline scan",
        "Mondal field-dependent q(E) closures",
        "Mondal independent-current-anchored gamma",
        "Mondal electronics-throughput diagnostic",
    ]
    for label, script in zip(labels, scripts):
        run(label, [PYTHON, script], env=env)


def abbrescia(env: dict[str, str]) -> None:
    scripts = [
        "scripts/validation/run_abbrescia_2024_fig12_digitized.py",
        "scripts/validation/run_abbrescia_2024_independent_rate_validation.py",
    ]
    syntax_check(scripts)
    run(
        "Abbrescia focused model tests",
        [
            PYTHON,
            "-m",
            "pytest",
            "-q",
            "tests/test_charge_closure_registry.py",
            "tests/test_hv_reaction_currents.py",
            "tests/test_simulation_analysis_architecture.py",
        ],
        env=env,
    )
    run("Abbrescia Fig. 12 digitization audit", [PYTHON, scripts[0]], env=env)
    run("Abbrescia independent Fig. 14 rate/current EQS validation", [PYTHON, scripts[1]], env=env)


def carboni(env: dict[str, str]) -> None:
    script = "scripts/validation/run_carboni_production_eqs.py"
    syntax_check([script])
    run("Carboni production EQS validation", [PYTHON, script], env=env)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--gate",
        action="append",
        choices=("physical-fast", "spacer-k", "long-time", "mondal", "abbrescia", "carboni"),
        help="run only selected gate(s); may be repeated; default is all",
    )
    parser.add_argument("--keep-scratch", action="store_true")
    args = parser.parse_args()

    selected = args.gate or ["physical-fast", "spacer-k", "long-time", "mondal", "abbrescia", "carboni"]
    env = os.environ.copy()
    env.setdefault("MPLBACKEND", "Agg")
    env.setdefault("PYTHONUNBUFFERED", "1")
    env["PYTHONPATH"] = str(ROOT / "src") + os.pathsep + env.get("PYTHONPATH", "")

    scratch = Path(tempfile.mkdtemp(prefix="mrpc-local-ci-"))
    print(f"Local regression scratch: {scratch}", flush=True)
    started = time.monotonic()
    passed: list[str] = []
    try:
        dispatch = {
            "physical-fast": lambda: physical_fast(env, scratch),
            "spacer-k": lambda: spacer_k(env, scratch),
            "long-time": lambda: long_time(env, scratch),
            "mondal": lambda: mondal(env),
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
