"""Verify the geometry export against existing DOMAIN clipping."""
from dataclasses import replace

import numpy as np
import pytest

from mrpc_sim.stage0_setup.world import (
    World2D, WorldBounds2D, WorldRegion2D, WorldSurface2D, WorldPoint2D,
)
from mrpc_sim.stage0_setup.rpc_world import RPCWorldSetup
from mrpc_sim.stage0_setup.simulation_domain import clip_world_setup_to_domain
from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import DepositionError
from mrpc_sim.stage1_run.step_1_deposition.step_00_mandatory_domain_geometry import (
    export_domain_geometry,
)


def setup():
    world = World2D(
        "test-world", WorldBounds2D(-.005, .005, 0., .004), "air",
        regions=(
            WorldRegion2D("gap0", "gas", WorldBounds2D(-.004, .004, .001, .002),
                          role="gas_gap", metadata={"gap_index": 0}),
            WorldRegion2D("spacer0", "spacer", WorldBounds2D(-.0005, .0005, .001, .002),
                          role="spacer", geometry={"type": "circle", "center_x_m": 0.,
                          "center_z_m": .0015, "radius_m": .0005}, priority=20),
            WorldRegion2D("exterior", "glass", WorldBounds2D(.003, .004, 0., .001)),
        ),
        surfaces=(WorldSurface2D("electrode", "horizontal", 0., -.004, .004,
                   role="electrode", boundary_condition={"type": "dirichlet",
                   "terminal_id": "HV", "value_V": 6000.}),),
        points=(WorldPoint2D("contact", 0., 0., boundary_condition={
            "type": "dirichlet", "terminal_id": "HV", "value_V": 6000.}),),
    )
    from mrpc_sim.stage0_setup.world import WorldObject2D, RPC_OBJECT_ID
    world = replace(world, objects=(WorldObject2D(RPC_OBJECT_ID, "rpc", ()),))
    return RPCWorldSetup(world, {})


def export(s, depth=1.):
    return export_domain_geometry(s, dimension="2D", represented_depth_m=depth)


def test_exports_actual_clipped_domain_not_world():
    s = setup()
    cfg = {"domain": {"x0_mm": 0., "y0_mm": 0., "z0_mm": 2.,
                      "delta_x_mm": 4., "delta_y_mm": 2., "delta_z_mm": 4.}}
    clipped = clip_world_setup_to_domain(s, cfg, dimension="2D")
    g = export(clipped)
    assert g.clipped
    assert g.bounds_uz_m == (-.002, .002, 0., .004)
    assert [r["region_id"] for r in g.regions] == ["gap0", "spacer0"]
    assert g.gas_gaps[0]["bounds_uz_m"] == (-.002, .002, .001, .002)
    assert g.spacers[0]["geometry"]["radius_m"] == .0005
    assert g.surfaces[0]["span_min_m"] == -.002
    assert g.surfaces[0]["span_max_m"] == .002
    assert g.points[0]["point_id"] == "contact"
    assert g.geometry_id != export(s).geometry_id
    assert s.world.bounds.x_min_m == -.005


def test_native_section_and_identity_independent_of_voltage_and_world_name():
    s = setup()
    g = export(s)
    assert not g.clipped and g.frame.kind == "native_2d"
    np.testing.assert_array_equal(g.frame.position_xyz_m(.001, .002), [.001, 0., .002])
    surface = replace(s.world.surfaces[0], boundary_condition={
        "type": "dirichlet", "terminal_id": "HV", "value_V": 3000.})
    w = replace(s.world, world_id="renamed", surfaces=(surface,))
    assert export(replace(s, world=w)).geometry_id == g.geometry_id
    assert export(s, depth=.5).geometry_id != g.geometry_id


@pytest.mark.parametrize("section,expected", [
    ({"plane": "xz", "coordinate_mm": 2.}, [.001, .002, .003]),
    ({"plane": "yz", "coordinate_mm": 2.}, [.002, .001, .003]),
    ({"type": "theta_b", "theta_deg": 90., "b_mm": 2.}, [.002, -.001, .003]),
])
def test_section_transform_from_resolved_metadata(section, expected):
    s = setup()
    g = export(replace(s, world=replace(s.world, metadata={"cross_section": section})))
    np.testing.assert_allclose(g.frame.position_xyz_m(.001, .003), expected,
                               rtol=1e-13, atol=1e-18)
    assert g.geometry_id != export(s).geometry_id


def test_snapshot_detached_and_nested_descriptors_read_only():
    s = setup()
    g = export(s)
    s.world.regions[1].geometry["radius_m"] = .0004
    assert g.spacers[0]["geometry"]["radius_m"] == .0005
    assert export(s).geometry_id != g.geometry_id
    with pytest.raises(TypeError):
        g.spacers[0]["geometry"]["radius_m"] = 1.


@pytest.mark.parametrize("depth", [0., -1., np.nan, True])
def test_invalid_depth_rejected(depth):
    with pytest.raises(DepositionError, match="depth"):
        export(setup(), depth=depth)


def test_3d_and_unknown_section_rejected():
    with pytest.raises(DepositionError, match="only 2D"):
        export_domain_geometry(setup(), dimension="3D", represented_depth_m=1.)
    s = setup()
    with pytest.raises(DepositionError, match="section"):
        export(replace(s, world=replace(s.world, metadata={"cross_section": {"plane": "xy",
                    "coordinate_mm": 0.}})))
