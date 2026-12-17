"""Native 3D disk node-mask equivalence, not curved fractional support."""
import numpy as np
import pytest

from mrpc_sim.stage1_run.step_1_deposition.delta_execution import DeltaExecution, MODES
from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import DepositionError
from mrpc_sim.stage1_run.step_1_deposition.step_05_mandatory_planar_eqs_output import PlanarEQSOutputBinding
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import build_model
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitEQSSolver, SplitVoltageState
from test_microphysics_delta_execution import compare
from test_microphysics_split_integration import compare_result
from test_planar_eqs_verification import planar_spec, RHO_OHM_CM, TAU_S


def model(gaps=1, rule="node_mask"):
    spec = planar_spec("3D", 1, active=True)
    spec.cfg["geometry"].update(n_gaps=gaps,stagger_offsets_mm=[0.]*gaps)
    spec.cfg["world"]["z_max_mm"] = 2.+3.*gaps
    spec.cfg["electrical"]["plate_resistivity_ohm_cm"] = [RHO_OHM_CM]*(gaps+1)
    spec.cfg["geometry3d"].update(spacer_geometry="disk",
        disk_spacer_diameter_mm=1.,
        disk_spacer_centers_xy_mm_by_gap=[[[2.+2.*(g%2),0.]] for g in range(gaps)])
    spec.cfg["temporal3d"]["mesh"]["deposition_patch_rule"] = rule
    return build_model(spec)


@pytest.mark.parametrize("gaps",[1,2])
@pytest.mark.parametrize("flux",[0.,.5])
def test_disk_mask_three_path_equivalence(gaps,flux):
    m = model(gaps)
    m.apply_operations(hv_scale=.5,flux_scale=flux)
    g = m.deposition_geometry
    assert np.any(g.blocked_columns & (g.patch_area_m2>0.))
    X,Y = np.meshgrid(m.x,m.y,indexing="xy")
    for k in range(gaps):
        expected = ((X-(2.+2.*(k%2))*1e-3)**2+Y**2 <= (.5e-3)**2+1e-18)
        np.testing.assert_array_equal(g.blocked_columns[k],
            expected.ravel() | (g.patch_area_m2[k]==0.))
    if gaps==2:
        assert not np.array_equal(g.blocked_columns[0],g.blocked_columns[1])
    v = np.full(m.N,1000.)
    v[g.upper_nodes.ravel()] += np.resize([-200.,0.,200.],g.upper_nodes.size)
    v[m.fixed_idx] = m.fixed_V
    b = DeltaExecution(m)
    full,structured,direct = compare(b,v)
    native = m.deposition_result(v)
    np.testing.assert_allclose(direct.current_A,native.current_A,rtol=1e-12,atol=1e-24)
    np.testing.assert_allclose(direct.residual_jacobian_S.toarray(),
        m.deposition_residual_jacobian(native).toarray(),rtol=1e-12,atol=1e-30)
    active = np.where(g.blocked_columns,0.,g.patch_area_m2)
    nominal = g.patch_area_m2*m.flux_Hz_cm2*1e4
    np.testing.assert_allclose(direct.action.source_event_rate_Hz.ravel(),nominal.ravel(),
        rtol=1e-12,atol=0.)
    assert not np.any(direct.action.charge_C_per_event.ravel()[g.blocked_columns.ravel()])
    for result in (full,structured):
        out = result.physical_output
        np.testing.assert_allclose(np.bincount(b._slots,weights=out.source.area_m2,
            minlength=active.size),active.ravel(),rtol=1e-12,atol=0.)
        np.testing.assert_allclose(out.input_event_rate_Hz.sum(),
            active.sum()*m.flux_Hz_cm2*1e4,rtol=1e-12,atol=0.)
    assert abs(direct.current_A.sum())<=1e-12*np.abs(direct.current_A).sum()


def test_disk_scope_and_mask_authentication():
    m = model()
    with pytest.raises(DepositionError,match="obstructed"):
        PlanarEQSOutputBinding(m)
    g = m.deposition_geometry
    i = np.flatnonzero(g.blocked_columns[0] & (g.patch_area_m2[0]>0.))[0]
    g.blocked_columns[0,i] = False
    with pytest.raises(DepositionError,match="disk node mask or nominal areas"):
        DeltaExecution(m)


def test_disk_fractional_not_silently_binary():
    m = model(rule="fractional")
    b = DeltaExecution(m)
    assert b._planar._fractional_disk and not b._planar._disk_node_mask
    assert m.deposition_geometry.fractional_patch_area_m2 is not None
    np.testing.assert_allclose(np.bincount(b._slots,weights=b._planar.source.area_m2,
        minlength=m.deposition_geometry.patch_area_m2.size),
        m.deposition_geometry.patch_area_m2.ravel(),rtol=1e-12,atol=0.)


@pytest.mark.parametrize("mode",MODES)
def test_disk_split_step(mode):
    a,b = model(),model()
    native,modular = SplitEQSSolver(a),SplitEQSSolver(b,experimental_delta_mode=mode)
    sa,sb = (SplitVoltageState.from_reference(m.initial_state()) for m in (a,b))
    dt = TAU_S/10
    for m in (a,b):
        m.apply_operations(hv_scale=1.,flux_scale=.25)
    compare_result(native.step(sa,dt),modular.step(sb,dt,deposition_time_s=dt))
