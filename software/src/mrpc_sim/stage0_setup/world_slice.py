from __future__ import annotations

"""Axis-aligned and arbitrary-plane 2D sections of a configured 3D RPC WORLD."""

from dataclasses import replace
from math import sqrt
from typing import Mapping

import numpy as np

from mrpc_sim.stage0_setup.rpc_world import RPCWorldSetup, RUNTIME_SPACER_ID
from mrpc_sim.stage0_setup.geometry_dimensions import detector_domain_y_mm
from mrpc_sim.stage0_setup.world import (
    World2D,
    WorldBounds2D,
    WorldDefinitionError,
    WorldPoint2D,
    WorldRegion2D,
    WorldSurface2D,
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
    domain = detector_domain_y_mm(cfg) * 1e-3
    if role in {"resistive_plate", "gas_gap", "side_closure"}:
        return -0.5 * domain, 0.5 * domain
    if role == "spacer":
        length = float(geometry3d.get("spacer_length_mm", domain * 1e3)) * 1e-3
        length = min(
            length,
            float(cfg["world3d"]["y_max_mm"] - cfg["world3d"]["y_min_mm"]) * 1e-3,
            domain,
        )
        return -0.5 * length, 0.5 * length
    center = float(feed.get("detector_tap_y_mm", 0.0)) * 1e-3
    if role in {"conductive_lead", "connector_insulation"}:
        depth = float(feed.get("depth_mm", feed.get("width_mm", 0.0))) * 1e-3
        if role == "connector_insulation":
            depth += 2.0 * float(feed.get("insulation_thickness_mm", 0.0)) * 1e-3
        return center - 0.5 * depth, center + 0.5 * depth
    if role == "hv_source_enclosure":
        depth = float(
            feed.get("housing_depth_mm", feed.get("depth_mm", feed.get("width_mm", 0.0)))
        ) * 1e-3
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
    width_x = float(cfg["geometry"]["domain_mm"]) * 1e-3
    width_y = detector_domain_y_mm(cfg) * 1e-3
    detector_x0 = float(setup.detector.metadata["origin_x_m"])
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
    in_detector = (
        -0.5 * width_y <= coordinate <= 0.5 * width_y
        if plane == "xz"
        else detector_x0 <= coordinate <= detector_x0 + width_x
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
    if pattern in {"suspended_end_contacts", "suspended_end_and_center_contacts"}:
        if plane != "xz":
            raise WorldDefinitionError(
                "Suspended silver contacts are defined for an x-z slice through the HV feed"
            )
        silver_id = "__runtime_rpc_silver_electrode__"
        silver_sigma = float(block.get("silver_conductivity_S_m", 6.3e7))
        silver_eps = float(block.get("silver_epsilon_r", 1.0))
        materials[silver_id] = EQSMaterial2D(
            silver_id, silver_eps, silver_sigma, "silver_electrode"
        )
        rail_thickness = float(block.get("silver_thickness_mm", 0.5)) * 1e-3
        air_gap = float(block.get("silver_air_gap_mm", 1.0)) * 1e-3
        pillar_width = float(block.get("silver_pillar_width_mm", 5.0)) * 1e-3
        inset = float(block.get("frame_centerline_inset_mm", 0.0)) * 1e-3
        if min(rail_thickness, air_gap, pillar_width) <= 0.0 or inset < 0.0:
            raise WorldDefinitionError("Suspended silver dimensions must be positive")
        support_fractions = (0.0, 1.0)
        if pattern == "suspended_end_and_center_contacts":
            support_fractions = (0.0, 0.5, 1.0)
        rail_x0 = detector_x0 + inset
        rail_x1 = detector_x0 + width_x - inset
        if rail_x1 <= rail_x0:
            raise WorldDefinitionError("Suspended silver frame inset leaves no rail span")
        for side, paint_outer_z, direction in (
            ("bottom", z0 - thickness, -1.0),
            ("top", z1 + thickness, 1.0),
        ):
            rail_inner_z = paint_outer_z + direction * air_gap
            rail_outer_z = rail_inner_z + direction * rail_thickness
            rail_lo, rail_hi = sorted((rail_inner_z, rail_outer_z))
            rail_lo, rail_hi = max(rail_lo, bounds.z_min_m), min(rail_hi, bounds.z_max_m)
            xlo, xhi = max(rail_x0, bounds.x_min_m), min(rail_x1, bounds.x_max_m)
            if rail_hi > rail_lo and xhi > xlo:
                regions.append(WorldRegion2D(
                    region_id=f"slice_{side}_suspended_silver_rail",
                    material_id=silver_id,
                    object_id=setup.detector_object_id,
                    bounds=WorldBounds2D(xlo, xhi, rail_lo, rail_hi),
                    role="electrode_trace",
                    priority=130,
                ))
            pillar_zlo, pillar_zhi = sorted((paint_outer_z, rail_inner_z))
            pillar_zlo, pillar_zhi = max(pillar_zlo, bounds.z_min_m), min(pillar_zhi, bounds.z_max_m)
            if pillar_zhi <= pillar_zlo:
                continue
            for index, fraction in enumerate(support_fractions):
                center_x = rail_x0 + fraction * (rail_x1 - rail_x0)
                pillar_lo = max(center_x - 0.5 * pillar_width, bounds.x_min_m)
                pillar_hi = min(center_x + 0.5 * pillar_width, bounds.x_max_m)
                if pillar_hi <= pillar_lo:
                    continue
                regions.append(WorldRegion2D(
                    region_id=f"slice_{side}_silver_contact_pillar_{index}",
                    material_id=silver_id,
                    object_id=setup.detector_object_id,
                    bounds=WorldBounds2D(pillar_lo, pillar_hi, pillar_zlo, pillar_zhi),
                    role="electrode_trace",
                    priority=140,
                ))
        return
    if pattern not in {"frame", "frame_cross"}:
        raise WorldDefinitionError("3D electrode_model.silver_pattern must be none, frame, frame_cross, suspended_end_contacts, or suspended_end_and_center_contacts")
    silver_id = "__runtime_rpc_silver_electrode__"
    silver_sigma = float(block.get("silver_conductivity_S_m", 6.3e7))
    silver_eps = float(block.get("silver_epsilon_r", 1.0))
    materials[silver_id] = EQSMaterial2D(
        silver_id, silver_eps, silver_sigma, "silver_electrode"
    )
    width = float(block["silver_width_mm"]) * 1e-3
    inset = float(block.get("frame_centerline_inset_mm", block.get("frame_inset_mm"))) * 1e-3
    x_local = coordinate - detector_x0
    y_local = coordinate + 0.5 * width_y
    fixed, varying = (y_local, "x") if plane == "xz" else (x_local, "y")
    varying_width = width_x if varying == "x" else width_y
    fixed_width = width_y if varying == "x" else width_x
    intervals = []

    def add_interval(lo, hi):
        lo, hi = max(inset - 0.5 * width, lo), min(varying_width - inset + 0.5 * width, hi)
        if hi > lo:
            intervals.append((lo, hi))

    inner_lo, inner_hi = inset + 0.5 * width, varying_width - inset - 0.5 * width
    bands = ((inset - 0.5 * width, inset + 0.5 * width),
             (varying_width - inset - 0.5 * width, varying_width - inset + 0.5 * width))
    fixed_inner_lo = inset + 0.5 * width
    fixed_inner_hi = fixed_width - inset - 0.5 * width
    fixed_bands = (
        (inset - 0.5 * width, inset + 0.5 * width),
        (fixed_width - inset - 0.5 * width, fixed_width - inset + 0.5 * width),
    )
    if fixed_inner_lo <= fixed <= fixed_inner_hi:
        for lo, hi in bands:
            add_interval(lo, hi)
    if any(lo <= fixed <= hi for lo, hi in fixed_bands):
        add_interval(inner_lo, inner_hi)
    if pattern == "frame_cross":
        center_lo = 0.5 * fixed_width - 0.5 * width
        center_hi = 0.5 * fixed_width + 0.5 * width
        if center_lo <= fixed <= center_hi:
            add_interval(inner_lo, inner_hi)
        if fixed_inner_lo <= fixed <= fixed_inner_hi:
            add_interval(0.5 * varying_width - 0.5 * width,
                         0.5 * varying_width + 0.5 * width)

    if not intervals:
        return
    for index, (lo_local, hi_local) in enumerate(intervals):
        lo = detector_x0 + lo_local if plane == "xz" else -0.5 * width_y + lo_local
        hi = detector_x0 + hi_local if plane == "xz" else -0.5 * width_y + hi_local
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


def _plane_theta_b(raw: Mapping[str, object]) -> tuple[float, float]:
    try:
        theta_deg = float(raw["theta_deg"])
        offset_m = float(raw["b_mm"]) * 1e-3
    except (KeyError, TypeError, ValueError) as exc:
        raise WorldDefinitionError(
            "geometry_slice_2d requires finite theta_deg and b_mm values"
        ) from exc
    if not np.isfinite(theta_deg) or not np.isfinite(offset_m):
        raise WorldDefinitionError("geometry_slice_2d theta_deg and b_mm must be finite")
    return float(np.deg2rad(theta_deg)), offset_m


def _line_rectangle_u_interval(x_min, x_max, y_min, y_max, theta, offset_m):
    """Return the full u interval where n·(x,y)=b crosses an XY rectangle."""
    sin_theta, cos_theta = np.sin(theta), np.cos(theta)
    corners = ((x_min, y_min), (x_max, y_min), (x_max, y_max), (x_min, y_max))
    points = []
    tolerance = 1e-12
    for first, second in zip(corners, corners[1:] + corners[:1]):
        f_first = sin_theta * first[0] + cos_theta * first[1] - offset_m
        f_second = sin_theta * second[0] + cos_theta * second[1] - offset_m
        if abs(f_first) <= tolerance:
            points.append(first)
        if abs(f_second) <= tolerance:
            points.append(second)
        elif (f_first < -tolerance and f_second > tolerance) or (
            f_first > tolerance and f_second < -tolerance
        ):
            fraction = f_first / (f_first - f_second)
            points.append((
                first[0] + fraction * (second[0] - first[0]),
                first[1] + fraction * (second[1] - first[1]),
            ))
    unique = []
    for point in points:
        if not any(np.linalg.norm(np.asarray(point) - other) <= tolerance for other in unique):
            unique.append(np.asarray(point, dtype=float))
    if len(unique) < 2:
        return None
    u_values = [cos_theta * point[0] - sin_theta * point[1] for point in unique]
    return min(u_values), max(u_values)


def _clip_u_by_affine(interval, coefficient, constant, lower, upper):
    if interval is None:
        return None
    if abs(coefficient) <= 1e-14:
        return interval if lower - 1e-12 <= constant <= upper + 1e-12 else None
    first = (lower - constant) / coefficient
    second = (upper - constant) / coefficient
    lo = max(interval[0], min(first, second))
    hi = min(interval[1], max(first, second))
    return (lo, hi) if hi > lo + 1e-15 else None


def _oblique_region_u_interval(region, y_interval, theta, offset_m, bounds):
    sin_theta, cos_theta = np.sin(theta), np.cos(theta)
    interval = (bounds.x_min_m, bounds.x_max_m)
    interval = _clip_u_by_affine(
        interval, cos_theta, offset_m * sin_theta,
        region.bounds.x_min_m, region.bounds.x_max_m,
    )
    interval = _clip_u_by_affine(
        interval, -sin_theta, offset_m * cos_theta,
        y_interval[0], y_interval[1],
    )
    return interval


def _disk_spacer_regions_oblique(setup, cfg, theta, offset_m, bounds):
    geometry3d = cfg.get("geometry3d", {}) or {}
    if geometry3d.get("spacer_geometry") != "disk":
        return []
    radius = 0.5 * float(geometry3d.get("disk_spacer_diameter_mm", 0.0)) * 1e-3
    if not np.isfinite(radius) or radius <= 0.0:
        raise WorldDefinitionError("3D disk spacers require positive disk_spacer_diameter_mm")
    centers_by_gap = geometry3d.get("disk_spacer_centers_xy_mm_by_gap")
    if centers_by_gap is None:
        centers = geometry3d.get("disk_spacer_centers_xy_mm", [])
        centers_by_gap = [centers] * int(cfg["geometry"]["n_gaps"])
    gaps = setup.detector.metadata["gap_bounds_z_m"]
    if len(centers_by_gap) != len(gaps):
        raise WorldDefinitionError("3D disk spacer centers must be specified for every gas gap")
    sin_theta, cos_theta = np.sin(theta), np.cos(theta)
    origin_x = float(setup.detector.metadata["origin_x_m"])
    regions = []
    for gap_index, (centers, (zlo, zhi)) in enumerate(zip(centers_by_gap, gaps)):
        for spacer_index, pair in enumerate(centers):
            if len(pair) != 2:
                raise WorldDefinitionError("disk spacer centers must be [x_mm, y_mm] pairs")
            cx = origin_x + float(pair[0]) * 1e-3
            cy = float(pair[1]) * 1e-3
            normal_distance = sin_theta * cx + cos_theta * cy
            delta = offset_m - normal_distance
            if abs(delta) >= radius:
                continue
            half_span = sqrt(max(0.0, radius * radius - delta * delta))
            center_u = cos_theta * cx - sin_theta * cy
            lo = max(bounds.x_min_m, center_u - half_span)
            hi = min(bounds.x_max_m, center_u + half_span)
            if hi <= lo:
                continue
            regions.append(WorldRegion2D(
                region_id=f"slice_disk_g{gap_index}_{spacer_index}",
                material_id=RUNTIME_SPACER_ID,
                object_id=setup.detector_object_id,
                bounds=WorldBounds2D(lo, hi, float(zlo), float(zhi)),
                role="spacer",
                geometry={"type": "box"},
                metadata={"gap_index": gap_index, "spacer_index": spacer_index,
                          "source_geometry": "3d_disk"},
                priority=110,
            ))
    return regions


def _add_oblique_electrode_slice_materials(
    setup, cfg, theta, offset_m, bounds, detector_bounds, regions, materials
):
    block = (cfg.get("geometry3d", {}) or {}).get("electrode_model")
    if not isinstance(block, Mapping):
        return
    base = str(block.get("base_material", "")).lower()
    if base not in {"copper", "resistive_paint"}:
        raise WorldDefinitionError("3D electrode_model.base_material must be copper or resistive_paint")
    thickness = float(block.get("layer_thickness_mm", 0.0)) * 1e-3
    if not np.isfinite(thickness) or thickness <= 0.0:
        raise WorldDefinitionError("3D electrode layer thickness must be positive")
    width_x = float(cfg["geometry"]["domain_mm"]) * 1e-3
    width_y = detector_domain_y_mm(cfg) * 1e-3
    x0 = float(setup.detector.metadata["origin_x_m"])
    y0 = -0.5 * width_y
    base_id = "__runtime_rpc_copper_electrode__" if base == "copper" else "__runtime_rpc_paint_electrode__"
    if base_id not in materials:
        if base == "copper":
            sigma, kind = float(block.get("conductivity_S_m", 5.8e7)), "copper_electrode"
        else:
            sigma = 1.0 / (float(block["surface_resistivity_ohm_square"]) * thickness)
            kind = "resistive_paint_electrode"
        materials[base_id] = EQSMaterial2D(base_id, float(block.get("epsilon_r", 1.0)), sigma, kind)

    z0 = float(setup.detector.metadata["origin_z_m"])
    z1 = z0 + float(setup.detector.metadata["height_m"])
    for label, lo, hi in (("bottom", z0 - thickness, z0), ("top", z1, z1 + thickness)):
        lo, hi = max(lo, bounds.z_min_m), min(hi, bounds.z_max_m)
        if hi > lo:
            regions.append(WorldRegion2D(
                region_id=f"slice_{label}_electrode_coating",
                material_id=base_id, object_id=setup.detector_object_id,
                bounds=WorldBounds2D(detector_bounds.x_min_m, detector_bounds.x_max_m, lo, hi),
                role="electrode_coating", priority=120,
            ))

    pattern = str(block.get("silver_pattern", "none")).lower()
    if pattern == "none":
        return
    if pattern not in {"frame", "frame_cross"}:
        raise WorldDefinitionError("3D electrode_model.silver_pattern must be none, frame, or frame_cross")
    silver_id = "__runtime_rpc_silver_electrode__"
    silver_sigma = float(block.get("silver_conductivity_S_m", 6.3e7))
    materials[silver_id] = EQSMaterial2D(
        silver_id, float(block.get("silver_epsilon_r", 1.0)), silver_sigma, "silver_electrode"
    )
    width = float(block["silver_width_mm"]) * 1e-3
    inset = float(block.get("frame_centerline_inset_mm", block.get("frame_inset_mm"))) * 1e-3
    x1, y1 = x0 + width_x, y0 + width_y
    bands = [
        (x0 + inset - width / 2, x0 + inset + width / 2, y0 + inset, y1 - inset),
        (x1 - inset - width / 2, x1 - inset + width / 2, y0 + inset, y1 - inset),
        (x0 + inset, x1 - inset, y0 + inset - width / 2, y0 + inset + width / 2),
        (x0 + inset, x1 - inset, y1 - inset - width / 2, y1 - inset + width / 2),
    ]
    if pattern == "frame_cross":
        center_x, center_y = x0 + width_x / 2, y0 + width_y / 2
        bands.extend((
            (center_x - width / 2, center_x + width / 2, y0 + inset, y1 - inset),
            (x0 + inset, x1 - inset, center_y - width / 2, center_y + width / 2),
        ))
    for index, rectangle in enumerate(bands):
        interval = _line_rectangle_u_interval(*rectangle, theta, offset_m)
        if interval is None:
            continue
        lo = max(interval[0], detector_bounds.x_min_m, bounds.x_min_m)
        hi = min(interval[1], detector_bounds.x_max_m, bounds.x_max_m)
        if hi <= lo:
            continue
        for label, zlo, zhi in (
            ("bottom", z0 - thickness - float(block.get("silver_thickness_mm", 0.0)) * 1e-3,
             z0 - thickness),
            ("top", z1 + thickness,
             z1 + thickness + float(block.get("silver_thickness_mm", 0.0)) * 1e-3),
        ):
            zlo, zhi = max(zlo, bounds.z_min_m), min(zhi, bounds.z_max_m)
            if zhi > zlo:
                regions.append(WorldRegion2D(
                    region_id=f"slice_{label}_silver_trace_{index}",
                    material_id=silver_id, object_id=setup.detector_object_id,
                    bounds=WorldBounds2D(lo, hi, zlo, zhi),
                    role="electrode_trace", priority=130,
                ))


def _slice_rpc_world_setup_oblique(setup, cfg, theta, offset_m):
    original = setup.world
    world3d = cfg.get("world3d")
    if not isinstance(world3d, Mapping) or not {"y_min_mm", "y_max_mm"} <= set(world3d):
        raise WorldDefinitionError("a 2D slice of 3D geometry requires world3d y bounds")
    y_min = float(world3d["y_min_mm"]) * 1e-3
    y_max = float(world3d["y_max_mm"]) * 1e-3
    world_interval = _line_rectangle_u_interval(
        original.bounds.x_min_m, original.bounds.x_max_m, y_min, y_max, theta, offset_m
    )
    if world_interval is None:
        raise WorldDefinitionError("geometry_slice_2d plane does not intersect the 3D WORLD")
    bounds = WorldBounds2D(*world_interval, original.bounds.z_min_m, original.bounds.z_max_m)

    detector_x0 = float(setup.detector.metadata["origin_x_m"])
    detector_x1 = detector_x0 + float(setup.detector.metadata["width_m"])
    detector_y_half = 0.5 * detector_domain_y_mm(cfg) * 1e-3
    detector_interval = _line_rectangle_u_interval(
        detector_x0, detector_x1, -detector_y_half, detector_y_half, theta, offset_m
    )
    if detector_interval is None:
        raise WorldDefinitionError("geometry_slice_2d plane must intersect the RPC detector")
    detector_z0 = float(setup.detector.metadata["origin_z_m"])
    detector_z1 = detector_z0 + float(setup.detector.metadata["height_m"])
    detector_bounds = WorldBounds2D(*detector_interval, detector_z0, detector_z1)

    regions = []
    disk_mode = (cfg.get("geometry3d", {}) or {}).get("spacer_geometry") == "disk"
    for region in original.regions:
        if disk_mode and region.role == "spacer":
            continue
        y_interval = _y_extent_for_region(region, cfg)
        u_interval = _oblique_region_u_interval(region, y_interval, theta, offset_m, bounds)
        if u_interval is None:
            continue
        lo, hi = max(bounds.x_min_m, u_interval[0]), min(bounds.x_max_m, u_interval[1])
        zlo, zhi = max(bounds.z_min_m, region.bounds.z_min_m), min(bounds.z_max_m, region.bounds.z_max_m)
        if hi <= lo + 1e-15 or zhi <= zlo + 1e-15:
            continue
        geometry = {
            "type": "oblique_slice",
            "theta_rad": float(theta),
            "b_m": float(offset_m),
            "y_min_m": float(y_interval[0]),
            "y_max_m": float(y_interval[1]),
            "source_x_min_m": float(region.bounds.x_min_m),
            "source_x_max_m": float(region.bounds.x_max_m),
            "source_geometry": dict(region.geometry),
        }
        regions.append(replace(
            region,
            region_id=f"oblique_{region.region_id}",
            bounds=WorldBounds2D(lo, hi, zlo, zhi),
            geometry=geometry,
            metadata={**dict(region.metadata), "source_region_id": region.region_id},
        ))
    regions.extend(_disk_spacer_regions_oblique(setup, cfg, theta, offset_m, bounds))

    surfaces = []
    for surface in original.surfaces:
        if surface.orientation == "horizontal":
            surfaces.append(replace(
                surface, span_min_m=detector_bounds.x_min_m,
                span_max_m=detector_bounds.x_max_m,
            ))
        elif abs(np.cos(theta)) > 1e-12:
            y_at_surface = (offset_m - np.sin(theta) * surface.coordinate_m) / np.cos(theta)
            if y_min - 1e-12 <= y_at_surface <= y_max + 1e-12:
                u_at_surface = np.cos(theta) * surface.coordinate_m - np.sin(theta) * y_at_surface
                surfaces.append(WorldSurface2D(
                    surface_id=surface.surface_id, orientation="vertical",
                    coordinate_m=float(u_at_surface), span_min_m=surface.span_min_m,
                    span_max_m=surface.span_max_m, object_id=surface.object_id,
                    role=surface.role, boundary_condition=surface.boundary_condition,
                    metadata={**dict(surface.metadata), "source_surface_id": surface.surface_id},
                ))

    points = []
    feed = cfg.get("hv_feed", {}) or {}
    terminal_y = float(feed.get("detector_tap_y_mm", 0.0)) * 1e-3
    sin_theta, cos_theta = np.sin(theta), np.cos(theta)
    for point in original.points:
        if abs(sin_theta * point.x_m + cos_theta * terminal_y - offset_m) > 1e-10:
            continue
        u = cos_theta * point.x_m - sin_theta * terminal_y
        if bounds.contains_point(u, point.z_m):
            points.append(replace(point, x_m=float(u)))
    required_terminals = [
        point for point in original.points
        if point.boundary_condition.get("type") == "dirichlet"
    ]
    retained_ids = {point.point_id for point in points}
    if any(point.point_id not in retained_ids for point in required_terminals):
        raise WorldDefinitionError(
            "the selected 2D plane misses a finite-HV-feed terminal; "
            "choose theta and b so the section contains the feed contacts"
        )

    materials = dict(setup.materials)
    _add_oblique_electrode_slice_materials(
        setup, cfg, theta, offset_m, bounds, detector_bounds, regions, materials
    )
    new_detector = replace(
        setup.detector,
        region_ids=tuple(region.region_id for region in regions if region.object_id == setup.detector_object_id),
        surface_ids=tuple(surface.surface_id for surface in surfaces if surface.object_id == setup.detector_object_id),
        point_ids=tuple(point.point_id for point in points if point.object_id == setup.detector_object_id),
        metadata={
            **dict(setup.detector.metadata), "bounds": detector_bounds,
            "origin_x_m": detector_interval[0],
            "width_m": detector_interval[1] - detector_interval[0],
            "cross_section_plane": {"theta_deg": float(np.rad2deg(theta)), "b_mm": offset_m * 1e3},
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
    cross_section = {"type": "theta_b", "theta_deg": float(np.rad2deg(theta)), "b_mm": offset_m * 1e3}
    sliced_world = World2D(
        world_id=f"{original.world_id}_theta{np.rad2deg(theta):g}_b{offset_m * 1e3:g}mm",
        bounds=bounds, fill_material_id=original.fill_material_id,
        regions=tuple(regions), surfaces=tuple(surfaces), points=tuple(points),
        objects=tuple(objects), outer_boundary=original.outer_boundary,
        metadata={**dict(original.metadata), "source_3d_world": original.world_id,
                  "cross_section": cross_section},
    )
    return replace(setup, world=sliced_world, simulation_domain=None, materials=materials)


def slice_rpc_world_setup(setup: RPCWorldSetup, cfg: dict) -> RPCWorldSetup:
    """Build a 2D WORLD section from an axis-aligned or arbitrary 3D plane."""
    raw_section = cfg.get("geometry_slice_2d", {})
    if isinstance(raw_section, Mapping) and (
        "theta_deg" in raw_section or "b_mm" in raw_section
    ):
        theta, offset_m = _plane_theta_b(raw_section)
        return _slice_rpc_world_setup_oblique(setup, cfg, theta, offset_m)
    plane, coordinate = _plane_config(cfg)
    detector_y_half = 0.5 * detector_domain_y_mm(cfg) * 1e-3
    detector_width_y = 2.0 * detector_y_half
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
        origin_u = -detector_y_half
        detector_span = detector_width_y
        detector_bounds = WorldBounds2D(
            origin_u, origin_u + detector_width_y,
            float(setup.detector.metadata["origin_z_m"]),
            float(setup.detector.metadata["origin_z_m"]) + float(setup.detector.metadata["height_m"]),
        )

    regions = []
    for region in original.regions:
        if region.role == "spacer" and (cfg.get("geometry3d", {}) or {}).get("spacer_geometry") == "disk":
            continue
        if plane == "xz":
            if region.role in {"resistive_plate", "gas_gap", "side_closure"}:
                if abs(coordinate) > detector_y_half + 1e-12:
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
    intersects_detector = (
        -detector_y_half - 1e-12 <= coordinate <= detector_y_half + 1e-12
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
    return replace(setup, world=sliced_world, simulation_domain=None, materials=materials)

