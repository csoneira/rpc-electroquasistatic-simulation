#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "software" / "src"))

from microgap_local import (
    MicrogapSpec,
    centerline_microgap_statistics,
    series_center_estimate_E_V_m,
    solve_fishing_line_microgap,
)


def main() -> None:
    p = argparse.ArgumentParser(description="Solve the local fishing-line microgap defect.")
    p.add_argument("--microgap-um", type=float, default=25.0)
    p.add_argument("--gap-um", type=float, default=250.0)
    p.add_argument("--voltage-V", type=float, default=3000.0)
    p.add_argument("--domain-mm", type=float, default=1.5)
    p.add_argument("--epsilon-spacer", type=float, default=3.2)
    p.add_argument("--mesh-um", type=float, default=2.5)
    p.add_argument("--out", type=Path, default=REPO_ROOT / "results" / "microgap_local")
    args = p.parse_args()

    spec = MicrogapSpec(
        domain_width_m=args.domain_mm * 1e-3,
        gap_m=args.gap_um * 1e-6,
        microgap_m=args.microgap_um * 1e-6,
        voltage_V=args.voltage_V,
        epsilon_r_spacer=args.epsilon_spacer,
        mesh_step_m=args.mesh_um * 1e-6,
    )
    sol = solve_fishing_line_microgap(spec)
    stats = centerline_microgap_statistics(sol, spec)
    series = series_center_estimate_E_V_m(spec)

    args.out.mkdir(parents=True, exist_ok=True)
    x = np.asarray(sol["x_m"]) * 1e3
    z = np.asarray(sol["z_m"]) * 1e3
    V = np.asarray(sol["V_V"])
    E = np.asarray(sol["E_V_m"])
    spacer = np.asarray(sol["spacer_mask"])
    E0 = spec.nominal_field_V_m
    ratio = np.ma.array(E / E0, mask=spacer)

    np.savez_compressed(
        args.out / "microgap_solution.npz",
        x_m=np.asarray(sol["x_m"]), z_m=np.asarray(sol["z_m"]), V_V=V,
        Ex_V_m=np.asarray(sol["Ex_V_m"]), Ez_V_m=np.asarray(sol["Ez_V_m"]),
        E_V_m=E, spacer_mask=spacer,
    )

    summary = {
        "gap_um": spec.gap_m * 1e6,
        "microgap_um": spec.microgap_m * 1e6,
        "line_diameter_um": spec.spacer_diameter_m * 1e6,
        "voltage_V": spec.voltage_V,
        "nominal_E_kV_cm": E0 / 1e5,
        "series_center_E_kV_cm": series / 1e5,
        "center_microgap_mean_E_kV_cm": stats["mean_E_V_m"] / 1e5,
        "center_microgap_max_E_kV_cm": stats["max_E_V_m"] / 1e5,
        "center_microgap_mean_E_over_E0": stats["mean_E_over_E0"],
    }
    pd.DataFrame([summary]).to_csv(args.out / "microgap_summary.csv", index=False)

    xc = 0.5 * spec.domain_width_m * 1e3
    radius = float(sol["spacer_radius_m"]) * 1e3
    zc = float(sol["spacer_center_z_m"]) * 1e3
    theta = np.linspace(0, 2 * np.pi, 500)

    fig, ax = plt.subplots(figsize=(10.2, 3.8))
    pcm = ax.pcolormesh(x, z, V / 1e3, shading="gouraud")
    ax.contour(x, z, V / 1e3, levels=np.linspace(0, spec.voltage_V / 1000.0, 13),
               colors="white", linewidths=0.45, alpha=0.75)
    ax.plot(xc + radius * np.cos(theta), zc + radius * np.sin(theta), linewidth=1.2)
    ax.set_xlabel("x [mm]"); ax.set_ylabel("z [mm]")
    ax.set_aspect("equal", adjustable="box")
    ax.set_title("Solved potential V(x,z) around the microgap defect")
    cb = fig.colorbar(pcm, ax=ax, pad=0.02); cb.set_label("Potential [kV]")
    fig.tight_layout(); fig.savefig(args.out / "microgap_potential_map.png", dpi=240); plt.close(fig)

    fig, ax = plt.subplots(figsize=(10.2, 3.8))
    pcm = ax.pcolormesh(x, z, ratio, shading="nearest", vmin=0.7,
                        vmax=max(3.2, float(np.percentile(ratio.compressed(), 99.9))))
    ax.plot(xc + radius * np.cos(theta), zc + radius * np.sin(theta), linewidth=1.2)
    ax.set_xlabel("x [mm]"); ax.set_ylabel("z [mm]")
    ax.set_aspect("equal", adjustable="box")
    ax.set_title("Gas field enhancement |E|/E0")
    cb = fig.colorbar(pcm, ax=ax, pad=0.02); cb.set_label("|E| / E0")
    fig.tight_layout(); fig.savefig(args.out / "microgap_reduced_field_map.png", dpi=240); plt.close(fig)

    print(pd.DataFrame([summary]).to_string(index=False))


if __name__ == "__main__":
    main()
