from __future__ import annotations

from mrpc_analysis.shared.requirements import (
    FINAL_STATE_ONLY,
    TEMPORAL_FIELD_HISTORY,
    VOLTAGE_RELAXATION_HISTORY,
    OutputRequirements,
    merge_requirements,
)


def test_final_state_analysis_requests_no_large_history():
    policy = FINAL_STATE_ONLY.recording_policy()
    assert not policy.record_potential_history
    assert not policy.record_gap_field_history
    assert not policy.record_current_density_history
    assert not policy.record_stationary_residual_history


def test_analysis_requirements_union_before_launch():
    requested = merge_requirements(
        TEMPORAL_FIELD_HISTORY,
        VOLTAGE_RELAXATION_HISTORY,
        OutputRequirements(snapshot_times_s=(1.0, 10.0)),
    )
    policy = requested.recording_policy()
    assert policy.record_potential_history
    assert policy.record_gap_field_history
    assert policy.record_current_density_history
    assert policy.record_stationary_residual_history
    assert policy.snapshot_times_s == (1.0, 10.0)


def test_requirement_union_merges_snapshot_times_without_duplication():
    a = OutputRequirements(snapshot_times_s=(1.0, 3.0))
    b = OutputRequirements(snapshot_times_s=(2.0, 3.0))
    assert (a | b).snapshot_times_s == (1.0, 2.0, 3.0)
