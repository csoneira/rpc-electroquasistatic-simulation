"""Lightweight native action: no per-evaluation diagnostic materialization."""
import numpy as np
import pytest

from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import DepositionError
from mrpc_sim.stage1_run.step_1_deposition import step_00_mandatory_input as inputs
from mrpc_sim.stage1_run.step_1_deposition import step_05_mandatory_local_eqs_output as local
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitVoltageState
from test_microphysics_local_eqs_output import compare, evaluate
from test_planar_eqs_verification import planar_model


def assert_action_equal(a,b,*,jac=True):
    for name in ("field_sign","charge_C_per_event","dcharge_dfield_C_m_V",
                 "source_event_rate_Hz","current_A"):
        np.testing.assert_array_equal(getattr(a,name),getattr(b,name))
    if jac:
        np.testing.assert_array_equal(a.residual_jacobian_S.toarray(),
                                      b.residual_jacobian_S.toarray())
    else:
        assert a.residual_jacobian_S is None


@pytest.mark.parametrize("dimension",["2D","3D"])
@pytest.mark.parametrize("polarity",[-1.,0.,1.])
def test_action_matches_verified_native_output(dimension,polarity):
    m=planar_model(dimension,2,active=True)
    binding=local.LocalEQSOutputBinding(m)
    v=polarity*np.linspace(-100.,100.,m.N)
    v[m.fixed_idx]=m.fixed_V
    expected=compare(m,binding,v)
    assert_action_equal(binding.evaluate_action(v),expected)
    assert_action_equal(binding.evaluate_action(v,with_jacobian=False),expected,jac=False)


@pytest.mark.parametrize("dimension",["2D","3D"])
def test_split_subulp_state_preserved_without_snapshot(dimension):
    m=planar_model(dimension,2,active=True)
    binding=local.LocalEQSOutputBinding(m)
    ref=np.full(m.N,1000.)
    ref[m.fixed_idx]=m.fixed_V
    corr=np.zeros(m.N)
    corr[m.deposition_geometry.upper_nodes.ravel()]=1e-14
    assert not np.any(corr[m.fixed_idx])
    v=SplitVoltageState(ref,corr)
    np.testing.assert_array_equal(v.rounded_potential_V(),ref)
    drops,flux=binding._input.sample_local_inputs(v)
    expected=compare(m,binding,v,split=True)
    np.testing.assert_array_equal(drops,expected.input.gap_voltage_drop_V)
    np.testing.assert_array_equal(flux,expected.input.state.flux_Hz_m2)
    a=binding.evaluate_action(v)
    assert_action_equal(a,expected)
    assert np.any(a.current_A)
    assert not np.any(binding.evaluate_action(ref).current_A)
    assert not np.shares_memory(drops,v.reference_V)
    assert not np.shares_memory(drops,v.correction_V)


@pytest.mark.parametrize("dimension",["2D","3D"])
def test_current_only_avoids_snapshot_kernel_and_jacobian(dimension,monkeypatch):
    m=planar_model(dimension,2,active=True)
    binding=local.LocalEQSOutputBinding(m)
    v=m.initial_state()
    expected=compare(m,binding,v)
    def forbidden(*args,**kwargs):
        raise AssertionError("diagnostic construction in lightweight action")
    monkeypatch.setattr(binding._input,"capture",forbidden)
    monkeypatch.setattr(inputs,"PotentialSnapshot",forbidden)
    monkeypatch.setattr(inputs,"_commands",forbidden)
    monkeypatch.setattr(local,"paired_charge_profiles",forbidden)
    monkeypatch.setattr(local,"SurfaceDepositionKernel",forbidden)
    monkeypatch.setattr(local,"diags",forbidden)
    monkeypatch.setattr(local,"_assemble_local_jacobian",forbidden)
    a=binding.evaluate_action(v,with_jacobian=False)
    assert_action_equal(a,expected,jac=False)
    for name in ("field_sign","charge_C_per_event","dcharge_dfield_C_m_V",
                 "source_event_rate_Hz","current_A"):
        value=getattr(a,name)
        with pytest.raises(ValueError):
            value.setflags(write=True)
    # No operation flux or caller voltage is retained by the result.
    m.apply_operations(hv_scale=1.,flux_scale=0.)
    b=binding.evaluate_action(v,with_jacobian=False)
    assert not np.any(b.current_A)
    assert np.any(a.current_A)
    np.testing.assert_array_equal(a.charge_C_per_event,b.charge_C_per_event)


@pytest.mark.parametrize("dimension",["2D","3D"])
def test_lightweight_rejects_stale_operation_and_nonfinite_trial(dimension):
    m=planar_model(dimension,2,active=True)
    binding=local.LocalEQSOutputBinding(m)
    v=m.initial_state()
    bad=v.copy()
    bad[m.free_idx[0]]=np.nan
    with pytest.raises(DepositionError,match="finite native float64"):
        binding.evaluate_action(bad)
    with pytest.raises(DepositionError,match="with_jacobian"):
        binding.evaluate_action(v,with_jacobian=1)
    m.apply_operations(hv_scale=.5,flux_scale=.25)
    with pytest.raises(DepositionError,match="prescribed operation"):
        binding.evaluate_action(v)
    new=m.initial_state()
    assert_action_equal(binding.evaluate_action(new),evaluate(binding,new))

@pytest.mark.parametrize("weights",[
    [2.,3.,-3.,-4.],
    [0.,0.,0.,0.],
    [1.,2.,3.,4.],
])
def test_cached_jacobian_pattern_matches_incidence(weights):
    # Repeated receiving pairs, shared nodes, a fixed node and signed
    # derivative cancellation. Compare to independent incidence algebra.
    lower=np.array([0,1,1,3])
    upper=np.array([1,2,2,0])
    mapping=np.array([-1,0,1,2])
    w=np.array(weights)
    stencil=local._jacobian_stencil(lower,upper,mapping)
    B=local._incidence(lower,upper,4)[[1,2,3],:]
    expected=(B@local.diags(w,format="csc")@B.T).tocsc()
    expected.eliminate_zeros()
    actual=local._assemble_local_jacobian(stencil,w,3)
    np.testing.assert_array_equal(actual.toarray(),expected.toarray())
    assert actual.nnz==expected.nnz
    for a in stencil:
        with pytest.raises(ValueError):
            a.setflags(write=True)


@pytest.mark.parametrize("dimension",["2D","3D"])
def test_mixed_fields_and_negative_charge_slope(dimension,monkeypatch):
    from mrpc_sim.stage1_run.step_1_deposition.rate_loading import CHARGE_MODELS
    m=planar_model(dimension,2,active=True)
    name="rpc_test_negative_slope"
    monkeypatch.setitem(CHARGE_MODELS,name,
        lambda E,cfg:(2e-12-1e-18*E,np.full_like(E,-1e-18)))
    monkeypatch.setitem(m.cfg["rate_loading"],"deposited_charge_model",name)
    g=m.deposition_geometry
    v=np.full(m.N,1000.)
    v[g.upper_nodes.ravel()]+=np.resize([-200.,0.,200.],g.upper_nodes.size)
    v[m.fixed_idx]=m.fixed_V
    binding=local.LocalEQSOutputBinding(m)
    expected=compare(m,binding,v)
    action=binding.evaluate_action(v)
    assert_action_equal(action,expected)
    assert set(np.unique(action.field_sign))=={-1.,0.,1.}
    assert np.all(action.dcharge_dfield_C_m_V<0.)
    assert np.any(action.residual_jacobian_S.diagonal()<0.)
    m.apply_operations(hv_scale=1.,flux_scale=0.)
    inactive=binding.evaluate_action(v)
    np.testing.assert_array_equal(inactive.charge_C_per_event,action.charge_C_per_event)
    assert not np.any(inactive.current_A)
    assert inactive.residual_jacobian_S.nnz==0


@pytest.mark.parametrize("dimension",["2D","3D"])
def test_cached_support_rejects_mutated_native_mask(dimension):
    m=planar_model(dimension,2,active=True)
    binding=local.LocalEQSOutputBinding(m)
    v=m.initial_state()
    m.deposition_geometry.blocked_columns.flat[0]=not m.deposition_geometry.blocked_columns.flat[0]
    with pytest.raises(DepositionError,match="support changed"):
        binding.evaluate_action(v)


@pytest.mark.parametrize("dimension",["2D","3D"])
def test_invalid_closure_is_not_hidden_by_zero_flux(dimension,monkeypatch):
    from mrpc_sim.stage1_run.step_1_deposition.rate_loading import CHARGE_MODELS
    m=planar_model(dimension,2,active=True)
    m.apply_operations(hv_scale=1.,flux_scale=0.)
    binding=local.LocalEQSOutputBinding(m)
    name="rpc_test_invalid_local"
    monkeypatch.setitem(CHARGE_MODELS,name,
        lambda E,cfg:(np.full_like(E,np.nan),np.zeros_like(E)))
    monkeypatch.setitem(m.cfg["rate_loading"],"deposited_charge_model",name)
    with pytest.raises(ValueError,match="invalid charge"):
        binding.evaluate_action(m.initial_state(),with_jacobian=False)
