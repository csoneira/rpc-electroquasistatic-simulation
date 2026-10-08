from __future__ import annotations

"""Physical phase-space definitions for slow-timescale RPC simulations.

A physical simulation point is deliberately separated from numerical policy.
Changing mesh density, timestep control or nonlinear tolerances must not silently
create a different detector-physics point.
"""

from dataclasses import dataclass, field
from typing import Any, Mapping

from .world import World2D


@dataclass(frozen=True)
class PhysicalPhaseSpacePoint:
    """Complete physical definition selected before a superstep starts."""

    point_id: str
    world: World2D
    environment: Mapping[str, Any]
    irradiation: Mapping[str, Any]
    deposition: Mapping[str, Any]
    other_physics: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.point_id.strip():
            raise ValueError("phase-space point_id must be non-empty")
        for name, value in (
            ("environment", self.environment),
            ("irradiation", self.irradiation),
            ("deposition", self.deposition),
            ("other_physics", self.other_physics),
        ):
            if not isinstance(value, Mapping):
                raise TypeError(f"phase-space {name} must be a mapping")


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
