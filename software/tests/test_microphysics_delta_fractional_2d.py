"""Fractional native 2D: explicit clear subpatches and no invented area."""
import numpy as np
import pytest

from mrpc_sim.stage1_run.step_1_deposition.delta_execution import DeltaExecution, MODES
from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import DepositionError
from mrpc_sim.stage1_run.step_1_deposition.step_04_optional_physical_kernel_assembly import clear_x_intervals
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import build_model
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitEQSSolver, SplitVoltageState
from test_planar_eqs_verification import planar_spec, TAU_S, RHO_OHM_CM
from test_microphysics_delta_execution import compare
from test_microphysics_split_integration import compare_result


def model(gaps=1,rule="fractional"):
    spec=planar_spec("2D",2,active=True)
    spec.cfg["geometry"].update(n_gaps=gaps,spacer_width_mm=1.2,
        disk_profile="flat",spacer_center_offsets_mm_by_gap=[[0.]]*gaps,
        stagger_offsets_mm=[0.]*gaps)
    spec.cfg["world"]["z_max_mm"]=2.+3.*gaps
    spec.cfg["electrical"]["plate_resistivity_ohm_cm"]=[RHO_OHM_CM]*(gaps+1)
    spec.cfg["temporal2d"]["mesh"]["deposition_patch_rule"]=rule
    spec.cfg["irradiation"]={"profile":"gaussian","normalization":"mean",
                            "parameters":{"center_mm":2.,"sigma_mm":1.}}
    return build_model(spec)


def test_clear_interval_union_splits_and_clips():
    assert clear_x_intervals(0.,10.,[(1.,2.),(4.,6.),(5.,8.),(-2.,.5)]) == (
        (.5,1.),(2.,4.),(8.,10.))
    assert clear_x_intervals(0.,1.,[(-1.,2.)])==()
    assert clear_x_intervals(0.,1.,[(.4,.6)])==((0.,.4),(.6,1.))


@pytest.mark.parametrize("gaps",[1,2])
@pytest.mark.parametrize("flux",[0.,.25,1.])
def test_fractional_spacer_native_equivalence(gaps,flux):
    m=model(gaps)
    m.apply_operations(hv_scale=.5,flux_scale=flux)
    g=m.deposition_geometry
    area=g.patch_area_m2
    uncut=g.dual_width_x_m[None,:]*g.depth_m
    assert np.any((area>0)&(area<uncut*(1.-1e-12)))
    assert np.any(g.blocked_columns)
    v=np.full(m.N,1000.)
    v[g.upper_nodes.ravel()]+=np.resize([-200.,0.,200.],g.upper_nodes.size)
    v[m.fixed_idx]=m.fixed_V
    b=DeltaExecution(m)
    full,structured,direct=compare(b,v)
    out=full.physical_output
    native=m.deposition_result(v)
    np.testing.assert_allclose(direct.current_A,native.current_A,rtol=1e-12,atol=1e-24)
    np.testing.assert_allclose(direct.residual_jacobian_S.toarray(),
        m.deposition_residual_jacobian(native).toarray(),rtol=1e-12,atol=1e-30)
    assert not np.any(direct.action.charge_C_per_event[g.blocked_columns])
    np.testing.assert_allclose(np.bincount(b._slots,weights=out.source.area_m2,
                               minlength=area.size),area.ravel(),rtol=1e-12,atol=0.)
    np.testing.assert_allclose(out.source.area_m2.sum(),gaps*.0048*m.depth,rtol=1e-12)
    for patch in out.source.patches:
        assert patch.bounds_uv_m[1]<=.0024+1e-15 or patch.bounds_uv_m[0]>=.0036-1e-15
    for result in (full,structured):
        np.testing.assert_allclose(result.physical_output.input_event_rate_Hz,
            out.source.area_m2*m.local_flux_Hz_cm2[b._slots%m.nx]*1e4,rtol=1e-12)


@pytest.mark.parametrize("mode",MODES)
def test_fractional_spacer_split_trajectory(mode):
    a,b=model(),model()
    native=SplitEQSSolver(a)
    modular=SplitEQSSolver(b,experimental_delta_mode=mode)
    sa,sb=(SplitVoltageState.from_reference(m.initial_state()) for m in (a,b))
    dt=TAU_S/10
    for i,flux in enumerate((.25,0.,.5)):
        for m in (a,b):
            m.apply_operations(hv_scale=1.,flux_scale=flux)
        ra,rb=native.step(sa,dt),modular.step(sb,dt,deposition_time_s=(i+1)*dt)
        compare_result(ra,rb)
        sa,sb=ra.state,rb.state


def test_obstructed_node_mask_is_not_silently_fractional():
    m=model(rule="node_mask")
    b=DeltaExecution(m)
    g=m.deposition_geometry
    assert b._planar._node_mask_strip and not b._fractional_strip
    assert np.any(g.blocked_columns & (g.patch_area_m2>0))
    np.testing.assert_allclose(np.bincount(b._slots,weights=b._planar.source.area_m2,
                               minlength=g.patch_area_m2.size),
        np.where(g.blocked_columns,0.,g.patch_area_m2).ravel(),rtol=1e-12,atol=0.)
