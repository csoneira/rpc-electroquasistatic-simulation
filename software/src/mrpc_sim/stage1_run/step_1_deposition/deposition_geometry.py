from __future__ import annotations

"""Geometric construction of discrete surface-deposition transport kernels."""

from typing import Mapping

import numpy as np
from scipy.sparse import coo_matrix, csc_matrix

from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import (
    DepositionError, LocalGapColumnGeometry, SurfaceDepositionComponent,
    SurfaceDepositionKernel,
)


def _append_sparse_entry(
    rows: list[int],
    cols: list[int],
    vals: list[float],
    row: int,
    col: int,
    value: float,
) -> None:
    if value == 0.0:
        return
    rows.append(int(row))
    cols.append(int(col))
    vals.append(float(value))

def _build_sparse(
    rows: list[int],
    cols: list[int],
    vals: list[float],
    shape: tuple[int, int],
) -> csc_matrix:
    matrix = coo_matrix((vals, (rows, cols)), shape=shape, dtype=float).tocsc()
    matrix.eliminate_zeros()
    return matrix

def _spacer_runs(mask: np.ndarray) -> list[tuple[int, int]]:
    idx = np.flatnonzero(mask)
    if idx.size == 0:
        return []
    runs: list[tuple[int, int]] = []
    start = prev = int(idx[0])
    for raw in idx[1:]:
        value = int(raw)
        if value != prev + 1:
            runs.append((start, prev))
            start = value
        prev = value
    runs.append((start, prev))
    return runs

def _base_plate_receiver_layout(
    geometry: LocalGapColumnGeometry,
) -> tuple[np.ndarray, list[int], list[float], list[str], list[str], list[dict]]:
    area = geometry.patch_area_m2.reshape(-1)
    nx = geometry.source_shape[1]
    nodes: list[int] = []
    areas: list[float] = []
    surface_ids: list[str] = []
    kinds: list[str] = []
    metadata: list[dict] = []

    for side, node_matrix in (
        ("lower", geometry.lower_nodes),
        ("upper", geometry.upper_nodes),
    ):
        for g in range(geometry.source_shape[0]):
            surface_id = f"{geometry.surface_id_prefix}:gap{g}:{side}_resistive_surface"
            for i in range(nx):
                source = g * nx + i
                nodes.append(int(node_matrix[g, i]))
                areas.append(float(area[source]))
                surface_ids.append(surface_id)
                kinds.append("resistive_plate_gas_face")
                metadata.append(
                    {
                        "gap_index": g,
                        "x_index": i,
                        "side": side,
                        "assembled_to_eqs": True,
                    }
                )
    return area, nodes, areas, surface_ids, kinds, metadata

def _extended_receiver_layout(
    geometry: LocalGapColumnGeometry,
    *,
    include_spacer_surfaces: bool,
) -> tuple[
    np.ndarray,
    np.ndarray,
    np.ndarray,
    tuple[str, ...],
    tuple[str, ...],
    tuple[Mapping[str, object], ...],
    dict[tuple[int, int, str], int],
]:
    area, nodes, areas, surface_ids, kinds, metadata = _base_plate_receiver_layout(
        geometry
    )
    spacer_rows: dict[tuple[int, int, str], int] = {}

    if include_spacer_surfaces:
        if np.any(geometry.spacer_columns) and geometry.spacer_side_area_m2 is None:
            raise DepositionError(
                "finite spreading near a spacer requires spacer_side_area_m2 so "
                "intercepted charge can be assigned to a physical receiver surface"
            )
        for g in range(geometry.source_shape[0]):
            for segment, (lo, hi) in enumerate(_spacer_runs(geometry.spacer_columns[g])):
                for side in ("left", "right"):
                    row = len(nodes)
                    spacer_rows[(g, segment, side)] = row
                    nodes.append(-1)
                    areas.append(float(geometry.spacer_side_area_m2))
                    surface_ids.append(
                        f"{geometry.surface_id_prefix}:gap{g}:spacer{segment}:{side}_side"
                    )
                    kinds.append("spacer_gas_face")
                    metadata.append(
                        {
                            "gap_index": g,
                            "segment_index": segment,
                            "side": side,
                            "x_index_lo": lo,
                            "x_index_hi": hi,
                            "assembled_to_eqs": False,
                        }
                    )

    return (
        area,
        np.asarray(nodes, dtype=int),
        np.asarray(areas, dtype=float),
        tuple(surface_ids),
        tuple(kinds),
        tuple(metadata),
        spacer_rows,
    )

def _plate_row(
    geometry: LocalGapColumnGeometry,
    *,
    gap_index: int,
    x_index: int,
    side: str,
) -> int:
    n_sources = int(np.prod(geometry.source_shape))
    nx = geometry.source_shape[1]
    base = gap_index * nx + x_index
    return base if side == "lower" else n_sources + base

def _first_spacer_intersection(
    geometry: LocalGapColumnGeometry,
    *,
    gap_index: int,
    source_i: int,
    target_i: int,
) -> tuple[int, str] | None:
    if source_i == target_i:
        return None
    runs = _spacer_runs(geometry.spacer_columns[gap_index])
    if not runs:
        return None
    if target_i > source_i:
        for segment, (lo, hi) in enumerate(runs):
            if hi < source_i:
                continue
            if lo <= target_i and hi >= source_i + 1:
                return segment, "left"
    else:
        for segment in range(len(runs) - 1, -1, -1):
            lo, hi = runs[segment]
            if lo > source_i:
                continue
            if hi >= target_i and lo <= source_i - 1:
                return segment, "right"
    return None

def _gaussian_destination_weights(
    geometry: LocalGapColumnGeometry,
    *,
    gap_index: int,
    source_i: int,
    sigma_m: float,
    truncate_sigma: float,
    respect_blocked_segments: bool,
    spacer_rows: Mapping[tuple[int, int, str], int],
    endpoint_side: str,
) -> dict[int, float]:
    """Return normalized endpoint charge fractions by physical receiver row."""

    area_x = geometry.patch_area_m2[gap_index]
    detector = area_x > 0.0
    if not detector[source_i] or geometry.blocked_columns[gap_index, source_i]:
        return {}
    if sigma_m == 0.0:
        return {
            _plate_row(
                geometry,
                gap_index=gap_index,
                x_index=source_i,
                side=endpoint_side,
            ): 1.0
        }
    if geometry.x_m is None:
        raise DepositionError(
            "finite species spreading requires LocalGapColumnGeometry.x_m"
        )

    candidates = np.flatnonzero(detector)
    dx = geometry.x_m[candidates] - geometry.x_m[source_i]
    keep = np.abs(dx) <= truncate_sigma * sigma_m + 1e-15
    candidates = candidates[keep]
    dx = dx[keep]
    if candidates.size == 0:
        candidates = np.asarray([source_i], dtype=int)
        dx = np.asarray([0.0], dtype=float)

    raw = np.exp(-0.5 * (dx / sigma_m) ** 2)
    projected_mass = raw * area_x[candidates]
    norm = float(np.sum(projected_mass))
    if not np.isfinite(norm) or norm <= 0.0:
        raise DepositionError("species-spread normalization is non-positive")

    out: dict[int, float] = {}
    runs = _spacer_runs(geometry.spacer_columns[gap_index])
    for target_i, mass in zip(candidates, projected_mass / norm):
        target_i = int(target_i)
        destination: int | None = None

        if geometry.spacer_columns[gap_index, target_i]:
            for segment, (lo, hi) in enumerate(runs):
                if lo <= target_i <= hi:
                    side = "left" if source_i < lo else "right"
                    destination = spacer_rows[(gap_index, segment, side)]
                    break
        elif respect_blocked_segments:
            hit = _first_spacer_intersection(
                geometry,
                gap_index=gap_index,
                source_i=source_i,
                target_i=target_i,
            )
            if hit is not None:
                segment, side = hit
                destination = spacer_rows[(gap_index, segment, side)]

        if destination is None:
            destination = _plate_row(
                geometry,
                gap_index=gap_index,
                x_index=target_i,
                side=endpoint_side,
            )
        out[destination] = out.get(destination, 0.0) + float(mass)

    total = float(sum(out.values()))
    if not np.isclose(total, 1.0, rtol=1e-12, atol=1e-15):
        raise DepositionError("Gaussian transport fractions do not sum to unity")
    return out

def _truncated_normal_samples(
    rng: np.random.Generator,
    *,
    sigma_m: float,
    truncate_sigma: float,
    n: int,
) -> np.ndarray:
    if sigma_m == 0.0:
        return np.zeros(n, dtype=float)
    limit = truncate_sigma * sigma_m
    out = np.empty(n, dtype=float)
    filled = 0
    while filled < n:
        draw = rng.normal(0.0, sigma_m, size=max(8, 2 * (n - filled)))
        draw = draw[np.abs(draw) <= limit]
        take = min(len(draw), n - filled)
        if take:
            out[filled : filled + take] = draw[:take]
            filled += take
    return out

def _nearest_detector_index(
    geometry: LocalGapColumnGeometry,
    *,
    target_x_m: float,
) -> int:
    detector = geometry.patch_area_m2[0] > 0.0
    candidates = np.flatnonzero(detector)
    return int(candidates[np.argmin(np.abs(geometry.x_m[candidates] - target_x_m))])

def _mc_destination_weights(
    geometry: LocalGapColumnGeometry,
    *,
    gap_index: int,
    source_i: int,
    sigma_m: float,
    truncate_sigma: float,
    respect_blocked_segments: bool,
    spacer_rows: Mapping[tuple[int, int, str], int],
    endpoint_side: str,
    samples: int,
    seed: int,
    species_code: int,
) -> dict[int, float]:
    """Return fixed-seed Monte-Carlo endpoint fractions by receiver row."""

    if samples <= 0:
        raise DepositionError("Monte-Carlo samples must be positive")
    area_x = geometry.patch_area_m2[gap_index]
    if area_x[source_i] <= 0.0 or geometry.blocked_columns[gap_index, source_i]:
        return {}
    if sigma_m == 0.0:
        return {
            _plate_row(
                geometry,
                gap_index=gap_index,
                x_index=source_i,
                side=endpoint_side,
            ): 1.0
        }
    if geometry.x_m is None:
        raise DepositionError(
            "finite Monte-Carlo spreading requires LocalGapColumnGeometry.x_m"
        )

    rng = np.random.default_rng(
        np.random.SeedSequence([int(seed), int(gap_index), int(source_i), int(species_code)])
    )
    accepted: list[float] = []
    x_min = float(np.min(geometry.x_m[area_x > 0.0]))
    x_max = float(np.max(geometry.x_m[area_x > 0.0]))
    # Edge treatment intentionally matches the deterministic backend's current
    # conditioned-domain convention: samples outside the modeled detector span
    # are resampled. Spacer interception is never renormalized away.
    while len(accepted) < samples:
        draw = _truncated_normal_samples(
            rng,
            sigma_m=sigma_m,
            truncate_sigma=truncate_sigma,
            n=max(8, samples - len(accepted)),
        )
        target = geometry.x_m[source_i] + draw
        keep = target[(target >= x_min) & (target <= x_max)]
        accepted.extend(float(v) for v in keep[: samples - len(accepted)])

    counts: dict[int, int] = {}
    runs = _spacer_runs(geometry.spacer_columns[gap_index])
    for target_x in accepted:
        target_i = _nearest_detector_index(geometry, target_x_m=target_x)
        destination: int | None = None

        if geometry.spacer_columns[gap_index, target_i]:
            for segment, (lo, hi) in enumerate(runs):
                if lo <= target_i <= hi:
                    side = "left" if source_i < lo else "right"
                    destination = spacer_rows[(gap_index, segment, side)]
                    break
        elif respect_blocked_segments:
            hit = _first_spacer_intersection(
                geometry,
                gap_index=gap_index,
                source_i=source_i,
                target_i=target_i,
            )
            if hit is not None:
                segment, side = hit
                destination = spacer_rows[(gap_index, segment, side)]

        if destination is None:
            destination = _plate_row(
                geometry,
                gap_index=gap_index,
                x_index=target_i,
                side=endpoint_side,
            )
        counts[destination] = counts.get(destination, 0) + 1

    return {row: count / float(samples) for row, count in counts.items()}
