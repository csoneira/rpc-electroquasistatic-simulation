"""Matched multigap exact delta: independent gap charts and native action."""
import numpy as np
import pytest
from scipy.sparse import coo_matrix

from mrpc_sim.stage1_run.step_1_deposition.delta_execution import DeltaExecution, MODES
from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import DepositionError
from mrpc_sim.stage1_run.step_1_deposition.step_05_mandatory_physical_kernel import PhysicalPlanarKernel
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitEQSSolver, SplitVoltageState
from mrpc_sim.stage1_run.step_2_eqs_evolution.eqs_solver import solve_stationary_eqs, newton_current_balanced
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import build_model
from test_planar_eqs_verification import planar_spec, RHO_OHM_CM, TAU_S
from test_microphysics_delta_execution import compare
from test_microphysics_split_integration import compare_result


def model(dimension, gaps=2, *, gap_cells=1):
    spec=planar_spec(dimension,gap_cells,active=True)
    spec.cfg["geometry"].update(n_gaps=gaps,stagger_offsets_mm=[0.]*gaps)
    spec.cfg["world"]["z_max_mm"]=2.+3.*gaps
    spec.cfg["electrical"]["plate_resistivity_ohm_cm"]=[RHO_OHM_CM]*(gaps+1)
    if dimension=="2D":
        spec.cfg["irradiation"]={"profile":"gaussian","normalization":"mean",
                                "parameters":{"center_mm":2.,"sigma_mm":1.}}
    return build_model(spec)


@pytest.mark.parametrize("dimension",["2D","3D"])
@pytest.mark.parametrize("flux",[0.,.25,1.])
def test_multigap_mixed_fields(dimension,flux):
    m=model(dimension)
    m.apply_operations(hv_scale=.5,flux_scale=flux)
    g=m.deposition_geometry
    v=np.full(m.N,1000.)
    v[g.upper_nodes.ravel()]+=np.resize([-200.,0.,200.],g.upper_nodes.size)
    v[m.fixed_idx]=m.fixed_V
    b=DeltaExecution(m)
    full,structured,direct=compare(b,v)
    native=m.deposition_result(v)
    np.testing.assert_allclose(direct.current_A,native.current_A,rtol=1e-12,atol=1e-24)
    np.testing.assert_allclose(direct.residual_jacobian_S.toarray(),
        m.deposition_residual_jacobian(native).toarray(),rtol=1e-12,atol=1e-30)
    assert len(full.profile_assembly.gap_assemblies)==m.n_gaps
    out=full.physical_output
    assert len({p.chart.surface_id for p in out.source.patches})==m.n_gaps
    assert len({p.chart.surface_id for p in out.receiver.patches})==2*m.n_gaps
    lateral_flux=(m.local_flux_Hz_cm2 if dimension=="2D" else
                  np.full(m.nx*m.ny,m.flux_Hz_cm2))
    expected=(g.patch_area_m2.reshape(m.n_gaps,-1)*lateral_flux[None,:]*1e4).ravel()
    np.testing.assert_allclose(out.input_event_rate_Hz,expected[b._slots],rtol=1e-12)
    for k in (out.kernel.K_sigma_C_m2_per_event,
              structured.physical_output.kernel.K_sigma_C_m2_per_event):
        row,col=k.nonzero()
        assert np.array_equal(row%len(b._slots),col)
    for part in full.profile_assembly.gap_assemblies:
        for ledger in part.accounting.values():
            np.testing.assert_allclose(ledger.received_C_per_event,ledger.input_C_per_event,rtol=1e-12,atol=1e-30)
            np.testing.assert_array_equal(ledger.escaped_C_per_event,0.)
            np.testing.assert_allclose(ledger.unassigned_C_per_event,0.,atol=1e-24)


@pytest.mark.parametrize("dimension",["2D","3D"])
def test_multigap_split_subulp(dimension):
    m=model(dimension,3,gap_cells=2)
    ref=np.full(m.N,1000.)
    ref[m.fixed_idx]=m.fixed_V
    corr=np.zeros(m.N)
    corr[m.deposition_geometry.upper_nodes.ravel()]=1e-14
    corr[m.fixed_idx]=0.
    state=SplitVoltageState(ref,corr)
    b=DeltaExecution(m)
    full,_,direct=compare(b,state)
    assert np.any(direct.current_A)
    assert len(full.profile_assembly.gap_assemblies)==3


@pytest.mark.parametrize("dimension",["2D","3D"])
@pytest.mark.parametrize("mode",MODES)
def test_multigap_split_trajectory_and_stationary(dimension,mode):
    a,b=(model(dimension) for _ in range(2))
    native,modular=SplitEQSSolver(a),SplitEQSSolver(b,experimental_delta_mode=mode)
    sa,sb=(SplitVoltageState.from_reference(m.initial_state()) for m in (a,b))
    t=0.
    for flux in (.25,0.,.5):
        for m in (a,b):
            m.apply_operations(hv_scale=1.,flux_scale=flux)
        dt=TAU_S/10
        t+=dt
        ra,rb=native.step(sa,dt),modular.step(sb,dt,deposition_time_s=t)
        compare_result(ra,rb)
        sa,sb=ra.state,rb.state
    ra,rb=native.solve_stationary(sa),modular.solve_stationary(sb,deposition_time_s=t)
    compare_result(ra,rb)
    independently=b.deposition_from_gap_fields(modular.fields(rb.state)).current_A
    np.testing.assert_allclose(rb.deposition_current_A,independently,rtol=1e-12,atol=1e-24)


@pytest.mark.parametrize("dimension",["2D","3D"])
@pytest.mark.parametrize("mode",MODES)
def test_multigap_ordinary_step_and_stationary(dimension,mode):
    a,b=(model(dimension) for _ in range(2))
    b.enable_experimental_delta_mode(mode)
    va,vb=a.initial_state(),b.initial_state()
    dt=TAU_S/10
    for i,flux in enumerate((.25,0.,.5)):
        va=a.apply_operations(hv_scale=1.,flux_scale=flux,potential_V=va)
        vb=b.apply_operations(hv_scale=1.,flux_scale=flux,potential_V=vb)
        old=vb.copy()
        va=a.implicit_step(va,dt)
        vb=b.implicit_step(vb,dt,deposition_time_s=(i+1)*dt)
        np.testing.assert_allclose(vb,va,rtol=1e-10,atol=1e-7)
        dep=b.deposition_result(vb)
        vf=vb[b.free_idx]
        matrix=b.Cff/dt+b.Gff
        rhs=b.Cff@old[b.free_idx]/dt-b.Gfb@b.fixed_V
        current=dep.current_A[b.free_idx]
        assert newton_current_balanced(matrix,vf,rhs,current,matrix@vf-rhs-current)
    ra=solve_stationary_eqs(a,va)
    rb=solve_stationary_eqs(b,vb,experimental_delta_mode=mode,deposition_time_s=3*dt)
    np.testing.assert_allclose(rb.potential_V,ra.potential_V,rtol=1e-10,atol=1e-7)


@pytest.mark.parametrize("dimension",["2D","3D"])
def test_multigap_rejects_cross_gap_kernel(dimension):
    m=model(dimension)
    b=DeltaExecution(m)._planar
    n=len(b._slots)
    next_gap=b._gap_slices[1].start
    def provider(inp):
        k=coo_matrix(([1e-9],([next_gap],[0])),shape=(2*n,n)).tocsc()
        return PhysicalPlanarKernel(k,source=b.source,receiver=b.receiver,
            event_basis="incident_per_gap",provenance="invalid test",validity="test",
            state_id=inp.state.state_id)
    with pytest.raises(DepositionError,match="exact zero spread"):
        b.evaluate(m.initial_state(),time_s=0.,state_id="trial",state_kind="trial",provider=provider)
