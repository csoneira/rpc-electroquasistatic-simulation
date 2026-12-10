"""Region and point metadata describe the selected Newton representation."""
import json

import pytest

from mrpc_sim.proposal.plan import ProposalPlan, numerical_policy_from_config
from mrpc_sim.proposal.run import execute_proposal_to_store
from mrpc_sim.shared.run_contracts import FixedTimeStop, PhaseSpaceRegion
from mrpc_sim.stage1_run.step_2_eqs_evolution.numerical_policy import resolve_transient_newton_policy
from test_planar_eqs_verification import planar_spec


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_ordinary_defaults_and_explicit_controls(dimension):
    key = f"temporal{dimension.lower()}"
    representation, controls = resolve_transient_newton_policy({}, key)
    assert representation == "absolute"
    assert controls == {
        "tol_V": 1e-7, "max_iter": 20,
        "current_atol_A": 1e-12, "current_rtol": 1e-8,
        "current_roundoff_eps_multiplier": 32,
        "max_line_search_trials": 8, "line_search_shrink_factor": 0.5,
    }
    # The actual backend's ordinary controls, rather than a stale plan,
    # are used when resolving execution metadata.
    model_cfg = {key: {"newton": {"tol_V": 3e-7, "max_iter": 31}}}
    _, actual = resolve_transient_newton_policy({}, key, ordinary_cfg=model_cfg)
    assert actual == {**controls, "tol_V": 3e-7, "max_iter": 31}


@pytest.mark.parametrize("dimension", ["2D", "3D"])
@pytest.mark.parametrize("representation", ["absolute", "split"])
def test_region_and_persisted_point_resolve_same_selected_controls(
    dimension, representation, tmp_path,
):
    point = planar_spec(dimension, 1)
    key = f"temporal{dimension.lower()}"
    newton = point.cfg[key]["newton"] = {
        "potential_representation": representation,
        "tol_V": 3e-7, "max_iter": 31,
    }
    if representation == "split":
        newton["split_newton"] = {
            "current_rtol": 1e-9, "max_iter": 60,
        }
    point.cfg[key]["adaptive_time"] = {
        "dt_min_s": 0.001, "dt_initial_s": 0.001, "dt_max_s": 0.001,
    }
    plan = ProposalPlan(
        proposal_id="newton-policy-test",
        region=PhaseSpaceRegion("newton-policy-test", (point,), {"dimension": dimension}),
        fixed_experiment_parameters={point.point_id: {}},
        numerical_policy=numerical_policy_from_config(point.cfg, dimension=dimension),
        stop_policy=FixedTimeStop(0.001),
    )
    run = execute_proposal_to_store(plan, tmp_path)
    assert run.completed
    region = json.loads((tmp_path / "region_manifest.json").read_text())
    manifest = json.loads((run.fixed_experiment_directories[0] / "manifest.json").read_text())
    settings = manifest["execution"]["effective_solver_settings"]
    assert settings["potential_representation"] == representation
    label = "split_newton" if representation == "split" else "ordinary_newton"
    other = "ordinary_newton" if representation == "split" else "split_newton"
    assert other not in settings
    controls = settings[label]
    assert settings["capacitance"] == region["effective_capacitance"][point.point_id]
    assert settings["capacitance"]["requested_method"] == "direct"
    if representation == "absolute":
        assert settings["ordinary_linear"] == region["effective_ordinary_linear"][point.point_id]
    else:
        assert "ordinary_linear" not in settings
        assert point.point_id not in region["effective_ordinary_linear"]
    assert region["effective_transient_newton"][point.point_id] == {
        "potential_representation": representation, **controls,
    }
    if representation == "split":
        assert controls["current_atol_A"] == 1e-18
        assert controls["current_rtol"] == 1e-9
        assert controls["voltage_atol_V"] == 1e-8
        assert controls["max_iter"] == 60
        assert controls["linear_solver"]["method"] == "direct"
        assert "tol_V" not in controls
    else:
        assert controls["current_atol_A"] == 1e-12
        assert controls["current_rtol"] == 1e-8
        assert controls["tol_V"] == 3e-7
        assert controls["max_iter"] == 31
