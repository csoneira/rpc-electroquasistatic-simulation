from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "legacy" / "studies"))

from compare_external_hv_feed import (
    ROUTING_MATERIAL_ID,
    build_pair,
    load_study_config,
)


def _pair():
    cfg = load_study_config(ROOT / "configs/global/defaults/default.json", "constant_charge")
    cfg["geometry"]["domain_mm"] = 8.0
    cfg["geometry"]["stagger_offsets_mm"] = [0.0, -2.0, 2.0]
    cfg["world"]["x_max_mm"] = 10.0
    cfg["temporal2d"]["mesh"].update(
        {
            "x_fine_dx_mm": 0.05,
            "x_medium_dx_mm": 0.2,
            "x_coarse_dx_mm": 1.0,
            "z_gap_dz_mm": 0.025,
            "z_glass_dz_mm": 0.07,
        }
    )
    return build_pair(
        cfg,
        case="lowR_hi",
        layout="aligned",
        bottom_width_mm=2.0,
        top_width_mm=1.0,
        slices=4,
        zero_rate=True,
    )


def test_routed_feed_uses_finite_material_and_only_point_dirichlet_contacts():
    direct, routed, direct_setup, routed_setup = _pair()

    assert {
        surface.surface_id
        for surface in direct_setup.world.surfaces
        if surface.boundary_condition.get("type") == "dirichlet"
    } == {"rpc_electrode_bottom", "rpc_electrode_top"}
    assert not any(
        surface.boundary_condition.get("type") == "dirichlet"
        for surface in routed_setup.world.surfaces
    )
    assert {
        point.point_id
        for point in routed_setup.world.points
        if point.boundary_condition.get("type") == "dirichlet"
    } == {"hv_return_terminal", "hv_positive_terminal"}

    route_regions = [
        region
        for region in routed_setup.world.regions
        if region.material_id == ROUTING_MATERIAL_ID
    ]
    assert len(route_regions) == 8
    assert sum(region.role == "metal_electrode" for region in route_regions) == 2
    assert sum(region.role == "conductive_lead" for region in route_regions) == 6
    assert routed_setup.materials[ROUTING_MATERIAL_ID].sigma_S_m == 5.8e7
    assert routed_setup.materials[ROUTING_MATERIAL_ID].epsilon_r == 1.0

    assert np.array_equal(direct.model.x, routed.model.x)
    assert np.array_equal(direct.model.z, routed.model.z)
    assert direct.model.fixed_idx.size > 2
    assert routed.model.fixed_idx.size == 2
    assert np.any(routed.model.material_id_elem == ROUTING_MATERIAL_ID)


def test_each_route_is_a_connected_three_leg_path_to_its_electrode():
    _, _, _, setup = _pair()
    for branch in ("return", "positive"):
        regions = [
            region
            for region in setup.world.regions
            if region.material_id == ROUTING_MATERIAL_ID
            and region.metadata["electrical_branch"] == branch
        ]
        assert {region.role for region in regions} == {
            "metal_electrode",
            "conductive_lead",
        }
        assert len(regions) == 4

        coating = next(region for region in regions if region.role == "metal_electrode")
        legs = [region for region in regions if region.role == "conductive_lead"]
        # Connectivity is by physical edge/area contact, not by assigning equal
        # potentials to disconnected rectangles.
        def overlaps(a, b):
            return (
                min(a.bounds.x_max_m, b.bounds.x_max_m)
                >= max(a.bounds.x_min_m, b.bounds.x_min_m) - 1e-15
                and min(a.bounds.z_max_m, b.bounds.z_max_m)
                >= max(a.bounds.z_min_m, b.bounds.z_min_m) - 1e-15
            )

        connected = [coating]
        pending = legs[:]
        while pending:
            match = next(
                (region for region in pending if any(overlaps(region, old) for old in connected)),
                None,
            )
            assert match is not None
            connected.append(match)
            pending.remove(match)
