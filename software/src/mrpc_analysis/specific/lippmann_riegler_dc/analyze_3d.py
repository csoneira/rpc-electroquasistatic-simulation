#!/usr/bin/env python3
from __future__ import annotations

"""Reduce 3D proposal-run fixed-experiment results to center-patch stationary field curves."""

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
    region = json.loads((root / "region_manifest.json").read_text())
    reference = np.genfromtxt(
        Path(__file__).resolve().parents[5]
        / "docs/legacy/publication/reference_data/lippmann_riegler_fig3b_validation.csv",
        delimiter=",", names=True,
    )
    rows = []
    selected_ids = fixed_experiment_ids_for_dimension(root, "3D")
    for point_id, physical in region["fixed_experiment_parameters"].items():
        if point_id not in selected_ids:
            continue
        directory = root / "points" / point_id
        point = json.loads((directory / "manifest.json").read_text())
        if not point["execution"]["completed"]:
            continue
        cfg = point["point"]["cfg"]
        with np.load(directory / "final_state.npz") as state:
            x, y = np.asarray(state["x_nodes_m"]), np.asarray(state["y_nodes_m"])
        with np.load(point_analysis_directory(directory) / "derived_state.npz") as state:
            fields = np.abs(np.asarray(state["gap_effective_fields_V_m"]))
        ix = int(np.argmin(abs(x - 0.5 * float(cfg["geometry"]["domain_mm"]) * 1e-3)))
        iy = int(np.argmin(abs(y)))
        center_field = float(np.mean(fields[..., iy, ix]))
        nominal = float(physical["voltage_per_gap_V"]) / (float(physical["gap_mm"]) * 1e-3)
        rows.append({
            "point_id": point_id,
            "setup_id": physical.get("setup_id", "default"),
            "rate_Hz_cm2": float(physical["rate_Hz_cm2"]),
            "deposited_charge_model": physical["deposited_charge_model"],
            "center_field_V_m": center_field,
            "center_field_change_percent": 100.0 * (center_field / nominal - 1.0),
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
        })
    csv_path = root / "stationary_field_3d.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]) if rows else [])
        if rows:
            writer.writeheader()
            writer.writerows(rows)
    fig, ax = plt.subplots(figsize=(8, 5.5))
    for setup in sorted({row["setup_id"] for row in rows}):
        for closure in ("zero", "lippmann_riegler_qEg_lut"):
            subset = sorted((r for r in rows if r["setup_id"] == setup and r["deposited_charge_model"] == closure), key=lambda r: r["rate_Hz_cm2"])
            if subset:
                ax.plot([r["rate_Hz_cm2"] for r in subset], [r["center_field_change_percent"] for r in subset], marker="o", label=f"{setup}: {closure}")
    published = sorted(
        (r for r in rows if np.isfinite(r["published_planar_DC_percent"])),
        key=lambda r: r["rate_Hz_cm2"],
    )
    if published:
        ax.plot(
            [r["rate_Hz_cm2"] for r in published],
            [r["published_planar_DC_percent"] for r in published],
            color="black", linestyle=":", marker="s", label="Archived planar DC reconstruction",
        )
    ax.set(xlabel="Particle flux [Hz/cm²]", ylabel="Center gap-field change [%]", title="Lippmann–Riegler: 3D stationary EQS response")
    ax.grid(alpha=0.25)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(root / "stationary_field_3d.svg")
    plt.close(fig)
    print(csv_path)


if __name__ == "__main__":
    main()
