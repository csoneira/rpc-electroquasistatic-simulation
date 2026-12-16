"""Independent physical meshes bound to actual 3D EQS, not a solver advance."""
from dataclasses import replace
import numpy as np
import pytest
from scipy.sparse import diags, vstack

from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import DepositionError
from mrpc_sim.stage1_run.step_1_deposition.step_05_mandatory_planar_eqs_output import PlanarEQSOutputBinding
from mrpc_sim.stage1_run.step_1_deposition.step_05_mandatory_physical_kernel import (
    PhysicalPlanarKernel, PlanarPatchLayout,
)
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitVoltageState, SplitEQSSolver
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import build_model
from test_microphysics_planar_assembly import layouts
from test_planar_eqs_verification import planar_model, planar_spec


def evaluate(binding,v,provider):
    return binding.evaluate(v,time_s=.001,state_id="trial",state_kind="trial",provider=provider)


def make_kernel(inp,*,state="trial",basis="incident_per_gap",problem=None):
    domain=inp.domain_geometry
    x0,x1,y0,y1=domain.gas_gaps[0]["bounds_xyz_m"][:4]
    xc=x0+.37*(x1-x0)
    yc=y0+.62*(y1-y0)
    b=(x0,x1,y0,y1)
    left,right=(x0,xc,y0,y1),(xc,x1,y0,y1)
    low,high=(x0,x1,y0,yc),(x0,x1,yc,y1)
    src,rec=layouts(domain,[left,right],[low,high],[b])
    ion=np.array([[1.,2.],[3.,5.],[0.,0.]])*1e-8
    electron=np.array([[0.,0.],[0.,0.],[-4.,-7.]])*1e-8
    if problem=="missing_receiver":
        rec=PlanarPatchLayout(rec.geometry_id,"receiver",rec.patches[:2])
        ion,electron=ion[:2],electron[:2]
    elif problem=="missing_source":
        src=PlanarPatchLayout(src.geometry_id,"source",src.patches[:1])
        ion,electron=ion[:,:1],electron[:,:1]
    elif problem=="wrong_chart":
        patches=tuple(replace(p,chart=replace(p.chart,origin_m=(
            p.chart.origin_m[0],p.chart.origin_m[1],p.chart.origin_m[2]+1e-3)))
            for p in rec.patches)
        rec=PlanarPatchLayout(rec.geometry_id,"receiver",patches)
    return PhysicalPlanarKernel(ion+electron,source=src,receiver=rec,
        event_basis=basis,provenance="synthetic external provider",
        validity="single planar state",state_id=state,
        components={"positive_ion":ion,"electron":electron})


def test_independent_provider_mesh_and_native_nodal_current():
    m=planar_model("3D",2,active=True)
    m.apply_operations(hv_scale=.5,flux_scale=.25)
    binding=PlanarEQSOutputBinding(m)
    v=m.initial_state()
    out=evaluate(binding,v,make_kernel)
    k=out.kernel
    phi=m.flux_Hz_cm2*1e4
    np.testing.assert_allclose(out.input_event_rate_Hz,k.source.area_m2*phi,rtol=1e-13)
    # Independent rectangle overlap integral on each native receiver.
    density=k.K_sigma_C_m2_per_event@out.input_event_rate_Hz
    expected=[]
    for target in out.receiver.patches:
        a,b,c,d=target.bounds_uv_m
        result=0.
        for val,p in zip(density,k.receiver.patches):
            if p.chart!=target.chart:
                continue
            e,f,g,h=p.bounds_uv_m
            result+=val*max(0.,min(b,f)-max(a,e))*max(0.,min(d,h)-max(c,g))
        expected.append(result)
    np.testing.assert_allclose(out.receiver_current_A,expected,rtol=1e-13,atol=1e-24)
    full=np.zeros(m.N)
    np.add.at(full,out.receiver_nodes,expected)
    np.testing.assert_allclose(out.current_A,full,rtol=1e-13,atol=1e-24)
    np.testing.assert_allclose(out.total.received_C_per_event,
        k.receiver.area_m2@k.K_sigma_C_m2_per_event,rtol=1e-13)
    np.testing.assert_allclose(sum(c.current_A for c in out.components.values()),
                               out.current_A,rtol=1e-13,atol=1e-24)
    for arr in (out.current_A,out.receiver_nodes,out.input_event_rate_Hz):
        with pytest.raises(ValueError):
            arr.setflags(write=True)
    np.testing.assert_array_equal(out.input.state.potential.reference_V.ravel(),v)


@pytest.mark.parametrize("split",[False,True])
def test_matched_finite_cell_kernel_agrees_with_native_current(split):
    m=planar_model("3D",2,active=True)
    binding=PlanarEQSOutputBinding(m)
    v=m.initial_state()
    if split:
        ref=np.full(m.N,1000.)
        ref[m.fixed_idx]=m.fixed_V
        corr=np.zeros(m.N)
        corr[m.deposition_geometry.upper_nodes.ravel()]=1e-14
        assert not np.any(corr[m.fixed_idx])
        v=SplitVoltageState(ref,corr)
        np.testing.assert_array_equal(v.rounded_potential_V(),ref)
    def provider(inp):
        e=np.asarray(inp.gap_voltage_drop_V/m.gap,dtype=float).ravel()
        q=np.sign(e)*np.minimum(np.abs(e),6e6)*30e-12/6e6
        assert np.any(q)
        d=diags(q/binding.source.area_m2,format="csc")
        return PhysicalPlanarKernel(vstack([d,-d],format="csc"),
            source=binding.source,receiver=binding.receiver,event_basis="incident_per_gap",
            provenance="matched finite-cell reference",validity="current state",
            state_id=inp.state.state_id)
    out=evaluate(binding,v,provider)
    fields=SplitEQSSolver(m).fields(v) if split else m.gap_effective_fields(v)
    native=m.deposition_from_gap_fields(fields)
    np.testing.assert_allclose(out.current_A,native.current_A,rtol=1e-12,atol=1e-30)
    assert np.any(out.current_A)
    assert out.input.state.potential.is_split==split


@pytest.mark.parametrize("problem",["missing_source","missing_receiver","wrong_chart",
                                    "wrong_state","wrong_basis","not_kernel"])
def test_provider_contract_rejection(problem):
    m=planar_model("3D",1,active=True)
    b=PlanarEQSOutputBinding(m)
    def provider(inp):
        if problem=="not_kernel":
            return None
        return make_kernel(inp,state="stale" if problem=="wrong_state" else "trial",
            basis="incident_primary" if problem=="wrong_basis" else "incident_per_gap",
            problem=problem)
    with pytest.raises(DepositionError):
        evaluate(b,m.initial_state(),provider)


def test_native_mapping_and_operation_mutation_rejected():
    m=planar_model("3D",1,active=True)
    b=PlanarEQSOutputBinding(m)
    v=m.initial_state()
    def provider(inp):
        m.apply_operations(hv_scale=1.,flux_scale=.5)
        return make_kernel(inp)
    with pytest.raises(DepositionError,match="changed during"):
        evaluate(b,v,provider)
    m.deposition_geometry.blocked_columns.flat[0]=True
    with pytest.raises(DepositionError,match="support changed"):
        evaluate(b,v,make_kernel)


def test_zero_flux_retains_kernel_but_zero_current():
    m=planar_model("3D",1,active=True)
    m.apply_operations(hv_scale=1.,flux_scale=0.)
    out=evaluate(PlanarEQSOutputBinding(m),m.initial_state(),make_kernel)
    assert out.kernel.K_sigma_C_m2_per_event.nnz>0
    assert not np.any(out.current_A)
    assert not np.any(out.input_event_rate_Hz)


def test_reject_2d_and_multiple_gaps():
    with pytest.raises(DepositionError,match="single-gap native 3D"):
        PlanarEQSOutputBinding(planar_model("2D",1))
    spec=planar_spec("3D",1)
    from test_planar_eqs_verification import RHO_OHM_CM
    spec.cfg["geometry"].update(n_gaps=2,stagger_offsets_mm=[0.,0.])
    spec.cfg["world"]["z_max_mm"]=8.
    spec.cfg["electrical"]["plate_resistivity_ohm_cm"]=[RHO_OHM_CM]*3
    with pytest.raises(DepositionError,match="single-gap native 3D"):
        PlanarEQSOutputBinding(build_model(spec))
