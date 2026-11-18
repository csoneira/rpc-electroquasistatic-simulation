#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
from matplotlib.patches import Circle, Rectangle
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "software" / "src"))

from mrpc_sim.electrostatics2d import gas_field_statistics, solve_local_gap_2d


def load_config(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _plot_field(ax, result, cfg, title, norm=None):
    x = result.x_m * 1e3
    z = result.z_m * 1e3
    E = np.ma.array(result.E_V_m / 1e5, mask=result.spacer_mask)
    pcm = ax.pcolormesh(x, z, E, shading="auto", cmap="seismic", norm=norm)
    gap = float(cfg["geometry"]["gap_mm"])
    if result.shape == "disk_edge":
        ax.add_patch(Rectangle((x.min(), 0), -x.min(), gap,
                               facecolor="0.28", edgecolor="0.10", linewidth=0.8))
    else:
        d = float(cfg["electrostatics2d"]["fishing_line_diameter_mm"])
        ax.add_patch(Circle((0, gap / 2), d / 2,
                            facecolor="0.28", edgecolor="0.10", linewidth=0.8))
    ax.set_aspect("equal", adjustable="box")
    ax.grid(True, alpha=0.20)
    ax.set_xlabel("x [mm]")
    ax.set_ylabel("z [mm]")
    ax.set_title(title)
    return pcm


def _save_npz(result, path):
    np.savez_compressed(
        path,
        x_m=result.x_m,
        z_m=result.z_m,
        epsilon_r=result.epsilon_r,
        spacer_mask=result.spacer_mask,
        V=result.V,
        Ex_V_m=result.Ex_V_m,
        Ez_V_m=result.Ez_V_m,
        E_V_m=result.E_V_m,
        nominal_E_V_m=result.nominal_E_V_m,
        shape=result.shape,
    )


def main():
    p = argparse.ArgumentParser(
        description="True 2D local electrostatic comparison of disk edge and fishing line"
    )
    p.add_argument("--config", default=REPO_ROOT / "configs/global/defaults/default.json")
    p.add_argument("--out", default=REPO_ROOT / "results/electrostatics2d")
    args = p.parse_args()

    cfg = load_config(args.config)
    g = cfg["geometry"]
    e = cfg["electrical"]
    c2 = cfg["electrostatics2d"]
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    common = dict(
        gap_mm=float(g["gap_mm"]),
        voltage_V=float(e["voltage_per_gap_V"]),
        epsilon_r_gas=float(e["epsilon_r_gas"]),
        epsilon_r_spacer=float(e["epsilon_r_spacer"]),
        dx_mm=float(c2["dx_mm"]),
        dz_mm=float(c2["dz_mm"]),
    )
    disk = solve_local_gap_2d(
        shape="disk_edge",
        x_halfwidth_mm=float(c2["disk_edge_halfwidth_mm"]),
        **common,
    )
    line = solve_local_gap_2d(
        shape="fishing_line",
        x_halfwidth_mm=float(c2["fishing_line_halfwidth_mm"]),
        fishing_line_diameter_mm=float(c2["fishing_line_diameter_mm"]),
        **common,
    )

    _save_npz(disk, out / "disk_edge_2d_solution.npz")
    _save_npz(line, out / "fishing_line_2d_solution.npz")

    stats = {
        "disk_edge": gas_field_statistics(disk),
        "fishing_line": gas_field_statistics(line),
    }
    with open(out / "field_statistics.json", "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2)

    E0 = disk.nominal_E_V_m / 1e5
    line_gas = line.E_V_m[~line.spacer_mask] / 1e5
    robust_min = float(np.percentile(line_gas, 1.0))
    robust_max = float(np.percentile(line_gas, 99.0))
    norm = TwoSlopeNorm(vmin=robust_min, vcenter=E0, vmax=robust_max)

    fig, axes = plt.subplots(2, 1, figsize=(9.5, 5.9), constrained_layout=True)
    pcm = _plot_field(axes[0], disk, cfg, "Disk spacer — one edge", norm=norm)
    _plot_field(axes[1], line, cfg, "Fishing line — full circular cross-section", norm=norm)
    cb = fig.colorbar(pcm, ax=axes, fraction=0.028, pad=0.02)
    cb.set_label("Local |E| [kV/cm]")
    fig.suptitle("True 2D electrostatic gap field — shared linear color scale")
    fig.savefig(out / "disk_edge_vs_fishing_line_2d_shared_scale.png",
                dpi=260, facecolor="white")
    plt.close(fig)

    for result, stem, title in [
        (disk, "disk_edge", "Disk spacer — one edge"),
        (line, "fishing_line", "Fishing line — full circular cross-section"),
    ]:
        gas = result.E_V_m[~result.spacer_mask] / 1e5
        if result.shape == "fishing_line":
            vmin = float(np.percentile(gas, 1.0))
            vmax = float(np.percentile(gas, 99.0))
        else:
            vmin, vmax = float(gas.min()), float(gas.max())
        if np.isclose(vmin, vmax, rtol=0, atol=1e-8):
            pad = max(1e-3, 1e-5 * E0)
            vmin, vmax = E0 - pad, E0 + pad

        fig, ax = plt.subplots(figsize=(9.0, 3.1), constrained_layout=True)
        pcm = _plot_field(ax, result, cfg, title)
        pcm.set_clim(vmin, vmax)
        cb = fig.colorbar(pcm, ax=ax, fraction=0.040, pad=0.02)
        cb.set_label("Local |E| [kV/cm]")
        fig.savefig(out / f"{stem}_2d_field_detail.png",
                    dpi=280, facecolor="white")
        plt.close(fig)

    fig, ax = plt.subplots(figsize=(9.0, 3.2), constrained_layout=True)
    pcm = _plot_field(ax, line, cfg, "Fishing line — |E|, equipotentials and field vectors")
    x_mm = line.x_m * 1e3
    z_mm = line.z_m * 1e3
    ax.contour(x_mm, z_mm, line.V, levels=16, colors="k",
               linewidths=0.45, alpha=0.55)
    sx = max(1, len(x_mm) // 40)
    sz = max(1, len(z_mm) // 14)
    X, Z = np.meshgrid(x_mm, z_mm)
    Ex = np.ma.array(line.Ex_V_m, mask=line.spacer_mask)
    Ez = np.ma.array(line.Ez_V_m, mask=line.spacer_mask)
    ax.quiver(
        X[::sz, ::sx], Z[::sz, ::sx],
        Ex[::sz, ::sx], Ez[::sz, ::sx],
        color="k", alpha=0.65, pivot="mid",
        angles="xy", scale_units="xy", scale=None, width=0.0023,
    )
    cb = fig.colorbar(pcm, ax=ax, fraction=0.040, pad=0.02)
    cb.set_label("Local |E| [kV/cm]")
    fig.savefig(out / "fishing_line_2d_field_vectors_equipotentials.png",
                dpi=280, facecolor="white")
    plt.close(fig)

    convergence = []
    for dx_mm, dz_mm in [
        (0.02, 0.01),
        (0.01, 0.005),
        (0.005, 0.0025),
        (0.0025, 0.00125),
    ]:
        r = solve_local_gap_2d(
            shape="fishing_line",
            x_halfwidth_mm=float(c2["fishing_line_halfwidth_mm"]),
            fishing_line_diameter_mm=float(c2["fishing_line_diameter_mm"]),
            gap_mm=float(g["gap_mm"]),
            voltage_V=float(e["voltage_per_gap_V"]),
            epsilon_r_gas=float(e["epsilon_r_gas"]),
            epsilon_r_spacer=float(e["epsilon_r_spacer"]),
            dx_mm=dx_mm,
            dz_mm=dz_mm,
        )
        gas = r.E_V_m[~r.spacer_mask] / 1e5
        convergence.append({
            "dx_mm": dx_mm,
            "dz_mm": dz_mm,
            "p95_kV_cm": float(np.percentile(gas, 95.0)),
            "p99_kV_cm": float(np.percentile(gas, 99.0)),
            "raw_max_kV_cm": float(np.max(gas)),
        })

    with open(out / "fishing_line_mesh_convergence.json", "w", encoding="utf-8") as f:
        json.dump(convergence, f, indent=2)

    fig, ax = plt.subplots(figsize=(7.2, 4.5), constrained_layout=True)
    h = np.array([row["dx_mm"] for row in convergence])
    ax.plot(h, [row["p95_kV_cm"] for row in convergence], "o--", label="95th percentile")
    ax.plot(h, [row["p99_kV_cm"] for row in convergence], "s--", label="99th percentile")
    ax.plot(h, [row["raw_max_kV_cm"] for row in convergence], "^--", label="Raw maximum")
    ax.invert_xaxis()
    ax.grid(True, alpha=0.28)
    ax.set_xlabel("x mesh spacing [mm] (finer to the right)")
    ax.set_ylabel("Gas |E| [kV/cm]")
    ax.set_title("Fishing-line contact: mesh sensitivity of high-field tail")
    ax.legend()
    fig.savefig(out / "fishing_line_2d_mesh_convergence.png",
                dpi=240, facecolor="white")
    plt.close(fig)

    print(json.dumps(stats, indent=2))
    print(f"Saved true-2D outputs to {out}")


if __name__ == "__main__":
    main()
