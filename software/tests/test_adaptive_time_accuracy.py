import numpy as np
import pytest

from mrpc_sim.shared.operations import OperationEvent, OperationSchedule
from mrpc_sim.shared.recording import RecordingPolicy
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import SlowRPCSimulation
from test_planar_eqs_verification import GAP_M, HV, INITIAL_GAS_V, TAU_S, planar_spec


def _simulation(dimension, dt, *, voltage_atol, fixed=True, active=False):
    spec = planar_spec(dimension, 2, active=active)
    spec.cfg[f"temporal{dimension.lower()}"]["adaptive_time"] = {
        "dt_min_s": dt if fixed else dt / 128,
        "dt_initial_s": dt,
        "dt_max_s": dt,
        "potential_atol_V": voltage_atol,
        "potential_rtol": 0.0,
    }
    return SlowRPCSimulation(spec)


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_driver_converges_at_first_order_and_hits_hv_event_exactly(dimension):
    event_time = 0.00314159
    schedule = OperationSchedule((OperationEvent(event_time, hv_scale=1.0),),
                                 initial_hv_scale=0.0)
    errors = []
    for steps_per_tau in (10, 20, 40):
        sim = _simulation(dimension, TAU_S / steps_per_tau, voltage_atol=100.0)
        end = event_time + 2 * TAU_S
        result = sim.run_transient(
            end_time_s=end, operation_schedule=schedule,
            recording_policy=RecordingPolicy.full_state_history(),
        )
        assert result.end_time_s == end
        assert result.applied_operation_events[0]["time_s"] == event_time
        at_event = np.flatnonzero(result.times_s == event_time)
        assert len(at_event) == 2  # Pre-step and post-step HV values.
        post_event = result.potential_history_V[at_event[-1]]
        np.testing.assert_allclose(sim.model.gap_effective_fields(post_event) * GAP_M,
                                   INITIAL_GAS_V, rtol=2e-11)
        expected = HV + (INITIAL_GAS_V - HV) * np.exp(-2)
        field = sim.model.gap_effective_fields(result.final_potential_V)
        errors.append(np.max(np.abs(field * GAP_M - expected)))
    assert 1.9 < errors[0] / errors[1] < 2.1
    assert 1.9 < errors[1] / errors[2] < 2.1


def test_temporal_error_rejects_minimum_timestep_and_retries_when_allowed():
    dt = TAU_S / 4
    with pytest.raises(RuntimeError, match="temporal error tolerance exceeded"):
        _simulation("2D", dt, voltage_atol=0.1).run_transient(end_time_s=dt)
    rows = []
    result = _simulation("2D", dt, voltage_atol=0.1, fixed=False).run_transient(
        end_time_s=dt, timing_callback=rows.append,
    )
    assert result.completed
    attempts = [row for row in rows if row["event"] == "solver_attempt"]
    assert attempts[0]["status"] == "rejected_temporal_error"
    assert all(row["details"]["normalized_temporal_error"] <= 1.0
               for row in attempts if row["status"] == "accepted")


@pytest.mark.parametrize("event", [
    OperationEvent(0.003, hv_scale=0.5),
    OperationEvent(0.003, flux_scale=0.0),
])
def test_equilibrium_requires_fresh_steps_after_operating_change(event, monkeypatch):
    from mrpc_sim.shared.run_contracts import EquilibriumStop
    from mrpc_sim.stage1_run.step_2_eqs_evolution import simulation

    sim = _simulation("2D", 0.001, voltage_atol=100.0, active=event.flux_scale is not None)
    monkeypatch.setattr(simulation, "stationary_residual_inf_A", lambda *_: 0.0)
    result = sim.run_transient(
        stop_policy=EquilibriumStop(max_time_s=0.01, consecutive_steps=2),
        operation_schedule=OperationSchedule((event,)),
    )
    assert result.applied_operation_events[0]["time_s"] == event.time_s
    assert result.stop_reason == "equilibrium_reached"
    assert result.end_time_s == pytest.approx(event.time_s + 0.002)


def test_equilibrium_waits_for_voltage_stability_even_when_current_check_passes(monkeypatch):
    from mrpc_sim.shared.run_contracts import EquilibriumStop
    from mrpc_sim.stage1_run.step_2_eqs_evolution import simulation

    sim = _simulation("2D", 0.001, voltage_atol=100.0)
    monkeypatch.setattr(simulation, "scaled_stationary_current_balance", lambda *a, **k: True)
    schedule = OperationSchedule((OperationEvent(0.002, hv_scale=1.0),), initial_hv_scale=0.0)
    result = sim.run_transient(
        stop_policy=EquilibriumStop(
            max_time_s=0.3, consecutive_steps=2, local_current_rtol=1e-3,
            stability_window_s=0.01, stability_atol_V=0.1,
        ),
        operation_schedule=schedule,
        recording_policy=RecordingPolicy.full_state_history(),
    )
    assert result.stop_reason == "equilibrium_reached"
    assert result.end_time_s > 0.1
    end = result.end_time_s
    span = simulation._potential_window_span_V(
        result.times_s, result.potential_history_V, end - 0.01,
    )
    assert span <= 0.1
    previous_span = simulation._potential_window_span_V(
        result.times_s[:-1], result.potential_history_V[:-1], end - 0.011,
    )
    assert previous_span > 0.1


def test_voltage_stability_checks_excursion_not_just_window_endpoints():
    from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import _potential_window_span_V

    assert _potential_window_span_V([0, 1, 2], np.array([[0.0], [1.0], [0.0]]), 0.0) == 1.0
