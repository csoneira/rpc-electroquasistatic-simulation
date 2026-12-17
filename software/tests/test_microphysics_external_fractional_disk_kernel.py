"""Finite-cell external K on independent fractional disk partitions."""
from dataclasses import replace
import numpy as np
import pytest

from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import DepositionError
from mrpc_sim.stage1_run.step_1_deposition.step_05_mandatory_planar_eqs_output import PlanarEQSOutputBinding
from mrpc_sim.stage1_run.step_1_deposition.step_05_mandatory_physical_kernel import (
    DiskExcludedPatch, PlanarPatchLayout, PhysicalPlanarKernel,
)
from mrpc_sim.stage1_run.step_1_deposition.step_04_optional_physical_kernel_assembly import planar_gap_support
from test_microphysics_delta_disk_3d import model
from test_microphysics_planar_eqs_output import evaluate


def binding(m):
    return PlanarEQSOutputBinding(m,fractional_disk=True,external_fractional_disk_kernel=True)


def kernel(inp,problem=None):
    domain=inp.domain_geometry
    s=planar_gap_support(domain,domain.gas_gaps[0]["region_id"],fractional_disk=True)
    x0,x1,y0,y1=s.footprint_xy_m
    cx,cy,r=s.disks_uvr_m[0]
    def patches(chart,bounds,prefix):
        return tuple(DiskExcludedPatch(f"{prefix}:{i}",chart,b,s.disks_uvr_m)
                     for i,b in enumerate(bounds))
    src=patches(s.source_chart,((x0,cx,y0,y1),(cx,x1,y0,y1)),"s")
    rec=patches(s.lower_chart,((x0,x1,y0,cy),(x0,x1,cy,y1)),"l")+patches(
        s.upper_chart,(s.footprint_xy_m,),"u")
    # Two equal-area lower halves, one whole upper. Synthetic finite
    # cell-pair constant densities with balanced signed species columns.
    ion=np.array([[1.,2.],[3.,5.],[0.,0.]])*1e-8
    electron=np.array([[0.,0.],[0.,0.],[-2.,-3.5]])*1e-8
    if problem=="missing_source":
        src=src[:1]
        ion,electron=ion[:,:1],electron[:,:1]
    elif problem=="missing_receiver":
        rec=rec[:2]
        ion,electron=ion[:2],electron[:2]
    elif problem=="wrong_disks":
        src=tuple(replace(p,disks_uvr_m=((cx,cy,r/2.),)) for p in src)
    elif problem=="wrong_chart":
        rec=tuple(replace(p,chart=replace(p.chart,origin_m=(
            p.chart.origin_m[0],p.chart.origin_m[1],p.chart.origin_m[2]+.001))) for p in rec)
    elif problem=="outside":
        src=(replace(src[0],bounds_uv_m=(x0-.001,cx,y0,y1)),src[1])
    return PhysicalPlanarKernel(ion+electron,
        source=PlanarPatchLayout(s.geometry_id,"source",src),
        receiver=PlanarPatchLayout(s.geometry_id,"receiver",rec),
        event_basis="incident_primary" if problem=="wrong_basis" else "incident_per_gap",
        provenance="synthetic external finite-cell density",validity="one declared state",
        state_id="stale" if problem=="wrong_state" else inp.state.state_id,
        components={"positive_ion":ion,"electron":electron})


@pytest.mark.parametrize("flux_scale",[0.,.5])
def test_external_fractional_disk_nodal_integral(flux_scale):
    m=model(rule="fractional")
    m.apply_operations(hv_scale=.5,flux_scale=flux_scale)
    b=binding(m)
    out=evaluate(b,m.initial_state(),kernel)
    k=out.kernel
    assert len(k.source.patches)==2 and len(k.receiver.patches)==3
    assert len(out.source.patches)>2 and len(out.receiver.patches)>3
    phi=m.flux_Hz_cm2*1e4
    x0,x1,y0,y1=b._support.footprint_xy_m
    cx,cy,r=b._support.disks_uvr_m[0]
    As=np.array([(cx-x0)*(y1-y0)-np.pi*r*r/2,
                 (x1-cx)*(y1-y0)-np.pi*r*r/2])
    np.testing.assert_allclose(out.input_event_rate_Hz,As*phi,rtol=1e-12,atol=0.)
    # Independent analytical receiving integral: the disk is symmetric
    # about y=0. A native patch crossing this line is bisected exactly
    # (the native mesh is symmetric). No overlap helper in the reference.
    for name in k.component_ids:
        density=k.component_matrix(name)@(As*phi)
        expected=[]
        for p in out.receiver.patches:
            if p.chart==b._support.upper_chart:
                expected.append(p.area_m2*density[2])
            else:
                lo,hi=p.bounds_uv_m[2:]
                if hi<=cy:
                    fraction=1.
                elif lo>=cy:
                    fraction=0.
                else:
                    assert abs((lo+hi)/2-cy)<1e-15
                    fraction=.5
                expected.append(p.area_m2*(fraction*density[0]+(1-fraction)*density[1]))
        c=out.components[name]
        np.testing.assert_allclose(c.receiver_current_A,expected,rtol=1e-12,atol=1e-24)
        nodal=np.zeros(m.N)
        np.add.at(nodal,out.receiver_nodes,expected)
        np.testing.assert_allclose(c.current_A,nodal,rtol=1e-12,atol=1e-24)
        np.testing.assert_allclose(c.received_C_per_event,k.column_charge_C(name),rtol=1e-12,atol=0.)
    np.testing.assert_allclose(out.current_A,sum(c.current_A for c in out.components.values()),
        rtol=1e-12,atol=1e-24)
    assert abs(out.current_A.sum())<=1e-12*np.abs(out.current_A).sum()
    assert k.K_sigma_C_m2_per_event.nnz>0
    assert bool(np.any(out.current_A))==bool(flux_scale)


@pytest.mark.parametrize("problem",["missing_source","missing_receiver","wrong_disks",
                                    "wrong_chart","outside","wrong_basis","wrong_state"])
def test_external_disk_contract_guards(problem):
    m=model(rule="fractional")
    b=binding(m)
    match={"missing_source":"cover","missing_receiver":"surface identities",
           "wrong_disks":"resolved disk support","wrong_chart":"canonical surface chart",
           "outside":"outside gap bounds","wrong_basis":"event basis",
           "wrong_state":"state identity"}[problem]
    with pytest.raises(DepositionError,match=match):
        evaluate(b,m.initial_state(),lambda inp:kernel(inp,problem))


def test_existing_matched_default_remains_strict():
    m=model(rule="fractional")
    b=PlanarEQSOutputBinding(m,fractional_disk=True)
    with pytest.raises(DepositionError,match="matched native layouts"):
        evaluate(b,m.initial_state(),kernel)


def test_external_opt_in_scope():
    with pytest.raises(DepositionError,match="single-gap native fractional disk support"):
        binding(model(2,rule="fractional"))


def test_external_provider_operation_mutation_rejected():
    m=model(rule="fractional")
    b=binding(m)
    def provider(inp):
        m.apply_operations(hv_scale=1.,flux_scale=.5)
        return kernel(inp)
    with pytest.raises(DepositionError,match="changed during"):
        evaluate(b,m.initial_state(),provider)
