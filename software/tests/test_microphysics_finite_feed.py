"""Bounded actual-model finite-feed DOMAIN and electrical state checks."""
from copy import deepcopy
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from mrpc_sim.proposal.plan import build_proposal_plan
from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import DepositionError
from mrpc_sim.stage1_run.step_1_deposition.step_00_mandatory_input import MicrophysicsInputAdapter
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import build_model


def _model(tap_y_mm):
    # Reuse the small, existing external-feed regression configuration.
    root = Path(__file__).resolve().parents[2] / "configs/specific/proposals"
    plan = build_proposal_plan(root, "active_rate_hv_turn_on",
                              abstract_experiment_ids={"external_feed_with_spacers"})
    point = plan.region.points[0]
    cfg = deepcopy(point.cfg)
    cfg["hv_feed"]["detector_tap_y_mm"] = tap_y_mm
    mesh = cfg["temporal3d"]["mesh"]
    mesh.pop("preserve_material_interfaces", None)
    mesh["refine_local_features"] = False
    return build_model(replace(point, cfg=cfg))


def _raster_from_export(model, geometry):
    """Independently evaluate the public physical volume descriptors."""
    z, y, x = np.meshgrid(*(.5*(a[:-1]+a[1:]) for a in
                           (model.z, model.y, model.x)), indexing="ij")
    roles = np.full(x.shape, "world_fill", dtype=object)
    materials = np.full(x.shape, geometry.fill_material_id, dtype=object)
    for r in sorted(geometry.regions, key=lambda r: r["priority"]):
        x0, x1, y0, y1, z0, z1 = r["bounds_xyz_m"]
        shape = r["geometry"]
        mask = ((x >= x0) & (x <= x1) & (y >= y0-1e-14)
                & (y <= y1+1e-14) & (z >= z0) & (z <= z1))
        if shape["type"] == "xz_extrusion":
            section = shape["cross_section"]
            kind = section.get("type", "box")
            if kind == "circle":
                mask &= ((x-section["center_x_m"])**2
                         + (z-section["center_z_m"])**2 <= section["radius_m"]**2)
            elif kind == "convex_polygon":
                vertices = np.asarray(section["vertices_m"])
                for p, q in zip(vertices, np.roll(vertices, -1, axis=0)):
                    mask &= ((q[0]-p[0])*(z-p[1])
                             -(q[1]-p[1])*(x-p[0]) >= -1e-14)
            else:
                assert kind in ("box", "rectangle")
        elif shape["type"] == "cylinder_z":
            cx, cy = shape["center_xy_m"]
            mask &= ((x-cx)**2+(y-cy)**2 <= shape["radius_m"]**2)
        else:
            assert shape["type"] == "box"
        roles[mask] = r["role"]
        materials[mask] = r["material_id"]
    return roles, materials


@pytest.mark.parametrize("tap_y_mm", [0., .4])
def test_actual_finite_feed_export_and_terminal_state(tap_y_mm):
    m = _model(tap_y_mm)
    adapter = MicrophysicsInputAdapter(m)
    g = adapter.domain_geometry
    source = next(o for o in g.objects if o["object_id"] == "external_hv_supply_0")
    feed = [r for r in g.regions if r["object_id"] == source["object_id"]]
    assert set(r["region_id"] for r in feed) == set(source["region_ids"])
    cfg = m.cfg["hv_feed"]
    depth = float(cfg["depth_mm"])*1e-3
    insulation = float(cfg["insulation_thickness_mm"])*1e-3
    housing = float(cfg["housing_depth_mm"])*1e-3
    y = tap_y_mm*1e-3
    widths = {"conductive_lead": depth,
              "connector_insulation": depth+2*insulation,
              "hv_source_enclosure": housing}
    assert set(widths) <= set(r["role"] for r in feed)
    native = {r.region_id: r for r in m.world.regions}
    for r in feed:
        if r["role"] in widths:
            w = widths[r["role"]]
            np.testing.assert_allclose(r["bounds_xyz_m"][2:4], [y-w/2, y+w/2],
                                       rtol=0, atol=1e-15)
        for key in ("electrical_branch", "electrical_role"):
            if key in native[r["region_id"]].metadata:
                assert r["metadata"][key] == native[r["region_id"]].metadata[key]
    role, material = _raster_from_export(m, g)
    np.testing.assert_array_equal(role, m.role_elem)
    np.testing.assert_array_equal(material, m.material_id_elem)

    terminals = {p["point_id"]: p for p in g.points
                 if p["role"] == "hv_source_terminal"}
    assert set(terminals) == {"hv_positive_terminal", "hv_return_terminal"}
    assert set(source["point_ids"]) == set(terminals)
    assert all(s["boundary_condition"]["type"] != "dirichlet" for s in g.surfaces)
    nodes = {}
    for key, p in terminals.items():
        x, py, z = p["xyz_m"]
        assert py == pytest.approx(y, abs=1e-15)
        assert p["metadata"]["terminal"] == ("positive" if "positive" in key else "return")
        i, j, k = (int(np.argmin(abs(axis-v))) for axis,v in
                   ((m.x,x),(m.y,py),(m.z,z)))
        np.testing.assert_allclose([m.x[i], m.y[j], m.z[k]], [x,py,z],
                                   rtol=0, atol=1e-12)
        nodes[key] = m.node(k,j,i)
    assert set(nodes.values()) == set(m.fixed_idx)

    # A prescribed-node-consistent trial is sufficient to verify state binding.
    # This is not a converged electrical solution or a transient simulation.
    m.apply_operations(hv_scale=0., flux_scale=0.)
    zero = np.zeros(m.N)
    off = adapter.capture(zero, time_s=0., state_id="off", state_kind="trial")
    assert off.HV() == {key: 0. for key in nodes}
    m.apply_operations(hv_scale=.5, flux_scale=.25)
    trial = zero.copy()
    trial[m.fixed_idx] = m.fixed_V
    on = adapter.capture(trial, time_s=1., state_id="on", state_kind="trial")
    expected = {"hv_positive_terminal": .5*float(m.cfg["electrical"]["voltage_per_gap_V"])
                *m.n_gaps, "hv_return_terminal": 0.}
    assert on.HV() == expected
    for key, p in terminals.items():
        assert on.V(*p["xyz_m"]) == pytest.approx(expected[key], abs=1e-9)
    assert off.domain_geometry is on.domain_geometry is g
    np.testing.assert_array_equal(on.gap_voltage_drop_V, 0.)
    np.testing.assert_array_equal(on.state.flux_Hz_m2,
                                  np.full((m.ny,m.nx), m.flux_Hz_cm2*1e4))
    with pytest.raises(DepositionError, match="prescribed operation"):
        adapter.capture(zero, time_s=1., state_id="stale", state_kind="trial")
