from __future__ import annotations

"""Operational meshing and material assignment for :mod:`mrpc_sim.stage0_setup.world`.

This module is intentionally detector-agnostic. It converts a World2D plus a
material catalogue into the element-wise passive EQS fields required to assemble
C and G. Detector-specific construction belongs in higher-level factories.
"""

from dataclasses import dataclass
import json
from pathlib import Path
from mrpc_sim.shared.resources import project_configs_root
from typing import Mapping

import numpy as np

from mrpc_sim.stage0_setup.world import World2D, WorldDefinitionError, WorldRegion2D


@dataclass(frozen=True)
class EQSMaterial2D:
    """Passive electroquasistatic constitutive properties of one material."""

    material_id: str
    epsilon_r: float
    sigma_S_m: float
    kind: str = "material"
    metadata: Mapping[str, object] | None = None

    def __post_init__(self) -> None:
        if not self.material_id.strip():
            raise WorldDefinitionError("EQS material id must be non-empty")
        if not np.isfinite(self.epsilon_r) or self.epsilon_r <= 0.0:
            raise WorldDefinitionError(
                f"material {self.material_id!r} requires epsilon_r > 0"
            )
        if not np.isfinite(self.sigma_S_m) or self.sigma_S_m < 0.0:
            raise WorldDefinitionError(
                f"material {self.material_id!r} requires sigma_S_m >= 0"
            )


@dataclass(frozen=True)
class WorldRasterization2D:
    """Element-centred WORLD assignment on one Cartesian x-z mesh."""

    material_id_elem: np.ndarray
    region_id_elem: np.ndarray
    object_id_elem: np.ndarray
    role_elem: np.ndarray
    epsilon_r_elem: np.ndarray
    sigma_S_m_elem: np.ndarray


def load_project_eqs_materials() -> dict[str, EQSMaterial2D]:
    """Load reusable passive EQS materials from the shared material catalog.

    This catalog contains only materials needed by reusable WORLD regions.
    Detector-specific glass and gas properties are created from each resolved
    simulation point in :mod:`mrpc_sim.stage0_setup.rpc_world`.
    """

    catalog_path = project_configs_root() / "shared/physical/materials.json"
    try:
        with catalog_path.open("r", encoding="utf-8") as handle:
            payload = json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        raise WorldDefinitionError(
            f"Could not load shared passive material catalog {catalog_path}: {exc}"
        ) from exc
    raw_materials = payload.get("materials") if isinstance(payload, dict) else None
    if not isinstance(raw_materials, dict):
        raise WorldDefinitionError(
            f"Shared material catalog {catalog_path} must contain a 'materials' object"
        )

    out: dict[str, EQSMaterial2D] = {}
    for material_id, raw in raw_materials.items():
        if not isinstance(raw, dict) or "epsilon_r" not in raw:
            raise WorldDefinitionError(
                f"Shared material {material_id!r} must define epsilon_r"
            )
        if "sigma_S_m" in raw:
            sigma = float(raw["sigma_S_m"])
        elif "rho_ohm_cm" in raw:
            rho_ohm_m = float(raw["rho_ohm_cm"]) / 100.0
            if rho_ohm_m <= 0.0:
                raise WorldDefinitionError(
                    f"material {material_id!r} has non-positive resistivity"
                )
            sigma = 1.0 / rho_ohm_m
        else:
            sigma = 0.0
        out[material_id] = EQSMaterial2D(
            material_id=material_id,
            epsilon_r=float(raw["epsilon_r"]),
            sigma_S_m=sigma,
            kind=str(raw.get("kind", "material")),
            metadata=raw,
        )
    return out


def merged_material_catalog(
    overrides: Mapping[str, EQSMaterial2D] | None = None,
) -> dict[str, EQSMaterial2D]:
    catalog = load_project_eqs_materials()
    if overrides:
        catalog.update(dict(overrides))
    return catalog


def _region_mask(region: WorldRegion2D, X: np.ndarray, Z: np.ndarray) -> np.ndarray:
    geometry_type = str(region.geometry.get("type", "box"))
    if geometry_type == "oblique_slice":
        theta = float(region.geometry["theta_rad"])
        offset = float(region.geometry["b_m"])
        U = X
        source_x = U * np.cos(theta) + offset * np.sin(theta)
        source_y = offset * np.cos(theta) - U * np.sin(theta)
        source_geometry = region.geometry.get("source_geometry", {})
        geometry_type = str(source_geometry.get("type", "box"))
        region_bounds = region.bounds
        mask = (
            (U >= region_bounds.x_min_m)
            & (U <= region_bounds.x_max_m)
            & (Z >= region_bounds.z_min_m)
            & (Z <= region_bounds.z_max_m)
            &
            (source_y >= float(region.geometry["y_min_m"]))
            & (source_y <= float(region.geometry["y_max_m"]))
            & (source_x >= float(region.geometry["source_x_min_m"]))
            & (source_x <= float(region.geometry["source_x_max_m"]))
        )
        X = source_x
        if geometry_type in {"box", "rectangle"}:
            return mask
        if geometry_type == "circle":
            cx = float(source_geometry["center_x_m"])
            cz = float(source_geometry["center_z_m"])
            radius = float(source_geometry["radius_m"])
            if not np.isfinite(radius) or radius <= 0.0:
                raise WorldDefinitionError(
                    f"circle region {region.region_id!r} requires positive radius_m"
                )
            return mask & ((X - cx) ** 2 + (Z - cz) ** 2 <= radius**2)
        if geometry_type == "convex_polygon":
            vertices = np.asarray(source_geometry.get("vertices_m"), dtype=float)
            if vertices.ndim != 2 or vertices.shape[0] < 3 or vertices.shape[1] != 2:
                raise WorldDefinitionError(
                    f"convex polygon region {region.region_id!r} requires finite Nx2 vertices_m"
                )
            edges = np.roll(vertices, -1, axis=0) - vertices
            cross = (
                edges[:, 0, None, None] * (Z[None, :, :] - vertices[:, 1, None, None])
                - edges[:, 1, None, None] * (X[None, :, :] - vertices[:, 0, None, None])
            )
            return mask & (np.all(cross >= -1e-15, axis=0) | np.all(cross <= 1e-15, axis=0))
        raise WorldDefinitionError(
            f"unsupported WORLD geometry type {geometry_type!r} "
            f"for region {region.region_id!r}"
        )
    if geometry_type in {"box", "rectangle"}:
        b = region.bounds
        return (
            (X >= b.x_min_m)
            & (X <= b.x_max_m)
            & (Z >= b.z_min_m)
            & (Z <= b.z_max_m)
        )
    if geometry_type == "circle":
        cx = float(region.geometry["center_x_m"])
        cz = float(region.geometry["center_z_m"])
        radius = float(region.geometry["radius_m"])
        if not np.isfinite(radius) or radius <= 0.0:
            raise WorldDefinitionError(
                f"circle region {region.region_id!r} requires positive radius_m"
            )
        return (X - cx) ** 2 + (Z - cz) ** 2 <= radius**2
    if geometry_type == "convex_polygon":
        vertices = np.asarray(region.geometry.get("vertices_m"), dtype=float)
        if (vertices.ndim != 2 or vertices.shape[0] < 3 or vertices.shape[1] != 2
                or np.any(~np.isfinite(vertices))):
            raise WorldDefinitionError(
                f"convex polygon region {region.region_id!r} requires finite Nx2 vertices_m"
            )
        # Match WorldRegion2D.contains_point's orientation-independent
        # half-plane test and its edge-scaled cross-product tolerance.
        # Apply the resolved bounds too: a clipped region is not the
        # entire original polygon. Use O(mesh size) temporary storage.
        edges = np.roll(vertices, -1, axis=0) - vertices
        edge_scale = max(float(np.max(np.linalg.norm(edges, axis=1))), 1e-30)
        atol_m = 1e-15
        tol = atol_m * edge_scale
        b = region.bounds
        bounds_mask = (
            (X >= b.x_min_m - atol_m) & (X <= b.x_max_m + atol_m)
            & (Z >= b.z_min_m - atol_m) & (Z <= b.z_max_m + atol_m)
        )
        positive = bounds_mask.copy()
        negative = bounds_mask.copy()
        for (vx, vz), (ex, ez) in zip(vertices, edges):
            cross = ex * (Z - vz) - ez * (X - vx)
            positive &= cross >= -tol
            negative &= cross <= tol
        return positive | negative
    raise WorldDefinitionError(
        f"unsupported WORLD geometry type {geometry_type!r} "
        f"for region {region.region_id!r}"
    )


def rasterize_world_materials(
    world: World2D,
    x_nodes_m,
    z_nodes_m,
    materials: Mapping[str, EQSMaterial2D],
    *,
    atol_m: float = 1e-12,
) -> WorldRasterization2D:
    """Rasterize WORLD material/region membership on element centres."""

    x = np.asarray(x_nodes_m, dtype=float)
    z = np.asarray(z_nodes_m, dtype=float)
    if x.ndim != 1 or z.ndim != 1 or len(x) < 2 or len(z) < 2:
        raise WorldDefinitionError("WORLD mesh needs at least two nodes per axis")
    if np.any(~np.isfinite(x)) or np.any(~np.isfinite(z)):
        raise WorldDefinitionError("WORLD mesh nodes must be finite")
    if np.any(np.diff(x) <= 0.0) or np.any(np.diff(z) <= 0.0):
        raise WorldDefinitionError("WORLD mesh nodes must increase strictly")
    b = world.bounds
    if (
        abs(x[0] - b.x_min_m) > atol_m
        or abs(x[-1] - b.x_max_m) > atol_m
        or abs(z[0] - b.z_min_m) > atol_m
        or abs(z[-1] - b.z_max_m) > atol_m
    ):
        raise WorldDefinitionError(
            "WORLD mesh must span the complete WORLD bounds exactly"
        )

    required = {world.fill_material_id, *(r.material_id for r in world.regions)}
    missing = sorted(required.difference(materials))
    if missing:
        raise WorldDefinitionError(
            "WORLD references materials without passive EQS properties: "
            + ", ".join(missing)
        )

    xc = 0.5 * (x[:-1] + x[1:])
    zc = 0.5 * (z[:-1] + z[1:])
    X, Z = np.meshgrid(xc, zc)
    shape = X.shape
    material_id = np.full(shape, world.fill_material_id, dtype=object)
    region_id = np.full(shape, "__world_fill__", dtype=object)
    object_id = np.full(shape, "", dtype=object)
    role = np.full(shape, "world_fill", dtype=object)

    indexed_regions = list(enumerate(world.regions))
    indexed_regions.sort(key=lambda item: (item[1].priority, item[0]))
    for _, region in indexed_regions:
        mask = _region_mask(region, X, Z)
        material_id[mask] = region.material_id
        region_id[mask] = region.region_id
        object_id[mask] = region.object_id or ""
        role[mask] = region.role

    epsr = np.empty(shape, dtype=float)
    sigma = np.empty(shape, dtype=float)
    for material_name in np.unique(material_id):
        mat = materials[str(material_name)]
        mask = material_id == material_name
        epsr[mask] = mat.epsilon_r
        sigma[mask] = mat.sigma_S_m

    return WorldRasterization2D(
        material_id_elem=material_id,
        region_id_elem=region_id,
        object_id_elem=object_id,
        role_elem=role,
        epsilon_r_elem=epsr,
        sigma_S_m_elem=sigma,
    )





def deposition_dual_widths_on_span(
    x_nodes_m,
    span_min_m: float,
    span_max_m: float,
) -> np.ndarray:
    """Nodal dual widths clipped to one physical surface span.

    Nodes outside the span receive zero width. This is required when a detector
    electrode occupies only part of a larger WORLD: source integration must use
    detector surface area, not the surrounding-air dual area.
    """

    x = np.asarray(x_nodes_m, dtype=float)
    if np.any(np.diff(x) <= 0.0):
        raise WorldDefinitionError("x nodes must increase strictly")
    left = np.empty_like(x)
    right = np.empty_like(x)
    left[0] = x[0]
    left[1:] = 0.5 * (x[:-1] + x[1:])
    right[-1] = x[-1]
    right[:-1] = 0.5 * (x[:-1] + x[1:])
    clipped_left = np.maximum(left, span_min_m)
    clipped_right = np.minimum(right, span_max_m)
    return np.maximum(clipped_right - clipped_left, 0.0)
