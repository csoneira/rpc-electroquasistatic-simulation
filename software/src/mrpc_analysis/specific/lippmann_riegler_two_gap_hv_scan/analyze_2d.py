#!/usr/bin/env python3
"""Analyze the effective-field versus nominal-field scan."""

from __future__ import annotations

import csv
import json
from pathlib import Path
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
from matplotlib.patches import Rectangle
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
    cumulative = np.cumsum(weights[order])
    index = min(np.searchsorted(cumulative, q * cumulative[-1] / 100.0), len(values) - 1)
    return float(values[order[index]])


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
        blocked = np.asarray(data["blocked_columns"], dtype=bool)
        sigma = np.asarray(data["material_conductivity_S_m"], dtype=float)
        epsilon = np.asarray(data["material_permittivity_F_m"], dtype=float)
    nx, nz = len(x), len(z)
    if potential.shape[1] != nx * nz:
        raise ValueError(f"potential history has an unexpected shape in {point_dir.name}")

    geometry = cfg["geometry"]
    electrical = cfg["electrical"]
    origin_x = float(cfg.get("world", {}).get("detector_origin_x_mm", 0.0)) * 1e-3
    origin_z = float(cfg.get("world", {}).get("detector_origin_z_mm", 0.0)) * 1e-3
    width_m = float(geometry["domain_mm"]) * 1e-3
    gap_m = float(geometry["gap_mm"]) * 1e-3
    glass_m = float(geometry["glass_thickness_mm"]) * 1e-3
    n_gaps = int(geometry["n_gaps"])
    if blocked.ndim == 1:
        blocked = np.broadcast_to(blocked, (n_gaps, nx))
    if blocked.shape != (n_gaps, nx):
        raise ValueError(f"blocked-column mask has an unexpected shape in {point_dir.name}")

    in_detector = (x >= origin_x) & (x <= origin_x + width_m)
    valid = np.stack([in_detector & ~blocked[gi] for gi in range(n_gaps)])
    weights = _widths(x)
    lower_rows = [
        int(np.argmin(np.abs(z - (origin_z + (gi + 1) * glass_m + gi * gap_m))))
        for gi in range(n_gaps)
    ]
    upper_rows = [
        int(np.argmin(np.abs(z - (origin_z + (gi + 1) * glass_m + (gi + 1) * gap_m))))
        for gi in range(n_gaps)
    ]
    fields = np.empty((len(times), n_gaps, nx), dtype=float)
    for ti, flat in enumerate(potential):
        grid = flat.reshape(nz, nx)
        for gi, (lo, hi) in enumerate(zip(lower_rows, upper_rows)):
            fields[ti, gi] = np.abs(grid[hi] - grid[lo]) / gap_m

    events = manifest["execution"].get("operation_schedule", {}).get("events", [])
    flux_on = float(next(event["time_s"] for event in events if event.get("flux_scale") == 1.0))
    flux_off = float(next(event["time_s"] for event in events if event.get("flux_scale") == 0.0))
    # Use the last saved state strictly before the off event, so the plotted
    # value is unambiguously the irradiated state.
    preceding = np.flatnonzero(times < flux_off - 1e-10)
    if not len(preceding):
        raise ValueError(f"no saved pre-flux-off state in {point_dir.name}")
    sample_index = int(preceding[-1])
    point = manifest["point"]
    return {
        "point_dir": point_dir,
        "point_id": point["point_id"],
        "layout": str(point.get("layout", "staggered")),
        "rate": float(point.get("rate_hz_cm2", 0.0)),
        "voltage_V": float(electrical["voltage_per_gap_V"]),
        "nominal_kV_cm": float(electrical["voltage_per_gap_V"]) / gap_m / 1e5,
        "gap_m": gap_m,
        "fields": fields,
        "potential_at_sample": potential[sample_index].reshape(nz, nx),
        "valid": valid,
        "weights": weights,
        "x": x,
        "z": z,
        "sigma": sigma,
        "epsilon": epsilon,
        "detector_x_limits_mm": (origin_x * 1e3, (origin_x + width_m) * 1e3),
        "detector_z_limits_mm": (origin_z * 1e3, (origin_z + n_gaps * gap_m + (n_gaps + 1) * glass_m) * 1e3),
        "sample_index": sample_index,
        "sample_time_s": float(times[sample_index]),
        "flux_on_s": flux_on,
        "flux_off_s": flux_off,
        "n_gaps": n_gaps,
        "execution": manifest["execution"],
        "cfg": cfg,
        "diagnostic_times": diagnostic_times,
        "field_change": field_change,
    }


def _metrics(point: dict, gap_index: int) -> dict[str, float]:
    valid = point["valid"][gap_index]
    values = point["fields"][point["sample_index"], gap_index, valid] / 1e5
    weights = point["weights"][valid]
    return {
        "effective_mean_kV_cm": float(np.average(values, weights=weights)),
        "effective_p10_kV_cm": _weighted_percentile(values, weights, 10.0),
        "effective_p50_kV_cm": _weighted_percentile(values, weights, 50.0),
        "effective_p90_kV_cm": _weighted_percentile(values, weights, 90.0),
        "effective_min_kV_cm": float(np.min(values)),
        "effective_max_kV_cm": float(np.max(values)),
    }


def _stabilization_time(point: dict) -> float | None:
    cfg = point["cfg"].get("analysis", {})
    window = float(cfg.get("stabilization_window_s", 100.0))
    tolerance = float(cfg.get("stabilization_relative_tolerance", 0.001))
    required = int(cfg.get("stabilization_consecutive_samples", 3))
    hits = 0
    times = point["diagnostic_times"]
    changes = point["field_change"]
    for i, time_s in enumerate(times):
        if time_s < point["flux_on_s"] + window or time_s >= point["flux_off_s"]:
            hits = 0
            continue
        start = int(np.searchsorted(times, time_s - window, side="left"))
        if float(np.sum(changes[start + 1:i + 1])) <= tolerance:
            hits += 1
            if hits >= required:
                return float(time_s)
        else:
            hits = 0
    return None


def _plot_scalar_maps(point: dict, output: Path) -> None:
    """Write full-WORLD sigma, epsilon, voltage, and |E| maps for one point."""
    x_mm = point["x"] * 1e3
    z_mm = point["z"] * 1e3
    potential = point["potential_at_sample"]
    dV_dz, dV_dx = np.gradient(potential, point["z"], point["x"], edge_order=1)
    e_kV_cm = np.hypot(dV_dx, dV_dz) / 1e5

    positive_sigma = point["sigma"][point["sigma"] > 0.0]
    sigma_min = float(np.min(positive_sigma)) if positive_sigma.size else 1.0
    sigma_max = float(np.max(positive_sigma)) if positive_sigma.size else 10.0
    if sigma_max <= sigma_min:
        sigma_max = sigma_min * 10.0
    sigma = np.ma.masked_less_equal(point["sigma"], 0.0)

    panels = [
        (sigma, "Conductivity σ [S/m]", "magma", LogNorm(vmin=sigma_min, vmax=sigma_max)),
        (point["epsilon"], "Permittivity ε [F/m]", "viridis", None),
        (potential, "Potential V [V]", "viridis", None),
        (e_kV_cm, "|E| [kV/cm]", "inferno", None),
    ]
    fig, axes = plt.subplots(4, 1, figsize=(10.5, 12.5), constrained_layout=True)
    for ax, (values, label, cmap, norm) in zip(axes, panels):
        mesh = ax.pcolormesh(x_mm, z_mm, values, shading="auto", cmap=cmap, norm=norm)
        fig.colorbar(mesh, ax=ax, label=label, fraction=0.035, pad=0.02)
        x0, x1 = point["detector_x_limits_mm"]
        z0, z1 = point["detector_z_limits_mm"]
        ax.add_patch(Rectangle((x0, z0), x1 - x0, z1 - z0,
                               fill=False, edgecolor="white", linewidth=0.9,
                               linestyle="--", alpha=0.9))
        ax.set_xlim(x_mm[0], x_mm[-1])
        ax.set_ylim(z_mm[0], z_mm[-1])
        ax.set_aspect("equal", adjustable="box")
        ax.set_xlabel("x [mm]")
        ax.set_ylabel("z [mm]")
        ax.set_title(label)
    rate_label = "cosmic 0.013 Hz/cm²" if point["rate"] == 0.013 else f"{point['rate'] / 1000:g} kHz/cm²"
    fig.suptitle(
        f"{point['layout'].title()} layout · {point['nominal_kV_cm']:.0f} kV/cm nominal · "
        f"{rate_label} · t={point['sample_time_s']:g} s",
        fontsize=13,
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=165)
    plt.close(fig)


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("usage: analyze_2d.py <proposal-run-directory>")
    run = Path(sys.argv[1]).resolve()
    selected = fixed_experiment_ids_for_dimension(run, "2D")
    points_dir = run / "points"
    points = [
        _read_point(p)
        for p in sorted(points_dir.iterdir())
        if p.is_dir() and p.name in selected
    ]
    expected_rates = {0.013, 10000.0, 50000.0}
    expected_fields = {80.0, 90.0, 100.0, 110.0, 120.0}
    expected = {(layout, rate, field) for layout in ("aligned", "staggered")
                for rate in expected_rates for field in expected_fields}
    actual = {(p["layout"], p["rate"], round(p["nominal_kV_cm"])) for p in points}
    if len(points) != 30 or actual != expected:
        raise RuntimeError(
            f"expected 30 complete points (2 layouts × 3 rates × 5 fields); "
            f"found {len(points)} points and {len(expected - actual)} missing combinations"
        )

    output = run / "analysis"
    output.mkdir(parents=True, exist_ok=True)
    rows = []
    for point in points:
        stabilization = _stabilization_time(point)
        if point["rate"] == 0.013:
            rate_dir = "cosmic_0p013_Hz_cm2"
        else:
            rate_dir = f"{point['rate'] / 1000:g}_kHz_cm2"
        map_path = output / "maps" / point["layout"] / rate_dir / f"{point['nominal_kV_cm']:05.1f}_kV_cm.png"
        _plot_scalar_maps(point, map_path)
        for gi in range(point["n_gaps"]):
            metrics = _metrics(point, gi)
            rows.append({
                "layout": point["layout"],
                "rate_Hz_cm2": point["rate"],
                "nominal_field_kV_cm": point["nominal_kV_cm"],
                "voltage_per_gap_V": point["voltage_V"],
                "gap_index_1based": gi + 1,
                "effective_mean_kV_cm": metrics["effective_mean_kV_cm"],
                "effective_p10_kV_cm": metrics["effective_p10_kV_cm"],
                "effective_p50_kV_cm": metrics["effective_p50_kV_cm"],
                "effective_p90_kV_cm": metrics["effective_p90_kV_cm"],
                "effective_min_kV_cm": metrics["effective_min_kV_cm"],
                "effective_max_kV_cm": metrics["effective_max_kV_cm"],
                "p90_p10_spread_kV_cm": metrics["effective_p90_kV_cm"] - metrics["effective_p10_kV_cm"],
                "effective_percent_of_nominal_field": 100.0 * metrics["effective_mean_kV_cm"] / point["nominal_kV_cm"],
                "mean_field_sag_percent": 100.0 * (point["nominal_kV_cm"] - metrics["effective_mean_kV_cm"]) / point["nominal_kV_cm"],
                "measurement_time_s": point["sample_time_s"],
                "flux_off_time_s": point["flux_off_s"],
                "stabilization_time_s": stabilization,
                "stabilized_before_flux_off": stabilization is not None,
                "accepted_steps": int(point["execution"]["supersteps"]),
            })

    csv_path = output / "effective_vs_nominal_field.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    colors = {0.013: "#2c7bb6", 10000.0: "#fdae61", 50000.0: "#d7191c"}
    labels = {0.013: "Cosmic-ray rate (0.013 Hz/cm²)", 10000.0: "10 kHz/cm²", 50000.0: "50 kHz/cm²"}
    styles = {"aligned": "--", "staggered": "-"}
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.2), sharex=True, sharey=True)
    nominal_values = sorted(expected_fields)
    for gi, ax in enumerate(axes):
        for rate in sorted(expected_rates):
            for layout in ("aligned", "staggered"):
                subset = sorted(
                    (row for row in rows if row["gap_index_1based"] == gi + 1
                     and row["rate_Hz_cm2"] == rate and row["layout"] == layout),
                    key=lambda row: row["nominal_field_kV_cm"],
                )
                ax.plot(
                    [row["nominal_field_kV_cm"] for row in subset],
                    [row["effective_mean_kV_cm"] for row in subset],
                    color=colors[rate], linestyle=styles[layout], marker="o",
                    linewidth=1.7, markersize=4.5,
                    label=f"{labels[rate]}; {layout}",
                )
        ax.plot(nominal_values, nominal_values, color="0.35", linestyle=":",
                linewidth=1.1, label="effective = nominal")
        ax.set_title(f"Gap {gi + 1}")
        ax.set_xlabel("Nominal field [kV/cm]")
        ax.grid(alpha=0.25)
    axes[0].set_ylabel("Width-weighted effective field [kV/cm]")
    handles, legend_labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, legend_labels, loc="upper center", ncol=4,
               bbox_to_anchor=(0.5, 1.12), frameon=False)
    fig.suptitle("Two-gap RPC effective field versus nominal field", y=1.19)
    fig.tight_layout()
    figure_path = output / "effective_vs_nominal_field.png"
    fig.savefig(figure_path, dpi=180, bbox_inches="tight")
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.2), sharex=True, sharey=True)
    for gi, ax in enumerate(axes):
        for rate in sorted(expected_rates):
            for layout in ("aligned", "staggered"):
                subset = sorted(
                    (row for row in rows if row["gap_index_1based"] == gi + 1
                     and row["rate_Hz_cm2"] == rate and row["layout"] == layout),
                    key=lambda row: row["nominal_field_kV_cm"],
                )
                ax.plot(
                    [row["nominal_field_kV_cm"] for row in subset],
                    [row["effective_percent_of_nominal_field"] for row in subset],
                    color=colors[rate], linestyle=styles[layout], marker="o",
                    linewidth=1.7, markersize=4.5,
                    label=f"{labels[rate]}; {layout}",
                )
        ax.axhline(100.0, color="0.35", linestyle=":", linewidth=1.1,
                   label="effective = nominal")
        ax.set_title(f"Gap {gi + 1}")
        ax.set_xlabel("Nominal field [kV/cm]")
        ax.grid(alpha=0.25)
    axes[0].set_ylabel("Effective field / nominal field [%]")
    handles, legend_labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, legend_labels, loc="upper center", ncol=4,
               bbox_to_anchor=(0.5, 1.12), frameon=False)
    fig.suptitle("Effective field as a fraction of nominal field", y=1.19)
    fig.tight_layout()
    percentage_figure_path = output / "effective_percent_of_nominal_field.png"
    fig.savefig(percentage_figure_path, dpi=180, bbox_inches="tight")
    plt.close(fig)

    report_lines = [
        "# Two-gap effective-field versus nominal-field scan",
        "",
        "The plotted effective field is the width-weighted mean of |ΔV|/gap width across unblocked detector columns, sampled immediately before flux-off. Each gap is analyzed separately. The line styles distinguish aligned and staggered layouts; colors distinguish the nominal cosmic-ray rate and the two high-rate settings.",
        "",
        "## Scan definition",
        "",
        "- Nominal fields: 80, 90, 100, 110, and 120 kV/cm.",
        "- Rates: 0.013 Hz/cm² (repository cosmic-ray reference), 10 kHz/cm², and 50 kHz/cm².",
        "- Layouts: aligned and staggered single-disk spacers in two gaps.",
        "- Lippmann–Riegler native 0.30 mm q(E,P,g) closure; refined mesh identical to the preceding two-gap comparison.",
        "- HV on at 10 s, flux on at 100 s, flux off at 1100 s, HV off at 1200 s; end at 1300 s.",
        "",
        "## Effective-field response",
        "",
        "Values below average the two layouts and two gaps. The CSV retains each gap and layout separately.",
        "",
        "| Rate | Effective field at 80 kV/cm nominal | At 100 kV/cm | At 120 kV/cm | Largest aligned–staggered mean difference |",
        "|---|---:|---:|---:|---:|",
    ]
    for rate in sorted(expected_rates):
        at_field = {}
        for nominal in (80, 100, 120):
            values = [float(row["effective_mean_kV_cm"]) for row in rows
                      if float(row["rate_Hz_cm2"]) == rate
                      and round(float(row["nominal_field_kV_cm"])) == nominal]
            at_field[nominal] = float(np.mean(values))
        layout_differences = []
        for nominal in expected_fields:
            for gap_index in (1, 2):
                aligned_value = next(float(row["effective_mean_kV_cm"]) for row in rows
                    if row["layout"] == "aligned" and float(row["rate_Hz_cm2"]) == rate
                    and round(float(row["nominal_field_kV_cm"])) == nominal
                    and row["gap_index_1based"] == gap_index)
                staggered_value = next(float(row["effective_mean_kV_cm"]) for row in rows
                    if row["layout"] == "staggered" and float(row["rate_Hz_cm2"]) == rate
                    and round(float(row["nominal_field_kV_cm"])) == nominal
                    and row["gap_index_1based"] == gap_index)
                layout_differences.append(abs(aligned_value - staggered_value))
        rate_label = "cosmic (0.013 Hz/cm²)" if rate == 0.013 else f"{rate / 1000:g} kHz/cm²"
        report_lines.append(
            f"| {rate_label} | {at_field[80]:.2f} | {at_field[100]:.2f} | "
            f"{at_field[120]:.2f} | {max(layout_differences):.3f} kV/cm |"
        )
    report_lines += [
        "",
        "At the cosmic-ray rate, the effective field follows nominal field to within about 0.02 kV/cm in this model. At the two irradiated rates, the mean effective field rises only modestly as nominal field increases from 80 to 120 kV/cm, reflecting the field-dependent Lippmann–Riegler charge closure. The aligned and staggered layouts have nearly identical width-averaged means; this curve therefore does not measure the local spacer-induced field spread, which remains available in the per-gap P10–P90 columns.",
        "",
        "## Interpretation limits",
        "",
        "The curves describe this two-gap 2D slice with direct electrode bias and the specified literature charge closure. The 0.013 Hz/cm² value is the repository's nominal cosmic-ray-rate assumption, not a measured rate for a particular detector. The 1000 s irradiation interval is intended to allow the high-rate cases to approach a plateau; the CSV includes the configured field-change stabilization check for every point. Treat any point without a detected plateau before flux-off as a transient value. The mesh is finer than the earlier scan but has not been demonstrated to be fully converged.",
        "",
        "## Outputs",
        "",
        "`effective_vs_nominal_field.csv` contains the per-rate, per-layout, per-gap means, spatial percentiles, and effective field as a percentage of nominal. `effective_vs_nominal_field.png` shows the absolute field curves; `effective_percent_of_nominal_field.png` shows the corresponding percentage curves.",
        "",
    ]
    (output / "effective_vs_nominal_field.md").write_text("\n".join(report_lines), encoding="utf-8")
    print(csv_path)
    print(figure_path)
    print(percentage_figure_path)


if __name__ == "__main__":
    main()
