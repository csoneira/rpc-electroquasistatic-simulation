"""Independent disk-excluded physical partitions, not a delta remapping."""
import numpy as np
import pytest

from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import DepositionError
from mrpc_sim.stage1_run.step_1_deposition.step_05_mandatory_physical_kernel import (
    RectangularPatch, PhysicalPlanarKernel, planar_surface_overlap,
    project_physical_planar_kernel,
)
from test_physical_kernel import chart,layout
from test_microphysics_disk_excluded_patch import patch


def halves(c,axis,disks=((0.,0.,.5),)):
    bounds=((-1.,0.,-1.,1.),(0.,1.,-1.,1.)) if axis=="x" else (
        (-1.,1.,-1.,0.),(-1.,1.,0.,1.))
    return tuple(patch(f"{c.surface_id}:{i}",c,b,disks) for i,b in enumerate(bounds))


@pytest.mark.parametrize("reverse",[False,True])
def test_cross_partitions_analytic_quarter_areas(reverse):
    c=chart("source")
    a,b=layout("source",*halves(c,"x")),layout("source",*halves(c,"y"))
    if reverse:
        a,b=b,a
    overlap=planar_surface_overlap(a,b,allow_nonmatching_disk=True)
    quarter=(1.-np.pi/16)*1e-6
    np.testing.assert_allclose(overlap.density_transfer().toarray(),
        np.full((2,2),.5),rtol=1e-12,atol=0.)
    np.testing.assert_allclose(overlap.input_event_rates_Hz([2.,5.]),
        [7*quarter,7*quarter],rtol=1e-12,atol=0.)
    np.testing.assert_allclose(overlap.project_density([2.,5.]),[3.5,3.5],
        rtol=1e-12,atol=0.)
    for j in range(2):
        flux=np.eye(2)[j]
        np.testing.assert_allclose(overlap.input_event_rates_Hz(flux),
            [quarter,quarter],rtol=1e-12,atol=0.)


def test_fully_excluded_intersection_has_zero_measure():
    c=chart("source")
    disks=((.5,.5,.75),)
    a,b=layout("source",*halves(c,"x",disks)),layout("source",*halves(c,"y",disks))
    o=planar_surface_overlap(a,b,allow_nonmatching_disk=True)
    T=o.density_transfer().toarray()
    assert T[1,1]==0. and np.all(T[[0,0,1],[0,1,0]]>0.)
    np.testing.assert_allclose(T.sum(axis=1),1.,rtol=1e-12,atol=0.)
    np.testing.assert_allclose(b.area_m2@T,a.area_m2,rtol=1e-12,atol=0.)


@pytest.mark.parametrize("problem",["shifted_disk","rectangle","missing_patch"])
def test_opt_in_retains_measure_and_coverage_rejection(problem):
    c=chart("source")
    a=layout("source",*halves(c,"x"))
    if problem=="shifted_disk":
        b=layout("source",*halves(c,"y",((.1,0.,.5),)))
    elif problem=="rectangle":
        b=layout("source",RectangularPatch("r",c,(-.001,.001,-.001,.001)))
    else:
        b=layout("source",halves(c,"y")[0])
    with pytest.raises(DepositionError,match="disk exclusion measures differ|cover"):
        planar_surface_overlap(a,b,allow_nonmatching_disk=True)


def test_finite_cell_kernel_projection_preserves_signed_integrated_charge():
    s,l,u=chart("source"),chart("lower"),chart("upper",.001)
    source=layout("source",*halves(s,"x"))
    receiver=layout("receiver",patch("l",l,(-1.,1.,-1.,1.)),
        patch("u",u,(-1.,1.,-1.,1.)))
    target_s=layout("source",*halves(s,"y"))
    target_r=layout("receiver",*halves(l,"y"),*halves(u,"x"))
    ions=np.array([[2.,4.],[0.,0.]])*1e-6
    electrons=np.array([[0.,0.],[-2.,-4.]])*1e-6
    k=PhysicalPlanarKernel(ions+electrons,source=source,receiver=receiver,
        event_basis="incident_per_gap",provenance="analytic test",
        validity="finite-cell constant density",state_id="trial",
        components={"ion":ions,"electron":electrons})
    projected=project_physical_planar_kernel(k,source=target_s,receiver=target_r,
        allow_nonmatching_disk=True)
    expected=np.array([[3.,3.],[3.,3.],[-3.,-3.],[-3.,-3.]])*1e-6
    np.testing.assert_allclose(projected.K_sigma_C_m2_per_event.toarray(),expected,
        rtol=1e-12,atol=0.)
    charge=3e-6*(4.-np.pi/4)*1e-6
    np.testing.assert_allclose(projected.column_charge_C("ion"),[charge,charge],rtol=1e-12)
    np.testing.assert_allclose(projected.column_charge_C("electron"),[-charge,-charge],rtol=1e-12)
    np.testing.assert_allclose(projected.column_charge_C(),0.,atol=1e-25)
    assert projected.state_id==k.state_id and projected.validity==k.validity


def test_matched_fast_path_is_unchanged_under_opt_in():
    c=chart("source")
    p,q=halves(c,"x")
    a,b=layout("source",p,q),layout("source",q,p)
    old=planar_surface_overlap(a,b)
    new=planar_surface_overlap(a,b,allow_nonmatching_disk=True)
    np.testing.assert_array_equal(new.density_transfer().toarray(),old.density_transfer().toarray())
    np.testing.assert_array_equal(new.input_event_rates_Hz([2.,7.]),old.input_event_rates_Hz([2.,7.]))
