#!/usr/bin/env python3
from __future__ import annotations

"""Analyze the MARQ adhesive-dot spacer material/conductivity campaign.

Analysis-only: this script consumes a completed persisted campaign and never
advances or rebuilds the simulation.

The physical geometry is the same 2D x-z spacer-row surrogate used by
analyze_marq_tof_tracker_2026_spacer_array.py. The material scan changes only
spacer epsilon_r and finite conductivity at fixed reference glass resistivity.
"""

import argparse
import csv
from pathlib import Path
import sys

import matplotlib.pyplot as plt
import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "software" / "src"))

from mrpc_analysis.general.store import load_stored_region

N_GAPS = 5
GAP_MM = 0.26
GLASS_MM = 0.4
V_GAP = 2600.0
DOT_DIAMETER_MM = 2.0
DOT_RADIUS_M = 1.0e-3
DOT_AREA_M2 = np.pi * DOT_RADIUS_M**2
DOT_LENGTH_M = GAP_MM * 1e-3
NOMINAL_FIELD_KV_CM = V_GAP / GAP_MM / 100.0
GLASS_RHO_OHM_CM = 1.3e12
GLASS_SIGMA_S_M = 1.0 / (GLASS_RHO_OHM_CM / 100.0)

CASES = [
    ("mylar_A_23C", 3.24, 1.0e-15),
    ("kapton_HN_23C", 3.40, 6.666666666666667e-16),
    ("glass_eps_100x_more_resistive", 7.0, GLASS_SIGMA_S_M / 100.0),
    ("glass_matched", 7.0, GLASS_SIGMA_S_M),
    ("glass_eps_10x_more_conductive", 7.0, GLASS_SIGMA_S_M * 10.0),
    ("glass_eps_100x_more_conductive", 7.0, GLASS_SIGMA_S_M * 100.0),
    ("glass_eps_1e4x_more_conductive", 7.0, GLASS_SIGMA_S_M * 1.0e4),
    ("glass_eps_1e6x_more_conductive", 7.0, GLASS_SIGMA_S_M * 1.0e6),
]


def point_coordinates(point) -> tuple[float, float, float]:
    manifest = point.manifest["point"]
    cfg = manifest["cfg"]
    electrical = cfg["electrical"]
    return (
        float(manifest["rate_hz_cm2"]),
        float(electrical["epsilon_r_spacer"]),
        float(electrical["sigma_spacer_S_m"]),
    )


def case_label(epsilon_r: float, sigma: float) -> str:
    for label, eps_ref, sigma_ref in CASES:
        if np.isclose(epsilon_r, eps_ref, rtol=0.0, atol=1e-12) and np.isclose(
            sigma, sigma_ref, rtol=1e-10, atol=0.0
        ):
            return label
    raise RuntimeError(
        f"Unrecognized material point: epsilon_r={epsilon_r}, sigma={sigma} S/m"
    )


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
    return x_mm, z_mm, dx_mm, dz_mm, region, field


def weighted_quantile(values, weights, q: float) -> float:
    order = np.argsort(values)
    values = values[order]
    weights = weights[order]
    cumulative = np.cumsum(weights) / np.sum(weights)
    return float(values[np.searchsorted(cumulative, q, side="left")])


def metrics(point) -> dict[str, float | str]:
    rate, epsilon_r, sigma = point_coordinates(point)
    label = case_label(epsilon_r, sigma)
    _, _, dx_mm, dz_mm, region, field = element_grids(point)
    area_weights = dz_mm[:, None] * dx_mm[None, :]

    gas = (region == 1) & np.isfinite(field)
    spacer = (region == 2) & np.isfinite(field)
    if not np.any(gas):
        raise RuntimeError(f"{point.point_id}: no finite gas elements")

    gas_values = field[gas] / 1e5
    gas_weights = area_weights[gas]
    mean_gas = float(np.average(gas_values, weights=gas_weights))
    p05 = weighted_quantile(gas_values, gas_weights, 0.05)
    p50 = weighted_quantile(gas_values, gas_weights, 0.50)
    p95 = weighted_quantile(gas_values, gas_weights, 0.95)
    below_95 = float(
        np.sum(gas_weights[gas_values < 0.95 * NOMINAL_FIELD_KV_CM])
        / np.sum(gas_weights)
    )
    below_90 = float(
        np.sum(gas_weights[gas_values < 0.90 * NOMINAL_FIELD_KV_CM])
        / np.sum(gas_weights)
    )

    if np.any(spacer):
        spacer_values = field[spacer]
        spacer_weights = area_weights[spacer]
        mean_spacer_field = float(
            np.average(spacer_values, weights=spacer_weights)
        )
        max_spacer_field = float(np.max(spacer_values))
    else:
        mean_spacer_field = float("nan")
        max_spacer_field = float("nan")

    rho_ohm_m = 1.0 / sigma
    rho_ohm_cm = 100.0 * rho_ohm_m
    ideal_dot_current_A = sigma * DOT_AREA_M2 * V_GAP / DOT_LENGTH_M
    ideal_dot_power_W = ideal_dot_current_A * V_GAP

    return {
        "point_id": point.point_id,
        "material_id": label,
        "rate_Hz_cm2": rate,
        "epsilon_r_spacer": epsilon_r,
        "sigma_spacer_S_m": sigma,
        "rho_spacer_ohm_cm": rho_ohm_cm,
        "conductivity_ratio_to_reference_glass": sigma / GLASS_SIGMA_S_M,
        "ideal_single_dot_current_full_gap_A": ideal_dot_current_A,
        "ideal_single_dot_power_full_gap_W": ideal_dot_power_W,
        "mean_gas_field_kV_cm_row_surrogate": mean_gas,
        "p05_gas_field_kV_cm": p05,
        "median_gas_field_kV_cm": p50,
        "p95_gas_field_kV_cm": p95,
        "min_gas_field_kV_cm": float(np.min(gas_values)),
        "max_gas_field_kV_cm": float(np.max(gas_values)),
        "p95_minus_p05_over_nominal": (p95 - p05) / NOMINAL_FIELD_KV_CM,
        "gas_area_fraction_below_95pct_nominal_row_surrogate": below_95,
        "gas_area_fraction_below_90pct_nominal_row_surrogate": below_90,
        "mean_spacer_field_kV_cm": mean_spacer_field / 1e5,
        "max_spacer_field_kV_cm": max_spacer_field / 1e5,
        "mean_spacer_ohmic_current_density_A_m2": sigma * mean_spacer_field,
        "max_spacer_ohmic_current_density_A_m2": sigma * max_spacer_field,
        "end_time_s": float(point.manifest["execution"]["end_time_s"]),
        "supersteps": int(point.manifest["execution"]["supersteps"]),
    }


def gap_profile(point, gap_index: int) -> tuple[np.ndarray, np.ndarray]:
    x_mm, z_mm, _, _, region, field = element_grids(point)
    z_lo = GLASS_MM * (gap_index + 1) + GAP_MM * gap_index
    z_hi = z_lo + GAP_MM
    rows = (z_mm >= z_lo - 1e-12) & (z_mm <= z_hi + 1e-12)
    profile = np.full(x_mm.shape, np.nan, dtype=float)
    for ix in range(len(x_mm)):
        mask = rows & (region[:, ix] == 1) & np.isfinite(field[:, ix])
        if np.any(mask):
            profile[ix] = float(np.mean(field[mask, ix])) / 1e5
    return x_mm, profile


def select_point(points, label: str, rate: float):
    candidates = []
    for point in points:
        p_rate, eps, sigma = point_coordinates(point)
        if case_label(eps, sigma) == label:
            candidates.append((abs(np.log10(p_rate) - np.log10(rate)), point))
    if not candidates:
        raise RuntimeError(f"No point for {label}")
    return min(candidates, key=lambda item: item[0])[1]


def plot_local_material_profiles(points, out: Path, target_rate: float) -> Path:
    fig, ax = plt.subplots(figsize=(12.0, 5.6))
    for label, _, _ in CASES:
        point = select_point(points, label, target_rate)
        rate, _, _ = point_coordinates(point)
        x, profile = gap_profile(point, N_GAPS // 2)
        ax.plot(
            x,
            profile / NOMINAL_FIELD_KV_CM,
            linewidth=1.1,
            label=f"{label} ({rate:g} Hz/cm²)",
        )
    ax.axvspan(99.0, 101.0, alpha=0.08)
    ax.set_xlim(92.0, 108.0)
    ax.set_xlabel("x around central spacer [mm]")
    ax.set_ylabel("central-gap local |E| / nominal")
    ax.set_title("MARQ spacer material comparison near one adhesive-dot position")
    ax.grid(True, alpha=0.25)
    ax.legend(fontsize=7)
    fig.tight_layout()
    path = out / "local_reduced_field_material_comparison.png"
    fig.savefig(path, dpi=220)
    plt.close(fig)
    return path


def plot_tradeoff(rows, out: Path, target_rate: float) -> Path:
    subset = [
        row
        for row in rows
        if np.isclose(
            float(row["rate_Hz_cm2"]), target_rate, rtol=0.0, atol=1e-12
        )
    ]
    fig, ax = plt.subplots(figsize=(9.0, 6.0))
    for row in subset:
        x = float(row["ideal_single_dot_current_full_gap_A"])
        y = float(row["p05_gas_field_kV_cm"]) / NOMINAL_FIELD_KV_CM
        ax.scatter([x], [y], s=45)
        ax.annotate(
            str(row["material_id"]),
            (x, y),
            xytext=(5, 4),
            textcoords="offset points",
            fontsize=7,
        )
    ax.set_xscale("log")
    ax.set_xlabel("ideal single-dot ohmic current at full 2.6 kV [A]")
    ax.set_ylabel("5th-percentile gas field / nominal")
    ax.set_title(f"Field-quality / leakage tradeoff at {target_rate:g} Hz/cm²")
    ax.grid(True, which="both", alpha=0.25)
    fig.tight_layout()
    path = out / "material_tradeoff_1000Hz.png"
    fig.savefig(path, dpi=220)
    plt.close(fig)
    return path


def plot_rate_response(rows, out: Path) -> Path:
    fig, ax = plt.subplots(figsize=(9.0, 5.8))
    for label, _, _ in CASES:
        subset = sorted(
            (row for row in rows if row["material_id"] == label),
            key=lambda row: float(row["rate_Hz_cm2"]),
        )
        rate = np.asarray([float(row["rate_Hz_cm2"]) for row in subset])
        p05 = np.asarray([float(row["p05_gas_field_kV_cm"]) for row in subset])
        ax.plot(rate, p05 / NOMINAL_FIELD_KV_CM, marker="o", label=label)
    ax.set_xscale("log")
    ax.set_xlabel("uniform local rate Φ [Hz/cm²]")
    ax.set_ylabel("5th-percentile gas field / nominal")
    ax.set_title("Spacer-material sensitivity from low rate to 1 kHz/cm²")
    ax.grid(True, which="both", alpha=0.25)
    ax.legend(fontsize=7)
    fig.tight_layout()
    path = out / "material_rate_response.png"
    fig.savefig(path, dpi=220)
    plt.close(fig)
    return path


def write_metrics(rows, out: Path) -> Path:
    path = out / "material_metrics.csv"
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "campaign",
        type=Path,
        nargs="?",
        default=REPO / "legacy/PAST_RESULTS/phase_space/marq_tof_tracker_2026_spacer_materials",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=REPO / "results/analysis/marq_tof_tracker_2026_spacer_materials",
    )
    parser.add_argument("--target-rate", type=float, default=1000.0)
    args = parser.parse_args()

    region = load_stored_region(args.campaign, require_complete=True)
    args.out.mkdir(parents=True, exist_ok=True)

    rows = [metrics(point) for point in region.points]
    rows.sort(
        key=lambda row: (str(row["material_id"]), float(row["rate_Hz_cm2"]))
    )

    csv_path = write_metrics(rows, args.out)
    local = plot_local_material_profiles(region.points, args.out, args.target_rate)
    tradeoff = plot_tradeoff(rows, args.out, args.target_rate)
    rate_plot = plot_rate_response(rows, args.out)

    print(f"Completed campaign: {args.campaign}")
    print(f"Material metrics: {csv_path}")
    print(f"Local field comparison: {local}")
    print(f"Tradeoff plot: {tradeoff}")
    print(f"Rate response: {rate_plot}")

    target_rows = [
        row
        for row in rows
        if np.isclose(
            float(row["rate_Hz_cm2"]), args.target_rate, rtol=0.0, atol=1e-12
        )
    ]
    print("\nTARGET_RATE_SUMMARY")
    for row in sorted(
        target_rows,
        key=lambda item: float(item["ideal_single_dot_current_full_gap_A"]),
    ):
        print(
            f"{row['material_id']}: "
            f"eps={float(row['epsilon_r_spacer']):.4g}, "
            f"sigma={float(row['sigma_spacer_S_m']):.4g} S/m, "
            f"I_dot(full-gap)={float(row['ideal_single_dot_current_full_gap_A']):.4g} A, "
            f"p05(E)/E0={float(row['p05_gas_field_kV_cm']) / NOMINAL_FIELD_KV_CM:.6f}, "
            f"f(E<0.9E0)={float(row['gas_area_fraction_below_90pct_nominal_row_surrogate']):.6f}"
        )


if __name__ == "__main__":
    main()
