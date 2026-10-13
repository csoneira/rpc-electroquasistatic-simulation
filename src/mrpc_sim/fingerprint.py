from __future__ import annotations

"""Stable identities for resolved physical simulation points.

Human/ordinal campaign IDs such as ``p0001`` are deliberately not used as the
physical identity of a point: they can change when scan-axis ordering changes.
The fingerprint below excludes known numerical/analysis policy and redundant
catalog metadata while retaining the resolved detector, environment,
irradiation and deposition configuration.
"""

from copy import deepcopy
import hashlib
import json

from .simulation import WorldRPCSpec


_NONPHYSICAL_TOP_LEVEL = {
    "mesh",
    "plotting",
    "simulation",
    "electrostatics2d",
}
_NONPHYSICAL_TEMPORAL2D = {"mesh", "newton", "adaptive_time", "spacer_shapes"}
_NONPHYSICAL_AVALANCHE = {
    "rate_high_Hz_cm2",
    "rate_cosmic_Hz_cm2",
    # Used only by mrpc_analysis.legacy_efficiency; it does not alter Step 1,
    # Step 2, WORLD construction, or any persisted primitive simulation state.
    "efficiency_threshold_electrons",
}


def _physical_config_projection(cfg: dict) -> dict:
    projected = deepcopy(cfg)
    for key in _NONPHYSICAL_TOP_LEVEL:
        projected.pop(key, None)

    temporal = projected.get("temporal2d")
    if isinstance(temporal, dict):
        for key in _NONPHYSICAL_TEMPORAL2D:
            temporal.pop(key, None)
        if not temporal:
            projected.pop("temporal2d", None)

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
        "physical_config": _physical_config_projection(point.cfg),
        "rho_ohm_cm": float(point.rho_ohm_cm),
        "rate_hz_cm2": float(point.rate_hz_cm2),
        "layout": point.layout,
        "spacer_shape": point.spacer_shape,
    }
    encoded = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()
