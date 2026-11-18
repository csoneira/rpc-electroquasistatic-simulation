#!/usr/bin/env python3
from __future__ import annotations

"""Compare two HV boundary treatments on the same spacer-free closed RPC."""

import argparse
import copy
import sys
from dataclasses import replace
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.ticker import FormatStrFormatter
import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "software" / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from mrpc_sim.config import load_config
from mrpc_sim.step_1_deposition.deposition import ZERO_SPREAD_BACKEND
from mrpc_sim.operating_points import case_end_time
from mrpc_sim.result_store import save_point_result
from mrpc_sim.rpc_world import build_rpc_world_setup
from mrpc_sim.step_2_eqs_evolution.simulation import FixedTimeStop, RecordingPolicy, spec_from_case

from compare_external_hv_feed import (
    ROUTING_MATERIAL_ID,
    finite_feed_setup,
    shared_routing_mesh,
)
from spacer_variant_tools import PreparedWorldRPCSimulation, git_revision, write_json


STUDY_ID = "closed_rpc_hv_boundary_comparison"


def prepare_config(path: Path) -> dict:
    cfg = copy.deepcopy(load_config(path))
    if int(cfg["geometry"]["n_gaps"]) != 1:
        raise ValueError("closed RPC boundary study requires exactly one gas gap")
    cfg["rate_loading"]["deposited_charge_model"] = "lippmann_riegler_qEg_lut"
    cfg["deposition"] = {"backend": ZERO_SPREAD_BACKEND}
    return cfg


def build_pair(cfg: dict, *, case: str, zero_rate: bool = False):
    local = copy.deepcopy(cfg)
    if zero_rate:
        local["temporal2d"]["adaptive_time"].update(
            {
                "dt_min_s": 1e-10,
                "dt_initial_s": 1e-10,
                "dt_max_s": 1e-8,
                "max_gap_field_change_fraction": 1.0,
                "grow_below_fraction": 0.1,
            }
        )
    spec = spec_from_case(local, case, "aligned", "disk")
    if zero_rate:
        spec = replace(spec, rate_hz_cm2=0.0, point_id=f"{case}__zero_rate")
    direct_setup = build_rpc_world_setup(
        local,
        "aligned",
        "disk",
        float(spec.rho_ohm_cm) / 100.0,
    )
    routed_setup = finite_feed_setup(direct_setup, local)
    fixed_surface_world = replace(
        routed_setup.world,
        surfaces=direct_setup.world.surfaces,
        metadata={
            **dict(routed_setup.world.metadata),
            "hv_feed": "fixed_detector_surfaces_and_terminal_points_with_identical_routing_geometry",
        },
    )
    fixed_surface_setup = replace(routed_setup, world=fixed_surface_world)
    mesh = shared_routing_mesh(local, routed_setup, "aligned")
    return {
        "fixed_electrodes": PreparedWorldRPCSimulation(spec, fixed_surface_setup, mesh_nodes=mesh),
        "routed_source": PreparedWorldRPCSimulation(spec, routed_setup, mesh_nodes=mesh),
    }, mesh


def plot_geometry(pair, output: Path) -> Path:
    direct = pair["fixed_electrodes"].model
    routed = pair["routed_source"].model
    cmap = ListedColormap(["#eef5fa", "#8a6f5a", "#d8f2ff", "#d62728", "#c9b2de"])
    fig, axes = plt.subplots(2, 1, figsize=(11.0, 5.4), sharex=True, sharey=True)
    for ax, model, title in (
        (axes[0], direct, "Identical geometry: fixed electrode-surface potentials"),
        (axes[1], routed, "Identical geometry: fixed remote source points"),
    ):
        roles = model.world_role_elem
        image = np.zeros(roles.shape, dtype=int)
        image[roles == "resistive_plate"] = 1
        image[roles == "gas_gap"] = 2
        image[np.isin(roles, ("metal_electrode", "conductive_lead"))] = 3
        image[roles == "hv_source_enclosure"] = 4
        ax.pcolormesh(model.x * 1e3, model.z * 1e3, image, cmap=cmap, vmin=-0.5, vmax=4.5, shading="flat")
        for point in model.world.points:
            ax.scatter(point.x_m * 1e3, point.z_m * 1e3, color="black", s=30, zorder=8)
        ax.set_aspect("equal", adjustable="box")
        ax.set_ylabel("z [mm]")
        ax.set_title(title)
        ax.grid(True, alpha=0.22)
    axes[-1].set_xlabel("x [mm]")
    fig.suptitle("Spacer-free one-gap RPC: identical geometry, different Dirichlet locations")
    fig.tight_layout()
    path = output / "geometry_comparison.png"
    fig.savefig(path, dpi=220)
    plt.close(fig)
    return path


def _plot_final(results, output: Path) -> tuple[Path, Path]:
    direct, routed = results["fixed_electrodes"], results["routed_source"]
    grids = [direct.model.potential_grid(direct.V), routed.model.potential_grid(routed.V)]
    difference = grids[1] - grids[0]
    limit = max(float(np.percentile(np.abs(difference), 99.5)), 1e-12)
    fig, axes = plt.subplots(3, 1, figsize=(10.5, 8.0), sharex=True, sharey=True)
    for ax, model, grid, title in (
        (axes[0], direct.model, grids[0] / 1e3, "Fixed electrode potentials"),
        (axes[1], routed.model, grids[1] / 1e3, "Finite routing to external source points"),
    ):
        absolute = ax.pcolormesh(model.x * 1e3, model.z * 1e3, grid, cmap="viridis", vmin=0.0, vmax=model.V_HV / 1e3, shading="auto")
        ax.set_title(title)
        ax.set_ylabel("z [mm]")
        ax.grid(True, alpha=0.2)
    delta = axes[2].pcolormesh(direct.model.x * 1e3, direct.model.z * 1e3, difference, cmap="seismic", vmin=-limit, vmax=limit, shading="auto")
    axes[2].set_title("Routed source minus fixed electrodes")
    axes[2].set_ylabel("z [mm]")
    axes[2].set_xlabel("x [mm]")
    axes[2].grid(True, alpha=0.2)
    fig.colorbar(absolute, ax=axes[:2], label="Potential [kV] (shared scale)", fraction=0.025, pad=0.02)
    fig.colorbar(delta, ax=axes[2], label="Potential difference [V]", fraction=0.025, pad=0.02)
    fig.suptitle("Final potential: identical spacer-free RPC geometry")
    fig.subplots_adjust(left=0.08, right=0.88, bottom=0.08, top=0.92, hspace=0.30)
    potential_path = output / "final_potential_comparison.png"
    fig.savefig(potential_path, dpi=220)
    plt.close(fig)

    x = direct.model.x * 1e3
    inside = (x >= direct.model.detector_x_min_m * 1e3 - 1e-12) & (x <= direct.model.detector_x_max_m * 1e3 + 1e-12)
    fields = [100.0 * (np.abs(result.model.gap_effective_fields(result.V)[0]) / result.model.E0 - 1.0) for result in (direct, routed)]
    field_difference = fields[1] - fields[0]
    fig, axes = plt.subplots(2, 1, figsize=(9.0, 6.0), sharex=True, gridspec_kw={"height_ratios": [2.2, 1.0]})
    axes[0].plot(x[inside], fields[0][inside], label="fixed electrode potentials", linewidth=2.2)
    axes[0].plot(x[inside], fields[1][inside], "--", label="finite routed source", linewidth=1.6)
    axes[0].set_ylabel("ΔE/E₀ [%]")
    axes[0].yaxis.set_major_formatter(FormatStrFormatter("%.6f"))
    axes[0].set_title("Final effective field in the spacer-free gas gap")
    axes[0].grid(True, alpha=0.25)
    axes[0].legend()
    axes[1].plot(x[inside], 1e6 * field_difference[inside], color="black")
    axes[1].axhline(0.0, color="0.5", linewidth=0.8)
    axes[1].set_xlabel("x [mm]")
    axes[1].set_ylabel("routed − fixed\n[10⁻⁶ percentage points]")
    axes[1].grid(True, alpha=0.25)
    fig.tight_layout()
    field_path = output / "final_effective_gap_field.png"
    fig.savefig(field_path, dpi=220)
    plt.close(fig)
    return potential_path, field_path


def _summary(results) -> dict:
    direct, routed = results["fixed_electrodes"], results["routed_source"]
    potential_difference = routed.V - direct.V
    direct_field = np.abs(direct.model.gap_effective_fields(direct.V)[0]) / direct.model.E0
    routed_field = np.abs(routed.model.gap_effective_fields(routed.V)[0]) / routed.model.E0
    delta_pp = 100.0 * (routed_field - direct_field)
    route_elem = routed.model.material_id_elem == ROUTING_MATERIAL_ID
    route_nodes = np.zeros((routed.model.nz, routed.model.nx), dtype=bool)
    jj, ii = np.where(route_elem)
    route_nodes[jj, ii] = route_nodes[jj + 1, ii] = route_nodes[jj, ii + 1] = route_nodes[jj + 1, ii + 1] = True
    return {
        "end_time_s": float(routed.end_time_s),
        "direct_supersteps": int(direct.supersteps),
        "routed_supersteps": int(routed.supersteps),
        "maximum_absolute_potential_difference_V": float(np.max(np.abs(potential_difference))),
        "mean_absolute_gap_field_difference_pp": float(np.mean(np.abs(delta_pp))),
        "maximum_absolute_gap_field_difference_pp": float(np.max(np.abs(delta_pp))),
        "routed_fixed_node_count": int(routed.model.fixed_idx.size),
        "route_potential_min_V": float(np.min(routed.V[route_nodes.ravel()])),
        "route_potential_max_V": float(np.max(routed.V[route_nodes.ravel()])),
        "all_potentials_finite": bool(np.all(np.isfinite(direct.V)) and np.all(np.isfinite(routed.V))),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=REPO / "legacy/configs/studies/closed_rpc_hv_boundary/closed_rpc_hv_boundary_study.json")
    parser.add_argument("--output", type=Path, default=REPO / "results/closed_rpc_hv_boundary_study/manual")
    parser.add_argument("--case", default="lowR_hi")
    parser.add_argument("--geometry-only", action="store_true")
    args = parser.parse_args()
    cfg = prepare_config(args.config)
    pair, mesh = build_pair(cfg, case=args.case)
    args.output.mkdir(parents=True, exist_ok=True)
    geometry = plot_geometry(pair, args.output)
    print(f"Geometry map: {geometry}")

    summary = None
    if not args.geometry_only:
        results = {}
        for name, simulation in pair.items():
            print(f"Running {name} ...", flush=True)
            result = simulation.run_transient(
                stop_policy=FixedTimeStop(case_end_time(simulation.spec.cfg, args.case)),
                recording_policy=RecordingPolicy.final_only(),
            )
            save_point_result(result, args.output / "raw" / name)
            results[name] = result
        _plot_final(results, args.output)
        summary = _summary(results)
        np.savez_compressed(
            args.output / "final_comparison_raw.npz",
            x_nodes_m=mesh[0],
            z_nodes_m=mesh[1],
            fixed_electrode_potential_V=results["fixed_electrodes"].V,
            routed_source_potential_V=results["routed_source"].V,
        )

    write_json(
        args.output / "study_metadata.json",
        {
            "study": STUDY_ID,
            "repository_revision": git_revision(REPO),
            "config": str(args.config),
            "case": args.case,
            "geometry": {
                "n_gaps": 1,
                "gap_mm": float(cfg["geometry"]["gap_mm"]),
                "glass_thickness_mm": float(cfg["geometry"]["glass_thickness_mm"]),
                "domain_mm": float(cfg["geometry"]["domain_mm"]),
                "spacers_inside_detector": 0,
            },
            "routing": dict(cfg["study_hv_routing"]),
            "controlled_comparison": "Identical detector, materials, rate, mesh and numerical policy; only HV boundary/feed treatment changes.",
            "summary": summary,
        },
    )


if __name__ == "__main__":
    main()
