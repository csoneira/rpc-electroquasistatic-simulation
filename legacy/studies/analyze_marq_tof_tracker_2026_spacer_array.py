#!/usr/bin/env python3
from __future__ import annotations

"""Analyze the MARQ adhesive-dot spacer-row rate campaign.

This script is analysis-only: it consumes a completed persisted phase-space
campaign and never advances or rebuilds the simulation.

The geometry is a 2D x-z row surrogate of the 200 x 200 mm spacer/sticker sheet.
Because the canonical solver has implicit out-of-plane depth, each circular dot
intersected by the row is extruded in y. Therefore local field profiles are the
primary output; detector-wide mean quantities are explicitly labelled as 2D-row
surrogate metrics and must not be interpreted as full 3D dot-array averages.
"""

import argparse
import csv
from pathlib import Path
import sys

import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "software" / "src"))

from mrpc_analysis.general.store import load_stored_region

N_GAPS = 5
GAP_MM = 0.26
GLASS_MM = 0.4
DOT_DIAMETER_MM = 2.0
DOT_PITCH_MM = 16.0
DOT_CENTERS_MM = np.arange(4.0, 197.0, DOT_PITCH_MM)
TOTAL_APPLIED_V = 13_000.0
NOMINAL_FIELD_KV_CM = (TOTAL_APPLIED_V / N_GAPS) / GAP_MM / 100.0


def point_coordinates(point) -> tuple[float, float]:
    manifest = point.manifest["point"]
    return float(manifest["rate_hz_cm2"]), float(manifest["rho_ohm_cm"])


def element_grids(point):
    state = point.final_state
    x = np.asarray(state["x_nodes_m"], dtype=float)
    z = np.asarray(state["z_nodes_m"], dtype=float)
    shape = (len(z) - 1, len(x) - 1)
    region = np.asarray(state["region_elem"], dtype=int)
    field = np.asarray(state["element_E_magnitude_V_m"], dtype=float)
    if region.shape != shape:
        region = region.reshape(shape)
    if field.shape != shape:
        field = field.reshape(shape)
    x_mm = 0.5 * (x[:-1] + x[1:]) * 1e3
    z_mm = 0.5 * (z[:-1] + z[1:]) * 1e3
    dx_mm = np.diff(x) * 1e3
    dz_mm = np.diff(z) * 1e3
    return x, z, x_mm, z_mm, dx_mm, dz_mm, region, field


def gas_weighted_metrics(point) -> dict[str, float]:
    rate, rho = point_coordinates(point)
    _, _, _, _, dx_mm, dz_mm, region, field = element_grids(point)
    gas = (region == 1) & np.isfinite(field)
    if not np.any(gas):
        raise RuntimeError(f"{point.point_id}: no finite gas elements")
    area_weights = dz_mm[:, None] * dx_mm[None, :]
    values = field[gas] / 1e5
    weights = area_weights[gas]
    order = np.argsort(values)
    values_sorted = values[order]
    weights_sorted = weights[order]
    cumulative = np.cumsum(weights_sorted) / np.sum(weights_sorted)

    def weighted_quantile(q: float) -> float:
        return float(values_sorted[np.searchsorted(cumulative, q, side="left")])

    mean_field = float(np.average(values, weights=weights))
    below_95 = float(np.sum(weights[values < 0.95 * NOMINAL_FIELD_KV_CM]) / np.sum(weights))
    below_90 = float(np.sum(weights[values < 0.90 * NOMINAL_FIELD_KV_CM]) / np.sum(weights))
    current = np.asarray(point.final_state["gap_current_density_A_cm2"], dtype=float)
    current_values = np.abs(current[np.isfinite(current)])
    return {
        "point_id": point.point_id,
        "rate_Hz_cm2": rate,
        "rho_ohm_cm": rho,
        "mean_gas_field_kV_cm_row_surrogate": mean_field,
        "p05_gas_field_kV_cm": weighted_quantile(0.05),
        "median_gas_field_kV_cm": weighted_quantile(0.50),
        "p95_gas_field_kV_cm": weighted_quantile(0.95),
        "min_gas_field_kV_cm": float(np.min(values)),
        "max_gas_field_kV_cm": float(np.max(values)),
        "gas_area_fraction_below_95pct_nominal_row_surrogate": below_95,
        "gas_area_fraction_below_90pct_nominal_row_surrogate": below_90,
        "mean_current_density_nA_cm2": float(np.mean(current_values)) * 1e9 if current_values.size else float("nan"),
        "end_time_s": float(point.manifest["execution"]["end_time_s"]),
        "supersteps": int(point.manifest["execution"]["supersteps"]),
    }


def normalize_to_low_rate(rows: list[dict[str, float]]) -> None:
    for rho in sorted({row["rho_ohm_cm"] for row in rows}):
        subset = [row for row in rows if row["rho_ohm_cm"] == rho]
        baseline = min(subset, key=lambda row: row["rate_Hz_cm2"])
        e0 = baseline["mean_gas_field_kV_cm_row_surrogate"]
        for row in subset:
            frac = row["mean_gas_field_kV_cm_row_surrogate"] / e0
            row["mean_field_fraction_vs_low_rate_row_surrogate"] = frac
            row["mean_field_change_percent_vs_low_rate_row_surrogate"] = 100.0 * (frac - 1.0)


def select_target(points, target_rate: float, target_rho: float):
    return min(points, key=lambda p: (
        abs(np.log10(point_coordinates(p)[1]) - np.log10(target_rho)),
        abs(np.log10(point_coordinates(p)[0]) - np.log10(target_rate)),
    ))


def select_point(points, rate: float, rho: float):
    return min(points, key=lambda p: (
        abs(np.log10(point_coordinates(p)[1]) - np.log10(rho)),
        abs(np.log10(point_coordinates(p)[0]) - np.log10(rate)),
    ))


def reshape_potential(point):
    state = point.final_state
    x = np.asarray(state["x_nodes_m"], dtype=float)
    z = np.asarray(state["z_nodes_m"], dtype=float)
    potential = np.asarray(state["potential_V"], dtype=float).reshape(len(z), len(x))
    return x, z, potential


def plot_geometry(point, out: Path) -> Path:
    state = point.final_state
    x = np.asarray(state["x_nodes_m"], dtype=float) * 1e3
    z = np.asarray(state["z_nodes_m"], dtype=float) * 1e3
    region = np.asarray(state["region_elem"], dtype=int)
    expected = (len(z) - 1, len(x) - 1)
    if region.shape != expected:
        region = region.reshape(expected)
    fig, ax = plt.subplots(figsize=(12.0, 4.8))
    cmap = ListedColormap(["#8f9aa3", "#d7f1ff", "#b6b6b6"])
    mesh = ax.pcolormesh(x, z, region, cmap=cmap, vmin=0, vmax=2, shading="flat")
    cbar = fig.colorbar(mesh, ax=ax, ticks=[0, 1, 2])
    cbar.ax.set_yticklabels(["soda-lime glass", "gas", "adhesive/Mylar spacer"])
    ax.set_xlabel("x along 200 mm spacer sheet [mm]")
    ax.set_ylabel("stack z [mm]")
    ax.set_title("MARQ 2D row surrogate of adhesive-dot spacer sheet")
    ax.text(0.01, 0.98,
        "13 × Ø2 mm dot cross-sections per gap; 16 mm pitch; 4 mm edge offset\n"
        "same row registration assumed in all 5 gaps\n"
        "2D row is extruded out of plane: use for local fields, not 3D area averages",
        transform=ax.transAxes, va="top", ha="left",
        bbox={"facecolor": "white", "alpha": 0.9, "edgecolor": "0.8"})
    fig.tight_layout()
    path = out / "geometry_map.png"
    fig.savefig(path, dpi=220)
    plt.close(fig)
    return path


def plot_final_potential(point, out: Path) -> Path:
    rate, rho = point_coordinates(point)
    x, z, grid = reshape_potential(point)
    fig, ax = plt.subplots(figsize=(12.0, 4.8))
    image = ax.pcolormesh(x * 1e3, z * 1e3, grid / 1e3, shading="auto", cmap="viridis", vmin=0.0, vmax=TOTAL_APPLIED_V / 1e3)
    fig.colorbar(image, ax=ax, label="potential [kV]")
    ax.set_xlabel("x [mm]")
    ax.set_ylabel("stack z [mm]")
    ax.set_title(f"Spacer-row final potential: Φ={rate:g} Hz/cm², ρ={rho:.2g} Ω·cm")
    fig.tight_layout()
    rho_label = f"{rho:.1e}".replace("+", "")
    rate_label = f"{rate:g}".replace(".", "p")
    path = out / f"final_potential_{rate_label}Hz_rho_{rho_label}.png"
    fig.savefig(path, dpi=220)
    plt.close(fig)
    return path


def gap_profile(point, gap_index: int) -> tuple[np.ndarray, np.ndarray]:
    _, _, x_mm, z_mm, _, _, region, field = element_grids(point)
    z_lo = GLASS_MM * (gap_index + 1) + GAP_MM * gap_index
    z_hi = z_lo + GAP_MM
    rows = (z_mm >= z_lo - 1e-12) & (z_mm <= z_hi + 1e-12)
    profile = np.full(x_mm.shape, np.nan, dtype=float)
    for ix in range(len(x_mm)):
        mask = rows & (region[:, ix] == 1) & np.isfinite(field[:, ix])
        if np.any(mask):
            profile[ix] = float(np.mean(field[mask, ix])) / 1e5
    return x_mm, profile


def plot_target_gap_profiles(point, out: Path) -> Path:
    rate, rho = point_coordinates(point)
    fig, ax = plt.subplots(figsize=(12.0, 5.2))
    for gap_index in range(N_GAPS):
        x, profile = gap_profile(point, gap_index)
        ax.plot(x, profile / NOMINAL_FIELD_KV_CM, linewidth=1.1, label=f"gap {gap_index + 1}")
    for center in DOT_CENTERS_MM:
        ax.axvspan(center - DOT_DIAMETER_MM / 2, center + DOT_DIAMETER_MM / 2, alpha=0.08)
    ax.set_xlim(60, 140)
    ax.set_xlabel("x [mm]")
    ax.set_ylabel("local |E| / nominal 100 kV/cm")
    ax.set_title(f"Local reduced field around spacer dots: Φ={rate:g} Hz/cm², ρ={rho:.2g} Ω·cm")
    ax.grid(True, alpha=0.25)
    ax.legend(ncol=5, fontsize=8)
    fig.tight_layout()
    path = out / "local_reduced_field_by_gap.png"
    fig.savefig(path, dpi=220)
    plt.close(fig)
    return path


def plot_rate_profiles(points, target_rho: float, out: Path) -> Path:
    available_rates = sorted({point_coordinates(p)[0] for p in points})
    fig, ax = plt.subplots(figsize=(12.0, 5.2))
    actual_rho = target_rho
    for rate in available_rates:
        point = select_point(points, rate, target_rho)
        actual_rate, actual_rho = point_coordinates(point)
        x, profile = gap_profile(point, N_GAPS // 2)
        ax.plot(x, profile / NOMINAL_FIELD_KV_CM, linewidth=1.2, label=f"{actual_rate:g} Hz/cm²")
    for center in DOT_CENTERS_MM:
        ax.axvspan(center - DOT_DIAMETER_MM / 2, center + DOT_DIAMETER_MM / 2, alpha=0.06)
    ax.set_xlim(60, 140)
    ax.set_xlabel("x [mm]")
    ax.set_ylabel("central-gap local |E| / nominal 100 kV/cm")
    ax.set_title(f"Rate dependence near repeated spacer dots, ρ≈{actual_rho:.2g} Ω·cm")
    ax.grid(True, alpha=0.25)
    ax.legend()
    fig.tight_layout()
    path = out / "local_reduced_field_rate_comparison.png"
    fig.savefig(path, dpi=220)
    plt.close(fig)
    return path


def plot_rate_metrics(rows: list[dict[str, float]], out: Path) -> Path:
    fig, axes = plt.subplots(2, 1, figsize=(8.8, 7.4), sharex=True)
    for rho in sorted({row["rho_ohm_cm"] for row in rows}):
        subset = sorted((row for row in rows if row["rho_ohm_cm"] == rho), key=lambda row: row["rate_Hz_cm2"])
        rate = np.asarray([row["rate_Hz_cm2"] for row in subset])
        mean_fraction = np.asarray([row["mean_field_fraction_vs_low_rate_row_surrogate"] for row in subset])
        p05 = np.asarray([row["p05_gas_field_kV_cm"] for row in subset])
        label = f"ρ={rho:.2g} Ω·cm"
        axes[0].plot(rate, 100.0 * mean_fraction, marker="o", label=label)
        axes[1].plot(rate, p05 / NOMINAL_FIELD_KV_CM, marker="o", label=label)
    axes[0].set_ylabel("2D-row mean E / low-rate mean [%]")
    axes[1].set_ylabel("5th-percentile local E / nominal")
    axes[1].set_xlabel("uniform local rate Φ [Hz/cm²]")
    for ax in axes:
        ax.set_xscale("log")
        ax.grid(True, which="both", alpha=0.25)
        ax.legend(fontsize=8)
    fig.suptitle("MARQ adhesive-dot row surrogate: rate dependence")
    fig.tight_layout()
    path = out / "rate_metrics.png"
    fig.savefig(path, dpi=220)
    plt.close(fig)
    return path


def write_metrics(rows: list[dict[str, float]], out: Path) -> Path:
    path = out / "spacer_row_metrics.csv"
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("campaign", type=Path, nargs="?", default=REPO / "legacy/PAST_RESULTS/phase_space/marq_tof_tracker_2026_spacer_array_rate")
    parser.add_argument("--out", type=Path, default=REPO / "results/analysis/marq_tof_tracker_2026_spacer_array")
    parser.add_argument("--target-rate", type=float, default=1000.0)
    parser.add_argument("--target-rho", type=float, default=1.3e12)
    args = parser.parse_args()
    region = load_stored_region(args.campaign, require_complete=True)
    args.out.mkdir(parents=True, exist_ok=True)
    rows = [gas_weighted_metrics(point) for point in region.points]
    rows.sort(key=lambda row: (row["rho_ohm_cm"], row["rate_Hz_cm2"]))
    normalize_to_low_rate(rows)
    target = select_target(region.points, args.target_rate, args.target_rho)
    geometry = plot_geometry(region.points[0], args.out)
    potential = plot_final_potential(target, args.out)
    gaps = plot_target_gap_profiles(target, args.out)
    rates = plot_rate_profiles(region.points, args.target_rho, args.out)
    rate_metrics = plot_rate_metrics(rows, args.out)
    table = write_metrics(rows, args.out)
    rate, rho = point_coordinates(target)
    selected = next(row for row in rows if row["point_id"] == target.point_id)
    print(f"Completed campaign: {args.campaign}")
    print(f"Geometry: {geometry}")
    print(f"Potential: {potential}")
    print(f"Gap profiles: {gaps}")
    print(f"Rate profile comparison: {rates}")
    print(f"Rate metrics: {rate_metrics}")
    print(f"Metrics CSV: {table}")
    print("Selected point: " f"Phi={rate:g} Hz/cm2, rho={rho:.2g} ohm cm, " f"2D-row mean field={selected['mean_gas_field_kV_cm_row_surrogate']:.6g} kV/cm, " f"p05={selected['p05_gas_field_kV_cm']:.6g} kV/cm")
    print("CAUTION: 2D-row means over-represent the physical area occupied by isolated 3D dots because the x-z solver extrudes each dot cross-section out of plane.")


if __name__ == "__main__":
    main()
