from __future__ import annotations

from mrpc_analysis.requirements import (
    FINAL_STATE_ONLY,
    TEMPORAL_FIELD_HISTORY,
    VOLTAGE_RELAXATION_HISTORY,
    OutputRequirements,
    merge_requirements,
)


def test_analysis_requirements_merge_before_execution() -> None:
    snapshots = OutputRequirements(snapshot_times_s=(1.0, 10.0))
    merged = merge_requirements(
        FINAL_STATE_ONLY,
        TEMPORAL_FIELD_HISTORY,
        VOLTAGE_RELAXATION_HISTORY,
        snapshots,
    )

    assert merged.potential_history
    assert merged.gap_field_history
    assert merged.current_density_history
    assert merged.stationary_residual_history
    assert merged.snapshot_times_s == (1.0, 10.0)


def test_analysis_requirements_translate_exactly_to_recording_policy() -> None:
    requirement = OutputRequirements(
        potential_history=True,
        gap_field_history=False,
        current_density_history=True,
        stationary_residual_history=False,
        snapshot_times_s=(0.5, 2.0),
    )

    policy = requirement.recording_policy()

    assert policy.record_potential_history is True
    assert policy.record_gap_field_history is False
    assert policy.record_current_density_history is True
    assert policy.record_stationary_residual_history is False
    assert policy.snapshot_times_s == (0.5, 2.0)
