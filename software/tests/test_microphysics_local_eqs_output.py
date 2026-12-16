"""Explicit native local Stage 00--05 binding, compared to production paths."""
import numpy as np
import pytest

from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import DepositionError
from mrpc_sim.stage1_run.step_1_deposition.rate_loading import CHARGE_MODELS
from mrpc_sim.stage1_run.step_1_deposition.step_05_mandatory_local_eqs_output import (
    LocalEQSOutputBinding, _incidence,
)
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import build_model
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitEQSSolver, SplitVoltageState
from test_planar_eqs_verification import planar_model, planar_spec


def evaluate(binding, v, state="trial"):
    return binding.evaluate(v,time_s=.001,state_id=state,state_kind="trial")


def compare(model,binding,v,*,split=False):
    a=evaluate(binding,v)
    f=SplitEQSSolver(model).fields(v) if split else model.gap_effective_fields(v)
    ref=model.deposition_from_gap_fields(f)
    np.testing.assert_allclose(a.charge_C_per_event,ref.charge_C_per_event,rtol=1e-13,atol=0.)
    np.testing.assert_allclose(a.dcharge_dfield_C_m_V,ref.dcharge_dfield_C_m_V,rtol=1e-13,atol=0.)
    np.testing.assert_array_equal(a.field_sign,ref.field_sign)
    np.testing.assert_allclose(a.current_A,ref.current_A,rtol=1e-12,atol=1e-24)
    np.testing.assert_allclose(a.receiver_current_A,ref.receiver_current_A,rtol=1e-12,atol=1e-24)
    for name in ("positive_ion","electron"):
        np.testing.assert_allclose(a.kernel.component_matrix(name).toarray(),
            ref.kernel.component_matrix(name).toarray(),rtol=1e-13,atol=0.)
    np.testing.assert_array_equal(a.kernel.receiver_nodes,ref.kernel.receiver_nodes)
    np.testing.assert_array_equal(a.kernel.source_area_m2,ref.kernel.source_area_m2)
    np.testing.assert_allclose(a.residual_jacobian_S.toarray(),
        model.deposition_residual_jacobian(ref).toarray(),rtol=1e-12,atol=1e-24)
    if not split:
        np.testing.assert_allclose(a.current_A,model.deposition_current_A(v),rtol=1e-12,atol=1e-24)
    assert a.input.state.geometry_id==a.input.domain_geometry.geometry_id
    assert a.profiles.event_basis=="incident_per_gap"
    return a


@pytest.mark.parametrize("dimension",["2D","3D"])
@pytest.mark.parametrize("polarity",[-1.,0.,1.])
def test_native_local_current_kernel_and_jacobian(dimension,polarity):
    m=planar_model(dimension,2,active=True)
    m.apply_operations(hv_scale=1.,flux_scale=.25)
    trial=polarity*np.linspace(-100.,100.,m.N)
    trial[m.fixed_idx]=m.fixed_V
    binding=LocalEQSOutputBinding(m)
    a=compare(m,binding,trial)
    np.testing.assert_array_equal(a.field_sign,np.full_like(a.field_sign,polarity))
    assert a.residual_jacobian_S.nnz
    if polarity==0.:
        assert not np.any(a.current_A)
        assert not a.kernel.K_sigma_C_m2_per_event.nnz
    else:
        assert np.any(a.current_A)
    # Independent central finite difference of the residual on actual
    # free-node perturbations; this linear charge law is smooth at zero.
    direction=np.linspace(-.7,.9,len(m.free_idx))
    step=np.zeros(m.N)
    step[m.free_idx]=direction*1e-3
    plus=evaluate(binding,trial+step,"plus")
    minus=evaluate(binding,trial-step,"minus")
    fd=-(plus.current_A-minus.current_A)[m.free_idx]/(2e-3)
    np.testing.assert_allclose(a.residual_jacobian_S@direction,fd,
        rtol=1e-7,atol=1e-18)


@pytest.mark.parametrize("dimension",["2D","3D"])
@pytest.mark.parametrize("closure",["table","custom"])
def test_discontinuous_zero_field_preserves_newton_convention(dimension,closure,monkeypatch):
    spec=planar_spec(dimension,2,active=True)
    spec.cfg["rate_loading"]["tabulated_absolute_field"]["q_pC"]=[1.,31.]
    m=build_model(spec)
    slope=5e-18
    if closure=="custom":
        # Explicit nonzero magnitude slope at q(0)>0; the signed current
        # is still discontinuous and must select a zero Newton slope.
        name="rpc_test_discontinuous_local"
        monkeypatch.setitem(CHARGE_MODELS,name,
            lambda E,cfg:(1e-12+slope*E,np.full_like(E,slope)))
        monkeypatch.setitem(m.cfg["rate_loading"],"deposited_charge_model",name)
    trial=np.zeros(m.N)
    trial[m.fixed_idx]=m.fixed_V
    binding=LocalEQSOutputBinding(m)
    a=compare(m,binding,trial)
    np.testing.assert_allclose(a.charge_C_per_event,1e-12,rtol=1e-14,atol=0.)
    expected_slope=0. if closure=="table" else slope
    np.testing.assert_allclose(a.dcharge_dfield_C_m_V,expected_slope,rtol=1e-14,atol=0.)
    assert not np.any(a.current_A)
    assert not a.residual_jacobian_S.nnz
    assert not np.any(a.profiles.components[0].charge_C_per_event)
    direction=np.zeros(m.N)
    direction[m.deposition_geometry.upper_nodes.ravel()]=1e-3
    assert not np.any(direction[m.fixed_idx])
    plus=evaluate(binding,trial+direction,"positive")
    minus=evaluate(binding,trial-direction,"negative")
    assert np.any(plus.current_A)
    np.testing.assert_allclose(plus.current_A,-minus.current_A,rtol=1e-13,atol=0.)


@pytest.mark.parametrize("dimension",["2D","3D"])
def test_operation_flux_and_split_state_binding(dimension):
    m=planar_model(dimension,2,active=True)
    binding=LocalEQSOutputBinding(m)
    m.apply_operations(hv_scale=.5,flux_scale=.25)
    v=m.initial_split_state()
    a=compare(m,binding,v,split=True)
    m.apply_operations(hv_scale=.5,flux_scale=0.)
    b=compare(m,binding,v,split=True)
    assert np.any(a.current_A)
    assert not np.any(b.current_A)
    assert not b.residual_jacobian_S.nnz
    np.testing.assert_array_equal(a.charge_C_per_event,b.charge_C_per_event)
    assert b.kernel.K_sigma_C_m2_per_event.nnz


@pytest.mark.parametrize("rule",["node_mask","fractional"])
def test_actual_disk_support_3d(rule):
    spec=planar_spec("3D",1,active=True)
    spec.cfg["geometry3d"].update(spacer_geometry="disk",
        disk_spacer_diameter_mm=1.,disk_spacer_centers_xy_mm=[[2.,0.]])
    spec.cfg["temporal3d"]["mesh"]["deposition_patch_rule"]=rule
    m=build_model(spec)
    a=compare(m,LocalEQSOutputBinding(m),m.initial_state())
    g=m.deposition_geometry
    if rule=="node_mask":
        assert np.any(g.blocked_columns)
    else:
        assert np.any(g.patch_area_m2 < g.dual_width_x_m[None,:])
    assert not np.any(a.charge_C_per_event.ravel()[g.blocked_columns.ravel()])
    assert not np.any(a.kernel.K_sigma_C_m2_per_event[:,g.blocked_columns.ravel()].data)


@pytest.mark.parametrize("dimension",["2D","3D"])
def test_native_binding_rejects_stale_geometry_and_backend(dimension):
    m=planar_model(dimension,2,active=True)
    binding=LocalEQSOutputBinding(m)
    v=m.initial_state()
    m.cfg["deposition"]={"backend":"local_gap_column_qE_gaussian_species_spread"}
    with pytest.raises(DepositionError,match="zero-spread"):
        evaluate(binding,v)
    m.cfg.pop("deposition")
    m.deposition_geometry.lower_nodes[0,0]=m.deposition_geometry.lower_nodes[0,1]
    with pytest.raises(DepositionError,match="support changed"):
        evaluate(binding,v)


def test_shared_node_accumulation():
    B=_incidence(np.array([0,1]),np.array([1,2]),3)
    np.testing.assert_array_equal(B@np.array([2.,3.]),[2.,1.,-3.])
    np.testing.assert_array_equal(B.toarray(),[[1.,0.],[-1.,1.],[0.,-1.]])

@pytest.mark.parametrize("dimension",["2D","3D"])
def test_native_binding_checks_actual_free_mapping(dimension):
    m=planar_model(dimension,2,active=True)
    mapping=m.global_to_free if dimension=="2D" else m._global_to_free
    binding=LocalEQSOutputBinding(m)
    v=m.initial_state()
    i,j=m.free_idx[:2]
    mapping[i],mapping[j]=mapping[j],mapping[i]
    with pytest.raises(DepositionError,match="support changed"):
        evaluate(binding,v)
    with pytest.raises(DepositionError,match="inconsistent native free-node mapping"):
        LocalEQSOutputBinding(m)
