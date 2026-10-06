#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time

import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm, TwoSlopeNorm
from matplotlib.patches import Circle, Rectangle
import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from mrpc_sim.progress import ProgressBar
from mrpc_sim.rate_loading import deposited_charge_per_event_C
from mrpc_sim.runner2d_nodal_adaptive import run_operating_point
from mrpc_sim.mesh2d import (
    build_temporal_2d_x_mesh,
    build_temporal_2d_z_mesh,
)
from mrpc_sim.scan2d import (
    config_for_point,
    expand_scan,
    load_scan_catalog,
    resolve_base_config,
)


def _json_dump(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(value, handle, indent=2, sort_keys=True)


def _portable_path(path: Path) -> str:
    resolved = path.resolve()
    try:
        return str(resolved.relative_to(REPO_ROOT))
    except ValueError:
        return str(resolved)


def _conservation(model, voltage) -> dict[str, float]:
    source, jmap = model.source_vector(voltage)
    residual = (
        model.Gff @ voltage[model.free_idx]
        + model.Gfb @ model.fixed_V
        - source[model.free_idx]
    )
    gap_currents = np.sum(
        jmap * 1e4 * model.wx[None, :] * model.depth,
        axis=1,
    )
    gv = model.G @ voltage
    bottom = np.array([model.node(0, i) for i in range(model.nx)])
    top = np.array([model.node(model.nz - 1, i) for i in range(model.nx)])
    bottom_current = float(np.sum(gv[bottom]))
    top_current = float(np.sum(gv[top]))
    scale = max(float(np.max(np.abs(gap_currents))), 1e-30)
    return {
        "max_dc_residual_A": float(np.max(np.abs(residual))),
        "max_dc_residual_rel_gap_current": float(
            np.max(np.abs(residual)) / scale
        ),
        "electrode_balance_rel": float(
            abs(bottom_current + top_current)
            / max(abs(bottom_current), abs(top_current), 1e-30)
        ),
        "gap_current_spread_rel": float(
            (np.max(gap_currents) - np.min(gap_currents))
            / max(np.mean(np.abs(gap_currents)), 1e-30)
        ),
        "bottom_electrode_current_A_per_m_depth": abs(bottom_current),
        "top_electrode_current_A_per_m_depth": abs(top_current),
        "mean_electrode_current_A_per_m_depth": float(
            0.5 * (abs(bottom_current) + abs(top_current))
        ),
    }


def _save_point_result(result, parameters: dict, run_dir: Path) -> dict:
    run_dir.mkdir(parents=True, exist_ok=True)
    model = result.model
    ex, ez, magnitude = model.field_elements(result.V)
    x_elem = 0.5 * (model.x[:-1] + model.x[1:])
    z_elem = 0.5 * (model.z[:-1] + model.z[1:])
    np.savez_compressed(
        run_dir / "equilibrium_2d.npz",
        x_nodes_m=model.x,
        z_nodes_m=model.z,
        x_elem_m=x_elem,
        z_elem_m=z_elem,
        V=result.V.reshape(model.nz, model.nx),
        Ex_elem_V_m=ex,
        Ez_elem_V_m=ez,
        E_elem_V_m=magnitude,
        region_elem=model.region_elem,
        gap_index_elem=model.gap_index_elem,
        blocked_columns=model.blocked_columns,
        spacer_shape=result.spacer_shape,
        layout=result.layout,
        point_id=result.case,
        end_time_s=result.end_time_s,
    )
    times = np.asarray(sorted(result.snapshots), dtype=float)
    potentials = np.stack(
        [result.snapshots[t].reshape(model.nz, model.nx) for t in times], axis=0
    )
    np.savez_compressed(
        run_dir / "time_snapshots_2d.npz",
        time_s=times,
        V=potentials,
        x_nodes_m=model.x,
        z_nodes_m=model.z,
        region_elem=model.region_elem,
        gap_index_elem=model.gap_index_elem,
    )
    result.history.to_csv(run_dir / "time_history_2d.csv", index=False)

    effective = np.abs(model.gap_effective_fields(result.V)) / 1e5
    active = ~model.blocked_columns
    rows = []
    for gap in range(model.n_gaps):
        for ix, x_mm in enumerate(model.x * 1e3):
            rows.append(
                {
                    "gap": gap + 1,
                    "x_mm": x_mm,
                    "effective_gap_E_kVcm": effective[gap, ix],
                    "is_blocked_column": bool(model.blocked_columns[gap, ix]),
                }
            )
    pd.DataFrame(rows).to_csv(
        run_dir / "equilibrium_gap_profiles_2d.csv", index=False
    )
    gas = model.gas_field_values(result.V) / 1e5
    _, source_j = model.source_vector(result.V)
    summary = {
        "point_id": result.case,
        **parameters,
        "end_time_s": result.end_time_s,
        "steps": max(0, len(result.history) - 1),
        "nx_nodes": model.nx,
        "nz_nodes": model.nz,
        "unknowns": model.N,
        "eff_mean_kVcm": float(np.mean(effective[active])),
        "eff_median_kVcm": float(np.median(effective[active])),
        "eff_min_kVcm": float(np.min(effective[active])),
        "eff_max_kVcm": float(np.max(effective[active])),
        "gas_p50_kVcm": float(np.percentile(gas, 50)),
        "gas_p95_kVcm": float(np.percentile(gas, 95)),
        "gas_p99_kVcm": float(np.percentile(gas, 99)),
        "gas_raw_max_kVcm": float(np.max(gas)),
        "mean_abs_avalanche_j_nAcm2": float(
            np.mean(np.abs(source_j[active])) / 1e-9
        ),
        "last_step_change_fraction": float(
            result.history.iloc[-1]["max_gap_field_change_fraction"]
        ),
        **_conservation(model, result.V),
    }
    return summary


def _gap_bounds(cfg: dict) -> list[tuple[float, float]]:
    geometry = cfg["geometry"]
    glass = float(geometry["glass_thickness_mm"])
    gap = float(geometry["gap_mm"])
    bounds, z = [], 0.0
    for plate in range(int(geometry["n_gaps"]) + 1):
        z += glass
        if plate < int(geometry["n_gaps"]):
            bounds.append((z, z + gap))
            z += gap
    return bounds


def _representative_gap_index(cfg: dict) -> int:
    return int(cfg["geometry"]["n_gaps"]) // 2


def _representative_spacer_center(cfg: dict, layout: str) -> float:
    geometry = cfg["geometry"]
    center = 0.5 * float(geometry["domain_mm"])
    if layout == "aligned":
        return center + float(geometry["aligned_offset_mm"])
    return center + float(
        geometry["stagger_offsets_mm"][_representative_gap_index(cfg)]
    )


def _plot_point(npz_path: Path, cfg: dict, parameters: dict, path: Path) -> None:
    with np.load(npz_path, allow_pickle=False) as source:
        data = {key: source[key] for key in source.files}
    gas = data["region_elem"] == 1
    field = data["E_elem_V_m"] / 1e5
    values = field[gas]
    nominal = (
        float(parameters["voltage_per_gap_V"])
        / (float(parameters["gap_mm"]) * 1e-3)
        / 1e5
    )
    lo, hi = np.percentile(values, [1, 99])
    span = max(abs(float(lo) - nominal), abs(float(hi) - nominal), 1e-6)
    norm = TwoSlopeNorm(vmin=nominal - span, vcenter=nominal, vmax=nominal + span)
    x_mm = data["x_elem_m"] * 1e3
    z_mm = data["z_elem_m"] * 1e3
    figure, axis = plt.subplots(figsize=(8.6, 4.8))
    pcm = axis.pcolormesh(
        x_mm,
        z_mm,
        np.ma.masked_where(~gas, field),
        shading="nearest",
        cmap="seismic",
        norm=norm,
    )
    gap_index = _representative_gap_index(cfg)
    z0, z1 = _gap_bounds(cfg)[gap_index]
    center = _representative_spacer_center(cfg, str(parameters["layout"]))
    shape = str(parameters["spacer_shape"])
    if shape == "disk":
        width = float(cfg["geometry"]["spacer_width_mm"])
        axis.add_patch(
            Rectangle(
                (center - width / 2, z0),
                width,
                z1 - z0,
                facecolor="0.35",
                edgecolor="0.1",
                zorder=4,
            )
        )
        halfwidth = width / 2 + 0.75
    else:
        diameter = float(cfg["temporal2d"]["fishing_line_diameter_mm"])
        axis.add_patch(
            Circle(
                (center, 0.5 * (z0 + z1)),
                diameter / 2,
                facecolor="0.35",
                edgecolor="0.1",
                zorder=4,
            )
        )
        halfwidth = diameter / 2 + 0.4
    glass = float(cfg["geometry"]["glass_thickness_mm"])
    axis.set_xlim(center - halfwidth, center + halfwidth)
    axis.set_ylim(z0 - glass, z1 + glass)
    axis.set_aspect("equal", adjustable="box")
    axis.grid(True, alpha=0.2)
    axis.set_xlabel("x [mm]")
    axis.set_ylabel("z [mm]")
    axis.set_title(
        f"{parameters['layout']} / {shape} — gap {gap_index + 1} equilibrium |E|"
    )
    colorbar = figure.colorbar(pcm, ax=axis, fraction=0.035, pad=0.03)
    colorbar.set_label("Gas |E| [kV/cm]")
    path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(path, dpi=230, bbox_inches="tight", facecolor="white")
    plt.close(figure)


def _draw_stack(ax, cfg: dict, parameters: dict, all_spacers: bool = True) -> None:
    geometry = cfg["geometry"]
    domain = float(geometry["domain_mm"])
    glass = float(geometry["glass_thickness_mm"])
    gap = float(geometry["gap_mm"])
    n_gaps = int(geometry["n_gaps"])
    z = 0.0
    for plate in range(n_gaps + 1):
        ax.axhspan(z, z + glass, color="0.88", zorder=0)
        z += glass
        if plate < n_gaps:
            z += gap

    layout = str(parameters["layout"])
    shape = str(parameters["spacer_shape"])
    center = 0.5 * domain
    if layout == "aligned":
        centers = np.full(n_gaps, center + float(geometry["aligned_offset_mm"]))
    else:
        centers = center + np.asarray(geometry["stagger_offsets_mm"], dtype=float)
    gaps = range(n_gaps) if all_spacers else [_representative_gap_index(cfg)]
    bounds = _gap_bounds(cfg)
    for gap_index in gaps:
        z0, z1 = bounds[gap_index]
        if shape == "disk":
            width = float(geometry["spacer_width_mm"])
            patch = Rectangle(
                (centers[gap_index] - width / 2, z0),
                width,
                z1 - z0,
                facecolor="0.33",
                edgecolor="0.08",
                linewidth=0.7,
                zorder=5,
            )
        else:
            diameter = float(cfg["temporal2d"]["fishing_line_diameter_mm"])
            patch = Circle(
                (centers[gap_index], 0.5 * (z0 + z1)),
                diameter / 2,
                facecolor="0.33",
                edgecolor="0.08",
                linewidth=0.7,
                zorder=5,
            )
        ax.add_patch(patch)


def _point_title(parameters: dict) -> str:
    title = (
        f"{parameters['layout']} / "
        f"{str(parameters['spacer_shape']).replace('_', ' ')}"
    )
    if "deposited_charge_model" in parameters:
        model = str(parameters["deposited_charge_model"]).replace("_", " ")
        title += f" / {model} q_dep"
    return title


def _plot_full_stack_field(
    data: dict[str, np.ndarray],
    cfg: dict,
    parameters: dict,
    path: Path,
) -> None:
    gas = data["region_elem"] == 1
    field = data["E_elem_V_m"] / 1e5
    values = field[gas]
    nominal = (
        float(parameters["voltage_per_gap_V"])
        / float(parameters["gap_mm"])
        / 100.0
    )
    lo, hi = np.percentile(values, [1, 99])
    span = max(abs(float(lo) - nominal), abs(float(hi) - nominal), 1e-6)
    norm = TwoSlopeNorm(
        vmin=nominal - span,
        vcenter=nominal,
        vmax=nominal + span,
    )
    figure, axis = plt.subplots(figsize=(12.5, 4.8))
    _draw_stack(axis, cfg, parameters)
    pcm = axis.pcolormesh(
        data["x_elem_m"] * 1e3,
        data["z_elem_m"] * 1e3,
        np.ma.masked_where(~gas, field),
        shading="nearest",
        cmap="seismic",
        norm=norm,
        zorder=2,
    )
    axis.set_xlim(0.0, float(cfg["geometry"]["domain_mm"]))
    axis.set_ylim(0.0, float(data["z_nodes_m"][-1]) * 1e3)
    axis.set_aspect("auto")
    axis.grid(True, alpha=0.2)
    axis.set_xlabel("x [mm]")
    axis.set_ylabel("z [mm]")
    axis.set_title(f"{_point_title(parameters)} — full detector-stack equilibrium field")
    colorbar = figure.colorbar(pcm, ax=axis, fraction=0.025, pad=0.02)
    colorbar.set_label("Gas |E| [kV/cm]")
    figure.savefig(path, dpi=230, bbox_inches="tight", facecolor="white")
    plt.close(figure)


def _plot_spacer_region_equal_aspect(
    data: dict[str, np.ndarray],
    cfg: dict,
    parameters: dict,
    path: Path,
) -> None:
    """Plot the complete z stack at true aspect around every spacer center."""
    geometry = cfg["geometry"]
    n_gaps = int(geometry["n_gaps"])
    domain_center = 0.5 * float(geometry["domain_mm"])
    if parameters["layout"] == "aligned":
        centers = np.full(
            n_gaps,
            domain_center + float(geometry["aligned_offset_mm"]),
        )
    else:
        centers = domain_center + np.asarray(
            geometry["stagger_offsets_mm"], dtype=float
        )
    if parameters["spacer_shape"] == "disk":
        spacer_halfwidth = 0.5 * float(geometry["spacer_width_mm"])
    else:
        spacer_halfwidth = 0.5 * float(
            cfg["temporal2d"]["fishing_line_diameter_mm"]
        )
    margin = spacer_halfwidth + 2.0
    xlim = (
        max(0.0, float(np.min(centers)) - margin),
        min(float(geometry["domain_mm"]), float(np.max(centers)) + margin),
    )
    total_z = float(data["z_nodes_m"][-1]) * 1e3
    gas = data["region_elem"] == 1
    field = data["E_elem_V_m"] / 1e5
    values = field[gas]
    nominal = (
        float(parameters["voltage_per_gap_V"])
        / float(parameters["gap_mm"])
        / 100.0
    )
    lo, hi = np.percentile(values, [1, 99])
    span = max(abs(float(lo) - nominal), abs(float(hi) - nominal), 1e-6)
    norm = TwoSlopeNorm(
        vmin=nominal - span,
        vcenter=nominal,
        vmax=nominal + span,
    )
    x_span = xlim[1] - xlim[0]
    width = min(16.0, max(6.0, 5.8 * x_span / max(total_z, 1e-9)))
    figure, axis = plt.subplots(figsize=(width, 6.2))
    _draw_stack(axis, cfg, parameters)
    pcm = axis.pcolormesh(
        data["x_elem_m"] * 1e3,
        data["z_elem_m"] * 1e3,
        np.ma.masked_where(~gas, field),
        shading="nearest",
        cmap="seismic",
        norm=norm,
        zorder=2,
    )
    axis.set_xlim(*xlim)
    axis.set_ylim(0.0, total_z)
    axis.set_aspect("equal", adjustable="box")
    axis.grid(True, alpha=0.2)
    axis.set_xlabel("x [mm]")
    axis.set_ylabel("z [mm]")
    axis.set_title(
        f"{_point_title(parameters)} — complete stack around all spacers "
        "(equal mm aspect)"
    )
    colorbar = figure.colorbar(pcm, ax=axis, fraction=0.035, pad=0.025)
    colorbar.set_label("Gas |E| [kV/cm]")
    figure.savefig(path, dpi=230, bbox_inches="tight", facecolor="white")
    plt.close(figure)


def _glass_current_components(
    data: dict[str, np.ndarray], parameters: dict
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    conductivity = 1.0 / (float(parameters["rho_ohm_cm"]) / 100.0)
    glass = data["region_elem"] == 0
    jx = np.zeros_like(data["Ex_elem_V_m"], dtype=float)
    jz = np.zeros_like(data["Ez_elem_V_m"], dtype=float)
    jx[glass] = conductivity * data["Ex_elem_V_m"][glass]
    jz[glass] = conductivity * data["Ez_elem_V_m"][glass]
    return jx, jz, np.hypot(jx, jz)


def _add_current_panel(
    axis,
    data: dict[str, np.ndarray],
    cfg: dict,
    parameters: dict,
    jx: np.ndarray,
    jz: np.ndarray,
    magnitude: np.ndarray,
    norm: LogNorm,
    zoom: bool,
):
    glass = data["region_elem"] == 0
    x_mm = data["x_elem_m"] * 1e3
    z_mm = data["z_elem_m"] * 1e3
    _draw_stack(axis, cfg, parameters, all_spacers=not zoom)
    pcm = axis.pcolormesh(
        x_mm,
        z_mm,
        np.ma.masked_where(~glass | (magnitude <= 0), magnitude),
        shading="nearest",
        cmap="viridis",
        norm=norm,
        zorder=2,
    )
    if zoom:
        gap_index = _representative_gap_index(cfg)
        z0, z1 = _gap_bounds(cfg)[gap_index]
        center = _representative_spacer_center(cfg, str(parameters["layout"]))
        if parameters["spacer_shape"] == "disk":
            halfwidth = float(cfg["geometry"]["spacer_width_mm"]) / 2 + 1.0
        else:
            halfwidth = (
                float(cfg["temporal2d"]["fishing_line_diameter_mm"]) / 2 + 0.75
            )
        glass_t = float(cfg["geometry"]["glass_thickness_mm"])
        xlim = (center - halfwidth, center + halfwidth)
        ylim = (z0 - glass_t, z1 + glass_t)
        axis.set_xlim(*xlim)
        axis.set_ylim(*ylim)
        visible_x = np.flatnonzero((x_mm >= xlim[0]) & (x_mm <= xlim[1]))
        visible_z = np.flatnonzero((z_mm >= ylim[0]) & (z_mm <= ylim[1]))
        x_step = max(1, int(np.ceil(len(visible_x) / 30)))
        z_step = max(1, int(np.ceil(len(visible_z) / 22)))
        xi = visible_x[::x_step]
        zi = visible_z[::z_step]
        jj, ii = np.meshgrid(zi, xi, indexing="ij")
        sampled = magnitude[jj, ii]
        active = (sampled > 0) & glass[jj, ii]
        axis.quiver(
            x_mm[ii][active],
            z_mm[jj][active],
            (jx[jj, ii] / np.maximum(sampled, norm.vmin))[active],
            (jz[jj, ii] / np.maximum(sampled, norm.vmin))[active],
            angles="uv",
            scale_units="inches",
            scale=7.0,
            width=0.0025,
            color="white",
            edgecolor="black",
            linewidth=0.25,
            pivot="middle",
            zorder=6,
        )
        axis.set_aspect("equal", adjustable="box")
        axis.set_title(f"Gap {gap_index + 1} spacer zoom; arrows show direction")
    else:
        axis.set_xlim(0.0, float(cfg["geometry"]["domain_mm"]))
        axis.set_ylim(0.0, float(data["z_nodes_m"][-1]) * 1e3)
        axis.set_aspect("auto")
        axis.set_title("Full detector stack")
    axis.grid(True, alpha=0.2)
    axis.set_xlabel("x [mm]")
    axis.set_ylabel("z [mm]")
    return pcm


def _plot_glass_current(
    data: dict[str, np.ndarray],
    cfg: dict,
    parameters: dict,
    full_path: Path,
    zoom_path: Path,
) -> None:
    jx, jz, magnitude = _glass_current_components(data, parameters)
    positive = magnitude[magnitude > 0]
    vmax = float(np.max(positive))
    vmin = max(float(np.min(positive)), vmax * 1e-10)
    norm = LogNorm(vmin=vmin, vmax=vmax)
    figure, axis = plt.subplots(figsize=(12.5, 4.8))
    pcm = _add_current_panel(
        axis, data, cfg, parameters, jx, jz, magnitude, norm, zoom=False
    )
    colorbar = figure.colorbar(pcm, ax=axis, fraction=0.025, pad=0.02)
    colorbar.set_label(r"Glass conductive $|\mathbf{J}|$ [A/m$^2$]")
    figure.suptitle(f"{_point_title(parameters)} — full-stack ohmic current in glass")
    figure.savefig(full_path, dpi=230, bbox_inches="tight", facecolor="white")
    plt.close(figure)

    figure, axis = plt.subplots(figsize=(7.4, 6.4))
    pcm = _add_current_panel(
        axis, data, cfg, parameters, jx, jz, magnitude, norm, zoom=True
    )
    colorbar = figure.colorbar(pcm, ax=axis, fraction=0.055, pad=0.04)
    colorbar.set_label(r"Glass conductive $|\mathbf{J}|$ [A/m$^2$]")
    figure.suptitle(
        f"{_point_title(parameters)} — local ohmic current in glass\n"
        r"$\mathbf{J}=\sigma\mathbf{E}$; logarithmic magnitude"
    )
    figure.savefig(zoom_path, dpi=230, bbox_inches="tight", facecolor="white")
    plt.close(figure)


def _plot_gap_profiles(
    profile_path: Path, cfg: dict, parameters: dict, path: Path
) -> None:
    profiles = pd.read_csv(profile_path)
    figure, axis = plt.subplots(figsize=(11.0, 5.2))
    for gap, frame in profiles.groupby("gap", sort=True):
        field = frame["effective_gap_E_kVcm"].to_numpy(copy=True)
        field[frame["is_blocked_column"].to_numpy(dtype=bool)] = np.nan
        axis.plot(frame["x_mm"], field, linewidth=1.35, label=f"Gap {gap}")
    nominal = (
        float(parameters["voltage_per_gap_V"])
        / float(parameters["gap_mm"])
        / 100.0
    )
    axis.axhline(nominal, color="black", linestyle="--", linewidth=1.0, label="Nominal")
    axis.grid(True, alpha=0.28)
    axis.set_xlim(0.0, float(cfg["geometry"]["domain_mm"]))
    axis.set_xlabel("x [mm]")
    axis.set_ylabel("Effective gap |E| [kV/cm]")
    axis.ticklabel_format(axis="y", style="plain", useOffset=False)
    axis.set_title(f"{_point_title(parameters)} — equilibrium field by gas gap")
    axis.legend()
    figure.savefig(path, dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(figure)


def _plot_time_diagnostics(history_path: Path, parameters: dict, path: Path) -> None:
    history = pd.read_csv(history_path)
    t = history["time_s"].to_numpy()
    mean = history["mean_effective_gap_E_kVcm"].to_numpy()
    median = history["median_effective_gap_E_kVcm"].to_numpy()
    std = history["std_effective_gap_E_kVcm"].to_numpy()
    figure, axes = plt.subplots(2, 1, figsize=(10.5, 8.0), sharex=True)
    axes[0].plot(t, mean, label="Spatial mean", linewidth=1.4)
    axes[0].plot(t, median, label="Spatial median", linewidth=1.4)
    axes[0].fill_between(t, mean - std, mean + std, alpha=0.22, label="Mean ± std")
    axes[0].set_ylabel("Effective gap |E| [kV/cm]")
    axes[0].legend()
    axes[1].plot(t, history["mean_abs_j_nAcm2"], color="tab:orange", linewidth=1.4)
    if np.all(history["mean_abs_j_nAcm2"] > 0):
        axes[1].set_yscale("log")
    axes[1].set_ylabel(r"Mean avalanche |j| [nA/cm$^2$]")
    axes[1].set_xlabel("Physical time [s]")
    positive_t = t[t > 0]
    if len(positive_t):
        axes[1].set_xscale("symlog", linthresh=float(np.min(positive_t)))
        axes[1].set_xlim(0.0, float(np.max(t)))
    for axis in axes:
        axis.grid(True, which="both", alpha=0.28)
    figure.suptitle(f"{_point_title(parameters)} — temporal diagnostics")
    figure.savefig(path, dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(figure)


def _plot_point_suite(
    run_dir: Path,
    cfg: dict,
    parameters: dict,
    point_figures: Path,
    point_id: str,
) -> list[Path]:
    with np.load(run_dir / "equilibrium_2d.npz", allow_pickle=False) as source:
        data = {key: source[key] for key in source.files}
    outputs = [
        point_figures / f"{point_id}_representative_gap_field.png",
        point_figures / f"{point_id}_full_stack_field.png",
        point_figures / f"{point_id}_spacer_region_full_stack_equal_aspect.png",
        point_figures / f"{point_id}_glass_current_full_stack.png",
        point_figures / f"{point_id}_glass_current_spacer_zoom.png",
        point_figures / f"{point_id}_field_profiles_by_gap.png",
        point_figures / f"{point_id}_time_diagnostics.png",
    ]
    legacy = point_figures / f"{point_id}_glass_current_full_and_zoom.png"
    legacy.unlink(missing_ok=True)
    _plot_point(run_dir / "equilibrium_2d.npz", cfg, parameters, outputs[0])
    _plot_full_stack_field(data, cfg, parameters, outputs[1])
    _plot_spacer_region_equal_aspect(data, cfg, parameters, outputs[2])
    _plot_glass_current(data, cfg, parameters, outputs[3], outputs[4])
    _plot_gap_profiles(
        run_dir / "equilibrium_gap_profiles_2d.csv", cfg, parameters, outputs[5]
    )
    _plot_time_diagnostics(run_dir / "time_history_2d.csv", parameters, outputs[6])
    return outputs


def _plot_layout_comparisons(
    points_root: Path,
    points: list[dict],
    base_cfg: dict,
    figures_root: Path,
) -> list[Path]:
    grouped: dict[str, dict[str, dict]] = {}
    for point in points:
        parameters = point["parameters"]
        key = json.dumps(
            {name: value for name, value in parameters.items() if name != "layout"},
            sort_keys=True,
        )
        grouped.setdefault(key, {})[str(parameters["layout"])] = point

    outputs = []
    comparison_root = figures_root / "comparisons"
    for layouts in grouped.values():
        if set(layouts) != {"aligned", "staggered"}:
            continue
        records = {}
        for layout in ("aligned", "staggered"):
            point = layouts[layout]
            run_dir = points_root / point["point_id"]
            if not (run_dir / "equilibrium_2d.npz").is_file():
                break
            with np.load(run_dir / "equilibrium_2d.npz", allow_pickle=False) as source:
                data = {name: source[name] for name in source.files}
            records[layout] = (point, data)
        if len(records) != 2:
            continue

        parameters = records["aligned"][0]["parameters"]
        cfg = config_for_point(base_cfg, parameters)
        nominal = (
            float(parameters["voltage_per_gap_V"])
            / float(parameters["gap_mm"])
            / 100.0
        )
        gas_values = np.concatenate(
            [
                data["E_elem_V_m"][data["region_elem"] == 1] / 1e5
                for _, data in records.values()
            ]
        )
        lo, hi = np.percentile(gas_values, [1, 99])
        span = max(abs(float(lo) - nominal), abs(float(hi) - nominal), 1e-6)
        field_norm = TwoSlopeNorm(
            vmin=nominal - span,
            vcenter=nominal,
            vmax=nominal + span,
        )
        figure, axes = plt.subplots(1, 2, figsize=(14.0, 4.8), sharey=True)
        for axis, layout in zip(axes, ("aligned", "staggered")):
            point, data = records[layout]
            point_parameters = point["parameters"]
            gas = data["region_elem"] == 1
            _draw_stack(axis, cfg, point_parameters)
            pcm = axis.pcolormesh(
                data["x_elem_m"] * 1e3,
                data["z_elem_m"] * 1e3,
                np.ma.masked_where(~gas, data["E_elem_V_m"] / 1e5),
                shading="nearest",
                cmap="seismic",
                norm=field_norm,
                zorder=2,
            )
            axis.set_xlim(0.0, float(cfg["geometry"]["domain_mm"]))
            axis.set_ylim(0.0, float(data["z_nodes_m"][-1]) * 1e3)
            axis.set_aspect("auto")
            axis.grid(True, alpha=0.2)
            axis.set_xlabel("x [mm]")
            axis.set_ylabel("z [mm]")
            axis.set_title(layout.capitalize())
        colorbar = figure.colorbar(pcm, ax=axes, fraction=0.025, pad=0.02)
        colorbar.set_label("Gas |E| [kV/cm]")
        figure.suptitle("Aligned versus staggered — full detector-stack equilibrium field")
        pair = f"{layouts['aligned']['point_id']}_{layouts['staggered']['point_id']}"
        field_path = comparison_root / f"{pair}_full_stack_field.png"
        field_path.parent.mkdir(parents=True, exist_ok=True)
        figure.savefig(field_path, dpi=230, bbox_inches="tight", facecolor="white")
        plt.close(figure)
        outputs.append(field_path)

        currents = {}
        positive = []
        for layout, (point, data) in records.items():
            components = _glass_current_components(data, point["parameters"])
            currents[layout] = components
            positive.append(components[2][components[2] > 0])
        current_values = np.concatenate(positive)
        current_max = float(np.max(current_values))
        current_norm = LogNorm(
            vmin=max(float(np.min(current_values)), current_max * 1e-10),
            vmax=current_max,
        )
        figure, axes = plt.subplots(1, 2, figsize=(10.8, 5.8), sharey=True)
        for axis, layout in zip(axes, ("aligned", "staggered")):
            point, data = records[layout]
            jx, jz, magnitude = currents[layout]
            pcm = _add_current_panel(
                axis,
                data,
                cfg,
                point["parameters"],
                jx,
                jz,
                magnitude,
                current_norm,
                zoom=True,
            )
            axis.set_title(f"{layout.capitalize()} — arrows show direction")
        colorbar = figure.colorbar(pcm, ax=axes, fraction=0.035, pad=0.03)
        colorbar.set_label(r"Glass conductive $|\mathbf{J}|$ [A/m$^2$]")
        figure.suptitle(
            "Aligned versus staggered — representative-gap glass current zoom\n"
            r"Shared logarithmic scale; $\mathbf{J}=\sigma\mathbf{E}$"
        )
        current_path = comparison_root / f"{pair}_glass_current_zoom.png"
        figure.savefig(current_path, dpi=230, bbox_inches="tight", facecolor="white")
        plt.close(figure)
        outputs.append(current_path)
    return outputs


def _group_label(columns: list[str], key) -> str:
    if not columns:
        return "scan"
    values = key if isinstance(key, tuple) else (key,)
    return ", ".join(f"{name}={value:g}" if isinstance(value, float) else f"{name}={value}" for name, value in zip(columns, values))


def _plot_responses(summary: pd.DataFrame, definition: dict, figures: Path) -> None:
    axes = definition.get("axes", {})
    coupled = definition.get("coupled_axes", {})
    all_axes = {**axes, **coupled}
    numeric_axes = [
        name
        for name, values in all_axes.items()
        if all(isinstance(value, (int, float)) and not isinstance(value, bool) for value in values)
    ]
    metrics = (
        ("eff_median_kVcm", "Median effective gap |E| [kV/cm]"),
        ("gas_p99_kVcm", "Gas-field P99 [kV/cm]"),
    )
    for axis_name in numeric_axes:
        group_columns = [name for name in axes if name != axis_name]
        if axis_name not in coupled:
            group_columns.extend(coupled)
        figure, plot_axes = plt.subplots(2, 1, figsize=(9.2, 8.2), sharex=True)
        grouped = (
            summary.groupby(group_columns, dropna=False, sort=False)
            if group_columns
            else [((), summary)]
        )
        groups = list(grouped)
        for metric_axis, (metric, ylabel) in zip(plot_axes, metrics):
            for key, group in groups:
                ordered = group.sort_values(axis_name)
                metric_axis.plot(
                    ordered[axis_name],
                    ordered[metric],
                    "o-",
                    linewidth=1.3,
                    markersize=4,
                    label=_group_label(group_columns, key),
                )
            values = np.asarray(all_axes[axis_name], dtype=float)
            if np.all(values > 0) and np.max(values) / np.min(values) >= 100:
                metric_axis.set_xscale("log")
            metric_axis.grid(True, alpha=0.28)
            metric_axis.set_ylabel(ylabel)
        plot_axes[-1].set_xlabel(axis_name)
        if groups and len(groups) <= 18:
            plot_axes[0].legend(fontsize=7, ncol=2)
        figure.suptitle(f"{definition['description']}\nResponse versus {axis_name}")
        figure.savefig(
            figures / f"response_vs_{axis_name}.png",
            dpi=220,
            bbox_inches="tight",
            facecolor="white",
        )
        plt.close(figure)


def _selected_charge_model_names(points: list[dict]) -> list[str]:
    return list(
        dict.fromkeys(
            point["parameters"].get("deposited_charge_model")
            for point in points
            if "deposited_charge_model" in point["parameters"]
        )
    )


def _plot_deposited_charge_models(
    definition: dict,
    points: list[dict],
    base_cfg: dict,
    figures: Path,
) -> Path | None:
    """Compare selected closures against absolute effective field.

    Relative-field closures need a reference nominal field to be drawn on an
    absolute-E axis.  For multi-HV charge-model scans the reference voltage is
    selected explicitly in the analysis block; the ALICE closure itself is
    invariant under that choice because it is tabulated directly in kV/cm.
    """

    model_names = _selected_charge_model_names(points)
    if not model_names:
        return None

    analysis = definition.get("analysis", {})
    field_min = float(analysis.get("charge_curve_E_kVcm_min", 0.0))
    field_max = float(analysis.get("charge_curve_E_kVcm_max", 150.0))
    samples = int(analysis.get("charge_curve_samples", 501))
    if field_min < 0.0 or field_max <= field_min or samples < 2:
        raise ValueError("Invalid deposited-charge curve sampling configuration.")

    available_voltages = sorted(
        {
            float(point["parameters"]["voltage_per_gap_V"])
            for point in points
            if "voltage_per_gap_V" in point["parameters"]
        }
    )
    if not available_voltages:
        return None
    requested_reference_V = float(
        analysis.get(
            "charge_curve_reference_voltage_per_gap_V",
            available_voltages[len(available_voltages) // 2],
        )
    )
    reference_V = min(
        available_voltages,
        key=lambda value: abs(value - requested_reference_V),
    )

    field_kVcm = np.linspace(field_min, field_max, samples)
    figure, axis = plt.subplots(figsize=(9.2, 5.8))
    reference_nominal_kVcm = None
    for model_name in model_names:
        candidates = [
            point["parameters"]
            for point in points
            if point["parameters"].get("deposited_charge_model") == model_name
            and np.isclose(
                float(point["parameters"]["voltage_per_gap_V"]),
                reference_V,
            )
        ]
        if not candidates:
            continue
        parameters = candidates[0]
        cfg = config_for_point(base_cfg, parameters)
        nominal_kVcm = (
            float(parameters["voltage_per_gap_V"])
            / float(parameters["gap_mm"])
            / 100.0
        )
        reference_nominal_kVcm = nominal_kVcm
        ratio = field_kVcm / nominal_kVcm
        q_pC = deposited_charge_per_event_C(ratio, cfg) * 1e12
        axis.plot(
            field_kVcm,
            q_pC,
            linewidth=2.0,
            label=str(model_name).replace("_", " "),
        )

    experimental_E = np.asarray(
        analysis.get("experimental_E_kVcm", []),
        dtype=float,
    )
    experimental_q = np.asarray(
        analysis.get("experimental_q_pC_per_gap", []),
        dtype=float,
    )
    if (
        experimental_E.ndim == 1
        and experimental_q.ndim == 1
        and len(experimental_E) == len(experimental_q)
        and len(experimental_E)
    ):
        axis.scatter(
            experimental_E,
            experimental_q,
            marker="x",
            s=55,
            linewidths=1.8,
            label="ALICE digitized data / 10 gaps",
            zorder=5,
        )

    if reference_nominal_kVcm is not None:
        axis.axvline(
            reference_nominal_kVcm,
            color="black",
            linestyle="--",
            linewidth=1.0,
            label=(
                "Reference nominal field "
                f"({reference_nominal_kVcm:g} kV/cm)"
            ),
        )
    axis.set_xlabel(r"Absolute effective gap field $|E_{\rm eff}|$ [kV/cm]")
    axis.set_ylabel(r"Deposited charge $q_{\rm dep}$ [pC/event/gap]")
    axis.set_title(
        "Deposited-charge closures versus absolute field\n"
        "Relative-field closures shown at the configured reference nominal HV"
    )
    axis.grid(True, alpha=0.3)
    axis.legend()
    path = figures / "deposited_charge_models_q_vs_E.png"
    figure.savefig(path, dpi=230, bbox_inches="tight", facecolor="white")
    plt.close(figure)
    return path


def _plot_nominal_charge_vs_hv(
    definition: dict,
    points: list[dict],
    base_cfg: dict,
    figures: Path,
) -> Path | None:
    """Plot q_dep(E0) at each HV point for every selected closure."""

    model_names = _selected_charge_model_names(points)
    all_axes = {
        **definition.get("axes", {}),
        **definition.get("coupled_axes", {}),
    }
    if not model_names or "voltage_per_gap_V" not in all_axes:
        return None

    figure, axis = plt.subplots(figsize=(9.2, 5.8))
    for model_name in model_names:
        model_points = [
            point["parameters"]
            for point in points
            if point["parameters"].get("deposited_charge_model") == model_name
        ]
        model_points.sort(key=lambda p: float(p["voltage_per_gap_V"]))
        if not model_points:
            continue
        voltage_kV = []
        q_nominal_pC = []
        for parameters in model_points:
            cfg = config_for_point(base_cfg, parameters)
            voltage_kV.append(float(parameters["voltage_per_gap_V"]) / 1000.0)
            q_nominal_pC.append(
                float(
                    deposited_charge_per_event_C(
                        np.asarray([1.0]),
                        cfg,
                    )[0]
                )
                * 1e12
            )
        axis.plot(
            voltage_kV,
            q_nominal_pC,
            "o-",
            linewidth=1.6,
            markersize=4.5,
            label=str(model_name).replace("_", " "),
        )

    analysis = definition.get("analysis", {})
    experimental_E = np.asarray(
        analysis.get("experimental_E_kVcm", []),
        dtype=float,
    )
    experimental_q = np.asarray(
        analysis.get("experimental_q_pC_per_gap", []),
        dtype=float,
    )
    if (
        experimental_E.ndim == 1
        and experimental_q.ndim == 1
        and len(experimental_E) == len(experimental_q)
        and len(experimental_E)
    ):
        gap_mm = float(points[0]["parameters"]["gap_mm"])
        experimental_voltage_kV = experimental_E * gap_mm / 10.0
        axis.scatter(
            experimental_voltage_kV,
            experimental_q,
            marker="x",
            s=55,
            linewidths=1.8,
            label="ALICE digitized data / 10 gaps",
            zorder=5,
        )

    axis.set_xlabel("Nominal voltage per gap [kV]")
    axis.set_ylabel(r"$q_{\rm dep}(E_0)$ [pC/event/gap]")
    axis.set_title(
        "Deposited charge evaluated at each nominal HV\n"
        r"Each simulation starts at $E/E_0=1$ before rate loading"
    )
    axis.grid(True, alpha=0.3)
    axis.legend()
    path = figures / "deposited_charge_models_nominal_vs_hv.png"
    figure.savefig(path, dpi=230, bbox_inches="tight", facecolor="white")
    plt.close(figure)
    return path

def _spatial_field_distribution_metrics(
    data: dict[str, np.ndarray],
    cfg: dict,
    parameters: dict,
    analysis: dict,
) -> dict[str, float]:
    """Summarize |E| far from and close to spacers without signed averaging."""
    geometry = cfg["geometry"]
    n_gaps = int(geometry["n_gaps"])
    domain_center = 0.5 * float(geometry["domain_mm"])
    if parameters["layout"] == "aligned":
        centers = np.full(
            n_gaps,
            domain_center + float(geometry["aligned_offset_mm"]),
        )
    else:
        centers = domain_center + np.asarray(
            geometry["stagger_offsets_mm"], dtype=float
        )
    if parameters["spacer_shape"] == "disk":
        spacer_radius = 0.5 * float(geometry["spacer_width_mm"])
    else:
        spacer_radius = 0.5 * float(
            cfg["temporal2d"]["fishing_line_diameter_mm"]
        )
    near_cut = spacer_radius + float(
        analysis.get("near_spacer_margin_mm", 1.0)
    )
    far_cut = spacer_radius + float(
        analysis.get("far_from_all_spacers_margin_mm", 5.0)
    )

    field = data["E_elem_V_m"] / 1e5
    gas = data["region_elem"] == 1
    x_mm = data["x_elem_m"] * 1e3
    x_grid = np.broadcast_to(x_mm[None, :], gas.shape)
    distance_from_all = np.min(
        np.abs(x_grid[..., None] - centers[None, None, :]), axis=2
    )
    relevant_distance = np.full_like(field, np.inf, dtype=float)
    for gap_index, center in enumerate(centers):
        in_gap = gas & (data["gap_index_elem"] == gap_index)
        relevant_distance[in_gap] = np.abs(x_grid[in_gap] - center)

    far_values = field[gas & (distance_from_all >= far_cut)]
    near_values = field[gas & (relevant_distance <= near_cut)]
    if not len(far_values) or not len(near_values):
        raise ValueError(
            "Far/near spacer analysis selected no gas cells; adjust analysis margins."
        )
    nominal = (
        float(parameters["voltage_per_gap_V"])
        / float(parameters["gap_mm"])
        / 100.0
    )
    relative_abs_deviation = 100.0 * np.abs(near_values / nominal - 1.0)
    far_p05, far_p50, far_p95 = np.percentile(far_values, [5, 50, 95])
    near_p01, near_p05, near_p50, near_p95, near_p99 = np.percentile(
        near_values, [1, 5, 50, 95, 99]
    )
    return {
        "nominal_E_kVcm": nominal,
        "total_stack_HV_kV": (
            float(parameters["voltage_per_gap_V"]) * n_gaps / 1000.0
        ),
        "far_field_E_p05_kVcm": float(far_p05),
        "far_field_E_p50_kVcm": float(far_p50),
        "far_field_E_p95_kVcm": float(far_p95),
        "near_spacer_E_p01_kVcm": float(near_p01),
        "near_spacer_E_p05_kVcm": float(near_p05),
        "near_spacer_E_p50_kVcm": float(near_p50),
        "near_spacer_E_p95_kVcm": float(near_p95),
        "near_spacer_E_p99_kVcm": float(near_p99),
        "near_spacer_abs_deviation_p50_pct": float(
            np.percentile(relative_abs_deviation, 50)
        ),
        "near_spacer_abs_deviation_p95_pct": float(
            np.percentile(relative_abs_deviation, 95)
        ),
        "near_spacer_relative_rms_pct": float(
            100.0 * np.sqrt(np.mean((near_values / nominal - 1.0) ** 2))
        ),
        "near_spacer_cutoff_mm": near_cut,
        "far_from_all_spacers_cutoff_mm": far_cut,
    }


def _plot_field_distributions_vs_nominal(
    summary: pd.DataFrame, definition: dict, figures: Path
) -> Path | None:
    all_axes = {
        **definition.get("axes", {}),
        **definition.get("coupled_axes", {}),
    }
    if (
        "voltage_per_gap_V" not in all_axes
        or summary["nominal_E_kVcm"].nunique() < 2
    ):
        return None
    group_columns = [
        name
        for name in all_axes
        if name not in {"voltage_per_gap_V", "gap_mm"}
    ]
    grouped = (
        summary.groupby(group_columns, dropna=False, sort=False)
        if group_columns
        else [((), summary)]
    )
    groups = list(grouped)
    figure, axes = plt.subplots(3, 1, figsize=(9.5, 12.0), sharex=True)
    for key, group in groups:
        ordered = group.sort_values("nominal_E_kVcm")
        x = ordered["nominal_E_kVcm"].to_numpy()
        label = _group_label(group_columns, key)
        line = axes[0].plot(
            x,
            ordered["far_field_E_p50_kVcm"],
            "o-",
            linewidth=1.5,
            label=label,
        )[0]
        color = line.get_color()
        axes[0].fill_between(
            x,
            ordered["far_field_E_p05_kVcm"],
            ordered["far_field_E_p95_kVcm"],
            color=color,
            alpha=0.18,
        )
        axes[1].plot(
            x,
            ordered["near_spacer_E_p50_kVcm"],
            "o-",
            color=color,
            linewidth=1.5,
            label=label,
        )
        axes[1].fill_between(
            x,
            ordered["near_spacer_E_p01_kVcm"],
            ordered["near_spacer_E_p99_kVcm"],
            color=color,
            alpha=0.10,
        )
        axes[1].fill_between(
            x,
            ordered["near_spacer_E_p05_kVcm"],
            ordered["near_spacer_E_p95_kVcm"],
            color=color,
            alpha=0.24,
        )
        axes[2].plot(
            x,
            ordered["near_spacer_relative_rms_pct"],
            "o-",
            color=color,
            linewidth=1.5,
            label=f"{label} RMS",
        )
        axes[2].plot(
            x,
            ordered["near_spacer_abs_deviation_p95_pct"],
            "s--",
            color=color,
            linewidth=1.2,
            label=f"{label} P95 |deviation|",
        )

    nominal = summary["nominal_E_kVcm"].to_numpy()
    reference = np.linspace(float(np.min(nominal)), float(np.max(nominal)), 100)
    axes[0].plot(reference, reference, "k--", linewidth=1.0, label="Ideal E = E0")
    axes[1].plot(reference, reference, "k--", linewidth=1.0, label="Nominal E0")
    axes[0].set_ylabel("Far-field |E| [kV/cm]")
    axes[0].set_title("Far from every spacer: median with P05–P95 band")
    axes[1].set_ylabel("Near-spacer |E| [kV/cm]")
    axes[1].set_title(
        "Near spacers: |E| median; dark P05–P95 and light P01–P99 bands"
    )
    axes[2].set_ylabel("Near-spacer deviation from E0 [%]")
    axes[2].set_xlabel("Nominal field E0 [kV/cm]")
    axes[2].set_title("RMS and P95 absolute local deviation")
    for axis in axes:
        axis.grid(True, alpha=0.28)
        axis.legend(fontsize=7, ncol=2)
    near = float(summary["near_spacer_cutoff_mm"].iloc[0])
    far = float(summary["far_from_all_spacers_cutoff_mm"].iloc[0])
    figure.suptitle(
        f"{definition['description']}\n"
        f"Near: distance ≤ {near:g} mm from its gap spacer; "
        f"far: distance ≥ {far:g} mm from every spacer center"
    )
    path = figures / "field_distribution_vs_nominal.png"
    figure.savefig(path, dpi=230, bbox_inches="tight", facecolor="white")
    plt.close(figure)
    return path


def _plot_noise_response(
    summary: pd.DataFrame, definition: dict, figures: Path
) -> Path | None:
    all_axes = {
        **definition.get("axes", {}),
        **definition.get("coupled_axes", {}),
    }
    if "noise_rate_Hz_cm2" not in all_axes:
        return None
    group_columns = [
        name
        for name in all_axes
        if name not in {"noise_rate_Hz_cm2", "rate_Hz_cm2"}
    ]
    grouped = (
        summary.groupby(group_columns, dropna=False, sort=False)
        if group_columns
        else [((), summary)]
    )
    figure, axes = plt.subplots(3, 1, figsize=(9.2, 10.8), sharex=True)
    for key, group in grouped:
        ordered = group.sort_values("noise_rate_Hz_cm2")
        x = ordered["noise_rate_Hz_cm2"]
        label = _group_label(group_columns, key)
        line = axes[0].plot(
            x,
            ordered["eff_median_kVcm"],
            "o-",
            linewidth=1.5,
            label=label,
        )[0]
        color = line.get_color()
        axes[1].plot(
            x,
            ordered["mean_abs_avalanche_j_nAcm2"],
            "o-",
            color=color,
            linewidth=1.5,
            label=label,
        )
        axes[2].plot(
            x,
            ordered["mean_electrode_current_A_per_m_depth"] * 1e6,
            "o-",
            color=color,
            linewidth=1.5,
            label=label,
        )
    axes[0].set_ylabel("Median effective gap |E| [kV/cm]")
    axes[1].set_ylabel(r"Mean modeled avalanche |j| [nA/cm$^2$]")
    axes[2].set_ylabel(r"Mean electrode current [$\mu$A/m depth]")
    axes[2].set_xlabel(r"RPC dark-count rate [Hz/cm$^2$]")
    for axis in axes:
        axis.grid(True, alpha=0.28)
        axis.legend()
    figure.suptitle(
        f"{definition['description']}\n"
        "Noise events use the same uniform avalanche-charge law as incident events"
    )
    path = figures / "noise_rate_response.png"
    figure.savefig(path, dpi=230, bbox_inches="tight", facecolor="white")
    plt.close(figure)
    return path


def _format_values(values) -> str:
    return ", ".join(str(value) for value in values)


def _print_execution_plan(
    scan: str,
    definition: dict,
    points: list[dict],
    base_cfg: dict,
    end_time_s: float,
    out: Path,
) -> None:
    print("\nPHYSICAL PHASE SPACE")
    print(f"  scan: {scan}")
    if definition.get("display_name"):
        print(f"  name: {definition['display_name']}")
    print(f"  description: {definition['description']}")
    print(f"  selected points: {len(points)}")
    print(f"  base configuration: {definition.get('base_config', 'default.json')}")
    geometry = base_cfg["geometry"]
    print(
        "  detector stack: "
        f"{geometry['n_gaps']} gas gaps / "
        f"{int(geometry['n_gaps']) + 1} glass plates / "
        f"{geometry['domain_mm']} mm lateral domain"
    )
    print("  fixed variables:")
    for name, value in definition.get("fixed", {}).items():
        print(f"    {name}: {value}")
    print("  independent loop axes (Cartesian product):")
    axes = definition.get("axes", {})
    if axes:
        for name, values in axes.items():
            print(f"    {name}: [{_format_values(values)}]")
    else:
        print("    none")
    print("  coupled loop axes (values move together by position):")
    coupled = definition.get("coupled_axes", {})
    if coupled:
        for name, values in coupled.items():
            print(f"    {name}: [{_format_values(values)}]")
    else:
        print("    none")

    fields = sorted(
        {
            float(point["parameters"]["voltage_per_gap_V"])
            / float(point["parameters"]["gap_mm"])
            / 100.0
            for point in points
        }
    )
    total_hv = sorted(
        {
            float(point["parameters"]["voltage_per_gap_V"])
            * int(geometry["n_gaps"])
            / 1000.0
            for point in points
        }
    )
    print(f"  derived nominal E [kV/cm]: [{_format_values(fields)}]")
    print(f"  derived total stack HV [kV]: [{_format_values(total_hv)}]")

    mesh_records = []
    mesh_settings = []
    newton_settings = []
    adaptive_settings = []
    for point in points:
        parameters = point["parameters"]
        cfg = config_for_point(base_cfg, parameters)
        shape = str(parameters["spacer_shape"])
        layout = str(parameters["layout"])
        x_nodes, _, dx = build_temporal_2d_x_mesh(cfg, layout, shape)
        z_nodes, _, dz = build_temporal_2d_z_mesh(cfg, shape)
        mesh_records.append(
            (
                len(x_nodes),
                len(z_nodes),
                len(x_nodes) * len(z_nodes),
                float(np.min(dx)) * 1e3,
                float(np.max(dx)) * 1e3,
                float(np.min(dz)) * 1e3,
                float(np.max(dz)) * 1e3,
            )
        )
        if cfg["temporal2d"]["mesh"] not in mesh_settings:
            mesh_settings.append(cfg["temporal2d"]["mesh"])
        if cfg["temporal2d"]["newton"] not in newton_settings:
            newton_settings.append(cfg["temporal2d"]["newton"])
        if cfg["temporal2d"]["adaptive_time"] not in adaptive_settings:
            adaptive_settings.append(cfg["temporal2d"]["adaptive_time"])

    nx = [record[0] for record in mesh_records]
    nz = [record[1] for record in mesh_records]
    unknowns = [record[2] for record in mesh_records]
    dx_min = min(record[3] for record in mesh_records)
    dx_max = max(record[4] for record in mesh_records)
    dz_min = min(record[5] for record in mesh_records)
    dz_max = max(record[6] for record in mesh_records)
    print("\nRUNTIME / NUMERICAL SETUP")
    print(f"  physical integration endpoint per point: {end_time_s:g} s")
    print(f"  temporal mesh target sets: {len(mesh_settings)}")
    for index, settings in enumerate(mesh_settings, start=1):
        prefix = f"    set {index}: " if len(mesh_settings) > 1 else "    "
        print(prefix + json.dumps(settings, sort_keys=True))
    print(f"  actual x nodes per point: {min(nx)}–{max(nx)}")
    print(f"  actual z nodes per point: {min(nz)}–{max(nz)}")
    print(f"  actual lateral cell widths dx: {dx_min:g}–{dx_max:g} mm")
    print(f"  actual vertical cell heights dz: {dz_min:g}–{dz_max:g} mm")
    print(f"  nodal unknowns per point: {min(unknowns):,}–{max(unknowns):,}")
    print(f"  sum of point unknown counts: {sum(unknowns):,}")
    print("  Newton solver settings:")
    for settings in newton_settings:
        print("    " + json.dumps(settings, sort_keys=True))
    print("  adaptive timestep settings:")
    for settings in adaptive_settings:
        print("    " + json.dumps(settings, sort_keys=True))
    print(f"  output directory: {out}")
    print(
        "  runtime note: wall time cannot be inferred reliably from node count "
        "alone; it also depends on accepted timesteps and Newton iterations."
    )


def _confirm_execution() -> bool:
    try:
        answer = input("\nProceed? [Y/n] ").strip().lower()
    except EOFError:
        print("\nNo interactive input available; aborting.")
        return False
    return answer in {"", "y", "yes"}


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run a named configurable true-2D MRPC parameter scan."
    )
    parser.add_argument("scan", nargs="?", help="scan label from the catalog")
    parser.add_argument(
        "--definitions", default=REPO_ROOT / "configs/parameter_scans.json"
    )
    parser.add_argument("--out-root", default=REPO_ROOT / "results/scans")
    parser.add_argument("--list", action="store_true", help="list scan labels")
    parser.add_argument("--dry-run", action="store_true", help="print points only")
    parser.add_argument(
        "--ask-for-confirm",
        action="store_true",
        help="show physical/runtime phase space and ask Y/n before solving",
    )
    parser.add_argument("--force", action="store_true", help="rerun completed points")
    parser.add_argument("--limit", type=int, help="run only the first N points")
    parser.add_argument(
        "--end-time-s",
        type=float,
        help="override configured end time (primarily for smoke tests)",
    )
    args = parser.parse_args()

    definitions_path = Path(args.definitions)
    catalog = load_scan_catalog(definitions_path)
    if args.list:
        for label, definition in catalog["scans"].items():
            _, points = expand_scan(catalog, label)
            print(f"{label}: {len(points)} points — {definition['description']}")
        return
    if not args.scan:
        parser.error("provide a scan label or use --list")

    definition, points = expand_scan(catalog, args.scan)
    if args.limit is not None:
        if args.limit <= 0:
            parser.error("--limit must be positive")
        points = points[: args.limit]
    end_time_s = float(
        args.end_time_s if args.end_time_s is not None else definition["end_time_s"]
    )
    base_path, base_cfg = resolve_base_config(definitions_path, definition)
    base_config_id = _portable_path(base_path)
    out = Path(args.out_root) / args.scan
    data_root = out / "data"
    points_root = data_root / "points"
    figures_root = out / "figures"
    point_figures = figures_root / "points"

    point_table = pd.DataFrame(
        [{"point_id": point["point_id"], **point["parameters"]} for point in points]
    )
    if args.dry_run:
        print(point_table.to_string(index=False))
        print(f"{len(points)} points; output: {out}")
        return
    if args.ask_for_confirm:
        _print_execution_plan(
            args.scan,
            definition,
            points,
            base_cfg,
            end_time_s,
            out,
        )
        if not _confirm_execution():
            print("Simulation aborted; no scan points were solved.")
            return

    data_root.mkdir(parents=True, exist_ok=True)
    figures_root.mkdir(parents=True, exist_ok=True)
    point_table.to_csv(data_root / "scan_points.csv", index=False)
    _json_dump(
        data_root / "scan_definition_snapshot.json",
        {
            "label": args.scan,
            "base_config": base_config_id,
            **definition,
            "resolved_end_time_s": end_time_s,
        },
    )

    bar = ProgressBar(f"2D scan {args.scan}")
    summaries = []
    written_figures = []
    total = len(points)
    for completed, point in enumerate(points):
        point_id = point["point_id"]
        parameters = point["parameters"]
        cfg = config_for_point(base_cfg, parameters)
        run_dir = points_root / point_id
        spec = {
            "scan": args.scan,
            "base_config": base_config_id,
            "parameters": parameters,
            "end_time_s": end_time_s,
        }
        spec_path = run_dir / "point_spec.json"
        summary_path = run_dir / "point_summary.json"
        complete = False
        if not args.force and spec_path.is_file() and summary_path.is_file():
            with spec_path.open(encoding="utf-8") as handle:
                old_spec = json.load(handle)
            complete = old_spec == spec and (run_dir / "equilibrium_2d.npz").is_file()

        if complete:
            with summary_path.open(encoding="utf-8") as handle:
                summary = json.load(handle)
            bar.update((completed + 1) / total, f"{point_id} resumed")
        else:
            start = time.perf_counter()

            def report(fraction, base=completed, label=point_id):
                bar.update((base + fraction) / total, label)

            result = run_operating_point(
                cfg,
                point_id=point_id,
                label=f"{args.scan}/{point_id}",
                rho_ohm_cm=float(parameters["rho_ohm_cm"]),
                rate_hz_cm2=float(parameters["rate_Hz_cm2"]),
                layout=str(parameters["layout"]),
                shape=str(parameters["spacer_shape"]),
                end_time_s=end_time_s,
                progress=report,
            )
            summary = _save_point_result(result, parameters, run_dir)
            summary["runtime_s"] = time.perf_counter() - start
            _json_dump(spec_path, spec)
            _json_dump(run_dir / "resolved_config.json", cfg)

        with np.load(run_dir / "equilibrium_2d.npz", allow_pickle=False) as source:
            equilibrium_data = {name: source[name] for name in source.files}
        summary.update(
            _spatial_field_distribution_metrics(
                equilibrium_data,
                cfg,
                parameters,
                definition.get("analysis", {}),
            )
        )
        _json_dump(summary_path, summary)

        summaries.append(summary)
        frame = pd.DataFrame(summaries).sort_values("point_id")
        frame.to_csv(data_root / "scan_summary.csv", index=False)
        written_figures.extend(
            _plot_point_suite(
                run_dir,
                cfg,
                parameters,
                point_figures,
                point_id,
            )
        )
        bar.update((completed + 1) / total, point_id)

    summary = pd.DataFrame(summaries).sort_values("point_id")
    _plot_responses(summary, definition, figures_root)
    charge_models_path = _plot_deposited_charge_models(
        definition,
        points,
        base_cfg,
        figures_root,
    )
    if charge_models_path is not None:
        written_figures.append(charge_models_path)
    nominal_charge_path = _plot_nominal_charge_vs_hv(
        definition,
        points,
        base_cfg,
        figures_root,
    )
    if nominal_charge_path is not None:
        written_figures.append(nominal_charge_path)
    field_distribution_path = _plot_field_distributions_vs_nominal(
        summary, definition, figures_root
    )
    if field_distribution_path is not None:
        written_figures.append(field_distribution_path)
    noise_response_path = _plot_noise_response(summary, definition, figures_root)
    if noise_response_path is not None:
        written_figures.append(noise_response_path)
    written_figures.extend(
        _plot_layout_comparisons(points_root, points, base_cfg, figures_root)
    )
    index_lines = [
        f"# Figures for `{args.scan}`",
        "",
        "Each completed point has a spacer-field zoom, full-stack field map, "
        "full-stack and spacer-zoom glass-current maps, per-gap field profiles, "
        "and temporal diagnostics. Matched aligned/staggered points also receive "
        "shared-scale comparison figures.",
        "",
    ]
    index_lines.extend(
        f"- `{path.relative_to(figures_root)}`" for path in written_figures
    )
    (figures_root / "INDEX.md").write_text(
        "\n".join(index_lines) + "\n", encoding="utf-8"
    )
    bar.finish("scan complete")
    print(f"Saved {len(summary)} scan points to {out}")


if __name__ == "__main__":
    main()
