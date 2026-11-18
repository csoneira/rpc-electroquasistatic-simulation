#!/usr/bin/env python3
from __future__ import annotations

"""Analyze the canonical Santonico-Cardarelli 1981 RPC rate campaign.

This script never advances or rebuilds the simulation. It consumes the completed
campaign store produced by scripts/run_phase_space_region.py and writes:
  - geometry_map.png
  - final_potential_<rate>Hz_<rho>.png
  - rate_performance.png
  - rate_performance.csv

The active EQS model is the central 13 cm transverse cross-section of one of the
historical counters: 2 mm Bakelite / 1.5 mm gas / 2 mm Bakelite. The 85 cm
dimension is the implicit out-of-plane detector length. The external conducting
paper, ground copper foil, 3 mm PVC and pickup strips are shown as construction
context but are not additional solved dielectric regions in this campaign.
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


GAP_MM = 1.5
PLATE_MM = 2.0
ACTIVE_WIDTH_MM = 130.0
APPLIED_V = 10_000.0


def point_coordinates(point) -> tuple[float, float]:
    manifest = point.manifest["point"]
    return float(manifest["rate_hz_cm2"]), float(manifest["rho_ohm_cm"])


def reshape_potential(point) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    state = point.final_state
    x = np.asarray(state["x_nodes_m"], dtype=float)
    z = np.asarray(state["z_nodes_m"], dtype=float)
    V = np.asarray(state["potential_V"], dtype=float)
    return x, z, V.reshape(len(z), len(x))


def final_metrics(point) -> dict[str, float]:
    state = point.final_state
    rate, rho = point_coordinates(point)
    region = np.asarray(state["region_elem"])
    field = np.asarray(state["element_E_magnitude_V_m"], dtype=float)
    gas = region == 1
    gas_values = field[gas & np.isfinite(field)]
    if gas_values.size == 0:
        raise RuntimeError(f"{point.point_id}: no gas elements in stored final state")

    mean_field = float(np.mean(gas_values))
    median_field = float(np.median(gas_values))
    min_field = float(np.min(gas_values))
    max_field = float(np.max(gas_values))
    nominal_field = APPLIED_V / (GAP_MM * 1e-3)

    j = np.asarray(state["gap_current_density_A_cm2"], dtype=float)
    j_values = np.abs(j[np.isfinite(j)])
    mean_j = float(np.mean(j_values)) if j_values.size else float("nan")

    return {
        "point_id": point.point_id,
        "rate_Hz_cm2": rate,
        "rho_ohm_cm": rho,
        "mean_gas_field_kV_cm": mean_field / 1e5,
        "median_gas_field_kV_cm": median_field / 1e5,
        "min_gas_field_kV_cm": min_field / 1e5,
        "max_gas_field_kV_cm": max_field / 1e5,
        "mean_gap_voltage_V": mean_field * GAP_MM * 1e-3,
        "mean_field_fraction_nominal": mean_field / nominal_field,
        "mean_field_change_percent": 100.0 * (mean_field / nominal_field - 1.0),
        "mean_current_density_nA_cm2": mean_j * 1e9,
        "end_time_s": float(point.manifest["execution"]["end_time_s"]),
        "supersteps": int(point.manifest["execution"]["supersteps"]),
    }


def plot_geometry(point, out: Path) -> Path:
    state = point.final_state
    x = np.asarray(state["x_nodes_m"], dtype=float) * 1e3
    z = np.asarray(state["z_nodes_m"], dtype=float) * 1e3
    region = np.asarray(state["region_elem"], dtype=int)

    fig, axes = plt.subplots(1, 2, figsize=(12.0, 4.8))

    cmap = ListedColormap(["#9b7653", "#cdefff", "#b6b6b6"])
    mesh = axes[0].pcolormesh(
        x,
        z,
        region,
        cmap=cmap,
        vmin=0,
        vmax=2,
        shading="flat",
    )
    cbar = fig.colorbar(mesh, ax=axes[0], ticks=[0, 1, 2], fraction=0.046, pad=0.04)
    cbar.ax.set_yticklabels(["Bakelite", "gas", "spacer"])
    axes[0].set_xlabel("transverse x [mm]")
    axes[0].set_ylabel("stack z [mm]")
    axes[0].set_title("Solved EQS geometry")
    axes[0].set_aspect("auto")
    axes[0].text(
        0.02,
        0.97,
        "13 cm chamber width\n85 cm out of plane",
        transform=axes[0].transAxes,
        va="top",
        ha="left",
        bbox={"facecolor": "white", "alpha": 0.85, "edgecolor": "0.8"},
    )

    ax = axes[1]
    ax.set_xlim(0, ACTIVE_WIDTH_MM)
    ax.set_ylim(-0.6, 9.2)
    ax.add_patch(plt.Rectangle((0, 0), ACTIVE_WIDTH_MM, PLATE_MM, facecolor="#9b7653"))
    ax.add_patch(plt.Rectangle((0, PLATE_MM), ACTIVE_WIDTH_MM, GAP_MM, facecolor="#cdefff"))
    ax.add_patch(
        plt.Rectangle(
            (0, PLATE_MM + GAP_MM),
            ACTIVE_WIDTH_MM,
            PLATE_MM,
            facecolor="#9b7653",
        )
    )
    z_top = 2 * PLATE_MM + GAP_MM
    ax.plot([0, ACTIVE_WIDTH_MM], [0, 0], color="black", linewidth=3)
    ax.plot([0, ACTIVE_WIDTH_MM], [z_top, z_top], color="black", linewidth=3)
    ax.add_patch(
        plt.Rectangle(
            (0, z_top),
            ACTIVE_WIDTH_MM,
            3.0,
            facecolor="#e6e6e6",
            alpha=0.9,
        )
    )
    ax.plot(
        [0, ACTIVE_WIDTH_MM],
        [z_top + 3.0, z_top + 3.0],
        color="#c75b39",
        linewidth=4,
    )
    ax.text(3, 1.0, "2 mm Bakelite", va="center")
    ax.text(3, PLATE_MM + GAP_MM / 2, "1.5 mm Ar/isobutane gas", va="center")
    ax.text(3, PLATE_MM + GAP_MM + 1.0, "2 mm Bakelite", va="center")
    ax.text(3, -0.2, "Cu foil / GND", va="top")
    ax.text(3, z_top + 0.15, "conducting paper / HV", va="bottom")
    ax.text(3, z_top + 1.5, "3 mm PVC (construction context)", va="center")
    ax.text(3, z_top + 3.15, "pickup strips", va="bottom")
    ax.set_xlabel("transverse x [mm]")
    ax.set_ylabel("construction z [mm]")
    ax.set_title("Historical construction context")
    ax.grid(False)

    fig.suptitle("Santonico–Cardarelli RPC (1981)")
    fig.tight_layout()
    path = out / "geometry_map.png"
    fig.savefig(path, dpi=220)
    plt.close(fig)
    return path


def select_target(points, target_rate: float, target_rho: float):
    return min(
        points,
        key=lambda p: (
            abs(np.log10(point_coordinates(p)[1]) - np.log10(target_rho)),
            abs(point_coordinates(p)[0] - target_rate),
        ),
    )


def plot_final_potential(point, out: Path) -> Path:
    rate, rho = point_coordinates(point)
    x, z, grid = reshape_potential(point)

    fig, ax = plt.subplots(figsize=(10.0, 4.8))
    image = ax.pcolormesh(
        x * 1e3,
        z * 1e3,
        grid / 1e3,
        shading="auto",
        cmap="viridis",
        vmin=0.0,
        vmax=APPLIED_V / 1e3,
    )
    fig.colorbar(image, ax=ax, label="potential [kV]")
    ax.axhline(PLATE_MM, color="white", linewidth=0.8, alpha=0.8)
    ax.axhline(PLATE_MM + GAP_MM, color="white", linewidth=0.8, alpha=0.8)
    ax.set_xlabel("transverse x [mm]")
    ax.set_ylabel("stack z [mm]")
    ax.set_title(
        f"Final potential: Φ={rate:g} Hz/cm², ρ={rho:.1e} Ω·cm"
    )
    fig.tight_layout()

    rho_label = f"{rho:.0e}".replace("+", "")
    rate_label = f"{rate:g}".replace(".", "p")
    path = out / f"final_potential_{rate_label}Hz_rho_{rho_label}.png"
    fig.savefig(path, dpi=220)
    plt.close(fig)
    return path


def write_metrics_csv(rows: list[dict[str, float]], out: Path) -> Path:
    path = out / "rate_performance.csv"
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return path


def plot_rate_performance(rows: list[dict[str, float]], out: Path) -> Path:
    rhos = sorted({row["rho_ohm_cm"] for row in rows})
    fig, axes = plt.subplots(2, 1, figsize=(8.6, 7.4), sharex=True)

    for rho in rhos:
        subset = sorted(
            (row for row in rows if row["rho_ohm_cm"] == rho),
            key=lambda row: row["rate_Hz_cm2"],
        )
        rate = np.asarray([row["rate_Hz_cm2"] for row in subset])
        field = np.asarray([row["mean_gas_field_kV_cm"] for row in subset])
        current = np.asarray([row["mean_current_density_nA_cm2"] for row in subset])
        label = f"ρ={rho:.1e} Ω·cm"
        axes[0].plot(rate, field, marker="o", label=label)
        axes[1].plot(rate, current, marker="o", label=label)

    nominal = APPLIED_V / (GAP_MM * 1e-3) / 1e5
    axes[0].axhline(nominal, color="0.45", linestyle=":", label="zero-rate nominal field")
    axes[0].axvline(50.0, color="0.55", linestyle="--", label="historical ~50 Hz/cm² scale")
    axes[1].axvline(50.0, color="0.55", linestyle="--")
    axes[0].set_ylabel("mean final gas field [kV/cm]")
    axes[1].set_ylabel("mean |j| [nA/cm²]")
    axes[1].set_xlabel("uniform incident rate Φ [Hz/cm²]")
    axes[0].set_xscale("log")
    axes[1].set_xscale("log")
    axes[0].grid(True, which="both", alpha=0.25)
    axes[1].grid(True, which="both", alpha=0.25)
    axes[0].legend()
    axes[1].legend()
    fig.suptitle("Santonico–Cardarelli 1981 RPC: canonical simulator rate response")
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
        default=REPO / "legacy/PAST_RESULTS/phase_space/santonico_cardarelli_1981_rate",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=REPO / "results/analysis/santonico_cardarelli_1981",
    )
    parser.add_argument("--target-rate", type=float, default=50.0)
    parser.add_argument("--target-rho", type=float, default=1e11)
    args = parser.parse_args()

    region = load_stored_region(args.campaign, require_complete=True)
    args.out.mkdir(parents=True, exist_ok=True)

    rows = [final_metrics(point) for point in region.points]
    rows.sort(key=lambda row: (row["rho_ohm_cm"], row["rate_Hz_cm2"]))

    target = select_target(region.points, args.target_rate, args.target_rho)
    geometry = plot_geometry(region.points[0], args.out)
    potential = plot_final_potential(target, args.out)
    csv_path = write_metrics_csv(rows, args.out)
    performance = plot_rate_performance(rows, args.out)

    target_rate, target_rho = point_coordinates(target)
    target_row = next(row for row in rows if row["point_id"] == target.point_id)

    print(f"Completed campaign: {args.campaign}")
    print(f"Geometry map: {geometry}")
    print(f"Final potential: {potential}")
    print(f"Rate performance: {performance}")
    print(f"Rate table: {csv_path}")
    print(
        "Selected final-V point: "
        f"Phi={target_rate:g} Hz/cm2, rho={target_rho:.1e} ohm cm, "
        f"<Egas>={target_row['mean_gas_field_kV_cm']:.6g} kV/cm, "
        f"<Vgap>={target_row['mean_gap_voltage_V']:.6g} V"
    )


if __name__ == "__main__":
    main()
