"""Regression tests for the independently reproduced RPC-083 contract defects."""
import pytest
from mrpc_sim.proposal.plan import stop_policy_from_definition
from mrpc_sim.shared.run_contracts import EquilibriumStop
from mrpc_sim.shared.operations import (
    OperationEvent, OperationSchedule, PotentialEquilibriumCriterion,
    operation_schedule_from_definition,
)


@pytest.mark.parametrize("value", [2.9, 2.0, float("nan"), float("inf"), True, 0, -1, "2", None])
def test_equilibrium_consecutive_steps_must_be_positive_integer(value):
    with pytest.raises(ValueError, match="positive integer"):
        EquilibriumStop(consecutive_steps=value)
    with pytest.raises(ValueError, match="positive integer"):
        stop_policy_from_definition({"stop": {"mode": "equilibrium", "consecutive_steps": value}})


@pytest.mark.parametrize("mode,fields", [
    ("fixed_time", {"end_time_s": 1}),
    ("equilibrium", {"consecutive_steps": 3}),
    ("wall_clock", {"max_wall_time_s": 1}),
])
def test_stop_policy_rejects_unknown_mode_specific_keys(mode, fields):
    assert stop_policy_from_definition({"stop": {"mode": mode, **fields}}) is not None
    with pytest.raises(ValueError, match="unknown .* stop keys"):
        stop_policy_from_definition({"stop": {"mode": mode, **fields, "typo": 1}})


def test_operation_schedule_round_trip_preserves_unchanged_setpoints():
    schedule = OperationSchedule(
        events=(OperationEvent(1, hv_scale=0), OperationEvent(2, flux_scale=0),
                OperationEvent(3, hv_scale=1, flux_scale=1)),
        initial_hv_scale=0.5, initial_flux_scale=0.25,
        equilibrium_hv_off=PotentialEquilibriumCriterion(2, 0.01),
        equilibrium_stop_after_hv_off=PotentialEquilibriumCriterion(3, 0.02),
    )
    raw = schedule.as_dict()
    assert raw["events"][0]["flux_scale"] is None
    assert raw["events"][1]["hv_scale"] is None
    assert operation_schedule_from_definition(raw) == schedule
    assert operation_schedule_from_definition(raw).as_dict() == raw
    with pytest.raises(ValueError, match="must change HV and/or flux"):
        operation_schedule_from_definition({"events": [{"time_s": 1, "hv_scale": None, "flux_scale": None}]})
