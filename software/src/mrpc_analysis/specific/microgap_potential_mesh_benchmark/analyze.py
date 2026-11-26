#!/usr/bin/env python3
"""Report potential convergence and runtime for the constant-HV microgap scan."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import RegularGridInterpolator

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / "software" / "src"))

from mrpc_sim.proposal.plan import build_proposal_plan


ORDER = ("mesh_0020", "mesh_00225", "mesh_0025", "mesh_003125", "mesh_0040")
LABELS = {
    "mesh_0020": "2.0 µm",
    "mesh_00225": "2.25 µm",
    "mesh_0025": "2.5 µm",
    "mesh_003125": "3.125 µm",
    "mesh_0040": "4.0 µm",
}


def _json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _potential_on_grid(state: dict, xq: np.ndarray, zq: np.ndarray) -> np.ndarray:
    x = np.asarray(state["x_nodes_m"], dtype=float)
    z = np.asarray(state["z_nodes_m"], dtype=float)
    values = np.asarray(state["potential_V"], dtype=float).reshape(len(z), len(x))
    interp = RegularGridInterpolator((z, x), values, bounds_error=True)
    zz, xx = np.meshgrid(zq, xq, indexing="ij")
    query = np.column_stack((zz.ravel(), xx.ravel()))
    return interp(query).reshape(len(zq), len(xq))


def _sum_event(rows: list[dict], event: str) -> float | None:
    values = [float(r["elapsed_s"]) for r in rows if r["event"] == event and r.get("elapsed_s")]
    return float(sum(values)) if values else None


def analyze(run: Path) -> Path:
    run = run.resolve()
    run_manifest = _json(run / "region_manifest.json")
    fixed = run_manifest.get("fixed_experiments", {})
    ids = {str(v["abstract_experiment_id"]) for v in fixed.values()}
    plan = build_proposal_plan(
        ROOT / "configs" / "specific" / "proposals",
        "microgap_potential_mesh_benchmark",
        abstract_experiment_ids=ids,
    )
    points = {p.point_id: p for p in plan.region.points}

    timing_file = run.parent / "metadata" / "execution_timing.csv"
    with timing_file.open(newline="", encoding="utf-8") as stream:
        timing_rows = [r for r in csv.DictReader(stream) if r.get("run_id") == run.name]

    records = []
    states = {}
    for point_id, metadata in fixed.items():
        directory = run / "points" / point_id
        state_path = directory / "final_state.npz"
        if not state_path.is_file():
            continue
        with np.load(state_path, allow_pickle=False) as archive:
            state = {key: np.asarray(archive[key]) for key in archive.files}
        with np.load(directory / "snapshots.npz", allow_pickle=False) as archive:
            snapshot_times = np.asarray(archive["time_s"], dtype=float)
            snapshot_values = np.asarray(archive["potential_V"], dtype=float)
        i0 = int(np.argmin(np.abs(snapshot_times)))
        iend = int(np.argmin(np.abs(snapshot_times - 110.0)))
        drift = snapshot_values[iend] - snapshot_values[i0]
        abstract_id = str(metadata["abstract_experiment_id"])
        rows = [r for r in timing_rows if r.get("point_id") == point_id]
        attempts = [r for r in rows if r.get("event") == "solver_attempt"]
        accepted = [r for r in attempts if r.get("status") == "accepted"]
        rejected = [r for r in attempts if r.get("status") != "accepted"]
        accepted_s = np.asarray([float(r["elapsed_s"]) for r in accepted], dtype=float)
        details = [_json_value(r.get("details_json", "{}")) for r in accepted]
        mesh = points[point_id].cfg.get("temporal2d", {}).get("mesh", {})
        x = state["x_nodes_m"]
        z = state["z_nodes_m"]
        states[abstract_id] = state
        records.append({
            "abstract_experiment_id": abstract_id,
            "mesh": LABELS.get(abstract_id, abstract_id),
            "x_fine_dx_mm": float(mesh["x_fine_dx_mm"]),
            "x_medium_dx_mm": float(mesh["x_medium_dx_mm"]),
            "x_coarse_dx_mm": float(mesh["x_coarse_dx_mm"]),
            "z_gap_dz_mm": float(mesh["z_gap_dz_mm"]),
            "z_glass_dz_mm": float(mesh["z_glass_dz_mm"]),
            "x_nodes": int(len(x)),
            "z_nodes": int(len(z)),
            "total_nodes": int(len(x) * len(z)),
            "free_unknowns": max((int(r["free_unknown_count"] or 0) for r in rows), default=0),
            "model_build_s": _sum_event(rows, "model_build"),
            "initialization_s": _sum_event(rows, "initialize_state"),
            "transient_s": _sum_event(rows, "transient_complete"),
            "persistence_s": _sum_event(rows, "persist_point"),
            "point_total_s": _sum_event(rows, "point_total"),
            "accepted_steps": len(accepted),
            "rejected_attempts": len(rejected),
            "step_mean_s": float(np.mean(accepted_s)) if len(accepted_s) else None,
            "first_step_s": float(accepted_s[0]) if len(accepted_s) else None,
            "step_median_s": float(np.median(accepted_s)) if len(accepted_s) else None,
            "step_p95_s": float(np.percentile(accepted_s, 95)) if len(accepted_s) else None,
            "step_max_s": float(np.max(accepted_s)) if len(accepted_s) else None,
            "linear_solve_total_s": float(sum(float(d.get("linear_solve_s", 0.0)) for d in details)),
            "factorization_total_s": float(sum(float(d.get("factorization_s", 0.0)) for d in details)),
            "peak_rss_mib": max((float(r["peak_rss_mib"]) for r in rows if r.get("peak_rss_mib")), default=None),
            "potential_drift_0_to_110_rms_V": float(np.sqrt(np.mean(drift**2))),
            "potential_drift_0_to_110_max_abs_V": float(np.max(np.abs(drift), initial=0.0)),
        })

    if "mesh_0020" not in states:
        raise RuntimeError("the finest 2.0 µm point is required as the comparison reference")
    records.sort(key=lambda r: ORDER.index(r["abstract_experiment_id"]))
    reference = states["mesh_0020"]
    x_ref = np.asarray(reference["x_nodes_m"], dtype=float)
    z_ref = np.asarray(reference["z_nodes_m"], dtype=float)
    # A common, uniformly weighted grid avoids weighting the norm according to
    # whichever mesh happens to have more nodes in its locally refined region.
    xq = np.linspace(float(x_ref[0]), float(x_ref[-1]), 801)
    zq = np.linspace(float(z_ref[0]), float(z_ref[-1]), 576)
    v_ref = _potential_on_grid(reference, xq, zq)
    reference_norm = max(float(np.linalg.norm(v_ref)), 1e-30)
    # Restrict a second error metric to the gas-gap cells. This gives the
    # narrow active layer a meaningful weight without introducing E-derived
    # metrics or differentiating the potential.
    x_cell = np.clip(np.searchsorted(x_ref, xq, side="right") - 1, 0, len(x_ref) - 2)
    z_cell = np.clip(np.searchsorted(z_ref, zq, side="right") - 1, 0, len(z_ref) - 2)
    gap_mask = np.asarray(reference["region_elem"])[z_cell[:, None], x_cell[None, :]] == 1
    if not np.any(gap_mask):
        raise RuntimeError("reference mesh contains no gas-gap cells for local potential comparison")
    reference_gap_norm = max(float(np.linalg.norm(v_ref[gap_mask])), 1e-30)
    voltage = float(plan.region.points[0].cfg["electrical"]["voltage_per_gap_V"])
    maps = {"mesh_0020": v_ref}
    for record in records:
        abstract_id = record["abstract_experiment_id"]
        values = maps.get(abstract_id)
        if values is None:
            values = _potential_on_grid(states[abstract_id], xq, zq)
            maps[abstract_id] = values
        delta = values - v_ref
        rms = float(np.sqrt(np.mean(delta**2)))
        record["potential_rms_difference_V"] = rms
        record["potential_max_abs_difference_V"] = float(np.max(np.abs(delta), initial=0.0))
        record["potential_relative_l2_difference"] = float(np.linalg.norm(delta) / reference_norm)
        record["potential_rms_fraction_of_hv"] = rms / voltage
        record["gas_gap_potential_rms_difference_V"] = float(np.sqrt(np.mean(delta[gap_mask] ** 2)))
        record["gas_gap_potential_max_abs_difference_V"] = float(np.max(np.abs(delta[gap_mask]), initial=0.0))
        record["gas_gap_potential_relative_l2_difference"] = float(
            np.linalg.norm(delta[gap_mask]) / reference_gap_norm
        )
        record["potential_min_V"] = float(np.min(values))
        record["potential_max_V"] = float(np.max(values))

    output = run / "analysis" / "potential_mesh_benchmark"
    output.mkdir(parents=True, exist_ok=True)
    columns = [key for key in records[0] if key != "abstract_experiment_id"]
    with (output / "mesh_benchmark.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows({k: r[k] for k in columns} for r in records)
    (output / "summary.json").write_text(
        json.dumps({
            "proposal_id": run_manifest.get("proposal_id"),
            "run_id": run.name,
            "comparison_reference": "mesh_0020 (finest mesh in this scan; not asserted converged)",
            "potential_comparison": "final-state V interpolated onto a common uniform x-z grid",
            "hv": "3000 V held on from t=0 through 110 s; zero irradiation and zero deposited charge",
            "results": records,
        }, indent=2) + "\n",
        encoding="utf-8",
    )
    summed_point_wall_s = sum(float(r["point_total_s"] or 0.0) for r in records)
    peak_campaign_rss_mib = max(
        (float(r["peak_rss_mib"]) for r in records if r["peak_rss_mib"] is not None),
        default=None,
    )

    labels = [r["mesh"] for r in records]
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.2))
    axes[0].plot([r["total_nodes"] for r in records], [r["point_total_s"] for r in records], "o-")
    axes[0].set(xlabel="mesh nodes", ylabel="full point wall time [s]", title="Total run cost")
    axes[1].plot([r["total_nodes"] for r in records], [r["step_median_s"] for r in records], "o-", label="median")
    axes[1].plot([r["total_nodes"] for r in records], [r["step_p95_s"] for r in records], "s--", label="95th percentile")
    axes[1].set(xlabel="mesh nodes", ylabel="accepted solver-step time [s]", title="Per-step cost")
    axes[1].legend(frameon=False)
    axes[2].plot(labels, [100.0 * r["potential_relative_l2_difference"] for r in records], "o-")
    axes[2].set(ylabel="relative potential L2 difference [%]", title="Potential vs finest mesh")
    axes[2].tick_params(axis="x", rotation=25)
    for ax in axes:
        ax.grid(alpha=0.25)
        if ax is not axes[2]:
            ax.set_xscale("log")
    fig.suptitle("2D microgap: mesh cost and potential comparison")
    fig.tight_layout()
    fig.savefig(output / "mesh_benchmark.png", dpi=180)
    plt.close(fig)

    coarsest = maps["mesh_0040"]
    error = coarsest - v_ref
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.4), constrained_layout=True)
    extent = [xq[0] * 1e3, xq[-1] * 1e3, zq[0] * 1e3, zq[-1] * 1e3]
    image = axes[0].imshow(v_ref, origin="lower", extent=extent, aspect="auto", cmap="viridis")
    axes[0].set_title("Finest mesh V [V]")
    fig.colorbar(image, ax=axes[0])
    image = axes[1].imshow(coarsest, origin="lower", extent=extent, aspect="auto", cmap="viridis")
    axes[1].set_title("Coarsest mesh V [V]")
    fig.colorbar(image, ax=axes[1])
    limit = float(np.max(np.abs(error))) or 1.0
    image = axes[2].imshow(error, origin="lower", extent=extent, aspect="auto", cmap="coolwarm", vmin=-limit, vmax=limit)
    axes[2].set_title("Coarsest − finest V [V]")
    fig.colorbar(image, ax=axes[2])
    for ax in axes:
        ax.set(xlabel="x [mm]", ylabel="z [mm]")
    fig.savefig(output / "potential_maps.png", dpi=180)
    plt.close(fig)

    lines = [
        "# 2D microgap potential mesh benchmark",
        "",
        "HV is held at 3 kV from the initial state through 110 s. Irradiation and deposited charge are zero, isolating the passive potential map and mesh cost. Mesh-to-mesh potential differences are evaluated after interpolation onto the same uniform x-z grid. The 2.0 µm mesh is the finest point in this scan, not a proven converged solution.",
        "",
        f"Summed point wall time for all five simulations: **{summed_point_wall_s:.3f} s**. The peak RSS recorded by the shared timing logger is a process high-water mark; the maximum observed over this sequential campaign was **{peak_campaign_rss_mib:.1f} MiB**, so repeated per-point values should not be interpreted as independent memory measurements.",
        "",
        "| Mesh Δx fine [µm] | Δz gap/glass [µm] | Nodes | Free unknowns | Build [s] | Init [s] | Transient [s] | Total [s] | Steps | First step [s] | Median/P95 step [s] | Potential RMS ΔV [V] | Max |ΔV| [V] | Gas-gap RMS/max ΔV [V] | Global relative L2 ΔV | Within-run RMS drift, 0–110 s [V] |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in records:
        lines.append(
            f"| {r['x_fine_dx_mm'] * 1000:g} | {r['z_gap_dz_mm'] * 1000:g}/{r['z_glass_dz_mm'] * 1000:g} | {r['total_nodes']} | {r['free_unknowns']} | {r['model_build_s']:.4g} | {r['initialization_s']:.4g} | {r['transient_s']:.4g} | {r['point_total_s']:.4g} | {r['accepted_steps']} | {r['first_step_s']:.4g} | {r['step_median_s']:.4g}/{r['step_p95_s']:.4g} | {r['potential_rms_difference_V']:.4g} | {r['potential_max_abs_difference_V']:.4g} | {r['gas_gap_potential_rms_difference_V']:.4g}/{r['gas_gap_potential_max_abs_difference_V']:.4g} | {100*r['potential_relative_l2_difference']:.4g}% | {r['potential_drift_0_to_110_rms_V']:.4g} |"
        )
    lines += ["", "The fixed voltage is already applied when the initial electrostatic state is calculated. With zero irradiation and zero deposited charge, the model still shows passive redistribution during the 110 s interval; the RMS within-run potential change is about 342–348 V. This measures mesh representation and passive relaxation, not irradiation-driven charging.", "", "Use the measured node count when judging cost: the configured 4.0 µm point has more nodes than the 3.125 µm point, so this mesh generator does not produce a strictly monotonic node-count scan from the requested spacing values.", ""]
    lines += ["", "![Node count, wall time, per-step time, and potential difference](mesh_benchmark.png)", "", "![Potential maps and coarse-minus-fine difference](potential_maps.png)", ""]
    (output / "report.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"Potential mesh benchmark report: {output / 'report.md'}")
    return output


def _json_value(value: str) -> dict:
    try:
        result = json.loads(value or "{}")
    except json.JSONDecodeError:
        return {}
    return result if isinstance(result, dict) else {}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, help="completed proposal run directory")
    args = parser.parse_args()
    analyze(args.run)


if __name__ == "__main__":
    main()
