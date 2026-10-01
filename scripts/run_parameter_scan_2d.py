#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time

import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
from matplotlib.patches import Circle, Rectangle
import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from mrpc_sim.progress import ProgressBar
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
            "base_config": str(base_path),
            **definition,
            "resolved_end_time_s": end_time_s,
        },
    )

    bar = ProgressBar(f"2D scan {args.scan}")
    summaries = []
    total = len(points)
    for completed, point in enumerate(points):
        point_id = point["point_id"]
        parameters = point["parameters"]
        cfg = config_for_point(base_cfg, parameters)
        run_dir = points_root / point_id
        spec = {
            "scan": args.scan,
            "base_config": str(base_path),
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
            _json_dump(summary_path, summary)

        summaries.append(summary)
        frame = pd.DataFrame(summaries).sort_values("point_id")
        frame.to_csv(data_root / "scan_summary.csv", index=False)
        _plot_point(
            run_dir / "equilibrium_2d.npz",
            cfg,
            parameters,
            point_figures / f"{point_id}_representative_gap_field.png",
        )
        bar.update((completed + 1) / total, point_id)

    summary = pd.DataFrame(summaries).sort_values("point_id")
    _plot_responses(summary, definition, figures_root)
    bar.finish("scan complete")
    print(f"Saved {len(summary)} scan points to {out}")


if __name__ == "__main__":
    main()
