"""Selected-dimension Newton/ordinary stationary configuration key contracts."""
import pytest

from mrpc_sim.proposal import plan as planning
from mrpc_sim.stage1_run.step_2_eqs_evolution.configuration_keys import (
    newton_settings, stationary_settings,
)
from mrpc_sim.stage1_run.step_2_eqs_evolution.numerical_policy import (
    resolve_transient_newton_policy,
)
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import SlowRPCSimulation
from test_configuration_integrity import ROOT
from test_planar_eqs_verification import planar_spec


@pytest.mark.parametrize("dimension", ["2D", "3D"])
@pytest.mark.parametrize("representation", ["absolute", "split"])
def test_transient_rejects_unknown_key_before_initialization(dimension, representation, monkeypatch):
    point = planar_spec(dimension, 1)
    point.cfg[f"temporal{dimension.lower()}"]["newton"] = {
        "potential_representation": representation, "capacitance_cg_rtoll": 1e-10,
    }
    simulation = SlowRPCSimulation(point)

    def forbidden(*args, **kwargs):
        raise AssertionError("invalid configuration must not initialize")

    monkeypatch.setattr(simulation.model, "initial_state_report", forbidden)
    monkeypatch.setattr(simulation.model, "initial_split_state_report", forbidden)
    with pytest.raises(ValueError, match="capacitance_cg_rtoll"):
        simulation.run_transient(end_time_s=0.)


@pytest.mark.parametrize("temporal_key,key", [
    ("temporal2d", "ilu_gmres_rtol"), ("temporal3d", "linear_restart"),
])
def test_cross_dimension_newton_key_rejected(temporal_key, key):
    with pytest.raises(ValueError, match=rf"{temporal_key}\.newton.*{key}"):
        resolve_transient_newton_policy({temporal_key: {"newton": {key: 1}}}, temporal_key)


@pytest.mark.parametrize("temporal_key,ordinary_key", [
    ("temporal2d", "linear_rtol"), ("temporal3d", "gmres_rtol"),
])
def test_known_dormant_ordinary_controls_preserved(temporal_key, ordinary_key):
    block = {"potential_representation": "split", ordinary_key: 1e-7,
             "split_newton": {"max_iter": 60}}
    cfg = {temporal_key: {"newton": block}}
    assert newton_settings(cfg, temporal_key) is block
    representation, controls = resolve_transient_newton_policy(cfg, temporal_key)
    assert representation == "split" and controls["max_iter"] == 60
    assert ordinary_key not in controls


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_stationary_rejects_own_typo_without_reading_transient_block(dimension):
    point = planar_spec(dimension, 1)
    temporal = point.cfg[f"temporal{dimension.lower()}"]
    temporal["stationary"] = {"max_line_search_step": 14}
    simulation = SlowRPCSimulation(point)
    with pytest.raises(ValueError, match="max_line_search_step"):
        simulation.solve_stationary()


@pytest.mark.parametrize("block_name,block,key", [
    ("newton", {"potential_representation": "split", "split_newton": {"max_iterr": 2}}, "split_newton"),
    ("newton", {"tol_v": 1e-7}, "tol_v"),
    ("stationary", {"linear_rtol_typo": 1e-8}, "linear_rtol_typo"),
])
def test_planning_rejects_invalid_selected_solver_block(monkeypatch, block_name, block, key):
    original = planning.config_for_point

    def expand(*args, **kwargs):
        cfg = original(*args, **kwargs)
        cfg["temporal2d"][block_name] = block
        return cfg

    monkeypatch.setattr(planning, "config_for_point", expand)
    with pytest.raises(ValueError, match=rf"proposal .*point .*{key}"):
        planning.build_proposal_plan(ROOT, "abbrescia_alice_direct_electrode")


@pytest.mark.parametrize("block_name", ["newton", "stationary"])
def test_solver_blocks_must_be_mappings(block_name):
    resolver = newton_settings if block_name == "newton" else stationary_settings
    with pytest.raises(ValueError, match=rf"temporal2d\.{block_name} must be a mapping"):
        resolver({"temporal2d": {block_name: []}}, "temporal2d")
