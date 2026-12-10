"""Fixed-experiment configuration must describe the assembled and executed model."""
import pytest

from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import SlowRPCSimulation
from mrpc_sim.storage.result_store import save_point_result
from test_planar_eqs_verification import planar_spec


@pytest.mark.parametrize("dimension", ["2D", "3D"])
@pytest.mark.parametrize("target", ["point", "model"])
def test_construction_configuration_cannot_be_changed(dimension, target):
    point = planar_spec(dimension, 1)
    simulation = SlowRPCSimulation(point)
    cfg = point.cfg if target == "point" else simulation.model.cfg
    cfg["electrical"]["epsilon_r_glass"] *= 2
    with pytest.raises(RuntimeError, match="resolved configuration changed after model construction"):
        simulation.run_transient(end_time_s=0.001)
    with pytest.raises(RuntimeError, match="resolved configuration changed after model construction"):
        simulation.solve_stationary()


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_adaptive_controls_remain_explicit_run_inputs(dimension):
    point = planar_spec(dimension, 1)
    simulation = SlowRPCSimulation(point)
    point.cfg[f"temporal{dimension.lower()}"]["adaptive_time"] = {
        "dt_min_s": 0.001, "dt_initial_s": 0.001, "dt_max_s": 0.001,
    }
    result = simulation.run_transient(end_time_s=0.001)
    assert result.completed
    assert result.effective_solver_settings["integration"]["dt_initial_s"] == 0.001
    assert result.resolved_execution_signature is not None


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_configuration_changed_by_callback_cannot_be_certified(dimension):
    point = planar_spec(dimension, 1)
    simulation = SlowRPCSimulation(point)

    def callback(event):
        if event["event"] == "transient_complete":
            point.cfg["electrical"]["epsilon_r_glass"] *= 2

    with pytest.raises(RuntimeError, match="resolved configuration changed during execution"):
        simulation.run_transient(end_time_s=0.001, timing_callback=callback)


@pytest.mark.parametrize("dimension", ["2D", "3D"])
@pytest.mark.parametrize("target", ["point", "model"])
def test_changed_configuration_cannot_replace_saved_result(dimension, target, tmp_path):
    result = SlowRPCSimulation(planar_spec(dimension, 1)).run_transient(end_time_s=0.001)
    save_point_result(result, tmp_path)
    old_manifest = (tmp_path / "manifest.json").read_bytes()
    old_payload = (tmp_path / "final_state.npz").read_bytes()
    cfg = result.spec.cfg if target == "point" else result.model.cfg
    cfg["electrical"]["epsilon_r_glass"] *= 2
    with pytest.raises(RuntimeError, match="resolved configuration changed since execution"):
        save_point_result(result, tmp_path)
    assert (tmp_path / "manifest.json").read_bytes() == old_manifest
    assert (tmp_path / "final_state.npz").read_bytes() == old_payload
