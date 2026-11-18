from __future__ import annotations

"""Unused exploratory physical-point record retained for reference."""

from dataclasses import dataclass, field
from typing import Any, Mapping


class PhysicalPhaseSpacePoint:
    """Complete physical definition selected before a superstep starts."""

    point_id: str
    world: Any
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
