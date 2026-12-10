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

from mrpc_analysis.shared.derived_point import _check_input_provenance, _spec_from_manifest
from mrpc_analysis.shared.operating_state import final_scales, restore_scales
from mrpc_sim.backends import backend_for_dimension
from mrpc_sim.shared.payload_integrity import verify_point_payloads
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitEQSSolver, SplitVoltageState
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import build_model


def _json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _current_scales(execution: dict) -> tuple[float, float]:
    """Recover actual final setpoints, including an incomplete checkpoint."""
    checkpoint = execution.get("resume_checkpoint") or {}
    if "operation_hv_scale" in checkpoint and "operation_flux_scale" in checkpoint:
        return float(checkpoint["operation_hv_scale"]), float(checkpoint["operation_flux_scale"])
    return final_scales(execution.get("operation_schedule"),
                        execution.get("applied_operation_events", ()))


def _scales_at_snapshot(execution: dict, time_s: float) -> tuple[float, float]:
    """Snapshots at event timestamps are post-event, not pre-event states."""
    events = [event for event in execution.get("applied_operation_events", ())
              if float(event["time_s"]) <= time_s + 1e-12]
    return final_scales(execution.get("operation_schedule"), events)


def _flux_window(execution: dict) -> tuple[float | None, float | None]:
    """Most recent realized irradiation window; never use future planned events."""
    flux = final_scales(execution.get("operation_schedule"))[1]
    start = 0.0 if flux > 0.0 else None
    stop = None
    for event in execution.get("applied_operation_events", ()):
        value = float(event["flux_scale"])
        if flux <= 0.0 < value:
            start, stop = float(event["time_s"]), None
        elif flux > 0.0 >= value:
            stop = float(event["time_s"])
        flux = value
    return start, stop


def _deposition_diagnostic(point_dir: Path) -> dict:
    """Evaluate an actual stored state without replaying physical evolution.

    Ordinary snapshots retain the ordinary numerical representation. A split
    snapshot stores only a rounded companion, so it cannot replace the
    authoritative final reference/correction pair in electrical diagnostics.
    If no active split pair was retained, report final-state metrics and
    explicitly mark the active-state diagnostic unavailable.
    """
    manifest = _json(point_dir / "manifest.json")
    verify_point_payloads(point_dir, manifest,
                          selected={"final_state.npz", "snapshots.npz"})
    provenance = _check_input_provenance(point_dir, manifest, False)
    point = _spec_from_manifest(manifest)
    execution = manifest["execution"]
    saved_time_s = float(execution["end_time_s"])
    state_time_s = saved_time_s
    hv_scale, flux_scale = _current_scales(execution)
    model = build_model(point)
    with np.load(point_dir / "final_state.npz", allow_pickle=False) as stored:
        potential = np.asarray(stored["potential_V"], dtype=float)
        split_state = SplitVoltageState.from_stored(stored)
        for name, value in backend_for_dimension(point.dimension).primitive_spatial_arrays(model).items():
            if name not in stored or not np.array_equal(stored[name], value):
                raise RuntimeError(f"analysis reconstruction differs from persisted {name}")
    temporal = point.cfg.get(f"temporal{point.dimension.lower()}", {})
    if temporal.get("newton", {}).get("potential_representation") == "split" and split_state is None:
        raise ValueError("split point lacks authoritative final potential pair")

    selection = "final_state"
    snapshots_path = point_dir / "snapshots.npz"
    if split_state is None and snapshots_path.is_file():
        with np.load(snapshots_path, allow_pickle=False) as snapshots:
            times = np.asarray(snapshots["time_s"], dtype=float)
            candidates = [
                (float(time), index, scales)
                for index, time in enumerate(times)
                if float(time) < saved_time_s
                and (scales := _scales_at_snapshot(execution, float(time)))[1] > 0.
            ]
            if candidates and flux_scale <= 0.:
                state_time_s, index, (hv_scale, flux_scale) = max(candidates, key=lambda row: row[0])
                potential = np.asarray(snapshots["potential_V"][index], dtype=float)
                selection = "latest_active_snapshot"

    restore_scales(model, (hv_scale, flux_scale))
    if (potential.shape != (model.N,) or not np.all(np.isfinite(potential))
            or not np.allclose(potential[model.fixed_idx], model.fixed_V, rtol=0., atol=1e-8)):
        raise ValueError("stored potential is incompatible with reconstructed model or applied HV")
    if split_state is not None:
        deposition = model.deposition_from_gap_fields(SplitEQSSolver(model).fields(split_state))
        precision = "split_final"
        if flux_scale <= 0.:
            selection = "final_state_active_split_unavailable"
    else:
        deposition = model.deposition_result(potential)
        precision = "absolute_float64"
    density = np.asarray(deposition.gap_current_density_A_cm2, dtype=float)
    current = np.asarray(deposition.current_A, dtype=float)
    return {
        "closure_id": str(deposition.closure_id),
        "saved_time_s": saved_time_s,
        "deposition_state_time_s": state_time_s,
        "deposition_state_selection": selection,
        "deposition_state_precision": precision,
        "active_state_available": bool(flux_scale > 0.),
        "input_provenance_status": provenance["status"],
        "hv_scale": hv_scale,
        "flux_scale": flux_scale,
        "flux_Hz_cm2": float(point.rate_hz_cm2) * flux_scale,
        "gap_current_density_max_abs_A_cm2": float(np.max(np.abs(density), initial=0.0)),
        "gap_current_density_rms_A_cm2": float(np.sqrt(np.mean(density**2))) if density.size else 0.0,
        "deposition_current_l2_A": float(np.linalg.norm(current)),
        "deposition_current_net_A": float(np.sum(current)),
        "nonzero_deposition": bool(np.any(current != 0.0)),
        # Absolute extrema are display quantities, not sub-ULP electrical drops.
        "potential_min_V": float(np.min(potential)),
        "potential_max_V": float(np.max(potential)),
    }


def _sum_work(details, key, legacy_key=None):
    """Read recorded work, preserving the old split Newton counter name.

    Old split rows recorded Newton iterations only. Missing Krylov/fallback
    counts in those rows are unknown rather than measured zero.
    """
    total = 0
    for item in details:
        value = item.get(key)
        if value is None and legacy_key is not None:
            value = item.get(legacy_key)
        if value is None and "newton_iterations" in item and "nonlinear_iterations" not in item:
            return None
        total += int(value or 0)
    return total


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, help="proposal run directory")
    args = parser.parse_args()
    run = args.run.resolve()
    run_manifest = _json(run / "region_manifest.json")
    proposal_id = str(run_manifest["proposal_id"])
    # Analyze the executed fixed experiments, not today's proposal catalog.
    point_ids = run_manifest.get("point_order", list(run_manifest.get("fixed_experiments", {})))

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
    for point_id in point_ids:
        point_dir = run / "points" / point_id
        if not (point_dir / "manifest.json").is_file():
            continue
        point_manifest = _json(point_dir / "manifest.json")
        dep = _deposition_diagnostic(point_dir)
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
        flux_on_s, flux_off_s = _flux_window(point_manifest.get("execution", {}))
        active_rows = [
            row for row in accepted
            if _scales_at_snapshot(point_manifest["execution"], float(row["simulated_time_s"]))[1] > 0.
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
            "active_window_newton_iterations": _sum_work(active_details, "nonlinear_iterations", "newton_iterations"),
            "active_window_krylov_iterations": _sum_work(active_details, "nonlinear_krylov_iterations", "nonlinear_linear_iterations"),
            "active_window_direct_fallbacks": _sum_work(active_details, "nonlinear_direct_fallbacks"),
            "active_window_deposition_eval_median_s": float(np.median(active_deposition_s)) if active_deposition_s else None,
            "active_window_preconditioner_median_s": float(np.median(active_factorization_s)) if active_factorization_s else None,
            "peak_rss_mib": max((float(row["peak_rss_mib"]) for row in point_rows if row.get("peak_rss_mib")), default=None),
            "newton_iterations_total": _sum_work(details, "nonlinear_iterations", "newton_iterations"),
            "krylov_iterations_total": _sum_work(details, "nonlinear_krylov_iterations", "nonlinear_linear_iterations"),
            "direct_fallbacks_total": _sum_work(details, "nonlinear_direct_fallbacks"),
            "linear_relative_residual_max": max((float(item["nonlinear_linear_relative_residual"]) for item in details if item.get("nonlinear_linear_relative_residual") is not None), default=None),
            **dep,
        })

    report = {
        "proposal_id": proposal_id,
        "run_id": run.name,
        "timing_csv": str(timing_path),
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
            f"{item['point_id']}: deposition state t={item['deposition_state_time_s']:g} s, "
            f"{item['deposition_state_selection']}, "
            f"I_dep active={item['nonzero_deposition']}, "
            f"max |j_dep|={item['gap_current_density_max_abs_A_cm2']:.4g} A/cm^2, "
            f"steps={item['accepted_steps']}, Newton={item['newton_iterations_total']}, "
            f"Krylov={item['krylov_iterations_total']}"
        )


if __name__ == "__main__":
    main()
