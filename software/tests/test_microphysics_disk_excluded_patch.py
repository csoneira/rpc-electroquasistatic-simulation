"""Active measure and exact matched transfer for disk-excluded patches."""
import numpy as np
import pytest

from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import DepositionError
from mrpc_sim.stage1_run.step_1_deposition.step_05_mandatory_physical_kernel import (
    DiskExcludedPatch, RectangularPatch, PlanarPatchLayout, PhysicalPlanarKernel,
    planar_surface_overlap,
)
from mrpc_sim.stage1_run.step_1_deposition.step_05_mandatory_matched_delta import MatchedDeltaKernel
from mrpc_sim.stage1_run.step_1_deposition.step_00_mandatory_input import MicrophysicsInputAdapter
from mrpc_sim.stage1_run.step_1_deposition.step_04_optional_physical_kernel_assembly import (
    assemble_planar_profiles, planar_gap_support,
)
from mrpc_sim.stage1_run.step_1_deposition.step_03_optional_deposition_profiles import (
    ZeroSpreadProfile, paired_charge_profiles,
)
from test_physical_kernel import chart, layout
from test_microphysics_delta_disk_3d import model
from test_planar_eqs_verification import planar_model


def patch(pid, c, bounds, disks=((0.,0.,.5),)):
    return DiskExcludedPatch(pid,c,tuple(x*1e-3 for x in bounds),
                             tuple(tuple(x*1e-3 for x in d) for d in disks))


@pytest.mark.parametrize("bounds,expected",[
    ((-1.,1.,-1.,1.),4.-np.pi/4),
    ((0.,1.,-1.,1.),2.-np.pi/8),
    ((0.,1.,0.,1.),1.-np.pi/16),
    ((1.,2.,1.,2.),1.),
])
def test_analytic_active_measure(bounds,expected):
    p=patch("a",chart("source"),bounds)
    assert p.area_m2==pytest.approx(expected*1e-6,rel=1e-10)
    np.testing.assert_array_equal(p.bounds_uv_m,np.asarray(bounds)*1e-3)


def test_union_is_order_independent_and_duplicates_count_once():
    disks=((-.25,0.,.5),(.25,0.,.5))
    p=patch("a",chart("source"),(-1.,1.,-1.,1.),disks)
    q=patch("a",p.chart,(-1.,1.,-1.,1.),(disks[1],disks[0],disks[0]))
    # Equal radius R=.5, separation d=.5, analytical lens area.
    lens=2*.5**2*np.arccos(.5)-.25*np.sqrt(4*.5**2-.5**2)
    assert p.area_m2==pytest.approx((4.-2*np.pi*.5**2+lens)*1e-6,rel=1e-10)
    assert p==q


@pytest.mark.parametrize("disks", [(),((0.,0.,0.),),((0.,0.,-1.),),((0.,0.,np.inf),)])
def test_invalid_disk_descriptor_rejected(disks):
    with pytest.raises(DepositionError):
        patch("a",chart("source"),(-1.,1.,-1.,1.),disks)


def test_zero_active_area_rejected():
    with pytest.raises(DepositionError,match="positive active area"):
        patch("a",chart("source"),(-.1,.1,-.1,.1))


def test_matched_transfer_and_reordering():
    c=chart("source")
    p,q=patch("a",c,(-1.,0.,-1.,1.)),patch("b",c,(0.,1.,-1.,1.))
    old,new=layout("source",p,q),layout("source",q,p)
    o=planar_surface_overlap(old,new)
    np.testing.assert_array_equal(o.density_transfer().toarray(),[[0.,1.],[1.,0.]])
    np.testing.assert_allclose(o.input_event_rates_Hz([2.,3.]),
        [3*p.area_m2,2*q.area_m2],rtol=1e-14)


@pytest.mark.parametrize("problem",["shifted_disk","split_partition","rectangle","missing_patch"])
def test_unsupported_overlap_rejected(problem):
    c=chart("source")
    p,q=patch("a",c,(-1.,0.,-1.,1.)),patch("b",c,(0.,1.,-1.,1.))
    old=layout("source",p,q)
    if problem=="shifted_disk":
        # Same total active area, different spatial support.
        new=layout("source",patch("a",c,(-1.,0.,-1.,1.),((.1,0.,.5),)),
            patch("b",c,(0.,1.,-1.,1.),((.1,0.,.5),)))
    elif problem=="split_partition":
        new=layout("source",patch("all",c,(-1.,1.,-1.,1.)))
    elif problem=="rectangle":
        new=layout("source",RectangularPatch("a",c,p.bounds_uv_m),
            RectangularPatch("b",c,q.bounds_uv_m))
    else:
        new=layout("source",p)
    with pytest.raises(DepositionError,match="disk exclusion measures differ|matched nominal partitions"):
        planar_surface_overlap(old,new)


def test_layout_rejects_mixed_measure_and_nominal_overlap():
    c=chart("source")
    p=patch("a",c,(-1.,0.,-1.,1.))
    with pytest.raises(DepositionError,match="inconsistent disk"):
        layout("source",p,RectangularPatch("b",c,(0.,.001,-.001,.001)))
    with pytest.raises(DepositionError,match="overlapping"):
        layout("source",p,patch("b",c,(-.5,1.,-1.,1.)))


def test_matched_kernel_density_uses_active_area():
    s,l,u=chart("source"),chart("lower"),chart("upper",.001)
    bounds=(-1.,1.,-1.,1.)
    source=layout("source",patch("s",s,bounds))
    receiver=layout("receiver",patch("l",l,bounds),patch("u",u,bounds))
    q=2e-12
    area=source.area_m2
    k=MatchedDeltaKernel(source,receiver,"trial",np.array([q]),np.ones(1),area)
    explicit=PhysicalPlanarKernel(k.K_sigma_C_m2_per_event,source=source,receiver=receiver,
        event_basis="incident_per_gap",provenance="test",validity="matched disk-excluded",
        components={name:k.component_matrix(name) for name in k.component_ids})
    np.testing.assert_allclose(explicit.K_sigma_C_m2_per_event.toarray().ravel(),
        [q/area[0],-q/area[0]],rtol=1e-14)
    np.testing.assert_allclose(explicit.column_charge_C("positive_ion"),[q],rtol=1e-14)
    np.testing.assert_allclose(explicit.column_charge_C("electron"),[-q],rtol=1e-14)


def test_native_fractional_3d_area_reconstruction():
    m=model(rule="fractional")
    domain=MicrophysicsInputAdapter(m).domain_geometry
    gap=domain.gas_gaps[0]
    x0,x1,y0,y1,z0,z1=gap["bounds_xyz_m"]
    c=chart("source",z0+.5*(z1-z0),geometry=domain.geometry_id)
    disks=tuple((*d["geometry"]["center_xy_m"],d["geometry"]["radius_m"])
                for d in domain.spacers if d["geometry"]["type"]=="cylinder_z")
    xe=np.clip(np.r_[m.x[0],.5*(m.x[:-1]+m.x[1:]),m.x[-1]],x0,x1)
    ye=np.clip(np.r_[m.y[0],.5*(m.y[:-1]+m.y[1:]),m.y[-1]],y0,y1)
    area=m.deposition_geometry.patch_area_m2[0].reshape(m.ny,m.nx)
    nominal=np.diff(ye)[:,None]*np.diff(xe)[None,:]
    assert np.any((area>0.) & (area<nominal))
    for j,i in zip(*np.nonzero(area>0.)):
        p=DiskExcludedPatch(f"p:{j}:{i}",c,(xe[i],xe[i+1],ye[j],ye[j+1]),disks)
        assert p.area_m2==pytest.approx(area[j,i],rel=1e-12,abs=0.)


def test_profile_assembly_does_not_silently_use_nominal_area():
    domain=MicrophysicsInputAdapter(planar_model("3D",1)).domain_geometry
    support=planar_gap_support(domain,"rpc_gap_0")
    b=support.footprint_xy_m
    disks=((.003,0.,.0005),)
    src=PlanarPatchLayout(domain.geometry_id,"source",(
        DiskExcludedPatch("s",support.source_chart,b,disks),))
    rec=PlanarPatchLayout(domain.geometry_id,"receiver",(
        DiskExcludedPatch("l",support.lower_chart,b,disks),
        DiskExcludedPatch("u",support.upper_chart,b,disks)))
    profiles=paired_charge_profiles(lateral_xy_m=[[.003,0.]],gap_ids=("rpc_gap_0",),
        event_basis="incident_per_gap",charge_C_per_event=np.array([[1e-12]]),
        ion_shape=ZeroSpreadProfile(),electron_shape=ZeroSpreadProfile())
    with pytest.raises(DepositionError,match="disk-excluded profile assembly"):
        assemble_planar_profiles(domain=domain,gap_id="rpc_gap_0",profiles=profiles,
            source=src,receiver=rec,receiver_sides={"positive_ion":"lower","electron":"upper"},
            provenance="test",validity="test",state_id="trial")
