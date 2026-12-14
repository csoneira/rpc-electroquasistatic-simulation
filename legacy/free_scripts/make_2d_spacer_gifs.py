#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path
import sys

import imageio.v2 as imageio
import matplotlib.pyplot as plt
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


def draw_middle_spacer(ax, cfg, shape, layout):
    z0, z1 = gap_bounds(cfg)[1]
    xc = centers(cfg, layout)[1]
    if shape == "disk":
        width = float(cfg["geometry"]["spacer_width_mm"])
        ax.add_patch(
            Rectangle(
                (xc - width / 2, z0),
                width,
                z1 - z0,
                facecolor="0.35",
                edgecolor="0.08",
                linewidth=0.8,
                zorder=5,
            )
        )
    else:
        diameter = float(
            cfg["temporal2d"]["fishing_line_diameter_mm"]
        )
        ax.add_patch(
            Circle(
                (xc, 0.5 * (z0 + z1)),
                diameter / 2,
                facecolor="0.35",
                edgecolor="0.08",
                linewidth=0.8,
                zorder=5,
            )
        )


def x_window(cfg, shape, layout):
    xc = centers(cfg, layout)[1]
    if shape == "disk":
        edge = xc + 0.5 * float(
            cfg["geometry"]["spacer_width_mm"]
        )
        return edge - 0.40, edge + 0.72
    radius = 0.5 * float(
        cfg["temporal2d"]["fishing_line_diameter_mm"]
    )
    return xc - radius - 0.22, xc + radius + 0.22


def field_from_V(V, x_nodes_m, z_nodes_m):
    dx = np.diff(x_nodes_m)
    dz = np.diff(z_nodes_m)
    Ex = -0.5 * (
        (V[:-1, 1:] - V[:-1, :-1]) / dx[None, :]
        + (V[1:, 1:] - V[1:, :-1]) / dx[None, :]
    )
    Ez = -0.5 * (
        (V[1:, :-1] - V[:-1, :-1]) / dz[:, None]
        + (V[1:, 1:] - V[:-1, 1:]) / dz[:, None]
    )
    return np.hypot(Ex, Ez)


def chosen_indices(times):
    targets = [0.0, 0.01, 0.1, 1.0, 10.0, 100.0, 300.0, float(times[-1])]
    out = []
    for target in targets:
        idx = int(np.argmin(np.abs(times - target)))
        if idx not in out:
            out.append(idx)
    return out


def main():
    p = argparse.ArgumentParser(
        description="Generate zoomed temporal GIFs around the middle-gap spacer."
    )
    p.add_argument("--config", default=REPO_ROOT / "configs/global/defaults/default.json")
    p.add_argument("--results", default=REPO_ROOT / "results/temporal2d")
    p.add_argument("--out", default=REPO_ROOT / "results/temporal2d/gifs")
    args = p.parse_args()

    cfg = load_config(args.config)
    results = Path(args.results)
    out = Path(args.out)
    frames_dir = out / "frames"
    out.mkdir(parents=True, exist_ok=True)
    frames_dir.mkdir(parents=True, exist_ok=True)

    summary = pd.read_csv(results / "summary_2d.csv")
    z0, z1 = gap_bounds(cfg)[1]
    written = []

    for shape in summary["shape"].unique():
        for case in summary["case"].unique():
            records = {}
            visible_values = []
            for layout in ("staggered", "aligned"):
                eq_path = (
                    results
                    / shape
                    / case
                    / layout
                    / "equilibrium_2d.npz"
                )
                snap_path = (
                    results
                    / shape
                    / case
                    / layout
                    / "time_snapshots_2d.npz"
                )
                with np.load(eq_path, allow_pickle=False) as eq:
                    region = eq["region_elem"]
                    x_elem = eq["x_elem_m"] * 1e3
                    z_elem = eq["z_elem_m"] * 1e3
                with np.load(snap_path, allow_pickle=False) as snap:
                    times = np.asarray(snap["time_s"], dtype=float)
                    indices = chosen_indices(times)
                    V = snap["V"]
                    x_nodes = snap["x_nodes_m"]
                    z_nodes = snap["z_nodes_m"]

                xlim = x_window(cfg, shape, layout)
                xmask = (x_elem >= xlim[0]) & (x_elem <= xlim[1])
                zmask = (z_elem >= z0 - 0.03) & (z_elem <= z1 + 0.03)
                zoom_gas = np.outer(zmask, xmask) & (region == 1)

                series = []
                for idx in indices:
                    field = (
                        field_from_V(V[idx], x_nodes, z_nodes) / 1e5
                    )
                    visible_values.append(field[zoom_gas])
                    series.append((float(times[idx]), field))

                records[layout] = {
                    "series": series,
                    "x_elem": x_elem,
                    "z_elem": z_elem,
                    "region": region,
                    "xlim": xlim,
                }

            all_values = np.concatenate(visible_values)
            vmin = float(np.min(all_values))
            vmax = float(np.max(all_values))
            frame_paths = []

            for iframe in range(len(records["staggered"]["series"])):
                fig, axes = plt.subplots(
                    1, 2, figsize=(11.0, 4.6), sharey=True
                )
                pcm = None
                time_label = None
                for ax, layout in zip(axes, ("staggered", "aligned")):
                    rec = records[layout]
                    t, field = rec["series"][iframe]
                    time_label = t
                    masked = np.ma.array(
                        field,
                        mask=rec["region"] != 1,
                    )
                    pcm = ax.pcolormesh(
                        rec["x_elem"],
                        rec["z_elem"],
                        masked,
                        shading="nearest",
                        cmap="viridis",
                        vmin=vmin,
                        vmax=vmax,
                    )
                    draw_middle_spacer(ax, cfg, shape, layout)
                    ax.set_xlim(*rec["xlim"])
                    ax.set_ylim(z0 - 0.03, z1 + 0.03)
                    ax.set_aspect("equal", adjustable="box")
                    ax.grid(True, alpha=0.18)
                    ax.set_xlabel("x [mm]")
                    ax.set_ylabel("z [mm]")
                    ax.set_title(layout.capitalize())
                cb = fig.colorbar(pcm, ax=axes, fraction=0.028, pad=0.02)
                cb.set_label("Local |E| [kV/cm]")
                fig.suptitle(
                    f"{CASE_LABELS[case]} — {shape.replace('_', ' ')} — t = {time_label:g} s"
                )
                frame_path = (
                    frames_dir
                    / f"{shape}_{case}_{iframe:02d}.png"
                )
                fig.savefig(
                    frame_path,
                    dpi=180,
                    bbox_inches="tight",
                    facecolor="white",
                )
                plt.close(fig)
                frame_paths.append(frame_path)

            gif_path = (
                out
                / f"{shape}_{case}_spacer_zoom_until_equilibrium.gif"
            )
            images = [imageio.imread(p) for p in frame_paths]
            imageio.mimsave(
                gif_path,
                images,
                duration=[0.85] * (len(images) - 1) + [1.4],
                loop=0,
            )
            written.append(gif_path)

    (out / "INDEX.md").write_text(
        "# Temporal 2D spacer GIFs\n\n"
        + "\n".join(f"- `{p.name}`" for p in written)
        + "\n",
        encoding="utf-8",
    )
    print(f"Saved {len(written)} GIFs to {out}")


if __name__ == "__main__":
    main()
