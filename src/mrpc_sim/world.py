from __future__ import annotations

"""Foundational WORLD abstractions for the slow RPC multiphysics problem.

WORLD is the complete 2D x-z computational domain.  Every detector, enclosure,
spacer, gas volume or external atmosphere used by a simulation exists inside
WORLD.  The whole WORLD is meshed and is therefore the domain on which the EQS
problem is assembled.

A WORLD has a mandatory fill material, analogous to the world material in
GEANT4.  Embedded regions override that fill.  Consequently there is no
undefined geometric space: a zoomed planar Riegler benchmark may use a WORLD
whose extent is only the detector slice, while a sealed-chamber study may use a
larger WORLD filled with air around the detector.
"""

from dataclasses import dataclass, field
from typing import Any, Mapping

import numpy as np


class WorldDefinitionError(ValueError):
    """Raised when WORLD geometry or membership is inconsistent."""


@dataclass(frozen=True)
class WorldBounds2D:
    """Axis-aligned bounds of a 2D x-z computational domain."""

    x_min_m: float
    x_max_m: float
    z_min_m: float
    z_max_m: float

    def __post_init__(self) -> None:
        values = np.asarray(
            [self.x_min_m, self.x_max_m, self.z_min_m, self.z_max_m],
            dtype=float,
        )
        if np.any(~np.isfinite(values)):
            raise WorldDefinitionError("WORLD bounds must be finite")
        if not self.x_max_m > self.x_min_m:
            raise WorldDefinitionError("WORLD requires x_max_m > x_min_m")
        if not self.z_max_m > self.z_min_m:
            raise WorldDefinitionError("WORLD requires z_max_m > z_min_m")

    @property
    def width_m(self) -> float:
        return float(self.x_max_m - self.x_min_m)

    @property
    def height_m(self) -> float:
        return float(self.z_max_m - self.z_min_m)

    def contains(self, other: "WorldBounds2D", *, atol_m: float = 1e-15) -> bool:
        return bool(
            other.x_min_m >= self.x_min_m - atol_m
            and other.x_max_m <= self.x_max_m + atol_m
            and other.z_min_m >= self.z_min_m - atol_m
            and other.z_max_m <= self.z_max_m + atol_m
        )


@dataclass(frozen=True)
class WorldRegion2D:
    """One material region embedded in WORLD.

    ``bounds`` are required even when ``geometry`` describes a more detailed
    circle, polygon or future CAD-derived shape.  They allow WORLD containment
    to be validated independently of the eventual meshing backend.
    """

    region_id: str
    material_id: str
    bounds: WorldBounds2D
    object_id: str | None = None
    role: str = "material_region"
    geometry: Mapping[str, Any] = field(default_factory=dict)
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.region_id.strip():
            raise WorldDefinitionError("region_id must be non-empty")
        if not self.material_id.strip():
            raise WorldDefinitionError(
                f"WORLD region {self.region_id!r} requires a material_id"
            )
        if self.object_id is not None and not self.object_id.strip():
            raise WorldDefinitionError("object_id must be non-empty when supplied")


@dataclass(frozen=True)
class WorldObject2D:
    """Logical object living inside WORLD, for example one RPC detector."""

    object_id: str
    kind: str
    region_ids: tuple[str, ...]
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.object_id.strip():
            raise WorldDefinitionError("object_id must be non-empty")
        if not self.kind.strip():
            raise WorldDefinitionError(
                f"WORLD object {self.object_id!r} requires a non-empty kind"
            )
        if len(set(self.region_ids)) != len(self.region_ids):
            raise WorldDefinitionError(
                f"WORLD object {self.object_id!r} contains duplicate region ids"
            )


@dataclass(frozen=True)
class World2D:
    """Complete physical/computational domain of one simulation.

    The outer WORLD boundary is the boundary of the mathematical EQS domain.
    Boundaries of detector objects inside WORLD are internal material interfaces
    unless their own physics makes them electrodes or prescribed-potential
    surfaces.
    """

    world_id: str
    bounds: WorldBounds2D
    fill_material_id: str
    regions: tuple[WorldRegion2D, ...] = ()
    objects: tuple[WorldObject2D, ...] = ()
    outer_boundary: Mapping[str, Any] = field(default_factory=dict)
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.world_id.strip():
            raise WorldDefinitionError("world_id must be non-empty")
        if not self.fill_material_id.strip():
            raise WorldDefinitionError("WORLD requires a non-empty fill_material_id")

        region_ids = [region.region_id for region in self.regions]
        if len(set(region_ids)) != len(region_ids):
            raise WorldDefinitionError("WORLD region ids must be unique")
        for region in self.regions:
            if not self.bounds.contains(region.bounds):
                raise WorldDefinitionError(
                    f"WORLD region {region.region_id!r} lies outside WORLD bounds"
                )

        object_ids = [obj.object_id for obj in self.objects]
        if len(set(object_ids)) != len(object_ids):
            raise WorldDefinitionError("WORLD object ids must be unique")

        known_regions = set(region_ids)
        known_objects = set(object_ids)
        for obj in self.objects:
            unknown = sorted(set(obj.region_ids).difference(known_regions))
            if unknown:
                raise WorldDefinitionError(
                    f"WORLD object {obj.object_id!r} references unknown regions: "
                    + ", ".join(unknown)
                )
        for region in self.regions:
            if region.object_id is not None and region.object_id not in known_objects:
                raise WorldDefinitionError(
                    f"WORLD region {region.region_id!r} references unknown object "
                    f"{region.object_id!r}"
                )

    def region(self, region_id: str) -> WorldRegion2D:
        for region in self.regions:
            if region.region_id == region_id:
                return region
        raise KeyError(region_id)

    def object(self, object_id: str) -> WorldObject2D:
        for obj in self.objects:
            if obj.object_id == object_id:
                return obj
        raise KeyError(object_id)


@dataclass(frozen=True)
class SlowWorldState:
    """Minimal physical state advanced by the slow-timescale superstep.

    Mesh identity is retained as numerical state because V is discretized on a
    mesh, but the mesh is not itself a physical coordinate of the phase-space
    point.
    """

    time_s: float
    world: World2D
    potential_V: np.ndarray
    mesh_id: str | None = None

    def __post_init__(self) -> None:
        if not np.isfinite(self.time_s) or self.time_s < 0.0:
            raise WorldDefinitionError("global time must be finite and non-negative")
        potential = np.asarray(self.potential_V, dtype=float)
        if potential.ndim != 1:
            raise WorldDefinitionError("potential_V must be a one-dimensional nodal vector")
        if np.any(~np.isfinite(potential)):
            raise WorldDefinitionError("potential_V must contain only finite values")
        object.__setattr__(self, "potential_V", potential)
