"""Circular 2D fractional support, physical projected intervals and native EQS."""
from dataclasses import replace

import numpy as np
import pytest

from mrpc_sim.stage1_run.step_1_deposition.delta_execution import DeltaExecution, MODES
from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import DepositionError
from mrpc_sim.stage1_run.step_1_deposition.step_04_optional_physical_kernel_assembly import (
    projected_spacer_shadow_2d,
)
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import build_model
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitEQSSolver, SplitVoltageState
from test_planar_eqs_verification import planar_spec, TAU_S, RHO_OHM_CM
from test_microphysics_delta_execution import compare
from test_microphysics_split_integration import compare_result


@pytest.mark.parametrize("bounds,expected",[
    ((-5.,5.,-5.,5.),(-5.,5.)),
    ((-5.,5.,3.,5.),(-4.,4.)),
    ((-2.,3.,3.,5.),(-2.,3.)),
    ((-5.,5.,5.,6.),None),
])
def test_circle_projection_clipped_bounds(bounds,expected):
    region={"bounds_uz_m":bounds,"geometry":{"type":"circle",
        "center_x_m":0.,"center_z_m":0.,"radius_m":5.}}
    assert projected_spacer_shadow_2d(region)==expected


def model(gaps,contact,rule="fractional"):
    spec=planar_spec("2D",2,active=True)
    spec.cfg["geometry"].update(n_gaps=gaps,stagger_offsets_mm=[0.]*gaps,
        spacer_center_offsets_mm_by_gap=[[-1.,1.] for _ in range(gaps)],
        fishing_line_diameter_mm=.8,fishing_line_contact_side=contact)
    spec.cfg["world"]["z_max_mm"]=2.+3.*gaps
    spec.cfg["electrical"]["plate_resistivity_ohm_cm"]=[RHO_OHM_CM]*(gaps+1)
    spec.cfg["temporal2d"]["mesh"]["deposition_patch_rule"]=rule
    spec.cfg["irradiation"]={"profile":"gaussian","normalization":"mean",
                            "parameters":{"center_mm":2.,"sigma_mm":1.}}
    return build_model(replace(spec,spacer_shape="fishing_line"))


@pytest.mark.parametrize("gaps",[1,2])
@pytest.mark.parametrize("contact",["center","lower","upper"])
def test_circular_spacer_native_equivalence(gaps,contact):
    m=model(gaps,contact)
    g=m.deposition_geometry
    b=DeltaExecution(m)
    assert len(b._planar._supports)==gaps
    for support in b._planar._supports:
        np.testing.assert_allclose(sorted(support.blocked_x_intervals_m),
            [[.0016,.0024],[.0036,.0044]],rtol=0.,atol=1e-15)
    np.testing.assert_allclose(b._planar.source.area_m2.sum(),
        gaps*.0044*m.depth,rtol=1e-12)
    np.testing.assert_allclose(np.bincount(b._slots,
        weights=b._planar.source.area_m2,minlength=g.patch_area_m2.size),
        g.patch_area_m2.ravel(),rtol=1e-12,atol=0.)
    for patch in b._planar.source.patches:
        lo,hi=patch.bounds_uv_m[:2]
        for x,y in ((.0016,.0024),(.0036,.0044)):
            assert min(hi,y)-max(lo,x)<=1e-15
    for flux in (0.,.5):
        m.apply_operations(hv_scale=.5,flux_scale=flux)
        v=np.full(m.N,1000.)
        v[g.upper_nodes.ravel()]+=np.resize([-200.,0.,200.],g.upper_nodes.size)
        v[m.fixed_idx]=m.fixed_V
        full,structured,direct=compare(b,v)
        native=m.deposition_result(v)
        np.testing.assert_allclose(direct.current_A,native.current_A,
            rtol=1e-12,atol=1e-24)
        np.testing.assert_allclose(direct.residual_jacobian_S.toarray(),
            m.deposition_residual_jacobian(native).toarray(),rtol=1e-12,atol=1e-30)
        for out in (full.physical_output,structured.physical_output):
            np.testing.assert_allclose(out.input_event_rate_Hz,
                out.source.area_m2*m.local_flux_Hz_cm2[b._slots%m.nx]*1e4,
                rtol=1e-12)


@pytest.mark.parametrize("mode",MODES)
def test_circular_spacer_split_trajectory(mode):
    a,b=model(1,"center"),model(1,"center")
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


def test_circular_node_mask_remains_distinct():
    m=model(1,"center",rule="node_mask")
    b=DeltaExecution(m)
    g=m.deposition_geometry
    assert b._planar._node_mask_strip and not b._fractional_strip
    np.testing.assert_allclose(np.bincount(b._slots,weights=b._planar.source.area_m2,
        minlength=g.patch_area_m2.size),np.where(g.blocked_columns,0.,g.patch_area_m2).ravel(),
        rtol=1e-12,atol=0.)


def test_nonpositive_circle_rejected():
    with pytest.raises(DepositionError,match="invalid circular"):
        projected_spacer_shadow_2d({"bounds_uz_m":(-1.,1.,-1.,1.),
            "geometry":{"type":"circle","center_x_m":0.,"center_z_m":0.,"radius_m":0.}})
