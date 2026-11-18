from collections.abc import Mapping
from pathlib import Path
import sys

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "software" / "src"))

from mrpc_sim.proposal.plan import build_proposal_plan, limit_proposal_plan_steps
from mrpc_sim.shared.run_contracts import EquilibriumStop, FixedTimeStop, StepCountStop


CATALOG = REPO / "configs" / "specific" / "proposals"


def test_step_limit_preserves_proposal_schedule_and_requests_final_state_only():
    plan = build_proposal_plan(
        CATALOG, "carboni_high_rate", abstract_experiment_ids={"closed_rpc_external_feed_2d"}
    )
    limited = limit_proposal_plan_steps(plan, 1)

    assert isinstance(limited.stop_policy, StepCountStop)
    assert limited.stop_policy.max_steps == 1
    assert limited.stop_policy.max_time_s == plan.stop_policy.end_time_s
    assert limited.recording_policy.snapshot_times_s == ()
    assert limited.recording_policy == plan.recording_policy.__class__(
        record_potential_history=plan.recording_policy.record_potential_history,
        record_gap_field_history=plan.recording_policy.record_gap_field_history,
        record_current_density_history=plan.recording_policy.record_current_density_history,
        record_stationary_residual_history=plan.recording_policy.record_stationary_residual_history,
        snapshot_times_s=(),
    )
    schedules = plan.operation_schedule
    assert isinstance(schedules, Mapping)
    expected_times = (10.0, 100.0, 1000.0, 10000.0)
    assert all(
        tuple(event.time_s for event in schedule.events) == expected_times
        for schedule in schedules.values()
    )
    assert limited.operation_schedule == plan.operation_schedule
    assert isinstance(plan.stop_policy, FixedTimeStop)
    assert plan.stop_policy.end_time_s == 11000.0


def test_step_limit_uses_equilibrium_max_time_as_safety_horizon():
    plan = build_proposal_plan(
        CATALOG, "lippmann_riegler", abstract_experiment_ids={"planar_2d"}
    )
    assert isinstance(plan.stop_policy, EquilibriumStop)
    assert limit_proposal_plan_steps(plan).stop_policy.max_time_s == plan.stop_policy.max_time_s


@pytest.mark.parametrize("steps", [-1, 1.5, True])
def test_step_limit_rejects_invalid_counts(steps):
    plan = build_proposal_plan(
        CATALOG, "carboni_high_rate", abstract_experiment_ids={"closed_rpc_external_feed_2d"}
    )
    with pytest.raises(ValueError, match="non-negative integer"):
        limit_proposal_plan_steps(plan, steps)
