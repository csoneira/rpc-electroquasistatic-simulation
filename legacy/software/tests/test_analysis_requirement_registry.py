from __future__ import annotations

import pytest

from mrpc_analysis.shared.requirements import requirements_for_analyses


def test_named_analyses_merge_to_one_recording_requirement() -> None:
    requirement = requirements_for_analyses(
        ["temporal-fields", "voltage-relaxation"],
        snapshot_times_s=(1.0, 10.0),
    )

    assert requirement.potential_history
    assert requirement.gap_field_history
    assert requirement.current_density_history
    assert requirement.stationary_residual_history
    assert requirement.snapshot_times_s == (1.0, 10.0)


def test_unknown_analysis_requirement_is_rejected() -> None:
    with pytest.raises(ValueError, match="unknown analysis requirement"):
        requirements_for_analyses(["not-a-real-analysis"])
