#!/usr/bin/env python3
from __future__ import annotations

"""Compare two-gap spacer layouts and their irradiation response."""

import csv
import argparse
import json
from pathlib import Path
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
import numpy as np

from mrpc_analysis.shared.store import fixed_experiment_ids_for_dimension


def _widths(nodes: np.ndarray) -> np.ndarray:
    edges = np.empty(len(nodes) + 1, dtype=float)
    edges[1:-1] = 0.5 * (nodes[:-1] + nodes[1:])
    edges[0] = nodes[0] - 0.5 * (nodes[1] - nodes[0])
    edges[-1] = nodes[-1] + 0.5 * (nodes[-1] - nodes[-2])
    return np.diff(edges)


def _weighted_percentile(values: np.ndarray, weights: np.ndarray, q: float) -> float:
    order = np.argsort(values)
    cdf = np.cumsum(weights[order])
    return float(values[order[min(np.searchsorted(cdf, q * cdf[-1] / 100.0), len(values) - 1)]])


def _read_point(point_dir: Path) -> dict:
    manifest = json.loads((point_dir / "manifest.json").read_text(encoding="utf-8"))
    if not manifest["execution"].get("completed"):
        raise RuntimeError(f"incomplete fixed experiment: {point_dir.name}")
    cfg = manifest["point"]["cfg"]
    with np.load(point_dir / "history.npz", allow_pickle=False) as data:
        times = np.asarray(data["time_s"], dtype=float)
        potential = np.asarray(data["potential_V"], dtype=float)
    with np.load(point_dir / "diagnostics.npz", allow_pickle=False) as data:
        diagnostic_times = np.asarray(data["time_s"], dtype=float)
        field_change = np.asarray(data["max_gap_field_change_fraction"], dtype=float)
    with np.load(point_dir / "final_state.npz", allow_pickle=False) as data:
        x = np.asarray(data["x_nodes_m"], dtype=float)
        z = np.asarray(data["z_nodes_m"], dtype=float)
        sigma = np.asarray(data["material_conductivity_S_m"], dtype=float)
        epsilon = np.asarray(data["material_permittivity_F_m"], dtype=float)
        blocked = np.asarray(data["blocked_columns"], dtype=bool)
    nx, nz = len(x), len(z)
    if potential.shape[1] != nx * nz:
        raise ValueError(f"potential history has an unexpected shape in {point_dir.name}")
    geometry = cfg["geometry"]
    electrical = cfg["electrical"]
    origin_x = float(cfg.get("world", {}).get("detector_origin_x_mm", 0.0)) * 1e-3
    width_m = float(geometry["domain_mm"]) * 1e-3
    gap_m = float(geometry["gap_mm"]) * 1e-3
    glass_m = float(geometry["glass_thickness_mm"]) * 1e-3
    origin_z = float(cfg.get("world", {}).get("detector_origin_z_mm", 0.0)) * 1e-3
    n_gaps = int(geometry["n_gaps"])
    if blocked.ndim == 1:
        blocked = np.broadcast_to(blocked, (n_gaps, nx))
    if blocked.shape != (n_gaps, nx):
        raise ValueError(f"blocked-column mask has an unexpected shape in {point_dir.name}")
    weights = _widths(x)
    in_detector = (x >= origin_x) & (x <= origin_x + width_m)
    nominal_field = float(electrical["voltage_per_gap_V"]) / gap_m
    lower_rows = [
        int(np.argmin(np.abs(z - (origin_z + (g + 1) * glass_m + g * gap_m))))
        for g in range(n_gaps)
    ]
    # Interface coordinates follow the stacked sequence: lower glass, gap, glass, gap, ...
    upper_rows = [
        int(np.argmin(np.abs(z - (origin_z + (g + 1) * glass_m + (g + 1) * gap_m))))
        for g in range(n_gaps)
    ]
    fields = np.empty((len(times), n_gaps, nx), dtype=float)
    for ti, flat in enumerate(potential):
        grid = flat.reshape(nz, nx)
        for gap_index, (lo, hi) in enumerate(zip(lower_rows, upper_rows)):
            fields[ti, gap_index] = np.abs(grid[hi] - grid[lo]) / gap_m
    rate = float(manifest["point"].get("rate_hz_cm2", 0.0))
    layout = str(manifest["point"].get("layout", "staggered"))
    schedule = manifest["execution"].get("operation_schedule", {})
    events = schedule.get("events", [])
    flux_on = float(next(e["time_s"] for e in events if e.get("flux_scale") == 1.0))
    flux_off = float(next(e["time_s"] for e in events if e.get("flux_scale") == 0.0))
    hv_off = float(next(e["time_s"] for e in events if e.get("hv_scale") == 0.0))
    exact = np.flatnonzero(np.isclose(times, flux_off, rtol=0.0, atol=1e-10))
    flux_off_index = int(exact[0]) if len(exact) else int(np.flatnonzero(times < flux_off)[-1])
    return {
        "point_dir": point_dir,
        "point_id": manifest["point"]["point_id"],
        "experiment": point_dir.name.split("__p", 1)[0],
        "layout": layout,
        "rate": rate,
        "times": times,
        "fields": fields,
        "x": x,
        "z": z,
        "weights": weights,
        "valid": np.stack([in_detector & ~blocked[g] for g in range(n_gaps)]),
        "sigma": sigma,
        "epsilon": epsilon,
        "potential": potential,
        "flux_on": flux_on,
        "flux_off": flux_off,
        "hv_off": hv_off,
        "flux_off_index": flux_off_index,
        "nominal_field": nominal_field,
        "diagnostic_times": diagnostic_times,
        "field_change": field_change,
        "execution": manifest["execution"],
        "cfg": cfg,
    }


def _metrics(point: dict, ti: int, gap_index: int) -> dict[str, float]:
    valid = point["valid"][gap_index]
    values = point["fields"][ti, gap_index, valid] / 1e5
    weights = point["weights"][valid]
    mean = float(np.average(values, weights=weights))
    p10 = _weighted_percentile(values, weights, 10.0)
    p50 = _weighted_percentile(values, weights, 50.0)
    p90 = _weighted_percentile(values, weights, 90.0)
    std = float(np.sqrt(np.average((values - mean) ** 2, weights=weights)))
    return {"mean": mean, "min": float(np.min(values)), "max": float(np.max(values)),
            "p1": _weighted_percentile(values, weights, 1.0),
            "p5": _weighted_percentile(values, weights, 5.0),
            "p10": p10, "p50": p50, "p90": p90,
            "p95": _weighted_percentile(values, weights, 95.0),
            "p99": _weighted_percentile(values, weights, 99.0),
            "spread": p90 - p10, "full_range": float(np.max(values) - np.min(values)), "std": std,
            "cv_percent": 100.0 * std / mean if mean > 0.0 else float("nan")}


def _stabilization(point: dict) -> float | None:
    cfg = point["cfg"].get("analysis", {})
    window = float(cfg.get("stabilization_window_s", 100.0))
    tol = float(cfg.get("stabilization_relative_tolerance", 0.001))
    required = int(cfg.get("stabilization_consecutive_samples", 3))
    hits = 0
    for i, time_s in enumerate(point["diagnostic_times"]):
        if time_s < point["flux_on"] + window or time_s >= point["flux_off"]:
            hits = 0
            continue
        start = int(np.searchsorted(point["diagnostic_times"], time_s - window, side="left"))
        if float(np.sum(point["field_change"][start + 1:i + 1])) <= tol:
            hits += 1
            if hits >= required:
                return float(time_s)
        else:
            hits = 0
    return None


def _plot_maps(point: dict, output: Path) -> None:
    ti = point["flux_off_index"]
    nx, nz = len(point["x"]), len(point["z"])
    potential = point["potential"][ti].reshape(nz, nx)
    x, z = point["x"], point["z"]
    dx, dz = np.diff(x), np.diff(z)
    ex = -0.5 * ((potential[:-1, 1:] - potential[:-1, :-1]) / dx[None, :]
                 + (potential[1:, 1:] - potential[1:, :-1]) / dx[None, :])
    ez = -0.5 * ((potential[1:, :-1] - potential[:-1, :-1]) / dz[:, None]
                 + (potential[1:, 1:] - potential[:-1, 1:]) / dz[:, None])
    emap = np.hypot(ex, ez) / 1e5
    sigma = np.ma.masked_less_equal(point["sigma"], 0.0)
    fig, axes = plt.subplots(4, 1, figsize=(11, 9), constrained_layout=True)
    specs = [
        (sigma, "Conductivity σ [S/m]", "magma", LogNorm(vmin=1e-18, vmax=max(1e-17, float(np.max(sigma)))), "flat"),
        (point["epsilon"], "Permittivity ε [F/m]", "viridis", None, "auto"),
        (potential, "Potential V [V]", "viridis", None, "auto"),
        (emap, "|E| [kV/cm]", "inferno", None, "flat"),
    ]
    for ax, (values, label, cmap, norm, shading) in zip(axes, specs):
        mesh = ax.pcolormesh(x * 1e3, z * 1e3, values, shading=shading, cmap=cmap, norm=norm)
        fig.colorbar(mesh, ax=ax, label=label, fraction=0.035, pad=0.02)
        ax.set_xlabel("x [mm]")
        ax.set_ylabel("z [mm]")
        ax.set_aspect("equal", adjustable="box")
        ax.set_xlim(x[0] * 1e3, x[-1] * 1e3)
        ax.set_ylim(z[0] * 1e3, z[-1] * 1e3)
        ax.set_title(label)
    fig.suptitle(f"{point['layout'].title()} two-gap case before flux off (t={point['flux_off']:g} s)")
    fig.savefig(output, dpi=170)
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("run", type=Path)
    parser.add_argument("--coarse-reference-run", type=Path)
    args = parser.parse_args()
    run = args.run.resolve()
    selected = fixed_experiment_ids_for_dimension(run, "2D")
    points_dir = run / "points"
    points = [_read_point(p) for p in sorted(points_dir.iterdir()) if p.is_dir() and p.name in selected]
    rates = sorted({p["rate"] for p in points if p["rate"] > 0.0})
    layouts = ("aligned", "staggered")
    if len(points) != 2 * (len(rates) + 1):
        raise RuntimeError(f"expected active points at {len(rates)} rates plus one dark control per layout; found {len(points)} points")
    active = {(p["layout"], p["rate"]): p for p in points if p["rate"] > 0.0}
    dark = {p["layout"]: p for p in points if p["rate"] == 0.0}
    if set(active) != {(layout, rate) for layout in layouts for rate in rates} or set(dark) != set(layouts):
        raise RuntimeError("expected each layout at every positive rate and one dark control per layout")

    output = run / "analysis"
    output.mkdir(parents=True, exist_ok=True)
    timeseries_path = output / "gap_field_timeseries.csv"
    temporal_rows = []
    for point in points:
        for ti, time_s in enumerate(point["times"]):
            for gi in range(point["fields"].shape[1]):
                metrics = _metrics(point, ti, gi)
                temporal_rows.append({
                    "experiment": point["experiment"],
                    "layout": point["layout"],
                    "rate_Hz_cm2": point["rate"],
                    "sample_index": ti,
                    "time_s": time_s,
                    "gap_index_1based": gi + 1,
                    "mean_field_kV_cm": metrics["mean"],
                    "min_field_kV_cm": metrics["min"],
                    "max_field_kV_cm": metrics["max"],
                    "p5_field_kV_cm": metrics["p5"],
                    "p10_field_kV_cm": metrics["p10"],
                    "p50_field_kV_cm": metrics["p50"],
                    "p90_field_kV_cm": metrics["p90"],
                    "p95_field_kV_cm": metrics["p95"],
                    "p99_field_kV_cm": metrics["p99"],
                    "p90_p10_spread_kV_cm": metrics["spread"],
                    "min_max_range_kV_cm": metrics["full_range"],
                    "spatial_cv_percent": metrics["cv_percent"],
                })
    with timeseries_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(temporal_rows[0]))
        writer.writeheader()
        writer.writerows(temporal_rows)

    spread_rows = []
    point_summary = {}
    for layout in layouts:
      for rate in rates:
        point = active[(layout, rate)]
        control = dark[layout]
        for gi in range(2):
            active_metric = _metrics(point, point["flux_off_index"], gi)
            dark_metric = _metrics(control, control["flux_off_index"], gi)
            spread_rows.append({
                "layout": layout,
                "rate_Hz_cm2": rate,
                "active_experiment": point["experiment"],
                "dark_control": control["experiment"],
                "gap_index_1based": gi + 1,
                "active_mean_field_kV_cm": active_metric["mean"],
                "dark_mean_field_kV_cm": dark_metric["mean"],
                "irradiation_shift_mean_kV_cm": active_metric["mean"] - dark_metric["mean"],
                "active_min_field_kV_cm": active_metric["min"],
                "active_max_field_kV_cm": active_metric["max"],
                "active_min_max_range_kV_cm": active_metric["full_range"],
                "dark_min_max_range_kV_cm": dark_metric["full_range"],
                "active_p90_p10_spread_kV_cm": active_metric["spread"],
                "dark_p90_p10_spread_kV_cm": dark_metric["spread"],
                "irradiation_change_in_spread_kV_cm": active_metric["spread"] - dark_metric["spread"],
                "active_spatial_cv_percent": active_metric["cv_percent"],
                "dark_spatial_cv_percent": dark_metric["cv_percent"],
                "irradiated_stabilization_time_s": _stabilization(point),
            })
        key = f"{layout}_{rate:g}_Hz_cm2"
        point_summary[key] = {
            "end_time_s": float(point["times"][-1]),
            "accepted_steps": int(point["execution"]["supersteps"]),
            "stabilization_time_during_irradiation_s": _stabilization(point),
            "field_before_flux_off_by_gap_kV_cm": [
                _metrics(point, point["flux_off_index"], gi)["mean"] for gi in range(2)
            ],
        }
        _plot_maps(point, output / f"pre_flux_off_maps_{layout}_{rate:g}_Hz_cm2.png")

    spread_path = output / "pre_flux_off_spread_comparison.csv"
    with spread_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(spread_rows[0]))
        writer.writeheader()
        writer.writerows(spread_rows)

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), sharey=True)
    colors = {"staggered": "#c0392b", "aligned": "#2471a3"}
    for gi, ax in enumerate(axes):
        for layout in layouts:
            control = dark[layout]
            mean_values = [_metrics(control, ti, gi)["mean"] for ti in range(len(control["times"]))]
            ax.plot(control["times"], mean_values, color=colors[layout], linestyle=":",
                    linewidth=1.2, label=f"{layout}; dark")
            for ri, rate in enumerate(rates):
                point = active[(layout, rate)]
                mean_values = [_metrics(point, ti, gi)["mean"] for ti in range(len(point["times"]))]
                ax.plot(point["times"], mean_values, color=colors[layout],
                        linestyle=("-" if ri == 0 else "--"), linewidth=1.4,
                        label=f"{layout}; {rate/1000:g} kHz/cm²")
        ax.axvspan(100.0, 1000.0, color="#fdae61", alpha=0.16)
        ax.axvline(100.0, color="0.35", linestyle=":", linewidth=0.8)
        ax.axvline(1000.0, color="0.35", linestyle=":", linewidth=0.8)
        ax.set_title(f"Gap {gi + 1}")
        ax.set_xlabel("Time [s]")
        ax.grid(alpha=0.25)
    axes[0].set_ylabel("Width-weighted effective field [kV/cm]")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.08))
    fig.suptitle("Two-gap aligned versus staggered spacer response", y=1.11)
    fig.tight_layout()
    fig.savefig(output / "gap_field_layout_comparison.png", dpi=170, bbox_inches="tight")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    xloc = np.arange(2)
    width = 0.8 / (2 * len(rates))
    bars = []
    labels = []
    for ri, rate in enumerate(rates):
      for li, layout in enumerate(layouts):
        shift = [float(row["irradiation_change_in_spread_kV_cm"])
                 for row in spread_rows if row["layout"] == layout and row["rate_Hz_cm2"] == rate]
        offset = (ri * 2 + li - (2 * len(rates) - 1) / 2) * width
        ax.bar(xloc + offset, shift, width, color=colors[layout],
               alpha=1.0 if ri == 0 else 0.55,
               label=f"{rate/1000:g} kHz/cm²; {layout}")
    ax.set_xticks(xloc, ["Gap 1", "Gap 2"])
    ax.axhline(0.0, color="black", linewidth=0.8)
    ax.set_ylabel("Irradiation-induced change in P90−P10 [kV/cm]")
    ax.set_title("Irradiation-induced field spread beyond the dark geometry")
    ax.legend()
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(output / "irradiation_induced_field_spread.png", dpi=170)
    plt.close(fig)

    report = {
        "analysis_note": "A two-gap sensitivity test. It can test this modeled layout and closure, not establish a universal multigap design conclusion.",
        "criterion": {
            "field_change_window_s": float(points[0]["cfg"]["analysis"]["stabilization_window_s"]),
            "relative_tolerance": float(points[0]["cfg"]["analysis"]["stabilization_relative_tolerance"]),
            "consecutive_samples": int(points[0]["cfg"]["analysis"]["stabilization_consecutive_samples"]),
        },
        "active_cases": point_summary,
        "pre_flux_off_spread_comparison": spread_rows,
    }
    (output / "two_gap_staggered_summary.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    layout_summary = {}
    for rate in rates:
      for layout in layouts:
        selected_rows = [row for row in spread_rows if row["layout"] == layout and row["rate_Hz_cm2"] == rate]
        layout_summary[(layout, rate)] = {
            "mean_active_field_kV_cm": float(np.mean([row["active_mean_field_kV_cm"] for row in selected_rows])),
            "mean_dark_field_kV_cm": float(np.mean([row["dark_mean_field_kV_cm"] for row in selected_rows])),
            "mean_irradiation_shift_kV_cm": float(np.mean([row["irradiation_shift_mean_kV_cm"] for row in selected_rows])),
            "mean_irradiation_induced_p90_p10_increase_kV_cm": float(np.mean([row["irradiation_change_in_spread_kV_cm"] for row in selected_rows])),
            "largest_active_local_min_max_range_kV_cm": float(max(row["active_min_max_range_kV_cm"] for row in selected_rows)),
            "stabilization_time_s": float(selected_rows[0]["irradiated_stabilization_time_s"]),
        }
    report_lines = ["# Two-gap staggered-spacer irradiation result", "",
                    "The following values compare each irradiated run with the corresponding dark control on the same mesh. The P90−P10 statistic is a robust measure of lateral field variation; it does not by itself establish detector performance.", ""]
    for rate in rates:
        staggered_spread = layout_summary[("staggered", rate)]["mean_irradiation_induced_p90_p10_increase_kV_cm"]
        aligned_spread = layout_summary[("aligned", rate)]["mean_irradiation_induced_p90_p10_increase_kV_cm"]
        staggered_range = layout_summary[("staggered", rate)]["largest_active_local_min_max_range_kV_cm"]
        aligned_range = layout_summary[("aligned", rate)]["largest_active_local_min_max_range_kV_cm"]
        nominal_kV_cm = float(active[("staggered", rate)]["nominal_field"] / 1e5)
        report_lines += [f"## {rate/1000:g} kHz/cm²", "",
            f"Mean irradiation-induced P90−P10 increase: {staggered_spread:.3f} kV/cm staggered and {aligned_spread:.3f} kV/cm aligned.",
            f"Difference associated with staggering: {staggered_spread-aligned_spread:.3f} kV/cm ({100*(staggered_spread-aligned_spread)/nominal_kV_cm:.3f}% of nominal field).",
            f"Largest active local min-to-max range: {staggered_range:.2f} kV/cm staggered; {aligned_range:.2f} kV/cm aligned.", ""]
    report_lines += ["## Interpretation and limitations", "",
        "This is a two-gap 2D slice with one 2 mm disk per gap, direct electrode bias, a 0.30 mm Lippmann–Riegler closure, and uniform flux. It tests whether the modeled staggered layout produces greater lateral field spread than the matched aligned layout. It does not establish a universal design conclusion or a detector-performance penalty. The refined mesh and the 10 kHz/cm² comparison with the earlier mesh are useful sensitivity checks, but they are not a full mesh-convergence study.", "",
        "Flux starts at 100 s and ends at 1000 s; the runs continue through flux-off relaxation and HV-off discharge to 2500 s. See the CSV tables and plots for per-gap values.", ""]
    if args.coarse_reference_run:
        ref = args.coarse_reference_run.resolve() / "analysis" / "pre_flux_off_spread_comparison.csv"
        if not ref.exists():
            raise FileNotFoundError(f"coarse reference comparison not found: {ref}")
        with ref.open(newline="", encoding="utf-8") as handle:
            old_rows = list(csv.DictReader(handle))
        fine_rows = [r for r in spread_rows if r["rate_Hz_cm2"] == 10000.0]
        comparisons = []
        for row in fine_rows:
            old = next(r for r in old_rows if r["layout"] == row["layout"] and int(r["gap_index_1based"]) == row["gap_index_1based"])
            comparisons.append({"layout": row["layout"], "gap_index_1based": row["gap_index_1based"],
                "coarse_active_mean_kV_cm": old["active_mean_field_kV_cm"], "fine_active_mean_kV_cm": row["active_mean_field_kV_cm"],
                "active_mean_difference_kV_cm": float(row["active_mean_field_kV_cm"])-float(old["active_mean_field_kV_cm"]),
                "coarse_active_spread_kV_cm": old["active_p90_p10_spread_kV_cm"], "fine_active_spread_kV_cm": row["active_p90_p10_spread_kV_cm"],
                "active_spread_difference_kV_cm": float(row["active_p90_p10_spread_kV_cm"])-float(old["active_p90_p10_spread_kV_cm"]),
                "coarse_irradiation_spread_increase_kV_cm": old["irradiation_change_in_spread_kV_cm"], "fine_irradiation_spread_increase_kV_cm": row["irradiation_change_in_spread_kV_cm"],
                "irradiation_spread_increase_difference_kV_cm": float(row["irradiation_change_in_spread_kV_cm"])-float(old["irradiation_change_in_spread_kV_cm"])})
        path = output / "mesh_refinement_10k_comparison.csv"
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(comparisons[0])); writer.writeheader(); writer.writerows(comparisons)
        report_lines += ["## Mesh sensitivity at 10 kHz/cm²", "", f"Compared with `{ref.parent.parent.name}`, the maximum absolute change in the gap-averaged mean field was {max(abs(r['active_mean_difference_kV_cm']) for r in comparisons):.4g} kV/cm; the maximum absolute change in the irradiation-induced P90−P10 increase was {max(abs(r['irradiation_spread_increase_difference_kV_cm']) for r in comparisons):.4g} kV/cm. This two-resolution check is indicative, not a formal convergence demonstration.", ""]
    (output / "two_gap_staggered_result.md").write_text(
        "\n".join(report_lines), encoding="utf-8"
    )
    print(timeseries_path)
    print(spread_path)


if __name__ == "__main__":
    main()
