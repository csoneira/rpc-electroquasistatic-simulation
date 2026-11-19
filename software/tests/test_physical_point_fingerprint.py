from __future__ import annotations

from copy import deepcopy

from mrpc_sim.shared.config import load_shared_default_config
from mrpc_sim.storage.fingerprint import world_point_physical_fingerprint
from mrpc_sim.shared.phase_space import WorldRPCSpec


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


def test_physical_fingerprint_ignores_numerics_and_redundant_catalog_metadata():
    base = load_shared_default_config()
    baseline = world_point_physical_fingerprint(_point(base))

    nonphysical = deepcopy(base)
    nonphysical["temporal2d"]["mesh"]["x_coarse_dx_mm"] *= 2.0
    nonphysical["temporal2d"]["adaptive_time"]["dt_max_s"] *= 3.0
    nonphysical["temporal2d"]["newton"]["max_iter"] += 5
    nonphysical["storage"]["history_compressed"] = False
    nonphysical["temporal2d"]["spacer_shapes"] = ["disk"]
    nonphysical["plotting"]["equal_aspect"] = not nonphysical["plotting"]["equal_aspect"]
    nonphysical["avalanche"]["rate_high_Hz_cm2"] *= 7.0
    nonphysical["avalanche"]["rate_cosmic_Hz_cm2"] *= 11.0
    nonphysical["avalanche"]["efficiency_threshold_electrons"] *= 2.0
    assert world_point_physical_fingerprint(_point(nonphysical)) == baseline

    physical = deepcopy(base)
    physical["electrical"]["voltage_per_gap_V"] += 100.0
    assert world_point_physical_fingerprint(_point(physical)) != baseline


def test_physical_fingerprint_tracks_resolved_operating_coordinates():
    cfg = load_shared_default_config()
    baseline = _point(cfg)

    changed_rate = WorldRPCSpec(
        cfg=cfg,
        point_id=baseline.point_id,
        label=baseline.label,
        rho_ohm_cm=baseline.rho_ohm_cm,
        rate_hz_cm2=baseline.rate_hz_cm2 * 2.0,
        layout=baseline.layout,
        spacer_shape=baseline.spacer_shape,
    )
    assert world_point_physical_fingerprint(changed_rate) != world_point_physical_fingerprint(baseline)
