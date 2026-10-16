#!/usr/bin/env python3
from __future__ import annotations

"""Plan or execute a catalog-defined phase-space region.

This is the canonical campaign launcher. It expands physical points, resolves
recording requirements, advances each point through ``mrpc_sim.simulation``, and
persists raw primitive outputs. Scientific analysis remains a separate downstream
step.

Examples:

  python scripts/01_phase_space/run_phase_space_region.py --list
  python scripts/01_phase_space/run_phase_space_region.py --scan rate_test --plan-only
  python scripts/01_phase_space/run_phase_space_region.py --scan rate_test --dry-run
  python scripts/01_phase_space/run_phase_space_region.py --scan rate_test --ask-for-confirm
  python scripts/01_phase_space/run_phase_space_region.py --scan rate_test
  python scripts/01_phase_space/run_phase_space_region.py --scan rate_test --resume
"""

import argparse
import json
from pathlib import Path
import sys

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))

from mrpc_analysis.requirements import ANALYSIS_REQUIREMENTS, requirements_for_analyses
from mrpc_sim.campaign import execute_scan_plan_to_store
from mrpc_sim.scan_region import build_scan_region_plan, list_scan_region_summaries
from mrpc_sim.simulation import EquilibriumStop, FixedTimeStop, RecordingPolicy


def _snapshot_times(text: str) -> tuple[float, ...]:
    if not text.strip():
        return ()
    return tuple(sorted(set(float(value) for value in text.split(","))))


def _recording_policy(kind: str, snapshots: tuple[float, ...]) -> RecordingPolicy:
    if kind == "final":
        return RecordingPolicy.final_only(snapshot_times_s=snapshots)
    if kind == "temporal":
        return RecordingPolicy.temporal_analysis(snapshot_times_s=snapshots)
    if kind == "full":
        return RecordingPolicy.full_state_history(snapshot_times_s=snapshots)
    raise ValueError(f"unknown recording policy {kind!r}")


def _describe_stop_policy(stop_policy) -> str:
    if isinstance(stop_policy, FixedTimeStop):
        return f"fixed time {stop_policy.end_time_s:g} s per point"
    if isinstance(stop_policy, EquilibriumStop):
        return (
            "equilibrium "
            f"(||G V - I_dep(V)||_inf <= {stop_policy.residual_inf_A:.3g} A, "
            f"min {stop_policy.min_time_s:g} s, max {stop_policy.max_time_s:g} s, "
            f"{stop_policy.consecutive_steps} consecutive accepted steps)"
        )
    raise TypeError(f"unsupported stop policy {type(stop_policy)!r}")


def _list_scans(catalog_path: Path) -> None:
    for summary in list_scan_region_summaries(catalog_path):
        name = summary.display_name
        suffix = f" — {summary.description}" if summary.description.strip() else ""
        print(f"{summary.scan_id}: {summary.point_count} points — {name}{suffix}")


def _print_point_plan(plan) -> None:
    print("physical points:")
    for point in plan.region.points:
        coordinates = dict(plan.physical_coordinates_by_point[point.point_id])
        print(
            f"  {point.point_id}: "
            + json.dumps(coordinates, sort_keys=True, separators=(",", ":"))
        )


def _confirm_execution() -> bool:
    try:
        answer = input("\nProceed? [Y/n] ").strip().lower()
    except EOFError:
        print("\nNo interactive input available; aborting before execution.")
        return False
    return answer in {"", "y", "yes"}


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Plan or execute one phase-space region; analysis is separate."
    )
    parser.add_argument("--scan", help="scan id from parameter_scans.json")
    parser.add_argument(
        "--catalog",
        type=Path,
        default=REPO / "configs" / "parameter_scans.json",
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="list catalog scans and expanded point counts without executing physics",
    )
    parser.add_argument(
        "--plan-only",
        action="store_true",
        help="resolve and print the campaign plan, then exit before any solve or write",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="alias-style planning mode: print the resolved plan without solving or writing",
    )
    parser.add_argument(
        "--ask-for-confirm",
        action="store_true",
        help="print the resolved plan and require Y/n before executing any point",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="raw output directory; default: results/phase_space/<scan>",
    )
    parser.add_argument(
        "--analysis",
        action="append",
        choices=tuple(sorted(ANALYSIS_REQUIREMENTS)),
        default=None,
        help=(
            "planned downstream analysis; may be repeated. Its primitive output "
            "requirements are merged before execution. Default: final-state"
        ),
    )
    parser.add_argument(
        "--recording",
        choices=("final", "temporal", "full"),
        default=None,
        help=(
            "explicit low-level recording override; normally omit this and let "
            "--analysis determine the required outputs"
        ),
    )
    parser.add_argument(
        "--snapshots",
        default="",
        help="comma-separated physical times at which to retain full V snapshots",
    )
    parser.add_argument(
        "--resume",
        action="store_true",
        help=(
            "reuse completed compatible point stores. The existing campaign must "
            "match the current revision, numerical policy, stop policy and point plan"
        ),
    )
    args = parser.parse_args()

    if args.list:
        _list_scans(args.catalog)
        return
    if not args.scan:
        parser.error("--scan is required unless --list is used")

    plan = build_scan_region_plan(args.catalog, args.scan)
    output = args.output or (REPO / "results" / "phase_space" / args.scan)
    snapshots = _snapshot_times(args.snapshots)
    planned_analyses = tuple(args.analysis or ("final-state",))

    if args.recording is None:
        requirements = requirements_for_analyses(
            planned_analyses,
            snapshot_times_s=snapshots,
        )
        policy = requirements.recording_policy()
        recording_source = "analysis requirements"
    else:
        policy = _recording_policy(args.recording, snapshots)
        recording_source = f"explicit override: {args.recording}"

    print(f"region: {plan.region.region_id}")
    print(f"points: {len(plan.region.points)}")
    print(f"base config: {plan.base_config_path}")
    print(f"stop: {_describe_stop_policy(plan.stop_policy)}")
    print(f"numerical policy: {plan.numerical_policy}")
    print(f"planned analyses: {', '.join(planned_analyses)}")
    print(f"recording source: {recording_source}")
    print(f"recording policy: {policy}")
    print(f"resume: {args.resume}")
    print(f"output: {output}")
    print("analysis: not run by this command")

    if args.plan_only or args.dry_run or args.ask_for_confirm:
        _print_point_plan(plan)
    if args.plan_only:
        print("plan-only: no simulation executed and no output written")
        return
    if args.dry_run:
        print("dry-run: no simulation executed and no output written")
        return
    if args.ask_for_confirm and not _confirm_execution():
        print("Simulation aborted; no phase-space points were executed.")
        return

    last_pct = -1

    def report(fraction: float, point_id: str) -> None:
        nonlocal last_pct
        pct = int(100.0 * fraction)
        if pct != last_pct:
            print(f"[{pct:3d}%] {point_id}")
            last_pct = pct

    campaign = execute_scan_plan_to_store(
        plan,
        output,
        recording_policy=policy,
        progress=report,
        resume=args.resume,
    )
    print(
        f"completed={campaign.completed}; "
        f"persisted_points={len(campaign.point_directories)}"
    )


if __name__ == "__main__":
    main()
