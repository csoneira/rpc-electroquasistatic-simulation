#!/usr/bin/env python3
from __future__ import annotations

"""Execute a catalog-defined phase-space region without doing scientific analysis.

Examples:

  python scripts/run_phase_space_region.py --scan rate_test

  python scripts/run_phase_space_region.py --scan timing_rpc_flux_saturation \
      --recording final

  python scripts/run_phase_space_region.py --scan test_physics_fast \
      --recording full --snapshots 0,1,10,300

The command only plans points, advances each point to completion and persists raw
primitive outputs. Region analysis is a separate downstream operation.
"""

import argparse
from pathlib import Path
import sys

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from mrpc_sim.campaign import execute_scan_plan_to_store
from mrpc_sim.scan_region import build_scan_region_plan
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


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Execute one phase-space region; analysis is deliberately separate."
    )
    parser.add_argument("--scan", required=True, help="scan id from parameter_scans.json")
    parser.add_argument(
        "--catalog",
        type=Path,
        default=REPO / "configs" / "parameter_scans.json",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="raw output directory; default: results/phase_space/<scan>",
    )
    parser.add_argument(
        "--recording",
        choices=("final", "temporal", "full"),
        default="final",
        help="primitive histories to retain; final is fastest/smallest",
    )
    parser.add_argument(
        "--snapshots",
        default="",
        help="comma-separated physical times at which to retain full V snapshots",
    )
    args = parser.parse_args()

    plan = build_scan_region_plan(args.catalog, args.scan)
    output = args.output or (REPO / "results" / "phase_space" / args.scan)
    policy = _recording_policy(args.recording, _snapshot_times(args.snapshots))

    print(f"region: {plan.region.region_id}")
    print(f"points: {len(plan.region.points)}")
    print(f"stop: {_describe_stop_policy(plan.stop_policy)}")
    print(f"recording: {args.recording}")
    print(f"output: {output}")
    print("analysis: not run by this command")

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
    )
    print(
        f"completed={campaign.completed}; "
        f"persisted_points={len(campaign.point_directories)}"
    )


if __name__ == "__main__":
    main()
