"""Fixed-reference split stability policies and restart-only epoch persistence."""
from types import SimpleNamespace

import numpy as np
import pytest

from mrpc_sim.shared.operations import OperationEvent, OperationSchedule, PotentialEquilibriumCriterion
from mrpc_sim.shared.recording import RecordingPolicy
from mrpc_sim.shared.run_contracts import EquilibriumStop, FixedTimeStop, WallClockStop
from mrpc_sim.stage1_run.step_2_eqs_evolution import simulation
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitEQSSolver, SplitVoltageState
from mrpc_sim.storage.result_store import load_wall_clock_resume_state, save_point_result
from test_planar_eqs_verification import planar_spec


DT = 2.0**-10
RATE = 2.0**-50
TOL = RATE * DT / 2


def _setup(dimension, monkeypatch, buffer="memory"):
    point = planar_spec(dimension, 1)
    temporal = point.cfg[f"temporal{dimension.lower()}"]
    temporal["newton"] = {"potential_representation": "split"}
    temporal["adaptive_time"] = dict(dt_initial_s=DT, dt_min_s=DT, dt_max_s=DT)
    point.cfg["storage"] = {"potential_history_buffer": buffer}
    # Imposed binary-exact advancement: isolate stopping policy rather than
    # claim this prescribed trajectory solves the EQS equations.
    def step(self, state, dt, **kwargs):
        corr = state.correction_V.copy()
        nodes = np.unique(self.geometry.upper_nodes)
        corr[nodes] += RATE * dt
        return SimpleNamespace(state=SplitVoltageState(state.reference_V, corr), iterations=1,
                               timing_details=lambda: {"nonlinear_iterations": 1})
    monkeypatch.setattr(SplitEQSSolver, "step", step)
    monkeypatch.setattr(SplitEQSSolver, "stationary_residual_inf_A", lambda *_: 0.)
    return point


def _stop():
    return EquilibriumStop(max_time_s=4*DT, consecutive_steps=1,
                           stability_window_s=2*DT, stability_atol_V=TOL)


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_split_equilibrium_cannot_certify_rounded_voltage_history(dimension, monkeypatch):
    point = _setup(dimension, monkeypatch)
    result = simulation.execute_point(point, _stop(),
                                      recording_policy=RecordingPolicy.full_state_history())
    assert result.stop_reason == "max_time_reached"
    assert not result.completed
    assert result.end_time_s == 4*DT
    np.testing.assert_array_equal(result.potential_history_V,
                                  np.broadcast_to(result.V, result.potential_history_V.shape))
    assert np.max(result.potential_correction_V) == pytest.approx(4*DT*RATE, rel=1e-14, abs=0.)


@pytest.mark.parametrize("mode", ["hv_off", "stop_after_off"])
def test_split_operation_stability_uses_corrections(mode, monkeypatch):
    point = _setup("2D", monkeypatch)
    cutoff = PotentialEquilibriumCriterion(2*DT, TOL/6000.)
    policy = RecordingPolicy.full_state_history()
    if mode == "hv_off":
        schedule = OperationSchedule((), equilibrium_hv_off=cutoff)
        seed = None
    else:
        schedule = OperationSchedule((OperationEvent(DT, hv_scale=0.),),
                                     initial_flux_scale=0.,
                                     equilibrium_stop_after_hv_off=cutoff)
        # Nonzero trapped free potentials after the capacitive HV jump;
        # do not confuse zero prescribed HV with zero interior potential.
        model = simulation.build_model(point)
        v = model.initial_state()
        v[model.free_idx] += 9000.
        seed = SplitVoltageState.from_reference(v)
    result = simulation.execute_point(point, FixedTimeStop(4*DT),
                                      recording_policy=policy,
                                      operation_schedule=schedule,
                                      initial_potential_V=seed)
    assert result.stop_reason == "fixed_time_reached"
    assert result.end_time_s == 4*DT
    assert len(result.applied_operation_events) == (0 if mode == "hv_off" else 1)


@pytest.mark.parametrize("buffer", ["memory", "disk"])
@pytest.mark.parametrize("operation", ["flux", "hv"])
def test_split_stability_epoch_restart_matches_uninterrupted(buffer, operation, monkeypatch, tmp_path):
    point = _setup("2D", monkeypatch, buffer)
    policy = RecordingPolicy.full_state_history()
    stop = _stop()
    # Test epoch reset with unchanged and changed reference; pre-event
    # correction history must not enter the post-event stability window.
    event = (OperationEvent(DT, flux_scale=0.) if operation == "flux"
             else OperationEvent(DT, hv_scale=0.9))
    schedule = OperationSchedule((event,))
    timer = [0.]
    monkeypatch.setattr(simulation, "perf_counter", lambda: timer[0])
    accepted = [0]
    def tick(event):
        if event["event"] == "solver_attempt" and event["status"] == "accepted":
            accepted[0] += 1
            if accepted[0] == 2:
                timer[0] = 2.
    partial = simulation.execute_point(point, WallClockStop(1., target_policy=stop),
        recording_policy=policy, operation_schedule=schedule, timing_callback=tick)
    assert partial.end_time_s == 2*DT
    assert partial.resume_checkpoint["version"] == 3
    assert partial.resume_checkpoint["stability_epoch_start_index"] == 2
    save_point_result(partial, tmp_path)
    checkpoint = load_wall_clock_resume_state(tmp_path, point, policy, schedule)
    corrections = checkpoint["stability_correction_history_V"]
    assert isinstance(corrections, np.memmap) == (buffer == "disk")
    assert corrections.shape == (2, partial.model.N)
    np.testing.assert_array_equal(corrections[-1], partial.potential_correction_V)
    resumed = simulation.execute_point(point, stop, recording_policy=policy,
        operation_schedule=schedule, resume_state=checkpoint)
    full = simulation.execute_point(point, stop, recording_policy=policy,
        operation_schedule=schedule)
    assert resumed.stop_reason == full.stop_reason == "max_time_reached"
    for name in ("times_s", "potential_reference_V", "potential_correction_V", "potential_history_V"):
        np.testing.assert_array_equal(getattr(resumed, name), getattr(full, name))
    legacy = dict(checkpoint, controller=dict(checkpoint["controller"], version=2))
    legacy.pop("stability_correction_history_V")
    with pytest.raises(ValueError, match="compatible correction epoch"):
        simulation.execute_point(point, stop, recording_policy=policy,
            operation_schedule=schedule, resume_state=legacy)


def test_correction_window_interpolates_boundary_and_includes_interior_extrema():
    times = [0.,1.,2.,3.]
    corrections = np.array([[0.,0.],[2e-18,0.],[-1e-18,0.],[1e-18,0.]])
    span = simulation._correction_window_span_V
    assert span(times, corrections, 0.5) == pytest.approx(3e-18, rel=1e-14, abs=0.)
    assert span(times, corrections, 1.5) == pytest.approx(2e-18, rel=1e-14, abs=0.)
    assert np.isinf(span(times, corrections, -0.5))


@pytest.mark.parametrize("mode", ["equilibrium", "hv_off", "stop_after_off"])
def test_stable_split_epoch_still_certifies(mode, monkeypatch):
    point = _setup("2D", monkeypatch)
    def stationary_step(self, state, dt, **kwargs):
        return SimpleNamespace(state=state, iterations=1,
                               timing_details=lambda: {"nonlinear_iterations": 1})
    monkeypatch.setattr(SplitEQSSolver, "step", stationary_step)
    policy = RecordingPolicy.full_state_history()
    criterion = PotentialEquilibriumCriterion(2*DT, TOL/6000.)
    schedule = None
    stop = FixedTimeStop(4*DT)
    if mode == "equilibrium":
        stop = _stop()
    elif mode == "hv_off":
        schedule = OperationSchedule((), equilibrium_hv_off=criterion)
    else:
        schedule = OperationSchedule((OperationEvent(DT, hv_scale=0.),),
            initial_flux_scale=0., equilibrium_stop_after_hv_off=criterion)
    result = simulation.execute_point(point, stop, recording_policy=policy,
                                      operation_schedule=schedule)
    assert result.completed
    if mode == "equilibrium":
        assert result.stop_reason == "equilibrium_reached"
        assert result.end_time_s == 2*DT
    elif mode == "hv_off":
        assert len(result.applied_operation_events) == 1
        assert result.applied_operation_events[0]["time_s"] == 2*DT
        assert result.applied_operation_events[0]["max_window_change_V"] == 0.
    else:
        assert result.stop_reason == "equilibrium_after_hv_off"
        assert result.end_time_s == 3*DT
