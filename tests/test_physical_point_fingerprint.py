from __future__ import annotations

from copy import deepcopy

from mrpc_sim.config import load_config
from mrpc_sim.fingerprint import world_point_physical_fingerprint
from mrpc_sim.simulation import WorldRPCSpec


def _point(cfg: dict) -> WorldRPCSpec:
    return WorldRPCSpec(
        cfg=cfg,
        point_id="p0001",
        label="fingerprint-test",
        rho_ohm_cm=2.1e10,
        rate_hz_cm2=100.0,
        layout="aligned",
        spacer_shape="disk",
    )


def test_physical_fingerprint_ignores_known_numerics_but_tracks_physics():
    base = load_config("configs/default.json")
    baseline = world_point_physical_fingerprint(_point(base))

    numerical = deepcopy(base)
    numerical["temporal2d"]["mesh"]["x_coarse_dx_mm"] *= 2.0
    numerical["temporal2d"]["adaptive_time"]["dt_max_s"] *= 3.0
    numerical["temporal2d"]["newton"]["max_iter"] += 5
    numerical["plotting"]["equal_aspect"] = not numerical["plotting"]["equal_aspect"]
    assert world_point_physical_fingerprint(_point(numerical)) == baseline

    physical = deepcopy(base)
    physical["electrical"]["voltage_per_gap_V"] += 100.0
    assert world_point_physical_fingerprint(_point(physical)) != baseline
