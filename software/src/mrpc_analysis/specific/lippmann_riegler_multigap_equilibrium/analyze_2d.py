#!/usr/bin/env python3
from __future__ import annotations

"""Summarize stabilized 2D fields with physical x-width weighting."""

import csv
import argparse
import json
from pathlib import Path
import sys

import matplotlib.pyplot as plt
import numpy as np

EPSILON_0_F_M = 8.8541878128e-12


def _dual_widths(x: np.ndarray) -> np.ndarray:
    """Widths represented by each nonuniform nodal x sample."""
    if x.ndim != 1 or len(x) < 2 or np.any(np.diff(x) <= 0.0):
        raise ValueError("stored x mesh must be a strictly increasing 1D array")
    edges = np.empty(len(x) + 1, dtype=float)
    edges[1:-1] = 0.5 * (x[:-1] + x[1:])
    edges[0] = x[0] - 0.5 * (x[1] - x[0])
    edges[-1] = x[-1] + 0.5 * (x[-1] - x[-2])
    return np.diff(edges)


def _weighted_percentile(values: np.ndarray, weights: np.ndarray, q: float) -> float:
    order = np.argsort(values)
    sorted_values = values[order]
    cumulative = np.cumsum(weights[order])
    target = (q / 100.0) * cumulative[-1]
    return float(sorted_values[min(int(np.searchsorted(cumulative, target)), len(values) - 1)])


def _stabilization_summary(point_dir: Path, cfg: dict) -> dict[str, object]:
    """Find field stabilization from the solver's accepted-step field changes.

    The rolling sum is a conservative upper bound on the change of any gap
    field over the configured window because each stored value is the maximum
    absolute field change across all gaps and x locations, normalized by E0.
    """
    settings = cfg.get("analysis", {})
    window_s = float(settings.get("stabilization_window_s", 100.0))
    tolerance = float(settings.get("stabilization_relative_tolerance", 0.001))
    consecutive = int(settings.get("stabilization_consecutive_samples", 3))
    with np.load(point_dir / "diagnostics.npz", allow_pickle=False) as state:
        times = np.asarray(state["time_s"], dtype=float)
        changes = np.asarray(state["max_gap_field_change_fraction"], dtype=float)
    if len(times) != len(changes) or len(times) == 0:
        raise ValueError(f"invalid time-step diagnostics in {point_dir}")
    flux_on_s = max(
        (float(event["time_s"]) for event in cfg.get("physical_program", {}).get("events", [])
         if event.get("flux_scale", 0.0) > 0.0),
        default=0.0,
    )
    rolling = np.full(len(times), np.nan, dtype=float)
    stable_hits = 0
    stabilization_time = None
    for index, time_s in enumerate(times):
        if time_s < flux_on_s + window_s:
            stable_hits = 0
            continue
        start = int(np.searchsorted(times, time_s - window_s, side="left"))
        rolling[index] = float(np.sum(changes[start + 1:index + 1]))
        if rolling[index] <= tolerance:
            stable_hits += 1
            if stable_hits >= consecutive and stabilization_time is None:
                stabilization_time = float(time_s)
        else:
            stable_hits = 0
    finite = np.flatnonzero(np.isfinite(rolling))
    final_metric = float(rolling[finite[-1]]) if len(finite) else float("nan")
    return {
        "stabilization_detected": stabilization_time is not None,
        "stabilization_time_s": stabilization_time,
        "stabilization_window_s": window_s,
        "stabilization_tolerance_delta_E_over_E0": tolerance,
        "stabilization_final_window_upper_bound_delta_E_over_E0": final_metric,
    }


def _write_material_field_maps(point_dir: Path, cfg: dict, end_time_s: float) -> Path:
    """Plot the saved 2D material maps and final potential-derived field."""
    with np.load(point_dir / "final_state.npz", allow_pickle=False) as state:
        x = np.asarray(state["x_nodes_m"], dtype=float)
        z = np.asarray(state["z_nodes_m"], dtype=float)
        potential = np.asarray(state["potential_V"], dtype=float).reshape(len(z), len(x))
        epsr = np.asarray(state["material_permittivity_F_m"], dtype=float) / EPSILON_0_F_M
        sigma = np.asarray(state["material_conductivity_S_m"], dtype=float)
        region = np.asarray(state["region_elem"], dtype=np.int8)

    dz_V, dx_V = np.gradient(potential, z, x)
    field_kV_cm = np.hypot(dx_V, dz_V) / 1.0e5
    x_mm, z_mm = x * 1.0e3, z * 1.0e3
    xc_mm = 0.5 * (x_mm[:-1] + x_mm[1:])
    zc_mm = 0.5 * (z_mm[:-1] + z_mm[1:])
    log_sigma = np.full_like(sigma, np.nan)
    positive_sigma = sigma > 0.0
    log_sigma[positive_sigma] = np.log10(sigma[positive_sigma])

    fig, axes = plt.subplots(2, 2, figsize=(12.0, 7.0), constrained_layout=True)
    images = [
        axes[0, 0].pcolormesh(x_mm, z_mm, epsr, shading="flat", cmap="viridis"),
        axes[0, 1].pcolormesh(x_mm, z_mm, log_sigma, shading="flat", cmap="magma"),
        axes[1, 0].pcolormesh(x_mm, z_mm, potential / 1.0e3, shading="auto", cmap="coolwarm"),
        axes[1, 1].pcolormesh(x_mm, z_mm, field_kV_cm, shading="auto", cmap="inferno"),
    ]
    titles = [
        ("Relative permittivity εᵣ", "εᵣ"),
        ("Conductivity log₁₀(σ [S/m])", "log₁₀ σ [S/m]"),
        ("Potential V", "V [kV]"),
        ("Electric-field magnitude from V", "|E| [kV/cm]"),
    ]
    detector_x0 = float(cfg.get("world", {}).get("detector_origin_x_mm", 0.0))
    detector_x1 = detector_x0 + float(cfg["geometry"]["domain_mm"])
    detector_z0 = float(cfg.get("world", {}).get("detector_origin_z_mm", 0.0))
    stack_height = (
        (int(cfg["geometry"]["n_gaps"]) + 1) * float(cfg["geometry"]["glass_thickness_mm"])
        + int(cfg["geometry"]["n_gaps"]) * float(cfg["geometry"]["gap_mm"])
    )
    spacers = region == 2
    for ax, image, (title, color_label) in zip(axes.flat, images, titles):
        ax.set_title(title)
        ax.set_xlabel("x [mm]")
        ax.set_ylabel("z [mm]")
        ax.set_xlim(detector_x0, detector_x1)
        ax.set_ylim(detector_z0, detector_z0 + stack_height)
        if np.any(spacers):
            ax.contour(xc_mm, zc_mm, spacers.astype(float), levels=[0.5],
                       colors=["black"], linewidths=0.45)
        fig.colorbar(image, ax=ax, label=color_label)
    fig.suptitle(
        f"{point_dir.name}: saved 2D slice at y=0; final state t={end_time_s:g} s",
        fontsize=12,
    )
    output = point_dir.parent.parent / "analysis" / f"{point_dir.name}_material_field_maps.png"
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=180)
    plt.close(fig)

    field_x = -dx_V / 1.0e5
    field_z = -dz_V / 1.0e5
    field_abs = np.hypot(field_x, field_z)
    abs_limit = float(np.nanpercentile(field_abs, 99.5))
    component_limit = float(np.nanpercentile(np.abs(np.concatenate((field_x.ravel(), field_z.ravel()))), 99.5))
    fig, axes = plt.subplots(1, 3, figsize=(14.0, 4.8), constrained_layout=True)
    components = [
        (field_abs, "|E| [kV/cm]", "inferno", 0.0, abs_limit),
        (field_x, "Eₓ [kV/cm]", "coolwarm", -component_limit, component_limit),
        (field_z, "E_z [kV/cm]", "coolwarm", -component_limit, component_limit),
    ]
    for ax, (values, label, cmap, vmin, vmax) in zip(axes, components):
        image = ax.pcolormesh(x_mm, z_mm, values, shading="auto", cmap=cmap, vmin=vmin, vmax=vmax)
        ax.set_title(label)
        ax.set_xlabel("x [mm]")
        ax.set_ylabel("z [mm]")
        ax.set_xlim(detector_x0, detector_x1)
        ax.set_ylim(detector_z0, detector_z0 + stack_height)
        if np.any(spacers):
            ax.contour(xc_mm, zc_mm, spacers.astype(float), levels=[0.5],
                       colors=["black"], linewidths=0.45)
        fig.colorbar(image, ax=ax, label=label)
    fig.suptitle(
        f"{point_dir.name}: x–z field components at t={end_time_s:g} s (Eᵧ is out of plane)",
        fontsize=12,
    )
    component_output = point_dir.parent.parent / "analysis" / f"{point_dir.name}_electric_field_components.png"
    fig.savefig(component_output, dpi=180)
    plt.close(fig)
    return output


def _point_rows(point_dir: Path) -> list[dict[str, object]]:
    manifest = json.loads((point_dir / "manifest.json").read_text(encoding="utf-8"))
    if not manifest["execution"].get("completed"):
        return []
    cfg = manifest["point"]["cfg"]
    point = manifest["point"]
    _write_material_field_maps(point_dir, cfg, float(manifest["execution"]["end_time_s"]))
    region_manifest = json.loads(
        (point_dir.parent.parent / "region_manifest.json").read_text(encoding="utf-8")
    )
    parameters = region_manifest["fixed_experiment_parameters"][point["point_id"]]
    with np.load(point_dir / "final_state.npz", allow_pickle=False) as state:
        x = np.asarray(state["x_nodes_m"], dtype=float)
        blocked = np.asarray(state["blocked_columns"], dtype=bool)
    analysis_point = point_dir.parent.parent / "analysis/common/points" / point_dir.name
    with np.load(analysis_point / "derived_state.npz") as state:
        fields = np.abs(np.asarray(state["gap_effective_fields_V_m"], dtype=float))
        current = np.abs(np.asarray(state["gap_current_density_A_cm2"], dtype=float))
    with np.load(analysis_point / "diagnostics.npz") as diagnostics:
        final_residual = float(np.asarray(diagnostics["final_stationary_residual_inf_A"]).item())
    if blocked.ndim == 1:
        blocked = np.broadcast_to(blocked, fields.shape)
    if fields.shape != current.shape or fields.shape != blocked.shape or fields.shape[-1] != len(x):
        raise ValueError(f"inconsistent field, current, mask, or mesh shapes in {point_dir}")
    weights = _dual_widths(x)
    nominal = float(cfg["electrical"]["voltage_per_gap_V"]) / (
        float(cfg["geometry"]["gap_mm"]) * 1.0e-3
    )
    stabilization = _stabilization_summary(point_dir, cfg)
    rows: list[dict[str, object]] = []
    execution = manifest["execution"]
    for gap_index, (field_row, current_row, blocked_row) in enumerate(zip(fields, current, blocked)):
        valid = (~blocked_row) & np.isfinite(field_row) & np.isfinite(current_row)
        if not np.any(valid):
            continue
        f = field_row[valid]
        c = current_row[valid]
        w = weights[valid]
        mean_field = float(np.average(f, weights=w))
        rows.append({
            "point_id": point["point_id"],
            "abstract_experiment": str(point["point_id"]).split("__", 1)[0],
            "gap_index_1based": gap_index + 1,
            "rate_Hz_cm2": float(parameters["rate_Hz_cm2"]),
            "closure": cfg["rate_loading"]["deposited_charge_model"],
            "nominal_field_kV_cm": nominal / 1.0e5,
            "width_weighted_mean_field_kV_cm": mean_field / 1.0e5,
            "field_change_percent": 100.0 * (mean_field / nominal - 1.0),
            "field_p10_kV_cm": _weighted_percentile(f, w, 10.0) / 1.0e5,
            "field_p50_kV_cm": _weighted_percentile(f, w, 50.0) / 1.0e5,
            "field_p90_kV_cm": _weighted_percentile(f, w, 90.0) / 1.0e5,
            "width_weighted_mean_deposition_current_density_A_cm2": float(np.average(c, weights=w)),
            "end_time_s": float(execution["end_time_s"]),
            "accepted_supersteps": int(execution["supersteps"]),
            "stop_reason": execution["stop_reason"],
            "final_stationary_residual_inf_A": final_residual,
            **stabilization,
        })
    return rows


def _write_control_comparison(active_run: Path, control_run: Path) -> Path:
    """Write an active-minus-dark comparison using separately stored runs."""
    active_points = {
        (row["abstract_experiment"], int(row["gap_index_1based"])): row
        for point_dir in sorted((active_run / "points").iterdir())
        if point_dir.is_dir()
        for row in _point_rows(point_dir)
    }
    control_points = {
        (row["abstract_experiment"], int(row["gap_index_1based"])): row
        for point_dir in sorted((control_run / "points").iterdir())
        if point_dir.is_dir()
        for row in _point_rows(point_dir)
    }
    pairs = (
        ("three_gap_reference", "three_gap_no_flux_control"),
        ("dfh_five_gap", "dfh_five_gap_no_flux_control"),
    )
    rows = []
    for active_name, control_name in pairs:
        for key in sorted(k for k in active_points if k[0] == active_name):
            gap_index = key[1]
            control_key = (control_name, gap_index)
            if control_key not in control_points:
                raise ValueError(f"missing matched gap {gap_index} for {control_name}")
            active, control = active_points[key], control_points[control_key]
            if not np.isclose(float(active["nominal_field_kV_cm"]), float(control["nominal_field_kV_cm"])):
                raise ValueError(f"nominal field differs for {active_name} and {control_name}")
            active_field = float(active["width_weighted_mean_field_kV_cm"])
            control_field = float(control["width_weighted_mean_field_kV_cm"])
            rows.append({
                "active_experiment": active_name,
                "control_experiment": control_name,
                "gap_index_1based": gap_index,
                "rate_Hz_cm2": active["rate_Hz_cm2"],
                "nominal_field_kV_cm": active["nominal_field_kV_cm"],
                "active_mean_field_kV_cm": active_field,
                "dark_control_mean_field_kV_cm": control_field,
                "irradiation_shift_kV_cm": active_field - control_field,
                "irradiation_shift_percent_of_dark": 100.0 * (active_field / control_field - 1.0),
                "active_mean_deposition_current_density_A_cm2": active["width_weighted_mean_deposition_current_density_A_cm2"],
                "control_mean_deposition_current_density_A_cm2": control["width_weighted_mean_deposition_current_density_A_cm2"],
                "active_stabilization_time_s": active["stabilization_time_s"],
                "control_stabilization_time_s": control["stabilization_time_s"],
                "active_run": active_run.name,
                "control_run": control_run.name,
            })
    if not rows:
        raise RuntimeError("no matched active and zero-flux fixed experiments were found")

    output = active_run / "analysis" / "active_vs_dark_control.csv"
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    fig, (field_ax, shift_ax) = plt.subplots(1, 2, figsize=(11.0, 4.6))
    for active_name, control_name in pairs:
        selected = [r for r in rows if r["active_experiment"] == active_name]
        if not selected:
            continue
        gaps = [int(r["gap_index_1based"]) for r in selected]
        field_ax.plot(gaps, [float(r["dark_control_mean_field_kV_cm"]) for r in selected],
                      marker="o", linestyle="--", label=f"{active_name.replace('_', ' ')}: dark")
        field_ax.plot(gaps, [float(r["active_mean_field_kV_cm"]) for r in selected],
                      marker="s", label=f"{active_name.replace('_', ' ')}: irradiated")
        shift_ax.plot(gaps, [float(r["irradiation_shift_percent_of_dark"]) for r in selected],
                      marker="o", label=active_name.replace("_", " "))
    field_ax.set_xlabel("Gap index")
    field_ax.set_ylabel("Width-weighted mean effective field [kV/cm]")
    field_ax.set_title("Matched dark and irradiated states")
    field_ax.grid(alpha=0.25)
    field_ax.legend(fontsize=8)
    shift_ax.axhline(0.0, color="black", linewidth=0.8)
    shift_ax.set_xlabel("Gap index")
    shift_ax.set_ylabel("Irradiation shift relative to dark [%]")
    shift_ax.set_title("Active minus matched zero-flux control")
    shift_ax.grid(alpha=0.25)
    shift_ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(active_run / "analysis" / "active_vs_dark_control.svg")
    plt.close(fig)
    report = [
        "# Irradiated versus matched dark comparison",
        "",
        f"Active run: `{active_run.name}`  ",
        f"Zero-flux control run: `{control_run.name}`",
        "",
        "The values below subtract each geometry's own zero-flux field from its irradiated field. They therefore isolate the change associated with the irradiation setting more directly than comparing either geometry against nominal field alone.",
        "",
        "| Geometry | Mean irradiation shift across gaps | Relative to nominal field | Active stabilization time |",
        "|---|---:|---:|---:|",
    ]
    for active_name, _control_name in pairs:
        selected = [row for row in rows if row["active_experiment"] == active_name]
        if not selected:
            continue
        mean_shift = float(np.mean([float(row["irradiation_shift_kV_cm"]) for row in selected]))
        nominal = float(selected[0]["nominal_field_kV_cm"])
        times = [float(row["active_stabilization_time_s"]) for row in selected
                 if row["active_stabilization_time_s"] not in (None, "")]
        stabilization = f"{max(times):.3f} s" if times else "not detected"
        report.append(
            f"| {active_name.replace('_', ' ')} | {mean_shift:+.4f} kV/cm | "
            f"{100.0 * mean_shift / nominal:+.3f}% | {stabilization} |"
        )
    report.extend([
        "",
        "These geometries differ in gap count, gap width, nominal field, glass thickness and resistivity, spacer arrangement, and HV-feed model. The comparison tests transfer of the closure and the qualitative response; it does not identify a causal gap-count effect. The 0.17 mm DFH-inspired case uses interpolation in a LUT whose native gap curves are 0.1, 0.2, and 0.3 mm, and the closure is not calibrated to the DFH gas mixture.",
        "",
    ])
    (active_run / "analysis" / "active_vs_dark_control.md").write_text(
        "\n".join(report), encoding="utf-8"
    )
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, help="active proposal run directory")
    parser.add_argument("--control-run", type=Path, help="separate matched zero-flux run")
    args = parser.parse_args()
    run = args.run.resolve()
    points = run / "points"
    rows = [row for path in sorted(points.iterdir()) if path.is_dir() for row in _point_rows(path)]
    if not rows:
        raise RuntimeError("no completed fixed experiments are available for analysis")
    csv_path = run / "analysis" / "lippmann_riegler_multigap_equilibrium.csv"
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    fig, ax = plt.subplots(figsize=(8.0, 5.0))
    for setup in sorted({str(row["abstract_experiment"]) for row in rows}):
        selected = [row for row in rows if row["abstract_experiment"] == setup]
        rates = sorted({float(row["rate_Hz_cm2"]) for row in selected})
        for rate in rates:
            at_rate = [row for row in selected if float(row["rate_Hz_cm2"]) == rate]
            gaps = [int(row["gap_index_1based"]) for row in at_rate]
            fields = [float(row["width_weighted_mean_field_kV_cm"]) for row in at_rate]
            label = setup.replace("_", " ") + ("; no flux" if rate == 0.0 else f"; {rate:g} Hz/cm²")
            ax.plot(gaps, fields, marker="o", label=label)
    ax.set_xlabel("Gap index")
    ax.set_ylabel("Width-weighted mean effective field [kV/cm]")
    ax.set_title("Lippmann–Riegler q(E,P,g): stabilized field by gap")
    ax.grid(alpha=0.25)
    ax.legend()
    fig.tight_layout()
    fig.savefig(run / "analysis" / "lippmann_riegler_multigap_equilibrium.svg")
    plt.close(fig)
    print(csv_path)
    if args.control_run is not None:
        comparison = _write_control_comparison(run, args.control_run.resolve())
        print(comparison)


if __name__ == "__main__":
    main()
