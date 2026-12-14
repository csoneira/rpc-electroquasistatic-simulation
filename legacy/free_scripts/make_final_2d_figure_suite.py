#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path
import sys

import matplotlib.pyplot as plt
from matplotlib.colors import Normalize, TwoSlopeNorm
from matplotlib.patches import Circle, Rectangle
import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "software" / "src"))

from mrpc_sim.config import load_config


CASE_LABELS = {
    "lowR_cos": "Low-R + cosmic",
    "lowR_hi": "Low-R + 10 kHz/cm²",
    "highR_cos": "Float glass + cosmic",
    "highR_hi": "Float glass + 10 kHz/cm²",
}


def gap_bounds(cfg):
    g = cfg["geometry"]
    out = []
    z = 0.0
    for plate in range(int(g["n_gaps"]) + 1):
        z += float(g["glass_thickness_mm"])
        if plate < int(g["n_gaps"]):
            out.append((z, z + float(g["gap_mm"])))
            z += float(g["gap_mm"])
    return out


def centers(cfg, layout):
    g = cfg["geometry"]
    center = 0.5 * float(g["domain_mm"])
    if layout == "aligned":
        offsets = np.full(
            int(g["n_gaps"]),
            float(g["aligned_offset_mm"]),
        )
    else:
        offsets = np.asarray(
            g["stagger_offsets_mm"],
            dtype=float,
        )
    return center + offsets


def load_npz(path):
    with np.load(path, allow_pickle=False) as data:
        return {k: data[k] for k in data.files}


def draw_spacers(ax, cfg, shape, layout, middle_only=False):
    g = cfg["geometry"]
    bounds = gap_bounds(cfg)
    cs = centers(cfg, layout)
    gaps = [1] if middle_only else range(int(g["n_gaps"]))
    for gap in gaps:
        z0, z1 = bounds[gap]
        if shape == "disk":
            width = float(g["spacer_width_mm"])
            ax.add_patch(
                Rectangle(
                    (cs[gap] - width / 2, z0),
                    width,
                    z1 - z0,
                    facecolor="0.32",
                    edgecolor="0.1",
                    linewidth=0.6,
                    zorder=5,
                )
            )
        else:
            diameter = float(
                cfg["temporal2d"]["fishing_line_diameter_mm"]
            )
            ax.add_patch(
                Circle(
                    (cs[gap], 0.5 * (z0 + z1)),
                    diameter / 2,
                    facecolor="0.32",
                    edgecolor="0.1",
                    linewidth=0.6,
                    zorder=5,
                )
            )


def local_xlim(cfg, shape, layout):
    xc = centers(cfg, layout)[1]
    if shape == "disk":
        edge = xc + 0.5 * float(
            cfg["geometry"]["spacer_width_mm"]
        )
        return edge - 0.55, edge + 0.95
    radius = 0.5 * float(
        cfg["temporal2d"]["fishing_line_diameter_mm"]
    )
    return (
        xc - radius - 0.35,
        xc + radius + 0.35,
    )


def interface_rows(cfg, z_nodes_m):
    rows = []
    z = 0.0
    g = cfg["geometry"]
    for _ in range(int(g["n_gaps"])):
        z += float(g["glass_thickness_mm"]) * 1e-3
        lo = int(np.argmin(np.abs(z_nodes_m - z)))
        z += float(g["gap_mm"]) * 1e-3
        hi = int(np.argmin(np.abs(z_nodes_m - z)))
        rows.append((lo, hi))
    return rows


def selected_times(times):
    targets = [0.0, 0.1, 1.0, 10.0, 100.0, 300.0, float(times[-1])]
    out = []
    for target in targets:
        value = float(times[np.argmin(np.abs(times - target))])
        if value not in out:
            out.append(value)
    return out


def main():
    p = argparse.ArgumentParser(
        description="Generate the publication-oriented temporal-2D figure suite."
    )
    p.add_argument("--config", default=REPO_ROOT / "configs/global/defaults/default.json")
    p.add_argument("--results", default=REPO_ROOT / "results/temporal2d")
    p.add_argument(
        "--out",
        default=REPO_ROOT / "results/temporal2d/final_figures",
    )
    args = p.parse_args()

    cfg = load_config(args.config)
    results = Path(args.results)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    summary = pd.read_csv(results / "summary_2d.csv")
    bounds = gap_bounds(cfg)
    z0, z1 = bounds[1]
    E0 = (
        float(cfg["electrical"]["voltage_per_gap_V"])
        / (float(cfg["geometry"]["gap_mm"]) * 1e-3)
        / 1e5
    )

    written = []
    for shape in summary["shape"].unique():
        for case in summary["case"].unique():
            data = {}
            for layout in ("staggered", "aligned"):
                data[layout] = load_npz(
                    results
                    / shape
                    / case
                    / layout
                    / "equilibrium_2d.npz"
                )

            gas_values = np.concatenate(
                [
                    d["E_elem_V_m"][d["region_elem"] == 1] / 1e5
                    for d in data.values()
                ]
            )
            vmin, vmax = np.percentile(gas_values, [1, 99])

            # Full-stack local |E|.
            fig, axes = plt.subplots(
                1, 2, figsize=(13.2, 4.4), sharey=True
            )
            for ax, layout in zip(axes, ("staggered", "aligned")):
                d = data[layout]
                field = np.ma.array(
                    d["E_elem_V_m"] / 1e5,
                    mask=d["region_elem"] != 1,
                )
                pcm = ax.pcolormesh(
                    d["x_elem_m"] * 1e3,
                    d["z_elem_m"] * 1e3,
                    field,
                    shading="nearest",
                    cmap="viridis",
                    vmin=vmin,
                    vmax=vmax,
                )
                draw_spacers(ax, cfg, shape, layout)
                ax.grid(True, alpha=0.2)
                ax.set_xlabel("x [mm]")
                ax.set_ylabel("z [mm]")
                ax.set_title(layout.capitalize())
            cb = fig.colorbar(pcm, ax=axes, fraction=0.028, pad=0.02)
            cb.set_label("Local |E| [kV/cm]")
            fig.suptitle(
                f"{CASE_LABELS[case]} — {shape.replace('_', ' ')} — full-stack local field"
            )
            path = out / f"{shape}_{case}_fullstack_local_field.png"
            fig.savefig(path, dpi=240, bbox_inches="tight", facecolor="white")
            plt.close(fig)
            written.append(path)

            # Middle-gap |E|, Ex, Ez.
            all_ex = np.concatenate(
                [
                    d["Ex_elem_V_m"][d["region_elem"] == 1] / 1e5
                    for d in data.values()
                ]
            )
            all_ez = np.concatenate(
                [
                    d["Ez_elem_V_m"][d["region_elem"] == 1] / 1e5
                    for d in data.values()
                ]
            )
            ex_span = max(
                abs(np.percentile(all_ex, 1)),
                abs(np.percentile(all_ex, 99)),
                1e-9,
            )
            ez_span = max(
                abs(np.percentile(all_ez, 1)),
                abs(np.percentile(all_ez, 99)),
                1e-9,
            )
            norms = (
                Normalize(vmin=vmin, vmax=vmax),
                TwoSlopeNorm(vmin=-ex_span, vcenter=0.0, vmax=ex_span),
                TwoSlopeNorm(vmin=-ez_span, vcenter=0.0, vmax=ez_span),
            )
            fields = ("E_elem_V_m", "Ex_elem_V_m", "Ez_elem_V_m")
            labels = ("|E| [kV/cm]", "Ex [kV/cm]", "Ez [kV/cm]")
            cmaps = ("viridis", "coolwarm", "coolwarm")

            fig, axes = plt.subplots(
                3, 2, figsize=(11.6, 12.2), sharey="row"
            )
            for col, layout in enumerate(("staggered", "aligned")):
                d = data[layout]
                for row, (field_name, label, cmap, norm) in enumerate(
                    zip(fields, labels, cmaps, norms)
                ):
                    ax = axes[row, col]
                    field = np.ma.array(
                        d[field_name] / 1e5,
                        mask=d["region_elem"] != 1,
                    )
                    pcm = ax.pcolormesh(
                        d["x_elem_m"] * 1e3,
                        d["z_elem_m"] * 1e3,
                        field,
                        shading="nearest",
                        cmap=cmap,
                        norm=norm,
                    )
                    draw_spacers(
                        ax, cfg, shape, layout, middle_only=True
                    )
                    ax.set_xlim(*local_xlim(cfg, shape, layout))
                    ax.set_ylim(z0 - 0.03, z1 + 0.03)
                    ax.set_aspect("equal", adjustable="box")
                    ax.grid(True, alpha=0.18)
                    ax.set_xlabel("x [mm]")
                    ax.set_ylabel("z [mm]")
                    if row == 0:
                        ax.set_title(layout.capitalize())
                    if col == 1:
                        cb = fig.colorbar(
                            pcm,
                            ax=axes[row, :],
                            fraction=0.022,
                            pad=0.02,
                        )
                        cb.set_label(label)
            fig.suptitle(
                f"{CASE_LABELS[case]} — {shape.replace('_', ' ')} — middle-gap components"
            )
            path = out / f"{shape}_{case}_middlegap_components.png"
            fig.savefig(path, dpi=250, bbox_inches="tight", facecolor="white")
            plt.close(fig)
            written.append(path)

            # Vector/equipotential figure.
            fig, axes = plt.subplots(
                1, 2, figsize=(11.2, 4.8), sharey=True
            )
            for ax, layout in zip(axes, ("staggered", "aligned")):
                d = data[layout]
                gas = d["region_elem"] == 1
                field = np.ma.array(
                    d["E_elem_V_m"] / 1e5,
                    mask=~gas,
                )
                pcm = ax.pcolormesh(
                    d["x_elem_m"] * 1e3,
                    d["z_elem_m"] * 1e3,
                    field,
                    shading="nearest",
                    cmap="viridis",
                    vmin=vmin,
                    vmax=vmax,
                )
                ax.contour(
                    d["x_nodes_m"] * 1e3,
                    d["z_nodes_m"] * 1e3,
                    d["V"],
                    levels=12,
                    colors="white",
                    linewidths=0.55,
                    alpha=0.8,
                )
                x = d["x_elem_m"] * 1e3
                z = d["z_elem_m"] * 1e3
                X, Z = np.meshgrid(x, z)
                step_x = max(1, len(x) // 32)
                step_z = max(1, len(z) // 20)
                sl = (slice(None, None, step_z), slice(None, None, step_x))
                mask = gas[sl]
                ax.quiver(
                    X[sl][mask],
                    Z[sl][mask],
                    (d["Ex_elem_V_m"] / 1e5)[sl][mask],
                    (d["Ez_elem_V_m"] / 1e5)[sl][mask],
                    color="black",
                    alpha=0.65,
                    pivot="mid",
                    angles="xy",
                    scale_units="xy",
                    scale=None,
                    width=0.0022,
                )
                draw_spacers(
                    ax, cfg, shape, layout, middle_only=True
                )
                ax.set_xlim(*local_xlim(cfg, shape, layout))
                ax.set_ylim(z0 - 0.03, z1 + 0.03)
                ax.set_aspect("equal", adjustable="box")
                ax.grid(True, alpha=0.18)
                ax.set_xlabel("x [mm]")
                ax.set_ylabel("z [mm]")
                ax.set_title(layout.capitalize())
            cb = fig.colorbar(pcm, ax=axes, fraction=0.032, pad=0.025)
            cb.set_label("Local |E| [kV/cm]")
            fig.suptitle(
                f"{CASE_LABELS[case]} — {shape.replace('_', ' ')} — vectors and equipotentials"
            )
            path = out / f"{shape}_{case}_vectors_equipotentials.png"
            fig.savefig(path, dpi=250, bbox_inches="tight", facecolor="white")
            plt.close(fig)
            written.append(path)

            # Temporal history.
            fig, ax = plt.subplots(figsize=(8.4, 4.8))
            for layout in ("staggered", "aligned"):
                h = pd.read_csv(
                    results
                    / shape
                    / case
                    / layout
                    / "time_history_2d.csv"
                )
                active = h["time_s"] > 0
                ax.plot(
                    h.loc[active, "time_s"],
                    h.loc[active, "mean_effective_gap_E_kVcm"],
                    "o-",
                    markersize=2.5,
                    label=f"{layout.capitalize()} mean",
                )
                ax.plot(
                    h.loc[active, "time_s"],
                    h.loc[active, "median_effective_gap_E_kVcm"],
                    "--",
                    linewidth=1.2,
                    label=f"{layout.capitalize()} median",
                )
            ax.axhline(E0, color="0.25", linestyle=":", label="Nominal")
            ax.set_xscale("log")
            ax.grid(True, alpha=0.28)
            ax.set_xlabel("time [s]")
            ax.set_ylabel("Effective gap |E| [kV/cm]")
            ax.legend(fontsize=8, ncol=2)
            ax.set_title(
                f"{CASE_LABELS[case]} — {shape.replace('_', ' ')} — temporal evolution"
            )
            path = out / f"{shape}_{case}_time_history.png"
            fig.savefig(path, dpi=230, bbox_inches="tight", facecolor="white")
            plt.close(fig)
            written.append(path)

            # Middle-gap profile evolution.
            fig, axes = plt.subplots(
                1, 2, figsize=(12.8, 4.6), sharey=True
            )
            for ax, layout in zip(axes, ("staggered", "aligned")):
                snap = load_npz(
                    results
                    / shape
                    / case
                    / layout
                    / "time_snapshots_2d.npz"
                )
                times = np.asarray(snap["time_s"], dtype=float)
                rows = interface_rows(cfg, snap["z_nodes_m"])
                lo, hi = rows[1]
                gap_m = float(cfg["geometry"]["gap_mm"]) * 1e-3
                palette = plt.cm.plasma(
                    np.linspace(0.08, 0.92, len(selected_times(times)))
                )
                for color, t in zip(palette, selected_times(times)):
                    idx = int(np.argmin(np.abs(times - t)))
                    V = snap["V"][idx]
                    profile = np.abs((V[hi] - V[lo]) / gap_m) / 1e5
                    ax.plot(
                        snap["x_nodes_m"] * 1e3,
                        profile,
                        color=color,
                        linewidth=1.4,
                        label=f"{times[idx]:g} s",
                    )
                ax.grid(True, alpha=0.25)
                ax.set_xlabel("x [mm]")
                ax.set_ylabel("Middle-gap effective |E| [kV/cm]")
                ax.set_title(layout.capitalize())
                ax.legend(fontsize=7, ncol=2)
            fig.suptitle(
                f"{CASE_LABELS[case]} — {shape.replace('_', ' ')} — profile evolution"
            )
            path = out / f"{shape}_{case}_profile_evolution.png"
            fig.savefig(path, dpi=230, bbox_inches="tight", facecolor="white")
            plt.close(fig)
            written.append(path)

    (out / "INDEX.md").write_text(
        "# Final temporal-2D figure suite\n\n"
        + "\n".join(f"- `{p.name}`" for p in written)
        + "\n",
        encoding="utf-8",
    )
    print(f"Saved {len(written)} figures to {out}")


if __name__ == "__main__":
    main()
