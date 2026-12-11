"""Initialization and setpoint updates expose only their own measured diagnostics."""
import numpy as np
import pytest

from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import SlowRPCSimulation
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitVoltageState
from test_planar_eqs_verification import planar_model, planar_spec


def _equal_state(a, b):
    if isinstance(a, SplitVoltageState):
        assert isinstance(b, SplitVoltageState)
        np.testing.assert_array_equal(a.reference_V, b.reference_V)
        np.testing.assert_array_equal(a.correction_V, b.correction_V)
    else:
        np.testing.assert_array_equal(a, b)


@pytest.mark.parametrize("dimension", ["2D", "3D"])
@pytest.mark.parametrize("representation", ["absolute", "split"])
def test_boundary_reports_match_state_only_api(dimension, representation):
    model = planar_model(dimension, 2)
    if representation == "split":
        expected = model.initial_split_state()
        report = model.initial_split_state_report()
    else:
        expected = model.initial_state()
        report = model.initial_state_report()
    _equal_state(expected, report.state)
    initial_diagnostics = dict(report.diagnostics)
    assert "initial_free_charge_residual_inf_C" in initial_diagnostics
    with pytest.raises(TypeError):
        report.diagnostics["initial_free_charge_certified"] = False

    off = model.apply_operations_report(hv_scale=0., flux_scale=0., potential_V=report.state)
    assert off.state is not None
    off_diagnostics = dict(off.diagnostics)
    assert "hv_jump_free_charge_residual_inf_C" in off_diagnostics
    expected_on = model.apply_operations(hv_scale=1., flux_scale=0., potential_V=off.state)
    model.apply_operations(hv_scale=0., flux_scale=0.)
    on = model.apply_operations_report(hv_scale=1., flux_scale=0., potential_V=off.state)
    _equal_state(expected_on, on.state)
    setpoints = model.apply_operations_report(hv_scale=1., flux_scale=0.)
    assert setpoints.state is None
    assert not any(key.startswith(("initial_", "hv_jump_", "realized_hv_jump_"))
                   for key in setpoints.diagnostics)
    assert dict(report.diagnostics) == initial_diagnostics
    assert dict(off.diagnostics) == off_diagnostics
    assert not hasattr(model, "_last_operation_timing")


@pytest.mark.parametrize("dimension", ["2D", "3D"])
@pytest.mark.parametrize("representation", ["absolute", "split"])
def test_supplied_state_does_not_claim_electrostatic_initialization(dimension, representation, monkeypatch):
    point = planar_spec(dimension, 2)
    point.cfg[f"temporal{dimension.lower()}"]["newton"] = {
        "potential_representation": representation,
    }
    simulation = SlowRPCSimulation(point)
    if representation == "split":
        supplied = simulation.model.initial_split_state()
    else:
        supplied = simulation.model.initial_state()

    def forbidden(*args, **kwargs):
        raise AssertionError("supplied state must not be reinitialized")

    monkeypatch.setattr(simulation.model, "initial_state_report", forbidden)
    monkeypatch.setattr(simulation.model, "initial_split_state_report", forbidden)
    events = []
    result = simulation.run_transient(end_time_s=0., initial_potential_V=supplied,
                                      timing_callback=events.append)
    event = next(e for e in events if e["event"] == "initialize_state")
    assert event["status"] == "provided"
    assert event["details"] == {
        "unknowns": simulation.model.N, "initialization_mode": "supplied_state",
    }
    if representation == "split":
        np.testing.assert_array_equal(result.potential_reference_V, supplied.reference_V)
        np.testing.assert_array_equal(result.potential_correction_V, supplied.correction_V)
    else:
        np.testing.assert_array_equal(result.V, supplied)
