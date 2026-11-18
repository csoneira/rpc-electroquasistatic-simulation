from __future__ import annotations

import pytest

from mrpc_sim.proposal.plan import stop_policy_from_definition
from mrpc_sim.shared.run_contracts import EquilibriumStop, FixedTimeStop


def test_legacy_end_time_resolves_to_fixed_time_stop() -> None:
    stop = stop_policy_from_definition({"end_time_s": 300.0})
    assert isinstance(stop, FixedTimeStop)
    assert stop.end_time_s == 300.0


def test_explicit_fixed_time_stop_is_supported() -> None:
    stop = stop_policy_from_definition(
        {"stop": {"mode": "fixed_time", "end_time_s": 12.5}}
    )
    assert isinstance(stop, FixedTimeStop)
    assert stop.end_time_s == 12.5


def test_equilibrium_stop_is_resolved_explicitly() -> None:
    stop = stop_policy_from_definition(
        {
            "stop": {
                "mode": "equilibrium",
                "residual_inf_A": 2.0e-11,
                "min_time_s": 1.0,
                "max_time_s": 500.0,
                "consecutive_steps": 3,
            }
        }
    )
    assert isinstance(stop, EquilibriumStop)
    assert stop.residual_inf_A == 2.0e-11
    assert stop.min_time_s == 1.0
    assert stop.max_time_s == 500.0
    assert stop.consecutive_steps == 3


def test_unknown_stop_mode_is_rejected() -> None:
    with pytest.raises(ValueError, match="scan stop mode"):
        stop_policy_from_definition({"stop": {"mode": "mystery"}})
