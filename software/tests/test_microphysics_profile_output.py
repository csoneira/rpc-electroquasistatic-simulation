"""Stage 05 descriptor-aware output: retain exact local and flux correlation."""
from dataclasses import replace
import numpy as np
import pytest

from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import DepositionError
from mrpc_sim.stage1_run.step_1_deposition.step_00_mandatory_input import MicrophysicsInputAdapter
from mrpc_sim.stage1_run.step_1_deposition.step_03_optional_deposition_profiles import (
    ZeroSpreadProfile, TabulatedOffsetProfile, paired_charge_profiles,
)
from mrpc_sim.stage1_run.step_1_deposition.step_04_optional_physical_kernel_assembly import (
    planar_gap_support, assemble_planar_profiles,
)
from mrpc_sim.stage1_run.step_1_deposition.step_05_mandatory_physical_kernel import (
    project_physical_planar_kernel,
)
from mrpc_sim.stage1_run.step_1_deposition.step_05_mandatory_profile_output import (
    project_planar_profile_output,
)
from test_microphysics_planar_assembly import layouts, assemble
from test_planar_eqs_verification import planar_model


@pytest.fixture
def domain():
    return MicrophysicsInputAdapter(planar_model("3D",1)).domain_geometry


def split_x(b,f):
    x0,x1,y0,y1=b
    xm=x0+f*(x1-x0)
    return [(x0,xm,y0,y1),(xm,x1,y0,y1)]


def output(domain,a,src,rec,flux,state="trial"):
    return project_planar_profile_output(domain=domain,assembly=a,
        target_source=src,target_receiver=rec,target_flux_Hz_m2=flux,state_id=state)


def test_refined_delta_never_smears_coarse_kernel(domain):
    b=planar_gap_support(domain,"rpc_gap_0").footprint_xy_m
    src,rec=layouts(domain,[b],[b],[b])
    a=assemble(domain,src,rec,ZeroSpreadProfile(),ZeroSpreadProfile())
    halves=split_x(b,.5)
    ts,tr=layouts(domain,halves,halves,halves)
    phi=np.array([2e7,7e7])
    out=output(domain,a,ts,tr,phi)
    q=2e-12
    expected=np.diag(q/ts.area_m2)
    np.testing.assert_allclose(out.kernel.component_matrix("positive_ion").toarray(),
                               np.vstack([expected,np.zeros((2,2))]),atol=0.)
    np.testing.assert_allclose(out.kernel.component_matrix("electron").toarray(),
                               np.vstack([np.zeros((2,2)),-expected]),atol=0.)
    expected_I=q*ts.area_m2*phi
    np.testing.assert_allclose(out.receiver_current_A,np.r_[expected_I,-expected_I],atol=0.)
    # Generic cell-pair averaging of the coarse matrix is deliberately
    # not exact delta reconstruction: its off-diagonal entries are nonzero.
    generic=project_physical_planar_kernel(a.kernel,source=ts,receiver=tr)
    assert generic.component_matrix("positive_ion")[0,1]>0.
    assert out.kernel.component_matrix("positive_ion")[0,1]==0.
    assert out.original_assembly is a


def test_crossing_source_partitions_preserve_charge_flux_correlation(domain):
    b=planar_gap_support(domain,"rpc_gap_0").footprint_xy_m
    old_bounds=split_x(b,.5)
    src,rec=layouts(domain,old_bounds,[b],[b])
    xy=[(v[0]+.5*(v[1]-v[0]),v[2]+.5*(v[3]-v[2])) for v in old_bounds]
    q=np.array([[1e-12,3e-12]])
    d=ZeroSpreadProfile()
    profiles=paired_charge_profiles(lateral_xy_m=xy,gap_ids=("rpc_gap_0",),
        event_basis="incident_per_gap",charge_C_per_event=q,ion_shape=d,electron_shape=d)
    a=assemble_planar_profiles(domain=domain,gap_id="rpc_gap_0",profiles=profiles,
        source=src,receiver=rec,receiver_sides={"positive_ion":"lower","electron":"upper"},
        provenance="test",validity="test",state_id="trial")
    ts,tr=layouts(domain,split_x(b,.25),old_bounds,old_bounds)
    phi=np.array([2e7,5e7])
    out=output(domain,a,ts,tr,phi)
    A=src.area_m2.sum()
    expected=A*np.array([1e-12*(2e7+5e7)/4,3e-12*5e7/2])
    np.testing.assert_allclose(out.receiver_current_A,np.r_[expected,-expected],rtol=1e-13,atol=0.)
    np.testing.assert_allclose(out.charge_accounting["positive_ion"].input_C_per_event,
                               [1e-12,7e-12/3],rtol=1e-13,atol=0.)
    assert out.kernel.state_id=="trial"
    assert out.kernel.event_basis=="incident_per_gap"


def test_mixed_finite_and_local_profiles_with_unequal_flux(domain):
    b=planar_gap_support(domain,"rpc_gap_0").footprint_xy_m
    src,rec=layouts(domain,[b],[b],[b])
    table=TabulatedOffsetProfile([0.,b[1]-b[0]],[0.,b[3]-b[2]],[[1.]])
    a=assemble(domain,src,rec,table,ZeroSpreadProfile())
    ts,tr=layouts(domain,split_x(b,.5),[b],[b])
    flux=np.array([2e7,6e7])
    out=output(domain,a,ts,tr,flux)
    q=2e-12
    # Uniform offset over one footprint length in x and y:
    # in-domain fractions averaged on left and right sources are 3/8,1/8.
    ledger=out.charge_accounting["positive_ion"]
    np.testing.assert_allclose(ledger.received_C_per_event,q*np.array([3/8,1/8]),atol=1e-26)
    np.testing.assert_allclose(ledger.escaped_C_per_event,q*np.array([5/8,7/8]),atol=1e-26)
    np.testing.assert_allclose(ledger.unassigned_C_per_event,0.,atol=1e-26)
    rates=ts.area_m2*flux
    np.testing.assert_allclose(out.receiver_current_A,
        [q*np.dot([3/8,1/8],rates),-q*rates.sum()],rtol=1e-13,atol=0.)
    np.testing.assert_allclose(out.current_accounting["positive_ion"].escaped_A,
                               q*np.array([5/8,7/8])*rates,rtol=1e-13,atol=0.)


def test_receiver_omission_remains_unassigned_under_projection(domain):
    b=planar_gap_support(domain,"rpc_gap_0").footprint_xy_m
    halves=split_x(b,.5)
    src,rec=layouts(domain,[b],[halves[0]],[b])
    a=assemble(domain,src,rec,ZeroSpreadProfile(),ZeroSpreadProfile())
    ts,tr=layouts(domain,halves,[halves[0]],halves)
    out=output(domain,a,ts,tr,[1e7,9e7])
    np.testing.assert_allclose(out.charge_accounting["positive_ion"].received_C_per_event,
                               [2e-12,0.],atol=1e-26)
    np.testing.assert_allclose(out.charge_accounting["positive_ion"].unassigned_C_per_event,
                               [0.,2e-12],atol=1e-26)
    np.testing.assert_allclose(out.current_accounting["positive_ion"].unassigned_A,
                               [0.,2e-12*ts.area_m2[1]*9e7],atol=1e-26)
    np.testing.assert_allclose(out.charge_accounting["positive_ion"].escaped_C_per_event,
                               0.,atol=1e-26)


def test_identity_transfer_validates_zero_flux_and_preserves_receivers(domain):
    b=planar_gap_support(domain,"rpc_gap_0").footprint_xy_m
    src,rec=layouts(domain,[b],[b],[b])
    a=assemble(domain,src,rec,ZeroSpreadProfile(),ZeroSpreadProfile())
    flux=np.array([0.])
    out=output(domain,a,src,rec,flux)
    flux[0]=1e7
    np.testing.assert_array_equal(out.receiver_current_A,[0.,0.])
    np.testing.assert_array_equal(out.target_flux_Hz_m2,[0.])
    np.testing.assert_allclose(out.kernel.K_sigma_C_m2_per_event.toarray(),
                               a.kernel.K_sigma_C_m2_per_event.toarray(),atol=0.)
    with pytest.raises(ValueError):
        out.receiver_current_A.setflags(write=True)


@pytest.mark.parametrize("problem",["state","source_coverage","receiver_coverage",
                                    "domain","flux_shape","flux_negative","flux_nan"])
def test_output_rejects_invalid_bindings(domain,problem):
    b=planar_gap_support(domain,"rpc_gap_0").footprint_xy_m
    src,rec=layouts(domain,[b],[b],[b])
    a=assemble(domain,src,rec,ZeroSpreadProfile(),ZeroSpreadProfile())
    ts,tr=src,rec
    flux=[1e7]
    state="trial"
    if problem=="state":
        state="stale"
    elif problem=="source_coverage":
        ts,_=layouts(domain,[split_x(b,.5)[0]],[b],[b])
    elif problem=="receiver_coverage":
        _,tr=layouts(domain,[b],[split_x(b,.5)[0]],[b])
    elif problem=="domain":
        domain=replace(domain,geometry_id="other")
    elif problem=="flux_shape":
        flux=[1e7,2e7]
    elif problem=="flux_negative":
        flux=[-1.]
    else:
        flux=[np.nan]
    with pytest.raises(DepositionError):
        output(domain,a,ts,tr,flux,state)
