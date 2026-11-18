from __future__ import annotations

"""Unused generic conforming mesher retained as a legacy fragment.

The active WORLD path uses the detector-aware mesh in stage0_setup.rpc_world.
"""

import numpy as np

from mrpc_sim.stage0_setup.world import World2D, WorldDefinitionError


def _subdivide_axis(critical, target_step_m: float) -> np.ndarray:
    values = np.asarray(sorted(set(float(v) for v in critical)), dtype=float)
    if len(values) < 2:
        raise WorldDefinitionError("WORLD mesh axis requires at least two coordinates")
    if not np.isfinite(target_step_m) or target_step_m <= 0.0:
        raise WorldDefinitionError("WORLD target mesh step must be positive")
    nodes = [values[0]]
    for left, right in zip(values[:-1], values[1:]):
        n = max(1, int(np.ceil((right - left) / target_step_m - 1e-12)))
        nodes.extend(np.linspace(left, right, n + 1)[1:])
    return np.asarray(nodes, dtype=float)

def world_critical_coordinates(world: World2D) -> tuple[np.ndarray, np.ndarray]:
    """Return geometry/surface coordinates that must be explicit mesh nodes."""

    x = [world.bounds.x_min_m, world.bounds.x_max_m]
    z = [world.bounds.z_min_m, world.bounds.z_max_m]
    for region in world.regions:
        b = region.bounds
        x.extend([b.x_min_m, b.x_max_m])
        z.extend([b.z_min_m, b.z_max_m])
        if str(region.geometry.get("type", "box")) == "circle":
            x.append(float(region.geometry["center_x_m"]))
            z.append(float(region.geometry["center_z_m"]))
    for surface in world.surfaces:
        if surface.orientation == "horizontal":
            z.append(surface.coordinate_m)
            x.extend([surface.span_min_m, surface.span_max_m])
        else:
            x.append(surface.coordinate_m)
            z.extend([surface.span_min_m, surface.span_max_m])
    for point in world.points:
        x.append(point.x_m)
        z.append(point.z_m)
    return np.asarray(sorted(set(x))), np.asarray(sorted(set(z)))

def build_world_conforming_mesh(
    world: World2D,
    *,
    max_dx_m: float,
    max_dz_m: float,
) -> tuple[np.ndarray, np.ndarray]:
    """Build a simple region/surface-conforming Cartesian WORLD mesh.

    This is the generic fallback mesher. Detector-specific mesh policies may add
    further local refinement, but they must still span the same WORLD and retain
    these critical coordinates.
    """

    critical_x, critical_z = world_critical_coordinates(world)
    return (
        _subdivide_axis(critical_x, max_dx_m),
        _subdivide_axis(critical_z, max_dz_m),
    )
