from __future__ import annotations

"""Clip a complete WORLD setup to the rectangular region solved by the EQS model."""

from dataclasses import replace
from math import cos, isfinite, radians, sin
from typing import Mapping

from mrpc_sim.stage0_setup.world import (
    WorldBounds2D,
    WorldDefinitionError,
)


_DOMAIN_KEYS = (
    "x0_mm", "y0_mm", "z0_mm", "delta_x_mm", "delta_y_mm", "delta_z_mm"
)


def domain_bounds_m(cfg: Mapping) -> tuple[float, float, float, float, float, float] | None:
    """Return DOMAIN min/max bounds in metres; absent DOMAIN means solve all WORLD."""
    block = cfg.get("domain")
    if block is None:
        return None
    if not isinstance(block, Mapping):
        raise WorldDefinitionError("domain must be an object")
    missing = [key for key in _DOMAIN_KEYS if key not in block]
    if missing:
        raise WorldDefinitionError("domain is missing " + ", ".join(missing))
    try:
        x0, y0, z0, dx, dy, dz = (float(block[key]) for key in _DOMAIN_KEYS)
    except (TypeError, ValueError) as exc:
        raise WorldDefinitionError("domain values must be finite numbers") from exc
    values = (x0, y0, z0, dx, dy, dz)
    if any(not isfinite(value) for value in values):
        raise WorldDefinitionError("domain values must be finite numbers")
    if min(dx, dy, dz) <= 0.0:
        raise WorldDefinitionError("domain extents delta_x_mm, delta_y_mm and delta_z_mm must be positive")
    scale = 1e-3
    return (
        (x0 - dx / 2.0) * scale, (x0 + dx / 2.0) * scale,
        (y0 - dy / 2.0) * scale, (y0 + dy / 2.0) * scale,
        (z0 - dz / 2.0) * scale, (z0 + dz / 2.0) * scale,
    )


def _line_rect_u_interval(x0: float, x1: float, y0: float, y1: float,
                          theta_deg: float, b_m: float):
    theta = radians(theta_deg)
    st, ct = sin(theta), cos(theta)
    corners = ((x0, y0), (x1, y0), (x1, y1), (x0, y1))
    cuts = []
    tolerance = 1e-12
    for first, second in zip(corners, corners[1:] + corners[:1]):
        f0 = st * first[0] + ct * first[1] - b_m
        f1 = st * second[0] + ct * second[1] - b_m
        if abs(f0) <= tolerance:
            cuts.append(first)
        if abs(f1) <= tolerance:
            cuts.append(second)
        elif f0 * f1 < 0.0:
            fraction = f0 / (f0 - f1)
            cuts.append((first[0] + fraction * (second[0] - first[0]),
                         first[1] + fraction * (second[1] - first[1])))
    unique = []
    for point in cuts:
        if not any(abs(point[0] - other[0]) < tolerance and
                   abs(point[1] - other[1]) < tolerance for other in unique):
            unique.append(point)
    if len(unique) < 2:
        return None
    u = [ct * x - st * y for x, y in unique]
    return min(u), max(u)


def _section_x_interval(cfg: Mapping, bounds) -> tuple[float, float]:
    section = cfg.get("geometry_slice_2d")
    if not isinstance(section, Mapping):
        return bounds[0], bounds[1]
    if "theta_deg" in section or "b_mm" in section:
        if "theta_deg" not in section or "b_mm" not in section:
            raise WorldDefinitionError(
                "geometry_slice_2d must define both theta_deg and b_mm"
            )
        theta = float(section["theta_deg"])
        b_m = float(section["b_mm"]) * 1e-3
        if not isfinite(theta) or not isfinite(b_m):
            raise WorldDefinitionError(
                "geometry_slice_2d theta_deg and b_mm must be finite"
            )
        interval = _line_rect_u_interval(*bounds[:4], theta, b_m)
        if interval is None:
            raise WorldDefinitionError("the selected 2D section does not intersect DOMAIN")
        return interval
    plane = str(section.get("plane", "xz")).lower().replace("-", "")
    coordinate = float(section.get("coordinate_mm", 0.0)) * 1e-3
    if plane == "xz":
        if not bounds[2] <= coordinate <= bounds[3]:
            raise WorldDefinitionError("the selected x-z slice lies outside DOMAIN")
        return bounds[0], bounds[1]
    if plane == "yz":
        if not bounds[0] <= coordinate <= bounds[1]:
            raise WorldDefinitionError("the selected y-z slice lies outside DOMAIN")
        return bounds[2], bounds[3]
    raise WorldDefinitionError(f"unsupported geometry_slice_2d plane {plane!r}")


def clip_world_setup_to_domain(setup, cfg: Mapping, *, dimension: str):
    """Return a setup clipped to DOMAIN; the omitted exterior has natural flux BCs.

    Geometry and materials are first constructed for all of WORLD. This function
    only restricts the world passed to the solver and preserves the original
    WORLD bounds in metadata for inspection and validation.
    """
    bounds = domain_bounds_m(cfg)
    if bounds is None:
        return setup
    world = setup.world
    if isinstance(cfg.get("geometry_slice_2d"), Mapping):
        from mrpc_sim.stage0_setup.rpc_world import _world_bounds_and_origin

        source_bounds, _, _, _ = _world_bounds_and_origin(dict(cfg))
    else:
        source_bounds = world.bounds
    wx0, wx1 = source_bounds.x_min_m, source_bounds.x_max_m
    wz0, wz1 = source_bounds.z_min_m, source_bounds.z_max_m
    x0, x1, y0, y1, z0, z1 = bounds
    tolerance = 1e-12
    if x0 < wx0 - tolerance or x1 > wx1 + tolerance or z0 < wz0 - tolerance or z1 > wz1 + tolerance:
        raise WorldDefinitionError("DOMAIN must lie inside the x-z extent of WORLD")
    world3d = cfg.get("world3d")
    uses_world3d = (
        str(dimension).upper() == "3D"
        or (
            isinstance(world3d, Mapping)
            and isinstance(cfg.get("geometry_slice_2d"), Mapping)
        )
    )
    if uses_world3d:
        if not isinstance(world3d, Mapping) or "y_min_mm" not in world3d or "y_max_mm" not in world3d:
            raise WorldDefinitionError("3D DOMAIN requires world3d y bounds")
        wy0 = float(world3d["y_min_mm"]) * 1e-3
        wy1 = float(world3d["y_max_mm"]) * 1e-3
        if not isfinite(wy0) or not isfinite(wy1) or wy1 <= wy0:
            raise WorldDefinitionError("WORLD y bounds must be finite and increasing")
        if y0 < wy0 - tolerance or y1 > wy1 + tolerance:
            raise WorldDefinitionError("DOMAIN must lie inside the y extent of WORLD")
        feed = cfg.get("hv_feed")
        if isinstance(feed, Mapping):
            terminal_y = float(feed.get("detector_tap_y_mm", 0.0)) * 1e-3
            if not y0 - tolerance <= terminal_y <= y1 + tolerance:
                raise WorldDefinitionError(
                    "DOMAIN excludes the finite-HV-feed terminal plane in y"
                )

    # Keep the complete RPC stack and its voltage boundaries. Lateral DOMAIN
    # cuts can be scanned independently; z cuts through the stack are invalid
    # for the current gap-column model.
    detector_bounds = setup.detector.metadata.get("bounds")
    if detector_bounds is not None and (
        z0 > detector_bounds.z_min_m + tolerance
        or z1 < detector_bounds.z_max_m - tolerance
    ):
        raise WorldDefinitionError(
            "DOMAIN z extent must contain the complete RPC stack, including its electrodes"
        )

    if str(dimension).upper() == "2D":
        sx0, sx1 = _section_x_interval(cfg, bounds)
    else:
        sx0, sx1 = x0, x1
    sx0, sx1 = max(sx0, world.bounds.x_min_m), min(sx1, world.bounds.x_max_m)
    if sx1 <= sx0 + tolerance:
        raise WorldDefinitionError("the selected 2D section does not cross DOMAIN")
    sz0, sz1 = max(wz0, z0), min(wz1, z1)
    sz0, sz1 = max(world.bounds.z_min_m, sz0), min(world.bounds.z_max_m, sz1)
    clipped_bounds = WorldBounds2D(sx0, sx1, sz0, sz1)

    regions = []
    for region in world.regions:
        rb = region.bounds
        rx0, rx1 = max(rb.x_min_m, sx0), min(rb.x_max_m, sx1)
        rz0, rz1 = max(rb.z_min_m, sz0), min(rb.z_max_m, sz1)
        if rx1 <= rx0 + tolerance or rz1 <= rz0 + tolerance:
            continue
        regions.append(replace(region, bounds=WorldBounds2D(rx0, rx1, rz0, rz1)))

    surfaces = []
    for surface in world.surfaces:
        if surface.orientation == "horizontal":
            if not sz0 - tolerance <= surface.coordinate_m <= sz1 + tolerance:
                continue
            lo, hi = max(surface.span_min_m, sx0), min(surface.span_max_m, sx1)
        else:
            if not sx0 - tolerance <= surface.coordinate_m <= sx1 + tolerance:
                continue
            lo, hi = max(surface.span_min_m, sz0), min(surface.span_max_m, sz1)
        if hi <= lo + tolerance:
            continue
        surfaces.append(replace(surface, span_min_m=lo, span_max_m=hi))

    points = [point for point in world.points if clipped_bounds.contains_point(point.x_m, point.z_m)]
    removed_terminals = [
        point.point_id for point in world.points
        if point.boundary_condition.get("type") == "dirichlet"
        and point.point_id not in {retained.point_id for retained in points}
    ]
    if removed_terminals:
        raise WorldDefinitionError(
            "DOMAIN excludes required voltage terminal(s): " + ", ".join(removed_terminals)
        )

    region_ids = {region.region_id for region in regions}
    surface_ids = {surface.surface_id for surface in surfaces}
    point_ids = {point.point_id for point in points}
    objects = tuple(
        replace(
            obj,
            region_ids=tuple(item for item in obj.region_ids if item in region_ids),
            surface_ids=tuple(item for item in obj.surface_ids if item in surface_ids),
            point_ids=tuple(item for item in obj.point_ids if item in point_ids),
        )
        for obj in world.objects
    )
    clipped_world = replace(
        world,
        world_id=f"{world.world_id}_domain",
        bounds=clipped_bounds,
        regions=tuple(regions),
        surfaces=tuple(surfaces),
        points=tuple(points),
        objects=objects,
        environment=None,
        outer_boundary={"type": "natural_insulating"},
        metadata={
            **dict(world.metadata),
            "simulation_domain_m": bounds,
            "source_world_bounds_m": (wx0, wx1, wz0, wz1),
            "domain_boundary_condition": "natural_insulating",
        },
    )
    return replace(setup, simulation_domain=clipped_world)


def config_for_domain(cfg: Mapping, *, dimension: str):
    """Return a config whose 3D y mesh spans DOMAIN rather than all of WORLD."""
    from copy import deepcopy

    out = deepcopy(cfg)
    bounds = domain_bounds_m(out)
    if bounds is None:
        return out
    if str(dimension).upper() == "3D":
        out.setdefault("world3d", {})["y_min_mm"] = bounds[2] * 1e3
        out["world3d"]["y_max_mm"] = bounds[3] * 1e3
    return out
