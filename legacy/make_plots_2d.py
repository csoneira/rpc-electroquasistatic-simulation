#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path
import sys

import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
from matplotlib.patches import Circle, Rectangle
import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "software" / "src"))

from mrpc_sim.config import load_config


CASE_LABELS = {
    "lowR_cos": "Low-R + cosmic",
    "lowR_hi": "Low-R + 10 kHz/cm²",
    "highR_cos": "Float glass + cosmic",
    "highR_hi": "Float glass + 10 kHz/cm²",
}


def _centers(cfg, layout):
    g = cfg["geometry"]
    center = 0.5 * float(g["domain_mm"])
    if layout == "aligned":
        return np.full(
            int(g["n_gaps"]),
            center + float(g["aligned_offset_mm"]),
        )
    return center + np.asarray(
        g["stagger_offsets_mm"],
        dtype=float,
    )


def _gap_bounds(cfg):
    g = cfg["geometry"]
    gap = float(g["gap_mm"])
    glass = float(g["glass_thickness_mm"])
    bounds = []
    z = 0.0
    for plate in range(int(g["n_gaps"]) + 1):
        z += glass
        if plate < int(g["n_gaps"]):
            bounds.append((z, z + gap))
            z += gap
    return bounds


def _load_equilibrium(path):
    with np.load(path, allow_pickle=False) as data:
        return {key: data[key] for key in data.files}


def _draw_spacers(ax, cfg, shape, layout):
    g = cfg["geometry"]
    centers = _centers(cfg, layout)
    for gap_idx, (z0, z1) in enumerate(_gap_bounds(cfg)):
        xc = centers[gap_idx]
        if shape == "disk":
            width = float(g["spacer_width_mm"])
            ax.add_patch(
                Rectangle(
                    (xc - width / 2, z0),
                    width,
                    z1 - z0,
                    facecolor="0.28",
                    edgecolor="0.1",
                    linewidth=0.6,
                    zorder=4,
                )
            )
        else:
            diameter = float(
                cfg["temporal2d"][
                    "fishing_line_diameter_mm"
                ]
            )
            ax.add_patch(
                Circle(
                    (xc, 0.5 * (z0 + z1)),
                    diameter / 2,
                    facecolor="0.28",
                    edgecolor="0.1",
                    linewidth=0.6,
                    zorder=4,
                )
            )


def _gas_field(data):
    return np.ma.array(
        data["E_elem_V_m"] / 1e5,
        mask=data["region_elem"] != 1,
    )


def _field_panel(
    ax,
    data,
    cfg,
    shape,
    layout,
    norm,
    xlim=None,
    ylim=None,
    equal_aspect=False,
):
    x = data["x_elem_m"] * 1e3
    z = data["z_elem_m"] * 1e3
    field = _gas_field(data)
    pcm = ax.pcolormesh(
        x,
        z,
        field,
        shading="nearest",
        cmap="seismic",
        norm=norm,
    )
    _draw_spacers(
        ax,
        cfg,
        shape,
        layout,
    )
    ax.grid(True, alpha=0.18)
    ax.set_xlabel("x [mm]")
    ax.set_ylabel("z [mm]")
    if xlim is not None:
        ax.set_xlim(*xlim)
    if ylim is not None:
        ax.set_ylim(*ylim)
    ax.set_aspect(
        "equal" if equal_aspect else "auto",
        adjustable="box",
    )
    return pcm


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--config",
        default=REPO_ROOT / "configs/global/defaults/default.json",
    )
    parser.add_argument(
        "--results",
        default=REPO_ROOT / "results/temporal2d",
    )
    parser.add_argument(
        "--out",
        default=REPO_ROOT / "results/temporal2d/figures",
    )
    args = parser.parse_args()

    cfg = load_config(args.config)
    results = Path(args.results)
    out = Path(args.out)
    out.mkdir(
        parents=True,
        exist_ok=True,
    )

    summary = pd.read_csv(
        results / "summary_2d.csv"
    )
    E0 = (
        float(
            cfg["electrical"][
                "voltage_per_gap_V"
            ]
        )
        / (
            float(
                cfg["geometry"]["gap_mm"]
            )
            * 1e-3
        )
        / 1e5
    )

    for shape in summary["shape"].unique():
        for case in summary["case"].unique():
            data = {}
            all_gas = []
            for layout in (
                "staggered",
                "aligned",
            ):
                d = _load_equilibrium(
                    results
                    / shape
                    / case
                    / layout
                    / "equilibrium_2d.npz"
                )
                data[layout] = d
                values = (
                    d["E_elem_V_m"][
                        d["region_elem"] == 1
                    ]
                    / 1e5
                )
                all_gas.append(values)

            values = np.concatenate(all_gas)
            lo = float(
                np.percentile(values, 1.0)
            )
            hi = float(
                np.percentile(values, 99.0)
            )
            span = max(
                abs(lo - E0),
                abs(hi - E0),
                1e-6,
            )
            norm = TwoSlopeNorm(
                vmin=E0 - span,
                vcenter=E0,
                vmax=E0 + span,
            )

            fig, axes = plt.subplots(
                1,
                2,
                figsize=(13, 4.2),
                sharey=True,
            )
            for ax, layout in zip(
                axes,
                ("staggered", "aligned"),
            ):
                pcm = _field_panel(
                    ax,
                    data[layout],
                    cfg,
                    shape,
                    layout,
                    norm,
                )
                ax.set_title(
                    layout.capitalize()
                )
            cb = fig.colorbar(
                pcm,
                ax=axes,
                fraction=0.025,
                pad=0.02,
            )
            cb.set_label(
                "Local |E| [kV/cm]"
            )
            fig.suptitle(
                f"{CASE_LABELS[case]} — "
                f"{shape.replace('_', ' ')} — "
                "temporal 2D equilibrium"
            )
            fig.savefig(
                out
                / (
                    f"{shape}_{case}_"
                    "equilibrium_fullstack_2d.png"
                ),
                dpi=240,
                bbox_inches="tight",
                facecolor="white",
            )
            plt.close(fig)

            middle_gap = 1
            z0, z1 = _gap_bounds(cfg)[
                middle_gap
            ]
            fig, axes = plt.subplots(
                1,
                2,
                figsize=(10.5, 4.1),
                sharey=True,
            )
            for ax, layout in zip(
                axes,
                ("staggered", "aligned"),
            ):
                xc = _centers(
                    cfg,
                    layout,
                )[middle_gap]
                if shape == "disk":
                    edge = (
                        xc
                        + 0.5
                        * float(
                            cfg["geometry"][
                                "spacer_width_mm"
                            ]
                        )
                    )
                    xlim = (
                        edge - 0.55,
                        edge + 0.95,
                    )
                else:
                    radius = (
                        0.5
                        * float(
                            cfg["temporal2d"][
                                "fishing_line_diameter_mm"
                            ]
                        )
                    )
                    xlim = (
                        xc - radius - 0.35,
                        xc + radius + 0.35,
                    )

                pcm = _field_panel(
                    ax,
                    data[layout],
                    cfg,
                    shape,
                    layout,
                    norm,
                    xlim=xlim,
                    ylim=(
                        z0 - 0.04,
                        z1 + 0.04,
                    ),
                    equal_aspect=True,
                )
                ax.set_title(
                    layout.capitalize()
                )

            cb = fig.colorbar(
                pcm,
                ax=axes,
                fraction=0.035,
                pad=0.02,
            )
            cb.set_label(
                "Local |E| [kV/cm]"
            )
            fig.suptitle(
                f"{CASE_LABELS[case]} — "
                f"{shape.replace('_', ' ')} — "
                "middle-gap 2D detail"
            )
            fig.savefig(
                out
                / (
                    f"{shape}_{case}_"
                    "middle_gap_detail_2d.png"
                ),
                dpi=270,
                bbox_inches="tight",
                facecolor="white",
            )
            plt.close(fig)

            fig, ax = plt.subplots(
                figsize=(8.0, 4.8)
            )
            for layout in (
                "staggered",
                "aligned",
            ):
                history = pd.read_csv(
                    results
                    / shape
                    / case
                    / layout
                    / "time_history_2d.csv"
                )
                ax.plot(
                    history["time_s"],
                    history[
                        "mean_effective_gap_E_kVcm"
                    ],
                    "o--",
                    markersize=2.5,
                    alpha=0.75,
                    label=(
                        f"{layout.capitalize()} mean"
                    ),
                )
                ax.plot(
                    history["time_s"],
                    history[
                        "median_effective_gap_E_kVcm"
                    ],
                    linestyle=":",
                    alpha=0.75,
                    label=(
                        f"{layout.capitalize()} median"
                    ),
                )

            ax.axhline(
                E0,
                color="0.25",
                linestyle="--",
                linewidth=1.0,
                label="Nominal",
            )
            ax.set_xscale(
                "symlog",
                linthresh=0.1,
            )
            ax.grid(True, alpha=0.28)
            ax.set_xlabel("time [s]")
            ax.set_ylabel(
                "Effective gap |E| [kV/cm]"
            )
            ax.set_title(
                f"{CASE_LABELS[case]} — "
                f"{shape.replace('_', ' ')} — "
                "temporal 2D"
            )
            ax.legend(fontsize=8)
            fig.savefig(
                out
                / (
                    f"{shape}_{case}_"
                    "field_vs_time_2d.png"
                ),
                dpi=230,
                bbox_inches="tight",
                facecolor="white",
            )
            plt.close(fig)

    print(
        f"Saved temporal 2D figures to {out}"
    )


if __name__ == "__main__":
    main()
