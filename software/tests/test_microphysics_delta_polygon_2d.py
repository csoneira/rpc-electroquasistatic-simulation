"""Fractional polygon and side-closure support using resolved x-z geometry."""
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


@pytest.mark.parametrize("reverse",[False,True])
@pytest.mark.parametrize("bounds,expected",[
    ((0.,4.,0.,2.),(0.,4.)),
    ((0.,4.,1.,2.),(1.,3.)),
    ((1.5,2.5,1.,2.),(1.5,2.5)),
    ((0.,4.,2.,3.),None),
])
def test_polygon_projection_clips_actual_vertices(reverse,bounds,expected):
    vertices=[(0.,0.),(4.,0.),(2.,2.)]
    if reverse:
        vertices.reverse()
    region={"bounds_uz_m":bounds,"geometry":{"type":"convex_polygon",
        "vertices_m":vertices}}
    assert projected_spacer_shadow_2d(region)==expected


def test_nonconvex_descriptor_rejected():
    with pytest.raises(DepositionError,match="invalid convex"):
        projected_spacer_shadow_2d({"bounds_uz_m":(0.,4.,0.,4.),
            "geometry":{"type":"convex_polygon",
                "vertices_m":[(0.,0.),(4.,0.),(1.,1.),(4.,4.),(0.,4.)]}})


def model(gaps=1,reverse=False,closure=.5,*,offset=0.,spacer=True):
    spec=planar_spec("2D",2,active=True)
    spec.cfg["geometry"].update(n_gaps=gaps,stagger_offsets_mm=[0.]*gaps,
        spacer_center_offsets_mm_by_gap=[[offset] for _ in range(gaps)],
        side_closure_width_mm=closure,spacer_width_mm=1.2 if spacer else 0.,
        disk_profile="trapezoid" if spacer else "flat",
        disk_bottom_width_mm=(.6 if reverse else 1.2) if spacer else 0.,
        disk_top_width_mm=(1.2 if reverse else .6) if spacer else 0.)
    spec.cfg["world"]["z_max_mm"]=2.+3.*gaps
    spec.cfg["electrical"]["plate_resistivity_ohm_cm"]=[RHO_OHM_CM]*(gaps+1)
    spec.cfg["temporal2d"]["mesh"]["deposition_patch_rule"]="fractional"
    spec.cfg["irradiation"]={"profile":"gaussian","normalization":"mean",
                            "parameters":{"center_mm":2.,"sigma_mm":1.}}
    return build_model(spec)


def check_model(m,expected_width,shadows):
    b=DeltaExecution(m)
    g=m.deposition_geometry
    for support in b._planar._supports:
        np.testing.assert_allclose(sorted(support.blocked_x_intervals_m),
            sorted(shadows),rtol=0.,atol=1e-15)
    np.testing.assert_allclose(b._planar.source.area_m2.sum(),
        m.n_gaps*expected_width*m.depth,rtol=1e-12)
    np.testing.assert_allclose(np.bincount(b._slots,
        weights=b._planar.source.area_m2,minlength=g.patch_area_m2.size),
        g.patch_area_m2.ravel(),rtol=1e-12,atol=0.)
    for patch in b._planar.source.patches:
        lo,hi=patch.bounds_uv_m[:2]
        for x,y in shadows:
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


@pytest.mark.parametrize("gaps",[1,2])
@pytest.mark.parametrize("reverse",[False,True])
@pytest.mark.parametrize("closure",[0.,.5])
def test_trapezoid_native_equivalence(gaps,reverse,closure):
    shadows=[(.0024,.0036)]
    if closure:
        shadows.extend([(0.,.0005),(.0055,.006)])
    check_model(model(gaps,reverse,closure),.0048-2*closure*1e-3,shadows)


def test_overlapping_closure_and_spacer_shadows_counted_once():
    check_model(model(offset=-2.2),.0041,
                [(0.,.0005),(.0002,.0014),(.0055,.006)])


def test_side_closures_without_spacers():
    check_model(model(spacer=False),.005,
                [(0.,.0005),(.0055,.006)])


@pytest.mark.parametrize("mode",MODES)
def test_polygon_closure_split_trajectory(mode):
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
