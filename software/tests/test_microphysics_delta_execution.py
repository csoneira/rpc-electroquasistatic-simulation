"""Independent full/structured/direct delta current and Jacobian reference."""
import numpy as np
import pytest

from mrpc_sim.stage1_run.step_1_deposition import delta_execution as delta
from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import DepositionError
from mrpc_sim.stage1_run.step_1_deposition.rate_loading import CHARGE_MODELS
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitVoltageState
from test_planar_eqs_verification import planar_model


def evaluate(binding,v,mode,*,jac=True):
    return binding.evaluate(v,mode=mode,time_s=.001,state_id="trial",
                            state_kind="trial",with_jacobian=jac)


def compare(binding,v):
    full,structured,direct = (evaluate(binding,v,mode) for mode in delta.MODES)
    for result in (full,structured):
        for name in ("field_sign","charge_C_per_event","dcharge_dfield_C_m_V",
                     "source_event_rate_Hz","current_A"):
            np.testing.assert_allclose(getattr(result.action,name),getattr(direct.action,name),
                                       rtol=1e-12,atol=0.)
        np.testing.assert_allclose(result.residual_jacobian_S.toarray(),
            direct.residual_jacobian_S.toarray(),rtol=1e-12,atol=1e-30)
        assert result.physical_output is not None
    assert full.profile_assembly is not None and full.field is not None
    assert structured.profile_assembly is None and structured.field is None
    assert direct.physical_output is None
    for name in ("positive_ion","electron"):
        a,b = (x.physical_output.kernel.component_matrix(name).toarray()
               for x in (full,structured))
        np.testing.assert_allclose(a,b,rtol=1e-12,atol=0.)
    return full,structured,direct


@pytest.mark.parametrize("flux",[0.,.25,1.])
@pytest.mark.parametrize("gap_cells",[1,2])
@pytest.mark.parametrize("dimension",["2D","3D"])
def test_three_delta_paths_mixed_fields(flux,gap_cells,dimension):
    m=planar_model(dimension,gap_cells,active=True)
    m.apply_operations(hv_scale=.5,flux_scale=flux)
    v=np.full(m.N,1000.)
    g=m.deposition_geometry
    v[g.upper_nodes.ravel()]+=np.resize([-200.,0.,200.],g.upper_nodes.size)
    v[m.fixed_idx]=m.fixed_V
    b=delta.DeltaExecution(m)
    full,_,direct=compare(b,v)
    assert set(np.unique(full.action.field_sign))=={-1.,0.,1.}
    assert bool(np.any(direct.current_A))==bool(flux)


@pytest.mark.parametrize("kind",["negative_slope","discontinuous_zero"])
def test_three_delta_paths_selected_derivative(kind,monkeypatch):
    m=planar_model("3D",1,active=True)
    name="rpc196_test_closure"
    if kind=="negative_slope":
        # Positive q with negative slope on the selected finite nonzero fields.
        fn=lambda E,cfg:(2e-12-1e-18*E,np.full_like(E,-1e-18))
    else:
        fn=lambda E,cfg:(1e-12+5e-18*E,np.full_like(E,5e-18))
    monkeypatch.setitem(CHARGE_MODELS,name,fn)
    monkeypatch.setitem(m.cfg["rate_loading"],"deposited_charge_model",name)
    v=np.full(m.N,1000.)
    v[m.deposition_geometry.upper_nodes.ravel()]+=np.resize([-200.,0.,200.],
        m.deposition_geometry.upper_nodes.size)
    v[m.fixed_idx]=m.fixed_V
    full,_,_=compare(delta.DeltaExecution(m),v)
    if kind=="negative_slope":
        assert np.any(full.residual_jacobian_S.diagonal()<0.)
    else:
        assert np.any(full.residual_jacobian_S.diagonal()>0.)
    # Isolated matched planar pairs: zero-field discontinuity selects zero slope.
    zero=m.deposition_geometry.upper_nodes.ravel()[full.action.field_sign.ravel()==0]
    free=m._global_to_free[zero]
    assert np.all(full.residual_jacobian_S.diagonal()[free]==0.)


@pytest.mark.parametrize("dimension",["2D","3D"])
def test_three_delta_paths_split_subulp(dimension):
    m=planar_model(dimension,2,active=True)
    ref=np.full(m.N,1000.)
    ref[m.fixed_idx]=m.fixed_V
    corr=np.zeros(m.N)
    corr[m.deposition_geometry.upper_nodes.ravel()]=1e-14
    assert not np.any(corr[m.fixed_idx])
    v=SplitVoltageState(ref,corr)
    np.testing.assert_array_equal(v.rounded_potential_V(),ref)
    b=delta.DeltaExecution(m)
    full,_,_=compare(b,v)
    assert np.any(full.current_A)
    assert not np.any(evaluate(b,ref,"full").current_A)


def test_full_reference_is_independent_and_bypasses_are_real(monkeypatch):
    m=planar_model("3D",1,active=True)
    b=delta.DeltaExecution(m)
    v=m.initial_state()
    def forbidden(*args,**kwargs):
        raise AssertionError("incorrect execution route")
    with monkeypatch.context() as patch:
        patch.setattr(b._direct,"evaluate_action",forbidden)
        full=evaluate(b,v,"full",jac=False)
        assert full.residual_jacobian_S is None
        assert full.profile_assembly is not None
        for name in ("evaluate_gap_electric_field","evaluate_source_activity",
                     "evaluate_charge_response","paired_charge_profiles","assemble_planar_profiles"):
            patch.setattr(delta,name,forbidden)
        structured=evaluate(b,v,"delta_structured",jac=False)
        assert structured.residual_jacobian_S is None
    with monkeypatch.context() as patch:
        patch.setattr(b._planar,"evaluate",forbidden)
        direct=evaluate(b,v,"delta_direct",jac=False)
        assert direct.residual_jacobian_S is None
    np.testing.assert_allclose(full.current_A,direct.current_A,rtol=1e-12,atol=0.)
    np.testing.assert_allclose(structured.current_A,direct.current_A,rtol=1e-12,atol=0.)


def test_full_delta_jacobian_independent_finite_difference():
    m=planar_model("3D",1,active=True)
    b=delta.DeltaExecution(m)
    v=m.initial_state()
    result=evaluate(b,v,"full")
    direction=np.sin(np.arange(len(m.free_idx)))
    h=1e-3
    plus,minus=v.copy(),v.copy()
    plus[m.free_idx]+=h*direction
    minus[m.free_idx]-=h*direction
    ip=evaluate(b,plus,"full",jac=False).current_A[m.free_idx]
    im=evaluate(b,minus,"full",jac=False).current_A[m.free_idx]
    np.testing.assert_allclose(-(ip-im)/(2*h),result.residual_jacobian_S@direction,
                               rtol=1e-6,atol=1e-18)


def test_delta_mode_validation_and_stale_operation():
    m=planar_model("3D",1,active=True)
    b=delta.DeltaExecution(m)
    v=m.initial_state()
    with pytest.raises(DepositionError,match="unknown delta"):
        evaluate(b,v,"unknown")
    m.apply_operations(hv_scale=.5,flux_scale=.25)
    for mode in delta.MODES:
        with pytest.raises(DepositionError,match="prescribed operation"):
            evaluate(b,v,mode)
    m.cfg["deposition"]={"backend":"local_gap_column_qE_gaussian_species_spread"}
    for mode in delta.MODES:
        with pytest.raises(DepositionError,match="zero-spread"):
            evaluate(b,m.initial_state(),mode)


def test_lazy_structured_avoids_general_overlap_and_matrix_materialization(monkeypatch):
    from mrpc_sim.stage1_run.step_1_deposition import step_05_mandatory_planar_eqs_output as a
    from mrpc_sim.stage1_run.step_1_deposition.step_05_mandatory_matched_delta import MatchedDeltaKernel
    m=planar_model("3D",1,active=True)
    b=delta.DeltaExecution(m)
    v=m.initial_state()
    reference=evaluate(b,v,"full")
    def forbidden(*args,**kwargs):
        raise AssertionError("structured path materialized a matrix or overlap")
    with monkeypatch.context() as patch:
        patch.setattr(a,"planar_surface_overlap",forbidden)
        patch.setattr(a,"receiver_current_from_input_rates_A",forbidden)
        patch.setattr(MatchedDeltaKernel,"_matrix",forbidden)
        patch.setattr(b._direct,"evaluate_action",forbidden)
        out=evaluate(b,v,"delta_structured")
        assert isinstance(out.physical_output.kernel,MatchedDeltaKernel)
        np.testing.assert_allclose(out.current_A,reference.current_A,rtol=1e-12,atol=0.)
    # Diagnostic materialization is available afterwards, independent of buffers.
    k=out.physical_output.kernel
    matrix=k.K_sigma_C_m2_per_event
    assert matrix.nnz>0
    matrix.data[:]=0.
    assert np.any(k.K_sigma_C_m2_per_event.data)
    for arr in (k.charge_C_per_event,k.field_sign,k._area_m2,k._density):
        with pytest.raises(ValueError):
            arr.setflags(write=True)


@pytest.mark.parametrize("flux",[0.,.25])
def test_lazy_structured_preserves_all_physical_accounting(flux):
    m=planar_model("3D",2,active=True)
    m.apply_operations(hv_scale=.5,flux_scale=flux)
    v=np.full(m.N,1000.)
    g=m.deposition_geometry
    v[g.upper_nodes.ravel()]+=np.resize([-200.,0.,200.],g.upper_nodes.size)
    v[m.fixed_idx]=m.fixed_V
    b=delta.DeltaExecution(m)
    a,c=(evaluate(b,v,mode).physical_output for mode in ("full","delta_structured"))
    np.testing.assert_allclose(c.input_event_rate_Hz,a.input_event_rate_Hz,rtol=1e-12,atol=0.)
    for ref,actual in [(a.total,c.total)]+[(a.components[n],c.components[n])
                                         for n in a.components]:
        for name in ("received_C_per_event","source_received_current_A",
                     "receiver_current_A","current_A"):
            np.testing.assert_allclose(getattr(actual,name),getattr(ref,name),
                                       rtol=1e-12,atol=1e-30)
    for component in (None,"positive_ion","electron"):
        np.testing.assert_allclose(c.kernel.column_charge_C(component),
                                    a.kernel.column_charge_C(component),rtol=1e-12,atol=1e-30)


@pytest.mark.parametrize("problem",["foreign_support","stale_state","wrong_area"])
def test_lazy_structured_rejects_unbound_kernel(problem):
    from dataclasses import replace
    m=planar_model("3D",1,active=True)
    b=delta.DeltaExecution(m)._planar
    foreign=delta.DeltaExecution(m)._planar
    v=m.initial_state()
    def provider(inp):
        owner=foreign if problem=="foreign_support" else b
        n=len(owner.source.patches)
        k=owner.matched_delta_kernel(charge_C_per_event=np.full(n,1e-12),
            field_sign=np.ones(n),state_id="stale" if problem=="stale_state" else inp.state.state_id)
        return replace(k,_area_m2=2*k._area_m2) if problem=="wrong_area" else k
    with pytest.raises(DepositionError,match="state identity|certified support"):
        b.evaluate_matched_delta(v,time_s=.001,state_id="trial",state_kind="trial",provider=provider)


def test_lazy_structured_rejects_provider_operation_mutation():
    m=planar_model("3D",1,active=True)
    b=delta.DeltaExecution(m)._planar
    v=m.initial_state()
    def provider(inp):
        n=len(b.source.patches)
        m.apply_operations(hv_scale=1.,flux_scale=.5)
        return b.matched_delta_kernel(charge_C_per_event=np.full(n,1e-12),
                                      field_sign=np.ones(n),state_id=inp.state.state_id)
    with pytest.raises(DepositionError,match="changed during"):
        b.evaluate_matched_delta(v,time_s=.001,state_id="trial",state_kind="trial",provider=provider)


@pytest.mark.parametrize("flux",[.25,1.])
def test_represented_strip_nonuniform_native_flux(flux):
    m=planar_model("2D",2,active=True)
    m.cfg["irradiation"]={"profile":"gaussian","normalization":"mean",
                         "parameters":{"center_mm":2.,"sigma_mm":1.}}
    m.apply_operations(hv_scale=.5,flux_scale=flux)
    v=m.initial_state()
    binding=delta.DeltaExecution(m)
    full,structured,direct=compare(binding,v)
    out=full.physical_output
    assert out.input.domain_geometry.represented_depth_m==m.depth
    assert np.ptp(m.local_flux_Hz_cm2)>0.
    slots=binding._slots
    expected=m.deposition_geometry.patch_area_m2.ravel()[slots]*m.local_flux_Hz_cm2[slots]*1e4
    np.testing.assert_allclose(out.input_event_rate_Hz,expected,rtol=1e-12,atol=0.)
    np.testing.assert_allclose(out.source.area_m2,
                               m.deposition_geometry.patch_area_m2.ravel()[slots],rtol=1e-12)
    assert all(p.chart.surface_id.endswith(":represented-strip") for p in out.source.patches)
    np.testing.assert_allclose(direct.current_A,m.deposition_result(v).current_A,
                               rtol=1e-12,atol=1e-24)
    assert structured.physical_output.input.domain_geometry.geometry_id==out.input.domain_geometry.geometry_id


def test_represented_strip_rejects_nonlocal_profile_even_at_zero_charge():
    from dataclasses import replace
    from mrpc_sim.stage1_run.step_1_deposition.step_03_optional_deposition_profiles import (
        TabulatedOffsetProfile,
    )
    m=planar_model("2D",1,active=True)
    b=delta.DeltaExecution(m)
    v=np.full(m.N,1000.)
    v[m.fixed_idx]=m.fixed_V
    out=evaluate(b,v,"full")
    assembly=out.profile_assembly
    profiles=assembly.profiles
    # Deliberately use a valid non-delta descriptor, even where q=0.
    shape=TabulatedOffsetProfile(np.array([-1e-3,1e-3]),np.array([-1e-3,1e-3]),
                                 np.ones((1,1)))
    profiles=replace(profiles,components=tuple(replace(c,shapes=shape)
                                               for c in profiles.components))
    with pytest.raises(DepositionError,match="exact zero spread"):
        delta.assemble_planar_profiles(domain=out.physical_output.input.domain_geometry,
            gap_id=profiles.gap_ids[0],profiles=profiles,source=b._planar.source,
            receiver=b._planar.receiver,receiver_sides=assembly.receiver_sides,
            provenance="rejection",validity="test",state_id="trial",represented_strip=True)
