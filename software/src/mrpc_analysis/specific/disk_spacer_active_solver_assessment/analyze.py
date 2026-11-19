#!/usr/bin/env python3
"""Summarize active-avalanche solver behavior for this proposal run.

This analysis reads timing rows and persisted potentials. It never advances the
simulation; deposition current is recomputed downstream from the stored state.
It also accepts wall-clock-limited, incomplete runs.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / "software" / "src"))

from mrpc_sim.proposal.plan import build_proposal_plan
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import build_model


def _json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _current_scales(execution: dict) -> tuple[float, float]:
    checkpoint = execution.get("resume_checkpoint") or {}
    if "operation_hv_scale" in checkpoint and "operation_flux_scale" in checkpoint:
        return float(checkpoint["operation_hv_scale"]), float(checkpoint["operation_flux_scale"])
    events = execution.get("applied_operation_events", [])
    hv, flux = 0.0, 0.0
    for event in events:
        if event.get("hv_scale") is not None:
            hv = float(event["hv_scale"])
        if event.get("flux_scale") is not None:
            flux = float(event["flux_scale"])
    return hv, flux


def _flux_window(execution: dict) -> tuple[float | None, float | None]:
    schedule = execution.get("operation_schedule", {})
    flux = float(schedule.get("initial_flux_scale", 0.0))
    start = 0.0 if flux > 0.0 else None
    stop = None
    for event in schedule.get("events", []):
        value = event.get("flux_scale")
        if value is None:
            continue
        value = float(value)
        if flux <= 0.0 < value:
            start = float(event["time_s"])
        elif flux > 0.0 >= value:
            stop = float(event["time_s"])
        flux = value
    return start, stop


def _deposition_diagnostic(point, point_dir: Path) -> dict:
    manifest = _json(point_dir / "manifest.json")
    execution = manifest.get("execution", {})
    state_time_s = float(execution.get("end_time_s", 0.0))
    hv_scale, flux_scale = _current_scales(execution)
    flux_on_s, flux_off_s = _flux_window(execution)
    with np.load(point_dir / "final_state.npz", allow_pickle=False) as stored:
        potential = np.asarray(stored["potential_V"], dtype=float)
    snapshots_path = point_dir / "snapshots.npz"
    if snapshots_path.is_file():
        with np.load(snapshots_path, allow_pickle=False) as snapshots:
            times = np.asarray(snapshots["time_s"], dtype=float)
            # Evaluate the latest recorded state inside this fixed experiment's
            # irradiation window, even when the final state is after shutdown.
            in_window = times >= flux_on_s if flux_on_s is not None else np.zeros(times.shape, dtype=bool)
            if flux_off_s is not None:
                in_window &= times < flux_off_s
            candidates = np.flatnonzero(in_window)
            if candidates.size:
                index = int(candidates[-1])
                state_time_s = float(times[index])
                potential = np.asarray(snapshots["potential_V"][index], dtype=float)
                hv_scale, flux_scale = 1.0, 1.0
    model = build_model(point)
    model.apply_operations(hv_scale=hv_scale, flux_scale=flux_scale)
    deposition = model.deposition_result(potential)
    density = np.asarray(deposition.gap_current_density_A_cm2, dtype=float)
    current = np.asarray(deposition.current_A, dtype=float)
    return {
        "closure_id": str(deposition.closure_id),
        "saved_time_s": float(execution.get("end_time_s", 0.0)),
        "deposition_state_time_s": state_time_s,
        "hv_scale": hv_scale,
        "flux_scale": flux_scale,
        "flux_Hz_cm2": float(point.rate_hz_cm2) * flux_scale,
        "gap_current_density_max_abs_A_cm2": float(np.max(np.abs(density), initial=0.0)),
        "gap_current_density_rms_A_cm2": float(np.sqrt(np.mean(density**2))) if density.size else 0.0,
        "deposition_current_l2_A": float(np.linalg.norm(current)),
        "deposition_current_net_A": float(np.sum(current)),
        "nonzero_deposition": bool(np.any(current != 0.0)),
        "potential_min_V": float(np.min(potential)),
        "potential_max_V": float(np.max(potential)),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, help="proposal run directory")
    args = parser.parse_args()
    run = args.run.resolve()
    run_manifest = _json(run / "region_manifest.json")
    proposal_id = str(run_manifest["proposal_id"])
    fixed = run_manifest.get("fixed_experiments", {})
    abstract_ids = {
        str(entry["abstract_experiment_id"])
        for entry in fixed.values()
        if entry.get("abstract_experiment_id")
    }
    plan = build_proposal_plan(
        ROOT / "configs" / "specific" / "proposals",
        proposal_id,
        abstract_experiment_ids=abstract_ids,
    )
    points = {point.point_id: point for point in plan.region.points}

    timing_path = run.parent / "metadata" / "execution_timing.csv"
    with timing_path.open(newline="", encoding="utf-8") as handle:
        timing_rows = [
            row for row in csv.DictReader(handle)
            if row.get("run_id") == run.name
        ]
    solver_rows = [row for row in timing_rows if row.get("event") == "solver_attempt"]
    out = run / "analysis" / "active_solver"
    out.mkdir(parents=True, exist_ok=True)
    if solver_rows:
        columns = list(solver_rows[0])
        with (out / "solver_steps.csv").open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=columns)
            writer.writeheader()
            writer.writerows(solver_rows)

    point_reports = []
    for point_id, point in points.items():
        point_dir = run / "points" / point_id
        if not (point_dir / "manifest.json").is_file():
            continue
        point_manifest = _json(point_dir / "manifest.json")
        dep = _deposition_diagnostic(point, point_dir)
        point_rows = [row for row in solver_rows if row.get("point_id") == point_id]
        accepted = [row for row in point_rows if row.get("status") == "accepted"]
        details = [json.loads(row.get("details_json") or "{}") for row in accepted]
        point_events = [row for row in timing_rows if row.get("point_id") == point_id]
        step_wall = [float(row["elapsed_s"]) for row in accepted]
        normalized_step_wall = [
            float(row["elapsed_s_per_1000_free_unknowns"])
            for row in accepted
            if row.get("elapsed_s_per_1000_free_unknowns")
        ]
        event_elapsed = lambda name: sum(
            float(row["elapsed_s"])
            for row in point_events
            if row.get("event") == name and row.get("elapsed_s")
        )
        point_manifest = _json(run / "points" / point_id / "manifest.json")
        flux_on_s, flux_off_s = _flux_window(point_manifest.get("execution", {}))
        active_rows = [
            row for row in accepted
            if flux_on_s is not None
            and float(row["simulated_time_s"]) >= flux_on_s
            and (flux_off_s is None or float(row["simulated_time_s"]) < flux_off_s)
        ]
        active_details = [json.loads(row.get("details_json") or "{}") for row in active_rows]
        active_wall = [float(row["elapsed_s"]) for row in active_rows]
        active_normalized = [
            float(row["elapsed_s_per_1000_free_unknowns"])
            for row in active_rows
            if row.get("elapsed_s_per_1000_free_unknowns")
        ]
        active_deposition_s = [
            float(item["deposition_evaluation_s"])
            for item in active_details
            if item.get("deposition_evaluation_s") is not None
        ]
        active_factorization_s = [
            float(item["preconditioner_factorization_s"])
            for item in active_details
            if item.get("preconditioner_factorization_s") is not None
        ]
        point_reports.append({
            "point_id": point_id,
            "dimension": point_manifest.get("point", {}).get("dimension"),
            "completed": bool(point_manifest.get("execution", {}).get("completed")),
            "stop_reason": point_manifest.get("execution", {}).get("stop_reason"),
            "accepted_steps": len(accepted),
            "last_step_start_time_s": float(accepted[-1]["simulated_time_s"]) if accepted else None,
            "model_build_wall_s": event_elapsed("model_build"),
            "simulation_wall_s": event_elapsed("transient_complete"),
            "total_point_wall_s": event_elapsed("point_total"),
            "median_step_wall_s": float(np.median(step_wall)) if step_wall else None,
            "p95_step_wall_s": float(np.percentile(step_wall, 95)) if step_wall else None,
            "median_step_s_per_1000_unknowns": float(np.median(normalized_step_wall)) if normalized_step_wall else None,
            "p95_step_s_per_1000_unknowns": float(np.percentile(normalized_step_wall, 95)) if normalized_step_wall else None,
            "flux_window_s": [flux_on_s, flux_off_s],
            "active_window_accepted_steps": len(active_rows),
            "active_window_median_step_wall_s": float(np.median(active_wall)) if active_wall else None,
            "active_window_p95_step_wall_s": float(np.percentile(active_wall, 95)) if active_wall else None,
            "active_window_p95_step_s_per_1000_unknowns": float(np.percentile(active_normalized, 95)) if active_normalized else None,
            "active_window_newton_iterations": sum(int(item.get("nonlinear_iterations", 0) or 0) for item in active_details),
            "active_window_krylov_iterations": sum(int(item.get("nonlinear_krylov_iterations", 0) or 0) for item in active_details),
            "active_window_direct_fallbacks": sum(int(item.get("nonlinear_direct_fallbacks", 0) or 0) for item in active_details),
            "active_window_deposition_eval_median_s": float(np.median(active_deposition_s)) if active_deposition_s else None,
            "active_window_preconditioner_median_s": float(np.median(active_factorization_s)) if active_factorization_s else None,
            "peak_rss_mib": max((float(row["peak_rss_mib"]) for row in point_rows if row.get("peak_rss_mib")), default=None),
            "newton_iterations_total": sum(int(item.get("nonlinear_iterations", 0) or 0) for item in details),
            "krylov_iterations_total": sum(int(item.get("nonlinear_krylov_iterations", 0) or 0) for item in details),
            "direct_fallbacks_total": sum(int(item.get("nonlinear_direct_fallbacks", 0) or 0) for item in details),
            "linear_relative_residual_max": max((float(item["nonlinear_linear_relative_residual"]) for item in details if item.get("nonlinear_linear_relative_residual") is not None), default=None),
            **dep,
        })

    report = {
        "proposal_id": proposal_id,
        "run_id": run.name,
        "timing_csv": str(timing_path.relative_to(ROOT)),
        "points": point_reports,
    }
    (out / "summary.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if point_reports:
        columns = list(point_reports[0])
        with (out / "summary.csv").open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=columns)
            writer.writeheader()
            writer.writerows(point_reports)
    print(f"Active solver summary: {out / 'summary.json'}")
    for item in point_reports:
        print(
            f"{item['point_id']}: t={item['saved_time_s']:g} s, "
            f"I_dep active={item['nonzero_deposition']}, "
            f"max |j_dep|={item['gap_current_density_max_abs_A_cm2']:.4g} A/cm^2, "
            f"steps={item['accepted_steps']}, Newton={item['newton_iterations_total']}, "
            f"Krylov={item['krylov_iterations_total']}"
        )


if __name__ == "__main__":
    main()
