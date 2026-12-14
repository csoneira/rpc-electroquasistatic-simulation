"""Configuration validation preserves declared proposal semantics."""
from collections import Counter
import json
from pathlib import Path
import warnings

import pytest

from mrpc_sim.proposal import plan as planning
from mrpc_sim.shared.config import load_config, load_setup_variables
from mrpc_sim.shared.phase_space import NumericalPolicy
from mrpc_sim.stage1_run.step_2_eqs_evolution.adaptive_time import AdaptiveTimeControl

ROOT = Path(__file__).resolve().parents[2] / "configs/specific/proposals"


@pytest.mark.parametrize("key", ["dt_mim_s", "potential_atol", "gap_field_atol_V"])
def test_adaptive_time_rejects_unknown_key(key):
    with pytest.raises(ValueError, match=key):
        AdaptiveTimeControl.from_mapping({key: 1.0})


def test_inherited_variable_declarations_are_replaced_only_when_explicit(tmp_path):
    parent = tmp_path / "parent.json"
    parent.write_text(json.dumps({"_variables": {"a": "geometry.gap_mm"},
                                  "geometry": {"gap_mm": None}}))
    child = tmp_path / "child.json"
    child.write_text(json.dumps({"_extends": "parent.json"}))
    assert load_setup_variables(child) == {"a": "geometry.gap_mm"}
    child.write_text(json.dumps({"_extends": "parent.json", "_variables": {"b": "geometry.gap_mm"}}))
    assert load_setup_variables(child) == {"b": "geometry.gap_mm"}
    child.write_text(json.dumps({"_extends": "parent.json", "_variables": {}}))
    assert load_setup_variables(child) == {}
    assert load_config(child)["geometry"]["gap_mm"] is None


def test_planning_policy_uses_expanded_configuration(monkeypatch):
    original = planning.config_for_point

    def expand(*args, **kwargs):
        cfg = original(*args, **kwargs)
        cfg["temporal2d"]["adaptive_time"]["dt_max_s"] = 17.0
        return cfg

    monkeypatch.setattr(planning, "config_for_point", expand)
    with pytest.warns(RuntimeWarning, match="single-gap table anchor"):
        plan = planning.build_proposal_plan(ROOT, "abbrescia_alice_direct_electrode")
    for point in plan.region.points:
        policy = plan.numerical_policy
        if not isinstance(policy, NumericalPolicy):
            policy = policy[point.point_id]
        assert policy.time_integration["dt_max_s"] == point.cfg["temporal2d"]["adaptive_time"]["dt_max_s"] == 17.0


def test_planning_rejects_expanded_typo(monkeypatch):
    original = planning.config_for_point

    def expand(*args, **kwargs):
        cfg = original(*args, **kwargs)
        cfg["temporal2d"]["adaptive_time"]["dt_mim_s"] = 0.1
        return cfg

    monkeypatch.setattr(planning, "config_for_point", expand)
    with pytest.raises(ValueError, match=r"proposal .*point .*dt_mim_s"):
        planning.build_proposal_plan(ROOT, "abbrescia_alice_direct_electrode")


def test_catalog_resolves_all_existing_adaptive_time_policies():
    counts = Counter()
    summaries = planning.list_proposal_summaries(ROOT)
    assert len(summaries) == 30  # 29 research proposals plus Example 01
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", category=RuntimeWarning, message=r"proposal .*")
        for summary in summaries:
            plan = planning.build_proposal_plan(ROOT, summary.proposal_id)
            for point in plan.region.points:
                counts[point.dimension] += 1
                policy = plan.numerical_policy
                if not isinstance(policy, NumericalPolicy):
                    policy = policy[point.point_id]
                expected = planning.numerical_policy_from_config(point.cfg, dimension=point.dimension)
                assert policy == expected
                AdaptiveTimeControl.from_mapping(policy.time_integration)
    assert counts == {"2D": 338, "3D": 208}
