from __future__ import annotations

"""Foundational WORLD abstractions for the slow RPC multiphysics problem.

WORLD is the complete modeled 2D x-z geometry. Every detector, enclosure,
spacer, gas volume or external atmosphere used by a simulation exists inside
WORLD. A separate optional DOMAIN selects the subregion assembled by the EQS
solver; where DOMAIN cuts through WORLD, the finite-volume boundary is
insulating.

A WORLD has a mandatory fill material, analogous to the world material in
GEANT4. Embedded regions override that fill. Consequently there is no undefined
geometric space: a zoomed planar Riegler benchmark may define only a detector
slice in WORLD, while a sealed-chamber study may define a larger WORLD filled
with air around the detector and solve only a selected DOMAIN.

Material regions and physical surfaces are deliberately separate concepts.
A zero-thickness electrode, for example, is represented by a WorldSurface2D and
can live inside WORLD without pretending to be a finite-thickness material cell.

Thermodynamic/environmental state is also separate from passive material
constitutive properties. When supplied, ``World2D.environment`` provides a
complete spatial environmental state for the WORLD fill and every region.
"""

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Mapping

import numpy as np

RPC_OBJECT_ID = "rpc_detector_0"

if TYPE_CHECKING:
    from mrpc_sim.stage0_setup.world_environment import WorldEnvironment2D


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

    def contains_point(self, x_m: float, z_m: float, *, atol_m: float = 1e-15) -> bool:
        return bool(
            self.x_min_m - atol_m <= x_m <= self.x_max_m + atol_m
            and self.z_min_m - atol_m <= z_m <= self.z_max_m + atol_m
        )


@dataclass(frozen=True)
class WorldRegion2D:
    """One material region embedded in WORLD.

    ``bounds`` are mandatory even when ``geometry`` describes a more detailed
    circle, convex polygon or future CAD-derived shape. They allow containment
    and mesh critical coordinates to be validated independently of the shape
    backend.

    Regions are rasterized in increasing ``priority`` order. A larger priority
    therefore overrides a smaller one where material regions overlap. This is
    used, for example, for a spacer embedded in a gas-gap rectangle.
    """

    region_id: str
    material_id: str
    bounds: WorldBounds2D
    object_id: str | None = None
    role: str = "material_region"
    geometry: Mapping[str, Any] = field(default_factory=dict)
    metadata: Mapping[str, Any] = field(default_factory=dict)
    priority: int = 0

    def __post_init__(self) -> None:
        if not self.region_id.strip():
            raise WorldDefinitionError("region_id must be non-empty")
        if not self.material_id.strip():
            raise WorldDefinitionError(
                f"WORLD region {self.region_id!r} requires a material_id"
            )
        if self.object_id is not None and not self.object_id.strip():
            raise WorldDefinitionError("object_id must be non-empty when supplied")
        if not isinstance(self.priority, int):
            raise WorldDefinitionError("WORLD region priority must be an integer")

    def contains_point(self, x_m: float, z_m: float, *, atol_m: float = 1e-15) -> bool:
        if not self.bounds.contains_point(x_m, z_m, atol_m=atol_m):
            return False
        geometry_type = str(self.geometry.get("type", "box"))
        if geometry_type == "oblique_slice":
            theta = float(self.geometry["theta_rad"])
            offset = float(self.geometry["b_m"])
            u = float(x_m)
            x_m = u * np.cos(theta) + offset * np.sin(theta)
            y_m = offset * np.cos(theta) - u * np.sin(theta)
            if not (
                float(self.geometry["y_min_m"]) - atol_m
                <= y_m
                <= float(self.geometry["y_max_m"]) + atol_m
            ):
                return False
            if not (
                float(self.geometry["source_x_min_m"]) - atol_m
                <= x_m
                <= float(self.geometry["source_x_max_m"]) + atol_m
            ):
                return False
            source_geometry = self.geometry.get("source_geometry", {})
            geometry_type = str(source_geometry.get("type", "box"))
            if geometry_type == "circle":
                cx = float(source_geometry["center_x_m"])
                cz = float(source_geometry["center_z_m"])
                radius = float(source_geometry["radius_m"])
                return bool((x_m - cx) ** 2 + (z_m - cz) ** 2 <= radius**2 + atol_m**2)
            if geometry_type == "convex_polygon":
                vertices = np.asarray(source_geometry.get("vertices_m"), dtype=float)
                if vertices.ndim != 2 or vertices.shape[0] < 3 or vertices.shape[1] != 2:
                    raise WorldDefinitionError(
                        f"convex polygon region {self.region_id!r} requires finite Nx2 vertices_m"
                    )
                edges = np.roll(vertices, -1, axis=0) - vertices
                relative = np.asarray([x_m, z_m]) - vertices
                cross = edges[:, 0] * relative[:, 1] - edges[:, 1] * relative[:, 0]
                edge_scale = max(float(np.max(np.linalg.norm(edges, axis=1))), 1e-30)
                tol = float(atol_m) * edge_scale
                return bool(np.all(cross >= -tol) or np.all(cross <= tol))
            return True
        if geometry_type in {"box", "rectangle"}:
            return True
        if geometry_type == "circle":
            cx = float(self.geometry["center_x_m"])
            cz = float(self.geometry["center_z_m"])
            radius = float(self.geometry["radius_m"])
            if not np.isfinite(radius) or radius <= 0.0:
                raise WorldDefinitionError(
                    f"circle region {self.region_id!r} requires positive radius_m"
                )
            return bool((x_m - cx) ** 2 + (z_m - cz) ** 2 <= radius**2 + atol_m**2)
        if geometry_type == "convex_polygon":
            vertices = np.asarray(self.geometry.get("vertices_m"), dtype=float)
            if (
                vertices.ndim != 2
                or vertices.shape[0] < 3
                or vertices.shape[1] != 2
                or np.any(~np.isfinite(vertices))
            ):
                raise WorldDefinitionError(
                    f"convex polygon region {self.region_id!r} requires finite Nx2 vertices_m"
                )
            edges = np.roll(vertices, -1, axis=0) - vertices
            relative = np.asarray([float(x_m), float(z_m)]) - vertices
            cross = edges[:, 0] * relative[:, 1] - edges[:, 1] * relative[:, 0]
            edge_scale = max(float(np.max(np.linalg.norm(edges, axis=1))), 1e-30)
            tol = float(atol_m) * edge_scale
            return bool(np.all(cross >= -tol) or np.all(cross <= tol))
        raise WorldDefinitionError(
            f"unsupported WORLD geometry type {geometry_type!r} for region {self.region_id!r}"
        )


def register_terminal_id(identifiers, node, boundary):
    """Assign the explicit circuit terminal for a prescribed mesh node."""
    label = boundary.get("terminal_id")
    if label is None:
        return
    if not isinstance(label, str) or not label.strip():
        raise WorldDefinitionError("Dirichlet terminal_id must be a non-empty string")
    if identifiers.setdefault(node, label) != label:
        raise WorldDefinitionError("conflicting terminal IDs on one WORLD mesh node")


@dataclass(frozen=True)
class WorldSurface2D:
    """Axis-aligned zero-thickness physical surface living inside WORLD.

    ``orientation='horizontal'`` means constant z and an x span.
    ``orientation='vertical'`` means constant x and a z span.

    A surface may carry a boundary condition, for example
    ``{'type': 'dirichlet', 'value_V': 6000.0}``. Detector electrodes can
    therefore be internal WORLD surfaces when the surrounding atmosphere is
    included in the computational domain.
    """

    surface_id: str
    orientation: str
    coordinate_m: float
    span_min_m: float
    span_max_m: float
    object_id: str | None = None
    role: str = "surface"
    boundary_condition: Mapping[str, Any] = field(default_factory=dict)
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.surface_id.strip():
            raise WorldDefinitionError("surface_id must be non-empty")
        if self.orientation not in {"horizontal", "vertical"}:
            raise WorldDefinitionError(
                "WORLD surface orientation must be 'horizontal' or 'vertical'"
            )
        values = np.asarray(
            [self.coordinate_m, self.span_min_m, self.span_max_m], dtype=float
        )
        if np.any(~np.isfinite(values)):
            raise WorldDefinitionError("WORLD surface coordinates must be finite")
        if not self.span_max_m > self.span_min_m:
            raise WorldDefinitionError("WORLD surface requires span_max_m > span_min_m")
        if self.object_id is not None and not self.object_id.strip():
            raise WorldDefinitionError("surface object_id must be non-empty when supplied")
        bc_type = self.boundary_condition.get("type")
        if bc_type is not None and bc_type not in {"dirichlet", "natural"}:
            raise WorldDefinitionError(
                "WORLD surface boundary condition type must be 'dirichlet' or 'natural'"
            )
        if bc_type == "dirichlet":
            value = self.boundary_condition.get("value_V")
            if value is None or not np.isfinite(float(value)):
                raise WorldDefinitionError(
                    f"Dirichlet surface {self.surface_id!r} requires finite value_V"
                )


@dataclass(frozen=True)
class WorldPoint2D:
    """One zero-dimensional physical point inside WORLD.

    Point boundary conditions are useful for an explicitly modelled finite-
    conductivity feed: the material route occupies ordinary WORLD regions and
    only its source-contact node is prescribed by the external supply.
    """

    point_id: str
    x_m: float
    z_m: float
    object_id: str | None = None
    role: str = "point"
    boundary_condition: Mapping[str, Any] = field(default_factory=dict)
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.point_id.strip():
            raise WorldDefinitionError("point_id must be non-empty")
        if not np.isfinite(self.x_m) or not np.isfinite(self.z_m):
            raise WorldDefinitionError("WORLD point coordinates must be finite")
        if self.object_id is not None and not self.object_id.strip():
            raise WorldDefinitionError("point object_id must be non-empty when supplied")
        bc_type = self.boundary_condition.get("type")
        if bc_type is not None and bc_type != "dirichlet":
            raise WorldDefinitionError(
                "WORLD point boundary condition type must be 'dirichlet'"
            )
        if bc_type == "dirichlet":
            value = self.boundary_condition.get("value_V")
            if value is None or not np.isfinite(float(value)):
                raise WorldDefinitionError(
                    f"Dirichlet point {self.point_id!r} requires finite value_V"
                )


@dataclass(frozen=True)
class WorldObject2D:
    """Logical object living inside WORLD, for example one RPC detector."""

    object_id: str
    kind: str
    region_ids: tuple[str, ...]
    surface_ids: tuple[str, ...] = ()
    point_ids: tuple[str, ...] = ()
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
        if len(set(self.surface_ids)) != len(self.surface_ids):
            raise WorldDefinitionError(
                f"WORLD object {self.object_id!r} contains duplicate surface ids"
            )
        if len(set(self.point_ids)) != len(self.point_ids):
            raise WorldDefinitionError(
                f"WORLD object {self.object_id!r} contains duplicate point ids"
            )


@dataclass(frozen=True)
class World2D:
    """Complete x-z geometry and material definition for one simulation."""

    world_id: str
    bounds: WorldBounds2D
    fill_material_id: str
    regions: tuple[WorldRegion2D, ...] = ()
    surfaces: tuple[WorldSurface2D, ...] = ()
    points: tuple[WorldPoint2D, ...] = ()
    objects: tuple[WorldObject2D, ...] = ()
    environment: "WorldEnvironment2D | None" = None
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

        surface_ids = [surface.surface_id for surface in self.surfaces]
        if len(set(surface_ids)) != len(surface_ids):
            raise WorldDefinitionError("WORLD surface ids must be unique")
        for surface in self.surfaces:
            if surface.orientation == "horizontal":
                inside = (
                    self.bounds.z_min_m <= surface.coordinate_m <= self.bounds.z_max_m
                    and surface.span_min_m >= self.bounds.x_min_m
                    and surface.span_max_m <= self.bounds.x_max_m
                )
            else:
                inside = (
                    self.bounds.x_min_m <= surface.coordinate_m <= self.bounds.x_max_m
                    and surface.span_min_m >= self.bounds.z_min_m
                    and surface.span_max_m <= self.bounds.z_max_m
                )
            if not inside:
                raise WorldDefinitionError(
                    f"WORLD surface {surface.surface_id!r} lies outside WORLD bounds"
                )

        point_ids = [point.point_id for point in self.points]
        if len(set(point_ids)) != len(point_ids):
            raise WorldDefinitionError("WORLD point ids must be unique")
        for point in self.points:
            if not self.bounds.contains_point(point.x_m, point.z_m):
                raise WorldDefinitionError(
                    f"WORLD point {point.point_id!r} lies outside WORLD bounds"
                )

        object_ids = [obj.object_id for obj in self.objects]
        if len(set(object_ids)) != len(object_ids):
            raise WorldDefinitionError("WORLD object ids must be unique")

        known_regions = set(region_ids)
        known_surfaces = set(surface_ids)
        known_points = set(point_ids)
        known_objects = set(object_ids)
        for obj in self.objects:
            unknown_regions = sorted(set(obj.region_ids).difference(known_regions))
            if unknown_regions:
                raise WorldDefinitionError(
                    f"WORLD object {obj.object_id!r} references unknown regions: "
                    + ", ".join(unknown_regions)
                )
            unknown_surfaces = sorted(set(obj.surface_ids).difference(known_surfaces))
            if unknown_surfaces:
                raise WorldDefinitionError(
                    f"WORLD object {obj.object_id!r} references unknown surfaces: "
                    + ", ".join(unknown_surfaces)
                )
            unknown_points = sorted(set(obj.point_ids).difference(known_points))
            if unknown_points:
                raise WorldDefinitionError(
                    f"WORLD object {obj.object_id!r} references unknown points: "
                    + ", ".join(unknown_points)
                )
        for region in self.regions:
            if region.object_id is not None and region.object_id not in known_objects:
                raise WorldDefinitionError(
                    f"WORLD region {region.region_id!r} references unknown object "
                    f"{region.object_id!r}"
                )
        for surface in self.surfaces:
            if surface.object_id is not None and surface.object_id not in known_objects:
                raise WorldDefinitionError(
                    f"WORLD surface {surface.surface_id!r} references unknown object "
                    f"{surface.object_id!r}"
                )
        for point in self.points:
            if point.object_id is not None and point.object_id not in known_objects:
                raise WorldDefinitionError(
                    f"WORLD point {point.point_id!r} references unknown object "
                    f"{point.object_id!r}"
                )

        if self.environment is not None:
            self.environment.validate_for_world(self)

    def region(self, region_id: str) -> WorldRegion2D:
        for region in self.regions:
            if region.region_id == region_id:
                return region
        raise KeyError(region_id)

    def region_at_point(
        self,
        x_m: float,
        z_m: float,
        *,
        atol_m: float = 1e-15,
    ) -> WorldRegion2D | None:
        """Return the effective material region at one WORLD point.

        Region precedence exactly matches the rasterizer: larger priority wins;
        for equal priority, a later region in ``world.regions`` wins.
        ``None`` denotes the WORLD fill material.
        """

        if not self.bounds.contains_point(x_m, z_m, atol_m=atol_m):
            raise WorldDefinitionError("environment/material query lies outside WORLD bounds")
        winner: WorldRegion2D | None = None
        winner_key: tuple[int, int] | None = None
        for index, region in enumerate(self.regions):
            if region.contains_point(x_m, z_m, atol_m=atol_m):
                key = (region.priority, index)
                if winner_key is None or key >= winner_key:
                    winner = region
                    winner_key = key
        return winner

    def surface(self, surface_id: str) -> WorldSurface2D:
        for surface in self.surfaces:
            if surface.surface_id == surface_id:
                return surface
        raise KeyError(surface_id)

    def point(self, point_id: str) -> WorldPoint2D:
        for point in self.points:
            if point.point_id == point_id:
                return point
        raise KeyError(point_id)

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
    point. Environmental state lives on ``world`` and may therefore evolve with
    future mechanics/thermodynamics by replacing the WORLD value in the next
    state.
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
