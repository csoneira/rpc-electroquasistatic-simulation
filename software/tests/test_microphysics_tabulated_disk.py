"""Restricted exact tabulated finite-spread integration on disk support."""
import numpy as np
import pytest

from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import DepositionError
from mrpc_sim.stage1_run.step_1_deposition.step_03_optional_deposition_profiles import (
    ZeroSpreadProfile, TabulatedOffsetProfile, SeparableOffsetProfile, paired_charge_profiles,
)
from mrpc_sim.stage1_run.step_1_deposition.step_04_optional_physical_kernel_assembly import (
    assemble_planar_profiles, averaged_profile_mass, _disk_tabulated_mass,
)
from mrpc_sim.stage1_run.step_1_deposition.step_05_mandatory_physical_kernel import DiskExcludedPatch
from test_microphysics_independent_disk_delta import geometry, layouts


def assemble(geometry,shape,*,electron=None,opt=True,independent=True):
    domain,s=geometry
    source,receiver=layouts(geometry)
    xy=[[x0+.5*(x1-x0),y0+.5*(y1-y0)] for x0,x1,y0,y1 in
        (p.bounds_uv_m for p in source.patches)]
    q=np.array([[2e-12,5e-12]])
    profiles=paired_charge_profiles(lateral_xy_m=xy,gap_ids=(s.gap_id,),
        event_basis="incident_per_gap",charge_C_per_event=q,
        ion_shape=shape,electron_shape=shape if electron is None else electron)
    return assemble_planar_profiles(domain=domain,gap_id=s.gap_id,profiles=profiles,
        source=source,receiver=receiver,receiver_sides={"positive_ion":"lower","electron":"upper"},
        provenance="analytic fixture",validity="restricted table endpoint transport",state_id="trial",
        fractional_disk=True,allow_nonmatching_disk=independent,allow_tabulated_disk=opt)


def uniform_table(geometry,split=False):
    _,s=geometry
    x0,x1,y0,y1=s.domain_xy_m
    # Extra margin avoids an accidental float boundary transition.
    L=max(x1-x0,y1-y0)*2
    edges=[-L,0.,L] if split else [-L,L]
    return TabulatedOffsetProfile(edges,edges,np.ones((len(edges)-1,len(edges)-1)))


@pytest.mark.parametrize("split",[False,True])
def test_constant_density_analytic_accounting(geometry,split):
    _,s=geometry
    shape=uniform_table(geometry,split)
    a=assemble(geometry,shape)
    k=a.kernel
    density=shape.cell_density_per_m2[0,0]
    q=np.array([2e-12,5e-12])
    x0,x1,y0,y1=s.domain_xy_m
    nominal=(x1-x0)*(y1-y0)
    assert s.domain_xy_m==s.footprint_xy_m
    radius=s.disks_uvr_m[0][2]
    active=nominal-np.pi*radius**2
    for name,sign,chart in (("positive_ion",1,s.lower_chart),("electron",-1,s.upper_chart)):
        expected=np.array([sign*q*density if p.chart==chart else np.zeros(2)
                           for p in k.receiver.patches])
        np.testing.assert_allclose(k.component_matrix(name).toarray(),expected,rtol=1e-12,atol=0.)
        ledger=a.accounting[name]
        np.testing.assert_allclose(ledger.received_C_per_event,sign*q*density*active,rtol=1e-12)
        np.testing.assert_allclose(ledger.escaped_C_per_event,sign*q*(1-density*nominal),rtol=1e-12)
        np.testing.assert_allclose(ledger.unassigned_C_per_event,sign*q*density*np.pi*radius**2,
            rtol=1e-12,atol=0.)
        np.testing.assert_allclose(ledger.received_C_per_event+ledger.escaped_C_per_event+
            ledger.unassigned_C_per_event,sign*q,rtol=1e-12)


def test_mixed_tabulated_and_delta(geometry):
    shape=uniform_table(geometry)
    a=assemble(geometry,shape,electron=ZeroSpreadProfile())
    np.testing.assert_allclose(a.kernel.column_charge_C("electron"),[-2e-12,-5e-12],rtol=1e-12)
    np.testing.assert_array_equal(a.accounting["electron"].escaped_C_per_event,0.)
    assert np.all(a.accounting["positive_ion"].escaped_C_per_event>0.)


def test_disjoint_offset_table_escapes(geometry):
    a=assemble(geometry,TabulatedOffsetProfile([.02,.03],[.02,.03],[[1.]]))
    assert a.kernel.K_sigma_C_m2_per_event.nnz==0
    np.testing.assert_array_equal(a.accounting["positive_ion"].escaped_C_per_event,[2e-12,5e-12])
    np.testing.assert_array_equal(a.accounting["positive_ion"].unassigned_C_per_event,0.)


@pytest.mark.parametrize("problem",["density_transition","table_edge","continuous","default","no_independent"])
def test_tabulated_disk_guards(geometry,problem):
    shape=uniform_table(geometry)
    if problem=="density_transition":
        shape=TabulatedOffsetProfile([-.02,0.,.02],[-.02,.02],[[1.,2.]])
    elif problem=="table_edge":
        shape=TabulatedOffsetProfile([-.001,.001],[-.001,.001],[[1.]])
    elif problem=="continuous":
        shape=SeparableOffsetProfile("gaussian",(.001,.001))
    match={"density_transition":"density transition","table_edge":"density transition",
           "continuous":"only zero spread and tabulated offsets","default":"zero spread only",
           "no_independent":"require independent fractional disk support"}[problem]
    with pytest.raises(DepositionError,match=match):
        assemble(geometry,shape,opt=problem!="default",independent=problem!="no_independent")


def test_clear_rectangular_pair_keeps_exact_nonconstant_table_integral(geometry):
    _,s=geometry
    b=(.004,.005,.001,.002)
    patch=DiskExcludedPatch("clear",s.source_chart,b,s.disks_uvr_m)
    target=(.004,.005,.001,.002)
    shape=TabulatedOffsetProfile([-.001,0.,.001],[-.001,.001],[[1.,2.]])
    expected=averaged_profile_mass(shape,b,target)
    actual=_disk_tabulated_mass(shape,patch,target,patch.area_m2,s.disks_uvr_m)
    assert actual==expected and actual>0.
