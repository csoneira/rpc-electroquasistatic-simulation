from __future__ import annotations

from copy import deepcopy
from dataclasses import asdict
import json

import numpy as np

from mrpc_sim.config import load_config
from mrpc_sim.fingerprint import world_point_physical_fingerprint
from mrpc_sim.result_store import stored_world_point_is_reusable
from mrpc_sim.simulation import RecordingPolicy, WorldRPCSpec


def _point(cfg: dict) -> WorldRPCSpec:
    return WorldRPCSpec(
        cfg=cfg,
        point_id="p0001",
        label="reuse-test",
        rho_ohm_cm=2.1e10,
        rate_hz_cm2=100.0,
        layout="aligned",
        spacer_shape="disk",
    )


def _write_store(tmp_path, point: WorldRPCSpec, policy: RecordingPolicy) -> None:
    (tmp_path / "manifest.json").write_text(
        json.dumps(
            {
                "schema_version": 1,
                "point": {
                    "type": "WorldRPCSpec",
                    "physical_fingerprint": world_point_physical_fingerprint(point),
                },
                "execution": {
                    "completed": True,
                    "initial_state_source": "model_default",
                    "recording_policy": asdict(policy),
                },
            }
        ),
        encoding="utf-8",
    )
    np.savez_compressed(tmp_path / "final_state.npz", potential_V=np.zeros(1))
    diagnostics = {
        "time_s": np.array([0.0]),
        "accepted_dt_s": np.array([0.0]),
        "max_gap_field_change_fraction": np.array([0.0]),
    }
    if policy.record_stationary_residual_history:
        diagnostics["stationary_residual_inf_A"] = np.array([0.0])
    np.savez_compressed(tmp_path / "diagnostics.npz", **diagnostics)

    history = {}
    if policy.record_potential_history:
        history["potential_V"] = np.zeros((1, 1))
    if policy.record_gap_field_history:
        history["gap_effective_fields_V_m"] = np.zeros((1, 1, 1))
    if policy.record_current_density_history:
        history["gap_current_density_A_cm2"] = np.zeros((1, 1, 1))
    if history:
        history["time_s"] = np.array([0.0])
        np.savez_compressed(tmp_path / "history.npz", **history)

    if policy.snapshot_times_s:
        np.savez_compressed(
            tmp_path / "snapshots.npz",
            time_s=np.asarray(policy.snapshot_times_s),
            potential_V=np.zeros((len(policy.snapshot_times_s), 1)),
        )


def test_stored_point_reuse_requires_same_physics_and_requested_outputs(tmp_path):
    cfg = load_config("configs/default.json")
    point = _point(cfg)
    policy = RecordingPolicy.full_state_history(snapshot_times_s=(1.0, 10.0))
    _write_store(tmp_path, point, policy)

    assert stored_world_point_is_reusable(tmp_path, point, policy)

    numerical_change = deepcopy(cfg)
    numerical_change["temporal2d"]["adaptive_time"]["dt_max_s"] *= 2.0
    assert stored_world_point_is_reusable(tmp_path, _point(numerical_change), policy)

    physical_change = deepcopy(cfg)
    physical_change["electrical"]["voltage_per_gap_V"] += 100.0
    assert not stored_world_point_is_reusable(tmp_path, _point(physical_change), policy)

    assert not stored_world_point_is_reusable(
        tmp_path,
        point,
        RecordingPolicy.final_only(),
    )
