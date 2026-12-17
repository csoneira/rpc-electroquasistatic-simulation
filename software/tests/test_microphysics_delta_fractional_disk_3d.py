"""Matched fractional 3D disk deposition, explicit curved patch measures."""
from dataclasses import replace
import numpy as np
import pytest

from mrpc_sim.stage1_run.step_1_deposition.delta_execution import DeltaExecution, MODES
from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import DepositionError
from mrpc_sim.stage1_run.step_1_deposition.step_05_mandatory_physical_kernel import DiskExcludedPatch, PlanarPatchLayout
from mrpc_sim.stage1_run.step_1_deposition.step_05_mandatory_planar_eqs_output import PlanarEQSOutputBinding
from mrpc_sim.stage1_run.step_1_deposition.step_04_optional_physical_kernel_assembly import assemble_planar_profiles
from mrpc_sim.stage1_run.step_1_deposition.step_03_optional_deposition_profiles import (
    ZeroSpreadProfile, SeparableOffsetProfile, paired_charge_profiles,
)
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitEQSSolver, SplitVoltageState
from test_microphysics_delta_execution import compare
from test_microphysics_delta_disk_3d import model
from test_microphysics_split_integration import compare_result
from test_planar_eqs_verification import TAU_S


@pytest.mark.parametrize("gaps",[1,2])
@pytest.mark.parametrize("flux",[0.,.5])
def test_fractional_disk_three_path_equivalence(gaps,flux):
    m=model(gaps,rule="fractional")
    m.apply_operations(hv_scale=.5,flux_scale=flux)
    g=m.deposition_geometry
    area=g.patch_area_m2
    nominal=np.broadcast_to(g.dual_width_x_m,area.shape)
    assert np.any((area>0.) & (area<nominal))
    v=np.full(m.N,1000.)
    v[g.upper_nodes.ravel()]+=np.resize([-200.,0.,200.],g.upper_nodes.size)
    v[m.fixed_idx]=m.fixed_V
    b=DeltaExecution(m)
    full,structured,direct=compare(b,v)
    native=m.deposition_result(v)
    np.testing.assert_allclose(direct.current_A,native.current_A,rtol=1e-12,atol=1e-24)
    np.testing.assert_allclose(direct.residual_jacobian_S.toarray(),
        m.deposition_residual_jacobian(native).toarray(),rtol=1e-12,atol=1e-30)
    for result in (full,structured):
        out=result.physical_output
        assert all(isinstance(p,DiskExcludedPatch) for p in out.source.patches+out.receiver.patches)
        np.testing.assert_allclose(np.bincount(b._slots,weights=out.source.area_m2,
            minlength=area.size),area.ravel(),rtol=1e-12,atol=0.)
        np.testing.assert_allclose(out.source.area_m2.sum(),
            gaps*(.006**2-np.pi*(.0005)**2),rtol=1e-10)
        np.testing.assert_allclose(out.input_event_rate_Hz,
            out.source.area_m2*m.flux_Hz_cm2*1e4,rtol=1e-12,atol=0.)
        row,col=out.kernel.K_sigma_C_m2_per_event.nonzero()
        np.testing.assert_array_equal(row%len(b._slots),col)
    assert abs(direct.current_A.sum())<=1e-12*np.abs(direct.current_A).sum()


def test_fractional_disk_authentication():
    m=model(rule="fractional")
    with pytest.raises(DepositionError,match="obstructed"):
        PlanarEQSOutputBinding(m)
    g=m.deposition_geometry
    i=np.flatnonzero(g.patch_area_m2[0]>0.)[0]
    g.fractional_patch_area_m2[0,i]*=.9
    with pytest.raises(DepositionError,match="fractional disk areas or mask"):
        DeltaExecution(m)


@pytest.mark.parametrize("problem",["nonlocal","wrong_disks","nonmatching_receiver"])
def test_fractional_disk_assembly_guards(problem):
    m=model(rule="fractional")
    b=DeltaExecution(m)._planar
    s,r=b.source,b.receiver
    domain=b._input.domain_geometry
    shape=SeparableOffsetProfile("gaussian",(.0001,.0001)) if problem=="nonlocal" else ZeroSpreadProfile()
    if problem=="wrong_disks":
        # Shrink the actual exclusion concentrically. Every originally
        # active patch remains positive-area, but the DOMAIN descriptor
        # is wrong. Exercise the assembly guard, not the constructor.
        disks=tuple((cx,cy,radius/2.) for cx,cy,radius in b._support.disks_uvr_m)
        s=PlanarPatchLayout(s.geometry_id,"source",tuple(
            replace(p,disks_uvr_m=disks) for p in s.patches))
        assert disks!=b._support.disks_uvr_m
        assert np.all(s.area_m2>0.)
    if problem=="nonmatching_receiver":
        r=PlanarPatchLayout(r.geometry_id,"receiver",r.patches[1:])
    xy=[[x0+.5*(x1-x0),y0+.5*(y1-y0)] for x0,x1,y0,y1 in
        (p.bounds_uv_m for p in s.patches)]
    profiles=paired_charge_profiles(lateral_xy_m=xy,gap_ids=(b._support.gap_id,),
        event_basis="incident_per_gap",charge_C_per_event=np.full((1,len(xy)),1e-12),
        ion_shape=shape,electron_shape=ZeroSpreadProfile())
    expected=("resolved disk support" if problem=="wrong_disks"
              else "zero spread|resolved disk support|ordered matched layouts")
    with pytest.raises(DepositionError,match=expected):
        assemble_planar_profiles(domain=domain,gap_id=b._support.gap_id,profiles=profiles,
            source=s,receiver=r,receiver_sides={"positive_ion":"lower","electron":"upper"},
            provenance="test",validity="test",state_id="trial",fractional_disk=True)


@pytest.mark.parametrize("mode",MODES)
def test_fractional_disk_split_step(mode):
    a,b=model(rule="fractional"),model(rule="fractional")
    native,modular=SplitEQSSolver(a),SplitEQSSolver(b,experimental_delta_mode=mode)
    sa,sb=(SplitVoltageState.from_reference(m.initial_state()) for m in (a,b))
    dt=TAU_S/10
    for m in (a,b):
        m.apply_operations(hv_scale=1.,flux_scale=.25)
    compare_result(native.step(sa,dt),modular.step(sb,dt,deposition_time_s=dt))
