#!/usr/bin/env python3
from __future__ import annotations

"""Reduce proposal-run fixed-experiment results to stationary field curves."""

import csv
import json
from pathlib import Path
import sys

import matplotlib.pyplot as plt
import numpy as np

from mrpc_analysis.shared.derived_point import point_analysis_directory
from mrpc_analysis.shared.store import fixed_experiment_ids_for_dimension


def main() -> None:
    root = Path(sys.argv[1]).resolve()
    manifest = json.loads((root / "region_manifest.json").read_text())
    coordinates = manifest["fixed_experiment_parameters"]
    selected_ids = fixed_experiment_ids_for_dimension(root, "2D")
    reference_path = (
        Path(__file__).resolve().parents[5]
        / "docs/legacy/publication/reference_data/lippmann_riegler_fig3b_validation.csv"
    )
    reference = np.genfromtxt(reference_path, delimiter=",", names=True)
    rows = []
    for point_id, physical in coordinates.items():
        if point_id not in selected_ids:
            continue
        point_dir = root / "points" / point_id
        point_manifest = json.loads((point_dir / "manifest.json").read_text())
        if not point_manifest["execution"]["completed"]:
            continue
        with np.load(point_dir / "final_state.npz") as state:
            x = np.asarray(state["x_nodes_m"], dtype=float)
            cfg = point_manifest["point"]["cfg"]
            center_x = (
                float(cfg["world"].get("detector_origin_x_mm", 0.0))
                + 0.5 * float(cfg["geometry"]["domain_mm"])
            ) * 1e-3
            center_index = int(np.argmin(np.abs(x - center_x)))
        analysis_point = point_analysis_directory(point_dir)
        with np.load(analysis_point / "derived_state.npz") as state:
            fields = np.asarray(state["gap_effective_fields_V_m"], dtype=float)
        with np.load(analysis_point / "diagnostics.npz") as diagnostics:
            mean_field = float(np.mean(np.abs(fields[..., center_index])))
            nominal = float(point_manifest["point"]["cfg"]["electrical"]["voltage_per_gap_V"]) / (
                float(point_manifest["point"]["cfg"]["geometry"]["gap_mm"]) * 1e-3
            )
            rows.append({
                "point_id": point_id,
                "setup_id": physical.get("setup_id", "default"),
                "rate_Hz_cm2": float(physical["rate_Hz_cm2"]),
                "deposited_charge_model": physical["deposited_charge_model"],
                "mean_abs_gap_field_V_m": mean_field,
                "field_change_percent": 100.0 * (mean_field / nominal - 1.0),
                # Historical CSV column name: this is a repository DC reconstruction,
            # not the digitized published Monte Carlo mean.
            "published_planar_DC_percent": (
                    (0.0 if float(physical["rate_Hz_cm2"]) == 0.0 else float(np.interp(
                            float(physical["rate_Hz_cm2"]),
                            reference["flux_Hz_cm2"],
                            reference["DC_model_lippmann_riegler_qEg_lut_percent"],
                        )))
                    if physical.get("setup_id") == "planar"
                    and physical["deposited_charge_model"] == "lippmann_riegler_qEg_lut"
                    else float("nan")
                ),
                "stationary_residual_inf_A": float(diagnostics["final_stationary_residual_inf_A"]),
                "end_time_s": float(point_manifest["execution"]["end_time_s"]),
            })
    out_csv = root / "stationary_field.csv"
    with out_csv.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]) if rows else [])
        if rows:
            writer.writeheader()
            writer.writerows(rows)

    fig, ax = plt.subplots(figsize=(8, 5.5))
    for setup in sorted({row["setup_id"] for row in rows}):
        for closure, style in (("zero", "--"), ("lippmann_riegler_qEg_lut", "-")):
            subset = sorted(
                (row for row in rows if row["setup_id"] == setup and row["deposited_charge_model"] == closure),
                key=lambda row: row["rate_Hz_cm2"],
            )
            if subset:
                ax.plot(
                    [row["rate_Hz_cm2"] for row in subset],
                    [row["field_change_percent"] for row in subset],
                    marker="o", linestyle=style, label=f"{setup}: {closure}",
                )
    reference_rows = sorted(
        (row for row in rows if np.isfinite(row["published_planar_DC_percent"])),
        key=lambda row: row["rate_Hz_cm2"],
    )
    if reference_rows:
        ax.plot(
            [row["rate_Hz_cm2"] for row in reference_rows],
            [row["published_planar_DC_percent"] for row in reference_rows],
            color="black", linestyle=":", marker="s", label="Archived planar DC reconstruction",
        )
    ax.set(xlabel="Particle flux [Hz/cm²]", ylabel="Mean gap-field change [%]",
           title="Lippmann–Riegler: stationary EQS response and charge closure")
    ax.grid(alpha=0.25)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(root / "stationary_field.svg")
    plt.close(fig)
    print(out_csv)


if __name__ == "__main__":
    main()
