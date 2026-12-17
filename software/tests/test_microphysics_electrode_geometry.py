"""Physical overlay export against the production 3D rasterizer."""
import numpy as np
import pytest

from mrpc_sim.stage1_run.step_1_deposition.step_00_mandatory_input import MicrophysicsInputAdapter
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import build_model
from test_planar_eqs_verification import planar_spec


def electrode_model(pattern, *, gap_cells=1, clipped=False, base="resistive_paint"):
    spec = planar_spec("3D", gap_cells)
    spec.cfg["world"].update(z_min_mm=-1., z_max_mm=6.)
    spec.cfg["geometry3d"]["electrode_model"] = dict(
        base_material=base, layer_thickness_mm=.1,
        surface_resistivity_ohm_square=1e8, silver_pattern=pattern,
        silver_width_mm=.5, frame_centerline_inset_mm=1.,
        silver_thickness_mm=.2,
    )
    if clipped:
        spec.cfg["domain"] = dict(x0_mm=3., y0_mm=1.5, z0_mm=2.5,
            delta_x_mm=6., delta_y_mm=3., delta_z_mm=7.)
    return build_model(spec)


def _overlay_mask(model, regions, role):
    z,y,x = np.meshgrid(*(.5*(a[:-1]+a[1:]) for a in
                          (model.z,model.y,model.x)), indexing="ij")
    mask = np.zeros(x.shape, dtype=bool)
    for r in regions:
        if r["role"] != role:
            continue
        x0,x1,y0,y1,z0,z1 = r["bounds_xyz_m"]
        assert r["geometry"]["type"] == "box"
        mask |= ((x>=x0)&(x<=x1)&(y>=y0)&(y<=y1)&(z>=z0)&(z<=z1))
    return mask


@pytest.mark.parametrize("base,pattern", [
    ("copper","none"), ("resistive_paint","none"),
    ("resistive_paint","frame"), ("resistive_paint","frame_cross"),
])
def test_exported_overlay_matches_actual_material_raster(base, pattern):
    m = electrode_model(pattern,base=base)
    a = MicrophysicsInputAdapter(m)
    g = a.domain_geometry
    coating = [r for r in g.regions if r["role"] == "electrode_coating"]
    trace = [r for r in g.regions if r["role"] == "electrode_trace"]
    assert len(coating)==2
    assert bool(trace)==(pattern!="none")
    for role in ("electrode_coating","electrode_trace"):
        np.testing.assert_array_equal(_overlay_mask(m,g.regions,role),m.role_elem==role)
    detector = next(o for o in g.objects if o["object_id"]=="rpc_detector_0")
    assert set(r["region_id"] for r in coating+trace) <= set(detector["region_ids"])
    assert max(r["priority"] for r in coating+trace) < min(r.priority for r in m.world.regions)
    # Explicit capture uses the same public interface with finite layers.
    m.apply_operations(hv_scale=0.,flux_scale=0.)
    s = a.capture(m.initial_state(),time_s=0.,state_id="a",state_kind="accepted")
    assert s.V(.003,0.,.0025)==0.


def test_clipped_pattern_and_mesh_independence():
    m = electrode_model("frame_cross",clipped=True)
    a = MicrophysicsInputAdapter(m)
    g = a.domain_geometry
    assert g.clipped
    for role in ("electrode_coating","electrode_trace"):
        np.testing.assert_array_equal(_overlay_mask(m,g.regions,role),m.role_elem==role)
    overlay = [r for r in g.regions if r["role"] in ("electrode_coating","electrode_trace")]
    assert overlay
    assert all(r["bounds_xyz_m"][2]>=0. and r["bounds_xyz_m"][3]<=.003 for r in overlay)
    b = MicrophysicsInputAdapter(electrode_model("frame_cross",clipped=True,gap_cells=2))
    assert a.domain_geometry.geometry_id == b.domain_geometry.geometry_id
    assert a.grid.mesh_id != b.grid.mesh_id
    c = MicrophysicsInputAdapter(electrode_model("frame",clipped=True))
    assert a.domain_geometry.geometry_id != c.domain_geometry.geometry_id

@pytest.mark.parametrize("pattern", ["frame", "frame_cross"])
def test_frame_corner_interior_partition(pattern):
    """The unfilled outer corner must not inherit its neighbour's material."""
    from mrpc_sim.stage0_setup.geometry_dimensions import detector_domain_y_mm

    m = electrode_model(pattern)
    g = MicrophysicsInputAdapter(m).domain_geometry
    block = m.electrode_cfg
    inset = float(block["frame_centerline_inset_mm"])*1e-3
    quarter_width = .25*float(block["silver_width_mm"])*1e-3
    origin = float(m.cfg.get("world", {}).get("detector_origin_x_mm", 0.))*1e-3
    half_y = .5*detector_domain_y_mm(m.cfg)*1e-3
    offsets = np.array([-quarter_width, quarter_width])
    x, y = np.meshgrid(origin+inset+offsets, -half_y+inset+offsets,
                       indexing="xy")
    actual = np.zeros(x.shape, dtype=bool)
    for region in g.regions:
        if region["role"] != "electrode_trace":
            continue
        x0,x1,y0,y1,_,_ = region["bounds_xyz_m"]
        actual |= (x>=x0)&(x<=x1)&(y>=y0)&(y<=y1)
    expected = np.array([[False, True], [True, True]])
    np.testing.assert_array_equal(m._electrode_lateral_mask(x,y,silver_only=True),
                                  expected)
    np.testing.assert_array_equal(actual, expected)
