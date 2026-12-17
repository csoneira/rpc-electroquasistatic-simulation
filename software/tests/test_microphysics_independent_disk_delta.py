"""Analytic Dirac assembly on independent common-measure disk partitions."""
import numpy as np
import pytest

from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import DepositionError
from mrpc_sim.stage1_run.step_1_deposition.step_00_mandatory_input import MicrophysicsInputAdapter
from mrpc_sim.stage1_run.step_1_deposition.step_03_optional_deposition_profiles import (
    ZeroSpreadProfile, SeparableOffsetProfile, paired_charge_profiles,
)
from mrpc_sim.stage1_run.step_1_deposition.step_04_optional_physical_kernel_assembly import (
    planar_gap_support, assemble_planar_profiles,
)
from mrpc_sim.stage1_run.step_1_deposition.step_05_mandatory_physical_kernel import (
    DiskExcludedPatch, PlanarPatchLayout, project_physical_planar_kernel,
)
from test_microphysics_delta_disk_3d import model


@pytest.fixture
def geometry():
    domain=MicrophysicsInputAdapter(model(rule="fractional")).domain_geometry
    support=planar_gap_support(domain,domain.gas_gaps[0]["region_id"],fractional_disk=True)
    return domain,support


def layouts(geometry,*,matched=False,coarse=False):
    domain,s=geometry
    # Full actual gap. Split through disk centre, so each x strip contains
    # half the excluded circle and each crossed quadrant a quarter.
    x0,x1,y0,y1=s.footprint_xy_m
    cx,cy,r=s.disks_uvr_m[0]
    xparts=((x0,cx,y0,y1),(cx,x1,y0,y1))
    yparts=((x0,x1,y0,cy),(x0,x1,cy,y1))
    whole=(s.footprint_xy_m,)
    def patches(chart,bounds,prefix):
        return tuple(DiskExcludedPatch(f"{prefix}:{i}",chart,b,s.disks_uvr_m)
                     for i,b in enumerate(bounds))
    sb=whole if coarse else xparts
    lb=sb if matched else yparts
    ub=sb if matched else whole
    source=PlanarPatchLayout(domain.geometry_id,"source",patches(s.source_chart,sb,"s"))
    receiver=PlanarPatchLayout(domain.geometry_id,"receiver",
        patches(s.lower_chart,lb,"l")+patches(s.upper_chart,ub,"u"))
    return source,receiver


def assemble(geometry,source,receiver,charge,sides,*,allow=True,shape=None):
    domain,s=geometry
    xy=[[x0+.5*(x1-x0),y0+.5*(y1-y0)] for x0,x1,y0,y1 in
        (p.bounds_uv_m for p in source.patches)]
    profiles=paired_charge_profiles(lateral_xy_m=xy,gap_ids=(s.gap_id,),
        event_basis="incident_per_gap",charge_C_per_event=np.asarray(charge)[None,:],
        ion_shape=ZeroSpreadProfile() if shape is None else shape,
        electron_shape=ZeroSpreadProfile())
    return assemble_planar_profiles(domain=domain,gap_id=s.gap_id,profiles=profiles,
        source=source,receiver=receiver,receiver_sides=sides,provenance="analytic fixture",
        validity="disk delta",state_id="trial",fractional_disk=True,
        allow_nonmatching_disk=allow)


@pytest.mark.parametrize("reverse",[False,True])
def test_crossed_partition_mixed_polarity(geometry,reverse):
    source,receiver=layouts(geometry)
    q=np.array([2e-12,5e-12])
    sides={"positive_ion":("lower","upper"),"electron":("upper","lower")}
    if reverse:
        receiver=PlanarPatchLayout(receiver.geometry_id,"receiver",receiver.patches[::-1])
    a=assemble(geometry,source,receiver,q,sides)
    k=a.kernel
    ion=np.array([[q[0]/2,0],[q[0]/2,0],[0,q[1]]])
    electron=np.array([[0,-q[1]/2],[0,-q[1]/2],[-q[0],0]])
    if reverse:
        ion,electron=ion[::-1],electron[::-1]
    for name,expected in (("positive_ion",ion),("electron",electron)):
        density=k.component_matrix(name).toarray()
        np.testing.assert_allclose(receiver.area_m2[:,None]*density,expected,
            rtol=1e-12,atol=0.)
        np.testing.assert_allclose(k.column_charge_C(name),expected.sum(axis=0),rtol=1e-12)
        ledger=a.accounting[name]
        np.testing.assert_array_equal(ledger.escaped_C_per_event,[0.,0.])
        np.testing.assert_allclose(ledger.unassigned_C_per_event,0.,atol=1e-23)
    flux=np.array([1e6,4e6])
    current=receiver.area_m2*(k.K_sigma_C_m2_per_event@(source.area_m2*flux))
    np.testing.assert_allclose(current,(ion+electron)@(source.area_m2*flux),rtol=1e-12,atol=1e-24)
    assert abs(current.sum())<=1e-12*np.abs(current).sum()


def test_zero_charge_and_explicit_none(geometry):
    source,receiver=layouts(geometry)
    a=assemble(geometry,source,receiver,[0.,2e-12],
        {"positive_ion":("none","lower"),"electron":("none","upper")})
    assert a.kernel.K_sigma_C_m2_per_event[:,0].nnz==0
    np.testing.assert_allclose(a.kernel.column_charge_C("positive_ion"),[0.,2e-12],rtol=1e-12,atol=0.)


@pytest.mark.parametrize("problem",["missing_patch","missing_role","nonlocal","default"])
def test_independent_guards(geometry,problem):
    source,receiver=layouts(geometry)
    shape=None
    if problem=="missing_patch":
        receiver=PlanarPatchLayout(receiver.geometry_id,"receiver",receiver.patches[1:])
    elif problem=="missing_role":
        receiver=PlanarPatchLayout(receiver.geometry_id,"receiver",receiver.patches[:2])
    elif problem=="nonlocal":
        shape=SeparableOffsetProfile("gaussian",(.0001,.0001))
    match={"missing_patch":"cover","missing_role":"both receiving roles",
           "nonlocal":"zero spread","default":"ordered matched layouts"}[problem]
    with pytest.raises(DepositionError,match=match):
        assemble(geometry,source,receiver,[2e-12,5e-12],
            {"positive_ion":"lower","electron":"upper"},
            allow=problem!="default",shape=shape)


def test_refined_dirac_is_not_projected_coarse_kernel(geometry):
    coarse_s,coarse_r=layouts(geometry,matched=True,coarse=True)
    fine_s,fine_r=layouts(geometry,matched=True)
    sides={"positive_ion":"lower","electron":"upper"}
    q=2e-12
    coarse=assemble(geometry,coarse_s,coarse_r,[q],sides,allow=False).kernel
    exact=assemble(geometry,fine_s,fine_r,[q,q],sides).kernel
    projected=project_physical_planar_kernel(coarse,source=fine_s,receiver=fine_r,
        allow_nonmatching_disk=True)
    expected=np.diag(q/fine_s.area_m2)
    np.testing.assert_allclose(exact.component_matrix("positive_ion").toarray()[:2],expected,
        rtol=1e-12,atol=0.)
    assert projected.component_matrix("positive_ion").toarray()[0,1]>0.
    assert exact.component_matrix("positive_ion").toarray()[0,1]==0.
    np.testing.assert_allclose(projected.column_charge_C("positive_ion"),[q,q],rtol=1e-12)
