"""Three-mode ordinary 3D transient integration with native certification."""
import numpy as np
import pytest

from mrpc_sim.stage1_run.step_1_deposition.delta_execution import MODES
from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import DepositionError
from mrpc_sim.stage1_run.step_2_eqs_evolution.eqs_solver import newton_current_balanced
from test_planar_eqs_verification import planar_model, TAU_S


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("gap_cells", [1,2])
def test_three_mode_ordinary_3d_trajectory(mode,gap_cells,monkeypatch):
    native, modular = (planar_model("3D",gap_cells,active=True) for _ in range(2))
    modular.enable_experimental_delta_mode(mode)
    binding = modular._experimental_delta_binding[1]
    original = binding.evaluate
    records = []
    t = 0.
    def trace(voltage,**kwargs):
        assert isinstance(voltage,np.ndarray)
        assert kwargs["mode"]==mode and kwargs["state_kind"]=="trial"
        assert kwargs["time_s"]==t
        records.append((kwargs["state_id"],kwargs["with_jacobian"]))
        out = original(voltage,**kwargs)
        assert (out.residual_jacobian_S is not None)==kwargs["with_jacobian"]
        if mode=="full":
            assert out.profile_assembly is not None
        elif mode=="delta_structured":
            assert out.physical_output is not None and out.profile_assembly is None
        else:
            assert out.physical_output is None
        return out
    monkeypatch.setattr(binding,"evaluate",trace)
    a,b = native.initial_state(),modular.initial_state()
    for hv,flux in ((1.,.25),(1.,1.),(1.,0.),(.5,.5)):
        a=native.apply_operations(hv_scale=hv,flux_scale=flux,potential_V=a)
        b=modular.apply_operations(hv_scale=hv,flux_scale=flux,potential_V=b)
        for dt in (TAU_S/20,TAU_S/10):
            old_b=b.copy()
            t+=dt
            before=len(records)
            a=native.implicit_step(a,dt)
            b=modular.implicit_step(b,dt,deposition_time_s=t)
            assert modular._experimental_delta_binding[1] is binding
            assert (len(records)>before)==bool(flux)
            np.testing.assert_allclose(b,a,rtol=1e-10,atol=1e-7)
            np.testing.assert_array_equal(b[modular.fixed_idx],modular.fixed_V)
            np.testing.assert_allclose(modular.gap_effective_fields(b),
                native.gap_effective_fields(a),rtol=1e-9,atol=1e-4)
            dep=modular.deposition_result(b)
            vf=b[modular.free_idx]
            matrix=modular.Cff/dt+modular.Gff
            rhs=modular.Cff@old_b[modular.free_idx]/dt-modular.Gfb@modular.fixed_V
            current=dep.current_A[modular.free_idx]
            residual=matrix@vf-rhs-current
            assert newton_current_balanced(matrix,vf,rhs,current,residual)
            assert abs(np.sum(dep.current_A))<=1e-12*np.sum(np.abs(dep.current_A))+1e-24
    assert len({key for key,_ in records})==len(records)
    assert {jac for _,jac in records}=={True,False}


@pytest.mark.parametrize("mode", MODES)
def test_three_mode_ordinary_report_routing_and_disable(mode,monkeypatch):
    m=planar_model("3D",1,active=True)
    m.enable_experimental_delta_mode(mode)
    v=m.initial_state()
    dt=TAU_S/10
    def forbidden(*args,**kwargs):
        raise AssertionError("native numerical deposition called by opted-in solver")
    with monkeypatch.context() as patch:
        for name in ("_local_deposition_terms","_local_deposition_current",
                     "_local_source_jacobian","deposition_result","deposition_residual_jacobian"):
            patch.setattr(m,name,forbidden)
        report=m.implicit_step_report(v,dt,deposition_time_s=dt)
    native=planar_model("3D",1,active=True).implicit_step(v,dt)
    # The report API returns the same accepted voltage as the array API.
    np.testing.assert_allclose(report.potential_V,native,rtol=1e-10,atol=1e-7)
    m.disable_experimental_delta_mode()
    assert m._experimental_delta_binding is None
    np.testing.assert_allclose(m.implicit_step(v,dt),native,rtol=1e-10,atol=1e-7)


@pytest.mark.parametrize("mode", MODES)
def test_three_mode_ordinary_validation(mode):
    m=planar_model("3D",1,active=True)
    m.enable_experimental_delta_mode(mode)
    v=m.initial_state()
    for t in (None,True,np.nan,-1.):
        with pytest.raises(ValueError,match="deposition_time_s"):
            m.implicit_step(v,TAU_S/10,deposition_time_s=t)
    m.apply_operations(hv_scale=1.,flux_scale=0.)
    m.cfg["deposition"]={"backend":"local_gap_column_qE_gaussian_species_spread"}
    with pytest.raises(DepositionError,match="zero-spread"):
        m.implicit_step(v,TAU_S/10,deposition_time_s=0.)


def test_three_mode_ordinary_rejects_unknown_mode():
    m=planar_model("3D",1,active=True)
    with pytest.raises(ValueError,match="unknown experimental"):
        m.enable_experimental_delta_mode("unknown")
    assert m._experimental_delta_binding is None


@pytest.mark.parametrize("mode", MODES)
def test_three_mode_zero_hv_passive_shortcut(mode,monkeypatch):
    m=planar_model("3D",1,active=True)
    m.apply_operations(hv_scale=0.,flux_scale=0.)
    m.enable_experimental_delta_mode(mode)
    v=m.initial_state()
    def forbidden(*args,**kwargs):
        raise AssertionError("zero RHS shortcut must not evaluate deposition or factor")
    monkeypatch.setattr(m._experimental_delta_binding[1],"evaluate",forbidden)
    monkeypatch.setattr(m,"_step_factor_for_dt",forbidden)
    report=m.implicit_step_report(v,TAU_S/10,deposition_time_s=TAU_S/10)
    np.testing.assert_array_equal(report.potential_V,v)
    assert report.diagnostics["zero_rhs_shortcut"]
    assert not report.diagnostics["factorization_rebuilt"]


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("strategy", ["base_preconditioned_gmres","base_ilu_gmres"])
def test_three_mode_preserves_3d_preconditioner_strategy(mode,strategy):
    native, modular = (planar_model("3D",1,active=True) for _ in range(2))
    for m in (native,modular):
        m.cfg["temporal3d"]["newton"]={"linear_solver":strategy,
                                      "gmres_rtol":1e-12,"ilu_gmres_rtol":1e-12}
    modular.enable_experimental_delta_mode(mode)
    a,b=native.initial_state(),modular.initial_state()
    dt=TAU_S/10
    for i in range(2):
        a=native.implicit_step(a,dt)
        old=b.copy()
        report=modular.implicit_step_report(b,dt,deposition_time_s=(i+1)*dt)
        b=report.potential_V
        assert report.diagnostics["linear_solver"]==strategy
        np.testing.assert_allclose(b,a,rtol=1e-10,atol=1e-7)
        dep=modular.deposition_result(b)
        vf=b[modular.free_idx]
        matrix=modular.Cff/dt+modular.Gff
        rhs=modular.Cff@old[modular.free_idx]/dt-modular.Gfb@modular.fixed_V
        current=dep.current_A[modular.free_idx]
        assert newton_current_balanced(matrix,vf,rhs,current,matrix@vf-rhs-current)
