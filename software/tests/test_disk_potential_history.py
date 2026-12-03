import numpy as np

from mrpc_sim.shared.recording import RecordingPolicy
from mrpc_sim.shared.run_contracts import FixedTimeStop, WallClockStop
from mrpc_sim.stage1_run.step_2_eqs_evolution import simulation
from mrpc_sim.storage.potential_history import DiskPotentialHistory, load_history_memmap
from mrpc_sim.storage.result_store import load_wall_clock_resume_state, save_point_result
from test_planar_eqs_verification import planar_spec


def test_disk_history_growth_and_npz_roundtrip(tmp_path):
    history = DiskPotentialHistory(3)
    expected = np.arange(120., dtype=float).reshape(40, 3)
    for row in expected:
        history.append(row)
    path = tmp_path / "history.npz"
    np.savez_compressed(path, potential_V=history.array())
    actual = load_history_memmap(path)
    assert isinstance(actual, np.memmap)
    np.testing.assert_array_equal(actual, expected)


def test_disk_history_3d_resume_matches_memory(monkeypatch, tmp_path):
    point = planar_spec("3D", 2, active=True)
    point.cfg["temporal3d"]["adaptive_time"] = dict(
        dt_initial_s=1e-4, dt_min_s=1e-4, dt_max_s=1e-4,
    )
    policy = RecordingPolicy.full_state_history()
    stop = FixedTimeStop(4e-4)
    reference = simulation.execute_point(point, stop, recording_policy=policy)
    point.cfg["storage"] = {"potential_history_buffer": "disk"}
    timer = [0.]
    monkeypatch.setattr(simulation, "perf_counter", lambda: timer[0])

    def tick(event):
        if event["event"] == "solver_attempt" and event["status"] == "accepted":
            timer[0] = 2.

    partial = simulation.execute_point(point, WallClockStop(1., target_policy=stop),
                                       recording_policy=policy, timing_callback=tick)
    assert 0 < partial.end_time_s < stop.end_time_s
    save_point_result(partial, tmp_path)
    seed = load_wall_clock_resume_state(tmp_path, point, policy)
    assert isinstance(seed["potential_history_V"], np.memmap)
    result = simulation.execute_point(point, stop, recording_policy=policy, resume_state=seed)
    assert isinstance(result.potential_history_V, np.memmap)
    np.testing.assert_array_equal(result.potential_history_V, reference.potential_history_V)
    np.testing.assert_array_equal(result.final_potential_V, reference.final_potential_V)
