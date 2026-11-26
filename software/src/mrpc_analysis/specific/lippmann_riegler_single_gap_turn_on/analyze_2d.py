#!/usr/bin/env python3
from __future__ import annotations

"""Analyze the staged single-gap Lippmann–Riegler transient."""

import csv
import json
from pathlib import Path
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
import numpy as np

from mrpc_analysis.shared.store import fixed_experiment_ids_for_dimension


def _event_time(events: list[dict], key: str, value: float) -> float:
    return float(next(event["time_s"] for event in events if event.get(key) == value))


def _pre_event_state(times: np.ndarray, event_time: float) -> int:
    exact = np.flatnonzero(np.isclose(times, event_time, rtol=0.0, atol=1e-10))
    if len(exact) > 1:
        return int(exact[0])
    prior = np.flatnonzero(times < event_time)
    if len(prior) == 0:
        raise ValueError(f"history has no pre-event state for t={event_time:g} s")
    return int(prior[-1])


def _rolling_stability(
    times: np.ndarray,
    changes: np.ndarray,
    start_after_s: float,
    stop_before_s: float,
    window_s: float,
    tolerance: float,
    consecutive: int,
) -> float | None:
    hits = 0
    for i, time_s in enumerate(times):
        if time_s < start_after_s + window_s or time_s >= stop_before_s:
            hits = 0
            continue
        first = int(np.searchsorted(times, time_s - window_s, side="left"))
        upper_bound = float(np.sum(changes[first + 1 : i + 1]))
        if upper_bound <= tolerance:
            hits += 1
            if hits >= consecutive:
                return float(time_s)
        else:
            hits = 0
    return None


def _analyze_point(point_dir: Path, output_dir: Path) -> None:
    manifest = json.loads((point_dir / "manifest.json").read_text(encoding="utf-8"))
    execution = manifest["execution"]
    if not execution.get("completed"):
        raise RuntimeError(f"fixed experiment is incomplete: {point_dir.name}")
    cfg = manifest["point"]["cfg"]
    schedule = execution.get("operation_schedule")
    if not schedule:
        raise ValueError(f"missing operation schedule for {point_dir.name}")
    events = schedule.get("events", [])
    hv_on = _event_time(events, "hv_scale", 1.0)
    flux_on = _event_time(events, "flux_scale", 1.0)
    flux_off = _event_time(events, "flux_scale", 0.0)
    hv_off = _event_time(events, "hv_scale", 0.0)

    with np.load(point_dir / "history.npz", allow_pickle=False) as archive:
        times = np.asarray(archive["time_s"], dtype=float)
        potentials = np.asarray(archive["potential_V"], dtype=float)
    with np.load(point_dir / "diagnostics.npz", allow_pickle=False) as archive:
        diagnostic_times = np.asarray(archive["time_s"], dtype=float)
        field_changes = np.asarray(archive["max_gap_field_change_fraction"], dtype=float)
    with np.load(point_dir / "final_state.npz", allow_pickle=False) as archive:
        x = np.asarray(archive["x_nodes_m"], dtype=float)
        z = np.asarray(archive["z_nodes_m"], dtype=float)
        sigma = np.asarray(archive["material_conductivity_S_m"], dtype=float)
        epsilon = np.asarray(archive["material_permittivity_F_m"], dtype=float)
        blocked = np.asarray(archive["blocked_columns"], dtype=bool)

    nx, nz = len(x), len(z)
    if potentials.shape != (len(times), nx * nz):
        raise ValueError(f"unexpected potential history shape in {point_dir.name}")
    if blocked.ndim == 1:
        blocked = np.broadcast_to(blocked, (1, nx))
    cfg_geometry = cfg["geometry"]
    cfg_electrical = cfg["electrical"]
    x0 = float((cfg.get("world") or {}).get("detector_origin_x_mm", 0.0)) * 1e-3
    z0 = float((cfg.get("world") or {}).get("detector_origin_z_mm", 0.0)) * 1e-3
    width = float(cfg_geometry["domain_mm"]) * 1e-3
    gap = float(cfg_geometry["gap_mm"]) * 1e-3
    glass = float(cfg_geometry["glass_thickness_mm"]) * 1e-3
    nominal_field = float(cfg_electrical["voltage_per_gap_V"]) / gap
    detector_x = (x >= x0) & (x <= x0 + width)
    x_weights = np.empty(nx, dtype=float)
    x_edges = np.empty(nx + 1, dtype=float)
    x_edges[1:-1] = 0.5 * (x[:-1] + x[1:])
    x_edges[0] = x[0] - 0.5 * (x[1] - x[0])
    x_edges[-1] = x[-1] + 0.5 * (x[-1] - x[-2])
    x_weights[:] = np.diff(x_edges)
    lower_row = int(np.argmin(np.abs(z - (z0 + glass))))
    upper_row = int(np.argmin(np.abs(z - (z0 + glass + gap))))
    bottom_row = int(np.argmin(np.abs(z - z0)))
    top_row = int(np.argmin(np.abs(z - (z0 + 2.0 * glass + gap))))
    active_x = detector_x & ~blocked[0]
    rows = []
    mean_fields = np.empty(len(times), dtype=float)
    center_voltage = np.empty(len(times), dtype=float)
    center_x = int(np.argmin(np.abs(x - (x0 + 0.5 * width))))
    for index, (time_s, flat) in enumerate(zip(times, potentials)):
        grid = flat.reshape(nz, nx)
        field = np.abs(grid[upper_row] - grid[lower_row]) / gap
        mean_fields[index] = float(np.average(field[active_x], weights=x_weights[active_x]))
        center_voltage[index] = float(grid[top_row, center_x] - grid[bottom_row, center_x])
        rows.append({
            "sample_index": index,
            "time_s": float(time_s),
            "time_side": "pre-event" if index + 1 < len(times) and times[index + 1] == time_s else "accepted",
            "hv_command_V": float(cfg_electrical["voltage_per_gap_V"]) * float(schedule.get("initial_hv_scale", 1.0)),
            "detector_center_voltage_V": center_voltage[index],
            "width_weighted_mean_effective_field_kV_cm": mean_fields[index] / 1e5,
            "field_percent_of_nominal": 100.0 * mean_fields[index] / nominal_field,
        })
    # Resolve the requested field time series against the operation schedule.
    scale = float(schedule.get("initial_hv_scale", 1.0))
    flux_scale = float(schedule.get("initial_flux_scale", 1.0))
    for row in rows:
        row["hv_command_V"] = float(cfg_electrical["voltage_per_gap_V"]) * scale
        row["incident_flux_Hz_cm2"] = float(manifest["point"]["rate_hz_cm2"]) * flux_scale
        for event in events:
            if np.isclose(float(event["time_s"]), float(row["time_s"]), rtol=0.0, atol=1e-10):
                if event.get("hv_scale") is not None:
                    scale = float(event["hv_scale"])
                if event.get("flux_scale") is not None:
                    flux_scale = float(event["flux_scale"])

    output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = output_dir / f"transient_{point_dir.name}.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    analysis_cfg = cfg.get("analysis", {})
    window = float(analysis_cfg.get("stabilization_window_s", 100.0))
    tolerance = float(analysis_cfg.get("stabilization_relative_tolerance", 0.001))
    consecutive = int(analysis_cfg.get("stabilization_consecutive_samples", 3))
    on_stable = _rolling_stability(
        diagnostic_times, field_changes, flux_on, flux_off,
        window, tolerance, consecutive,
    )
    after_flux_off_stable = _rolling_stability(
        diagnostic_times, field_changes, flux_off, hv_off,
        window, tolerance, consecutive,
    )
    after_hv_off_stable = _rolling_stability(
        diagnostic_times, field_changes, hv_off, float(times[-1]) + 1.0,
        window, tolerance, consecutive,
    )

    fig, axes = plt.subplots(2, 1, figsize=(10, 7), sharex=True)
    field_ax, voltage_ax = axes
    field_ax.plot(times, mean_fields / 1e5, color="#2c7fb8", linewidth=1.5)
    field_ax.axhline(nominal_field / 1e5, color="black", linestyle="--", linewidth=1.0, label="nominal field")
    voltage_ax.plot(times, center_voltage / 1000.0, color="#d95f02", linewidth=1.5)
    for ax in axes:
        ax.axvspan(flux_on, flux_off, color="#fdae61", alpha=0.18, label="irradiation on")
        for event_time, label in ((hv_on, "HV on"), (flux_on, "flux on"), (flux_off, "flux off"), (hv_off, "HV off")):
            ax.axvline(event_time, color="0.35", linewidth=0.7, linestyle=":")
        ax.grid(alpha=0.25)
    field_ax.set_ylabel("Mean effective gap field [kV/cm]")
    field_ax.legend(loc="best")
    voltage_ax.set_ylabel("Center top-to-bottom RPC voltage [kV]")
    voltage_ax.set_xlabel("Time [s]")
    voltage_ax.set_xlim(0.0, float(times[-1]))
    fig.suptitle("One-gap, spacer-free RPC: Lippmann–Riegler closure transient")
    fig.tight_layout()
    fig.savefig(output_dir / f"transient_{point_dir.name}.png", dpi=170)
    plt.close(fig)

    hv_off_state_index = _pre_event_state(times, hv_off)
    flux_off_state_index = _pre_event_state(times, flux_off)
    dx, dz = np.diff(x), np.diff(z)
    sigma_map = np.ma.masked_less_equal(sigma, 0.0)
    sigma_norm = LogNorm(vmin=1e-18, vmax=max(1e-17, float(np.max(sigma_map))))
    for state_index, event_time, event_label, filename in (
        (flux_off_state_index, flux_off, "before irradiation off", "pre_flux_off"),
        (hv_off_state_index, hv_off, "before HV off", "pre_hv_off"),
    ):
        potential = potentials[state_index].reshape(nz, nx)
        ex = -0.5 * (
            (potential[:-1, 1:] - potential[:-1, :-1]) / dx[None, :]
            + (potential[1:, 1:] - potential[1:, :-1]) / dx[None, :]
        )
        ez = -0.5 * (
            (potential[1:, :-1] - potential[:-1, :-1]) / dz[:, None]
            + (potential[1:, 1:] - potential[:-1, 1:]) / dz[:, None]
        )
        field_map = np.hypot(ex, ez) / 1e5
        fig, axes = plt.subplots(4, 1, figsize=(11, 9), constrained_layout=True)
        plot_specs = [
            (sigma_map, "Conductivity σ [S/m]", "magma", sigma_norm, "flat"),
            (epsilon, "Permittivity ε [F/m]", "viridis", None, "auto"),
            (potential, "Potential V [V]", "viridis", None, "auto"),
            (field_map, "|E| [kV/cm]", "inferno", None, "flat"),
        ]
        for ax, (values, label, cmap, norm, shading) in zip(axes, plot_specs):
            mesh = ax.pcolormesh(
                x * 1e3, z * 1e3, values, shading=shading, cmap=cmap, norm=norm
            )
            fig.colorbar(mesh, ax=ax, label=label, fraction=0.035, pad=0.02)
            ax.set_xlabel("x [mm]")
            ax.set_ylabel("z [mm]")
            ax.set_aspect("equal", adjustable="box")
            ax.set_xlim(float(x[0] * 1e3), float(x[-1] * 1e3))
            ax.set_ylim(float(z[0] * 1e3), float(z[-1] * 1e3))
            ax.set_title(label)
        fig.suptitle(f"Full-world material and field maps {event_label} (t={event_time:g} s)")
        fig.savefig(output_dir / f"{filename}_maps_{point_dir.name}.png", dpi=170)
        plt.close(fig)

    summary = {
        "point_id": manifest["point"]["point_id"],
        "end_time_s": float(times[-1]),
        "hv_on_s": hv_on,
        "flux_on_s": flux_on,
        "flux_off_s": flux_off,
        "hv_off_s": hv_off,
        "stabilization_window_s": window,
        "stabilization_relative_tolerance": tolerance,
        "irradiated_phase_stabilization_s": on_stable,
        "post_flux_off_stabilization_s": after_flux_off_stable,
        "post_hv_off_stabilization_s": after_hv_off_stable,
        "final_mean_effective_field_kV_cm": float(mean_fields[-1] / 1e5),
        "nominal_field_kV_cm": float(nominal_field / 1e5),
        "field_before_flux_off_kV_cm": float(mean_fields[flux_off_state_index] / 1e5),
        "field_before_hv_off_kV_cm": float(mean_fields[hv_off_state_index] / 1e5),
        "history_samples": len(times),
        "accepted_steps": int(execution["supersteps"]),
    }
    (output_dir / f"transient_{point_dir.name}.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    print(csv_path)


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("usage: analyze_2d.py <proposal-run-directory>")
    run_dir = Path(sys.argv[1]).resolve()
    points_dir = run_dir / "points"
    selected = fixed_experiment_ids_for_dimension(run_dir, "2D")
    points = [path for path in sorted(points_dir.iterdir()) if path.is_dir() and path.name in selected]
    if len(points) != 1:
        raise RuntimeError(f"expected exactly one completed 2D experiment, found {len(points)}")
    _analyze_point(points[0], run_dir / "analysis")


if __name__ == "__main__":
    main()
