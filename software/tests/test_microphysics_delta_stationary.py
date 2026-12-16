"""Three-mode ordinary stationary integration, independent native certificate."""
import numpy as np
import pytest

from mrpc_sim.stage1_run.step_1_deposition.delta_execution import DeltaExecution, MODES
from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import DepositionError
from mrpc_sim.stage1_run.step_2_eqs_evolution.eqs_solver import (
    solve_stationary_eqs, newton_current_balanced,
)
from test_planar_eqs_verification import planar_model


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("flux", [0., .5, 1.])
@pytest.mark.parametrize("dimension",["2D","3D"])
def test_delta_stationary_matches_native(mode, flux, dimension):
    m = planar_model(dimension,1,active=True)
    m.apply_operations(hv_scale=1.,flux_scale=flux)
    seed = m.initial_state()
    native = solve_stationary_eqs(m,seed)
    result = solve_stationary_eqs(m,seed,experimental_delta_mode=mode,
                                 deposition_time_s=.125)
    v = result.potential_V
    np.testing.assert_allclose(v,native.potential_V,rtol=1e-10,atol=1e-7)
    np.testing.assert_array_equal(v[m.fixed_idx],m.fixed_V)
    np.testing.assert_allclose(m.gap_effective_fields(v),
                               m.gap_effective_fields(native.potential_V),
                               rtol=1e-9,atol=1e-4)
    dep = m.deposition_result(v)
    vf = v[m.free_idx]
    rhs = -(m.Gfb @ m.fixed_V)
    current = dep.current_A[m.free_idx]
    residual = m.Gff @ vf-rhs-current
    assert newton_current_balanced(m.Gff,vf,rhs,current,residual)
    assert abs(np.sum(dep.current_A))<=1e-12*np.sum(np.abs(dep.current_A))+1e-24


@pytest.mark.parametrize("mode", MODES)
def test_delta_stationary_routes_and_preserves_structural_kernels(mode,monkeypatch):
    m = planar_model("3D",1,active=True)
    seed = m.initial_state()
    original = DeltaExecution.evaluate
    native = m.deposition_result
    records,polarities = [],[]

    def trace(binding,voltage,**kwargs):
        assert isinstance(voltage,np.ndarray)
        assert kwargs["mode"]==mode and kwargs["state_kind"]=="trial"
        assert kwargs["time_s"]==.125
        records.append((kwargs["state_id"],kwargs["with_jacobian"]))
        out = original(binding,voltage,**kwargs)
        assert (out.residual_jacobian_S is not None)==kwargs["with_jacobian"]
        if mode=="full":
            assert out.profile_assembly is not None
        elif mode=="delta_structured":
            assert out.physical_output is not None and out.profile_assembly is None
        else:
            assert out.physical_output is None
        return out

    def structure(state,*,structural_polarity=None):
        assert structural_polarity in (-1,1)
        polarities.append(structural_polarity)
        return native(state,structural_polarity=structural_polarity)

    def forbidden(*args,**kwargs):
        raise AssertionError("native numerical Jacobian used by three-mode solve")

    monkeypatch.setattr(DeltaExecution,"evaluate",trace)
    monkeypatch.setattr(m,"deposition_result",structure)
    monkeypatch.setattr(m,"deposition_residual_jacobian",forbidden)
    for _ in range(2):
        solve_stationary_eqs(m,seed,experimental_delta_mode=mode,deposition_time_s=.125)
    assert polarities==[-1,1,-1,1]
    assert len({key for key,_ in records})==len(records)
    assert {jac for _,jac in records}=={True,False}


@pytest.mark.parametrize("mode", MODES)
def test_delta_stationary_rejects_invalid_activation_time_and_support(mode):
    m = planar_model("3D",1,active=True)
    for t in (None,True,np.nan,-1.):
        with pytest.raises(ValueError,match="deposition_time_s"):
            solve_stationary_eqs(m,experimental_delta_mode=mode,deposition_time_s=t)
    with pytest.raises(ValueError,match="choose either"):
        solve_stationary_eqs(m,experimental_local_action=True,experimental_delta_mode=mode,
                             deposition_time_s=0.)
    with pytest.raises(ValueError,match="unknown experimental"):
        solve_stationary_eqs(m,experimental_delta_mode="unknown",deposition_time_s=0.)
    unsupported=planar_model("2D",1,active=True)
    unsupported.cfg["deposition"]={"backend":"local_gap_column_qE_gaussian_species_spread"}
    with pytest.raises(DepositionError,match="zero-spread"):
        solve_stationary_eqs(unsupported,experimental_delta_mode=mode,deposition_time_s=0.)
