from __future__ import annotations

"""Shared geometry helpers for the canonical temporal 2D model."""

import numpy as np


def spacer_centers_by_gap_mm(cfg: dict, layout: str) -> list[np.ndarray]:
    """Return every spacer center in every gap, expressed in millimetres.

    The optional ``geometry.spacer_center_offsets_mm_by_gap`` form supports
    more than one spacer cross section in a gap. Values are offsets from the
    lateral-domain center. Existing aligned/staggered configurations retain
    their historical one-center-per-gap behavior when the override is absent.
    """

    geometry = cfg["geometry"]
    n_gaps = int(geometry["n_gaps"])
    domain_mm = float(geometry["domain_mm"])
    domain_center_mm = 0.5 * domain_mm
    explicit = geometry.get("spacer_center_offsets_mm_by_gap")
    if explicit is not None:
        if not isinstance(explicit, list) or len(explicit) != n_gaps:
            raise ValueError(
                "geometry.spacer_center_offsets_mm_by_gap must contain one "
                "list per gas gap"
            )
        centers = []
        for gap_index, offsets in enumerate(explicit):
            values = np.asarray(offsets, dtype=float)
            if values.ndim != 1 or not len(values) or not np.isfinite(values).all():
                raise ValueError(
                    "each spacer_center_offsets_mm_by_gap entry must be a "
                    f"non-empty finite list (gap {gap_index + 1})"
                )
            gap_centers = domain_center_mm + values
            if np.any(gap_centers <= 0.0) or np.any(gap_centers >= domain_mm):
                raise ValueError("all spacer centers must lie inside the x domain")
            if len(np.unique(gap_centers)) != len(gap_centers):
                raise ValueError("spacer centers within one gap must be unique")
            centers.append(np.sort(gap_centers))
        return centers

    if layout == "aligned":
        center = domain_center_mm + float(geometry["aligned_offset_mm"])
        return [np.asarray([center], dtype=float) for _ in range(n_gaps)]
    if layout == "staggered":
        offsets = np.asarray(geometry["stagger_offsets_mm"], dtype=float)
        if offsets.shape != (n_gaps,):
            raise ValueError("stagger_offsets_mm must contain one value per gas gap")
        return [
            np.asarray([domain_center_mm + offset], dtype=float)
            for offset in offsets
        ]
    raise ValueError("layout must be 'aligned' or 'staggered'")


def all_spacer_centers_mm(cfg: dict, layout: str) -> np.ndarray:
    """Return the flattened unique set of spacer centers."""

    by_gap = spacer_centers_by_gap_mm(cfg, layout)
    return np.unique(np.concatenate(by_gap))
