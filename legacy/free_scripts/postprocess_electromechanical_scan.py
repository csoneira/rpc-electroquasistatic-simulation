#!/usr/bin/env python3
from __future__ import annotations

"""Post-process and aggregate a spacer-distance electromechanical scan."""

import argparse
import csv
import json
from pathlib import Path
import subprocess
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


REPO_ROOT = Path(__file__).resolve().parents[2]
POINT_POSTPROCESSOR = Path(__file__).resolve().with_name("postprocess_electromechanics.py")


def _arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Run mechanics on every completed spacer-distance point and plot "
            "maximum deflection versus support separation."
        )
    )
    parser.add_argument(
        "--scan-root",
        type=Path,
        default=Path("results/scans/electromechanical_250um_distance_scan"),
        help="Completed scan directory.",
    )
    return parser.parse_args()


def _load_json(path: Path) -> dict:
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def _process_points(scan_root: Path) -> list[dict[str, float | str]]:
    points_root = scan_root / "data" / "points"
    point_dirs = sorted(path for path in points_root.glob("p????") if path.is_dir())
    if not point_dirs:
        raise FileNotFoundError(f"No completed scan points found under {points_root}")
    rows = []
    for index, point_dir in enumerate(point_dirs, start=1):
        equilibrium = point_dir / "equilibrium_2d.npz"
        if not equilibrium.is_file():
            raise FileNotFoundError(f"Missing completed equilibrium result: {equilibrium}")
        subprocess.run(
            [
                sys.executable,
                str(POINT_POSTPROCESSOR),
                "--point-dir",
                str(point_dir),
            ],
            check=True,
        )
        spec = _load_json(point_dir / "point_spec.json")
        summary = _load_json(
            point_dir / "electromechanics" / "electromechanical_summary.json"
        )
        parameters = spec["parameters"]
        row: dict[str, float | str] = {
            "point_id": point_dir.name,
            "spacer_distance_mm": float(parameters["spacer_distance_mm"]),
            "gap_mm": float(parameters["gap_mm"]),
            "glass_thickness_mm": float(parameters["glass_thickness_mm"]),
            "voltage_per_gap_V": float(parameters["voltage_per_gap_V"]),
        }
        for surface in ("lower", "upper"):
            values = summary["surfaces"][surface]
            eb = float(values["max_abs_euler_bernoulli_deflection_m"])
            timo = float(values["max_abs_timoshenko_deflection_m"])
            gap_m = float(parameters["gap_mm"]) * 1e-3
            row[f"{surface}_euler_bernoulli_max_abs_w_m"] = eb
            row[f"{surface}_timoshenko_max_abs_w_m"] = timo
            row[f"{surface}_euler_bernoulli_max_abs_w_over_gap"] = eb / gap_m
            row[f"{surface}_timoshenko_max_abs_w_over_gap"] = timo / gap_m
        rows.append(row)
        print(
            f"Aggregated {index}/{len(point_dirs)}: {point_dir.name}, "
            f"distance={row['spacer_distance_mm']:g} mm"
        )
    return sorted(rows, key=lambda row: float(row["spacer_distance_mm"]))


def _write_csv(path: Path, rows: list[dict[str, float | str]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def _plot(path: Path, rows: list[dict[str, float | str]]) -> None:
    distance = np.asarray([row["spacer_distance_mm"] for row in rows], dtype=float)
    gap_m = float(rows[0]["gap_mm"]) * 1e-3
    figure, axes = plt.subplots(
        1, 2, figsize=(13.5, 6.4), sharex=True, sharey=True, constrained_layout=True
    )
    for axis, surface, title in (
        (axes[0], "lower", "Lower glass"),
        (axes[1], "upper", "Upper glass"),
    ):
        for formulation, label, color, marker, linestyle in (
            ("euler_bernoulli", "Euler–Bernoulli", "tab:blue", "o", "-"),
            ("timoshenko", "Timoshenko", "tab:orange", "s", "--"),
        ):
            column = f"{surface}_{formulation}_max_abs_w_m"
            values_um = np.asarray([row[column] for row in rows], dtype=float) * 1e6
            axis.plot(
                distance,
                values_um,
                marker=marker,
                linestyle=linestyle,
                color=color,
                linewidth=1.7,
                markersize=5,
                label=label,
            )
        axis.set_yscale("log")
        axis.set_xlabel("Distance between fishing-line supports [mm]")
        axis.set_title(title)
        axis.grid(True, which="both", alpha=0.3)
        axis.legend(fontsize=8)
    axes[0].set_ylabel(r"Maximum absolute deflection $\max |w(x)|$ [$\mu$m]")
    figure.suptitle(
        "250 µm glass and 250 µm gas gap — support-distance dependence\n"
        "One-way gas-side Maxwell load; 100 kV/cm nominal field"
    )

    def deflection_um_to_gap_ratio(value_um):
        return np.asarray(value_um) * 1e-6 / gap_m

    def gap_ratio_to_deflection_um(ratio):
        return np.asarray(ratio) * gap_m * 1e6

    relative_axis = axes[1].secondary_yaxis(
        "right",
        functions=(deflection_um_to_gap_ratio, gap_ratio_to_deflection_um),
    )
    relative_axis.set_ylabel(r"Relative deflection $\max |w(x)|/d_{gap}$")
    figure.savefig(path, dpi=230, facecolor="white")
    plt.close(figure)


def main() -> None:
    args = _arguments()
    scan_root = args.scan_root.resolve()
    data = scan_root / "data"
    figures = scan_root / "figures"
    data.mkdir(parents=True, exist_ok=True)
    figures.mkdir(parents=True, exist_ok=True)
    rows = _process_points(scan_root)
    csv_path = data / "electromechanical_deflection_vs_spacer_distance.csv"
    figure_path = figures / "max_deflection_vs_spacer_distance.png"
    _write_csv(csv_path, rows)
    _plot(figure_path, rows)
    print(f"Saved aggregate table: {csv_path}")
    print(f"Saved aggregate figure: {figure_path}")


if __name__ == "__main__":
    main()
