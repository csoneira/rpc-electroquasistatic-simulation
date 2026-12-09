#!/usr/bin/env python3
from __future__ import annotations

"""Analyze stored Campaign 1 3D passive EQS results (no solver imports)."""

import json
from pathlib import Path
import sys
import warnings

import matplotlib

matplotlib.use("Agg")
warnings.filterwarnings("ignore", message="Unable to import Axes3D.*")
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
import mpl_toolkits

# Prefer the mplot3d toolkit shipped alongside the active Matplotlib. Some
# systems also expose an older distro toolkit earlier on the namespace path.
mpl_toolkits.__path__.insert(
    0, str(Path(matplotlib.__file__).resolve().parent.parent / "mpl_toolkits")
)
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401 — registers Matplotlib's 3D projection
from matplotlib.projections import register_projection

register_projection(Axes3D)
import numpy as np
from mrpc_analysis.shared.store import fixed_experiment_ids_for_dimension, require_ordinary_history
from export_amide_3d import export_point as export_amide_point

PROPOSAL_TITLE = "Passive EQS relaxation and HV turn-on (3D)"


def _pre_event_index(times_s: np.ndarray, event_time_s: float) -> int:
    event_indices = np.flatnonzero(
        np.isclose(times_s, event_time_s, rtol=0.0, atol=1e-10)
    )
    if len(event_indices) >= 2:
        return int(event_indices[0])
    before = np.flatnonzero(times_s < event_time_s)
    if not len(before):
        raise ValueError(f"no recorded state before t={event_time_s:g} s")
    return int(before[-1])


def _hv_off_time(execution: dict) -> float | None:
    applied = execution.get("applied_operation_events", [])
    if applied:
        matches = [event for event in applied if event.get("hv_scale") == 0.0]
        if matches:
            return float(matches[0]["time_s"])
    return None


def _analysis_state(execution: dict, times_s: np.ndarray) -> tuple[int, float, str]:
    """Use the pre-HV-off state, or the endpoint for a shortened smoke run."""
    time_s = _hv_off_time(execution)
    if time_s is None:
        return len(times_s) - 1, float(times_s[-1]), "run endpoint"
    return _pre_event_index(times_s, time_s), time_s, "before HV-off"


def _field_magnitude(potential: np.ndarray, x_m: np.ndarray, y_m: np.ndarray, z_m: np.ndarray):
    # np.gradient returns node fields; average their squares over the eight
    # corners to obtain one magnitude per x-y-z material cell.
    ez, ey, ex = np.gradient(potential, z_m, y_m, x_m, edge_order=1)
    def average_to_cells(values):
        total = np.zeros((len(z_m) - 1, len(y_m) - 1, len(x_m) - 1))
        for dz in (0, 1):
            for dy in (0, 1):
                for dx in (0, 1):
                    slices = tuple(
                        slice(offset, -1 if offset == 0 else None)
                        for offset in (dz, dy, dx)
                    )
                    total += values[slices]
        return total / 8.0

    ex_cell = average_to_cells(ex)
    ey_cell = average_to_cells(ey)
    ez_cell = average_to_cells(ez)
    return np.sqrt(ex_cell**2 + ey_cell**2 + ez_cell**2)


def _plot_slice_maps(
    point_dir: Path,
    output_dir: Path,
    setup_label: str,
    x_m: np.ndarray,
    z_m: np.ndarray,
    sigma_xz: np.ndarray,
    epsilon_xz: np.ndarray,
    potential_xz: np.ndarray,
    field_xz: np.ndarray,
    hv_off_time_s: float,
    state_label: str,
) -> list[Path]:
    """Write standalone central-y x-z figures corresponding to the 2D outputs."""
    output_dir.mkdir(parents=True, exist_ok=True)
    x_mm, z_mm = x_m * 1e3, z_m * 1e3
    stem = point_dir.name
    outputs: list[Path] = []

    fig, axes = plt.subplots(2, 1, figsize=(11, 8), constrained_layout=True)
    sigma_cmap = plt.get_cmap("magma").copy()
    sigma_cmap.set_bad("#eeeeee")
    sigma_mesh = axes[0].pcolormesh(
        x_mm, z_mm, np.ma.masked_less_equal(sigma_xz, 0.0), shading="flat",
        cmap=sigma_cmap, norm=LogNorm(vmin=1e-18, vmax=1e8),
    )
    fig.colorbar(sigma_mesh, ax=axes[0], label="Conductivity σ [S/m]")
    epsilon_mesh = axes[1].pcolormesh(
        x_mm, z_mm, epsilon_xz, shading="flat", cmap="viridis"
    )
    fig.colorbar(epsilon_mesh, ax=axes[1], label="Permittivity ε [F/m]")
    axes[0].set_title("Conductivity σ(x,z) — central y slice")
    axes[1].set_title("Permittivity ε(x,z) — central y slice")
    for ax in axes:
        ax.set(xlabel="x [mm]", ylabel="z [mm]", xlim=(x_mm[0], x_mm[-1]),
               ylim=(z_mm[0], z_mm[-1]))
        ax.set_aspect("equal", adjustable="box")
    fig.suptitle(f"{PROPOSAL_TITLE} 3D materials — {setup_label}")
    materials_path = output_dir / f"materials_3d_{stem}.png"
    fig.savefig(materials_path, dpi=180)
    plt.close(fig)
    outputs.append(materials_path)

    fig, ax = plt.subplots(figsize=(11, 5.5), constrained_layout=True)
    vmesh = ax.pcolormesh(x_mm, z_mm, potential_xz, shading="auto", cmap="viridis")
    fig.colorbar(vmesh, ax=ax, label="Potential V [V]")
    ax.set(title=f"Potential V(x,z) — central y slice at t={hv_off_time_s:g} s",
           xlabel="x [mm]", ylabel="z [mm]", xlim=(x_mm[0], x_mm[-1]),
           ylim=(z_mm[0], z_mm[-1]))
    ax.set_aspect("equal", adjustable="box")
    fig.suptitle(f"{PROPOSAL_TITLE} 3D potential — {setup_label}")
    potential_path = output_dir / f"potential_3d_{stem}.png"
    fig.savefig(potential_path, dpi=180)
    plt.close(fig)
    outputs.append(potential_path)

    fig, ax = plt.subplots(figsize=(11, 5.5), constrained_layout=True)
    emesh = ax.pcolormesh(x_mm, z_mm, field_xz / 1e5, shading="flat", cmap="inferno")
    fig.colorbar(emesh, ax=ax, label="|E| [kV/cm]")
    ax.set(title=f"Electric field |E(x,z)| — central y slice at t={hv_off_time_s:g} s",
           xlabel="x [mm]", ylabel="z [mm]", xlim=(x_mm[0], x_mm[-1]),
           ylim=(z_mm[0], z_mm[-1]))
    ax.set_aspect("equal", adjustable="box")
    fig.suptitle(f"{PROPOSAL_TITLE} 3D electric field — {setup_label}")
    field_path = output_dir / f"electric_field_3d_{stem}.png"
    fig.savefig(field_path, dpi=180)
    plt.close(fig)
    outputs.append(field_path)
    return outputs


def _cell_average(values: np.ndarray) -> np.ndarray:
    """Average nodal x-y-z values onto material cells."""
    return sum(
        values[dz::, dy::, dx::][: values.shape[0] - 1, : values.shape[1] - 1, : values.shape[2] - 1]
        for dz in (0, 1)
        for dy in (0, 1)
        for dx in (0, 1)
    ) / 8.0


def _plot_3d_world(point_dir: Path, output_dir: Path, setup_label: str,
                   x_m: np.ndarray, y_m: np.ndarray, z_m: np.ndarray,
                   conductivity: np.ndarray, permittivity: np.ndarray,
                   potential: np.ndarray, field: np.ndarray,
                   hv_off_time_s: float, state_label: str,
                   cfg: dict) -> list[Path]:
    """Write one four-row figure of scalar fields across three 3D views."""
    from matplotlib.cm import ScalarMappable

    x_mm, y_mm, z_mm = x_m * 1e3, y_m * 1e3, z_m * 1e3
    x_centers = 0.5 * (x_mm[:-1] + x_mm[1:])
    y_centers = 0.5 * (y_mm[:-1] + y_mm[1:])
    z_centers = 0.5 * (z_mm[:-1] + z_mm[1:])
    Zc, Yc, Xc = np.meshgrid(z_centers, y_centers, x_centers, indexing="ij")
    potential_cells = _cell_average(potential)
    fields = (
        ("Conductivity σ", conductivity, "magma", LogNorm(vmin=1e-18, vmax=1e8), "σ [S/m]"),
        ("Permittivity ε", permittivity, "viridis", None, "ε [F/m]"),
        ("Potential V", potential_cells, "viridis", None, "V [V]"),
        ("Electric field |E|", field, "inferno", None, "|E| [kV/cm]"),
    )
    output_dir.mkdir(parents=True, exist_ok=True)
    fig = plt.figure(figsize=(17, 19), constrained_layout=False)
    grid = fig.add_gridspec(
        4, 4, width_ratios=(1.0, 1.0, 1.15, 0.045),
        left=0.055, right=0.97, top=0.94, bottom=0.045,
        wspace=0.22, hspace=0.34,
    )
    # The y-z section passes through a spacer when the setup has one.
    y_index = int(np.argmin(np.abs(0.5 * (y_mm[:-1] + y_mm[1:]))))
    x_origin_mm = float(cfg.get("world", {}).get("detector_origin_x_mm", 0.0))
    detector_center_x = x_origin_mm + 0.5 * float(cfg["geometry"]["domain_mm"])
    offsets = cfg["geometry"].get("spacer_center_offsets_mm_by_gap", [])
    if offsets and offsets[0]:
        detector_center_x += float(offsets[0][0])
    x_index = int(np.argmin(np.abs(0.5 * (x_mm[:-1] + x_mm[1:]) - detector_center_x)))

    for row, (title, values, cmap, norm, colorbar_label) in enumerate(fields):
        shown_values = values / 1e5 if "Electric field" in title else values
        if norm is None:
            low, high = float(np.nanmin(shown_values)), float(np.nanmax(shown_values))
            if np.isclose(low, high):
                high = low + max(abs(low), 1.0) * 1e-12
            norm = plt.Normalize(low, high)

        xz_ax = fig.add_subplot(grid[row, 0])
        xz_ax.pcolormesh(x_mm, z_mm, shown_values[:, y_index, :],
                         shading="flat", cmap=cmap, norm=norm)
        if row == 0:
            xz_ax.set_title("Side view — x-z at y ≈ 0")
            # Make the full WORLD extent explicit around the detector/material
            # map. The mesh endpoints are the WORLD bounds in this view.
            xz_ax.plot(
                [x_mm[0], x_mm[-1], x_mm[-1], x_mm[0], x_mm[0]],
                [z_mm[0], z_mm[0], z_mm[-1], z_mm[-1], z_mm[0]],
                color="#222222", linewidth=1.25, zorder=5,
            )
        xz_ax.set(xlabel="x [mm]", ylabel="z [mm]",
                  xlim=(x_mm[0], x_mm[-1]), ylim=(z_mm[0], z_mm[-1]))
        xz_ax.set_aspect("equal", adjustable="box")

        yz_ax = fig.add_subplot(grid[row, 1])
        yz_ax.pcolormesh(y_mm, z_mm, shown_values[:, :, x_index],
                         shading="flat", cmap=cmap, norm=norm)
        if row == 0:
            yz_ax.set_title(f"Side view — y-z at x ≈ {detector_center_x:g} mm")
            yz_ax.plot(
                [y_mm[0], y_mm[-1], y_mm[-1], y_mm[0], y_mm[0]],
                [z_mm[0], z_mm[0], z_mm[-1], z_mm[-1], z_mm[0]],
                color="#222222", linewidth=1.25, zorder=5,
            )
        yz_ax.set(xlabel="y [mm]", ylabel="z [mm]",
                  xlim=(y_mm[0], y_mm[-1]), ylim=(z_mm[0], z_mm[-1]))
        yz_ax.set_aspect("equal", adjustable="box")

        perspective_ax = fig.add_subplot(grid[row, 2], projection="3d")
        perspective_ax.scatter(
            Xc.ravel(), Yc.ravel(), Zc.ravel(),
            c=shown_values.ravel(), cmap=cmap, norm=norm,
            s=28, marker="s", alpha=0.48, linewidths=0,
            depthshade=False, rasterized=True,
        )
        if row == 0:
            # Draw the 12 edges of the WORLD bounding box over the material
            # volume so its full extent is visible in the perspective view.
            x0, x1 = float(x_mm[0]), float(x_mm[-1])
            y0, y1 = float(y_mm[0]), float(y_mm[-1])
            z0, z1 = float(z_mm[0]), float(z_mm[-1])
            for yy in (y0, y1):
                for zz in (z0, z1):
                    perspective_ax.plot([x0, x1], [yy, yy], [zz, zz],
                                        color="#222222", linewidth=1.0, alpha=0.9)
            for xx in (x0, x1):
                for zz in (z0, z1):
                    perspective_ax.plot([xx, xx], [y0, y1], [zz, zz],
                                        color="#222222", linewidth=1.0, alpha=0.9)
            for xx in (x0, x1):
                for yy in (y0, y1):
                    perspective_ax.plot([xx, xx], [yy, yy], [z0, z1],
                                        color="#222222", linewidth=1.0, alpha=0.9)
        perspective_ax.set(
            xlim=(x_mm[0], x_mm[-1]), ylim=(y_mm[0], y_mm[-1]),
            zlim=(z_mm[0], z_mm[-1]), xlabel="x [mm]", ylabel="y [mm]",
            zlabel="z [mm]",
        )
        perspective_ax.set_box_aspect((x_mm[-1] - x_mm[0], y_mm[-1] - y_mm[0],
                                       z_mm[-1] - z_mm[0]))
        perspective_ax.set_proj_type("persp")
        perspective_ax.view_init(elev=24, azim=-55)
        perspective_ax.grid(False)
        perspective_ax.tick_params(axis="both", which="major", labelsize=8, pad=1)
        if row == 0:
            perspective_ax.set_title("Perspective view", pad=8)
        for axis in (perspective_ax.xaxis, perspective_ax.yaxis, perspective_ax.zaxis):
            axis.pane.fill = False
            axis.pane.set_edgecolor("#d7dce2")

        colorbar_ax = fig.add_subplot(grid[row, 3])
        fig.colorbar(ScalarMappable(norm=norm, cmap=cmap), cax=colorbar_ax,
                     label=colorbar_label)
        fig.text(0.018, 0.84 - row * 0.22, title, rotation=90,
                 va="center", ha="center", fontsize=11, fontweight="bold")

    fig.suptitle(
        f"{PROPOSAL_TITLE} — {setup_label}\n3D scalar maps at t = {hv_off_time_s:g} s "
        f"({state_label}): x-z, y-z, and perspective views",
        fontsize=15,
    )
    output_path = output_dir / f"scalar_maps_3d_{point_dir.name}.png"
    fig.savefig(output_path, dpi=180)
    plt.close(fig)
    return [output_path]


def _plot_point(point_dir: Path, output_dir: Path) -> tuple[Path, Path]:
    manifest = json.loads((point_dir / "manifest.json").read_text(encoding="utf-8"))
    require_ordinary_history(point_dir, manifest)
    execution = manifest["execution"]
    if not execution.get("completed"):
        raise ValueError(f"point {point_dir.name} is not complete")
    cfg = manifest["point"]["cfg"]
    if not execution.get("operation_schedule"):
        raise ValueError(f"point {point_dir.name} has no operation schedule")

    with np.load(point_dir / "history.npz") as archive:
        times_s = np.asarray(archive["time_s"], dtype=float)
        history = np.asarray(archive["potential_V"], dtype=float)
    with np.load(point_dir / "final_state.npz") as archive:
        x_m = np.asarray(archive["x_nodes_m"], dtype=float)
        y_m = np.asarray(archive["y_nodes_m"], dtype=float)
        z_m = np.asarray(archive["z_nodes_m"], dtype=float)
        conductivity = np.asarray(archive["material_conductivity_S_m"], dtype=float)
        permittivity = np.asarray(archive["material_permittivity_F_m"], dtype=float)

    ny, nx, nz = len(y_m), len(x_m), len(z_m)
    state_index, state_time_s, state_label = _analysis_state(execution, times_s)
    potential = history[state_index].reshape(nz, ny, nx)
    y_node = int(np.argmin(np.abs(y_m)))
    y_cell = int(np.argmin(np.abs(0.5 * (y_m[:-1] + y_m[1:]))))
    potential_xz = potential[:, y_node, :]
    field = _field_magnitude(potential, x_m, y_m, z_m)
    field_xz = field[:, y_cell, :]
    sigma_xz = conductivity[:, y_cell, :]
    epsilon_xz = permittivity[:, y_cell, :]

    n_gaps = int(cfg["geometry"]["n_gaps"])
    gap_m = float(cfg["geometry"]["gap_mm"]) * 1e-3
    glass_m = float(cfg["geometry"]["glass_thickness_mm"]) * 1e-3
    detector_width_m = float(cfg["geometry"]["domain_mm"]) * 1e-3
    voltage_V = n_gaps * float(cfg["electrical"]["voltage_per_gap_V"])
    x_mid = detector_width_m / 2.0
    ix = int(np.argmin(np.abs(x_m - x_mid)))
    iy = y_node
    z_bottom = 0.0
    z_top = (n_gaps + 1) * glass_m + n_gaps * gap_m
    iz_bottom = int(np.argmin(np.abs(z_m - z_bottom)))
    iz_top = int(np.argmin(np.abs(z_m - z_top)))
    rpc_voltage = history.reshape(len(times_s), nz, ny, nx)[:, iz_top, iy, ix] - history.reshape(
        len(times_s), nz, ny, nx
    )[:, iz_bottom, iy, ix]

    setup_id = point_dir.name.rsplit("__p", 1)[0]
    setup_label = {
        "direct_electrodes": "Directly biased RPC without spacers",
        "external_feed_with_spacers": "Closed RPC with three finite-length fishing lines and 3D insulated feed",
        "external_feed_with_disk_spacers": "Closed RPC with nine disk spacers in a 3x3 pattern and 3D insulated feed",
    }.get(setup_id, setup_id.replace("_", " "))

    world_3d_paths = _plot_3d_world(
        point_dir, output_dir, setup_label, x_m, y_m, z_m,
        conductivity, permittivity, potential, field, state_time_s, state_label, cfg,
    )
    for world_3d_path in world_3d_paths:
        print(world_3d_path)

    for output_path in _plot_slice_maps(
        point_dir, output_dir, setup_label, x_m, z_m, sigma_xz, epsilon_xz,
        potential_xz, field_xz, state_time_s, state_label,
    ):
        print(output_path)

    fig, axes = plt.subplots(4, 1, figsize=(12, 11), constrained_layout=False)
    sigma_ax, epsilon_ax, potential_ax, field_ax = axes
    sigma_cmap = plt.get_cmap("magma").copy()
    sigma_cmap.set_bad("#eeeeee")
    sigma_mesh = sigma_ax.pcolormesh(
        x_m * 1e3, z_m * 1e3, np.ma.masked_less_equal(sigma_xz, 0.0),
        shading="flat", cmap=sigma_cmap, norm=LogNorm(vmin=1e-18, vmax=1e8)
    )
    fig.colorbar(sigma_mesh, ax=sigma_ax, label="Conductivity σ [S/m]",
                 fraction=0.035, pad=0.025, shrink=1.0, aspect=20)
    epsilon_mesh = epsilon_ax.pcolormesh(
        x_m * 1e3, z_m * 1e3, epsilon_xz, shading="flat", cmap="viridis"
    )
    fig.colorbar(epsilon_mesh, ax=epsilon_ax, label="Permittivity ε [F/m]",
                 fraction=0.035, pad=0.025, shrink=1.0, aspect=20)
    potential_mesh = potential_ax.pcolormesh(
        x_m * 1e3, z_m * 1e3, potential_xz, shading="auto", cmap="viridis",
        vmin=0.0, vmax=voltage_V
    )
    fig.colorbar(potential_mesh, ax=potential_ax, label="Potential V [V]",
                 fraction=0.035, pad=0.025, shrink=1.0, aspect=20)
    field_mesh = field_ax.pcolormesh(
        x_m * 1e3, z_m * 1e3, field_xz / 1e5, shading="flat", cmap="inferno"
    )
    fig.colorbar(field_mesh, ax=field_ax, label="|E| [kV/cm]",
                 fraction=0.035, pad=0.025, shrink=1.0, aspect=20)

    for ax, title in zip(
        axes,
        (
            "Conductivity σ(x,z) — central y slice",
            "Permittivity ε(x,z) — central y slice",
            f"Potential V(x,z) — central y slice, t={state_time_s:g} s ({state_label})",
            f"Electric field |E(x,z)| — central y slice, t={state_time_s:g} s ({state_label})",
        ),
    ):
        ax.set_title(title)
        ax.set_xlabel("x [mm]")
        ax.set_ylabel("z [mm]")
        ax.set_xlim(x_m[0] * 1e3, x_m[-1] * 1e3)
        ax.set_ylim(z_m[0] * 1e3, z_m[-1] * 1e3)
        ax.set_aspect("equal", adjustable="box")
    fig.suptitle(f"{PROPOSAL_TITLE} 3D WORLD central slice — {setup_label}")
    fig.subplots_adjust(left=0.10, right=0.90, top=0.94, bottom=0.045, hspace=0.42)
    output_dir.mkdir(parents=True, exist_ok=True)
    spatial_path = output_dir / f"spatial_maps_3d_{point_dir.name}.png"
    fig.savefig(spatial_path, dpi=180)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 5.5), constrained_layout=True)
    ax.plot(times_s, rpc_voltage / 1000.0, color="#d95f02", linewidth=1.7)
    ax.set_title("RPC top-to-bottom voltage at detector center")
    ax.set_xlabel("Time [s]")
    ax.set_ylabel("Voltage [kV]")
    ax.grid(True, alpha=0.25)
    fig.suptitle(f"{PROPOSAL_TITLE} 3D passive HV turn-on — {setup_label}")
    voltage_path = output_dir / f"voltage_3d_{point_dir.name}.png"
    fig.savefig(voltage_path, dpi=180)
    plt.close(fig)

    applied_events = execution.get("applied_operation_events")
    if not applied_events:
        applied_events = execution["operation_schedule"].get("events", [])
    nominal_hv_kV = (
        n_gaps * float(cfg["electrical"]["voltage_per_gap_V"]) / 1000.0
    )
    hv_scale = float(execution["operation_schedule"].get("initial_hv_scale", 1.0))
    hv_times = [0.0]
    hv_values = [hv_scale * nominal_hv_kV]
    for event in applied_events:
        if event.get("hv_scale") is not None:
            hv_times.append(float(event["time_s"]))
            hv_values.append(float(event["hv_scale"]) * nominal_hv_kV)
    hv_times.append(float(times_s[-1]))
    hv_values.append(hv_values[-1])
    fig, ax = plt.subplots(figsize=(9, 5.5), constrained_layout=True)
    ax.step(hv_times, hv_values, where="post", color="#1b6ca8", linewidth=1.8)
    ax.set(title="Applied HV schedule", xlabel="Time [s]", ylabel="HV [kV]")
    ax.grid(True, alpha=0.25)
    off_event = next(
        (event for event in applied_events if event.get("hv_scale") == 0.0), None
    )
    if off_event is not None:
        reason = "equilibrium trigger" if off_event.get("trigger") == "equilibrium" else "scheduled"
        ax.text(
            0.98, 0.95,
            f"HV off at {float(off_event['time_s']):.1f} s ({reason})",
            transform=ax.transAxes, ha="right", va="top",
            bbox={"boxstyle": "round,pad=0.35", "facecolor": "white", "alpha": 0.9},
        )
    fig.suptitle(f"{PROPOSAL_TITLE} passive HV turn-on — {setup_label}")
    hv_path = output_dir / f"hv_3d_{point_dir.name}.png"
    fig.savefig(hv_path, dpi=180)
    plt.close(fig)
    return spatial_path, voltage_path, hv_path


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("usage: analyze_3d.py <proposal-run-directory>")
    run_dir = Path(sys.argv[1]).resolve()
    points_dir = run_dir / "points"
    if not points_dir.is_dir():
        raise FileNotFoundError(f"proposal run has no points directory: {run_dir}")
    selected_ids = fixed_experiment_ids_for_dimension(run_dir, "3D")
    point_dirs = sorted(
        path for path in points_dir.iterdir()
        if path.is_dir() and path.name in selected_ids
    )
    if not point_dirs:
        raise FileNotFoundError(f"proposal run contains no fixed-experiment results: {run_dir}")
    output_dir = run_dir / "analysis"
    for point_dir in point_dirs:
        for output_path in _plot_point(point_dir, output_dir):
            print(output_path)
        for output_path in export_amide_point(
            point_dir, output_dir, proposal_title=PROPOSAL_TITLE
        ):
            print(output_path)


if __name__ == "__main__":
    main()
