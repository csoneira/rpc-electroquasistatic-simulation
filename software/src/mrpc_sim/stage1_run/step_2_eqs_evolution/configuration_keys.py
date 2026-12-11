"""Names of supported selected-dimension EQS controls.

This validates configuration shape and keys, not numerical values. Value
resolution remains with the corresponding ordinary, split or capacitance
solver. Keep the key contract synchronized with those policy resolvers.
"""
from __future__ import annotations

from collections.abc import Mapping


_COMMON_NEWTON = frozenset({
    "tol_V", "max_iter", "potential_representation", "split_newton",
    "split_reference_min_conductance_S", "capacitance_solver",
    "capacitance_cg_rtol", "capacitance_cg_maxiter", "linear_solver",
})
_NEWTON_KEYS = {
    "temporal2d": _COMMON_NEWTON | {
        "linear_preconditioner", "linear_rtol", "linear_maxiter", "linear_restart",
    },
    "temporal3d": _COMMON_NEWTON | {
        "gmres_rtol", "gmres_maxiter", "ilu_gmres_rtol", "ilu_gmres_maxiter",
        "ilu_drop_tol", "ilu_fill_factor", "factorization_cache_size",
        "preconditioner_max_dt_ratio",
    },
}
_STATIONARY_KEYS = frozenset({
    "tol_V", "max_iter", "max_line_search_steps", "linear_solver",
    "linear_preconditioner", "linear_rtol", "linear_maxiter", "linear_restart",
    "gmres_rtol", "gmres_maxiter",  # Existing compatibility aliases.
})


def _settings(cfg, temporal_key, block_name, allowed):
    if temporal_key not in _NEWTON_KEYS:
        raise ValueError(f"unsupported EQS temporal block {temporal_key!r}")
    temporal = cfg.get(temporal_key, {})
    if not isinstance(temporal, Mapping):
        raise ValueError(f"{temporal_key} must be a mapping")
    block = temporal.get(block_name, {})
    name = f"{temporal_key}.{block_name}"
    if not isinstance(block, Mapping):
        raise ValueError(f"{name} must be a mapping")
    unknown = set(block) - allowed
    if unknown:
        raise ValueError(f"unknown {name} controls: {sorted(map(str, unknown))}")
    return block


def newton_settings(cfg, temporal_key):
    """Recognize ordinary, split and capacitance keys for the chosen dimension."""
    if temporal_key not in _NEWTON_KEYS:
        raise ValueError(f"unsupported EQS temporal block {temporal_key!r}")
    return _settings(cfg, temporal_key, "newton", _NEWTON_KEYS[temporal_key])


def stationary_settings(cfg, temporal_key):
    """Recognize ordinary stationary keys without reading transient settings."""
    return _settings(cfg, temporal_key, "stationary", _STATIONARY_KEYS)
