"""Offline planar Stage 04 assembly: actual DOMAIN and independent integrals."""
from dataclasses import replace
import numpy as np
import pytest
from scipy.integrate import dblquad
from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import DepositionError
from mrpc_sim.stage1_run.step_1_deposition.step_00_mandatory_input import MicrophysicsInputAdapter
from mrpc_sim.stage1_run.step_1_deposition.step_03_optional_deposition_profiles import (
    ZeroSpreadProfile, TabulatedOffsetProfile, SeparableOffsetProfile, paired_charge_profiles,
)
from mrpc_sim.stage1_run.step_1_deposition.step_04_optional_physical_kernel_assembly import (
    planar_gap_support, averaged_profile_mass, assemble_planar_profiles,
)
from mrpc_sim.stage1_run.step_1_deposition.step_05_mandatory_physical_kernel import (
    RectangularPatch, PlanarPatchLayout,
)
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import build_model
from test_planar_eqs_verification import planar_model, planar_spec


@pytest.fixture
def domain():
    return MicrophysicsInputAdapter(planar_model("3D",1)).domain_geometry


def layouts(domain, source_bounds, lower, upper):
    s = planar_gap_support(domain,"rpc_gap_0")
    src = PlanarPatchLayout(s.geometry_id,"source",tuple(
        RectangularPatch("s"+str(i),s.source_chart,b) for i,b in enumerate(source_bounds)))
    rec = PlanarPatchLayout(s.geometry_id,"receiver",tuple(
        RectangularPatch(side+str(i),chart,b)
        for side,chart,patches in (("l",s.lower_chart,lower),("u",s.upper_chart,upper))
        for i,b in enumerate(patches)))
    return src,rec


def assemble(domain,source,receiver,ion,electron,sides=None):
    xy = [[b[0]+.5*(b[1]-b[0]),b[2]+.5*(b[3]-b[2])]
          for b in (p.bounds_uv_m for p in source.patches)]
    profiles = paired_charge_profiles(lateral_xy_m=xy,gap_ids=("rpc_gap_0",),
        event_basis="incident_per_gap",charge_C_per_event=np.full((1,len(xy)),2e-12),
        ion_shape=ion,electron_shape=electron)
    return assemble_planar_profiles(domain=domain,gap_id="rpc_gap_0",profiles=profiles,
        source=source,receiver=receiver,receiver_sides=(
            {"positive_ion":"lower","electron":"upper"} if sides is None else sides),
        provenance="synthetic numerical benchmark",validity="unobstructed planar",
        state_id="trial")


def test_actual_support_identity_and_refinement(domain):
    s=planar_gap_support(domain,"rpc_gap_0")
    b=planar_gap_support(MicrophysicsInputAdapter(planar_model("3D",2)).domain_geometry,"rpc_gap_0")
    assert s==b
    np.testing.assert_allclose(s.footprint_xy_m,[0,.006,-.003,.003],rtol=0,atol=1e-15)
    assert s.lower_chart.origin_m[2]==pytest.approx(.002)
    assert s.upper_chart.origin_m[2]==pytest.approx(.003)


def test_delta_nonmatching_receiver_and_signed_polarity(domain):
    s=planar_gap_support(domain,"rpc_gap_0")
    x0,x1,y0,y1=s.footprint_xy_m
    mid=x0+.25*(x1-x0)
    src,rec=layouts(domain,[s.footprint_xy_m],
        [(x0,mid,y0,y1),(mid,x1,y0,y1)], [s.footprint_xy_m])
    a=assemble(domain,src,rec,ZeroSpreadProfile(),ZeroSpreadProfile())
    np.testing.assert_allclose(rec.area_m2*a.kernel.component_matrix("positive_ion").toarray()[:,0],
                               [.5e-12,1.5e-12,0],atol=1e-26)
    np.testing.assert_allclose(a.kernel.column_charge_C("electron"),[-2e-12],atol=1e-26)
    for v in a.accounting.values():
        np.testing.assert_allclose(v.escaped_C_per_event,0.,atol=1e-26)
        np.testing.assert_allclose(v.unassigned_C_per_event,0.,atol=1e-26)
    b=assemble(domain,src,rec,ZeroSpreadProfile(),ZeroSpreadProfile(),
               {"positive_ion":"upper","electron":"lower"})
    np.testing.assert_allclose(b.kernel.K_sigma_C_m2_per_event.toarray(),
                               -a.kernel.K_sigma_C_m2_per_event.toarray(),atol=1e-20)


def test_exact_table_source_average():
    p=TabulatedOffsetProfile([0.,1.],[0.,1.],[[1.]])
    assert averaged_profile_mass(p,(0,1,0,1),(0,1,0,1))==pytest.approx(.25)
    assert averaged_profile_mass(p,(0,1,0,1),(1,2,1,2))==pytest.approx(.25)
    assert averaged_profile_mass(p,(0,1,0,1),(0,2,0,2))==pytest.approx(1.)


@pytest.mark.parametrize("family",["gaussian","lorentzian"])
@pytest.mark.parametrize("cap",[None,(.7,1.1)])
def test_continuous_source_average_against_independent_quadrature(family,cap):
    p=SeparableOffsetProfile(family,(.4,.8),cap)
    s=(0.,1.,0.,2.)
    r=(-.2,.9,.4,1.8)
    expected,_=dblquad(lambda y,x:p.mass_in_rectangle(
        (r[0]-x,r[1]-x,r[2]-y,r[3]-y))/2.,0.,1.,lambda x:0.,lambda x:2.,
        epsabs=1e-9,epsrel=1e-8)
    assert averaged_profile_mass(p,s,r)==pytest.approx(expected,abs=2e-8)


def test_escaped_and_unassigned_independently_accounted(domain):
    s=planar_gap_support(domain,"rpc_gap_0")
    x0,x1,y0,y1=s.footprint_xy_m
    xm=x0+.5*(x1-x0)
    src,rec=layouts(domain,[s.footprint_xy_m],[(x0,xm,y0,y1)],[s.footprint_xy_m])
    p=TabulatedOffsetProfile([0.,x1-x0],[0.,y1-y0],[[1.]])
    a=assemble(domain,src,rec,p,p)
    ion,el=(a.accounting[k] for k in ("positive_ion","electron"))
    # independent unit square triangular sum: in-domain 1/4; lower
    # receiver half-x fraction 1/8 times y fraction 1/2 = 1/16.
    np.testing.assert_allclose(ion.received_C_per_event,[2e-12/16],atol=1e-26)
    np.testing.assert_allclose(ion.escaped_C_per_event,[2e-12*3/4],atol=1e-26)
    np.testing.assert_allclose(ion.unassigned_C_per_event,[2e-12*3/16],atol=1e-26)
    np.testing.assert_allclose(el.received_C_per_event,[-2e-12/4],atol=1e-26)
    np.testing.assert_allclose(el.escaped_C_per_event,[-2e-12*3/4],atol=1e-26)
    np.testing.assert_allclose(el.unassigned_C_per_event,[0.],atol=1e-26)


def test_narrow_gaussian_approaches_delta_in_source_average():
    p=SeparableOffsetProfile("gaussian",(1e-8,1e-8))
    assert averaged_profile_mass(p,(0,1,0,1),(.2,.7,.1,.9))==pytest.approx(.4,abs=1e-9)


def test_spacer_domain_rejected():
    spec=planar_spec("3D",1)
    spec.cfg["geometry3d"].update(spacer_geometry="disk",
        disk_spacer_diameter_mm=1.,disk_spacer_centers_xy_mm=[[3.,0.]])
    d=MicrophysicsInputAdapter(build_model(spec)).domain_geometry
    with pytest.raises(DepositionError,match="obstructed"):
        planar_gap_support(d,"rpc_gap_0")


@pytest.mark.parametrize("problem",["chart","outside","side","gap","domain","source_order"])
def test_invalid_bindings_rejected(domain,problem):
    s=planar_gap_support(domain,"rpc_gap_0")
    b=s.footprint_xy_m
    src,rec=layouts(domain,[b],[b],[b])
    if problem=="chart":
        bad=replace(rec.patches[0].chart,surface_id="forged")
        rec=replace(rec,patches=(replace(rec.patches[0],chart=bad),rec.patches[1]))
    elif problem=="outside":
        bad=(b[0]-.001,b[1],b[2],b[3])
        rec=replace(rec,patches=(replace(rec.patches[0],bounds_uv_m=bad),rec.patches[1]))
    elif problem=="gap":
        with pytest.raises(DepositionError,match="unique"):
            planar_gap_support(domain,"unknown")
        return
    elif problem=="domain":
        domain=replace(domain,geometry_id="other")
    elif problem=="source_order":
        p=paired_charge_profiles(lateral_xy_m=[[123.,0.]],gap_ids=("rpc_gap_0",),
            event_basis="incident_per_gap",charge_C_per_event=[[1e-12]],
            ion_shape=ZeroSpreadProfile(),electron_shape=ZeroSpreadProfile())
        with pytest.raises(DepositionError,match="centroids"):
            assemble_planar_profiles(domain=domain,gap_id="rpc_gap_0",profiles=p,
                source=src,receiver=rec,receiver_sides={"positive_ion":"lower","electron":"upper"},
                provenance="test",validity="test",state_id="test")
        return
    sides={"positive_ion":"none","electron":"upper"} if problem=="side" else None
    with pytest.raises(DepositionError):
        assemble(domain,src,rec,ZeroSpreadProfile(),ZeroSpreadProfile(),sides)
