"""Actual production 2D EQS model -> common input interface."""
import numpy as np
import pytest

from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import DepositionError
from mrpc_sim.stage1_run.step_1_deposition.step_00_mandatory_input import MicrophysicsInputAdapter
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitEQSSolver, SplitVoltageState
from test_planar_eqs_verification import planar_model, planar_spec
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import build_model


def test_actual_model_capture_matches_native_fields_and_flux():
    m = planar_model("2D", 2, active=True)
    m.apply_operations(hv_scale=.5, flux_scale=.25)
    adapter = MicrophysicsInputAdapter(m)
    v = m.initial_state()
    s = adapter.capture(v, time_s=1., state_id="a", state_kind="accepted")
    assert s.state.geometry_id == s.domain_geometry.geometry_id
    assert s.time_s == 1.
    assert s.HV()["rpc_electrode_top"] == m.V_HV*.5
    assert s.HV()["rpc_electrode_bottom"] == 0.
    np.testing.assert_array_equal(s.state.flux_Hz_m2, m.local_flux_Hz_cm2*1e4)
    np.testing.assert_array_equal(s.Phi(m.x, 0.), m.local_flux_Hz_cm2*1e4)
    np.testing.assert_array_equal(s.V(m.x, 0., m.z[:,None]), m.potential_grid(v))
    g = s.gap_geometry
    np.testing.assert_allclose(s.gap_voltage_drop_V/g.gap_length_m,
                               m.gap_effective_fields(v), rtol=1e-14)
    np.testing.assert_array_equal(g.patch_area_m2, m.deposition_geometry.patch_area_m2)
    np.testing.assert_array_equal(g.blocked, m.blocked_columns)
    assert g.lateral_xy_m.shape == (m.nx, 2)


def test_actual_split_trial_matches_authoritative_solver_and_reuses_geometry():
    m = planar_model("2D", 2, active=True)
    a = MicrophysicsInputAdapter(m)
    ref = m.initial_state()
    corr = np.zeros(m.N)
    corr[m.deposition_geometry.upper_nodes.ravel()] = 2e-14
    native = SplitVoltageState(ref, corr)
    s = a.capture(native, time_s=.001, state_id="trial-1", state_kind="trial")
    np.testing.assert_array_equal(
        (s.gap_voltage_drop_V/s.gap_geometry.gap_length_m).astype(float),
        SplitEQSSolver(m).fields(native))
    t = a.capture(native, time_s=.001, state_id="trial-2", state_kind="trial")
    assert s.domain_geometry is t.domain_geometry and s.gap_geometry is t.gap_geometry
    assert t.state.state_id != s.state.state_id
    assert s.state.potential.is_split
    np.testing.assert_array_equal(s.state.potential.correction_V.ravel(), corr)
    with pytest.raises(ValueError):
        s.gap_voltage_drop_V.setflags(write=True)


def test_capture_rejects_stale_voltage_after_operations():
    m = planar_model("2D", 1, active=True)
    a = MicrophysicsInputAdapter(m)
    old = m.initial_state()
    m.apply_operations(hv_scale=.5, flux_scale=0.)
    with pytest.raises(DepositionError, match="prescribed operation"):
        a.capture(old, time_s=1., state_id="stale", state_kind="trial")
    s = a.capture(m.initial_state(), time_s=1., state_id="new", state_kind="accepted")
    assert not np.any(s.state.flux_Hz_m2)
    assert s.HV()["rpc_electrode_top"] == m.V_HV*.5


def test_geometry_identity_independent_of_real_mesh_refinement():
    a = MicrophysicsInputAdapter(planar_model("2D", 1))
    b = MicrophysicsInputAdapter(planar_model("2D", 5))
    assert a.domain_geometry.geometry_id == b.domain_geometry.geometry_id
    assert a.grid.mesh_id != b.grid.mesh_id


def test_clipped_model_uses_actual_domain_not_original_world():
    spec = planar_spec("2D", 1, active=True)
    spec.cfg["domain"] = dict(x0_mm=3., y0_mm=0., z0_mm=2.5,
                             delta_x_mm=4., delta_y_mm=6., delta_z_mm=5.)
    m = build_model(spec)
    a = MicrophysicsInputAdapter(m)
    assert a.domain_geometry.clipped
    np.testing.assert_allclose(a.domain_geometry.bounds_uz_m,
                               [.001, .005, 0., .005], atol=1e-15, rtol=0.)
    s = a.capture(m.initial_state(), time_s=0., state_id="a", state_kind="accepted")
    with pytest.raises(DepositionError, match="grid"):
        s.Phi(0., 0.)


def test_actual_3d_model_has_same_capture_interface():
    m = planar_model("3D", 1)
    a = MicrophysicsInputAdapter(m)
    s = a.capture(m.initial_state(), time_s=0., state_id="a", state_kind="accepted")
    assert s.state.grid.dimension == "3D"
    assert s.state.geometry_id == s.domain_geometry.geometry_id
