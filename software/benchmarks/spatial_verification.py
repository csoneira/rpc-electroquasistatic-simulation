#!/usr/bin/env python3
"""Small 3D spatial verification studies using production proposal geometries.

Run from the checkout with PYTHONPATH=software/src. The DC solve is a passive
leakage calculation. The post-HV-step field and deposition are evaluated at
the electrostatic initial state, before resistive relaxation or rate feedback.
"""
from __future__ import annotations

import argparse
import csv
from copy import deepcopy
from dataclasses import replace
from pathlib import Path

import numpy as np

from mrpc_sim.proposal.plan import build_proposal_plan
from mrpc_sim.stage0_setup.rpc_world import build_rpc_world_setup
from mrpc_sim.stage0_setup.simulation_domain import clip_world_setup_to_domain, config_for_domain
from mrpc_sim.stage1_run.step_2_eqs_evolution.spatial_model_3d import RPC3DSpatialModel
from mrpc_sim.stage1_run.step_2_eqs_evolution.eqs_solver import solve_stationary_eqs
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import build_model

ROOT = Path(__file__).resolve().parents[2]
FACTORS = (1.0, 0.75, 0.5)


def points():
    plan = build_proposal_plan(
        ROOT / "configs/specific/proposals", "active_rate_hv_turn_on", dimensions={"3D"}
    )
    direct, feed = plan.region.points
    feed_cfg = deepcopy(feed.cfg)
    feed_cfg["geometry"]["spacer_width_mm"] = 0.0
    feed_cfg["geometry3d"]["spacer_geometry"] = "none"
    yield "external_feed", replace(feed, cfg=feed_cfg, spacer_shape="disk")

    disk_cfg = deepcopy(direct.cfg)
    disk_cfg["geometry3d"].update(
        spacer_geometry="disk", disk_spacer_diameter_mm=1.0,
        disk_spacer_centers_xy_mm=[[3.0, 0.0]],
    )
    yield "disk", replace(direct, cfg=disk_cfg, spacer_shape="disk")
    line_cfg = deepcopy(direct.cfg)
    line_cfg["geometry"].update(
        spacer_width_mm=0.2, spacer_center_offsets_mm_by_gap=[[0.0]],
    )
    line_cfg["geometry3d"].update(spacer_geometry="fishing_line", spacer_length_mm=6.0)
    line_cfg.setdefault("temporal2d", {})["fishing_line_diameter_mm"] = 0.2
    yield "fishing_line", replace(direct, cfg=line_cfg, spacer_shape="fishing_line")


class ExteriorExtensionModel(RPC3DSpatialModel):
    """Use production material mapping and assembly on prescribed benchmark axes."""

    def __init__(self, spec, setup, axes):
        self.axes = axes
        super().__init__(spec, setup)

    def _build_x_axis(self, mesh_cfg):
        return self.axes["x"]

    def _build_y_axis(self, mesh_cfg):
        return self.axes["y"]

    def _build_z_axis(self, mesh_cfg):
        return self.axes["z"]


def _extend_axis(nodes, lower, upper, spacing=None):
    left_ratio = (nodes[0] - lower) / (spacing or (nodes[1] - nodes[0]))
    right_ratio = (upper - nodes[-1]) / (spacing or (nodes[-1] - nodes[-2]))
    # Avoid an extra interval when roundoff puts an integer ratio above its value.
    left_count = int(np.ceil(left_ratio - 1e-12))
    right_count = int(np.ceil(right_ratio - 1e-12))
    left = np.linspace(lower, nodes[0], left_count + 1)[:-1]
    right = np.linspace(nodes[-1], upper, right_count + 1)[1:]
    return np.concatenate((left, nodes, right))


def build_pilot_model(point, factor, exterior_padding_mm, interior=None, exterior_spacing_mm=None):
    cfg = deepcopy(point.cfg)
    mesh = cfg["temporal3d"]["mesh"]
    # Fixed geometric anchors remain intact. Only maximum interval spacings change.
    mesh.update({
        "dx_mm": 2.0 * factor, "dx_background_mm": 2.0 * factor,
        "dx_exterior_mm": 3.0 * factor, "dy_mm": 2.0 * factor,
        "dy_feature_mm": 0.6 * factor, "dz_gap_mm": 0.1 * factor,
        "dz_solid_mm": 1.0 * factor, "dz_exterior_mm": 1.5 * factor,
        "spacer_fine_dx_mm": 0.1 * factor, "spacer_medium_dx_mm": 0.3 * factor,
        "spacer_refinement_mm": 0.1 * factor,
        "disk_spacer_refinement_mm": 0.3 * factor,
        "refine_local_features": True,
    })
    for block, axes in (("world", "xz"), ("world3d", "y")):
        for axis in axes:
            cfg[block][f"{axis}_min_mm"] -= exterior_padding_mm
            cfg[block][f"{axis}_max_mm"] += exterior_padding_mm
    cfg["temporal3d"]["newton"]["capacitance_solver"] = "direct"
    if interior is None:
        return build_model(replace(point, cfg=cfg))
    cfg["temporal3d"]["newton"].update(
        capacitance_solver="jacobi_cg", capacitance_cg_rtol=1e-10,
    )
    setup = build_rpc_world_setup(cfg, point.layout, point.spacer_shape, point.rho_ohm_cm / 100)
    setup = clip_world_setup_to_domain(setup, cfg, dimension="3D")
    cfg = config_for_domain(cfg, dimension="3D")
    axes = {}
    for axis in "xyz":
        block = cfg["world3d" if axis == "y" else "world"]
        lower, upper = [block[f"{axis}_{bound}_mm"] * 1e-3 for bound in ("min", "max")]
        axes[axis] = _extend_axis(getattr(interior, axis), lower, upper,
                                  None if exterior_spacing_mm is None else exterior_spacing_mm * 1e-3)
    model = ExteriorExtensionModel(replace(point, cfg=cfg), setup, axes)
    # Check the embedded material raster as well as coordinates.
    selections = []
    for axis in "zyx":
        original = getattr(interior, axis)
        nodes = getattr(model, axis)
        start = np.searchsorted(nodes, original[0])
        assert np.array_equal(nodes[start:start + len(original)], original)
        selections.append(slice(start, start + len(original) - 1))
    assert np.array_equal(model.material_id_elem[tuple(selections)], interior.material_id_elem)
    return model


def measure(name, point, factor, exterior_padding_mm, *, measure_dc=True, interior=None):
    model = build_pilot_model(point, factor, exterior_padding_mm, interior=interior)
    v0 = model.initial_state()
    terminal = model.fixed_idx[model.fixed_V > 0]
    charge = (model.C @ v0)[terminal].sum()
    deposition = model.deposition_result(v0)
    blocked = model._deposition_geometry.blocked_columns.ravel()
    source_area = np.where(blocked, 0.0, deposition.kernel.source_area_m2)
    if name != "external_feed" and not np.any(blocked & (deposition.kernel.source_area_m2 > 0)):
        raise RuntimeError(f"{name} has no resolved spacer footprint")
    field = np.abs(model.gap_effective_fields(v0)).ravel()
    if not np.any(source_area > 0):
        raise RuntimeError(f"{name} has no active gas area")
    row = {
        "geometry": name, "mesh_factor": factor, "exterior_padding_mm": exterior_padding_mm,
        "nodes": model.N, "interior_mesh_frozen": interior is not None, "terminal_capacitance_F": charge / max(model.fixed_V),
        "active_area_mm2": source_area.sum() * 1e6,
        "mean_active_field_kV_cm": np.average(field, weights=source_area) / 1e5,
        "initial_deposited_current_A": np.abs(deposition.current_A).sum() / 2,
    }
    if name == "external_feed" and measure_dc:
        model.apply_operations(hv_scale=1, flux_scale=0)
        try:
            dc = solve_stationary_eqs(model, v0)
        except RuntimeError as error:
            row["dc_status"] = str(error)
        else:
            row["dc_status"] = "completed"
            row["terminal_leakage_A"] = (model.G @ dc.potential_V)[terminal].sum()
            row["dc_current_residual_A"] = dc.residual_inf_A
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--extend-exterior-mm", type=float, nargs="+", metavar="MM",
        help="evaluate only the given exterior paddings at the finest pilot spacing",
    )
    parser.add_argument("--freeze-feed-interior", action="store_true",
                        help="run only the feed and preserve the original WORLD mesh")
    args = parser.parse_args()
    if args.freeze_feed_interior and not args.extend_exterior_mm:
        parser.error("--freeze-feed-interior requires positive --extend-exterior-mm values")
    if args.freeze_feed_interior and min(args.extend_exterior_mm) <= 0.0:
        parser.error("frozen exterior extensions must be strictly positive")
    if args.extend_exterior_mm and any(not np.isfinite(v) or v < 0 for v in args.extend_exterior_mm):
        parser.error("exterior padding must be finite and non-negative")
    cases = (
        [(FACTORS[-1], padding) for padding in args.extend_exterior_mm]
        if args.extend_exterior_mm
        else [*((factor, 0.0) for factor in FACTORS), (FACTORS[-1], 2.0)]
    )
    rows = []
    args.output.parent.mkdir(parents=True, exist_ok=True)
    for name, point in points():
        if args.freeze_feed_interior and name != "external_feed":
            continue
        interior = build_pilot_model(point, FACTORS[-1], 0.0) if args.freeze_feed_interior else None
        for factor, padding in cases:
            row = measure(name, point, factor, padding, measure_dc=not args.extend_exterior_mm,
                          interior=interior)
            rows.append(row)
            print(row, flush=True)
            with args.output.open("w", newline="") as stream:
                fields = list(dict.fromkeys(key for result in rows for key in result))
                writer = csv.DictWriter(stream, fieldnames=fields)
                writer.writeheader()
                writer.writerows(rows)


if __name__ == "__main__":
    main()
