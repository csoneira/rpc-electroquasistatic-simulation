from __future__ import annotations

"""Physical phase-space definitions for slow-timescale RPC simulations.

A physical simulation point is deliberately separated from numerical policy.
Changing mesh density, timestep control or nonlinear tolerances must not silently
create a different detector-physics point.
"""

from dataclasses import dataclass, field
from typing import Any, Mapping


@dataclass(frozen=True)
class WorldRPCSpec:
    """One dimension-tagged RPC point passed from proposal planning to a backend."""

    cfg: dict
    point_id: str
    label: str
    rho_ohm_cm: float
    rate_hz_cm2: float
    layout: str
    spacer_shape: str
    dimension: str = "2D"


@dataclass(frozen=True)
class NumericalPolicy:
    """Numerical choices that are not physical coordinates of phase space."""

    mesh: Mapping[str, Any]
    time_integration: Mapping[str, Any]
    coupling: Mapping[str, Any]
    solver: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        for name, value in (
            ("mesh", self.mesh),
            ("time_integration", self.time_integration),
            ("coupling", self.coupling),
            ("solver", self.solver),
        ):
            if not isinstance(value, Mapping):
                raise TypeError(f"numerical policy {name} must be a mapping")
