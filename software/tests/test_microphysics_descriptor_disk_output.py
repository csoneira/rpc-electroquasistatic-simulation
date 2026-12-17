"""Retained Dirac profiles reassembled on native disk-excluded EQS receivers."""
from dataclasses import replace
import numpy as np
import pytest

from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import DepositionError
from mrpc_sim.stage1_run.step_1_deposition.step_05_mandatory_planar_eqs_output import PlanarEQSOutputBinding
from mrpc_sim.stage1_run.step_1_deposition.step_05_mandatory_physical_kernel import PlanarPatchLayout
from mrpc_sim.stage1_run.step_1_deposition.step_03_optional_deposition_profiles import (
    SeparableOffsetProfile, SourceProfileComponent, SourceDepositionProfiles,
)
from mrpc_sim.stage1_run.step_1_deposition.step_04_optional_physical_kernel_assembly import planar_gap_support
from test_microphysics_delta_disk_3d import model
from test_microphysics_independent_disk_delta import layouts,assemble


def binding(m):
    return PlanarEQSOutputBinding(m,fractional_disk=True,external_fractional_disk_kernel=True)


def provider(inp,charge=(2e-12,5e-12),mixed=True):
    domain=inp.domain_geometry
    support=planar_gap_support(domain,domain.gas_gaps[0]["region_id"],fractional_disk=True)
    geometry=domain,support
    s,r=layouts(geometry)
    sides={"positive_ion":("lower","upper"),"electron":("upper","lower")} if mixed else {
        "positive_ion":"lower","electron":"upper"}
    return assemble(geometry,s,r,charge,sides)


def evaluate(b,v,fn=provider,state="trial"):
    return b.evaluate_disk_delta_profiles(v,time_s=.001,state_id=state,
        state_kind="trial",provider=fn)


@pytest.mark.parametrize("flux_scale",[0.,.5])
def test_descriptor_mixed_polarity_native_current(flux_scale):
    m=model(rule="fractional")
    m.apply_operations(hv_scale=.5,flux_scale=flux_scale)
    b=binding(m)
    out=evaluate(b,m.initial_state())
    assert out.kernel.receiver is b.receiver
    assert len(out.kernel.source.patches)==2
    phi=m.flux_Hz_cm2*1e4
    np.testing.assert_allclose(out.input_event_rate_Hz,out.kernel.source.area_m2*phi,rtol=1e-12,atol=0.)
    cx=b._support.disks_uvr_m[0][0]
    for name in out.components:
        expected=[]
        for p in out.receiver.patches:
            lo,hi=p.bounds_uv_m[:2]
            if hi<=cx:
                left=1.
            elif lo>=cx:
                left=0.
            else:
                assert abs((lo+hi)/2-cx)<1e-15
                left=.5
            lower=p.chart==b._support.lower_chart
            if name=="positive_ion":
                density=2e-12*left if lower else 5e-12*(1-left)
            else:
                density=-5e-12*(1-left) if lower else -2e-12*left
            expected.append(phi*p.area_m2*density)
        c=out.components[name]
        np.testing.assert_allclose(c.receiver_current_A,expected,rtol=1e-12,atol=1e-24)
        nodal=np.zeros(m.N)
        np.add.at(nodal,out.receiver_nodes,expected)
        np.testing.assert_allclose(c.current_A,nodal,rtol=1e-12,atol=1e-24)
    np.testing.assert_allclose(out.current_A,sum(c.current_A for c in out.components.values()),
        rtol=1e-12,atol=1e-24)
    assert abs(out.current_A.sum())<=1e-12*np.abs(out.current_A).sum()


def test_coarse_numeric_projection_smears_but_descriptor_does_not():
    m=model(rule="fractional")
    b=binding(m)
    v=m.initial_state()
    def left_only(inp):
        return provider(inp,charge=(2e-12,0.),mixed=False)
    exact=evaluate(b,v,left_only)
    coarse=b.evaluate(v,time_s=.001,state_id="trial",state_kind="trial",
        provider=lambda inp:left_only(inp).kernel)
    cx=b._support.disks_uvr_m[0][0]
    right=np.array([p.bounds_uv_m[0]>=cx for p in b.receiver.patches])
    assert np.any(right)
    assert not np.any(exact.receiver_current_A[right])
    assert np.any(coarse.receiver_current_A[right])
    for name in exact.components:
        np.testing.assert_allclose(exact.components[name].current_A.sum(),
            coarse.components[name].current_A.sum(),rtol=1e-12,atol=0.)


@pytest.mark.parametrize("problem",["not_assembly","wrong_state","nonlocal","missing_coverage"])
def test_descriptor_guards(problem):
    m=model(rule="fractional")
    b=binding(m)
    def invalid(inp):
        a=provider(inp)
        if problem=="not_assembly":
            return a.kernel
        if problem=="nonlocal":
            profiles=a.profiles
            components=tuple(SourceProfileComponent(c.component_id,c.charge_C_per_event,
                SeparableOffsetProfile("gaussian",(.0001,.0001))) for c in profiles.components)
            return replace(a,profiles=SourceDepositionProfiles(profiles.lateral_xy_m,
                profiles.gap_ids,profiles.event_basis,components))
        if problem=="missing_coverage":
            domain=inp.domain_geometry
            support=planar_gap_support(domain,domain.gas_gaps[0]["region_id"],fractional_disk=True)
            s,r=layouts((domain,support),matched=True)
            s=PlanarPatchLayout(s.geometry_id,"source",s.patches[:1])
            r=PlanarPatchLayout(r.geometry_id,"receiver",(r.patches[0],r.patches[2]))
            return assemble((domain,support),s,r,[2e-12],
                {"positive_ion":"lower","electron":"upper"},allow=False)
        return a
    match={"not_assembly":"retained profile assembly","wrong_state":"state identity",
           "nonlocal":"zero spread","missing_coverage":"cover"}[problem]
    with pytest.raises(DepositionError,match=match):
        evaluate(b,m.initial_state(),invalid,state="other" if problem=="wrong_state" else "trial")


def test_descriptor_opt_in_required():
    m=model(rule="fractional")
    b=PlanarEQSOutputBinding(m,fractional_disk=True)
    with pytest.raises(DepositionError,match="external fractional disk opt-in"):
        evaluate(b,m.initial_state())


def test_descriptor_provider_mutation_rejected():
    m=model(rule="fractional")
    b=binding(m)
    def mutate(inp):
        m.apply_operations(hv_scale=1.,flux_scale=.5)
        return provider(inp)
    with pytest.raises(DepositionError,match="changed during"):
        evaluate(b,m.initial_state(),mutate)
