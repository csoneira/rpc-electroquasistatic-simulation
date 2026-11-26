#!/usr/bin/env python3
"""Combine the 5 MΩ/□ baseline and paint-resistivity extension scan."""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.cm import ScalarMappable
from matplotlib.colors import LinearSegmentedColormap, LogNorm
import numpy as np

FIT_ANALYSIS_DIR = Path(__file__).resolve().parents[1] / "lip_monogap_rpc_2d_electrode_rate_scan_2m"
sys.path.insert(0, str(FIT_ANALYSIS_DIR))
from fit_potential_shapes import analyze_profiles
from plot_rate_resistivity_surface import analyze as analyze_rate_resistivity_surface


SETUPS = {
    "resistive_paint_2d_hv_slice": "Resistive paint",
    "paint_silver_frame_2d_hv_slice": "Raised rail · end pillars",
    "paint_silver_frame_cross_2d_hv_slice": "Raised rail · end + center pillars",
}
RESISTIVITIES = (1.0e6, 5.0e6, 1.0e8)
RATES = (0.013, 0.1, 1.0, 10.0, 100.0, 1000.0, 50000.0)


def _profiles_from_run(run_dir: Path) -> list[dict]:
    profiles = []
    for manifest_path in sorted((run_dir / "points").glob("*/manifest.json")):
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        point, execution = manifest["point"], manifest["execution"]
        if not execution.get("completed"):
            raise RuntimeError(f"incomplete point: {manifest_path.parent.name}")
        setup_id = point["point_id"].split("__p", 1)[0]
        if setup_id not in SETUPS:
            continue
        cfg = point["cfg"]
        electrode = cfg["geometry3d"]["electrode_model"]
        rho = float(electrode["surface_resistivity_ohm_square"])
        with np.load(manifest_path.parent / "final_state.npz", allow_pickle=False) as state:
            x = np.asarray(state["x_nodes_m"], dtype=float)
            z = np.asarray(state["z_nodes_m"], dtype=float)
            potential = np.asarray(state["potential_V"], dtype=float).reshape(len(z), len(x))
        geometry, world = cfg["geometry"], cfg["world"]
        origin_z = float(world.get("detector_origin_z_mm", 0.0)) * 1e-3
        top_glass = origin_z + (int(geometry["n_gaps"]) + 1) * float(geometry["glass_thickness_mm"]) * 1e-3
        top_film = top_glass + float(electrode.get("layer_thickness_mm", 0.0)) * 1e-3
        iz0, iz1 = int(np.argmin(abs(z - top_glass))), int(np.argmin(abs(z - top_film)))
        lo, hi = sorted((iz0, iz1))
        profile = np.mean(potential[lo:hi + 1, :], axis=0)
        x_min = float(world.get("detector_origin_x_mm", 0.0))
        x_max = x_min + float(geometry["domain_mm"])
        mask = (x * 1e3 >= x_min - 1e-9) & (x * 1e3 <= x_max + 1e-9)
        profiles.append({
            "point_id": point["point_id"], "setup_id": setup_id,
            "rate_Hz_cm2": float(point.get("rate_hz_cm2", point.get("rate_Hz_cm2"))),
            "surface_resistivity_ohm_square": rho,
            "x_mm": x[mask] * 1e3, "voltage_V": profile[mask],
            "nominal_voltage_V": float(cfg["electrical"]["voltage_per_gap_V"]),
        })
    return profiles


def _baseline_profiles(path: Path) -> list[dict]:
    profiles: dict[tuple[str, float], list[dict]] = {}
    with path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            setup = row["setup_id"]
            if setup not in SETUPS:
                continue
            key = (setup, float(row["rate_Hz_cm2"]))
            profiles.setdefault(key, []).append(row)
    result = []
    for (setup, rate), rows in profiles.items():
        rows.sort(key=lambda row: float(row["x_mm"]))
        result.append({
            "point_id": rows[0]["point_id"], "setup_id": setup,
            "rate_Hz_cm2": rate, "surface_resistivity_ohm_square": 5.0e6,
            "x_mm": np.asarray([float(row["x_mm"]) for row in rows]),
            "voltage_V": np.asarray([float(row["HV_electrode_potential_V"]) for row in rows]),
            "nominal_voltage_V": 3000.0,
        })
    return result


def _write_profiles_csv(path: Path, profiles: list[dict]) -> None:
    fields = ["point_id", "setup_id", "rate_Hz_cm2", "surface_resistivity_ohm_square",
              "x_mm", "HV_electrode_potential_V", "nominal_field_fall_percent"]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for item in profiles:
            for x, voltage in zip(item["x_mm"], item["voltage_V"]):
                writer.writerow({
                    "point_id": item["point_id"], "setup_id": item["setup_id"],
                    "rate_Hz_cm2": item["rate_Hz_cm2"],
                    "surface_resistivity_ohm_square": item["surface_resistivity_ohm_square"],
                    "x_mm": float(x), "HV_electrode_potential_V": float(voltage),
                    "nominal_field_fall_percent": (item["nominal_voltage_V"] - float(voltage))
                    / item["nominal_voltage_V"] * 100.0,
                })


def _plot_profiles(path: Path, profiles: list[dict]) -> None:
    fig, axes = plt.subplots(3, 3, figsize=(18, 12), sharex=True, sharey=True,
                             constrained_layout=True)
    viridis = plt.get_cmap("viridis")
    cmap = LinearSegmentedColormap.from_list(
        "viridis_capped", [viridis(v) for v in np.linspace(0.04, 0.82, len(RATES))]
    )
    norm = LogNorm(vmin=min(RATES), vmax=max(RATES))
    lookup = {(p["surface_resistivity_ohm_square"], p["setup_id"], p["rate_Hz_cm2"]): p
              for p in profiles}
    for row, rho in enumerate(RESISTIVITIES):
        for col, setup in enumerate(SETUPS):
            ax = axes[row, col]
            for rate in RATES:
                item = lookup.get((rho, setup, rate))
                if item is None:
                    continue
                ax.plot(item["x_mm"], item["voltage_V"], color=cmap(norm(rate)), linewidth=2.2)
            if row == 0:
                ax.set_title(SETUPS[setup])
            if col == 0:
                ax.set_ylabel(f"{rho / 1e6:g} MOhm/sq\nHV electrode V [V]")
            if row == 2:
                ax.set_xlabel("x [mm]")
            ax.grid(alpha=0.25)
            ax.set_xlim(0.0, 2000.0)
    cb = fig.colorbar(ScalarMappable(norm=norm, cmap=cmap), ax=axes.ravel().tolist(),
                      ticks=RATES, pad=0.02)
    cb.set_label("Irradiation rate [Hz/cm²] (log scale)")
    cb.set_ticklabels([f"{r:g}" for r in RATES])
    fig.suptitle("2 m RPC · HV electrode potential profiles · paint sheet-resistance scan")
    fig.savefig(path, dpi=180)
    plt.close(fig)


def _fit_joint_law(path: Path, fit_dirs: list[Path]) -> list[dict]:
    grouped = {setup: [] for setup in SETUPS}
    for fit_dir in fit_dirs:
        amplitude_csv = fit_dir / "potential_drop_amplitude_vs_rate.csv"
        with amplitude_csv.open(newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                amp = float(row["shape_amplitude_V"])
                if amp > 1e-9:
                    grouped[row["setup_id"]].append((
                        float(row["rate_Hz_cm2"]),
                        float(row["surface_resistivity_ohm_square"]), amp,
                    ))
    fields = ["setup_id", "K_V", "rate_exponent", "resistivity_exponent",
              "log_rmse", "log_r_squared", "n_profiles"]
    fit_rows = []
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for setup, samples in grouped.items():
            if len(samples) < 4:
                continue
            data = np.asarray(samples)
            log_rate = np.log(data[:, 0])
            log_rho_ratio = np.log(data[:, 1] / 5e6)
            log_amp = np.log(data[:, 2])
            design = np.column_stack((np.ones(len(data)), log_rate, log_rho_ratio))
            beta, *_ = np.linalg.lstsq(design, log_amp, rcond=None)
            predicted = design @ beta
            residual = log_amp - predicted
            total = np.sum((log_amp - np.mean(log_amp)) ** 2)
            row = {
                "setup_id": setup, "K_V": float(np.exp(beta[0])),
                "rate_exponent": float(beta[1]), "resistivity_exponent": float(beta[2]),
                "log_rmse": float(np.sqrt(np.mean(residual ** 2))),
                "log_r_squared": float(1.0 - np.sum(residual ** 2) / total) if total else 1.0,
                "n_profiles": len(data),
            }
            writer.writerow(row)
            fit_rows.append(row)
    return fit_rows


def _write_joint_report(path: Path, fits: list[dict]) -> None:
    lines = [
        "# Exploratory joint irradiation-rate and paint-resistance fit",
        "",
        "The existing 5 MΩ/sq profiles were combined with the two new 1 and 100 MΩ/sq scans. For each paint layout, the geometry-informed shape fitter estimates a profile-drop amplitude A at every rate and sheet resistance.",
        "",
        "A first separable empirical model was fit in log space:",
        "",
        "`A(R, R□) = K · (R / (1 Hz/cm²))^p · (R□ / (5 MΩ/sq))^q`",
        "",
        "This is an exploratory amplitude law over the sampled range. It assumes the geometry-informed spatial shape used by the existing fitter; it does not prove that the normalized profile shape is independent of rate or sheet resistance. Compare per-profile shape residuals in each `fits_*` directory before using it as a predictive law.",
        "",
        "| Paint layout | K [V] | Rate exponent p | Sheet-resistance exponent q | Log RMSE | Log R² | Profiles |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for row in fits:
        lines.append(
            f"| {SETUPS[row['setup_id']]} | {row['K_V']:.5g} | "
            f"{row['rate_exponent']:.4f} | {row['resistivity_exponent']:.4f} | "
            f"{row['log_rmse']:.4f} | {row['log_r_squared']:.4f} | {row['n_profiles']} |"
        )
    lines.extend([
        "",
        "The coefficients and fit diagnostics are also available in `joint_rate_resistivity_amplitude_power_law.csv`. The individual-resistance shape and rate analyses are in the three `fits_*` subdirectories.",
    ])
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, help="completed resistivity-extension run")
    parser.add_argument("--baseline-profiles", type=Path, help="5 MΩ/□ profiles CSV from the preceding rate scan")
    args = parser.parse_args()
    repo = Path(__file__).resolve().parents[5]
    baseline_csv = args.baseline_profiles or (
        repo / "results/lip_monogap_rpc_2d_electrode_rate_scan_2m/"
        "lip_monogap_2m_seven_round_rates_seeded_20261126/analysis/electrode_comparison_2d/"
        "hv_electrode_potential_profiles.csv"
    )
    profiles = _baseline_profiles(baseline_csv) + _profiles_from_run(args.run.resolve())
    expected = len(RESISTIVITIES) * len(SETUPS) * len(RATES)
    observed = {(p["surface_resistivity_ohm_square"], p["setup_id"], p["rate_Hz_cm2"])
                for p in profiles}
    if len(observed) != expected:
        raise ValueError(f"expected {expected} unique paint/rate profiles, found {len(observed)}")
    out = args.run.resolve() / "analysis/paint_resistivity_scan"
    out.mkdir(parents=True, exist_ok=True)
    combined_csv = out / "hv_electrode_potential_profiles_all_resistivities.csv"
    _write_profiles_csv(combined_csv, profiles)
    _plot_profiles(out / "hv_electrode_potential_vs_x_3x3_resistivity_rate_scan.png", profiles)
    surface_paths = analyze_rate_resistivity_surface(
        combined_csv, out, [baseline_csv.resolve().parents[2], args.run.resolve()]
    )
    fit_dirs = []
    for rho in RESISTIVITIES:
        fit_dir = out / f"fits_{rho / 1e6:g}_Mohm_per_square"
        fit_dir.mkdir(parents=True, exist_ok=True)
        subset_csv = fit_dir / "hv_electrode_potential_profiles.csv"
        _write_profiles_csv(subset_csv, [p for p in profiles if p["surface_resistivity_ohm_square"] == rho])
        analyze_profiles(subset_csv, fit_dir)
        fit_dirs.append(fit_dir)
    joint_csv = out / "joint_rate_resistivity_amplitude_power_law.csv"
    joint_fits = _fit_joint_law(joint_csv, fit_dirs)
    _write_joint_report(out / "joint_rate_resistivity_amplitude_power_law.md", joint_fits)
    print(combined_csv)
    print(out / "hv_electrode_potential_vs_x_3x3_resistivity_rate_scan.png")
    print(joint_csv)
    for path in surface_paths:
        print(path)


if __name__ == "__main__":
    main()
