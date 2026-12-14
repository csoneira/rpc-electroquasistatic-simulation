#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
from matplotlib.patches import Circle
import numpy as np
import pandas as pd
from scipy.interpolate import RegularGridInterpolator
from scipy.sparse import lil_matrix
from scipy.sparse.linalg import cg

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "software" / "src"))

from mrpc_sim.config import load_config


def gap_bounds_mm(cfg: dict) -> list[tuple[float, float]]:
    g = cfg["geometry"]
    gap = float(g["gap_mm"])
    glass = float(g["glass_thickness_mm"])
    out = []
    z = 0.0
    for plate in range(int(g["n_gaps"]) + 1):
        z += glass
        if plate < int(g["n_gaps"]):
            out.append((z, z + gap))
            z += gap
    return out


def spacer_center_mm(cfg: dict, layout: str, gap_index: int) -> float:
    g = cfg["geometry"]
    center = 0.5 * float(g["domain_mm"])
    if layout == "aligned":
        return center + float(g["aligned_offset_mm"])
    return center + float(g["stagger_offsets_mm"][gap_index])


def harmonic(a: float, b: float) -> float:
    return 2.0 * a * b / (a + b)


def solve_patch(
    cfg: dict,
    global_eq: dict,
    layout: str,
    settings: dict,
) -> tuple[dict, dict]:
    gap_index = int(settings["gap_index"])
    patch = settings["patch"]
    g = cfg["geometry"]
    e = cfg["electrical"]

    z0, z1 = gap_bounds_mm(cfg)[gap_index]
    zmid = 0.5 * (z0 + z1)
    xc = spacer_center_mm(cfg, layout, gap_index)
    radius = 0.5 * float(cfg["temporal2d"]["fishing_line_diameter_mm"])

    x_min = xc - float(patch["halfwidth_x_mm"])
    x_max = xc + float(patch["halfwidth_x_mm"])
    z_min = zmid - float(patch["halfheight_z_mm"])
    z_max = zmid + float(patch["halfheight_z_mm"])
    dx_mm = float(patch["dx_mm"])
    dz_mm = float(patch["dz_mm"])

    x = np.arange(x_min, x_max + 0.5 * dx_mm, dx_mm)
    z = np.arange(z_min, z_max + 0.5 * dz_mm, dz_mm)
    nx, nz = len(x), len(z)
    X, Z = np.meshgrid(x, z)

    x_global = global_eq["x_nodes_m"] * 1e3
    z_global = global_eq["z_nodes_m"] * 1e3
    V_global = global_eq["V"]
    interp = RegularGridInterpolator(
        (z_global, x_global),
        V_global,
        bounds_error=True,
    )
    V_boundary_seed = interp(
        np.column_stack([Z.ravel(), X.ravel()])
    ).reshape(nz, nx)

    region = np.zeros((nz, nx), dtype=np.int8)  # glass
    epsr = np.full((nz, nx), float(e["epsilon_r_glass"]))

    in_gap = (Z >= z0) & (Z <= z1)
    region[in_gap] = 1
    epsr[in_gap] = float(e["epsilon_r_gas"])

    in_spacer = in_gap & (
        (X - xc) ** 2 + (Z - zmid) ** 2 <= radius**2
    )
    region[in_spacer] = 2
    epsr[in_spacer] = float(e["epsilon_r_spacer"])

    interior = [
        (iz, ix)
        for iz in range(1, nz - 1)
        for ix in range(1, nx - 1)
    ]
    index = {cell: k for k, cell in enumerate(interior)}
    n_unknown = len(interior)
    A = lil_matrix((n_unknown, n_unknown), dtype=float)
    b = np.zeros(n_unknown, dtype=float)

    dx_m = dx_mm * 1e-3
    dz_m = dz_mm * 1e-3
    invdx2 = 1.0 / dx_m**2
    invdz2 = 1.0 / dz_m**2

    for (iz, ix), row in index.items():
        ep = float(epsr[iz, ix])
        diagonal = 0.0
        neighbors = (
            (iz, ix + 1, invdx2),
            (iz, ix - 1, invdx2),
            (iz + 1, ix, invdz2),
            (iz - 1, ix, invdz2),
        )
        for jz, jx, metric in neighbors:
            w = harmonic(ep, float(epsr[jz, jx])) * metric
            diagonal += w
            if 1 <= jz < nz - 1 and 1 <= jx < nx - 1:
                A[row, index[(jz, jx)]] = -w
            else:
                b[row] += w * V_boundary_seed[jz, jx]
        A[row, row] = diagonal

    x0 = V_boundary_seed[1:-1, 1:-1].ravel()
    solution, info = cg(
        A.tocsr(),
        b,
        x0=x0,
        rtol=float(settings.get("cg_rtol", 1e-9)),
        atol=0.0,
        maxiter=int(settings.get("cg_maxiter", 4000)),
    )
    if info != 0:
        raise RuntimeError(
            f"Local refinement CG failed for {layout}: info={info}"
        )

    V = V_boundary_seed.copy()
    V[1:-1, 1:-1] = solution.reshape(nz - 2, nx - 2)
    dV_dz, dV_dx = np.gradient(
        V,
        z * 1e-3,
        x * 1e-3,
        edge_order=2,
    )
    Ex = -dV_dx
    Ez = -dV_dz
    Emag = np.hypot(Ex, Ez)

    dV0_dz, dV0_dx = np.gradient(
        V_boundary_seed,
        z * 1e-3,
        x * 1e-3,
        edge_order=2,
    )
    E_seed = np.hypot(-dV0_dx, -dV0_dz)

    data = {
        "x_mm": x,
        "z_mm": z,
        "V": V,
        "Ex_V_m": Ex,
        "Ez_V_m": Ez,
        "E_V_m": Emag,
        "region": region,
        "spacer_center_mm": xc,
        "spacer_radius_mm": radius,
        "gap_z0_mm": z0,
        "gap_z1_mm": z1,
    }
    gas = region == 1
    gas_refined = Emag[gas] / 1e5
    gas_seed = E_seed[gas] / 1e5
    summary = {
        "layout": layout,
        "nx": nx,
        "nz": nz,
        "unknowns": n_unknown,
        "dx_mm": dx_mm,
        "dz_mm": dz_mm,
        "gas_mean_kVcm": float(np.mean(gas_refined)),
        "gas_median_kVcm": float(np.median(gas_refined)),
        "gas_p99_kVcm": float(np.percentile(gas_refined, 99)),
        "gas_raw_max_kVcm": float(np.max(gas_refined)),
        "boundary_seed_mean_kVcm": float(np.mean(gas_seed)),
        "mean_abs_delta_kVcm": float(
            np.mean(np.abs(gas_refined - gas_seed))
        ),
        "max_abs_delta_kVcm": float(
            np.max(np.abs(gas_refined - gas_seed))
        ),
    }
    return data, summary


def draw_line(ax, data: dict) -> None:
    ax.add_patch(
        Circle(
            (
                float(data["spacer_center_mm"]),
                0.5
                * (
                    float(data["gap_z0_mm"])
                    + float(data["gap_z1_mm"])
                ),
            ),
            float(data["spacer_radius_mm"]),
            facecolor="0.35",
            edgecolor="0.1",
            linewidth=0.7,
            zorder=5,
        )
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Brute-force local electrostatic refinement of the "
            "fishing-line border using temporal-2D equilibrium "
            "potentials as Dirichlet boundary data."
        )
    )
    parser.add_argument(
        "--config",
        default=REPO_ROOT / "configs/global/defaults/default.json",
    )
    parser.add_argument(
        "--settings",
        default=REPO_ROOT
        / "configs/global/mesh_profiles/fishing_line_border_refinement.json",
    )
    parser.add_argument(
        "--results",
        default=REPO_ROOT / "results/temporal2d",
    )
    parser.add_argument(
        "--out",
        default=REPO_ROOT
        / "results/fishing_line_border_refinement",
    )
    args = parser.parse_args()

    cfg = load_config(args.config)
    with open(args.settings, "r", encoding="utf-8") as f:
        settings = json.load(f)

    if settings["case"] != "lowR_hi":
        raise ValueError(
            "The reference refinement is intentionally configured "
            "for lowR_hi."
        )
    if settings["shape"] != "fishing_line":
        raise ValueError(
            "This workflow is specifically for fishing_line."
        )

    results = Path(args.results)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    refined = {}
    rows = []
    for layout in settings["layouts"]:
        path = (
            results
            / "fishing_line"
            / settings["case"]
            / layout
            / "equilibrium_2d.npz"
        )
        if not path.exists():
            raise FileNotFoundError(
                f"Missing temporal equilibrium: {path}. "
                "Run legacy/free_scripts/run_corners_2d.py first."
            )
        with np.load(path, allow_pickle=False) as source:
            global_eq = {
                key: source[key]
                for key in source.files
            }
        data, summary = solve_patch(
            cfg,
            global_eq,
            layout,
            settings,
        )
        refined[layout] = data
        rows.append(summary)
        np.savez_compressed(
            out / f"{layout}_local_border_refinement.npz",
            **data,
        )

    pd.DataFrame(rows).to_csv(
        out / "summary_local_border_refinement.csv",
        index=False,
    )
    with open(
        out / "settings_snapshot.json",
        "w",
        encoding="utf-8",
    ) as f:
        json.dump(settings, f, indent=2)

    all_gas = np.concatenate(
        [
            d["E_V_m"][d["region"] == 1] / 1e5
            for d in refined.values()
        ]
    )
    vmin, vmax = np.percentile(all_gas, [1, 99.7])
    E0 = (
        float(cfg["electrical"]["voltage_per_gap_V"])
        / (float(cfg["geometry"]["gap_mm"]) * 1e-3)
    )
    deviations = np.concatenate(
        [
            (
                d["E_V_m"][d["region"] == 1]
                / E0
                - 1.0
            )
            * 100.0
            for d in refined.values()
        ]
    )
    percent_span = float(
        np.percentile(np.abs(deviations), 99.5)
    )

    layouts = list(settings["layouts"])
    border = settings["border_zoom"]

    fig, axes = plt.subplots(
        1,
        len(layouts),
        figsize=(5.2 * len(layouts), 4.9),
        sharey=True,
    )
    axes = np.atleast_1d(axes)
    for ax, layout in zip(axes, layouts):
        d = refined[layout]
        field = np.ma.array(
            d["E_V_m"] / 1e5,
            mask=d["region"] != 1,
        )
        pcm = ax.pcolormesh(
            d["x_mm"],
            d["z_mm"],
            field,
            shading="nearest",
            cmap="viridis",
            vmin=vmin,
            vmax=vmax,
        )
        draw_line(ax, d)
        ax.set_title(layout.capitalize())
        ax.set_xlabel("x [mm]")
        ax.set_ylabel("z [mm]")
        ax.grid(True, alpha=0.18)
        ax.set_aspect("equal", adjustable="box")
    cb = fig.colorbar(
        pcm,
        ax=axes,
        fraction=0.035,
        pad=0.02,
    )
    cb.set_label("Local |E| [kV/cm]")
    fig.suptitle(
        "Low-R + high-rate fishing-line local border refinement"
    )
    fig.savefig(
        out / "local_patch_pair.png",
        dpi=260,
        bbox_inches="tight",
        facecolor="white",
    )
    plt.close(fig)

    fig, axes = plt.subplots(
        1,
        len(layouts),
        figsize=(5.0 * len(layouts), 4.8),
        sharey=True,
    )
    axes = np.atleast_1d(axes)
    for ax, layout in zip(axes, layouts):
        d = refined[layout]
        field = np.ma.array(
            d["E_V_m"] / 1e5,
            mask=d["region"] != 1,
        )
        pcm = ax.pcolormesh(
            d["x_mm"],
            d["z_mm"],
            field,
            shading="nearest",
            cmap="viridis",
            vmin=vmin,
            vmax=vmax,
        )
        draw_line(ax, d)
        xb = float(d["spacer_center_mm"]) + float(
            d["spacer_radius_mm"]
        )
        zmid = 0.5 * (
            float(d["gap_z0_mm"])
            + float(d["gap_z1_mm"])
        )
        ax.set_xlim(
            xb - float(border["halfwidth_x_mm"]),
            xb + float(border["halfwidth_x_mm"]),
        )
        ax.set_ylim(
            zmid - float(border["halfheight_z_mm"]),
            zmid + float(border["halfheight_z_mm"]),
        )
        ax.set_title(layout.capitalize())
        ax.set_xlabel("x [mm]")
        ax.set_ylabel("z [mm]")
        ax.grid(True, alpha=0.18)
        ax.set_aspect("equal", adjustable="box")
    cb = fig.colorbar(
        pcm,
        ax=axes,
        fraction=0.04,
        pad=0.02,
    )
    cb.set_label("Local |E| [kV/cm]")
    fig.suptitle("Fishing-line border close-up")
    fig.savefig(
        out / "border_closeup_pair.png",
        dpi=280,
        bbox_inches="tight",
        facecolor="white",
    )
    plt.close(fig)

    fig, axes = plt.subplots(
        1,
        len(layouts),
        figsize=(5.0 * len(layouts), 4.8),
        sharey=True,
    )
    axes = np.atleast_1d(axes)
    norm = TwoSlopeNorm(
        vmin=-percent_span,
        vcenter=0.0,
        vmax=percent_span,
    )
    for ax, layout in zip(axes, layouts):
        d = refined[layout]
        deviation = np.ma.array(
            (d["E_V_m"] / E0 - 1.0) * 100.0,
            mask=d["region"] != 1,
        )
        pcm = ax.pcolormesh(
            d["x_mm"],
            d["z_mm"],
            deviation,
            shading="nearest",
            cmap="seismic",
            norm=norm,
        )
        draw_line(ax, d)
        xb = float(d["spacer_center_mm"]) + float(
            d["spacer_radius_mm"]
        )
        zmid = 0.5 * (
            float(d["gap_z0_mm"])
            + float(d["gap_z1_mm"])
        )
        ax.set_xlim(
            xb - float(border["halfwidth_x_mm"]),
            xb + float(border["halfwidth_x_mm"]),
        )
        ax.set_ylim(
            zmid - float(border["halfheight_z_mm"]),
            zmid + float(border["halfheight_z_mm"]),
        )
        ax.set_title(layout.capitalize())
        ax.set_xlabel("x [mm]")
        ax.set_ylabel("z [mm]")
        ax.grid(True, alpha=0.18)
        ax.set_aspect("equal", adjustable="box")
    cb = fig.colorbar(
        pcm,
        ax=axes,
        fraction=0.04,
        pad=0.02,
    )
    cb.set_label("( |E| / E0 - 1 ) × 100 [%]")
    fig.suptitle(
        "Fishing-line border deviation from nominal field"
    )
    fig.savefig(
        out / "border_closeup_pair_percent.png",
        dpi=280,
        bbox_inches="tight",
        facecolor="white",
    )
    plt.close(fig)

    print(f"Saved local border refinement to {out}")


if __name__ == "__main__":
    main()
