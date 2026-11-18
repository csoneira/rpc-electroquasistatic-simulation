#!/usr/bin/env python3
from __future__ import annotations

"""Compare direct electrode bias with finite-material right-angle HV routing.

The routed variant represents electrode coatings and leads as finite-width WORLD
regions with configured permittivity and conductivity. Each route leaves its
horizontal electrode normally, makes two 90-degree turns, and ends at one
Dirichlet source point. No voltage is prescribed elsewhere on the route.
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
from mrpc_sim.rpc_world import RPCWorldSetup, build_rpc_world_mesh
from mrpc_sim.step_2_eqs_evolution.simulation import FixedTimeStop, RecordingPolicy, spec_from_case
from mrpc_sim.world import WorldBounds2D, WorldObject2D, WorldPoint2D, WorldRegion2D
from mrpc_sim.world_mesh import EQSMaterial2D

from compare_trapezoid_vs_disk import trapezoid_setup
from spacer_variant_tools import PreparedWorldRPCSimulation, git_revision, write_json


STUDY_ID = "trapezoid_external_hv_feed"
SOURCE_OBJECT_ID = "external_hv_supply_0"
ROUTING_MATERIAL_ID = "__study_finite_hv_routing__"
HOUSING_REGION_ID = "external_hv_supply_housing"


def load_study_config(path: Path, charge_model: str) -> dict:
    cfg = json.loads(path.read_text(encoding="utf-8"))
    cfg["rate_loading"]["deposited_charge_model"] = charge_model
    cfg["deposition"] = {"backend": ZERO_SPREAD_BACKEND}
    n = int(cfg["geometry"]["n_gaps"])
    height_mm = (n + 1) * float(cfg["geometry"]["glass_thickness_mm"]) + n * float(cfg["geometry"]["gap_mm"])
    cfg["world"] = {
        "world_id": "trapezoid_finite_hv_routing_world",
        "x_min_mm": -15.0,
        "x_max_mm": float(cfg["geometry"]["domain_mm"]) + 2.0,
        "z_min_mm": -1.5,
        "z_max_mm": height_mm + 1.5,
        "detector_origin_x_mm": 0.0,
        "detector_origin_z_mm": 0.0,
        "fill_material_id": "dry_air_passive",
        "exterior_dx_mm": 0.5,
        "exterior_dz_mm": 0.10,
    }
    cfg["study_hv_routing"] = {
        "width_mm": 0.10,
        "sigma_S_m": 5.8e7,
        "epsilon_r": 1.0,
        "detector_tap_x_mm": 1.0,
        "source_route_x_mm": -10.0,
        "normal_exit_length_mm": 1.0,
        "top_terminal_z_mm": height_mm + 0.35,
        "return_terminal_z_mm": -0.35,
    }
    return cfg


def _route_box(region_id, bounds, role, branch):
    return WorldRegion2D(
        region_id=region_id,
        material_id=ROUTING_MATERIAL_ID,
        object_id=SOURCE_OBJECT_ID,
        bounds=WorldBounds2D(*bounds),
        role=role,
        geometry={"type": "box"},
        metadata={"study": STUDY_ID, "electrical_branch": branch},
        priority=200,
    )


def finite_feed_setup(direct_setup: RPCWorldSetup, cfg: dict) -> RPCWorldSetup:
    """Add finite-material coatings/routes and point source contacts."""

    world = direct_setup.world
    detector = direct_setup.detector
    route = cfg["study_hv_routing"]
    width = float(route["width_mm"]) * 1e-3
    sigma = float(route["sigma_S_m"])
    epsilon_r = float(route["epsilon_r"])
    if width <= 0.0 or sigma <= 0.0 or epsilon_r <= 0.0:
        raise ValueError("routing width, conductivity and epsilon_r must be positive")

    materials = dict(direct_setup.materials)
    materials[ROUTING_MATERIAL_ID] = EQSMaterial2D(
        ROUTING_MATERIAL_ID,
        epsilon_r=epsilon_r,
        sigma_S_m=sigma,
        kind="finite_conductivity_hv_routing",
        metadata={
            "study": STUDY_ID,
            "width_m": width,
            "capacitance_model": "geometric WORLD capacitance matrix",
        },
    )
    x0 = float(detector.metadata["origin_x_m"])
    x1 = x0 + float(detector.metadata["width_m"])
    zb = float(detector.metadata["origin_z_m"])
    zt = zb + float(detector.metadata["height_m"])
    tap = float(route["detector_tap_x_mm"]) * 1e-3
    source_x = float(route["source_route_x_mm"]) * 1e-3
    exit_length = float(route["normal_exit_length_mm"]) * 1e-3
    top_turn = zt + exit_length
    bottom_turn = zb - exit_length
    top_terminal = float(route["top_terminal_z_mm"]) * 1e-3
    return_terminal = float(route["return_terminal_z_mm"]) * 1e-3
    half = 0.5 * width

    housing = WorldRegion2D(
        region_id=HOUSING_REGION_ID,
        material_id="reference_spacer",
        object_id=SOURCE_OBJECT_ID,
        bounds=WorldBounds2D(source_x - 1e-3, source_x + 1e-3, return_terminal - 0.25e-3, top_terminal + 0.25e-3),
        role="hv_source_enclosure",
        metadata={"study": STUDY_ID, "electrical_role": "insulating_housing"},
        priority=20,
    )
    routes = (
        _route_box("return_electrode_coating", (x0, x1, zb - width, zb), "metal_electrode", "return"),
        _route_box("return_exit_normal", (tap - half, tap + half, bottom_turn, zb), "conductive_lead", "return"),
        _route_box("return_middle_leg", (source_x, tap + half, bottom_turn, bottom_turn + width), "conductive_lead", "return"),
        _route_box("return_source_leg", (source_x, source_x + width, bottom_turn, return_terminal), "conductive_lead", "return"),
        _route_box("positive_electrode_coating", (x0, x1, zt, zt + width), "metal_electrode", "positive"),
        _route_box("positive_exit_normal", (tap - half, tap + half, zt, top_turn), "conductive_lead", "positive"),
        _route_box("positive_middle_leg", (source_x, tap + half, top_turn - width, top_turn), "conductive_lead", "positive"),
        _route_box("positive_source_leg", (source_x, source_x + width, top_terminal, top_turn), "conductive_lead", "positive"),
    )
    terminal_x = source_x + half
    hv_value = float(world.surface("rpc_electrode_top").boundary_condition["value_V"])
    terminals = (
        WorldPoint2D(
            "hv_return_terminal", terminal_x, return_terminal,
            object_id=SOURCE_OBJECT_ID, role="hv_source_terminal",
            boundary_condition={"type": "dirichlet", "value_V": 0.0},
            metadata={"terminal": "return"},
        ),
        WorldPoint2D(
            "hv_positive_terminal", terminal_x, top_terminal,
            object_id=SOURCE_OBJECT_ID, role="hv_source_terminal",
            boundary_condition={"type": "dirichlet", "value_V": hv_value},
            metadata={"terminal": "positive"},
        ),
    )
    detector_surfaces = tuple(
        replace(
            surface,
            boundary_condition={"type": "natural"},
            metadata={**dict(surface.metadata), "bias": "finite_material_route"},
        )
        for surface in world.surfaces
    )
    source = WorldObject2D(
        object_id=SOURCE_OBJECT_ID,
        kind="finite_material_hv_supply_and_routing",
        region_ids=(HOUSING_REGION_ID, *(region.region_id for region in routes)),
        point_ids=tuple(point.point_id for point in terminals),
        metadata={
            "dirichlet_is_terminal_point_only": True,
            "routing_material_id": ROUTING_MATERIAL_ID,
            "routing_width_m": width,
        },
    )
    routed_world = replace(
        world,
        regions=(*world.regions, housing, *routes),
        surfaces=detector_surfaces,
        points=terminals,
        objects=(*world.objects, source),
        metadata={**dict(world.metadata), "study": STUDY_ID, "hv_feed": "finite_material_routing"},
    )
    return replace(direct_setup, world=routed_world, materials=materials)


def _insert(nodes, values):
    out = list(np.asarray(nodes, dtype=float))
    for value in values:
        if not np.any(np.isclose(out, value, rtol=0.0, atol=1e-14)):
            out.append(float(value))
    return np.asarray(sorted(out), dtype=float)


def shared_routing_mesh(cfg, setup, layout):
    x, z = build_rpc_world_mesh(cfg, setup, layout, "disk")
    relevant = [r for r in setup.world.regions if r.material_id == ROUTING_MATERIAL_ID or r.region_id == HOUSING_REGION_ID]
    x = _insert(x, [v for r in relevant for v in (r.bounds.x_min_m, r.bounds.x_max_m)])
    z = _insert(z, [v for r in relevant for v in (r.bounds.z_min_m, r.bounds.z_max_m)])
    return x, z


def build_pair(cfg, *, case, layout, bottom_width_mm, top_width_mm, slices, zero_rate):
    local_cfg = copy.deepcopy(cfg)
    if zero_rate:
        local_cfg["temporal2d"]["adaptive_time"].update(
            {
                "dt_min_s": 1e-10,
                "dt_initial_s": 1e-10,
                "dt_max_s": 1e-8,
                "max_gap_field_change_fraction": 1.0,
                "grow_below_fraction": 0.1,
            }
        )
    spec = spec_from_case(local_cfg, case, layout, "disk")
    if zero_rate:
        spec = replace(spec, rate_hz_cm2=0.0, point_id=f"{case}__zero_rate")
    direct_setup = trapezoid_setup(
        local_cfg,
        layout=layout,
        rho_ohm_cm=spec.rho_ohm_cm,
        bottom_width_mm=bottom_width_mm,
        top_width_mm=top_width_mm,
        slices=slices,
    )
    routed_setup = finite_feed_setup(direct_setup, local_cfg)
    mesh = shared_routing_mesh(local_cfg, routed_setup, layout)
    direct = PreparedWorldRPCSimulation(spec, direct_setup, mesh_nodes=mesh)
    routed = PreparedWorldRPCSimulation(spec, routed_setup, mesh_nodes=mesh)
    return direct, routed, direct_setup, routed_setup


def plot_geometry(routed, output):
    model = routed.model
    categories = {"world_fill": 0, "resistive_plate": 1, "gas_gap": 2, "spacer": 3, "hv_source_enclosure": 4, "metal_electrode": 5, "conductive_lead": 5}
    image = np.zeros(model.world_role_elem.shape, dtype=int)
    for role, value in categories.items():
        image[model.world_role_elem == role] = value
    cmap = ListedColormap(["#eef5fa", "#8a6f5a", "#d8f2ff", "#efb13f", "#c9b2de", "#d62728"])
    fig, axes = plt.subplots(3, 1, figsize=(13, 8), height_ratios=(1.25, 1.15, 1.2))
    for ax in axes:
        ax.pcolormesh(model.x * 1e3, model.z * 1e3, image, cmap=cmap, vmin=-0.5, vmax=5.5, shading="flat")
        for point in model.world.points:
            color = "#1464d2" if point.metadata.get("terminal") == "return" else "#7d0000"
            ax.scatter(point.x_m * 1e3, point.z_m * 1e3, s=48, color=color, edgecolor="white", linewidth=0.7, zorder=9)
        ax.set_aspect("equal", adjustable="box")
        ax.grid(True, alpha=0.22)
        ax.set_ylabel("z [mm]")
    bounds = model.world.bounds
    axes[0].set(xlim=(bounds.x_min_m * 1e3, bounds.x_max_m * 1e3), ylim=(bounds.z_min_m * 1e3, bounds.z_max_m * 1e3), title="Complete WORLD: finite-width electrode coatings and routed HV leads")
    axes[1].set(xlim=(-12, 4), ylim=(bounds.z_min_m * 1e3, bounds.z_max_m * 1e3), title="Routing close-up: normal exit + two 90° turns + source point")
    for point in model.world.points:
        axes[1].annotate(f"Dirichlet point ({point.boundary_condition['value_V']:.0f} V)", (point.x_m * 1e3, point.z_m * 1e3), xytext=(7, 0), textcoords="offset points", fontsize=7)
    center = 0.5 * (model.detector_x_min_m + model.detector_x_max_m) * 1e3
    axes[2].set(xlim=(center - 4, center + 4), ylim=(-0.15, float(model.detector_object.metadata["height_m"]) * 1e3 + 0.15), title="Unchanged staircase trapezoids and finite electrode coatings", xlabel="x [mm]")
    handles = [
        plt.Line2D([0], [0], color="#d62728", lw=7, label="finite-conductivity routing/electrode"),
        plt.Line2D([0], [0], marker="o", color="none", markerfacecolor="#1464d2", label="Dirichlet source point"),
        plt.Line2D([0], [0], color="#efb13f", lw=7, label="trapezoidal spacer"),
        plt.Line2D([0], [0], color="#8a6f5a", lw=7, label="resistive glass"),
        plt.Line2D([0], [0], color="#c9b2de", lw=7, label="source housing"),
    ]
    axes[0].legend(handles=handles, loc="upper center", ncol=5, fontsize=8)
    fig.tight_layout()
    path = output / "geometry_material_map.png"
    fig.savefig(path, dpi=220)
    plt.close(fig)
    return path


def _field_data(model, potential):
    return 100.0 * (model.field_elements(potential)[2] / model.E0 - 1.0)


def plot_field_comparison(direct, routed, direct_V, routed_V, output, filename, title):
    fields = [_field_data(direct.model, direct_V), _field_data(routed.model, routed_V)]
    x_mid = 0.5 * (direct.model.x[:-1] + direct.model.x[1:])
    center = 0.5 * (direct.model.detector_x_min_m + direct.model.detector_x_max_m)
    local_x = np.abs(x_mid - center) <= 4e-3
    gas = direct.model.gas_elem & routed.model.gas_elem & local_x[None, :]
    limit = max(float(np.percentile(np.abs(np.concatenate([f[gas] for f in fields])), 99)), 1e-9)
    fig, axes = plt.subplots(2, 1, figsize=(9, 6.8), sharex=True, sharey=True)
    labels = ("Direct Dirichlet on detector surfaces", "Finite routing; Dirichlet at source points only")
    for ax, model, values, label in zip(axes, (direct.model, routed.model), fields, labels):
        image = ax.pcolormesh(model.x * 1e3, model.z * 1e3, np.ma.masked_where(~model.gas_elem, values), cmap="seismic", vmin=-limit, vmax=limit, shading="flat")
        ax.set(xlim=((center - 4e-3) * 1e3, (center + 4e-3) * 1e3), ylim=(-0.03, float(model.detector_object.metadata["height_m"]) * 1e3 + 0.03), ylabel="z [mm]", title=label)
        ax.set_aspect("equal", adjustable="box")
        ax.grid(True, alpha=0.2)
    axes[-1].set_xlabel("x [mm]")
    cax = fig.add_axes((0.88, 0.14, 0.025, 0.70))
    fig.colorbar(image, cax=cax, label=r"$100(|E|/E_0-1)$ [%] (common scale)")
    fig.suptitle(title)
    fig.subplots_adjust(left=0.10, right=0.84, bottom=0.09, top=0.91, hspace=0.28)
    path = output / filename
    fig.savefig(path, dpi=220)
    plt.close(fig)
    return path


def _routing_node_mask(model, *, branch=None, role=None):
    elem = model.material_id_elem == ROUTING_MATERIAL_ID
    if branch is not None or role is not None:
        region_ids = {
            region.region_id
            for region in model.world.regions
            if region.material_id == ROUTING_MATERIAL_ID
            and (branch is None or region.metadata.get("electrical_branch") == branch)
            and (role is None or region.role == role)
        }
        elem &= np.isin(model.world_region_id_elem, tuple(region_ids))
    mask = np.zeros((model.nz, model.nx), dtype=bool)
    jj, ii = np.where(elem)
    mask[jj, ii] = mask[jj + 1, ii] = mask[jj, ii + 1] = mask[jj + 1, ii + 1] = True
    return mask.ravel()


def run_static(direct, routed, output):
    settle_time = 1e-7
    policy = RecordingPolicy.final_only()
    direct_result = direct.run_transient(end_time_s=settle_time, recording_policy=policy)
    routed_result = routed.run_transient(end_time_s=settle_time, recording_policy=policy)
    direct_V, routed_V = direct_result.V, routed_result.V
    direct_field, routed_field = _field_data(direct.model, direct_V), _field_data(routed.model, routed_V)
    gas = direct.model.gas_elem & routed.model.gas_elem
    difference = routed_field[gas] - direct_field[gas]
    x_mid = 0.5 * (direct.model.x[:-1] + direct.model.x[1:])
    center = 0.5 * (direct.model.detector_x_min_m + direct.model.detector_x_max_m)
    near = gas & (np.abs(x_mid - center)[None, :] <= 4e-3)
    near_difference = routed_field[near] - direct_field[near]
    route_nodes = _routing_node_mask(routed.model)
    branch_diagnostics = {}
    for branch, terminal_name in (("return", "hv_return_terminal"), ("positive", "hv_positive_terminal")):
        branch_nodes = _routing_node_mask(routed.model, branch=branch)
        coating_nodes = _routing_node_mask(routed.model, branch=branch, role="metal_electrode")
        terminal_value = float(routed.model.world.point(terminal_name).boundary_condition["value_V"])
        electrode_mean = float(np.mean(routed_V[coating_nodes]))
        branch_diagnostics[branch] = {
            "terminal_V": terminal_value,
            "branch_min_V": float(np.min(routed_V[branch_nodes])),
            "branch_max_V": float(np.max(routed_V[branch_nodes])),
            "electrode_mean_V": electrode_mean,
            "terminal_minus_electrode_mean_V": terminal_value - electrode_mean,
        }
    np.savez_compressed(output / "zero_rate_static_raw.npz", x_nodes_m=direct.model.x, z_nodes_m=direct.model.z, direct_potential_V=direct_V, routed_potential_V=routed_V, direct_reduced_field_percent=direct_field, routed_reduced_field_percent=routed_field, common_gas_element_mask=gas, routing_node_mask=route_nodes)
    plot_field_comparison(direct, routed, direct_V, routed_V, output, "zero_rate_local_reduced_field_comparison.png", "Zero-rate fast-relaxation sanity check near trapezoidal spacers")
    return {
        "zero_rate": True,
        "fast_settle_time_s": settle_time,
        "shared_mesh": True,
        "nx": int(direct.model.nx), "nz": int(direct.model.nz),
        "direct_fixed_node_count": int(direct.model.fixed_idx.size),
        "routed_fixed_node_count": int(routed.model.fixed_idx.size),
        "routed_dirichlet_point_ids": [point.point_id for point in routed.model.world.points],
        "routing_material_sigma_S_m": float(routed.model.materials[ROUTING_MATERIAL_ID].sigma_S_m),
        "routing_material_epsilon_r": float(routed.model.materials[ROUTING_MATERIAL_ID].epsilon_r),
        "routing_potential_min_V": float(np.min(routed_V[route_nodes])),
        "routing_potential_max_V": float(np.max(routed_V[route_nodes])),
        "routing_branch_diagnostics": branch_diagnostics,
        "gas_reduced_field_difference_mean_pp": float(np.mean(difference)),
        "gas_reduced_field_difference_rms_pp": float(np.sqrt(np.mean(difference**2))),
        "gas_reduced_field_difference_max_abs_pp": float(np.max(np.abs(difference))),
        "near_spacer_reduced_field_difference_mean_pp": float(np.mean(near_difference)),
        "near_spacer_reduced_field_difference_rms_pp": float(np.sqrt(np.mean(near_difference**2))),
        "near_spacer_reduced_field_difference_max_abs_pp": float(np.max(np.abs(near_difference))),
        "all_potentials_finite": bool(np.all(np.isfinite(direct_V)) and np.all(np.isfinite(routed_V))),
    }


def run_transient(direct, routed, output, cfg, case):
    results = {}
    for label, simulation in (("direct_dirichlet", direct), ("finite_material_routing", routed)):
        print(f"Running {label} transient ...", flush=True)
        result = simulation.run_transient(stop_policy=FixedTimeStop(case_end_time(cfg, case)), recording_policy=RecordingPolicy.final_only())
        save_point_result(result, output / "raw" / label)
        results[label] = result
    direct_result, routed_result = results["direct_dirichlet"], results["finite_material_routing"]
    plot_field_comparison(direct_result, routed_result, direct_result.V, routed_result.V, output, "transient_local_reduced_field_comparison.png", "High-rate final field near trapezoidal spacers")
    a, b = _field_data(direct_result.model, direct_result.V), _field_data(routed_result.model, routed_result.V)
    gas = direct_result.model.gas_elem & routed_result.model.gas_elem
    diff = b[gas] - a[gas]
    return {"end_time_s": float(routed_result.end_time_s), "direct_supersteps": int(direct_result.supersteps), "routed_supersteps": int(routed_result.supersteps), "gas_reduced_field_difference_mean_pp": float(np.mean(diff)), "gas_reduced_field_difference_rms_pp": float(np.sqrt(np.mean(diff**2))), "gas_reduced_field_difference_max_abs_pp": float(np.max(np.abs(diff)))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=REPO / "configs/global/defaults/default.json")
    parser.add_argument("--output", type=Path, default=REPO / "results/trapezoid_external_hv_feed_study/manual")
    parser.add_argument("--stage", choices=("geometry", "static", "transient"), default="static")
    parser.add_argument("--approve-geometry", action="store_true")
    parser.add_argument("--case", default="lowR_hi")
    parser.add_argument("--layout", choices=("aligned", "staggered"), default="aligned")
    parser.add_argument("--top-width-mm", type=float, default=1.0)
    parser.add_argument("--slices", type=int, default=10)
    parser.add_argument("--charge-model", default="lippmann_riegler_qEg_lut")
    parser.add_argument("--route-width-mm", type=float, default=0.10)
    parser.add_argument("--route-conductivity-S-m", type=float, default=5.8e7)
    parser.add_argument("--route-epsilon-r", type=float, default=1.0)
    args = parser.parse_args()
    if args.stage == "transient" and not args.approve_geometry:
        parser.error("--stage transient requires --approve-geometry after inspecting geometry_material_map.png")
    cfg = load_study_config(args.config, args.charge_model)
    cfg["study_hv_routing"].update({"width_mm": args.route_width_mm, "sigma_S_m": args.route_conductivity_S_m, "epsilon_r": args.route_epsilon_r})
    wide = float(cfg["geometry"]["spacer_width_mm"])
    if not 0 < args.top_width_mm < wide:
        parser.error("--top-width-mm must be positive and smaller than spacer_width_mm")
    args.output.mkdir(parents=True, exist_ok=True)
    direct, routed, _, _ = build_pair(cfg, case=args.case, layout=args.layout, bottom_width_mm=wide, top_width_mm=args.top_width_mm, slices=args.slices, zero_rate=args.stage != "transient")
    geometry = plot_geometry(routed, args.output)
    print(f"Geometry map: {geometry}")
    static_summary = transient_summary = None
    if args.stage in {"static", "transient"}:
        sd, sr, _, _ = build_pair(cfg, case=args.case, layout=args.layout, bottom_width_mm=wide, top_width_mm=args.top_width_mm, slices=args.slices, zero_rate=True)
        static_summary = run_static(sd, sr, args.output)
        write_json(args.output / "zero_rate_static_summary.json", static_summary)
        print(f"Static sanity check: {args.output / 'zero_rate_static_summary.json'}")
    if args.stage == "transient":
        transient_summary = run_transient(direct, routed, args.output, cfg, args.case)
        write_json(args.output / "transient_summary.json", transient_summary)
    write_json(args.output / "study_metadata.json", {
        "study": STUDY_ID, "repository_revision": git_revision(REPO), "config": str(args.config),
        "case": args.case, "layout": args.layout, "charge_model": args.charge_model,
        "deposition_backend": ZERO_SPREAD_BACKEND, "trapezoid_bottom_width_mm": wide,
        "trapezoid_top_width_mm": args.top_width_mm, "trapezoid_slices": args.slices,
        "routing": dict(cfg["study_hv_routing"]), "routing_material_id": ROUTING_MATERIAL_ID,
        "stage_completed": args.stage, "static_summary": static_summary, "transient_summary": transient_summary,
        "controlled_comparison": {"identical": ["detector stack", "trapezoidal spacer", "glass/gas/spacer materials", "operating case", "charge closure", "deposition backend", "mesh nodes", "time-integration policy"], "changed": "direct surface bias versus finite-material electrode/routing geometry with point source contacts"},
        "boundary_condition_notes": ["Direct case applies Dirichlet conditions to detector electrode surfaces.", "Routed case applies Dirichlet conditions only to two source points.", "Electrode coatings and three-leg routes are finite-width material regions evaluated through the ordinary WORLD C and G assembly.", "Route capacitance is geometric and arises from epsilon_r in the EQS capacitance matrix."],
    })


if __name__ == "__main__":
    main()
