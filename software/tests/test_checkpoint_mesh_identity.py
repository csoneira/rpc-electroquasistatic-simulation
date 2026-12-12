"""Real small passive checkpoints and explicitly synthetic coordinate corruption."""
import json

import numpy as np
import pytest

from mrpc_sim.shared.payload_integrity import point_payload_checksums
from mrpc_sim.shared.recording import RecordingPolicy
from mrpc_sim.shared.run_contracts import FixedTimeStop, WallClockStop
from mrpc_sim.stage1_run.step_2_eqs_evolution import simulation
from mrpc_sim.storage.result_store import load_wall_clock_resume_state, save_point_result
from test_planar_eqs_verification import planar_spec


@pytest.mark.parametrize("dimension,axis", [("2D", "x"), ("2D", "z"),
                                           ("3D", "x"), ("3D", "y"), ("3D", "z")])
def test_checkpoint_mesh_coordinates_must_match(dimension, axis, monkeypatch, tmp_path):
    point = planar_spec(dimension, 1)
    dt = 0.001
    point.cfg[f"temporal{dimension.lower()}"]["adaptive_time"] = dict(
        dt_initial_s=dt, dt_min_s=dt, dt_max_s=dt,
    )
    policy = RecordingPolicy.final_only()
    stop = FixedTimeStop(3 * dt)
    timer = [0.]
    monkeypatch.setattr(simulation, "perf_counter", lambda: timer[0])

    def tick(event):
        if event["event"] == "solver_attempt" and event["status"] == "accepted":
            timer[0] = 2.

    partial = simulation.execute_point(
        point, WallClockStop(1., target_policy=stop),
        recording_policy=policy, timing_callback=tick,
    )
    assert partial.stop_reason == "wall_clock_limit_reached"
    assert partial.end_time_s == dt
    save_point_result(partial, tmp_path)
    checkpoint = load_wall_clock_resume_state(tmp_path, point, policy)
    assert checkpoint is not None
    key = f"{axis}_nodes_m"
    np.testing.assert_array_equal(checkpoint["mesh_nodes"][key], getattr(partial.model, axis))
    resumed = simulation.execute_point(point, stop, recording_policy=policy,
                                       resume_state=checkpoint)
    full = simulation.execute_point(point, stop, recording_policy=policy)
    assert resumed.completed and full.completed
    np.testing.assert_array_equal(resumed.V, full.V)
    np.testing.assert_array_equal(resumed.times_s, full.times_s)

    # Real checkpoint, synthetic same-shape spatial mismatch, with valid
    # payload checksums. No second-mesh physical solution is claimed.
    path = tmp_path / "final_state.npz"
    with np.load(path, allow_pickle=False) as stored:
        arrays = {name: stored[name] for name in stored.files}
    arrays[key] = arrays[key] + 1e-5
    np.savez_compressed(path, **arrays)
    marker = tmp_path / "manifest.json"
    manifest = json.loads(marker.read_text())
    manifest["payload_sha256"] = point_payload_checksums(tmp_path)
    marker.write_text(json.dumps(manifest))
    mismatched = load_wall_clock_resume_state(tmp_path, point, policy)
    assert mismatched is not None
    assert mismatched["mesh_nodes"][key].shape == checkpoint["mesh_nodes"][key].shape
    before = {p.name: p.read_bytes() for p in tmp_path.iterdir() if p.is_file()}
    with pytest.raises(ValueError, match=f"resume checkpoint mesh {key}"):
        simulation.execute_point(point, stop, recording_policy=policy, resume_state=mismatched)
    assert before == {p.name: p.read_bytes() for p in tmp_path.iterdir() if p.is_file()}

    missing = dict(checkpoint, mesh_nodes={})
    with pytest.raises(ValueError, match="lacks compatible mesh coordinates"):
        simulation.execute_point(point, stop, recording_policy=policy, resume_state=missing)


@pytest.mark.parametrize("corruption", ["digest", "time", "step_count", "seed_source"])
def test_standalone_checkpoint_rejects_provenance_and_controller_drift(
    corruption, monkeypatch, tmp_path,
):
    point = planar_spec("2D", 1)
    point.cfg["temporal2d"]["adaptive_time"] = dict(
        dt_initial_s=0.001, dt_min_s=0.001, dt_max_s=0.001,
    )
    policy = RecordingPolicy.final_only()
    timer = [0.]
    monkeypatch.setattr(simulation, "perf_counter", lambda: timer[0])

    def tick(event):
        if event["event"] == "solver_attempt" and event["status"] == "accepted":
            timer[0] = 2.

    partial = simulation.execute_point(
        point, WallClockStop(1., target_policy=FixedTimeStop(0.003)),
        recording_policy=policy, timing_callback=tick,
    )
    save_point_result(partial, tmp_path)
    assert load_wall_clock_resume_state(tmp_path, point, policy) is not None
    marker = tmp_path / "manifest.json"
    manifest = json.loads(marker.read_text(encoding="utf-8"))
    if corruption == "digest":
        manifest["simulation_input_digest"] = "incompatible"
    else:
        controller_path = tmp_path / "checkpoint.json"
        controller = json.loads(controller_path.read_text(encoding="utf-8"))
        if corruption == "time":
            controller["time_s"] += 0.001
        elif corruption == "step_count":
            controller["accepted_steps"] += 1
            manifest["execution"]["supersteps"] += 1
        else:
            controller["initial_state_source"] = "final_state_seed"
        manifest["execution"]["resume_checkpoint"] = controller
        controller_path.write_text(json.dumps(controller), encoding="utf-8")
        manifest["payload_sha256"] = point_payload_checksums(tmp_path)
    marker.write_text(json.dumps(manifest), encoding="utf-8")
    assert load_wall_clock_resume_state(tmp_path, point, policy) is None
