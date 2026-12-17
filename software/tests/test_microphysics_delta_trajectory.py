"""Three equivalent delta paths through actual split EQS trajectories."""
import numpy as np
import pytest

from mrpc_sim.stage1_run.step_1_deposition.delta_execution import MODES
from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import DepositionError
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import (
    SplitEQSSolver, SplitVoltageState,
)
from test_planar_eqs_verification import planar_model, TAU_S
from test_microphysics_split_integration import compare_result


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("dimension",["2D","3D"])
def test_delta_mode_transient_stationary_trajectory(mode, monkeypatch,dimension):
    a,b = (planar_model(dimension,1,active=True) for _ in range(2))
    native = SplitEQSSolver(a)
    modular = SplitEQSSolver(b,experimental_delta_mode=mode)
    sa = SplitVoltageState.from_reference(a.initial_state())
    sb = SplitVoltageState.from_reference(b.initial_state())
    records = []
    original = modular._delta_execution.evaluate

    def trace(state, **kwargs):
        assert isinstance(state,SplitVoltageState)
        assert kwargs["mode"]==mode and kwargs["state_kind"]=="trial"
        assert kwargs["time_s"]==t
        records.append((kwargs["state_id"],kwargs["with_jacobian"]))
        out = original(state,**kwargs)
        assert (out.residual_jacobian_S is not None)==kwargs["with_jacobian"]
        if mode=="full":
            assert out.profile_assembly is not None
        if mode=="delta_structured":
            assert out.physical_output is not None and out.profile_assembly is None
        if mode=="delta_direct":
            assert out.physical_output is None
        return out

    monkeypatch.setattr(modular._delta_execution,"evaluate",trace)
    t = 0.
    for flux,dt in ((.25,TAU_S/20),(1.,TAU_S/10),(0.,TAU_S/20),(.5,TAU_S/10)):
        a.apply_operations(hv_scale=1.,flux_scale=flux)
        b.apply_operations(hv_scale=1.,flux_scale=flux)
        t += dt
        ra,rb = native.step(sa,dt),modular.step(sb,dt,deposition_time_s=t)
        compare_result(ra,rb)
        sa,sb = ra.state,rb.state
        np.testing.assert_array_equal(sb.reference_V[b.fixed_idx],b.fixed_V)
        assert not np.any(sb.correction_V[b.fixed_idx])
        np.testing.assert_allclose(modular.fields(sb),native.fields(sa),
                                   rtol=1e-9,atol=1e-4)
        independently = b.deposition_from_gap_fields(modular.fields(sb)).current_A
        np.testing.assert_allclose(rb.deposition_current_A,independently,
                                   rtol=1e-12,atol=1e-24)
    ra,rb = native.solve_stationary(sa),modular.solve_stationary(sb,deposition_time_s=t)
    compare_result(ra,rb)
    independently = b.deposition_from_gap_fields(modular.fields(rb.state)).current_A
    np.testing.assert_allclose(rb.deposition_current_A,independently,
                               rtol=1e-12,atol=1e-24)
    assert len({key for key,_ in records})==len(records)
    assert {jac for _,jac in records}=={True,False}


@pytest.mark.parametrize("mode", MODES)
def test_delta_mode_stationary_retains_native_structural_kernels(mode,monkeypatch):
    m = planar_model("3D",1,active=True)
    solver = SplitEQSSolver(m,experimental_delta_mode=mode)
    seed = SplitVoltageState.from_reference(m.initial_state())
    original = solver._deposition
    polarities = []
    def structure(state,structural_polarity=None):
        assert structural_polarity in (-1,1)
        polarities.append(structural_polarity)
        return original(state,structural_polarity)
    def forbidden(*args,**kwargs):
        raise AssertionError("native numerical Jacobian used by three-mode solver")
    monkeypatch.setattr(solver,"_deposition",structure)
    monkeypatch.setattr(m,"deposition_residual_jacobian",forbidden)
    result = solver.solve_stationary(seed,deposition_time_s=0.)
    assert result.max_normalized_current_error<=1.
    assert polarities==[-1,1]


def test_delta_mode_rejects_ambiguous_activation_and_unsupported_support():
    m = planar_model("3D",1,active=True)
    with pytest.raises(ValueError,match="choose either"):
        SplitEQSSolver(m,experimental_local_action=True,experimental_delta_mode="full")
    with pytest.raises(ValueError,match="unknown experimental"):
        SplitEQSSolver(m,experimental_delta_mode="unknown")
    unsupported=planar_model("2D",1,active=True)
    unsupported.cfg["deposition"]={"backend":"local_gap_column_qE_gaussian_species_spread"}
    with pytest.raises(DepositionError,match="zero-spread"):
        SplitEQSSolver(unsupported,experimental_delta_mode="full")


@pytest.mark.parametrize("mode", MODES)
def test_delta_mode_requires_explicit_time_and_rejects_unimplemented_continuation(mode):
    m = planar_model("3D",1,active=True)
    solver = SplitEQSSolver(m,experimental_delta_mode=mode)
    seed = SplitVoltageState.from_reference(m.initial_state())
    for t in (None,True,np.nan,-1.):
        with pytest.raises(ValueError,match="deposition_time_s"):
            solver.step(seed,TAU_S/20,deposition_time_s=t)
    with pytest.raises(ValueError,match="continuation is not yet supported"):
        solver.continue_stationary(seed,dt_s=TAU_S/20,max_steps=2,deposition_time_s=0.)
    m.apply_operations(hv_scale=.5,flux_scale=.5)
    with pytest.raises(ValueError,match="unchanged prescribed voltages"):
        solver.step(seed,TAU_S/20,deposition_time_s=TAU_S/20)
