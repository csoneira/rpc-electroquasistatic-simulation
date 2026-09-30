from __future__ import annotations

import numpy as np


def _mesh_config(cfg: dict, spacer_shape: str | None = None) -> dict:
    mesh = dict(cfg["temporal2d"]["mesh"])
    if spacer_shape is not None:
        mesh.update(
            cfg["temporal2d"].get("mesh_by_shape", {}).get(spacer_shape, {})
        )
    return mesh


def _subdivide_critical_intervals(
    critical_m,
    feature_m,
    fine_dx_m,
    medium_dx_m,
    coarse_dx_m,
    fine_hw_m,
    medium_hw_m,
):
    critical = sorted(set(float(v) for v in critical_m))
    feature = np.asarray(
        sorted(set(float(v) for v in feature_m)),
        dtype=float,
    )
    edges = [critical[0]]
    for left, right in zip(
        critical[:-1],
        critical[1:],
    ):
        midpoint = 0.5 * (left + right)
        dmin = (
            float(np.min(np.abs(feature - midpoint)))
            if len(feature)
            else np.inf
        )
        if dmin <= fine_hw_m:
            target = fine_dx_m
        elif dmin <= medium_hw_m:
            target = medium_dx_m
        else:
            target = coarse_dx_m
        n = max(
            1,
            int(
                np.ceil(
                    (right - left) / target - 1e-12
                )
            ),
        )
        edges.extend(
            np.linspace(
                left,
                right,
                n + 1,
            )[1:]
        )
    edges = np.asarray(
        edges,
        dtype=float,
    )
    return (
        edges,
        0.5 * (edges[:-1] + edges[1:]),
        np.diff(edges),
    )


def build_temporal_2d_x_mesh(
    cfg: dict,
    layout: str,
    spacer_shape: str,
):
    """Build the full-domain nonuniform x mesh.

    The same 2D equation is solved over the entire domain. Cost savings come
    only from coarsening regions far from spacer geometric features.
    """

    g = cfg["geometry"]
    m = _mesh_config(cfg, spacer_shape)
    domain_mm = float(g["domain_mm"])
    center_mm = 0.5 * domain_mm

    if layout == "aligned":
        centers_mm = [
            center_mm + float(g["aligned_offset_mm"])
        ] * int(g["n_gaps"])
    elif layout == "staggered":
        centers_mm = [
            center_mm + float(v)
            for v in g["stagger_offsets_mm"]
        ]
    else:
        raise ValueError(
            "layout must be 'aligned' or 'staggered'"
        )

    feature_mm = []
    critical_mm = [0.0, domain_mm]

    if spacer_shape == "disk":
        half = (
            0.5
            * float(g["spacer_width_mm"])
        )
        for center in centers_mm:
            feature_mm.extend(
                [
                    center - half,
                    center + half,
                ]
            )
    elif spacer_shape == "fishing_line":
        radius = 0.5 * float(
            cfg["temporal2d"].get(
                "fishing_line_diameter_mm",
                g["gap_mm"],
            )
        )
        for center in centers_mm:
            feature_mm.extend(
                [
                    center - radius,
                    center,
                    center + radius,
                ]
            )
    else:
        raise ValueError(
            "spacer_shape must be 'disk' or 'fishing_line'"
        )

    fine_hw = float(
        m["x_fine_halfwidth_mm"]
    )
    medium_hw = float(
        m["x_medium_halfwidth_mm"]
    )

    for feature in feature_mm:
        for offset in (
            -medium_hw,
            -fine_hw,
            0.0,
            fine_hw,
            medium_hw,
        ):
            x = feature + offset
            if 0.0 < x < domain_mm:
                critical_mm.append(x)

    scale = 1e-3
    return _subdivide_critical_intervals(
        np.asarray(critical_mm) * scale,
        np.asarray(feature_mm) * scale,
        float(m["x_fine_dx_mm"]) * scale,
        float(m["x_medium_dx_mm"]) * scale,
        float(m["x_coarse_dx_mm"]) * scale,
        fine_hw * scale,
        medium_hw * scale,
    )


def build_temporal_2d_z_mesh(cfg: dict, spacer_shape: str | None = None):
    """Build a layer-conforming z mesh across the complete stack."""

    g = cfg["geometry"]
    m = _mesh_config(cfg, spacer_shape)
    n_gaps = int(g["n_gaps"])
    glass_mm = float(g["glass_thickness_mm"])
    gap_mm = float(g["gap_mm"])
    glass_dz = float(m["z_glass_dz_mm"])
    gap_dz = float(m["z_gap_dz_mm"])

    edges_mm = [0.0]
    z = 0.0

    for plate in range(n_gaps + 1):
        n = max(
            1,
            int(
                np.ceil(
                    glass_mm / glass_dz - 1e-12
                )
            ),
        )
        segment = np.linspace(
            z,
            z + glass_mm,
            n + 1,
        )[1:]
        edges_mm.extend(segment)
        z += glass_mm

        if plate < n_gaps:
            n = max(
                1,
                int(
                    np.ceil(
                        gap_mm / gap_dz - 1e-12
                    )
                ),
            )
            segment = np.linspace(
                z,
                z + gap_mm,
                n + 1,
            )[1:]
            edges_mm.extend(segment)
            z += gap_mm

    edges = (
        np.asarray(edges_mm, dtype=float)
        * 1e-3
    )
    return (
        edges,
        0.5 * (edges[:-1] + edges[1:]),
        np.diff(edges),
    )
