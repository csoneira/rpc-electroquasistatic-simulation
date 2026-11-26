#!/usr/bin/env python3
"""Compare top and bottom electrode potential distributions across the rate scan."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


LABELS = {
    "copper_electrodes": "Copper",
    "resistive_paint": "Resistive paint",
    "paint_silver_frame": "Paint + silver frame",
    "paint_silver_frame_cross": "Paint + frame + cross",
}

GLASS_LABELS = {
    1.3e12: "float glass, 1.3 TΩ·cm",
    1.5e10: "low-resistivity control, 15 GΩ·cm",
}


def _cell_center_potential(values: np.ndarray) -> np.ndarray:
    """Average nodal potential to finite-volume cell centers."""
    return 0.125 * (
        values[:-1, :-1, :-1] + values[1:, :-1, :-1]
        + values[:-1, 1:, :-1] + values[1:, 1:, :-1]
        + values[:-1, :-1, 1:] + values[1:, :-1, 1:]
        + values[:-1, 1:, 1:] + values[1:, 1:, 1:]
    )


def _finite_stats(values: np.ndarray, prefix: str) -> dict[str, float]:
    finite = values[np.isfinite(values)]
    if finite.size == 0:
        raise ValueError(f"no electrode cells found for {prefix}")
    return {
        f"{prefix}_mean_V": float(np.mean(finite)),
        f"{prefix}_median_V": float(np.median(finite)),
        f"{prefix}_std_V": float(np.std(finite)),
        f"{prefix}_min_V": float(np.min(finite)),
        f"{prefix}_max_V": float(np.max(finite)),
        f"{prefix}_range_V": float(np.ptp(finite)),
    }


def _extract_electrode_maps(point_dir: Path) -> tuple[dict, dict, dict, dict]:
    manifest = json.loads((point_dir / "manifest.json").read_text(encoding="utf-8"))
    point = manifest["point"]
    cfg = point["cfg"]
    block = cfg["geometry3d"]["electrode_model"]
    layer_m = float(block["layer_thickness_mm"]) * 1e-3
    if block["base_material"] == "copper":
        electrode_sigma = float(block.get("conductivity_S_m", 5.8e7))
    else:
        electrode_sigma = 1.0 / (
            float(block["surface_resistivity_ohm_square"]) * layer_m
        )

    with np.load(point_dir / "final_state.npz", allow_pickle=False) as state:
        x = np.asarray(state["x_nodes_m"], dtype=float)
        y = np.asarray(state["y_nodes_m"], dtype=float)
        z = np.asarray(state["z_nodes_m"], dtype=float)
        potential = np.asarray(state["potential_V"], dtype=float).reshape(
            len(z), len(y), len(x)
        )
        sigma = np.asarray(state["material_conductivity_S_m"], dtype=float)

    x_cell = 0.5 * (x[:-1] + x[1:])
    y_cell = 0.5 * (y[:-1] + y[1:])
    z_cell = 0.5 * (z[:-1] + z[1:])
    cell_potential = _cell_center_potential(potential)
    origin_z = float(cfg.get("world", {}).get("detector_origin_z_mm", 0.0)) * 1e-3
    detector_height = (
        (int(cfg["geometry"]["n_gaps"]) + 1) * float(cfg["geometry"]["glass_thickness_mm"])
        + int(cfg["geometry"]["n_gaps"]) * float(cfg["geometry"]["gap_mm"])
    ) * 1e-3
    detector_bottom, detector_top = origin_z, origin_z + detector_height
    paint_match = np.isclose(sigma, electrode_sigma, rtol=1e-9, atol=0.0)
    top_paint = paint_match & (z_cell[:, None, None] >= detector_top - 1e-12) & (
        z_cell[:, None, None] <= detector_top + layer_m + 1e-12
    )
    bottom_paint = paint_match & (z_cell[:, None, None] >= detector_bottom - layer_m - 1e-12) & (
        z_cell[:, None, None] <= detector_bottom + 1e-12
    )

    silver_sigma = float(block.get("silver_conductivity_S_m", 6.3e7))
    silver_thickness = float(block.get("silver_thickness_mm", 0.0)) * 1e-3
    silver_match = np.isclose(sigma, silver_sigma, rtol=1e-9, atol=0.0)
    top_silver = silver_match & (z_cell[:, None, None] > detector_top + layer_m - 1e-12) & (
        z_cell[:, None, None] <= detector_top + layer_m + silver_thickness + 1e-12
    )
    bottom_silver = silver_match & (
        z_cell[:, None, None] >= detector_bottom - layer_m - silver_thickness - 1e-12
    ) & (z_cell[:, None, None] < detector_bottom - layer_m + 1e-12)

    def surface_map(mask: np.ndarray) -> np.ndarray:
        count = np.sum(mask, axis=0)
        total = np.sum(np.where(mask, cell_potential, 0.0), axis=0)
        return np.divide(
            total,
            count,
            out=np.full(total.shape, np.nan, dtype=float),
            where=count > 0,
        )

    top_paint_map = surface_map(top_paint)
    bottom_paint_map = surface_map(bottom_paint)
    top_silver_map = surface_map(top_silver)
    bottom_silver_map = surface_map(bottom_silver)
    # Silver is an overlay on the paint. Report the exposed outer conductor
    # at each lateral location, using the paint wherever there is no silver.
    top = np.where(np.isfinite(top_silver_map), top_silver_map, top_paint_map)
    bottom = np.where(np.isfinite(bottom_silver_map), bottom_silver_map, bottom_paint_map)
    x0 = float(cfg.get("world", {}).get("detector_origin_x_mm", 0.0)) * 1e-3
    width_x = float(cfg["geometry"]["domain_mm"]) * 1e-3
    width_y = float(cfg["geometry"].get("domain_y_mm", cfg["geometry"]["domain_mm"])) * 1e-3
    half_y = 0.5 * width_y
    inside = (
        (x_cell[None, :] >= x0) & (x_cell[None, :] <= x0 + width_x)
        & (y_cell[:, None] >= -half_y) & (y_cell[:, None] <= half_y)
    )
    top = np.where(inside, top, np.nan)
    bottom = np.where(inside, bottom, np.nan)
    center_x, center_y = x0 + 0.5 * width_x, 0.0
    center_patch = (
        (np.abs(x_cell[None, :] - center_x) <= 0.05 * width_x)
        & (np.abs(y_cell[:, None] - center_y) <= 0.05 * width_y)
    )
    def central_values(surface: np.ndarray) -> np.ndarray:
        selected = surface[center_patch & np.isfinite(surface)]
        if selected.size:
            return selected
        # Coarse y meshes may have no cell center inside the nominal central
        # patch. Use the nearest represented electrode cell in that case.
        finite_y, finite_x = np.where(np.isfinite(surface))
        if finite_x.size == 0:
            return np.empty(0, dtype=float)
        distance2 = (x_cell[finite_x] - center_x) ** 2 + (y_cell[finite_y] - center_y) ** 2
        nearest = int(np.argmin(distance2))
        return np.asarray([surface[finite_y[nearest], finite_x[nearest]]])

    center_top = central_values(top)
    center_bottom = central_values(bottom)
    summary = {
        "point_id": point["point_id"],
        "setup": point["point_id"].split("__p", 1)[0],
        "rate_Hz_cm2": float(point.get("rate_Hz_cm2", point["rate_hz_cm2"])),
        "glass_resistivity_ohm_cm": float(point["rho_ohm_cm"]),
        "end_time_s": float(manifest["execution"]["end_time_s"]),
        "completed": bool(manifest["execution"].get("completed")),
        "supersteps": int(manifest["execution"].get("supersteps", 0)),
        "central_patch_half_width_fraction": 0.05,
        **_finite_stats(top, "top"),
        **_finite_stats(bottom, "bottom"),
        "top_center_patch_mean_V": float(np.mean(center_top)) if center_top.size else float("nan"),
        "bottom_center_patch_mean_V": float(np.mean(center_bottom)) if center_bottom.size else float("nan"),
        "top_center_offset_from_median_V": (
            float(np.mean(center_top) - np.nanmedian(top)) if center_top.size else float("nan")
        ),
        "bottom_center_offset_from_median_V": (
            float(np.mean(center_bottom) - np.nanmedian(bottom)) if center_bottom.size else float("nan")
        ),
        "mesh_nodes": int(len(x) * len(y) * len(z)),
    }
    grid = {"x_mm": x_cell * 1e3, "y_mm": y_cell * 1e3, "top_V": top, "bottom_V": bottom}
    return summary, grid, cfg, manifest


def _write_point_map(output_dir: Path, summary: dict, grid: dict) -> Path:
    top, bottom = grid["top_V"], grid["bottom_V"]
    all_values = np.concatenate((top[np.isfinite(top)], bottom[np.isfinite(bottom)]))
    actual_min, actual_max = float(np.min(all_values)), float(np.max(all_values))
    top_deviation = top - np.nanmedian(top)
    bottom_deviation = bottom - np.nanmedian(bottom)
    deviation_values = np.concatenate((top_deviation[np.isfinite(top_deviation)],
                                       bottom_deviation[np.isfinite(bottom_deviation)]))
    deviation_limit = max(float(np.nanpercentile(np.abs(deviation_values), 99.0)), 1e-12)
    xx, yy = np.meshgrid(grid["x_mm"], grid["y_mm"])
    fig, axes = plt.subplots(2, 2, figsize=(12.0, 8.2), constrained_layout=True)
    data = [
        (top, "Top electrode potential", "coolwarm", actual_min, actual_max),
        (bottom, "Bottom electrode potential", "coolwarm", actual_min, actual_max),
        (top_deviation, "Top electrode: V − median(V)", "coolwarm", -deviation_limit, deviation_limit),
        (bottom_deviation, "Bottom electrode: V − median(V)", "coolwarm", -deviation_limit, deviation_limit),
    ]
    for ax, (values, title, cmap, vmin, vmax) in zip(axes.flat, data):
        image = ax.pcolormesh(xx, yy, values, shading="auto", cmap=cmap, vmin=vmin, vmax=vmax)
        ax.set_title(title)
        ax.set_xlabel("x [mm]")
        ax.set_ylabel("y [mm]")
        ax.set_aspect("equal", adjustable="box")
        fig.colorbar(image, ax=ax, label="V [V]")
    label = LABELS.get(summary["setup"], summary["setup"].replace("_", " "))
    rho = float(summary["glass_resistivity_ohm_cm"])
    glass_label = GLASS_LABELS.get(rho, f"{rho:g} Ω·cm")
    fig.suptitle(
        f"{label}, {glass_label}, "
        f"rate={summary['rate_Hz_cm2']:g} Hz/cm², t={summary['end_time_s']:g} s"
    )
    output = output_dir / f"electrode_potentials_{summary['point_id']}.png"
    fig.savefig(output, dpi=170)
    plt.close(fig)
    return output


def _write_rate_plot(output_dir: Path, rows: list[dict]) -> tuple[Path, Path]:
    rates = sorted({float(row["rate_Hz_cm2"]) for row in rows})
    rho_values = sorted({float(row["glass_resistivity_ohm_cm"]) for row in rows}, reverse=True)
    fig, axes = plt.subplots(
        max(1, len(rho_values)), 3,
        figsize=(15.0, 4.6 * max(1, len(rho_values))),
        squeeze=False,
        constrained_layout=True,
    )
    for row_index, rho in enumerate(rho_values):
        for setup in LABELS:
            selected = sorted(
                (row for row in rows if row["setup"] == setup
                 and float(row["glass_resistivity_ohm_cm"]) == rho),
                key=lambda row: float(row["rate_Hz_cm2"]),
            )
            if not selected:
                continue
            label = LABELS[setup]
            x = np.asarray([float(row["rate_Hz_cm2"]) for row in selected])
            axes[row_index, 0].plot(x, [float(row["top_std_V"]) for row in selected], marker="o", label=label)
            axes[row_index, 1].plot(x, [float(row["bottom_std_V"]) for row in selected], marker="o", label=label)
            axes[row_index, 2].plot(x, [float(row["top_center_offset_from_median_V"]) for row in selected], marker="o", label=label)
        for ax, title, ylabel in zip(
            axes[row_index],
            ("Top-electrode nonuniformity", "Bottom-electrode nonuniformity", "Top center response"),
            ("Spatial standard deviation [V]", "Spatial standard deviation [V]", "Center-patch mean − electrode median [V]"),
        ):
            ax.set_xscale("log")
            ax.set_xlabel("Irradiation rate [Hz/cm²]")
            ax.set_ylabel(ylabel)
            ax.set_title(f"{GLASS_LABELS.get(rho, f'{rho:g} Ω·cm')} · {title}")
            ax.grid(alpha=0.25)
            ax.legend(fontsize=8)
    output = output_dir / "electrode_voltage_uniformity_vs_rate.png"
    fig.savefig(output, dpi=180)
    plt.close(fig)

    csv_path = output_dir / "electrode_voltage_summary.csv"
    if rows:
        with csv_path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    return output, csv_path


def analyze(run_dir: Path) -> None:
    points_dir = run_dir / "points"
    output_dir = run_dir / "analysis" / "electrode_potentials"
    output_dir.mkdir(parents=True, exist_ok=True)
    point_dirs = sorted(path for path in points_dir.iterdir() if path.is_dir())
    if not point_dirs:
        raise FileNotFoundError(f"no fixed-experiment points in {run_dir}")
    rows = []
    for point_dir in point_dirs:
        summary, grid, _cfg, _manifest = _extract_electrode_maps(point_dir)
        rows.append(summary)
        print(_write_point_map(output_dir, summary, grid))
    plot_path, csv_path = _write_rate_plot(output_dir, rows)
    print(plot_path)
    print(csv_path)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, help="completed 3D proposal run directory")
    args = parser.parse_args()
    analyze(args.run.resolve())


if __name__ == "__main__":
    main()
