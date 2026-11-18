#!/usr/bin/env python3
from __future__ import annotations

"""Study a small two-disk assembly error in a three-gap RPC.

One disk is present in each gap. The middle disk remains at the nominal center;
the lower and upper disks are displaced by opposite signed fractions of the
disk diameter. The baseline is the same detector with all three disks aligned.
Only geometry configuration changes; both variants use the canonical WORLD,
simulation facade, deposition model and time integration.
"""

import argparse
import copy
import json
import sys
from dataclasses import replace
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "software" / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from mrpc_sim.step_1_deposition.deposition import ZERO_SPREAD_BACKEND
from mrpc_sim.operating_points import case_end_time
from mrpc_sim.result_store import save_point_result
from mrpc_sim.rpc_world import build_rpc_world_mesh, build_rpc_world_setup
from mrpc_sim.step_2_eqs_evolution.simulation import FixedTimeStop, RecordingPolicy, spec_from_case

from spacer_variant_tools import (
    PreparedWorldRPCSimulation,
    git_revision,
    write_csv_rows,
    write_json,
)


STUDY_ID = "small_disk_assembly_stagger"


def load_base_config(path: Path, charge_model: str) -> dict:
    cfg = json.loads(path.read_text(encoding="utf-8"))
    if int(cfg["geometry"]["n_gaps"]) != 3:
        raise ValueError("small assembly-stagger study requires exactly three gas gaps")
    cfg["rate_loading"]["deposited_charge_model"] = charge_model
    cfg["deposition"] = {"backend": ZERO_SPREAD_BACKEND}
    return cfg


def variant_config(base: dict, *, variant: str, offset_fraction: float) -> dict:
    cfg = copy.deepcopy(base)
    diameter_mm = float(cfg["geometry"]["spacer_width_mm"])
    offset_mm = float(offset_fraction) * diameter_mm
    if variant == "aligned":
        offsets = [[0.0], [0.0], [0.0]]
    elif variant == "assembly_stagger":
        offsets = [[-offset_mm], [0.0], [offset_mm]]
    else:
        raise ValueError(f"unknown geometry variant {variant!r}")
    cfg["geometry"]["spacer_center_offsets_mm_by_gap"] = offsets
    cfg["study_geometry_variant"] = {
        "study": STUDY_ID,
        "variant": variant,
        "disk_diameter_mm": diameter_mm,
        "offset_fraction_of_diameter": float(offset_fraction),
        "outer_disk_offset_magnitude_mm": offset_mm,
        "offsets_mm_by_gap": offsets,
        "assembly_interpretation": "middle disk nominal; lower/upper disks displaced oppositely",
    }
    return cfg


def _merge_axis(*arrays) -> np.ndarray:
    out: list[float] = []
    for value in sorted(np.concatenate([np.asarray(a, dtype=float) for a in arrays])):
        if not out or not np.isclose(value, out[-1], rtol=0.0, atol=1e-14):
            out.append(float(value))
    return np.asarray(out)


def build_pair(base: dict, *, case: str, offset_fraction: float):
    simulations = {}
    setups = {}
    specs = {}
    meshes = {}
    for variant in ("aligned", "assembly_stagger"):
        cfg = variant_config(base, variant=variant, offset_fraction=offset_fraction)
        spec = spec_from_case(cfg, case, "aligned", "disk")
        spec = replace(
            spec,
            point_id=f"{case}__{variant}",
            label=f"{case} / {variant}",
        )
        setup = build_rpc_world_setup(
            cfg,
            "aligned",
            "disk",
            float(spec.rho_ohm_cm) / 100.0,
        )
        specs[variant] = spec
        setups[variant] = setup
        meshes[variant] = build_rpc_world_mesh(cfg, setup, "aligned", "disk")

    shared_mesh = (
        _merge_axis(meshes["aligned"][0], meshes["assembly_stagger"][0]),
        _merge_axis(meshes["aligned"][1], meshes["assembly_stagger"][1]),
    )
    for variant in ("aligned", "assembly_stagger"):
        simulations[variant] = PreparedWorldRPCSimulation(
            specs[variant],
            setups[variant],
            mesh_nodes=shared_mesh,
        )
    return simulations, setups, shared_mesh


def plot_geometry(simulations, output: Path) -> Path:
    cmap = ListedColormap(["#8a6f5a", "#d8f2ff", "#efb13f", "#eef5fa"])
    fig, axes = plt.subplots(2, 1, figsize=(8.5, 5.8), sharex=True, sharey=True)
    center_mm = 0.5 * float(simulations["aligned"].model.detector_object.metadata["width_m"]) * 1e3
    for ax, variant, title in (
        (axes[0], "aligned", "Nominal assembly: all disks aligned"),
        (axes[1], "assembly_stagger", "Assembly error: outer disks shifted by ±25% of diameter"),
    ):
        model = simulations[variant].model
        image = np.full(model.world_role_elem.shape, 3, dtype=int)
        image[model.world_role_elem == "resistive_plate"] = 0
        image[model.world_role_elem == "gas_gap"] = 1
        image[model.world_role_elem == "spacer"] = 2
        ax.pcolormesh(model.x * 1e3, model.z * 1e3, image, cmap=cmap, vmin=-0.5, vmax=3.5, shading="flat")
        centers = [float(values[0] * 1e3) for values in model.spacer_centers_by_gap]
        for gap, x_mm in enumerate(centers):
            lo, hi = model.gap_bounds_z_m[gap]
            ax.plot(x_mm, 0.5 * (lo + hi) * 1e3, "ko", ms=2.5)
            ax.annotate(f"{x_mm - center_mm:+.2f} mm", (x_mm, 0.5 * (lo + hi) * 1e3), xytext=(4, 2), textcoords="offset points", fontsize=7)
        ax.set_xlim(center_mm - 3.0, center_mm + 3.0)
        ax.set_aspect("equal", adjustable="box")
        ax.set_ylabel("z [mm]")
        ax.set_title(title)
        ax.grid(True, alpha=0.22)
    axes[-1].set_xlabel("x [mm]")
    fig.suptitle("Three-gap disk-spacer assembly geometry")
    fig.tight_layout()
    path = output / "geometry_comparison.png"
    fig.savefig(path, dpi=220)
    plt.close(fig)
    return path


def plot_final_potential(results, output: Path) -> Path:
    baseline = results["aligned"]
    staggered = results["assembly_stagger"]
    grids = [baseline.model.potential_grid(baseline.V), staggered.model.potential_grid(staggered.V)]
    difference_V = grids[1] - grids[0]
    limit = max(float(np.percentile(np.abs(difference_V), 99.5)), 1e-12)
    fig, axes = plt.subplots(3, 1, figsize=(11.0, 7.8), sharex=True, sharey=True)
    for ax, model, grid, title in (
        (axes[0], baseline.model, grids[0] / 1e3, "Aligned final potential"),
        (axes[1], staggered.model, grids[1] / 1e3, "Small-stagger final potential"),
    ):
        image = ax.pcolormesh(model.x * 1e3, model.z * 1e3, grid, cmap="viridis", vmin=0.0, vmax=model.V_HV / 1e3, shading="auto")
        ax.set_title(title)
        ax.set_ylabel("z [mm]")
        ax.grid(True, alpha=0.2)
    diff_image = axes[2].pcolormesh(baseline.model.x * 1e3, baseline.model.z * 1e3, difference_V, cmap="seismic", vmin=-limit, vmax=limit, shading="auto")
    axes[2].set_title("Assembly stagger minus aligned [V]")
    axes[2].set_ylabel("z [mm]")
    axes[2].set_xlabel("x [mm]")
    axes[2].grid(True, alpha=0.2)
    fig.colorbar(image, ax=axes[:2], label="Potential [kV] (shared scale)", fraction=0.025, pad=0.02)
    fig.colorbar(diff_image, ax=axes[2], label="Potential difference [V]", fraction=0.025, pad=0.02)
    fig.suptitle("Final potential impact of a 25%-diameter disk assembly error")
    fig.subplots_adjust(left=0.08, right=0.88, bottom=0.08, top=0.92, hspace=0.30)
    path = output / "final_potential_comparison.png"
    fig.savefig(path, dpi=220)
    plt.close(fig)

    center = 0.5 * (baseline.model.detector_x_min_m + baseline.model.detector_x_max_m)
    fig, ax = plt.subplots(figsize=(9.0, 3.5))
    image = ax.pcolormesh(
        baseline.model.x * 1e3,
        baseline.model.z * 1e3,
        difference_V,
        cmap="seismic",
        vmin=-limit,
        vmax=limit,
        shading="auto",
    )
    ax.set_xlim((center - 5e-3) * 1e3, (center + 5e-3) * 1e3)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlabel("x [mm]")
    ax.set_ylabel("z [mm]")
    ax.set_title("Final potential difference around the three-disk stack")
    ax.grid(True, alpha=0.2)
    fig.colorbar(image, ax=ax, label="Assembly stagger minus aligned [V]")
    fig.tight_layout()
    fig.savefig(output / "final_potential_difference_zoom.png", dpi=220)
    plt.close(fig)
    return path


def plot_gap_fields(results, output: Path) -> Path:
    baseline = results["aligned"]
    fig, axes = plt.subplots(3, 1, figsize=(9.0, 7.2), sharex=True, sharey=True)
    for gap, ax in enumerate(axes):
        for variant, label in (("aligned", "aligned"), ("assembly_stagger", "25% D assembly stagger")):
            result = results[variant]
            values = 100.0 * (np.abs(result.model.gap_effective_fields(result.V)[gap]) / result.model.E0 - 1.0)
            values = values.astype(float)
            values[result.model.blocked_columns[gap]] = np.nan
            ax.plot(result.model.x * 1e3, values, label=label)
        ax.set_ylabel(f"Gap {gap + 1}\nΔE/E₀ [%]")
        ax.grid(True, alpha=0.25)
    axes[0].legend()
    axes[-1].set_xlabel("x [mm]")
    center = 0.5 * (baseline.model.detector_x_min_m + baseline.model.detector_x_max_m) * 1e3
    axes[-1].set_xlim(center - 5.0, center + 5.0)
    fig.suptitle("Final effective gas field near the disk stack")
    fig.tight_layout()
    path = output / "final_effective_gap_fields.png"
    fig.savefig(path, dpi=220)
    plt.close(fig)
    return path


def summary_rows(results, *, case: str, offset_fraction: float):
    baseline = results["aligned"]
    staggered = results["assembly_stagger"]
    potential_difference = staggered.V - baseline.V
    x_center = 0.5 * (baseline.model.detector_x_min_m + baseline.model.detector_x_max_m)
    near_nodes = np.abs(baseline.model.x - x_center) <= 5e-3
    potential_grid = baseline.model.potential_grid(potential_difference)
    rows = []
    for gap in range(3):
        a = np.abs(baseline.model.gap_effective_fields(baseline.V)[gap]) / baseline.model.E0
        b = np.abs(staggered.model.gap_effective_fields(staggered.V)[gap]) / staggered.model.E0
        active = ~(baseline.model.blocked_columns[gap] | staggered.model.blocked_columns[gap])
        delta_pp = 100.0 * (b[active] - a[active])
        near_active = active & (np.abs(baseline.model.x - x_center) <= 5e-3)
        near_delta_pp = 100.0 * (b[near_active] - a[near_active])
        rows.append(
            {
                "study": STUDY_ID,
                "case": case,
                "gap_index": gap,
                "offset_fraction_of_diameter": float(offset_fraction),
                "outer_disk_offset_mm": float(offset_fraction * baseline.model.spacer_width * 1e3),
                "active_mean_field_difference_pp": float(np.mean(delta_pp)),
                "active_rms_field_difference_pp": float(np.sqrt(np.mean(delta_pp**2))),
                "active_max_abs_field_difference_pp": float(np.max(np.abs(delta_pp))),
                "near_stack_mean_abs_field_difference_pp": float(np.mean(np.abs(near_delta_pp))),
                "near_stack_max_abs_field_difference_pp": float(np.max(np.abs(near_delta_pp))),
                "global_max_abs_potential_difference_V": float(np.max(np.abs(potential_difference))),
                "near_stack_max_abs_potential_difference_V": float(np.max(np.abs(potential_grid[:, near_nodes]))),
                "end_time_s": float(staggered.end_time_s),
                "aligned_supersteps": int(baseline.supersteps),
                "assembly_stagger_supersteps": int(staggered.supersteps),
            }
        )
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=REPO / "configs/global/defaults/default.json")
    parser.add_argument("--output", type=Path, default=REPO / "results/small_disk_assembly_stagger_study/manual")
    parser.add_argument("--case", default="lowR_hi")
    parser.add_argument("--offset-fraction", type=float, default=0.25)
    parser.add_argument("--charge-model", default="lippmann_riegler_qEg_lut")
    parser.add_argument("--geometry-only", action="store_true")
    args = parser.parse_args()
    if not 0.0 < args.offset_fraction < 1.0:
        parser.error("--offset-fraction must lie strictly between 0 and 1")

    base = load_base_config(args.config, args.charge_model)
    simulations, _, shared_mesh = build_pair(base, case=args.case, offset_fraction=args.offset_fraction)
    args.output.mkdir(parents=True, exist_ok=True)
    geometry_path = plot_geometry(simulations, args.output)
    print(f"Geometry map: {geometry_path}")

    results = None
    rows = []
    if not args.geometry_only:
        results = {}
        for variant, simulation in simulations.items():
            print(f"Running {variant} ...", flush=True)
            result = simulation.run_transient(
                stop_policy=FixedTimeStop(case_end_time(simulation.spec.cfg, args.case)),
                recording_policy=RecordingPolicy.final_only(),
            )
            save_point_result(result, args.output / "raw" / variant)
            results[variant] = result
        plot_final_potential(results, args.output)
        plot_gap_fields(results, args.output)
        rows = summary_rows(results, case=args.case, offset_fraction=args.offset_fraction)
        write_csv_rows(args.output / "summary.csv", rows)
        np.savez_compressed(
            args.output / "final_comparison_raw.npz",
            x_nodes_m=shared_mesh[0],
            z_nodes_m=shared_mesh[1],
            aligned_potential_V=results["aligned"].V,
            assembly_stagger_potential_V=results["assembly_stagger"].V,
        )

    write_json(
        args.output / "study_metadata.json",
        {
            "study": STUDY_ID,
            "repository_revision": git_revision(REPO),
            "config": str(args.config),
            "case": args.case,
            "charge_model": args.charge_model,
            "deposition_backend": ZERO_SPREAD_BACKEND,
            "disk_diameter_mm": float(base["geometry"]["spacer_width_mm"]),
            "offset_fraction_of_diameter": float(args.offset_fraction),
            "outer_disk_offset_mm": float(args.offset_fraction * base["geometry"]["spacer_width_mm"]),
            "aligned_offsets_mm_by_gap": [[0.0], [0.0], [0.0]],
            "assembly_error_offsets_mm_by_gap": [
                [-float(args.offset_fraction * base["geometry"]["spacer_width_mm"])],
                [0.0],
                [float(args.offset_fraction * base["geometry"]["spacer_width_mm"])],
            ],
            "geometry_only": bool(args.geometry_only),
            "architectural_changes": False,
            "controlled_variables": "Only disk center positions change; detector, materials, rate, mesh nodes and numerical policy are shared.",
            "summary": rows,
        },
    )


if __name__ == "__main__":
    main()
