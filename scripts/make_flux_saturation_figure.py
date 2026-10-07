#!/usr/bin/env python3
from __future__ import annotations

"""Plot far-from-spacer midgap equilibrium field versus incident flux."""

import argparse
import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def _arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Measure the equilibrium local field at the gas-gap midplane, far "
            "from spacers, for every point in a completed flux scan."
        )
    )
    parser.add_argument(
        "--scan-root",
        type=Path,
        default=Path("results/scans/timing_rpc_flux_saturation"),
    )
    return parser.parse_args()


def _load_json(path: Path) -> dict:
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def _measure_point(point_dir: Path, analysis: dict) -> dict[str, float | str]:
    spec = _load_json(point_dir / "point_spec.json")
    cfg = _load_json(point_dir / "resolved_config.json")
    parameters = spec["parameters"]
    with np.load(point_dir / "equilibrium_2d.npz", allow_pickle=False) as source:
        data = {key: source[key] for key in source.files}

    geometry = cfg["geometry"]
    gap_index = int(geometry["n_gaps"]) // 2
    gap_mm = float(geometry["gap_mm"])
    glass_mm = float(geometry["glass_thickness_mm"])
    gap_lower_mm = glass_mm + gap_index * (glass_mm + gap_mm)
    target_z_mm = gap_lower_mm + 0.5 * gap_mm
    z_mm = data["z_elem_m"] * 1e3
    row = int(np.argmin(np.abs(z_mm - target_z_mm)))

    target_x_mm = float(analysis["midgap_measurement_x_mm"])
    halfwidth_mm = float(analysis["midgap_measurement_halfwidth_mm"])
    x_mm = data["x_elem_m"] * 1e3
    selected = (
        (np.abs(x_mm - target_x_mm) <= halfwidth_mm)
        & (data["region_elem"][row] == 1)
        & (data["gap_index_elem"][row] == gap_index)
    )
    if not np.any(selected):
        raise ValueError(f"No gas elements selected for midgap measurement in {point_dir}")
    values_kvcm = data["E_elem_V_m"][row, selected] / 1e5
    nominal_kvcm = (
        float(parameters["voltage_per_gap_V"])
        / float(parameters["gap_mm"])
        / 100.0
    )
    return {
        "point_id": point_dir.name,
        "incident_flux_Hz_cm2": float(parameters["rate_Hz_cm2"]),
        "nominal_E_kVcm": nominal_kvcm,
        "measurement_x_mm": target_x_mm,
        "measurement_halfwidth_mm": halfwidth_mm,
        "measurement_z_mm": float(z_mm[row]),
        "selected_cells": int(np.count_nonzero(selected)),
        "midgap_far_E_mean_kVcm": float(np.mean(values_kvcm)),
        "midgap_far_E_median_kVcm": float(np.median(values_kvcm)),
        "midgap_far_E_p05_kVcm": float(np.percentile(values_kvcm, 5)),
        "midgap_far_E_p95_kVcm": float(np.percentile(values_kvcm, 95)),
    }


def _write_csv(path: Path, rows: list[dict[str, float | str]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def _plot(path: Path, rows: list[dict[str, float | str]]) -> dict[str, float | bool]:
    flux = np.asarray([row["incident_flux_Hz_cm2"] for row in rows], dtype=float)
    median = np.asarray([row["midgap_far_E_median_kVcm"] for row in rows])
    p05 = np.asarray([row["midgap_far_E_p05_kVcm"] for row in rows])
    p95 = np.asarray([row["midgap_far_E_p95_kVcm"] for row in rows])
    nominal = float(rows[0]["nominal_E_kVcm"])
    decade_start = flux[-1] / 10.0
    start_index = int(np.argmin(np.abs(np.log(flux) - np.log(decade_start))))
    final_decade_change_pct = 100.0 * (
        median[-1] - median[start_index]
    ) / median[start_index]
    final_log_slope = float(
        np.polyfit(np.log10(flux[-4:]), median[-4:] / nominal, 1)[0]
    )
    plateau_by_one_percent = bool(abs(final_decade_change_pct) < 1.0)

    figure, axis = plt.subplots(figsize=(9.4, 6.4), constrained_layout=True)
    axis.fill_between(
        flux,
        p05,
        p95,
        color="tab:blue",
        alpha=0.20,
        label="Spatial P05–P95 in measurement window",
    )
    axis.plot(
        flux,
        median,
        "o-",
        color="tab:blue",
        linewidth=1.8,
        markersize=5,
        label="Median local |E| at gap midplane",
    )
    axis.axhline(
        nominal,
        color="black",
        linestyle="--",
        linewidth=1.0,
        label=f"Nominal field ({nominal:g} kV/cm)",
    )
    axis.set_xscale("log")
    axis.set_xlabel(r"Incident flux $\Phi$ [Hz/cm$^2$]")
    axis.set_ylabel("Equilibrium local |E| [kV/cm]")
    axis.set_title(
        "Timing-RPC local field versus flux\n"
        "250 µm gap/glass, gap midplane at x = 10 ± 0.5 mm"
    )
    axis.grid(True, which="both", alpha=0.3)
    axis.legend(loc="best")
    conclusion = "plateau criterion met" if plateau_by_one_percent else "still evolving"
    axis.text(
        0.03,
        0.05,
        f"Final-decade change: {final_decade_change_pct:+.2f}% ({conclusion})",
        transform=axis.transAxes,
        bbox={"facecolor": "white", "edgecolor": "0.6", "alpha": 0.9},
    )

    def field_to_ratio(field_kvcm):
        return np.asarray(field_kvcm) / nominal

    def ratio_to_field(ratio):
        return np.asarray(ratio) * nominal

    relative = axis.secondary_yaxis(
        "right", functions=(field_to_ratio, ratio_to_field)
    )
    relative.set_ylabel(r"Local field ratio $|E|/E_0$")
    figure.savefig(path, dpi=230, facecolor="white")
    plt.close(figure)
    return {
        "final_decade_change_pct": float(final_decade_change_pct),
        "final_four_point_slope_d_EoverE0_per_decade": final_log_slope,
        "plateau_by_abs_final_decade_change_below_1pct": plateau_by_one_percent,
        "highest_flux_Hz_cm2": float(flux[-1]),
        "highest_flux_median_E_kVcm": float(median[-1]),
        "highest_flux_E_over_E0": float(median[-1] / nominal),
    }


def main() -> None:
    args = _arguments()
    scan_root = args.scan_root.resolve()
    snapshot = _load_json(scan_root / "data" / "scan_definition_snapshot.json")
    analysis = snapshot["analysis"]
    point_dirs = sorted((scan_root / "data" / "points").glob("p????"))
    if not point_dirs:
        raise FileNotFoundError(f"No scan points found under {scan_root}")
    rows = sorted(
        (_measure_point(path, analysis) for path in point_dirs),
        key=lambda row: float(row["incident_flux_Hz_cm2"]),
    )
    table_path = scan_root / "data" / "midgap_far_field_vs_flux.csv"
    figure_path = scan_root / "figures" / "midgap_far_field_vs_flux.png"
    summary_path = scan_root / "data" / "midgap_far_field_saturation_summary.json"
    _write_csv(table_path, rows)
    conclusion = _plot(figure_path, rows)
    with summary_path.open("w", encoding="utf-8") as handle:
        json.dump(conclusion, handle, indent=2)
        handle.write("\n")
    print(f"Saved local-field flux table: {table_path}")
    print(f"Saved local-field flux figure: {figure_path}")
    print(json.dumps(conclusion, indent=2))


if __name__ == "__main__":
    main()
