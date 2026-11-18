from __future__ import annotations

"""Axis-aligned 2D cross-sections of the configured 3D RPC WORLD."""

from dataclasses import replace
from math import sqrt
from typing import Mapping

import numpy as np

from mrpc_sim.stage0_setup.rpc_world import RPCWorldSetup, RUNTIME_SPACER_ID
from mrpc_sim.stage0_setup.world import (
    World2D,
    WorldBounds2D,
    WorldDefinitionError,
    WorldRegion2D,
)
from mrpc_sim.stage0_setup.world_mesh import EQSMaterial2D


def _plane_config(cfg: Mapping[str, object]) -> tuple[str, float]:
    raw = cfg.get("geometry_slice_2d", {})
    if not isinstance(raw, Mapping):
        raise WorldDefinitionError("geometry_slice_2d must be an object")
    plane = str(raw.get("plane", "xz")).lower().replace("-", "")
    if plane not in {"xz", "yz"}:
        raise WorldDefinitionError("geometry_slice_2d.plane must be 'xz' or 'yz'")
    coordinate = float(raw.get("coordinate_mm", 0.0)) * 1e-3
    if not np.isfinite(coordinate):
        raise WorldDefinitionError("geometry_slice_2d.coordinate_mm must be finite")
    return plane, coordinate


def _region_z_interval_at_x(region: WorldRegion2D, x_m: float):
    b = region.bounds
    if x_m < b.x_min_m - 1e-12 or x_m > b.x_max_m + 1e-12:
        return None
    shape = str(region.geometry.get("type", "box"))
    if shape in {"box", "rectangle"}:
        return b.z_min_m, b.z_max_m
    if shape == "circle":
        cx = float(region.geometry["center_x_m"])
        cz = float(region.geometry["center_z_m"])
        radius = float(region.geometry["radius_m"])
        dx = x_m - cx
        if abs(dx) > radius:
            return None
        dz = sqrt(max(0.0, radius * radius - dx * dx))
        return max(b.z_min_m, cz - dz), min(b.z_max_m, cz + dz)
    if shape == "convex_polygon":
        vertices = np.asarray(region.geometry["vertices_m"], dtype=float)
        intersections = []
        for a, b_vertex in zip(vertices, np.roll(vertices, -1, axis=0)):
            xa, za = a
            xb, zb = b_vertex
            if min(xa, xb) - 1e-12 <= x_m <= max(xa, xb) + 1e-12:
                if np.isclose(xa, xb, atol=1e-14):
                    intersections.extend((za, zb))
                else:
                    fraction = (x_m - xa) / (xb - xa)
                    if -1e-12 <= fraction <= 1.0 + 1e-12:
                        intersections.append(za + fraction * (zb - za))
        if not intersections:
            return None
        return max(b.z_min_m, min(intersections)), min(b.z_max_m, max(intersections))
    raise WorldDefinitionError(f"unsupported slice geometry {shape!r}")


def _y_extent_for_region(region: WorldRegion2D, cfg: Mapping[str, object]):
    role = region.role
    feed = cfg.get("hv_feed", {}) or {}
    geometry3d = cfg.get("geometry3d", {}) or {}
    domain = float(cfg["geometry"]["domain_mm"]) * 1e-3
    if role in {"resistive_plate", "gas_gap", "side_closure"}:
        return -0.5 * domain, 0.5 * domain
    if role == "spacer":
        length = float(geometry3d.get("spacer_length_mm", domain * 1e3)) * 1e-3
        length = min(length, float(cfg["world3d"]["y_max_mm"] - cfg["world3d"]["y_min_mm"]) * 1e-3)
        return -0.5 * length, 0.5 * length
    center = float(feed.get("detector_tap_y_mm", 0.0)) * 1e-3
    if role in {"conductive_lead", "connector_insulation"}:
        depth = float(feed.get("depth_mm", 0.0)) * 1e-3
        if role == "connector_insulation":
            depth += 2.0 * float(feed.get("insulation_thickness_mm", 0.0)) * 1e-3
        return center - 0.5 * depth, center + 0.5 * depth
    if role == "hv_source_enclosure":
        depth = float(feed.get("housing_depth_mm", feed.get("depth_mm", 0.0))) * 1e-3
        return center - 0.5 * depth, center + 0.5 * depth
    return float(cfg["world3d"]["y_min_mm"]) * 1e-3, float(cfg["world3d"]["y_max_mm"]) * 1e-3


def _clip_region(region, bounds, *, x_m=None, y_interval=None):
    if x_m is None:
        left, right = region.bounds.x_min_m, region.bounds.x_max_m
        zlo, zhi = region.bounds.z_min_m, region.bounds.z_max_m
        geometry = dict(region.geometry)
    else:
        interval = _region_z_interval_at_x(region, x_m)
        if interval is None:
            return None
        left, right = y_interval
        zlo, zhi = interval
        geometry = {"type": "box"}
    left, right = max(left, bounds.x_min_m), min(right, bounds.x_max_m)
    zlo, zhi = max(zlo, bounds.z_min_m), min(zhi, bounds.z_max_m)
    if right <= left + 1e-15 or zhi <= zlo + 1e-15:
        return None
    return replace(
        region,
        bounds=WorldBounds2D(left, right, zlo, zhi),
        geometry=geometry,
    )


def _disk_spacer_regions(setup, cfg, plane, coordinate, bounds):
    geometry3d = cfg.get("geometry3d", {}) or {}
    if geometry3d.get("spacer_geometry") != "disk":
        return []
    diameter = float(geometry3d.get("disk_spacer_diameter_mm", 0.0)) * 1e-3
    if diameter <= 0.0:
        raise WorldDefinitionError("3D disk spacers require positive disk_spacer_diameter_mm")
    centers_by_gap = geometry3d.get("disk_spacer_centers_xy_mm_by_gap")
    if centers_by_gap is None:
        centers = geometry3d.get("disk_spacer_centers_xy_mm", [])
        centers_by_gap = [centers] * int(cfg["geometry"]["n_gaps"])
    gaps = setup.detector.metadata["gap_bounds_z_m"]
    if len(centers_by_gap) != len(gaps):
        raise WorldDefinitionError("3D disk spacer centers must be specified for every gas gap")
    radius = 0.5 * diameter
    out = []
    for gap_index, (centers, (zlo, zhi)) in enumerate(zip(centers_by_gap, gaps)):
        for index, pair in enumerate(centers):
            if len(pair) != 2:
                raise WorldDefinitionError("disk spacer centers must be [x_mm, y_mm] pairs")
            cx, cy = (float(value) * 1e-3 for value in pair)
            cx += float(setup.detector.metadata["origin_x_m"])
            delta = (coordinate - cy) if plane == "xz" else (coordinate - cx)
            if abs(delta) >= radius:
                continue
            half_span = sqrt(max(0.0, radius * radius - delta * delta))
            center = cx if plane == "xz" else cy
            lo, hi = max(bounds.x_min_m, center - half_span), min(bounds.x_max_m, center + half_span)
            if hi <= lo:
                continue
            out.append(WorldRegion2D(
                region_id=f"slice_disk_g{gap_index}_{index}",
                material_id=RUNTIME_SPACER_ID,
                object_id=setup.detector_object_id,
                bounds=WorldBounds2D(lo, hi, float(zlo), float(zhi)),
                role="spacer",
                geometry={"type": "box"},
                metadata={"gap_index": gap_index, "spacer_index": index, "source_geometry": "3d_disk"},
                priority=110,
            ))
    return out


def _add_electrode_slice_materials(setup, cfg, plane, coordinate, bounds, detector_bounds, regions, materials):
    block = (cfg.get("geometry3d", {}) or {}).get("electrode_model")
    if not isinstance(block, Mapping):
        return
    base = str(block.get("base_material", "")).lower()
    if base not in {"copper", "resistive_paint"}:
        raise WorldDefinitionError("3D electrode_model.base_material must be copper or resistive_paint")
    thickness = float(block.get("layer_thickness_mm", 0.0)) * 1e-3
    if not np.isfinite(thickness) or thickness <= 0.0:
        raise WorldDefinitionError("3D electrode layer thickness must be positive")
    base_id = "__runtime_rpc_copper_electrode__" if block.get("base_material") == "copper" else "__runtime_rpc_paint_electrode__"
    if base_id not in materials:
        if base == "copper":
            sigma = float(block.get("conductivity_S_m", 5.8e7))
            kind = "copper_electrode"
        else:
            sigma = 1.0 / (float(block["surface_resistivity_ohm_square"]) * thickness)
            kind = "resistive_paint_electrode"
        materials[base_id] = EQSMaterial2D(base_id, float(block.get("epsilon_r", 1.0)), sigma, kind)
    transverse_min, transverse_max = detector_bounds.x_min_m, detector_bounds.x_max_m
    side = float(cfg["geometry"]["domain_mm"]) * 1e-3
    in_detector = (
        -0.5 * side <= coordinate <= 0.5 * side
        if plane == "xz"
        else float(setup.detector.metadata["origin_x_m"]) <= coordinate
        <= float(setup.detector.metadata["origin_x_m"]) + side
    )
    if not in_detector:
        return
    z0, z1 = detector_bounds.z_min_m, detector_bounds.z_max_m
    for label, lo, hi in (("bottom", z0 - thickness, z0), ("top", z1, z1 + thickness)):
        lo, hi = max(lo, bounds.z_min_m), min(hi, bounds.z_max_m)
        if hi <= lo:
            continue
        regions.append(WorldRegion2D(
            region_id=f"slice_{label}_electrode_coating",
            material_id=base_id,
            object_id=setup.detector_object_id,
            bounds=WorldBounds2D(transverse_min, transverse_max, lo, hi),
            role="electrode_coating",
            priority=120,
        ))

    pattern = str(block.get("silver_pattern", "none")).lower()
    if pattern == "none":
        return
    if pattern not in {"frame", "frame_cross"}:
        raise WorldDefinitionError("3D electrode_model.silver_pattern must be none, frame, or frame_cross")
    silver_id = "__runtime_rpc_silver_electrode__"
    silver_sigma = float(block.get("silver_conductivity_S_m", 6.3e7))
    silver_eps = float(block.get("silver_epsilon_r", 1.0))
    materials[silver_id] = EQSMaterial2D(
        silver_id, silver_eps, silver_sigma, "silver_electrode"
    )
    width = float(block["silver_width_mm"]) * 1e-3
    inset = float(block.get("frame_centerline_inset_mm", block.get("frame_inset_mm"))) * 1e-3
    x_local = coordinate - float(setup.detector.metadata["origin_x_m"])
    y_local = coordinate + 0.5 * side
    fixed, varying = (y_local, "x") if plane == "xz" else (x_local, "y")
    intervals = []

    def add_interval(lo, hi):
        lo, hi = max(inset - 0.5 * width, lo), min(side - inset + 0.5 * width, hi)
        if hi > lo:
            intervals.append((lo, hi))

    inner_lo, inner_hi = inset + 0.5 * width, side - inset - 0.5 * width
    bands = ((inset - 0.5 * width, inset + 0.5 * width),
             (side - inset - 0.5 * width, side - inset + 0.5 * width))
    if varying == "x":
        if inner_lo <= fixed <= inner_hi:
            for lo, hi in bands:
                add_interval(lo, hi)
        if any(lo <= fixed <= hi for lo, hi in bands):
            add_interval(inner_lo, inner_hi)
        if pattern == "frame_cross":
            center_lo, center_hi = 0.5 * side - 0.5 * width, 0.5 * side + 0.5 * width
            if center_lo <= fixed <= center_hi:
                add_interval(inner_lo, inner_hi)
            if inner_lo <= fixed <= inner_hi:
                add_interval(center_lo, center_hi)
    else:
        if inner_lo <= fixed <= inner_hi:
            for lo, hi in bands:
                add_interval(lo, hi)
        if any(lo <= fixed <= hi for lo, hi in bands):
            add_interval(inner_lo, inner_hi)
        if pattern == "frame_cross":
            center_lo, center_hi = 0.5 * side - 0.5 * width, 0.5 * side + 0.5 * width
            if center_lo <= fixed <= center_hi:
                add_interval(inner_lo, inner_hi)
            if inner_lo <= fixed <= inner_hi:
                add_interval(center_lo, center_hi)

    if not intervals:
        return
    for index, (lo_local, hi_local) in enumerate(intervals):
        lo = (float(setup.detector.metadata["origin_x_m"]) + lo_local
              if plane == "xz" else -0.5 * side + lo_local)
        hi = (float(setup.detector.metadata["origin_x_m"]) + hi_local
              if plane == "xz" else -0.5 * side + hi_local)
        lo, hi = max(lo, bounds.x_min_m), min(hi, bounds.x_max_m)
        if hi <= lo:
            continue
        for label, zlo, zhi in (
            ("bottom", z0 - thickness - float(block.get("silver_thickness_mm", 0.0)) * 1e-3,
             z0 - thickness),
            ("top", z1 + thickness,
             z1 + thickness + float(block.get("silver_thickness_mm", 0.0)) * 1e-3),
        ):
            zlo, zhi = max(zlo, bounds.z_min_m), min(zhi, bounds.z_max_m)
            if zhi <= zlo:
                continue
            regions.append(WorldRegion2D(
                region_id=f"slice_{label}_silver_trace_{index}",
                material_id=silver_id,
                object_id=setup.detector_object_id,
                bounds=WorldBounds2D(lo, hi, zlo, zhi),
                role="electrode_trace",
                priority=130,
            ))


def slice_rpc_world_setup(setup: RPCWorldSetup, cfg: dict) -> RPCWorldSetup:
    """Project the physical 3D setup onto the configured x-z or y-z plane."""
    plane, coordinate = _plane_config(cfg)
    world3d = cfg.get("world3d")
    if not isinstance(world3d, Mapping) or not {"y_min_mm", "y_max_mm"} <= set(world3d):
        raise WorldDefinitionError("a 2D slice of 3D geometry requires world3d y bounds")
    original = setup.world
    if plane == "xz":
        bounds = original.bounds
        detector_bounds = setup.detector.metadata["bounds"]
        origin_u = float(setup.detector.metadata["origin_x_m"])
        detector_span = float(setup.detector.metadata["width_m"])
    else:
        bounds = WorldBounds2D(
            float(world3d["y_min_mm"]) * 1e-3,
            float(world3d["y_max_mm"]) * 1e-3,
            original.bounds.z_min_m,
            original.bounds.z_max_m,
        )
        side = float(cfg["geometry"]["domain_mm"]) * 1e-3
        origin_u = -0.5 * side
        detector_span = side
        detector_bounds = WorldBounds2D(
            origin_u, origin_u + side,
            float(setup.detector.metadata["origin_z_m"]),
            float(setup.detector.metadata["origin_z_m"]) + float(setup.detector.metadata["height_m"]),
        )

    regions = []
    for region in original.regions:
        if region.role == "spacer" and (cfg.get("geometry3d", {}) or {}).get("spacer_geometry") == "disk":
            continue
        if plane == "xz":
            if region.role in {"resistive_plate", "gas_gap", "side_closure"}:
                half_detector_y = 0.5 * float(cfg["geometry"]["domain_mm"]) * 1e-3
                if abs(coordinate) > half_detector_y + 1e-12:
                    continue
            if region.role in {"spacer", "conductive_lead", "connector_insulation", "hv_source_enclosure"}:
                ylo, yhi = _y_extent_for_region(region, cfg)
                if not ylo - 1e-12 <= coordinate <= yhi + 1e-12:
                    continue
            projected = _clip_region(region, bounds)
        else:
            z_interval = _region_z_interval_at_x(region, coordinate)
            if z_interval is None:
                continue
            y_interval = _y_extent_for_region(region, cfg)
            projected = _clip_region(region, bounds, x_m=coordinate, y_interval=y_interval)
        if projected is not None:
            regions.append(projected)
    regions.extend(_disk_spacer_regions(setup, cfg, plane, coordinate, bounds))

    # Re-express the detector's physical terminal surfaces and source contacts
    # in the slice coordinate. A cut must intersect the detector for its broad
    # electrode surfaces to appear.
    detector_x0 = float(setup.detector.metadata["origin_x_m"])
    detector_x1 = detector_x0 + float(setup.detector.metadata["width_m"])
    half_y = 0.5 * float(cfg["geometry"]["domain_mm"]) * 1e-3
    intersects_detector = (
        -half_y - 1e-12 <= coordinate <= half_y + 1e-12
        if plane == "xz" else detector_x0 - 1e-12 <= coordinate <= detector_x1 + 1e-12
    )
    surfaces = []
    if intersects_detector:
        for surface in original.surfaces:
            if surface.orientation == "horizontal":
                surfaces.append(replace(surface, span_min_m=origin_u,
                                        span_max_m=origin_u + detector_span))
            elif plane == "xz":
                surfaces.append(surface)
    points = []
    feed = cfg.get("hv_feed", {}) or {}
    for point in original.points:
        if plane == "xz":
            tap_y = float(feed.get("detector_tap_y_mm", 0.0)) * 1e-3
            if not np.isclose(coordinate, tap_y, atol=1e-12):
                continue
            u = point.x_m
        else:
            if not np.isclose(coordinate, point.x_m, atol=1e-12):
                continue
            u = float(feed.get("detector_tap_y_mm", 0.0)) * 1e-3
        if bounds.contains_point(u, point.z_m):
            points.append(replace(point, x_m=u))

    materials = dict(setup.materials)
    _add_electrode_slice_materials(
        setup, cfg, plane, coordinate, bounds, detector_bounds, regions, materials
    )
    new_detector = replace(
        setup.detector,
        region_ids=tuple(region.region_id for region in regions if region.object_id == setup.detector_object_id),
        surface_ids=tuple(surface.surface_id for surface in surfaces if surface.object_id == setup.detector_object_id),
        point_ids=tuple(point.point_id for point in points if point.object_id == setup.detector_object_id),
        metadata={
            **dict(setup.detector.metadata),
            "bounds": detector_bounds,
            "origin_x_m": origin_u,
            "width_m": detector_span,
            "cross_section_plane": plane,
            "cross_section_coordinate_m": coordinate,
        },
    )
    known_regions = {region.region_id for region in regions}
    known_surfaces = {surface.surface_id for surface in surfaces}
    known_points = {point.point_id for point in points}
    objects = []
    for obj in original.objects:
        if obj.object_id == setup.detector_object_id:
            objects.append(new_detector)
        else:
            objects.append(replace(
                obj,
                region_ids=tuple(item for item in obj.region_ids if item in known_regions),
                surface_ids=tuple(item for item in obj.surface_ids if item in known_surfaces),
                point_ids=tuple(item for item in obj.point_ids if item in known_points),
            ))
    sliced_world = World2D(
        world_id=f"{original.world_id}_{plane}_{coordinate * 1e3:g}mm",
        bounds=bounds,
        fill_material_id=original.fill_material_id,
        regions=tuple(regions),
        surfaces=tuple(surfaces),
        points=tuple(points),
        objects=tuple(objects),
        outer_boundary=original.outer_boundary,
        metadata={**dict(original.metadata), "source_3d_world": original.world_id,
                  "cross_section": {"plane": plane, "coordinate_mm": coordinate * 1e3}},
    )
    return replace(setup, world=sliced_world, materials=materials)

