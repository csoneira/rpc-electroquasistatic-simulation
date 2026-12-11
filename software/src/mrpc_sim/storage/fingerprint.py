from __future__ import annotations

"""Stable identities for resolved physical simulation points.

Human/ordinal fixed-experiment indices such as ``p0001`` are deliberately not used as the
physical identity of a point: they can change when variable-axis ordering changes.
The fingerprint below excludes known numerical/analysis policy and redundant
catalog metadata while retaining the resolved detector, environment,
irradiation and deposition configuration.
"""

from copy import deepcopy
import hashlib
import json

from mrpc_sim.backends import backend_for_dimension
from mrpc_sim.backends.serialization import jsonable
from mrpc_sim.shared.phase_space import WorldRPCSpec


_NONPHYSICAL_TOP_LEVEL = {
    "mesh",
    "plotting",
    "simulation",
}
_NONPHYSICAL_AVALANCHE = {
    "rate_high_Hz_cm2",
    "rate_cosmic_Hz_cm2",
    # Used only by mrpc_analysis.shared.legacy_efficiency; it does not alter Step 1,
    # Step 2, WORLD construction, or any persisted primitive simulation state.
    "efficiency_threshold_electrons",
}


def _physical_config_projection(cfg: dict, dimension: str) -> dict:
    projected = deepcopy(cfg)
    for key in _NONPHYSICAL_TOP_LEVEL:
        projected.pop(key, None)

    projected = backend_for_dimension(dimension).physical_config_projection(projected)

    # A resolved WorldRPCSpec already carries its actual irradiation rate. The
    # named rate defaults are conveniences for constructing historical operating
    # points, and the efficiency threshold is an analysis-only legacy setting.
    avalanche = projected.get("avalanche")
    if isinstance(avalanche, dict):
        for key in _NONPHYSICAL_AVALANCHE:
            avalanche.pop(key, None)
        if not avalanche:
            projected.pop("avalanche", None)

    return projected


def world_point_physical_fingerprint(point: WorldRPCSpec) -> str:
    """Return a deterministic SHA-256 identity for one resolved physical point.

    The fingerprint is invariant under dictionary key ordering, numerical/
    plotting policy, supported-shape catalog metadata, analysis-only settings,
    and named operating-rate defaults once the point's actual rate has been
    resolved. It changes when the resolved physical detector/operating/
    deposition configuration changes.
    """

    if not isinstance(point, WorldRPCSpec):
        raise TypeError("physical fingerprint currently supports WorldRPCSpec only")

    payload = {
        "schema": 1,
        "physical_config": _physical_config_projection(point.cfg, point.dimension),
        "rho_ohm_cm": float(point.rho_ohm_cm),
        "rate_hz_cm2": float(point.rate_hz_cm2),
        "layout": point.layout,
        "spacer_shape": point.spacer_shape,
        "dimension": str(point.dimension).upper(),
    }
    encoded = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def resolved_execution_signature(spec, model, *, allow_adaptive_time_changes=False) -> str:
    """Identify the declared point and the actual backend configuration.

    The latter may legitimately differ after DOMAIN clipping or slice
    construction. Compare each against its own original value. Only the
    active dimension's adaptive time controls may be changed between model
    construction and execution; they are read by the temporal driver.
    This is distinct from the physical point identity used for seed matching.
    """
    point = backend_for_dimension(spec.dimension).point_manifest(spec)
    model_cfg = jsonable(model.cfg)
    if allow_adaptive_time_changes:
        temporal_key = f"temporal{str(spec.dimension).lower()}"
        for cfg in (point["cfg"], model_cfg):
            temporal = cfg.get(temporal_key)
            if isinstance(temporal, dict):
                temporal.pop("adaptive_time", None)
                if not temporal:
                    cfg.pop(temporal_key)
    payload = json.dumps(
        {"point": point, "model_cfg": model_cfg},
        sort_keys=True, separators=(",", ":"), allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()
