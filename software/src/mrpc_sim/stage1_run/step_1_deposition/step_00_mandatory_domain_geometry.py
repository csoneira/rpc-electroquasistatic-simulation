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
            "source_region_id", "source_surface_id", "source_geometry",
            "electrical_branch", "electrical_role", "terminal")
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


@dataclass(frozen=True, eq=False)
class DomainGeometry3D:
    """Resolved volumetric geometry for the supported 3D model.

    Regions retain the actual clipped x-z shape and finite y support or
    true z-axis cylindrical disk shape. Ordered disk overrides follow the
    base region priority order in the existing rasterizer. Surface records
    describe the existing section surface with its detector y span; they
    are not yet authenticated microscopic receiver tessellations.
    """
    geometry_id: str
    bounds_xyz_m: tuple[float, float, float, float, float, float]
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


def _electrode_overlay_regions(model, bounds):
    """Export the existing overlay as physical boxes, not raster cells.

    Partition the footprint at the existing physical feature edges and
    classify each open rectangle with the existing lateral-mask helper.
    The number of boxes depends on the pattern, not the numerical mesh.
    Interfaces have zero volume; z endpoint precedence follows the base
    layer before silver and then the ordered WORLD-region overrides.
    """
    from mrpc_sim.stage0_setup.geometry_dimensions import detector_domain_y_mm

    block = model.electrode_cfg
    if block is None:
        return []
    if not isinstance(block, Mapping) or not block:
        raise DepositionError("invalid resolved 3D electrode layer descriptor")
    pattern = str(block.get("silver_pattern", "none"))
    base = str(block.get("base_material", "")).lower()
    materials = {"copper": "__runtime_rpc_copper_electrode__",
                 "resistive_paint": "__runtime_rpc_paint_electrode__"}
    if (base not in materials or pattern not in ("none", "frame", "frame_cross")
            or materials[base] not in model.materials
            or (pattern != "none" and "__runtime_rpc_silver_electrode__" not in model.materials)):
        raise DepositionError("invalid resolved 3D electrode layer materials or pattern")
    xmin, xmax, ymin, ymax, zmin, zmax = bounds
    x_origin = float(model.cfg.get("world", {}).get("detector_origin_x_mm", 0.))*1e-3
    x_end = x_origin + float(model.cfg["geometry"]["domain_mm"])*1e-3
    half_y = .5*detector_domain_y_mm(model.cfg)*1e-3
    x0, x1 = max(xmin, x_origin), min(xmax, x_end)
    y0, y1 = max(ymin, -half_y), min(ymax, half_y)
    if x1 <= x0 or y1 <= y0:
        return []
    interfaces = model._electrode_z_interfaces_m()
    if len(interfaces) != 6 or not np.all(np.isfinite(interfaces)):
        raise DepositionError("invalid resolved electrode interfaces")
    bottom_outer, bottom_base, bottom, top, top_base, top_outer = interfaces
    if not bottom_outer <= bottom_base < bottom < top < top_base <= top_outer:
        raise DepositionError("invalid resolved electrode thickness")
    priority = min((r.priority for r in model.world.regions), default=0)-2
    regions = []

    def add(role, side, index, xy, interval, material_id, offset):
        lo, hi = max(zmin, interval[0]), min(zmax, interval[1])
        if hi <= lo:
            return
        regions.append(dict(
            region_id=f"rpc_3d_{role}_{side}_{index}",
            material_id=material_id, object_id="rpc_detector_0",
            role=role, priority=priority+offset,
            bounds_xyz_m=(*xy, lo, hi), geometry={"type": "box"},
            metadata={"side": side, "pattern": pattern},
        ))

    for side, interval in (("bottom", (bottom_base, bottom)),
                           ("top", (top, top_base))):
        add("electrode_coating", side, 0, (x0, x1, y0, y1), interval,
            materials[base], 1)
    if pattern != "none":
        # The mesh feature edges mark the ribbon widths, but the mask
        # terminates each frame leg at the perpendicular centerlines.
        # Include those physical cuts here without changing the EQS mesh.
        inset = float(block.get("frame_centerline_inset_mm",
                                block.get("frame_inset_mm"))) * 1e-3
        frame_ends = {
            "x": (x_origin + inset, x_end - inset),
            "y": (-half_y + inset, half_y - inset),
        }

        def edges(axis, lo, hi):
            physical_edges = (*model._electrode_feature_edges_m(axis),
                              *frame_ends[axis])
            return sorted({lo, hi, *(float(v) for v in
                                     physical_edges if lo < v < hi)})
        xs, ys = edges("x", x0, x1), edges("y", y0, y1)
        for j, (ya, yb) in enumerate(zip(ys[:-1], ys[1:])):
            for i, (xa, xb) in enumerate(zip(xs[:-1], xs[1:])):
                if not bool(model._electrode_lateral_mask(
                        .5*(xa+xb), .5*(ya+yb), silver_only=True)):
                    continue
                for side, interval in (("bottom", (bottom_outer, bottom_base)),
                                       ("top", (top_base, top_outer))):
                    add("electrode_trace", side, f"{j}_{i}", (xa, xb, ya, yb),
                        interval, "__runtime_rpc_silver_electrode__", 0)
    return regions


def export_domain_geometry_3d(model):
    """Export the existing resolved 3D construction, not a 2D extrapolation.

    Reuse the model's region y-extent and disk-center helpers. Retain the
    solver's physical region ordering and clipped DOMAIN support. Finite
    electrode layers and supported silver patterns are exported as boxes
    with lower precedence than the original WORLD regions.
    """
    from mrpc_sim.stage0_setup.geometry_dimensions import detector_domain_y_mm
    from mrpc_sim.stage1_run.step_2_eqs_evolution.spatial_model_3d import RPC3DSpatialModel

    if not isinstance(model, RPC3DSpatialModel) or model.dimension != "3D":
        raise DepositionError("3D DOMAIN export requires a resolved 3D RPC model")
    w = model.world
    if w.metadata.get("cross_section") is not None:
        raise DepositionError("3D DOMAIN cannot be exported from a sliced WORLD")
    b = w.bounds
    ymin, ymax = model.y_min_m, model.y_max_m
    bounds = (b.x_min_m, b.x_max_m, ymin, ymax, b.z_min_m, b.z_max_m)
    regions = _electrode_overlay_regions(model, bounds)
    overlay_ids = [r["region_id"] for r in regions]
    for r in w.regions:
        center, half = model._region_y_center(r), model._region_y_half_width(r)
        lo, hi = max(ymin, center-half), min(ymax, center+half)
        if hi <= lo:
            continue
        rb = r.bounds
        regions.append(dict(
            region_id=r.region_id, material_id=r.material_id,
            object_id=r.object_id, role=r.role, priority=r.priority,
            bounds_xyz_m=(rb.x_min_m, rb.x_max_m, lo, hi, rb.z_min_m, rb.z_max_m),
            geometry={"type": "xz_extrusion", "cross_section": r.geometry},
            metadata=_role_metadata(r.metadata),
        ))
    # The 3D rasterizer applies these cylinders after all base regions.
    disk_ids = []
    disk_cfg = model.cfg.get("geometry3d", {})
    if disk_cfg.get("spacer_geometry") == "disk":
        radius = .5*float(disk_cfg["disk_spacer_diameter_mm"])*1e-3
        gap_bounds = w.object("rpc_detector_0").metadata["gap_bounds_z_m"]
        priority = max((r.priority for r in w.regions), default=0)+1
        for g, (z0, z1) in enumerate(gap_bounds):
            for i, (cx, cy) in enumerate(model._disk_spacer_centers_m(g)):
                nearest_x = np.clip(cx, b.x_min_m, b.x_max_m)
                nearest_y = np.clip(cy, ymin, ymax)
                if (cx-nearest_x)**2+(cy-nearest_y)**2 >= radius**2:
                    continue
                x0, x1 = max(b.x_min_m, cx-radius), min(b.x_max_m, cx+radius)
                y0, y1 = max(ymin, cy-radius), min(ymax, cy+radius)
                zlo, zhi = max(b.z_min_m, z0), min(b.z_max_m, z1)
                if x1 <= x0 or y1 <= y0 or zhi <= zlo:
                    continue
                rid = f"rpc_3d_disk_gap_{g}_index_{i}"
                disk_ids.append(rid)
                regions.append(dict(
                    region_id=rid, material_id="__runtime_rpc_spacer__",
                    object_id="rpc_detector_0", role="spacer", priority=priority,
                    bounds_xyz_m=(x0, x1, y0, y1, zlo, zhi),
                    geometry={"type": "cylinder_z", "center_xy_m": (cx, cy),
                              "radius_m": radius},
                    metadata={"gap_index": g, "spacer_index": i},
                ))
    region_ids = {r["region_id"] for r in regions}
    if len(region_ids) != len(regions):
        raise DepositionError("duplicate resolved 3D region identity")
    half = .5*detector_domain_y_mm(model.cfg)*1e-3
    y0, y1 = max(ymin, -half), min(ymax, half)
    surfaces = [dict(surface_id=s.surface_id, object_id=s.object_id,
                     role=s.role, orientation=s.orientation,
                     coordinate_m=s.coordinate_m, span_min_m=s.span_min_m,
                     span_max_m=s.span_max_m, y_span_m=(y0, y1),
                     boundary_condition=s.boundary_condition,
                     metadata=_role_metadata(s.metadata))
                for s in w.surfaces if y1 > y0]
    point_y = float((model.cfg.get("hv_feed") or {}).get("detector_tap_y_mm", 0.))*1e-3
    points = [dict(point_id=q.point_id, object_id=q.object_id, role=q.role,
                   xyz_m=(q.x_m, point_y, q.z_m),
                   boundary_condition=q.boundary_condition,
                   metadata=_role_metadata(q.metadata))
              for q in w.points if ymin <= point_y <= ymax]
    surface_ids = {s["surface_id"] for s in surfaces}
    point_ids = {q["point_id"] for q in points}
    objects = [dict(object_id=o.object_id, kind=o.kind,
                    region_ids=tuple(r for r in o.region_ids if r in region_ids)
                    + (tuple(overlay_ids + disk_ids) if o.object_id == "rpc_detector_0" else ()),
                    surface_ids=tuple(s for s in o.surface_ids if s in surface_ids),
                    point_ids=tuple(q for q in o.point_ids if q in point_ids))
               for o in w.objects]
    def physical_boundaries(items):
        return [{**item, "boundary_condition": {
            k: v for k, v in item["boundary_condition"].items()
            if k in ("type", "terminal_id")
        }} for item in items]
    outer = _plain(w.outer_boundary)
    payload = _plain(dict(
        schema="domain-volume-v1", bounds_xyz_m=bounds,
        fill_material_id=w.fill_material_id, regions=regions,
        surfaces=physical_boundaries(surfaces), points=physical_boundaries(points),
        objects=objects, outer_boundary_type=outer.get("type"),
    ))
    digest = sha256(json.dumps(payload, sort_keys=True, separators=(",", ":"),
                               allow_nan=False).encode("utf-8")).hexdigest()
    return DomainGeometry3D(
        "domain-volume-v1:"+digest, tuple(bounds), w.fill_material_id,
        _freeze(_plain(regions)), _freeze(_plain(surfaces)),
        _freeze(_plain(points)), _freeze(_plain(objects)), _freeze(outer),
        model.setup.simulation_domain is not None,
    )
