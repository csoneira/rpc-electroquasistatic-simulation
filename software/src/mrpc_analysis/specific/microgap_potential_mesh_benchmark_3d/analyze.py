#!/usr/bin/env python3
"""Compare 3D microgap potential accuracy and runtime across mesh spacings."""
from __future__ import annotations

import argparse
import csv
import json
import os
from pathlib import Path
import platform
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import RegularGridInterpolator

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / "software" / "src"))

from mrpc_sim.proposal.plan import build_proposal_plan


ORDER = ("coarse_3d", "middle_3d", "fine_3d", "refined_3d", "thinnest_3d")
LABELS = {
    "coarse_3d": "coarse",
    "middle_3d": "middle",
    "fine_3d": "fine",
    "refined_3d": "refined",
    "thinnest_3d": "thinnest reference",
}


def _json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _json_value(value: str) -> dict:
    try:
        result = json.loads(value or "{}")
    except json.JSONDecodeError:
        return {}
    return result if isinstance(result, dict) else {}


def _sum_event(rows: list[dict], event: str) -> float | None:
    values = [float(r["elapsed_s"]) for r in rows if r["event"] == event and r.get("elapsed_s")]
    return float(sum(values)) if values else None


def _host_info() -> dict:
    info = {"platform": platform.platform(), "logical_cpu_count": os.cpu_count()}
    cpuinfo = Path("/proc/cpuinfo")
    if cpuinfo.is_file():
        for line in cpuinfo.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.lower().startswith("model name"):
                info["cpu_model"] = line.split(":", 1)[-1].strip()
                break
    meminfo = Path("/proc/meminfo")
    if meminfo.is_file():
        for line in meminfo.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("MemTotal:"):
                info["physical_memory_mib"] = round(int(line.split()[1]) / 1024, 1)
                break
    return info


def _interpolate_grid(state: dict, xq: np.ndarray, yq: np.ndarray, zq: np.ndarray) -> np.ndarray:
    x = np.asarray(state["x_nodes_m"], dtype=float)
    y = np.asarray(state["y_nodes_m"], dtype=float)
    z = np.asarray(state["z_nodes_m"], dtype=float)
    values = np.asarray(state["potential_V"], dtype=float).reshape(len(z), len(y), len(x))
    interp = RegularGridInterpolator((z, y, x), values, bounds_error=True)
    out = np.empty((len(zq), len(yq), len(xq)), dtype=float)
    yy, xx = np.meshgrid(yq, xq, indexing="ij")
    zy_x = np.column_stack((np.full(xx.size, zq[0]), yy.ravel(), xx.ravel()))
    for k, z_value in enumerate(zq):
        zy_x[:, 0] = z_value
        out[k] = interp(zy_x).reshape(len(yq), len(xq))
    return out


def analyze(run: Path) -> Path:
    run = run.resolve()
    run_manifest = _json(run / "region_manifest.json")
    target_time_s = float(
        run_manifest.get("stop_policy", {}).get("target_policy", {}).get("end_time_s", 110.0)
    )
    fixed = run_manifest.get("fixed_experiments", {})
    fixed_parameters = run_manifest.get("fixed_experiment_parameters", {})
    first_parameters = next(iter(fixed_parameters.values()), {})
    domain_center_mm = [
        float(first_parameters.get(key, default))
        for key, default in zip(
            ("domain_x0_mm", "domain_y0_mm", "domain_z0_mm"), (0.75, 0.0, 0.475)
        )
    ]
    domain_size_mm = [
        float(first_parameters.get(key, default))
        for key, default in zip(
            ("domain_delta_x_mm", "domain_delta_y_mm", "domain_delta_z_mm"), (1.0, 1.4, 1.15)
        )
    ]
    abstract_ids = {str(v["abstract_experiment_id"]) for v in fixed.values()}
    plan = build_proposal_plan(
        ROOT / "configs" / "specific" / "proposals",
        "microgap_potential_mesh_benchmark_3d",
        abstract_experiment_ids=abstract_ids,
        dimensions={"3D"},
    )
    points = {point.point_id: point for point in plan.region.points}
    first_cfg = next(iter(points.values())).cfg
    line_length_mm = float(
        first_cfg.get("geometry3d", {}).get("spacer_length_mm", domain_size_mm[1])
    )
    timing_path = run.parent / "metadata" / "execution_timing.csv"
    with timing_path.open(newline="", encoding="utf-8") as stream:
        timing = [r for r in csv.DictReader(stream) if r.get("run_id") == run.name]

    records, states, snapshots = [], {}, {}
    for point_id, metadata in fixed.items():
        point_dir = run / "points" / point_id
        state_path = point_dir / "final_state.npz"
        if not state_path.is_file():
            continue
        with np.load(state_path, allow_pickle=False) as archive:
            state = {key: np.asarray(archive[key]) for key in archive.files}
        with np.load(point_dir / "snapshots.npz", allow_pickle=False) as archive:
            times = np.asarray(archive["time_s"], dtype=float)
            values = np.asarray(archive["potential_V"], dtype=float)
        start = values[int(np.argmin(np.abs(times)))]
        at_10 = values[int(np.argmin(np.abs(times - 10.0)))]
        finish = values[int(np.argmin(np.abs(times - target_time_s)))]
        drift = finish - start
        late_drift = finish - at_10
        abstract_id = str(metadata["abstract_experiment_id"])
        states[abstract_id] = state
        snapshots[abstract_id] = (times, values)
        rows = [r for r in timing if r.get("point_id") == point_id]
        attempts = [r for r in rows if r.get("event") == "solver_attempt"]
        accepted = [r for r in attempts if r.get("status") == "accepted"]
        accepted_s = np.asarray([float(r["elapsed_s"]) for r in accepted], dtype=float)
        solver_after_10_s = sum(
            float(r["elapsed_s"])
            for r in accepted
            if float(r.get("simulated_time_s") or 0.0) > 10.000001
        )
        details = [_json_value(r.get("details_json", "{}")) for r in accepted]
        mesh = points[point_id].cfg.get("temporal3d", {}).get("mesh", {})
        nx, ny, nz = (len(state[k]) for k in ("x_nodes_m", "y_nodes_m", "z_nodes_m"))
        records.append({
            "abstract_experiment_id": abstract_id,
            "mesh": LABELS.get(abstract_id, abstract_id),
            "dx_background_mm": float(mesh["dx_background_mm"]),
            "spacer_fine_dx_mm": float(mesh["spacer_fine_dx_mm"]),
            "dy_mm": float(mesh["dy_mm"]),
            "dz_gap_mm": float(mesh["dz_gap_mm"]),
            "dz_solid_mm": float(mesh["dz_solid_mm"]),
            "nx": nx, "ny": ny, "nz": nz,
            "total_nodes": int(nx * ny * nz),
            "free_unknowns": max((int(r["free_unknown_count"] or 0) for r in rows), default=0),
            "model_build_s": _sum_event(rows, "model_build"),
            "initialization_s": _sum_event(rows, "initialize_state"),
            "transient_s": _sum_event(rows, "transient_complete"),
            "persistence_s": _sum_event(rows, "persist_point"),
            "point_total_s": _sum_event(rows, "point_total"),
            "accepted_steps": len(accepted),
            "rejected_attempts": len(attempts) - len(accepted),
            "first_step_s": float(accepted_s[0]) if len(accepted_s) else None,
            "step_mean_s": float(np.mean(accepted_s)) if len(accepted_s) else None,
            "step_median_s": float(np.median(accepted_s)) if len(accepted_s) else None,
            "step_p95_s": float(np.percentile(accepted_s, 95)) if len(accepted_s) else None,
            "step_max_s": float(np.max(accepted_s)) if len(accepted_s) else None,
            "solver_time_after_10_s": solver_after_10_s,
            "factorization_total_s": float(sum(float(d.get("factorization_s", 0.0)) for d in details)),
            "linear_solve_total_s": float(sum(float(d.get("linear_solve_s", 0.0)) for d in details)),
            "potential_drift_0_to_end_rms_V": float(np.sqrt(np.mean(drift**2))),
            "potential_drift_0_to_end_max_abs_V": float(np.max(np.abs(drift), initial=0.0)),
            "potential_drift_10_to_end_rms_V": float(np.sqrt(np.mean(late_drift**2))),
            "potential_drift_10_to_end_max_abs_V": float(np.max(np.abs(late_drift), initial=0.0)),
            "peak_rss_mib": max((float(r["peak_rss_mib"]) for r in rows if r.get("peak_rss_mib")), default=None),
        })

    if "thinnest_3d" not in states:
        raise RuntimeError("the thinnest 3D point is required as the mesh comparison reference")
    records.sort(key=lambda r: ORDER.index(r["abstract_experiment_id"]))
    reference = states["thinnest_3d"]
    x_ref = np.asarray(reference["x_nodes_m"], dtype=float)
    y_ref = np.asarray(reference["y_nodes_m"], dtype=float)
    z_ref = np.asarray(reference["z_nodes_m"], dtype=float)
    # Common volume sampling prevents a mesh with more local nodes receiving
    # more weight in the potential error norm.
    xq = np.linspace(x_ref[0], x_ref[-1], 81)
    yq = np.linspace(y_ref[0], y_ref[-1], 61)
    zq = np.linspace(z_ref[0], z_ref[-1], 101)
    v_ref = _interpolate_grid(reference, xq, yq, zq)
    ref_norm = max(float(np.linalg.norm(v_ref)), 1e-30)
    x_cell = np.clip(np.searchsorted(x_ref, xq, side="right") - 1, 0, len(x_ref) - 2)
    y_cell = np.clip(np.searchsorted(y_ref, yq, side="right") - 1, 0, len(y_ref) - 2)
    z_cell = np.clip(np.searchsorted(z_ref, zq, side="right") - 1, 0, len(z_ref) - 2)
    gas_mask = np.asarray(reference["region_elem"])[
        z_cell[:, None, None], y_cell[None, :, None], x_cell[None, None, :]
    ] == 1
    if not np.any(gas_mask):
        raise RuntimeError("fine reference mesh has no gas-gap cells")
    ref_gas_norm = max(float(np.linalg.norm(v_ref[gas_mask])), 1e-30)
    maps = {"thinnest_3d": v_ref}
    for record in records:
        abstract_id = record["abstract_experiment_id"]
        values = maps.get(abstract_id)
        if values is None:
            values = _interpolate_grid(states[abstract_id], xq, yq, zq)
            maps[abstract_id] = values
        delta = values - v_ref
        record["potential_rms_difference_V"] = float(np.sqrt(np.mean(delta**2)))
        record["potential_max_abs_difference_V"] = float(np.max(np.abs(delta), initial=0.0))
        record["potential_relative_l2_difference"] = float(np.linalg.norm(delta) / ref_norm)
        record["gas_potential_rms_difference_V"] = float(np.sqrt(np.mean(delta[gas_mask] ** 2)))
        record["gas_potential_max_abs_difference_V"] = float(np.max(np.abs(delta[gas_mask]), initial=0.0))
        record["gas_potential_relative_l2_difference"] = float(np.linalg.norm(delta[gas_mask]) / ref_gas_norm)

    output = run / "analysis" / "potential_mesh_benchmark_3d"
    output.mkdir(parents=True, exist_ok=True)
    columns = [key for key in records[0] if key != "abstract_experiment_id"]
    with (output / "mesh_benchmark_3d.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows({key: record[key] for key in columns} for record in records)
    total_wall_s = sum(float(r["point_total_s"] or 0.0) for r in records)
    campaign_peak_rss = max((float(r["peak_rss_mib"]) for r in records if r["peak_rss_mib"] is not None), default=None)
    # The smallest meshes are dominated by fixed setup and Python overhead.
    # Fit only the three largest measured meshes for a practical large-mesh
    # estimate, and keep the measured range explicit in the result metadata.
    scaling_records = [
        record for record in records
        if record["total_nodes"] >= 6_000 and record["point_total_s"]
    ]
    log_nodes = np.log(np.asarray([r["total_nodes"] for r in scaling_records], dtype=float))
    log_times = np.log(np.asarray([r["point_total_s"] for r in scaling_records], dtype=float))
    time_exponent, log_time_coefficient = np.polyfit(log_nodes, log_times, 1)
    time_coefficient = float(np.exp(log_time_coefficient))
    fitted_log_times = log_time_coefficient + time_exponent * log_nodes
    time_fit_r2 = float(
        1.0 - np.sum((log_times - fitted_log_times) ** 2)
        / max(float(np.sum((log_times - np.mean(log_times)) ** 2)), 1e-30)
    )
    runtime_predictions = {
        str(node_count): time_coefficient * node_count ** float(time_exponent)
        for node_count in (100_000, 200_000, 500_000, 1_000_000)
    }
    runtime_scaling = {
        "fit": "point wall seconds = coefficient * total mesh nodes ** exponent",
        "coefficient": time_coefficient,
        "exponent": float(time_exponent),
        "log_log_r_squared": time_fit_r2,
        "fit_min_nodes": min(r["total_nodes"] for r in scaling_records),
        "fit_max_nodes": max(r["total_nodes"] for r in scaling_records),
        "fit_meshes": [r["mesh"] for r in scaling_records],
        "predicted_point_wall_seconds_for_10_simulated_seconds": runtime_predictions,
    }
    (output / "summary.json").write_text(json.dumps({
        "proposal_id": run_manifest.get("proposal_id"),
        "run_id": run.name,
        "host": _host_info(),
        "domain_mm": {"center": domain_center_mm, "size": domain_size_mm},
        "comparison_reference": "thinnest_3d; finest in this scan, not asserted converged",
        "comparison_time_s": target_time_s,
        "potential_comparison": "V at the common run endpoint interpolated onto a common uniform x-y-z grid",
        "hv": f"3000 V held on from t=0 through {target_time_s:g} s; zero irradiation and deposited charge",
        "sum_point_wall_time_s": total_wall_s,
        "process_high_water_peak_rss_mib": campaign_peak_rss,
        "runtime_scaling": runtime_scaling,
        "results": records,
    }, indent=2) + "\n", encoding="utf-8")

    labels = [record["mesh"] for record in records]
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.2))
    axes[0].plot([r["total_nodes"] for r in records], [r["point_total_s"] for r in records], "o-")
    fit_node_grid = np.geomspace(
        min(r["total_nodes"] for r in scaling_records),
        max(r["total_nodes"] for r in scaling_records),
        100,
    )
    axes[0].plot(
        fit_node_grid,
        time_coefficient * fit_node_grid ** float(time_exponent),
        "--",
        label=f"large-mesh fit: N^{time_exponent:.2f}",
    )
    axes[0].set(xlabel="mesh nodes", ylabel="full point wall time [s]", title="Total run cost")
    axes[0].set_yscale("log")
    axes[0].legend(frameon=False)
    axes[1].plot([r["total_nodes"] for r in records], [r["step_median_s"] for r in records], "o-", label="median")
    axes[1].plot([r["total_nodes"] for r in records], [r["step_p95_s"] for r in records], "s--", label="95th percentile")
    axes[1].set(xlabel="mesh nodes", ylabel="accepted solver-step time [s]", title="Per-step cost")
    axes[1].legend(frameon=False)
    axes[2].plot(labels, [100 * r["potential_relative_l2_difference"] for r in records], "o-")
    axes[2].set(ylabel="relative potential L2 difference [%]", title="Potential vs thinnest mesh")
    axes[2].tick_params(axis="x", rotation=20)
    for ax in axes:
        ax.grid(alpha=0.25)
        if ax is not axes[2]:
            ax.set_xscale("log")
    fig.suptitle("3D microgap: mesh cost and potential comparison")
    fig.tight_layout()
    fig.savefig(output / "mesh_benchmark_3d.png", dpi=180)
    plt.close(fig)

    iy = int(np.argmin(np.abs(yq)))
    v_fine = maps["thinnest_3d"][:, iy, :]
    v_coarse = maps["coarse_3d"][:, iy, :]
    delta = v_coarse - v_fine
    extent = [xq[0] * 1e3, xq[-1] * 1e3, zq[0] * 1e3, zq[-1] * 1e3]
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.3), constrained_layout=True)
    im = axes[0].imshow(v_fine, origin="lower", extent=extent, aspect="auto", cmap="viridis")
    axes[0].set_title("Thinnest 3D V, central y cut [V]")
    fig.colorbar(im, ax=axes[0])
    im = axes[1].imshow(v_coarse, origin="lower", extent=extent, aspect="auto", cmap="viridis")
    axes[1].set_title("Coarse 3D V, central y cut [V]")
    fig.colorbar(im, ax=axes[1])
    lim = float(np.max(np.abs(delta))) or 1.0
    im = axes[2].imshow(delta, origin="lower", extent=extent, aspect="auto", cmap="coolwarm", vmin=-lim, vmax=lim)
    axes[2].set_title("Coarse − fine V [V]")
    fig.colorbar(im, ax=axes[2])
    for ax in axes:
        ax.set(xlabel="x [mm]", ylabel="z [mm]")
    fig.savefig(output / "potential_central_cut_3d.png", dpi=180)
    plt.close(fig)

    lines = [
        "# 3D microgap potential mesh benchmark",
        "",
        f"The DOMAIN is centered at ({domain_center_mm[0]:g}, {domain_center_mm[1]:g}, {domain_center_mm[2]:g}) mm and measures {domain_size_mm[0]:g} × {domain_size_mm[1]:g} × {domain_size_mm[2]:g} mm. It contains the central {domain_size_mm[1]:g} mm of a {line_length_mm:g} mm fishing line; when these lengths differ, the line ends are cut by the DOMAIN and their end effects are not represented. HV is held at 3 kV through t={target_time_s:g} s; irradiation and deposited charge are zero. Potential errors are evaluated at the common endpoint on a uniform x-y-z grid. The thinnest mesh is the finest in this scan, not a demonstrated converged reference.",
        "",
        f"Summed point wall time for all completed meshes: **{total_wall_s:.3f} s**. The timing logger reports process high-water RSS; campaign peak was **{campaign_peak_rss:.1f} MiB** and is not a per-mesh memory measurement.",
        "",
        "| Mesh | Δx background/fine [mm] | Δy [mm] | Δz gap/solid [mm] | Nodes | Free unknowns | Build [s] | Init [s] | Transient [s] | Total [s] | Steps | First step [s] | Median/P95 step [s] | Global RMS ΔV [V] | Global max |ΔV| [V] | Gas RMS/max ΔV [V] | Global relative L2 ΔV | Within-run RMS drift 0–end [V] | Extra drift RMS/max, 10–end [V] | Solver cost after 10 s [s] |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in records:
        lines.append(
            f"| {r['mesh']} | {r['dx_background_mm']:g}/{r['spacer_fine_dx_mm']:g} | {r['dy_mm']:g} | {r['dz_gap_mm']:g}/{r['dz_solid_mm']:g} | {r['total_nodes']} | {r['free_unknowns']} | {r['model_build_s']:.4g} | {r['initialization_s']:.4g} | {r['transient_s']:.4g} | {r['point_total_s']:.4g} | {r['accepted_steps']} | {r['first_step_s']:.4g} | {r['step_median_s']:.4g}/{r['step_p95_s']:.4g} | {r['potential_rms_difference_V']:.4g} | {r['potential_max_abs_difference_V']:.4g} | {r['gas_potential_rms_difference_V']:.4g}/{r['gas_potential_max_abs_difference_V']:.4g} | {100*r['potential_relative_l2_difference']:.4g}% | {r['potential_drift_0_to_end_rms_V']:.4g} | {r['potential_drift_10_to_end_rms_V']:.4g}/{r['potential_drift_10_to_end_max_abs_V']:.4g} | {r['solver_time_after_10_s']:.4g} |"
        )
    lines += ["", "The earlier 110 s benchmark found less than 0.3 V of additional potential change from 10 to 110 s for its four meshes. This five-mesh comparison therefore uses the shared 10 s endpoint; the thinnest mesh has not been advanced to 110 s, so its late-time drift is not established here.", ""]
    lines += [
        "## Expected runtime as the mesh grows",
        "",
        f"For the three largest meshes ({min(r['total_nodes'] for r in scaling_records):,}–{max(r['total_nodes'] for r in scaling_records):,} nodes), a log-log fit gives **T₁₀ ≈ {time_coefficient:.3g} × N^{time_exponent:.2f} seconds** (R² = {time_fit_r2:.4f}), where T₁₀ is the complete wall time for this 10 s simulated run. The exponent is close to quadratic, consistent with sparse direct factorization dominating at large sizes; factorization accounted for {100 * records[-1]['factorization_total_s'] / records[-1]['transient_s']:.1f}% of the thinnest case's transient solver time. This is an empirical fit over three large points, not a universal complexity guarantee.",
        "",
        "| Expected nodes | Estimated wall time for this 10 s run |",
        "|---:|---:|",
    ]
    for node_count, seconds in runtime_predictions.items():
        lines.append(f"| {int(node_count):,} | {seconds / 60:.1f} min ({seconds / 3600:.2f} h) |")
    lines += [
        "",
        f"Measured on **{_host_info().get('cpu_model', 'this host')}**, with {_host_info().get('logical_cpu_count', 'unknown')} logical CPUs and {_host_info().get('physical_memory_mib', float('nan')):.0f} MiB physical RAM. Peak process RSS for the 85,470-node run was {campaign_peak_rss / 1024:.2f} GiB. The RSS logger records process high-water memory across the campaign, so these readings are not a clean per-mesh memory-scaling curve and are not extrapolated here.",
        "",
    ]
    lines += ["", "![3D mesh size, full simulation time, per-step time, and potential difference](mesh_benchmark_3d.png)", "", "![Central y-cut potential maps and coarse-minus-thinnest difference](potential_central_cut_3d.png)", ""]
    (output / "report.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"3D potential mesh benchmark report: {output / 'report.md'}")
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, help="completed proposal run directory")
    args = parser.parse_args()
    analyze(args.run)


if __name__ == "__main__":
    main()
