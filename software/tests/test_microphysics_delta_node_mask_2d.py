"""Native node-mask delta support: nominal events distinct from active events."""
import numpy as np
import pytest

from mrpc_sim.stage1_run.step_1_deposition.delta_execution import DeltaExecution, MODES
from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import DepositionError
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitEQSSolver, SplitVoltageState
from test_microphysics_delta_fractional_2d import model as rectangular
from test_microphysics_delta_circular_2d import model as circular
from test_microphysics_delta_execution import compare
from test_microphysics_split_integration import compare_result
from test_planar_eqs_verification import TAU_S


def make(shape,gaps):
    return rectangular(gaps,rule="node_mask") if shape=="box" else circular(gaps,"center",rule="node_mask")


@pytest.mark.parametrize("shape",["box","circle"])
@pytest.mark.parametrize("gaps",[1,2])
@pytest.mark.parametrize("flux",[0.,.5])
def test_native_mask_three_path_equivalence(shape,gaps,flux):
    m=make(shape,gaps)
    m.apply_operations(hv_scale=.5,flux_scale=flux)
    g=m.deposition_geometry
    assert np.any(g.blocked_columns & (g.patch_area_m2>0))
    v=np.full(m.N,1000.)
    v[g.upper_nodes.ravel()]+=np.resize([-200.,0.,200.],g.upper_nodes.size)
    v[m.fixed_idx]=m.fixed_V
    b=DeltaExecution(m)
    full,structured,direct=compare(b,v)
    native=m.deposition_result(v)
    np.testing.assert_allclose(direct.current_A,native.current_A,rtol=1e-12,atol=1e-24)
    np.testing.assert_allclose(direct.residual_jacobian_S.toarray(),
        m.deposition_residual_jacobian(native).toarray(),rtol=1e-12,atol=1e-30)
    nominal=g.patch_area_m2*m.local_flux_Hz_cm2[None,:]*1e4
    np.testing.assert_allclose(direct.action.source_event_rate_Hz,nominal,rtol=1e-12,atol=0.)
    assert not np.any(direct.action.charge_C_per_event[g.blocked_columns])
    active=np.where(g.blocked_columns,0.,g.patch_area_m2)
    for result in (full,structured):
        out=result.physical_output
        np.testing.assert_allclose(np.bincount(b._slots,weights=out.source.area_m2,
            minlength=active.size),active.ravel(),rtol=1e-12,atol=0.)
        np.testing.assert_allclose(out.input_event_rate_Hz.sum(),
            np.sum(np.where(g.blocked_columns,0.,nominal)),rtol=1e-12,atol=0.)
    assert abs(direct.current_A.sum())<=1e-12*np.abs(direct.current_A).sum()


def test_node_mask_rejects_inconsistent_native_mask():
    m=make("box",1)
    g=m.deposition_geometry
    i=np.flatnonzero(g.blocked_columns[0] & (g.patch_area_m2[0]>0))[0]
    g.blocked_columns[0,i]=False
    with pytest.raises(DepositionError,match="node mask differs"):
        DeltaExecution(m)


@pytest.mark.parametrize("mode",MODES)
def test_node_mask_split_trajectory(mode):
    a,b=make("box",1),make("box",1)
    native=SplitEQSSolver(a)
    modular=SplitEQSSolver(b,experimental_delta_mode=mode)
    sa,sb=(SplitVoltageState.from_reference(m.initial_state()) for m in (a,b))
    dt=TAU_S/10
    for i,flux in enumerate((.25,0.,.5)):
        for m in (a,b):
            m.apply_operations(hv_scale=1.,flux_scale=flux)
        ra,rb=native.step(sa,dt),modular.step(sb,dt,deposition_time_s=(i+1)*dt)
        compare_result(ra,rb)
        sa,sb=ra.state,rb.state
