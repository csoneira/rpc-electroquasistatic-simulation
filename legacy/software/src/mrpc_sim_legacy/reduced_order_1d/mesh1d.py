from __future__ import annotations

"""Mesh helpers for the retained reduced-order 1D reference model."""

import numpy as np


def build_uniform_mesh(domain_mm: float, dx_mm: float):
    n = int(round(domain_mm / dx_mm))
    edges = np.linspace(0.0, domain_mm * 1e-3, n + 1)
    return edges, 0.5 * (edges[:-1] + edges[1:]), np.diff(edges)


def build_nonuniform_mesh(domain_mm: float, spacer_centers_mm, cfg_mesh: dict, spacer_width_mm: float):
    """Static local refinement around fixed spacer centers.

    Critical boundaries include spacer edges and refinement-zone boundaries.
    """
    L = domain_mm * 1e-3
    centers = np.asarray(spacer_centers_mm, dtype=float) * 1e-3
    fine = float(cfg_mesh["fine_dx_mm"]) * 1e-3
    medium = float(cfg_mesh["medium_dx_mm"]) * 1e-3
    coarse = float(cfg_mesh["coarse_dx_mm"]) * 1e-3
    fine_hw = float(cfg_mesh["fine_halfwidth_mm"]) * 1e-3
    med_hw = float(cfg_mesh["medium_halfwidth_mm"]) * 1e-3
    spacer_hw = 0.5 * spacer_width_mm * 1e-3
    edge_dx_value = cfg_mesh.get("spacer_edge_dx_mm")
    edge_hw_value = cfg_mesh.get("spacer_edge_halfwidth_mm")
    if (edge_dx_value is None) != (edge_hw_value is None):
        raise ValueError(
            "spacer_edge_dx_mm and spacer_edge_halfwidth_mm must be set together"
        )
    edge_dx = None if edge_dx_value is None else float(edge_dx_value) * 1e-3
    edge_hw = None if edge_hw_value is None else float(edge_hw_value) * 1e-3
    spacer_edges = np.ravel(
        np.column_stack((centers - spacer_hw, centers + spacer_hw))
    )

    critical = {0.0, L}
    for xc in centers:
        for off in (-med_hw, -fine_hw, -spacer_hw, spacer_hw, fine_hw, med_hw):
            pos = xc + off
            if 0.0 < pos < L:
                critical.add(float(pos))
    if edge_hw is not None:
        for edge in spacer_edges:
            for pos in (edge - edge_hw, edge + edge_hw):
                if 0.0 < pos < L:
                    critical.add(float(pos))
    critical = sorted(critical)

    # Subdivide every critical interval independently. Classifying a marching
    # point at a refinement boundary is vulnerable to floating-point drift and
    # previously produced isolated half-width remainder cells at spacer edges.
    edges = [critical[0]]
    for left, right in zip(critical[:-1], critical[1:]):
        midpoint = 0.5 * (left + right)
        dmin = float(np.min(np.abs(centers - midpoint)))
        distance_to_edge = float(np.min(np.abs(spacer_edges - midpoint)))
        if edge_dx is not None and distance_to_edge <= edge_hw:
            target = edge_dx
        else:
            target = fine if dmin <= fine_hw else medium if dmin <= med_hw else coarse
        interval = right - left
        n_cells = max(1, int(np.ceil(interval / target - 1e-12)))
        edges.extend(np.linspace(left, right, n_cells + 1)[1:])

    edges = np.asarray(edges)
    return edges, 0.5 * (edges[:-1] + edges[1:]), np.diff(edges)
