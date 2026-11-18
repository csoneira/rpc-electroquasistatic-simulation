#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path
import sys

import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
from matplotlib.patches import Circle, Rectangle
import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "software" / "src"))

from mrpc_sim.config import load_config
from mrpc_sim.step_1_deposition.rate_loading import current_density_A_cm2
from mrpc_sim.runner import case_definitions


CASE_LABELS = {
    "lowR_cos": "Low-R + cosmic",
    "lowR_hi": "Low-R + 10 kHz/cm²",
    "highR_cos": "Float glass + cosmic",
    "highR_hi": "Float glass + 10 kHz/cm²",
}


def load_npz(path: Path) -> dict[str, np.ndarray]:
    with np.load(path, allow_pickle=False) as data:
        return {key: data[key] for key in data.files}


def gap_bounds_mm(cfg: dict) -> list[tuple[float, float]]:
    geometry = cfg["geometry"]
    glass = float(geometry["glass_thickness_mm"])
    gap = float(geometry["gap_mm"])
    bounds = []
    z = 0.0
    for plate in range(int(geometry["n_gaps"]) + 1):
        z += glass
        if plate < int(geometry["n_gaps"]):
            bounds.append((z, z + gap))
            z += gap
    return bounds


def spacer_centers_mm(cfg: dict, layout: str) -> np.ndarray:
    geometry = cfg["geometry"]
    center = 0.5 * float(geometry["domain_mm"])
    if layout == "aligned":
        offsets = np.full(
            int(geometry["n_gaps"]), float(geometry["aligned_offset_mm"])
        )
    else:
        offsets = np.asarray(geometry["stagger_offsets_mm"], dtype=float)
    return center + offsets


def interface_rows(cfg: dict, z_nodes_m: np.ndarray) -> list[tuple[int, int]]:
    geometry = cfg["geometry"]
    glass_m = float(geometry["glass_thickness_mm"]) * 1e-3
    gap_m = float(geometry["gap_mm"]) * 1e-3
    rows = []
    z = 0.0
    for _ in range(int(geometry["n_gaps"])):
        z += glass_m
        lower = int(np.argmin(np.abs(z_nodes_m - z)))
        z += gap_m
        upper = int(np.argmin(np.abs(z_nodes_m - z)))
        rows.append((lower, upper))
    return rows


def equilibrium_current_components(
    data: dict[str, np.ndarray], cfg: dict, case: str
) -> tuple[np.ndarray, np.ndarray]:
    """Return element-centered Jx/Jz for the model's equilibrium currents.

    Every material carries its configured passive bulk current sigma*E.
    Active gas elements additionally include the modeled rate-loading current
    channel. Displacement current is zero at equilibrium.
    """
    region = data["region_elem"]

    _, rho_ohm_cm, flux_hz_cm2 = case_definitions(cfg)[case]
    electrical = cfg["electrical"]
    sigma = np.zeros_like(data["Ex_elem_V_m"], dtype=float)
    sigma[region == 0] = 1.0 / (rho_ohm_cm / 100.0)
    sigma[region == 1] = float(electrical.get("sigma_gas_S_m", 0.0))
    sigma[region == 2] = float(electrical.get("sigma_spacer_S_m", 0.0))
    jx = sigma * data["Ex_elem_V_m"]
    jz = sigma * data["Ez_elem_V_m"]

    voltage = data["V"]
    x_nodes_mm = data["x_nodes_m"] * 1e3
    layout = str(np.asarray(data["layout"]).item())
    shape = str(np.asarray(data["spacer_shape"]).item())
    centers = spacer_centers_mm(cfg, layout)
    gap_m = float(cfg["geometry"]["gap_mm"]) * 1e-3
    e0_v_m = float(cfg["electrical"]["voltage_per_gap_V"]) / gap_m
    rows = interface_rows(cfg, data["z_nodes_m"])
    for gap_index, (lower, upper) in enumerate(rows):
        effective_field = (voltage[upper] - voltage[lower]) / gap_m
        node_current = (
            np.sign(effective_field)
            * current_density_A_cm2(
                flux_hz_cm2,
                np.abs(effective_field) / e0_v_m,
                cfg,
            )
            * 1e4
        )
        if shape == "disk":
            blocked_halfwidth = 0.5 * float(
                cfg["geometry"]["spacer_width_mm"]
            )
        else:
            blocked_halfwidth = 0.5 * float(
                cfg["temporal2d"]["fishing_line_diameter_mm"]
            )
        node_current[
            np.abs(x_nodes_mm - centers[gap_index])
            <= blocked_halfwidth + 1e-12
        ] = 0.0
        # The source injects at the lower interface and removes at the upper
        # interface, hence conventional current points in -z for positive dV/dz.
        element_current_z = -0.5 * (node_current[:-1] + node_current[1:])
        gas = (region == 1) & (data["gap_index_elem"] == gap_index)
        jz[gas] += np.broadcast_to(element_current_z, jz.shape)[gas]

    return jx, jz


def draw_middle_spacer(ax, cfg: dict, shape: str, layout: str) -> None:
    center = spacer_centers_mm(cfg, layout)[1]
    z0, z1 = gap_bounds_mm(cfg)[1]
    if shape == "disk":
        width = float(cfg["geometry"]["spacer_width_mm"])
        patch = Rectangle(
            (center - width / 2, z0),
            width,
            z1 - z0,
            facecolor="0.35",
            edgecolor="0.08",
            linewidth=0.8,
            zorder=6,
        )
    else:
        diameter = float(cfg["temporal2d"]["fishing_line_diameter_mm"])
        patch = Circle(
            (center, 0.5 * (z0 + z1)),
            diameter / 2,
            facecolor="0.35",
            edgecolor="0.08",
            linewidth=0.8,
            zorder=6,
        )
    ax.add_patch(patch)


def zoom_limits(cfg: dict, shape: str, layout: str):
    geometry = cfg["geometry"]
    center = spacer_centers_mm(cfg, layout)[1]
    if shape == "disk":
        halfwidth = 0.5 * float(geometry["spacer_width_mm"])
        x_margin = 0.75
    else:
        halfwidth = 0.5 * float(cfg["temporal2d"]["fishing_line_diameter_mm"])
        x_margin = 0.40
    z0, z1 = gap_bounds_mm(cfg)[1]
    glass = float(geometry["glass_thickness_mm"])
    return (
        (center - halfwidth - x_margin, center + halfwidth + x_margin),
        (z0 - glass, z1 + glass),
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Plot equilibrium true-2D current maps around middle-gap spacers."
    )
    parser.add_argument("--config", default=REPO_ROOT / "configs/global/defaults/default.json")
    parser.add_argument("--results", default=REPO_ROOT / "results/temporal2d")
    parser.add_argument(
        "--out", default=REPO_ROOT / "results/temporal2d/current_maps"
    )
    parser.add_argument("--shapes", nargs="+", choices=("disk", "fishing_line"))
    parser.add_argument("--cases", nargs="+", choices=tuple(CASE_LABELS))
    args = parser.parse_args()

    cfg = load_config(args.config)
    results = Path(args.results)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    summary = pd.read_csv(results / "summary_2d.csv")
    shapes = args.shapes or summary["shape"].drop_duplicates().tolist()
    cases = args.cases or summary["case"].drop_duplicates().tolist()
    layouts = ("staggered", "aligned")
    written = []

    for shape in shapes:
        for case in cases:
            current = {}
            positive = []
            for layout in layouts:
                data = load_npz(
                    results / shape / case / layout / "equilibrium_2d.npz"
                )
                jx, jz = equilibrium_current_components(data, cfg, case)
                magnitude = np.hypot(jx, jz)
                current[layout] = (data, jx, jz, magnitude)
                positive.append(magnitude[magnitude > 0])

            values = np.concatenate(positive)
            vmax = float(np.max(values))
            vmin = max(float(np.min(values)), vmax * 1e-10)
            norm = LogNorm(vmin=vmin, vmax=vmax)

            fig, axes = plt.subplots(1, 2, figsize=(13.2, 5.2), sharey=True)
            pcm = None
            for ax, layout in zip(axes, layouts):
                data, jx, jz, magnitude = current[layout]
                x_mm = data["x_elem_m"] * 1e3
                z_mm = data["z_elem_m"] * 1e3
                xlim, ylim = zoom_limits(cfg, shape, layout)
                material_current = np.ma.masked_where(
                    (data["region_elem"] == 2) | (magnitude <= 0), magnitude
                )
                pcm = ax.pcolormesh(
                    x_mm,
                    z_mm,
                    material_current,
                    shading="nearest",
                    cmap="viridis",
                    norm=norm,
                    zorder=1,
                )

                visible_x = np.flatnonzero((x_mm >= xlim[0]) & (x_mm <= xlim[1]))
                visible_z = np.flatnonzero((z_mm >= ylim[0]) & (z_mm <= ylim[1]))
                x_step = max(1, int(np.ceil(len(visible_x) / 34)))
                z_step = max(1, int(np.ceil(len(visible_z) / 20)))
                xi = visible_x[::x_step]
                zi = visible_z[::z_step]
                jj, ii = np.meshgrid(zi, xi, indexing="ij")
                arrow_magnitude = magnitude[jj, ii]
                active = (arrow_magnitude > 0) & (data["region_elem"][jj, ii] != 2)
                ax.quiver(
                    x_mm[ii][active],
                    z_mm[jj][active],
                    (jx[jj, ii] / np.maximum(arrow_magnitude, vmin))[active],
                    (jz[jj, ii] / np.maximum(arrow_magnitude, vmin))[active],
                    angles="uv",
                    scale_units="inches",
                    scale=6.2,
                    width=0.0025,
                    color="white",
                    edgecolor="black",
                    linewidth=0.25,
                    pivot="middle",
                    zorder=5,
                )
                draw_middle_spacer(ax, cfg, shape, layout)
                for boundary in gap_bounds_mm(cfg)[1]:
                    ax.axhline(boundary, color="0.15", linewidth=0.55, zorder=4)
                ax.set_xlim(*xlim)
                ax.set_ylim(*ylim)
                ax.set_aspect("equal", adjustable="box")
                ax.grid(True, alpha=0.20)
                ax.set_xlabel("x [mm]")
                ax.set_ylabel("z [mm]")
                ax.set_title(layout.capitalize())

            colorbar = fig.colorbar(pcm, ax=axes, fraction=0.030, pad=0.025)
            colorbar.set_label(r"Equilibrium current-density magnitude $|\mathbf{J}|$ [A/m$^2$]")
            fig.suptitle(
                f"{CASE_LABELS[case]} — {shape.replace('_', ' ')} — "
                "middle-gap current flow\n"
                "Ohmic current in glass; modeled avalanche-current channel in gas; "
                "arrow lengths normalized"
            )
            path = out / f"{shape}_{case}_middle_gap_current_density.png"
            fig.savefig(path, dpi=260, bbox_inches="tight", facecolor="white")
            plt.close(fig)
            written.append(path)

    (out / "INDEX.md").write_text(
        "# Equilibrium true-2D middle-gap current maps\n\n"
        "Color is logarithmic current-density magnitude. Arrows show direction "
        "only and have normalized length. All materials include passive "
        "bulk J = sigma E; active gas additionally includes the modeled "
        "rate-loading current source.\n\n"
        + "\n".join(f"- `{path.name}`" for path in written)
        + "\n",
        encoding="utf-8",
    )
    print(f"Saved {len(written)} current maps to {out}")


if __name__ == "__main__":
    main()
