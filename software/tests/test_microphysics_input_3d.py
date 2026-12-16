"""3D resolved volume and common actual-model binding checks."""
from dataclasses import replace

import numpy as np
import pytest

from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import DepositionError
from mrpc_sim.stage1_run.step_1_deposition.step_00_mandatory_input import MicrophysicsInputAdapter
from mrpc_sim.stage1_run.step_1_deposition.step_00_mandatory_fields import MicrophysicsFields
from mrpc_sim.stage1_run.step_1_deposition.step_00_mandatory_domain_geometry import (
    export_domain_geometry_3d,
)
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitEQSSolver
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import build_model
from test_planar_eqs_verification import planar_model, planar_spec


def test_native_3d_capture_matches_actual_fields_flux_and_areas():
    m = planar_model("3D", 2, active=True)
    m.apply_operations(hv_scale=.5, flux_scale=.25)
    a = MicrophysicsInputAdapter(m)
    native = m.initial_split_state()
    s = a.capture(native, time_s=.001, state_id="trial", state_kind="trial")
    assert s.HV()["rpc_electrode_top"] == 3000.
    assert s.HV()["rpc_electrode_bottom"] == 0.
    assert s.state.grid.shape == (m.nz, m.ny, m.nx)
    np.testing.assert_array_equal(s.state.flux_Hz_m2,
                               np.full((m.ny,m.nx), m.flux_Hz_cm2*1e4))
    np.testing.assert_array_equal(s.Phi(m.x[None,:],m.y[:,None]), s.state.flux_Hz_m2)
    expected = SplitEQSSolver(m).fields(native).reshape(m.n_gaps,m.ny,m.nx)
    np.testing.assert_array_equal(
        (s.gap_voltage_drop_V/s.gap_geometry.gap_length_m).astype(float), expected)
    np.testing.assert_array_equal(s.gap_geometry.patch_area_m2,
        m.deposition_geometry.patch_area_m2.reshape(expected.shape))
    np.testing.assert_array_equal(s.gap_geometry.blocked,
        m.deposition_geometry.blocked_columns.reshape(expected.shape))
    assert s.gap_geometry.lateral_xy_m.shape == (m.ny,m.nx,2)
    np.testing.assert_array_equal(s.gap_geometry.lateral_xy_m[0,:,0], m.x)
    np.testing.assert_array_equal(s.gap_geometry.lateral_xy_m[:,0,1], m.y)
    assert a.capture(native,time_s=.001,state_id="trial2",state_kind="trial").domain_geometry is s.domain_geometry


def test_planar_geometry_is_independent_of_real_mesh_refinement():
    a = MicrophysicsInputAdapter(planar_model("3D", 1))
    b = MicrophysicsInputAdapter(planar_model("3D", 2))
    assert a.domain_geometry.geometry_id == b.domain_geometry.geometry_id
    assert a.grid.mesh_id != b.grid.mesh_id
    s = a.capture(a._model.initial_state(),time_s=0.,state_id="a",state_kind="accepted")
    with pytest.raises(DepositionError, match="identity"):
        MicrophysicsFields(s.state, replace(s.domain_geometry,geometry_id="other"))
    with pytest.raises(DepositionError, match="span"):
        MicrophysicsFields(s.state, replace(s.domain_geometry,bounds_xyz_m=(0.,.007,-.003,.003,0.,.005)))


def test_same_public_planar_fields_for_actual_models():
    m2, m3 = (planar_model(d, 1, active=True) for d in ("2D","3D"))
    a, b = [MicrophysicsInputAdapter(m).capture(
        m.initial_state(),time_s=0.,state_id="a",state_kind="accepted") for m in (m2,m3)]
    x = np.array([.001,.003,.005])
    np.testing.assert_allclose(a.Phi(x,0.), b.Phi(x,0.), rtol=1e-14)
    np.testing.assert_allclose(a.V(x,0.,.0025), b.V(x,0.,.0025),rtol=1e-10)
    assert a.HV() == b.HV()


def test_clipped_3d_disk_geometry_and_actual_fractional_support():
    spec = planar_spec("3D", 1, active=True)
    spec.cfg["geometry3d"].update(spacer_geometry="disk",
        disk_spacer_diameter_mm=1., disk_spacer_centers_xy_mm=[[3.,0.],[3.,-2.]])
    spec.cfg["temporal3d"]["mesh"]["deposition_patch_rule"] = "fractional"
    spec.cfg["domain"] = dict(x0_mm=3.,y0_mm=1.,z0_mm=2.5,
        delta_x_mm=6.,delta_y_mm=2.,delta_z_mm=5.)
    m = build_model(spec)
    a = MicrophysicsInputAdapter(m)
    g = a.domain_geometry
    assert g.clipped
    np.testing.assert_allclose(g.bounds_xyz_m,[0.,.006,0.,.002,0.,.005],atol=1e-15,rtol=0.)
    disks = [r for r in g.spacers if r["geometry"]["type"]=="cylinder_z"]
    assert len(disks)==1
    assert disks[0]["geometry"]["center_xy_m"] == (.003,0.)
    np.testing.assert_allclose(disks[0]["bounds_xyz_m"],
        [.0025,.0035,0.,.0005,.002,.003], atol=1e-15,rtol=0.)
    assert disks[0]["region_id"] in next(o for o in g.objects if o["object_id"]=="rpc_detector_0")["region_ids"]
    assert all(r["bounds_xyz_m"][2]>=0. and r["bounds_xyz_m"][3]<=.002 for r in g.regions)
    s = a.capture(m.initial_state(),time_s=0.,state_id="a",state_kind="accepted")
    assert np.sum(s.gap_geometry.patch_area_m2) == pytest.approx(.006*.002-.5*np.pi*.0005**2,rel=1e-10)
    with pytest.raises(DepositionError, match="grid"):
        s.Phi(.003,-.001)
    with pytest.raises(TypeError):
        disks[0]["geometry"]["radius_m"]=1.


def test_unexported_electrode_overlay_is_explicitly_rejected():
    m = planar_model("3D",1)
    # Exercise the guard without constructing an unsupported export fixture.
    m.electrode_cfg = {"base_material":"copper"}
    with pytest.raises(DepositionError,match="electrode layer"):
        export_domain_geometry_3d(m)
