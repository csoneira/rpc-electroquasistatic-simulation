#!/usr/bin/env python3
"""Render common-scale voltage maps and HV-electrode profiles for the 2D scan."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, LogNorm
from matplotlib.cm import ScalarMappable
import numpy as np

try:
    from .fit_potential_shapes import analyze_profiles as analyze_potential_shapes
    from .fit_potential_surface import analyze as analyze_potential_surface
except ImportError:  # Support direct execution by the proposal runner.
    from fit_potential_shapes import analyze_profiles as analyze_potential_shapes
    from fit_potential_surface import analyze as analyze_potential_surface


RATE_LABELS = {
    0.013: "Cosmic rate · 0.013 Hz/cm²",
    50000.0: "High rate · 50,000 Hz/cm²",
}
SETUP_LABELS = {
    "copper_electrodes_2d_hv_slice": "Copper",
    "resistive_paint_2d_hv_slice": "Resistive paint",
    "paint_silver_frame_2d_hv_slice": "Raised silver rail · end pillars",
    "paint_silver_frame_cross_2d_hv_slice": "Raised silver rail · end + center pillars",
}
SETUP_ORDER = tuple(SETUP_LABELS)
Z_EXAGGERATION = 25.0


def _load_point(point_dir: Path) -> dict:
    manifest = json.loads((point_dir / "manifest.json").read_text(encoding="utf-8"))
    point = manifest["point"]
    execution = manifest["execution"]
    if not execution.get("completed"):
        raise RuntimeError(f"incomplete fixed experiment: {point_dir.name}")
    cfg = point["cfg"]
    with np.load(point_dir / "final_state.npz", allow_pickle=False) as state:
        x_m = np.asarray(state["x_nodes_m"], dtype=float)
        z_m = np.asarray(state["z_nodes_m"], dtype=float)
        potential = np.asarray(state["potential_V"], dtype=float).reshape(
            len(z_m), len(x_m)
        )

    geometry = cfg["geometry"]
    world = cfg.get("world", {})
    electrode = cfg.get("geometry3d", {}).get("electrode_model", {})
    origin_x_m = float(world.get("detector_origin_x_mm", 0.0)) * 1e-3
    origin_z_m = float(world.get("detector_origin_z_mm", 0.0)) * 1e-3
    width_x_m = float(geometry["domain_mm"]) * 1e-3
    n_gaps = int(geometry["n_gaps"])
    gap_m = float(geometry["gap_mm"]) * 1e-3
    glass_m = float(geometry["glass_thickness_mm"]) * 1e-3
    film_m = float(electrode.get("layer_thickness_mm", 0.0)) * 1e-3
    detector_top_m = origin_z_m + (n_gaps + 1) * glass_m + n_gaps * gap_m

    top_film_bottom = int(np.argmin(np.abs(z_m - detector_top_m)))
    top_film_top = int(np.argmin(np.abs(z_m - (detector_top_m + film_m))))
    if top_film_top < top_film_bottom:
        top_film_bottom, top_film_top = top_film_top, top_film_bottom
    hv_profile = np.mean(potential[top_film_bottom:top_film_top + 1, :], axis=0)
    in_detector = (x_m >= origin_x_m - 1e-12) & (x_m <= origin_x_m + width_x_m + 1e-12)
    setup_id = point["point_id"].split("__p", 1)[0]
    rate = float(point.get("rate_hz_cm2", point.get("rate_Hz_cm2", 0.0)))
    return {
        "point_id": point["point_id"],
        "setup_id": setup_id,
        "setup_label": SETUP_LABELS.get(setup_id, setup_id),
        "rate_Hz_cm2": rate,
        "rate_label": RATE_LABELS.get(rate, f"{rate:.4g} Hz/cm²"),
        "end_time_s": float(execution["end_time_s"]),
        "x_mm": x_m * 1e3,
        "z_mm": z_m * 1e3,
        "potential_V": potential,
        "hv_x_mm": x_m[in_detector] * 1e3,
        "hv_potential_V": hv_profile[in_detector],
        "nominal_voltage_V": float(cfg["electrical"]["voltage_per_gap_V"]),
        "nominal_gap_field_V_per_mm": (
            float(cfg["electrical"]["voltage_per_gap_V"])
            / float(geometry["gap_mm"])
        ),
        "surface_resistivity_ohm_square": float(
            electrode.get("surface_resistivity_ohm_square", float("nan"))
        ),
        "world_id": cfg.get("world", {}).get("world_id", ""),
    }


def _write_voltage_map(output_dir: Path, points: list[dict]) -> Path:
    rates = sorted({point["rate_Hz_cm2"] for point in points})
    by_key = {(point["rate_Hz_cm2"], point["setup_id"]): point for point in points}
    if len(rates) != 7 or len(by_key) != 28:
        raise ValueError("expected seven irradiation rates and four geometries")
    endpoint_rates = (rates[0], rates[-1])
    endpoint_points = [by_key[(rate, setup)] for rate in endpoint_rates for setup in SETUP_ORDER]
    all_values = np.concatenate([point["potential_V"].ravel() for point in endpoint_points])
    vmin, vmax = float(np.nanmin(all_values)), float(np.nanmax(all_values))
    fig, axes = plt.subplots(2, 4, figsize=(18, 4), sharex=True, sharey=True,
                             constrained_layout=True)
    image = None
    for row, rate in enumerate(endpoint_rates):
        for column, setup_id in enumerate(SETUP_ORDER):
            point = by_key[(rate, setup_id)]
            ax = axes[row, column]
            image = ax.pcolormesh(
                point["x_mm"], point["z_mm"], point["potential_V"],
                shading="auto", cmap="coolwarm", vmin=vmin, vmax=vmax,
                rasterized=True,
            )
            if row == 0:
                ax.set_title(SETUP_LABELS[setup_id])
            if column == 0:
                ax.set_ylabel(f"{point['rate_label']}\nz [mm]")
            if row == 1:
                ax.set_xlabel("x [mm]")
            ax.set_xlim(min(p["x_mm"][0] for p in points), max(p["x_mm"][-1] for p in points))
            ax.set_ylim(min(p["z_mm"][0] for p in points), max(p["z_mm"][-1] for p in points))
            ax.set_aspect(Z_EXAGGERATION, adjustable="box")
            ax.grid(False)
    fig.colorbar(image, ax=axes.ravel().tolist(), label="Potential V [V]", shrink=0.92)
    fig.suptitle(
        f"2 m RPC · 2D x–z potential · common voltage scale · Z display stretch {Z_EXAGGERATION:g}×\n"
        "Cosmic and high-rate endpoints · 0.3 mm gas gap · 0.6 mm glass per plate · final state at 20 s"
    )
    output = output_dir / "voltage_field_2x4.png"
    fig.savefig(output, dpi=190)
    plt.close(fig)
    return output


def _write_hv_profiles(output_dir: Path, points: list[dict]) -> tuple[Path, Path]:
    rates = sorted({point["rate_Hz_cm2"] for point in points})
    by_key = {(point["rate_Hz_cm2"], point["setup_id"]): point for point in points}
    all_y = np.concatenate([point["hv_potential_V"] for point in points])
    y_min, y_max = float(np.min(all_y)), float(np.max(all_y))
    margin = max(0.04 * (y_max - y_min), 1.0)
    fig, axes = plt.subplots(1, 4, figsize=(18, 7), sharex=True, sharey=True,
                             constrained_layout=True)
    rows = []
    nominal_voltage_V = float(points[0]["nominal_voltage_V"])
    voltage_to_field_fall_percent = lambda value: (
        (nominal_voltage_V - value) / nominal_voltage_V * 100.0
    )
    field_fall_percent_to_voltage = lambda percent: (
        nominal_voltage_V * (1.0 - percent / 100.0)
    )
    # Keep every rate curve dark enough to remain visible on a white background.
    # The seven scan rates are log-spaced, so evenly spaced palette stops map
    # naturally to the rate values under LogNorm.
    viridis = plt.get_cmap("viridis")
    cmap = LinearSegmentedColormap.from_list(
        "viridis_capped", [viridis(value) for value in np.linspace(0.04, 0.82, 7)]
    )
    norm = LogNorm(vmin=rates[0], vmax=rates[-1])
    for column, setup_id in enumerate(SETUP_ORDER):
        ax = axes[column]
        for rate in rates:
            point = by_key[(rate, setup_id)]
            color = cmap(norm(rate))
            ax.plot(
                point["hv_x_mm"], point["hv_potential_V"],
                color=color, linewidth=2.3,
            )
            for x_mm, value in zip(point["hv_x_mm"], point["hv_potential_V"]):
                field_fall_percent = float(voltage_to_field_fall_percent(value))
                rows.append({
                    "point_id": point["point_id"],
                    "rate_Hz_cm2": rate,
                    "setup_id": setup_id,
                    "x_mm": float(x_mm),
                    "HV_electrode_potential_V": float(value),
                    "nominal_gap_field_V_per_mm": float(point["nominal_gap_field_V_per_mm"]),
                    "nominal_field_fall_percent": field_fall_percent,
                    "surface_resistivity_ohm_square": float(
                        point["surface_resistivity_ohm_square"]
                    ),
                })
        ax.set_title(SETUP_LABELS[setup_id])
        if column == 0:
            ax.set_ylabel("HV electrode V [V]")
        ax.set_xlabel("x [mm]")
        ax.set_xlim(min(p["hv_x_mm"][0] for p in points), max(p["hv_x_mm"][-1] for p in points))
        ax.set_ylim(y_min - margin, y_max + margin)
        ax.grid(alpha=0.25)
        secondary = ax.secondary_yaxis(
            "right",
            functions=(voltage_to_field_fall_percent, field_fall_percent_to_voltage),
        )
        if column == len(SETUP_ORDER) - 1:
            secondary.set_ylabel("Nominal field fall [%]")
    colorbar = fig.colorbar(
        ScalarMappable(norm=norm, cmap=cmap), ax=axes.tolist(), pad=0.025,
        ticks=rates,
    )
    colorbar.set_label("Irradiation rate [Hz/cm²] (log scale)")
    colorbar.set_ticklabels([f"{rate:.4g}" for rate in rates])
    fig.suptitle(
        "2 m RPC · HV-facing electrode potential versus x · seven rates in each geometry panel\n"
        "Right axes show percentage fall from nominal gap field; panels share x and voltage scales"
    )
    output = output_dir / "hv_electrode_potential_vs_x_1x4_seven_rates.png"
    fig.savefig(output, dpi=190)
    plt.close(fig)
    csv_path = output_dir / "hv_electrode_potential_profiles.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return output, csv_path


def analyze(run_dir: Path) -> tuple[Path, Path, Path]:
    points_dir = run_dir / "points"
    point_dirs = sorted(path for path in points_dir.iterdir() if path.is_dir())
    if not point_dirs:
        raise FileNotFoundError(f"no fixed-experiment points in {run_dir}")
    points = [_load_point(point_dir) for point_dir in point_dirs]
    output_dir = run_dir / "analysis" / "electrode_comparison_2d"
    output_dir.mkdir(parents=True, exist_ok=True)
    map_path = _write_voltage_map(output_dir, points)
    profile_path, csv_path = _write_hv_profiles(output_dir, points)
    fit_paths = analyze_potential_shapes(csv_path, output_dir)
    surface_paths = analyze_potential_surface(csv_path, output_dir)
    print(map_path)
    print(profile_path)
    print(csv_path)
    for path in fit_paths:
        print(path)
    for path in surface_paths:
        print(path)
    return map_path, profile_path, csv_path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, help="completed 2D proposal run directory")
    args = parser.parse_args()
    analyze(args.run.resolve())


if __name__ == "__main__":
    main()
