from __future__ import annotations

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

    critical = {0.0, L}
    for xc in centers:
        for off in (-med_hw, -fine_hw, -spacer_hw, spacer_hw, fine_hw, med_hw):
            pos = xc + off
            if 0.0 < pos < L:
                critical.add(float(pos))
    critical = sorted(critical)

    edges = [0.0]
    x = 0.0
    while x < L - 1e-15:
        dmin = float(np.min(np.abs(centers - x)))
        step = fine if dmin <= fine_hw else medium if dmin <= med_hw else coarse
        next_critical = min([c for c in critical if c > x] + [L])
        step = min(step, next_critical - x)
        x = min(L, x + step)
        if x - edges[-1] > 1e-15:
            edges.append(x)

    edges = np.asarray(edges)
    return edges, 0.5 * (edges[:-1] + edges[1:]), np.diff(edges)
