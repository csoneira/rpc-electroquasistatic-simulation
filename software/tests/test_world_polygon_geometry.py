from __future__ import annotations

import numpy as np

from mrpc_sim.stage0_setup.world import WorldBounds2D, WorldRegion2D


def test_convex_polygon_region_contains_trapezoid_interior_and_edges():
    region = WorldRegion2D(
        region_id="trapezoid",
        material_id="spacer",
        bounds=WorldBounds2D(0.0, 2.0, 0.0, 1.0),
        geometry={
            "type": "convex_polygon",
            "vertices_m": (
                (0.0, 0.0),
                (2.0, 0.0),
                (1.5, 1.0),
                (0.5, 1.0),
            ),
        },
    )

    assert region.contains_point(1.0, 0.5)
    assert region.contains_point(0.25, 0.5)
    assert region.contains_point(0.0, 0.0)
    assert not region.contains_point(0.10, 0.9)
    assert not region.contains_point(1.90, 0.9)


def test_convex_polygon_region_is_orientation_independent():
    vertices = np.asarray(
        [
            (0.0, 0.0),
            (2.0, 0.0),
            (1.5, 1.0),
            (0.5, 1.0),
        ]
    )
    clockwise = WorldRegion2D(
        region_id="cw",
        material_id="spacer",
        bounds=WorldBounds2D(0.0, 2.0, 0.0, 1.0),
        geometry={"type": "convex_polygon", "vertices_m": tuple(vertices[::-1])},
    )

    assert clockwise.contains_point(1.0, 0.5)
    assert not clockwise.contains_point(0.10, 0.9)
