#!/usr/bin/env python3
from __future__ import annotations

"""Reduce true 3D Campaign 3 pre-flux-off snapshots to HV/flux curves."""

import csv
import json
from pathlib import Path
import sys

import matplotlib.pyplot as plt
import numpy as np
from mrpc_analysis.shared.store import fixed_experiment_ids_for_dimension


def main() -> None:
    root = Path(sys.argv[1]).resolve()
    region = json.loads((root / "region_manifest.json").read_text())
    rows = []
    selected_ids = fixed_experiment_ids_for_dimension(root, "3D")
    fig, ax = plt.subplots(figsize=(8, 5.5))
    for point_id, physical in region["fixed_experiment_parameters"].items():
        if point_id not in selected_ids:
            continue
        directory = root / "points" / point_id
        point = json.loads((directory / "manifest.json").read_text())
        if not point["execution"]["completed"]:
            continue
        cfg = point["point"]["cfg"]
        with np.load(directory / "snapshots.npz") as snapshots, np.load(directory / "final_state.npz") as state:
            times = np.asarray(snapshots["time_s"], dtype=float)
            potential = np.asarray(snapshots["potential_V"], dtype=float)
            x, y, z = (np.asarray(state[name], dtype=float) for name in ("x_nodes_m", "y_nodes_m", "z_nodes_m"))
            nx, ny = len(x), len(y)
            x_center = (float(cfg["world"].get("detector_origin_x_mm", 0.0)) + 0.5 * float(cfg["geometry"]["domain_mm"])) * 1e-3
            ix = int(np.argmin(abs(x - x_center)))
            iy = int(np.argmin(abs(y)))
            z0 = float(cfg["world"].get("detector_origin_z_mm", 0.0)) * 1e-3
            zlo = z0 + float(cfg["geometry"]["glass_thickness_mm"]) * 1e-3
            zhi = zlo + float(cfg["geometry"]["gap_mm"]) * 1e-3
            gap_mid = 0.5 * (zlo + zhi)
            iz = int(np.argmin(abs(z - gap_mid)))
            node = (iz * ny + iy) * nx + ix
            ilo, ihi = int(np.argmin(abs(z - zlo))), int(np.argmin(abs(z - zhi)))
            low_node, high_node = (ilo * ny + iy) * nx + ix, (ihi * ny + iy) * nx + ix
            values = potential[:, node]
            gap_field = np.abs(potential[:, high_node] - potential[:, low_node]) / (zhi - zlo)
            hv, flux = float(physical["voltage_per_gap_V"]), float(physical["rate_Hz_cm2"])
            nominal = hv / (zhi - zlo)
            ax.plot([flux], [100.0 * (float(gap_field[0]) / nominal - 1.0)], marker="o", linestyle="none",
                    label=f"{hv/1000:g} kV, {flux:g} Hz/cm²")
            rows.append({"point_id": point_id, "HV_V": hv, "flux_Hz_cm2": flux,
                         "snapshot_time_s": float(times[0]),
                         "center_gap_potential_V": float(values[0]),
                         "center_gap_field_V_m": float(gap_field[0]),
                         "center_gap_field_change_percent": 100.0 * (float(gap_field[0]) / nominal - 1.0)})
    ax.set(xlabel="Particle flux [Hz/cm²]", ylabel="Center gap-field change [%]",
           title="Campaign 3: Carboni-scale 3D field limits before flux turn-off")
    ax.grid(alpha=0.25)
    ax.legend(fontsize=7, ncol=2)
    fig.tight_layout()
    fig.savefig(root / "center_gap_field_vs_flux_3d.svg")
    plt.close(fig)
    out = root / "field_limit_summary_3d.csv"
    with out.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]) if rows else [])
        if rows:
            writer.writeheader()
            writer.writerows(rows)
    print(out)


if __name__ == "__main__":
    main()
