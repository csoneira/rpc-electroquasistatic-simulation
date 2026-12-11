"""Representation-aware resolved transient nonlinear controls."""
from __future__ import annotations

from .configuration_keys import newton_settings
from .eqs_solver import ordinary_transient_newton_controls
from .split_eqs import split_newton_controls


def resolve_transient_newton_policy(cfg, temporal_key, *, ordinary_cfg=None):
    """Resolve the selected nonlinear policy without evaluating unused branches.

    The point configuration selects representation and split settings. When
    available, ordinary_cfg is the assembled backend's actual configuration.
    The returned controls describe policy, not measured solver work.
    """
    settings = newton_settings(cfg, temporal_key)
    representation = settings.get("potential_representation", "absolute")
    if representation == "split":
        return representation, split_newton_controls(settings)
    if representation == "absolute":
        return representation, ordinary_transient_newton_controls(
            cfg if ordinary_cfg is None else ordinary_cfg, temporal_key,
        )
    raise ValueError("potential_representation must be absolute or split")
