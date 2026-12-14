#!/usr/bin/env python3
from __future__ import annotations

"""Presentation-specific refinements requested after the first Mariana draft.

This script deliberately regenerates only presentation figures whose visual or
physical setup needed refinement:

* passive V maps with explicit material boundaries;
* local |E| maps from the same passive solution;
* float-glass passive relaxation with data-driven frame selection;
* a readable signed interface-current-source profile;
* a one-spacer full-contact fishing-line local solve matching the microgap case
  except that the residual gas microgap is set to zero.

All plotted values come from repository model solves.  No numerical values are
painted or interpolated purely for presentation.
"""

from copy import deepcopy
from pathlib import Path
import sys

import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
from matplotlib.patches import Circle, Rectangle
import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "software" / "src"))

from mrpc_sim.config import load_config
from mrpc_sim.geometry2d import spacer_centers_by_gap_mm
from microgap_local import MicrogapSpec, solve_fishing_line_microgap
from mrpc_sim.runner2d_nodal_adaptive import build_operating_point_model, run_operating_point

CFG_PATH = REPO / "configs" / "default.json"
OUT = REPO / "docs" / "publication" / "mariana_presentation_results"


def savefig(fig, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def gap_bounds_mm(cfg: dict) -> list[tuple[float, float]]:
    g = cfg["geometry"]
    n = int(g["n_gaps"])
    glass = float(g["glass_thickness_mm"])
    gap = float(g["gap_mm"])
    out: list[tuple[float, float]] = []
    z = 0.0
    for plate in range(n + 1):
        z += glass
        if plate < n:
            out.append((z, z + gap))
            z += gap
    return out


def stack_height_mm(cfg: dict) -> float:
    g = cfg["geometry"]
    n = int(g["n_gaps"])
    return (n + 1) * float(g["glass_thickness_mm"]) + n * float(g["gap_mm"])


def overlay_material_boundaries(ax, cfg: dict, layout: str, *, linewidth: float = 1.55) -> None:
    """Draw glass/gas and spacer interfaces above the colour map."""
    g = cfg["geometry"]
    n = int(g["n_gaps"])
    glass = float(g["glass_thickness_mm"])
    gap = float(g["gap_mm"])
    domain = float(g["domain_mm"])
    spacer_width = float(g["spacer_width_mm"])

    z = 0.0
    ax.plot([0.0, domain], [0.0, 0.0], color="black", linewidth=linewidth + 0.35, zorder=20)
    for plate in range(n + 1):
        z_glass_top = z + glass
        ax.plot([0.0, domain], [z, z], color="0.12", linewidth=linewidth, zorder=20)
        ax.plot([0.0, domain], [z_glass_top, z_glass_top], color="0.12", linewidth=linewidth, zorder=20)
        z = z_glass_top
        if plate < n:
            z += gap
    ax.plot([0.0, domain], [z, z], color="black", linewidth=linewidth + 0.35, zorder=20)

    centers = spacer_centers_by_gap_mm(cfg, layout)
    for igap, (z0, z1) in enumerate(gap_bounds_mm(cfg)):
        for center in centers[igap]:
            ax.add_patch(
                Rectangle(
                    (float(center) - 0.5 * spacer_width, z0),
                    spacer_width,
                    z1 - z0,
                    facecolor="none",
                    edgecolor="black",
                    linewidth=linewidth + 0.35,
                    zorder=25,
                )
            )


def stationary_passive_solution(cfg: dict):
    passive = deepcopy(cfg)
    passive["rate_loading"]["deposited_charge_model"] = "zero"
    rho = float(passive["electrical"]["rho_low_ohm_cm"])
    model = build_operating_point_model(passive, rho, 0.0, "staggered", "disk")
    V0 = model.initial_state()
    Vinf = model.implicit_step(V0, 1e30, tol=1e-9, max_iter=80)
    return passive, model, Vinf


def plot_potential(model, V, cfg: dict, title: str, path: Path, xlim=None) -> None:
    x = model.x * 1e3
    z = model.z * 1e3
    grid = model.potential_grid(V) / 1e3
    fig, ax = plt.subplots(figsize=(11.5, 4.5), constrained_layout=True)
    pcm = ax.pcolormesh(x, z, grid, shading="auto")
    levels = np.linspace(float(np.nanmin(grid)), float(np.nanmax(grid)), 19)
    ax.contour(x, z, grid, levels=levels, colors="white", linewidths=0.55, alpha=0.62)
    overlay_material_boundaries(ax, cfg, "staggered")
    ax.set_ylim(0.0, stack_height_mm(cfg))
    if xlim is None:
        ax.set_xlim(0.0, float(cfg["geometry"]["domain_mm"]))
    else:
        ax.set_xlim(*xlim)
        ax.set_aspect("equal", adjustable="box")
    ax.set_xlabel("x [mm]")
    ax.set_ylabel("z [mm]")
    ax.set_title(title)
    cb = fig.colorbar(pcm, ax=ax, fraction=0.035, pad=0.02)
    cb.set_label("Potential V [kV]")
    savefig(fig, path)


def plot_field_magnitude(model, V, cfg: dict, title: str, path: Path, xlim=None, vmax=None) -> float:
    _, _, E = model.field_elements(V)
    E_kV_cm = E / 1e5
    x = 0.5 * (model.x[:-1] + model.x[1:]) * 1e3
    z = 0.5 * (model.z[:-1] + model.z[1:]) * 1e3
    if vmax is None:
        vmax = float(np.percentile(E_kV_cm[np.isfinite(E_kV_cm)], 99.5))
    fig, ax = plt.subplots(figsize=(11.5, 4.5), constrained_layout=True)
    pcm = ax.pcolormesh(x, z, E_kV_cm, shading="nearest", vmin=0.0, vmax=vmax)
    overlay_material_boundaries(ax, cfg, "staggered")
    ax.set_ylim(0.0, stack_height_mm(cfg))
    if xlim is None:
        ax.set_xlim(0.0, float(cfg["geometry"]["domain_mm"]))
    else:
        ax.set_xlim(*xlim)
        ax.set_aspect("equal", adjustable="box")
    ax.set_xlabel("x [mm]")
    ax.set_ylabel("z [mm]")
    ax.set_title(title)
    cb = fig.colorbar(pcm, ax=ax, fraction=0.035, pad=0.02)
    cb.set_label("Local field magnitude |E| [kV/cm]")
    ax.text(
        0.01,
        0.985,
        f"display range 0–{vmax:.1f} kV/cm; max={np.nanmax(E_kV_cm):.1f} kV/cm",
        transform=ax.transAxes,
        va="top",
        ha="left",
        fontsize=8.3,
        bbox={"facecolor": "white", "alpha": 0.82, "edgecolor": "none"},
        zorder=30,
    )
    savefig(fig, path)
    return vmax


def make_static_maps(cfg: dict) -> None:
    passive, model, Vinf = stationary_passive_solution(cfg)
    middle = int(passive["geometry"]["n_gaps"]) // 2
    center = float(spacer_centers_by_gap_mm(passive, "staggered")[middle][0])
    xlim = (center - 4.0, center + 4.0)

    plot_potential(
        model,
        Vinf,
        passive,
        "Source-free stationary potential: staggered disk spacers",
        OUT / "02_static_staggered_potential_full.svg",
    )
    plot_potential(
        model,
        Vinf,
        passive,
        "Source-free stationary potential around one disk spacer",
        OUT / "02_static_staggered_potential_zoom.svg",
        xlim=xlim,
    )

    _, _, E = model.field_elements(Vinf)
    robust_vmax = float(np.percentile((E / 1e5)[np.isfinite(E)], 99.5))
    plot_field_magnitude(
        model,
        Vinf,
        passive,
        "Local |E| in the source-free staggered MRPC",
        OUT / "02_static_staggered_field_magnitude_full.svg",
        vmax=robust_vmax,
    )
    plot_field_magnitude(
        model,
        Vinf,
        passive,
        "Local |E| around one staggered disk spacer",
        OUT / "02_static_staggered_field_magnitude_zoom.svg",
        xlim=xlim,
        vmax=robust_vmax,
    )


def _snapshot_progress(result, times: list[float]) -> dict[float, float]:
    final = result.V[result.model.free_idx]
    initial = result.snapshots[times[0]][result.model.free_idx]
    scale = float(np.linalg.norm(initial - final))
    if scale <= 0:
        return {t: 1.0 for t in times}
    return {
        t: float(1.0 - np.linalg.norm(result.snapshots[t][result.model.free_idx] - final) / scale)
        for t in times
    }


def _select_progress_frames(progress: dict[float, float], nframes: int = 6) -> list[float]:
    targets = np.linspace(0.0, 1.0, nframes)
    available = list(progress)
    selected: list[float] = []
    for target in targets:
        candidates = [t for t in available if t not in selected]
        if not candidates:
            break
        best = min(candidates, key=lambda t: abs(progress[t] - target))
        selected.append(best)
    return sorted(selected)


def make_float_glass_relaxation(cfg: dict) -> None:
    passive = deepcopy(cfg)
    passive["rate_loading"]["deposited_charge_model"] = "zero"
    rho = float(passive["electrical"]["rho_high_ohm_cm"])
    checkpoints = [0.0, 0.01, 0.03, 0.1, 0.3, 1.0, 3.0, 10.0, 30.0]
    result = run_operating_point(
        passive,
        point_id="mariana_passive_float_glass_relaxation",
        label="passive float-glass-scale relaxation after ideal HV step",
        rho_ohm_cm=rho,
        rate_hz_cm2=0.0,
        layout="staggered",
        shape="disk",
        end_time_s=30.0,
        checkpoints=checkpoints,
    )
    times = sorted(float(t) for t in result.snapshots)
    progress = _snapshot_progress(result, times)
    selected = _select_progress_frames(progress, 6)

    rows = [
        {"time_s": t, "relaxation_progress": progress[t], "selected_for_figure": t in selected}
        for t in times
    ]
    pd.DataFrame(rows).to_csv(OUT / "03_passive_relaxation_frame_selection.csv", index=False)
    result.history.to_csv(OUT / "03_passive_relaxation_history.csv", index=False)

    # Absolute potential frames.
    fig, axes = plt.subplots(2, 3, figsize=(14.5, 7.6), constrained_layout=True, squeeze=False)
    pcm = None
    for ax, t in zip(axes.flat, selected):
        grid = result.model.potential_grid(result.snapshots[t]) / 1e3
        pcm = ax.pcolormesh(
            result.model.x * 1e3,
            result.model.z * 1e3,
            grid,
            shading="auto",
            vmin=0.0,
            vmax=result.model.V_HV / 1e3,
        )
        overlay_material_boundaries(ax, passive, "staggered", linewidth=1.35)
        ax.set_xlim(0.0, float(passive["geometry"]["domain_mm"]))
        ax.set_ylim(0.0, stack_height_mm(passive))
        ax.set_title(f"t={t:g} s   progress={100*progress[t]:.0f}%")
        ax.set_xlabel("x [mm]")
        ax.set_ylabel("z [mm]")
    if pcm is not None:
        cb = fig.colorbar(pcm, ax=axes, fraction=0.018, pad=0.015)
        cb.set_label("Potential V [kV]")
    fig.suptitle("Float-glass-scale EQS relaxation after the ideal HV step")
    savefig(fig, OUT / "03_passive_potential_time_frames.svg")

    # Residual-to-final frames make the redistribution visible on its own scale.
    final_grid = result.model.potential_grid(result.V) / 1e3
    residuals = [result.model.potential_grid(result.snapshots[t]) / 1e3 - final_grid for t in selected]
    span = max(float(np.max(np.abs(r))) for r in residuals)
    span = max(span, 1e-9)
    fig, axes = plt.subplots(2, 3, figsize=(14.5, 7.6), constrained_layout=True, squeeze=False)
    pcm = None
    for ax, t, residual in zip(axes.flat, selected, residuals):
        pcm = ax.pcolormesh(
            result.model.x * 1e3,
            result.model.z * 1e3,
            residual,
            shading="auto",
            cmap="seismic",
            norm=TwoSlopeNorm(vmin=-span, vcenter=0.0, vmax=span),
        )
        overlay_material_boundaries(ax, passive, "staggered", linewidth=1.35)
        ax.set_xlim(0.0, float(passive["geometry"]["domain_mm"]))
        ax.set_ylim(0.0, stack_height_mm(passive))
        ax.set_title(f"t={t:g} s   progress={100*progress[t]:.0f}%")
        ax.set_xlabel("x [mm]")
        ax.set_ylabel("z [mm]")
    if pcm is not None:
        cb = fig.colorbar(pcm, ax=axes, fraction=0.018, pad=0.015)
        cb.set_label("V(t) - V∞ [kV]")
    fig.suptitle("Potential redistribution relative to the final passive state")
    savefig(fig, OUT / "03_passive_relaxation_residual_frames.svg")


def make_interface_source_profile(cfg: dict) -> None:
    loaded = deepcopy(cfg)
    loaded["rate_loading"]["deposited_charge_model"] = "lippmann_riegler_qEg_lut"
    loaded["rate_loading"]["lippmann_riegler_qEg_lut"] = {
        "pressure_mbar": 1013.0,
        "low_field_turnoff_width_kV_cm": 2.0,
        "derivative_step_kV_cm": 0.001,
    }
    rho = float(loaded["electrical"]["rho_low_ohm_cm"])
    result = run_operating_point(
        loaded,
        point_id="mariana_interface_loading_refined",
        label="50 kHz/cm2 interface source profile",
        rho_ohm_cm=rho,
        rate_hz_cm2=50000.0,
        layout="staggered",
        shape="disk",
        end_time_s=30.0,
        checkpoints=[0.0, 0.03, 0.1, 0.3, 1.0, 3.0, 10.0, 30.0],
    )
    _, jmap = result.model.source_vector(result.V)  # A/cm^2
    gap_index = int(loaded["geometry"]["n_gaps"]) // 2
    center = float(spacer_centers_by_gap_mm(loaded, "staggered")[gap_index][0])
    x = result.model.x * 1e3
    mask = (x >= center - 6.0) & (x <= center + 6.0)
    j = jmap[gap_index, mask] * 1e9  # nA/cm^2

    fig, ax = plt.subplots(figsize=(10.6, 4.2), constrained_layout=True)
    ax.plot(x[mask], j, linewidth=2.0, label="lower gas-facing interface")
    ax.plot(x[mask], -j, linewidth=2.0, label="upper gas-facing interface")
    half = 0.5 * float(loaded["geometry"]["spacer_width_mm"])
    ax.axvspan(center - half, center + half, alpha=0.18, label="spacer: source blocked")
    ax.axhline(0.0, linewidth=0.9)
    ax.set_xlabel("x [mm]")
    ax.set_ylabel("Deposited interface source j [nA/cm²]")
    ax.set_title("Equal-and-opposite avalanche-current source on the two gas interfaces")
    ax.grid(True, alpha=0.22)
    ax.legend(frameon=False, ncol=3, fontsize=8.5)
    savefig(fig, OUT / "04_interface_current_density_around_spacer.svg")
    result.history.to_csv(OUT / "04_high_rate_loading_history.csv", index=False)


def make_full_contact_fishing_line() -> None:
    # Exactly the demonstrated microgap case except microgap=0: one 250 um line
    # spans one 250 um gas gap at 3 kV.  The same local dielectric solver and
    # 2.5 um mesh are used, so the two cases are directly comparable.
    spec = MicrogapSpec(
        domain_width_m=1.5e-3,
        gap_m=250e-6,
        microgap_m=0.0,
        voltage_V=3000.0,
        epsilon_r_gas=1.0,
        epsilon_r_spacer=3.2,
        mesh_step_m=2.5e-6,
    )
    sol = solve_fishing_line_microgap(spec)
    x = np.asarray(sol["x_m"]) * 1e3
    z = np.asarray(sol["z_m"]) * 1e3
    V = np.asarray(sol["V_V"]) / 1e3
    E = np.asarray(sol["E_V_m"])
    spacer = np.asarray(sol["spacer_mask"])
    ratio = np.ma.array(E / spec.nominal_field_V_m, mask=spacer)
    values = ratio.compressed()
    vmax = float(np.percentile(values, 99.5)) if values.size else 2.0
    vmax = max(1.2, min(vmax, 4.0))

    xc = float(sol["spacer_center_x_m"]) * 1e3
    zc = float(sol["spacer_center_z_m"]) * 1e3
    radius = float(sol["spacer_radius_m"]) * 1e3

    fig, ax = plt.subplots(figsize=(10.2, 3.8), constrained_layout=True)
    pcm = ax.pcolormesh(x, z, V, shading="auto")
    ax.contour(x, z, V, levels=np.linspace(0.0, 3.0, 13), colors="white", linewidths=0.55, alpha=0.65)
    ax.add_patch(Circle((xc, zc), radius, facecolor="none", edgecolor="black", linewidth=1.8, zorder=10))
    ax.axhline(0.0, color="black", linewidth=1.6, zorder=10)
    ax.axhline(spec.gap_m * 1e3, color="black", linewidth=1.6, zorder=10)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlabel("x [mm]")
    ax.set_ylabel("z [mm]")
    ax.set_title("Full-contact fishing line: same local case as the microgap solve, microgap = 0")
    cb = fig.colorbar(pcm, ax=ax, fraction=0.04, pad=0.02)
    cb.set_label("Potential [kV]")
    savefig(fig, OUT / "07_fishing_line_potential_map.svg")

    fig, ax = plt.subplots(figsize=(10.2, 3.8), constrained_layout=True)
    pcm = ax.pcolormesh(x, z, ratio, shading="nearest", vmin=0.0, vmax=vmax)
    ax.add_patch(Circle((xc, zc), radius, facecolor="none", edgecolor="black", linewidth=1.8, zorder=10))
    ax.axhline(0.0, color="black", linewidth=1.6, zorder=10)
    ax.axhline(spec.gap_m * 1e3, color="black", linewidth=1.6, zorder=10)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlabel("x [mm]")
    ax.set_ylabel("z [mm]")
    ax.set_title("Full-contact fishing line: local field magnitude |E|/E0")
    cb = fig.colorbar(pcm, ax=ax, fraction=0.04, pad=0.02)
    cb.set_label("|E| / E0")
    ax.text(
        0.01,
        0.02,
        "Ideal tangent-contact peak remains mesh/contact-model sensitive",
        transform=ax.transAxes,
        fontsize=8,
        bbox={"facecolor": "white", "alpha": 0.82, "edgecolor": "none"},
    )
    savefig(fig, OUT / "07_fishing_line_reduced_field_map.svg")

    pd.DataFrame(
        [
            {
                "gap_um": spec.gap_m * 1e6,
                "line_diameter_um": spec.spacer_diameter_m * 1e6,
                "microgap_um": 0.0,
                "voltage_V": spec.voltage_V,
                "nominal_E_kV_cm": spec.nominal_field_V_m / 1e5,
                "mesh_um": spec.mesh_step_m * 1e6,
                "gas_E_over_E0_p50": float(np.percentile(values, 50.0)),
                "gas_E_over_E0_p95": float(np.percentile(values, 95.0)),
                "gas_E_over_E0_p99": float(np.percentile(values, 99.0)),
            }
        ]
    ).to_csv(OUT / "07_fishing_line_full_contact_summary.csv", index=False)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    cfg = load_config(CFG_PATH)
    make_static_maps(cfg)
    make_float_glass_relaxation(cfg)
    make_interface_source_profile(cfg)
    make_full_contact_fishing_line()
    print(f"Mariana presentation refinements written to {OUT}")


if __name__ == "__main__":
    main()
