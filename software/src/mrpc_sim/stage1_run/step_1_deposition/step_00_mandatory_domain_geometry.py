"""Read-only export of the resolved 2D DOMAIN, independent of EQS mesh.

This is an adapter to the existing geometry authority, not a geometry builder.
It exports the actual section, including clipped region bounds and shape
descriptors. Bounds restrict each shape; a descriptor alone is not the active
region. A represented strip is a 2D reduction, not reconstructed 3D geometry.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import json
from types import MappingProxyType
from collections.abc import Mapping

import numpy as np

from mrpc_sim.stage0_setup.rpc_world import RPCWorldSetup
from .deposition_contracts import DepositionError


def _plain(value):
    """Finite JSON-like physical descriptors, with no mutable aliases."""
    if isinstance(value, np.ndarray):
        return _plain(value.tolist())
    if isinstance(value, np.generic):
        return _plain(value.item())
    if isinstance(value, Mapping):
        if any(not isinstance(k, str) for k in value):
            raise DepositionError("geometry descriptor keys must be strings")
        return {k: _plain(v) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return [_plain(v) for v in value]
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float) and np.isfinite(value):
        return 0.0 if value == 0 else value
    raise DepositionError("unsupported or nonfinite geometry descriptor")


def _freeze(value):
    if isinstance(value, dict):
        return MappingProxyType({k: _freeze(v) for k, v in value.items()})
    if isinstance(value, list):
        return tuple(_freeze(v) for v in value)
    return value


def _bounds(b):
    return [float(b.x_min_m), float(b.x_max_m),
            float(b.z_min_m), float(b.z_max_m)]


@dataclass(frozen=True)
class SectionFrame:
    """Map native (u,z) coordinates to the declared section in (x,y,z).

    Native 2D without cross_section metadata uses a conventional x-z
    embedding at y=0, explicitly not a measured physical 3D slice.
    """
    kind: str
    origin_xy_m: tuple[float, float]
    axis_u_xy: tuple[float, float]

    def position_xyz_m(self, u_m, z_m):
        u, z = np.broadcast_arrays(np.asarray(u_m, dtype=float),
                                   np.asarray(z_m, dtype=float))
        if not np.all(np.isfinite(u)) or not np.all(np.isfinite(z)):
            raise DepositionError("section coordinates must be finite")
        x = self.origin_xy_m[0] + self.axis_u_xy[0] * u
        y = self.origin_xy_m[1] + self.axis_u_xy[1] * u
        return np.stack((x, y, z), axis=-1)


def _frame(world):
    section = world.metadata.get("cross_section")
    if section is None:
        return SectionFrame("native_2d", (0., 0.), (1., 0.))
    if not isinstance(section, Mapping):
        raise DepositionError("invalid resolved section metadata")
    try:
        if section.get("type") == "theta_b":
            theta = np.deg2rad(float(section["theta_deg"]))
            b = float(section["b_mm"]) * 1e-3
            if not np.isfinite(theta) or not np.isfinite(b):
                raise ValueError("nonfinite section")
            s, c = float(np.sin(theta)), float(np.cos(theta))
            return SectionFrame("oblique", (b*s, b*c), (c, -s))
        plane = section["plane"]
        b = float(section["coordinate_mm"]) * 1e-3
        if not np.isfinite(b):
            raise ValueError("nonfinite section")
        if plane == "xz":
            return SectionFrame("xz", (0., b), (1., 0.))
        if plane == "yz":
            return SectionFrame("yz", (b, 0.), (0., 1.))
    except (KeyError, TypeError, ValueError) as exc:
        raise DepositionError("invalid resolved section metadata") from exc
    raise DepositionError("unsupported resolved section")


@dataclass(frozen=True, eq=False)
class DomainGeometry2D:
    """Detached immutable snapshot of the existing resolved section geometry.

    The ID hashes the represented physical geometry and declared depth,
    not EQS mesh, current voltages, or external WORLD bounds. Region order
    is preserved because equal-priority overlap may be order dependent.
    Surface/point electrical conditions are descriptive setup data, not
    the current applied HV commands. No gas-facing receiver tessellation
    or authentication of an external kernel is implied by this export.
    """
    geometry_id: str
    frame: SectionFrame
    represented_depth_m: float
    bounds_uz_m: tuple[float, float, float, float]
    fill_material_id: str
    regions: tuple
    surfaces: tuple
    points: tuple
    objects: tuple
    outer_boundary: Mapping
    clipped: bool

    @property
    def gas_gaps(self):
        return tuple(r for r in self.regions if r["role"] == "gas_gap")

    @property
    def spacers(self):
        return tuple(r for r in self.regions if r["role"] == "spacer")


def _role_metadata(metadata):
    # Physical identifiers used by the existing RPC geometry. Do not copy
    # WORLD bounds, unrelated runtime metadata or the entire source config.
    keys = ("gap_index", "plate_index", "spacer_index", "spacer_shape",
            "disk_profile", "component", "side", "electrode",
            "source_region_id", "source_surface_id", "source_geometry")
    return {k: metadata[k] for k in keys if k in metadata}


def export_domain_geometry(setup, *, dimension, represented_depth_m):
    """Export setup.active_world after the existing clipping/slicing stage.

    Only actual 2D sections are supported. The dimension is mandatory
    because the existing 3D setup also carries a World2D cross section.
    Use the represented depth from the numerical model, not detector depth.
    Call once per resolved geometry; reuse across electrical states.
    """
    if not isinstance(setup, RPCWorldSetup):
        raise DepositionError("DOMAIN export requires a resolved RPCWorldSetup")
    if dimension != "2D":
        raise DepositionError("DOMAIN export currently supports only 2D")
    if isinstance(represented_depth_m, (bool, np.bool_)):
        raise DepositionError("represented depth must be positive and finite")
    try:
        depth = float(represented_depth_m)
    except (TypeError, ValueError) as exc:
        raise DepositionError("represented depth must be positive and finite") from exc
    if not np.isfinite(depth) or depth <= 0:
        raise DepositionError("represented depth must be positive and finite")
    world = setup.active_world
    frame = _frame(world)
    regions = _plain([dict(region_id=r.region_id, material_id=r.material_id,
                           object_id=r.object_id, role=r.role, priority=r.priority,
                           bounds_uz_m=_bounds(r.bounds), geometry=r.geometry,
                           metadata=_role_metadata(r.metadata)) for r in world.regions])
    surfaces = _plain([dict(surface_id=s.surface_id, object_id=s.object_id,
                            role=s.role, orientation=s.orientation,
                            coordinate_m=s.coordinate_m, span_min_m=s.span_min_m,
                            span_max_m=s.span_max_m,
                            boundary_condition=s.boundary_condition,
                            metadata=_role_metadata(s.metadata)) for s in world.surfaces])
    points = _plain([dict(point_id=q.point_id, object_id=q.object_id, role=q.role,
                          u_m=q.x_m, z_m=q.z_m,
                          boundary_condition=q.boundary_condition,
                          metadata=_role_metadata(q.metadata)) for q in world.points])
    objects = _plain([dict(object_id=o.object_id, kind=o.kind,
                           region_ids=o.region_ids, surface_ids=o.surface_ids,
                           point_ids=o.point_ids) for o in world.objects])
    def physical_boundaries(items):
        return [{**item, "boundary_condition": {
            k: v for k, v in item["boundary_condition"].items()
            if k in ("type", "terminal_id")
        }} for item in items]
    outer = _plain(world.outer_boundary)
    payload = _plain(dict(
        schema="domain-section-v1", frame_kind=frame.kind,
        origin_xy_m=frame.origin_xy_m, axis_u_xy=frame.axis_u_xy,
        depth_m=depth, bounds_uz_m=_bounds(world.bounds),
        fill_material_id=world.fill_material_id, regions=regions,
        surfaces=physical_boundaries(surfaces), points=physical_boundaries(points),
        objects=objects, outer_boundary_type=outer.get("type"),
    ))
    digest = sha256(json.dumps(payload, sort_keys=True, separators=(",", ":"),
                               allow_nan=False).encode("utf-8")).hexdigest()
    return DomainGeometry2D(
        "domain-section-v1:" + digest, frame, depth, tuple(_bounds(world.bounds)),
        world.fill_material_id, _freeze(regions), _freeze(surfaces),
        _freeze(points), _freeze(objects), _freeze(outer),
        setup.simulation_domain is not None,
    )
