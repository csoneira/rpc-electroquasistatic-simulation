#!/usr/bin/env python3
from __future__ import annotations

"""Analyze the canonical J-PARC MARQ TOF-tracker MRPC rate campaign.

This script is analysis-only. It consumes the completed campaign store written by
scripts/run_phase_space_region.py and never advances or rebuilds the simulation.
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
ACTIVE_WIDTH_MM = 500.0
TOTAL_APPLIED_V = 13_000.0


def point_coordinates(point) -> tuple[float, float]:
    manifest = point.manifest["point"]
    return float(manifest["rate_hz_cm2"]), float(manifest["rho_ohm_cm"])


def reshape_potential(point) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    state = point.final_state
    x = np.asarray(state["x_nodes_m"], dtype=float)
    z = np.asarray(state["z_nodes_m"], dtype=float)
    V = np.asarray(state["potential_V"], dtype=float)
    return x, z, V.reshape(len(z), len(x))


def raw_metrics(point) -> dict[str, float]:
    state = point.final_state
    rate, rho = point_coordinates(point)
    region = np.asarray(state["region_elem"])
    field = np.asarray(state["element_E_magnitude_V_m"], dtype=float)
    gas_values = field[(region == 1) & np.isfinite(field)]
    if gas_values.size == 0:
        raise RuntimeError(f"{point.point_id}: no gas elements in stored final state")

    current = np.asarray(state["gap_current_density_A_cm2"], dtype=float)
    current_values = np.abs(current[np.isfinite(current)])

    return {
        "point_id": point.point_id,
        "rate_Hz_cm2": rate,
        "rho_ohm_cm": rho,
        "mean_gas_field_kV_cm": float(np.mean(gas_values)) / 1e5,
        "median_gas_field_kV_cm": float(np.median(gas_values)) / 1e5,
        "min_gas_field_kV_cm": float(np.min(gas_values)) / 1e5,
        "max_gas_field_kV_cm": float(np.max(gas_values)) / 1e5,
        "mean_current_density_nA_cm2": (
            float(np.mean(current_values)) * 1e9 if current_values.size else float("nan")
        ),
        "end_time_s": float(point.manifest["execution"]["end_time_s"]),
        "supersteps": int(point.manifest["execution"]["supersteps"]),
    }


def normalize_to_low_rate(rows: list[dict[str, float]]) -> None:
    for rho in sorted({row["rho_ohm_cm"] for row in rows}):
        subset = [row for row in rows if row["rho_ohm_cm"] == rho]
        baseline = min(subset, key=lambda row: row["rate_Hz_cm2"])
        E0 = baseline["mean_gas_field_kV_cm"]
        for row in subset:
            fraction = row["mean_gas_field_kV_cm"] / E0
            row["field_fraction_low_rate"] = fraction
            row["field_change_percent_vs_low_rate"] = 100.0 * (fraction - 1.0)


def select_target(points, target_rate: float, target_rho: float):
    return min(
        points,
        key=lambda p: (
            abs(np.log10(point_coordinates(p)[1]) - np.log10(target_rho)),
            abs(np.log10(point_coordinates(p)[0]) - np.log10(target_rate)),
        ),
    )


def plot_geometry(point, out: Path) -> Path:
    state = point.final_state
    x = np.asarray(state["x_nodes_m"], dtype=float) * 1e3
    z = np.asarray(state["z_nodes_m"], dtype=float) * 1e3
    region = np.asarray(state["region_elem"], dtype=int)

    fig, ax = plt.subplots(figsize=(10.5, 4.8))
    cmap = ListedColormap(["#8f9aa3", "#d7f1ff", "#b6b6b6"])
    mesh = ax.pcolormesh(x, z, region, cmap=cmap, vmin=0, vmax=2, shading="flat")
    cbar = fig.colorbar(mesh, ax=ax, ticks=[0, 1, 2])
    cbar.ax.set_yticklabels(["soda-lime glass", "gas", "spacer"])
    ax.set_xlabel("transverse x [mm]")
    ax.set_ylabel("stack z [mm]")
    ax.set_title("MARQ TOF-tracker representative solved EQS geometry")
    ax.text(
        0.02,
        0.97,
        "500 mm active width × 1000 mm implicit depth\n"
        "5 × 0.26 mm gaps; 6 × 0.40 mm soda-lime plates\n"
        "planar rate study: fishing-line/tape spacer positions not modeled",
        transform=ax.transAxes,
        va="top",
        ha="left",
        bbox={"facecolor": "white", "alpha": 0.9, "edgecolor": "0.8"},
    )
    fig.tight_layout()
    path = out / "geometry_map.png"
    fig.savefig(path, dpi=220)
    plt.close(fig)
    return path


def plot_final_potential(point, out: Path) -> Path:
    rate, rho = point_coordinates(point)
    x, z, grid = reshape_potential(point)
    fig, ax = plt.subplots(figsize=(10.5, 4.8))
    image = ax.pcolormesh(
        x * 1e3,
        z * 1e3,
        grid / 1e3,
        shading="auto",
        cmap="viridis",
        vmin=0.0,
        vmax=TOTAL_APPLIED_V / 1e3,
    )
    fig.colorbar(image, ax=ax, label="potential [kV]")
    ax.set_xlabel("transverse x [mm]")
    ax.set_ylabel("stack z [mm]")
    ax.set_title(f"Final potential: Φ={rate:g} Hz/cm², ρ={rho:.2g} Ω·cm")
    fig.tight_layout()
    rho_label = f"{rho:.1e}".replace("+", "")
    rate_label = f"{rate:g}".replace(".", "p")
    path = out / f"final_potential_{rate_label}Hz_rho_{rho_label}.png"
    fig.savefig(path, dpi=220)
    plt.close(fig)
    return path


def write_csv(rows: list[dict[str, float]], out: Path) -> Path:
    path = out / "rate_performance.csv"
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return path


def write_thresholds(rows: list[dict[str, float]], out: Path) -> Path:
    path = out / "field_loss_thresholds.csv"
    fieldnames = [
        "rho_ohm_cm",
        "first_rate_5pct_loss_Hz_cm2",
        "first_rate_10pct_loss_Hz_cm2",
    ]
    output = []
    for rho in sorted({row["rho_ohm_cm"] for row in rows}):
        subset = sorted(
            (row for row in rows if row["rho_ohm_cm"] == rho),
            key=lambda row: row["rate_Hz_cm2"],
        )

        def first_crossing(limit: float) -> float:
            for row in subset:
                if row["field_change_percent_vs_low_rate"] <= -limit:
                    return row["rate_Hz_cm2"]
            return float("nan")

        output.append(
            {
                "rho_ohm_cm": rho,
                "first_rate_5pct_loss_Hz_cm2": first_crossing(5.0),
                "first_rate_10pct_loss_Hz_cm2": first_crossing(10.0),
            }
        )

    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(output)
    return path


def plot_rate_performance(rows: list[dict[str, float]], out: Path) -> Path:
    rhos = sorted({row["rho_ohm_cm"] for row in rows})
    fig, axes = plt.subplots(2, 1, figsize=(8.8, 7.5), sharex=True)

    for rho in rhos:
        subset = sorted(
            (row for row in rows if row["rho_ohm_cm"] == rho),
            key=lambda row: row["rate_Hz_cm2"],
        )
        rate = np.asarray([row["rate_Hz_cm2"] for row in subset])
        field_fraction = np.asarray([row["field_fraction_low_rate"] for row in subset])
        current = np.asarray([row["mean_current_density_nA_cm2"] for row in subset])
        label = f"ρ={rho:.2g} Ω·cm"
        axes[0].plot(rate, 100.0 * field_fraction, marker="o", label=label)
        axes[1].plot(rate, current, marker="o", label=label)

    for marker in (30.0, 100.0, 300.0, 1000.0):
        axes[0].axvline(marker, color="0.75", linestyle=":", linewidth=0.8)
        axes[1].axvline(marker, color="0.75", linestyle=":", linewidth=0.8)

    axes[0].axhline(95.0, color="0.45", linestyle="--", linewidth=1.0, label="5% field loss")
    axes[0].axhline(90.0, color="0.45", linestyle="-.", linewidth=1.0, label="10% field loss")
    axes[0].set_ylabel("mean gas field / low-rate field [%]")
    axes[1].set_ylabel("mean |j| [nA/cm²]")
    axes[1].set_xlabel("local uniform hit rate Φ [Hz/cm²]")
    axes[0].set_xscale("log")
    axes[1].set_xscale("log")
    axes[0].grid(True, which="both", alpha=0.25)
    axes[1].grid(True, which="both", alpha=0.25)
    axes[0].legend(fontsize=8)
    axes[1].legend(fontsize=8)
    fig.suptitle("J-PARC MARQ TOF-tracker MRPC: canonical rate-loading study")
    fig.tight_layout()
    path = out / "rate_performance.png"
    fig.savefig(path, dpi=220)
    plt.close(fig)
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "campaign",
        type=Path,
        nargs="?",
        default=REPO / "legacy/PAST_RESULTS/phase_space/marq_tof_tracker_2026_rate",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=REPO / "results/analysis/marq_tof_tracker_2026",
    )
    parser.add_argument("--target-rate", type=float, default=1000.0)
    parser.add_argument("--target-rho", type=float, default=1.3e12)
    args = parser.parse_args()

    region = load_stored_region(args.campaign, require_complete=True)
    args.out.mkdir(parents=True, exist_ok=True)

    rows = [raw_metrics(point) for point in region.points]
    rows.sort(key=lambda row: (row["rho_ohm_cm"], row["rate_Hz_cm2"]))
    normalize_to_low_rate(rows)

    target = select_target(region.points, args.target_rate, args.target_rho)
    geometry = plot_geometry(region.points[0], args.out)
    potential = plot_final_potential(target, args.out)
    csv_path = write_csv(rows, args.out)
    threshold_path = write_thresholds(rows, args.out)
    performance = plot_rate_performance(rows, args.out)

    target_row = next(row for row in rows if row["point_id"] == target.point_id)
    target_rate, target_rho = point_coordinates(target)

    print(f"Completed campaign: {args.campaign}")
    print(f"Geometry map: {geometry}")
    print(f"Final potential: {potential}")
    print(f"Rate performance: {performance}")
    print(f"Rate table: {csv_path}")
    print(f"Field-loss thresholds: {threshold_path}")
    print(
        "Selected point: "
        f"Phi={target_rate:g} Hz/cm2, rho={target_rho:.2g} ohm cm, "
        f"<Egas>={target_row['mean_gas_field_kV_cm']:.6g} kV/cm, "
        f"field change={target_row['field_change_percent_vs_low_rate']:.3f}%"
    )


if __name__ == "__main__":
    main()
