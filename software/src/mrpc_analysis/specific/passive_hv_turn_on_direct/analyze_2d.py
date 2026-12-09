#!/usr/bin/env python3
from __future__ import annotations

"""Create spatial maps and a voltage-history figure for each passive HV setup.

The input directory is the persisted proposal-run output. This proposal-specific
analysis consumes saved potential histories; it does not call the solver.
"""

import json
from pathlib import Path
import sys
import warnings

import matplotlib

matplotlib.use("Agg")
warnings.filterwarnings("ignore", message="Unable to import Axes3D.*")
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
import numpy as np
from mrpc_analysis.shared.store import fixed_experiment_ids_for_dimension, require_ordinary_history

PROPOSAL_TITLE = "Passive EQS relaxation and HV turn-on (2D)"


def _nearest_index(nodes: np.ndarray, value: float) -> int:
    return int(np.argmin(np.abs(nodes - value)))


def _applied_events(execution: dict) -> list[dict]:
    applied = execution.get("applied_operation_events")
    if applied:
        return applied
    return (execution.get("operation_schedule") or {}).get("events", [])


def _hv_off_time(execution: dict) -> float:
    return float(next(
        event["time_s"] for event in _applied_events(execution)
        if event.get("hv_scale") == 0.0
    ))


def _pre_event_index(times_s: np.ndarray, event_time_s: float) -> int:
    matches = np.flatnonzero(np.isclose(times_s, event_time_s, rtol=0.0, atol=1e-10))
    if len(matches) >= 2:
        # The transient recorder stores the accepted pre-switch state first,
        # followed by the instantaneous post-switch capacitive state.
        return int(matches[0])
    before = np.flatnonzero(times_s < event_time_s)
    if not len(before):
        raise ValueError(f"no recorded potential state before t={event_time_s:g} s")
    return int(before[-1])


def _analysis_state(execution: dict, times_s: np.ndarray) -> tuple[int, float, str]:
    """Use the pre-HV-off state, or the final state for a short smoke run."""
    try:
        time_s = _hv_off_time(execution)
    except StopIteration:
        return len(times_s) - 1, float(times_s[-1]), "run endpoint"
    return _pre_event_index(times_s, time_s), time_s, "before HV-off"


def _command_waveform(
    nominal_hv_V: float,
    schedule: dict,
    end_time_s: float,
) -> tuple[np.ndarray, np.ndarray]:
    scale = float(schedule.get("initial_hv_scale", 1.0))
    times = [0.0]
    values = [nominal_hv_V * scale]
    for event in schedule.get("events", []):
        if event.get("hv_scale") is None:
            continue
        event_time = float(event["time_s"])
        times.append(event_time)
        values.append(nominal_hv_V * scale)
        scale = float(event["hv_scale"])
        times.append(event_time)
        values.append(nominal_hv_V * scale)
    times.append(float(end_time_s))
    values.append(nominal_hv_V * scale)
    return np.asarray(times), np.asarray(values)


def _slice_axis(cfg: dict) -> tuple[str, str, float]:
    section = cfg.get("geometry_slice_2d", {}) or {}
    plane = str(section.get("plane", "xz")).lower()
    axis = "y" if plane == "yz" else "x"
    if plane == "yz":
        origin = -0.5 * float(cfg["geometry"]["domain_mm"]) * 1e-3
    else:
        origin = float((cfg.get("world", {}) or {}).get("detector_origin_x_mm", 0.0)) * 1e-3
    return axis, plane, origin


def _plot_voltage_history(point_dir: Path, output_dir: Path) -> Path:
    manifest = json.loads((point_dir / "manifest.json").read_text(encoding="utf-8"))
    require_ordinary_history(point_dir, manifest)
    execution = manifest["execution"]
    if not execution.get("completed"):
        raise ValueError(f"point {point_dir.name} is not complete")
    cfg = manifest["point"]["cfg"]
    schedule = execution.get("operation_schedule")
    if not schedule:
        raise ValueError(f"point {point_dir.name} has no operation schedule")

    with np.load(point_dir / "history.npz") as archive:
        times_s = np.asarray(archive["time_s"], dtype=float)
        potential_history = np.asarray(archive["potential_V"], dtype=float)
    with np.load(point_dir / "final_state.npz") as archive:
        x_m = np.asarray(archive["x_nodes_m"], dtype=float)
        z_m = np.asarray(archive["z_nodes_m"], dtype=float)

    geometry = cfg["geometry"]
    electrical = cfg["electrical"]
    n_gaps = int(geometry["n_gaps"])
    gap_m = float(geometry["gap_mm"]) * 1e-3
    glass_m = float(geometry["glass_thickness_mm"]) * 1e-3
    domain_m = float(geometry["domain_mm"]) * 1e-3
    world = cfg.get("world", {}) or {}
    axis_name, plane_name, origin_x_m = _slice_axis(cfg)
    origin_z_m = float(world.get("detector_origin_z_mm", 0.0)) * 1e-3
    x_mid_m = origin_x_m + domain_m / 2.0
    detector_height_m = (n_gaps + 1) * glass_m + n_gaps * gap_m
    z_bottom_surface_m = origin_z_m
    z_top_surface_m = origin_z_m + detector_height_m
    nominal_hv_V = n_gaps * float(electrical["voltage_per_gap_V"])

    state_index, state_time_s, state_label = _analysis_state(execution, times_s)
    hv_on_events = [
        event
        for event in _applied_events(execution)
        if event.get("hv_scale") is not None and float(event["hv_scale"]) > 0.0
    ]
    hv_on_time_s = float(hv_on_events[0]["time_s"]) if hv_on_events else 0.0
    potential_map = potential_history[state_index].reshape(len(z_m), len(x_m))

    x_index = _nearest_index(x_m, x_mid_m)
    lower_plate_z_m = origin_z_m + glass_m / 2.0
    gap_mid_z_m = origin_z_m + glass_m + gap_m / 2.0
    upper_plate_z_m = origin_z_m + glass_m + gap_m + glass_m / 2.0
    gap_mid_index = _nearest_index(z_m, gap_mid_z_m)
    gap_mid_node = gap_mid_index * len(x_m) + x_index
    bottom_index = _nearest_index(z_m, z_bottom_surface_m)
    top_index = _nearest_index(z_m, z_top_surface_m)
    rpc_hv_V = (
        potential_history[:, top_index * len(x_m) + x_index]
        - potential_history[:, bottom_index * len(x_m) + x_index]
    )

    setup_id = point_dir.name.rsplit("__p", 1)[0]
    setup_label = {
        "direct_electrodes": "Directly biased RPC without spacers",
        "external_feed_with_spacers": "Closed RPC with three fishing lines and insulated feed",
        "external_feed_with_disk_spacers": "Closed RPC with three disk spacers and insulated feed",
    }.get(setup_id, setup_id.replace("_", " "))

    fig, ax = plt.subplots(figsize=(9, 5.5), constrained_layout=True)
    ax.plot(times_s, rpc_hv_V / 1000.0, color="#d95f02", linewidth=1.7)
    ax.set_title("RPC voltage at detector center")
    ax.set_xlabel("Time [s]")
    ax.set_ylabel("Top-to-bottom voltage [kV]")
    ax.grid(True, alpha=0.25)
    fig.suptitle(f"{PROPOSAL_TITLE} passive EQS turn-on — {setup_label}", fontsize=14)
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"voltage_{point_dir.name}.png"
    fig.savefig(output_path, dpi=180)
    plt.close(fig)
    return output_path


def _plot_spatial_maps(point_dir: Path, output_dir: Path, field_data) -> Path:
    manifest = json.loads((point_dir / "manifest.json").read_text(encoding="utf-8"))
    require_ordinary_history(point_dir, manifest)
    execution = manifest["execution"]
    cfg = manifest["point"]["cfg"]
    axis_name, plane_name, _ = _slice_axis(cfg)
    with np.load(point_dir / "history.npz") as archive:
        times_s = np.asarray(archive["time_s"], dtype=float)
        potential_history = np.asarray(archive["potential_V"], dtype=float)
    state_index, state_time_s, state_label = _analysis_state(execution, times_s)
    with np.load(point_dir / "final_state.npz") as archive:
        x_m = np.asarray(archive["x_nodes_m"], dtype=float)
        z_m = np.asarray(archive["z_nodes_m"], dtype=float)
        conductivity = np.asarray(archive["material_conductivity_S_m"], dtype=float)
        permittivity = np.asarray(archive["material_permittivity_F_m"], dtype=float)
    potential = potential_history[state_index].reshape(len(z_m), len(x_m))
    field_x_m, field_z_m, magnitude_V_m = field_data[:3]

    setup_id = point_dir.name.rsplit("__p", 1)[0]
    setup_label = {
        "direct_electrodes": "Directly biased RPC without spacers",
        "external_feed_with_spacers": "Closed RPC with three fishing lines and insulated feed",
        "external_feed_with_disk_spacers": "Closed RPC with three disk spacers and insulated feed",
    }.get(setup_id, setup_id.replace("_", " "))

    # Full-WORLD maps are landscape-shaped; keep the canvas height close to
    # the combined map height so equal-aspect axes do not leave large row gaps.
    fig, axes = plt.subplots(4, 1, figsize=(12, 11), constrained_layout=False)
    sigma_ax, epsilon_ax, potential_ax, field_ax = axes
    sigma_cmap = plt.get_cmap("magma").copy()
    sigma_cmap.set_bad("#eeeeee")
    sigma = np.ma.masked_less_equal(conductivity, 0.0)
    sigma_mesh = sigma_ax.pcolormesh(
        x_m * 1e3,
        z_m * 1e3,
        sigma,
        shading="flat",
        cmap=sigma_cmap,
        norm=LogNorm(vmin=1e-18, vmax=1e8),
    )
    fig.colorbar(sigma_mesh, ax=sigma_ax, label="Conductivity σ [S/m]",
                 fraction=0.035, pad=0.025, shrink=1.0, aspect=20)
    epsilon_mesh = epsilon_ax.pcolormesh(
        x_m * 1e3,
        z_m * 1e3,
        permittivity,
        shading="flat",
        cmap="viridis",
    )
    fig.colorbar(epsilon_mesh, ax=epsilon_ax,
                 label="Permittivity / capacitance density ε [F/m]",
                 fraction=0.035, pad=0.025, shrink=1.0, aspect=20)
    vmesh = potential_ax.pcolormesh(x_m * 1e3, z_m * 1e3, potential, shading="auto", cmap="viridis")
    fig.colorbar(vmesh, ax=potential_ax, label="Potential V [V]",
                 fraction=0.035, pad=0.025, shrink=1.0, aspect=20)
    emesh = field_ax.pcolormesh(field_x_m * 1e3, field_z_m * 1e3, magnitude_V_m / 1e5, shading="flat", cmap="inferno")
    fig.colorbar(emesh, ax=field_ax, label="|E| [kV/cm]",
                 fraction=0.035, pad=0.025, shrink=1.0, aspect=20)
    potential_ax.set_title(f"Potential V({axis_name},z), t = {state_time_s:g} s")
    field_ax.set_title(f"Electric field |E({axis_name},z)|, t = {state_time_s:g} s")
    for ax in (sigma_ax, epsilon_ax, potential_ax, field_ax):
        ax.set_xlabel(f"{axis_name} [mm]")
        ax.set_ylabel("z [mm]")
        ax.set_xlim(float(x_m[0] * 1e3), float(x_m[-1] * 1e3))
        ax.set_ylim(float(z_m[0] * 1e3), float(z_m[-1] * 1e3))
        ax.set_aspect("equal", adjustable="box")
    sigma_ax.set_title(f"Conductivity σ({axis_name},z)")
    epsilon_ax.set_title(f"Capacitance density ε({axis_name},z)")
    fig.suptitle(
        f"{PROPOSAL_TITLE} world maps at t = {state_time_s:g} s ({state_label}) — {setup_label}"
    )
    fig.subplots_adjust(left=0.10, right=0.90, top=0.94, bottom=0.045, hspace=0.42)
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"spatial_maps_{point_dir.name}.png"
    fig.savefig(output_path, dpi=180)
    plt.close(fig)
    return output_path


def _electric_field_map_data(point_dir: Path):
    manifest = json.loads((point_dir / "manifest.json").read_text(encoding="utf-8"))
    require_ordinary_history(point_dir, manifest)
    schedule = manifest["execution"].get("operation_schedule")
    if not schedule:
        raise ValueError(f"point {point_dir.name} has no operation schedule")
    with np.load(point_dir / "history.npz") as archive:
        times_s = np.asarray(archive["time_s"], dtype=float)
        potential_history = np.asarray(archive["potential_V"], dtype=float)
    state_index, state_time_s, state_label = _analysis_state(
        manifest["execution"], times_s
    )
    with np.load(point_dir / "final_state.npz") as archive:
        x_m = np.asarray(archive["x_nodes_m"], dtype=float)
        z_m = np.asarray(archive["z_nodes_m"], dtype=float)
    potential = potential_history[state_index].reshape(
        len(z_m), len(x_m)
    )

    dx = np.diff(x_m)
    dz = np.diff(z_m)
    ex = -0.5 * (
        (potential[:-1, 1:] - potential[:-1, :-1]) / dx[None, :]
        + (potential[1:, 1:] - potential[1:, :-1]) / dx[None, :]
    )
    ez = -0.5 * (
        (potential[1:, :-1] - potential[:-1, :-1]) / dz[:, None]
        + (potential[1:, 1:] - potential[:-1, 1:]) / dz[:, None]
    )
    return x_m, z_m, np.hypot(ex, ez), state_time_s, state_label


def _plot_electric_field(
    point_dir: Path,
    output_dir: Path,
    field_data,
    *,
    shared_vmax_kV_cm: float,
) -> Path:
    x_m, z_m, magnitude_V_m, state_time_s, state_label = field_data
    setup_id = point_dir.name.rsplit("__p", 1)[0]
    setup_label = {
        "direct_electrodes": "Directly biased RPC without spacers",
        "external_feed_with_spacers": "Closed RPC with three fishing lines and insulated feed",
        "external_feed_with_disk_spacers": "Closed RPC with three disk spacers and insulated feed",
    }.get(setup_id, setup_id.replace("_", " "))
    manifest = json.loads((point_dir / "manifest.json").read_text(encoding="utf-8"))
    require_ordinary_history(point_dir, manifest)
    axis_name, plane_name, _ = _slice_axis(manifest["point"]["cfg"])
    fig, ax = plt.subplots(figsize=(11, 5), constrained_layout=True)
    image = ax.pcolormesh(
        x_m * 1e3,
        z_m * 1e3,
        magnitude_V_m / 1e5,
        shading="flat",
        cmap="inferno",
        vmin=0.0,
        vmax=shared_vmax_kV_cm,
    )
    ax.set_title(f"Electric-field magnitude at t = {state_time_s:g} s ({state_label})")
    ax.set_xlabel(f"{axis_name} [mm]")
    ax.set_ylabel("z [mm]")
    ax.set_aspect("equal", adjustable="box")
    fig.colorbar(image, ax=ax, label="|E| [kV/cm]")
    fig.suptitle(f"{PROPOSAL_TITLE} E({axis_name},z), {plane_name} slice — {setup_label}")
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"electric_field_{point_dir.name}.png"
    fig.savefig(output_path, dpi=180)
    plt.close(fig)
    return output_path


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("usage: analyze.py <proposal-run-directory>")
    run_dir = Path(sys.argv[1]).resolve()
    points_dir = run_dir / "points"
    if not points_dir.is_dir():
        raise FileNotFoundError(f"proposal run has no points directory: {run_dir}")
    output_dir = run_dir / "analysis"
    selected_ids = fixed_experiment_ids_for_dimension(run_dir, "2D")
    point_dirs = sorted(
        path for path in points_dir.iterdir()
        if path.is_dir() and path.name in selected_ids
    )
    if not point_dirs:
        raise FileNotFoundError(f"proposal run contains no fixed-experiment results: {run_dir}")
    field_data_by_point = {
        point_dir: _electric_field_map_data(point_dir) for point_dir in point_dirs
    }
    shared_vmax_kV_cm = max(
        float(np.percentile(field_data[2] / 1e5, 99.5))
        for field_data in field_data_by_point.values()
    )
    for point_dir in point_dirs:
        print(_plot_spatial_maps(point_dir, output_dir, field_data_by_point[point_dir]))
        print(_plot_voltage_history(point_dir, output_dir))


if __name__ == "__main__":
    main()
