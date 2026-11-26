from __future__ import annotations

"""Construct the current RPC geometry as an object embedded in WORLD.

This module is the compatibility bridge between the historical configuration
schema and the WORLD/DOMAIN architecture. WORLD defines the complete x-z
geometry; an optional ``domain`` config block selects the portion to mesh and
solve, with insulating finite-volume boundaries at cut faces.
"""

from dataclasses import dataclass
from typing import Mapping

import numpy as np

from mrpc_sim.stage0_setup.geometry2d import spacer_centers_by_gap_mm
from mrpc_sim.stage0_setup.geometry_dimensions import detector_domain_y_mm
from mrpc_sim.stage0_setup.mesh2d import build_temporal_2d_x_mesh, build_temporal_2d_z_mesh
from mrpc_sim.stage0_setup.world import (
    RPC_OBJECT_ID,
    World2D,
    WorldBounds2D,
    WorldDefinitionError,
    WorldObject2D,
    WorldRegion2D,
    WorldSurface2D,
)
from mrpc_sim.stage0_setup.world_mesh import EQSMaterial2D, merged_material_catalog


RUNTIME_GAS_ID = "__runtime_rpc_gas__"
RUNTIME_SPACER_ID = "__runtime_rpc_spacer__"
RUNTIME_SPACER_CORE_ID = "__runtime_rpc_spacer_core__"
RUNTIME_GLASS_ID = "__runtime_rpc_glass__"


@dataclass(frozen=True)
class RPCWorldSetup:
    world: World2D
    materials: Mapping[str, EQSMaterial2D]
    detector_object_id: str = RPC_OBJECT_ID
    simulation_domain: World2D | None = None

    @property
    def active_world(self) -> World2D:
        """WORLD geometry remains complete; the solver meshes this active DOMAIN."""
        return self.simulation_domain or self.world

    @property
    def detector(self) -> WorldObject2D:
        return self.world.object(self.detector_object_id)


def detector_stack_height_m(cfg: dict) -> float:
    g = cfg["geometry"]
    n_gaps = int(g["n_gaps"])
    return (
        (n_gaps + 1) * float(g["glass_thickness_mm"])
        + n_gaps * float(g["gap_mm"])
    ) * 1e-3


def _world_bounds_and_origin(cfg: dict) -> tuple[WorldBounds2D, float, float, str]:
    g = cfg["geometry"]
    block = cfg.get("world", {}) or {}
    detector_width_m = float(g["domain_mm"]) * 1e-3
    detector_height_m = detector_stack_height_m(cfg)

    explicit_keys = ("x_min_mm", "x_max_mm", "z_min_mm", "z_max_mm")
    explicit_present = [key in block for key in explicit_keys]
    if any(explicit_present) and not all(explicit_present):
        raise WorldDefinitionError(
            "world explicit bounds require x_min_mm, x_max_mm, z_min_mm and z_max_mm"
        )

    explicit_bounds = all(explicit_present)
    if explicit_bounds:
        bounds = WorldBounds2D(
            float(block["x_min_mm"]) * 1e-3,
            float(block["x_max_mm"]) * 1e-3,
            float(block["z_min_mm"]) * 1e-3,
            float(block["z_max_mm"]) * 1e-3,
        )
        default_origin_x = 0.5 * (
            bounds.x_min_m + bounds.x_max_m - detector_width_m
        )
        default_origin_z = 0.5 * (
            bounds.z_min_m + bounds.z_max_m - detector_height_m
        )
    else:
        margin_x = float(block.get("margin_x_mm", 0.0)) * 1e-3
        margin_bottom = float(block.get("margin_z_bottom_mm", 0.0)) * 1e-3
        margin_top = float(block.get("margin_z_top_mm", 0.0)) * 1e-3
        if min(margin_x, margin_bottom, margin_top) < 0.0:
            raise WorldDefinitionError("WORLD margins must be non-negative")
        bounds = WorldBounds2D(
            -margin_x,
            detector_width_m + margin_x,
            -margin_bottom,
            detector_height_m + margin_top,
        )
        default_origin_x = 0.0
        default_origin_z = 0.0

    origin_x = float(block.get("detector_origin_x_mm", default_origin_x * 1e3)) * 1e-3
    origin_z = float(block.get("detector_origin_z_mm", default_origin_z * 1e3)) * 1e-3
    detector_bounds = WorldBounds2D(
        origin_x,
        origin_x + detector_width_m,
        origin_z,
        origin_z + detector_height_m,
    )
    if not bounds.contains(detector_bounds):
        raise WorldDefinitionError("configured RPC detector does not fit inside WORLD")

    has_exterior = (
        detector_bounds.x_min_m > bounds.x_min_m + 1e-15
        or detector_bounds.x_max_m < bounds.x_max_m - 1e-15
        or detector_bounds.z_min_m > bounds.z_min_m + 1e-15
        or detector_bounds.z_max_m < bounds.z_max_m - 1e-15
    )
    default_fill = "dry_air_passive" if has_exterior else RUNTIME_GAS_ID
    fill_material_id = str(block.get("fill_material_id", default_fill))
    return bounds, origin_x, origin_z, fill_material_id


def _disk_profile_parameters_m(cfg: dict) -> tuple[str, float, float, float]:
    """Return profile id, envelope width, bottom width and top width in metres.

    A zero-width flat disk is the historical no-spacer sentinel and produces no
    spacer region. Trapezoidal faces and enabled conductive cores still require
    strictly positive physical dimensions.
    """

    g = cfg["geometry"]
    envelope_m = float(g["spacer_width_mm"]) * 1e-3
    profile = str(g.get("disk_profile", "flat")).strip().lower()
    if profile not in {"flat", "trapezoid"}:
        raise WorldDefinitionError("disk_profile must be 'flat' or 'trapezoid'")
    if envelope_m < 0.0 or not np.isfinite(envelope_m):
        raise WorldDefinitionError("disk spacer width must be finite and non-negative")
    if profile == "flat":
        return profile, envelope_m, envelope_m, envelope_m

    bottom_m = float(g.get("disk_bottom_width_mm", g["spacer_width_mm"])) * 1e-3
    top_m = float(g.get("disk_top_width_mm", g["spacer_width_mm"])) * 1e-3
    if (
        not np.isfinite(bottom_m)
        or not np.isfinite(top_m)
        or bottom_m <= 0.0
        or top_m <= 0.0
    ):
        raise WorldDefinitionError(
            "trapezoidal disk bottom/top widths must be finite and positive"
        )
    projected_m = max(bottom_m, top_m)
    if not np.isclose(projected_m, envelope_m, rtol=0.0, atol=1e-15):
        raise WorldDefinitionError(
            "for disk_profile='trapezoid', spacer_width_mm must equal the larger "
            "of disk_bottom_width_mm and disk_top_width_mm so the deposition "
            "footprint matches the physical projected width"
        )
    return profile, envelope_m, bottom_m, top_m


def _disk_core_parameters(cfg: dict) -> tuple[bool, float, float, float]:
    """Return enabled, radius [m], epsilon_r and sigma [S/m] for the disk core."""

    g = cfg["geometry"]
    e = cfg["electrical"]
    enabled = bool(g.get("disk_core_enabled", False))
    if not enabled:
        return False, 0.0, 0.0, 0.0
    radius_m = float(g.get("disk_core_radius_mm", 0.0)) * 1e-3
    epsilon_r = float(e.get("disk_core_epsilon_r", e["epsilon_r_spacer"]))
    sigma = float(e.get("disk_core_sigma_S_m", 0.0))
    if not np.isfinite(radius_m) or radius_m <= 0.0:
        raise WorldDefinitionError("enabled disk core requires positive disk_core_radius_mm")
    if not np.isfinite(epsilon_r) or epsilon_r <= 0.0:
        raise WorldDefinitionError("disk_core_epsilon_r must be finite and positive")
    if not np.isfinite(sigma) or sigma <= 0.0:
        raise WorldDefinitionError("disk_core_sigma_S_m must be finite and positive")
    return True, radius_m, epsilon_r, sigma


def build_rpc_world_setup(
    cfg: dict,
    layout: str,
    spacer_shape: str,
    rho_ohm_m: float,
) -> RPCWorldSetup:
    """Create the current RPC as one object inside a complete WORLD."""

    g = cfg["geometry"]
    e = cfg["electrical"]
    n_gaps = int(g["n_gaps"])
    gap_m = float(g["gap_mm"]) * 1e-3
    glass_m = float(g["glass_thickness_mm"]) * 1e-3
    detector_width_m = float(g["domain_mm"]) * 1e-3
    detector_depth_m = detector_domain_y_mm(cfg) * 1e-3
    if rho_ohm_m <= 0.0 or not np.isfinite(rho_ohm_m):
        raise WorldDefinitionError("RPC glass resistivity must be finite and positive")

    disk_profile, spacer_width_m, disk_bottom_width_m, disk_top_width_m = (
        _disk_profile_parameters_m(cfg)
    )
    core_enabled, core_radius_m, core_epsilon_r, core_sigma = _disk_core_parameters(cfg)
    if spacer_shape != "disk" and core_enabled:
        raise WorldDefinitionError("disk_core_enabled is valid only for disk spacers")
    if spacer_shape == "disk" and disk_profile == "trapezoid":
        if core_enabled:
            raise WorldDefinitionError(
                "conductive disk cores are initially supported only for flat disk profiles"
            )
    if core_enabled:
        if 2.0 * core_radius_m > min(spacer_width_m, gap_m) + 1e-15:
            raise WorldDefinitionError(
                "disk conductive core diameter must fit inside both spacer width and gap"
            )

    bounds, origin_x, origin_z, fill_material_id = _world_bounds_and_origin(cfg)
    detector_height_m = detector_stack_height_m(cfg)
    detector_bounds = WorldBounds2D(
        origin_x,
        origin_x + detector_width_m,
        origin_z,
        origin_z + detector_height_m,
    )
    side_closure_width_m = float(g.get("side_closure_width_mm", 0.0)) * 1e-3
    if not np.isfinite(side_closure_width_m) or side_closure_width_m < 0.0:
        raise WorldDefinitionError(
            "geometry.side_closure_width_mm must be finite and non-negative"
        )
    if 2.0 * side_closure_width_m >= detector_width_m:
        raise WorldDefinitionError(
            "side closures must leave positive open width between the two sides"
        )

    plate_resistivities = e.get("plate_resistivity_ohm_cm")
    if plate_resistivities is not None:
        plate_resistivities = [float(value) for value in plate_resistivities]
        if len(plate_resistivities) != n_gaps + 1 or any(
            not np.isfinite(value) or value <= 0.0 for value in plate_resistivities
        ):
            raise WorldDefinitionError(
                "electrical.plate_resistivity_ohm_cm must contain one positive "
                "resistivity per plate"
            )

    runtime = {
        RUNTIME_GAS_ID: EQSMaterial2D(
            RUNTIME_GAS_ID,
            epsilon_r=float(e["epsilon_r_gas"]),
            sigma_S_m=float(e.get("sigma_gas_S_m", 0.0)),
            kind="detector_gas",
        ),
        RUNTIME_SPACER_ID: EQSMaterial2D(
            RUNTIME_SPACER_ID,
            epsilon_r=float(e["epsilon_r_spacer"]),
            sigma_S_m=float(e.get("sigma_spacer_S_m", 0.0)),
            kind="dielectric_spacer",
        ),
    }
    for plate_index in range(n_gaps + 1):
        plate_rho_ohm_m = (
            plate_resistivities[plate_index] * 0.01
            if plate_resistivities is not None
            else float(rho_ohm_m)
        )
        material_id = f"{RUNTIME_GLASS_ID}_{plate_index}"
        runtime[material_id] = EQSMaterial2D(
            material_id,
            epsilon_r=float(e["epsilon_r_glass"]),
            sigma_S_m=1.0 / plate_rho_ohm_m,
            kind="resistive_glass",
        )
    if core_enabled:
        runtime[RUNTIME_SPACER_CORE_ID] = EQSMaterial2D(
            RUNTIME_SPACER_CORE_ID,
            epsilon_r=core_epsilon_r,
            sigma_S_m=core_sigma,
            kind="conductive_spacer_inclusion",
        )
    materials = merged_material_catalog(runtime)
    if fill_material_id not in materials:
        raise WorldDefinitionError(
            f"WORLD fill material {fill_material_id!r} has no passive EQS definition"
        )

    regions: list[WorldRegion2D] = []
    region_ids: list[str] = []
    z = origin_z
    gap_bounds: list[tuple[float, float]] = []
    for plate_index in range(n_gaps + 1):
        plate_id = f"rpc_plate_{plate_index}"
        plate_bounds = WorldBounds2D(
            origin_x,
            origin_x + detector_width_m,
            z,
            z + glass_m,
        )
        regions.append(
            WorldRegion2D(
                region_id=plate_id,
                material_id=f"{RUNTIME_GLASS_ID}_{plate_index}",
                object_id=RPC_OBJECT_ID,
                bounds=plate_bounds,
                role="resistive_plate",
                geometry={"type": "box"},
                metadata={"plate_index": plate_index},
                priority=10,
            )
        )
        region_ids.append(plate_id)
        z += glass_m
        if plate_index < n_gaps:
            gap_index = plate_index
            gap_id = f"rpc_gap_{gap_index}"
            gap_bounds.append((z, z + gap_m))
            regions.append(
                WorldRegion2D(
                    region_id=gap_id,
                    material_id=RUNTIME_GAS_ID,
                    object_id=RPC_OBJECT_ID,
                    bounds=WorldBounds2D(
                        origin_x,
                        origin_x + detector_width_m,
                        z,
                        z + gap_m,
                    ),
                    role="gas_gap",
                    geometry={"type": "box"},
                    metadata={"gap_index": gap_index},
                    priority=10,
                )
            )
            region_ids.append(gap_id)
            if side_closure_width_m > 0.0:
                for side, x_lo, x_hi in (
                    (
                        "left",
                        origin_x,
                        origin_x + side_closure_width_m,
                    ),
                    (
                        "right",
                        origin_x + detector_width_m - side_closure_width_m,
                        origin_x + detector_width_m,
                    ),
                ):
                    closure_id = f"rpc_side_closure_{side}_g{gap_index}"
                    regions.append(
                        WorldRegion2D(
                            region_id=closure_id,
                            material_id=RUNTIME_SPACER_ID,
                            object_id=RPC_OBJECT_ID,
                            bounds=WorldBounds2D(x_lo, x_hi, z, z + gap_m),
                            role="side_closure",
                            geometry={"type": "box"},
                            metadata={
                                "gap_index": gap_index,
                                "side": side,
                                "width_m": side_closure_width_m,
                            },
                            priority=90,
                        )
                    )
                    region_ids.append(closure_id)
            z += gap_m

    local_centers_m = [
        np.asarray(values, dtype=float) * 1e-3
        for values in spacer_centers_by_gap_mm(cfg, layout)
    ]
    line_diameter_m = float(
        cfg["temporal2d"].get("fishing_line_diameter_mm", g["gap_mm"])
    ) * 1e-3
    for gap_index, centers in enumerate(local_centers_m):
        gap_lo, gap_hi = gap_bounds[gap_index]
        for spacer_index, local_center in enumerate(centers):
            center_x = origin_x + float(local_center)
            spacer_id = f"rpc_spacer_g{gap_index}_{spacer_index}"
            if spacer_shape == "disk":
                half = 0.5 * spacer_width_m
                x_lo = max(center_x - half, detector_bounds.x_min_m)
                x_hi = min(center_x + half, detector_bounds.x_max_m)
                if x_hi <= x_lo + 1e-15:
                    continue
                spacer_bounds = WorldBounds2D(x_lo, x_hi, gap_lo, gap_hi)
                if disk_profile == "flat":
                    geometry = {"type": "box"}
                else:
                    bottom_half = 0.5 * disk_bottom_width_m
                    top_half = 0.5 * disk_top_width_m
                    geometry = {
                        "type": "convex_polygon",
                        "vertices_m": (
                            (center_x - bottom_half, gap_lo),
                            (center_x + bottom_half, gap_lo),
                            (center_x + top_half, gap_hi),
                            (center_x - top_half, gap_hi),
                        ),
                    }
            elif spacer_shape == "fishing_line":
                if line_diameter_m <= 0.0:
                    continue
                radius = 0.5 * line_diameter_m
                contact_side = str(g.get("fishing_line_contact_side", "center")).lower()
                if contact_side == "lower":
                    if line_diameter_m > gap_hi - gap_lo:
                        raise WorldDefinitionError(
                            "a lower-contact fishing line cannot exceed the gas-gap width"
                        )
                    center_z = gap_lo + radius
                elif contact_side == "upper":
                    if line_diameter_m > gap_hi - gap_lo:
                        raise WorldDefinitionError(
                            "an upper-contact fishing line cannot exceed the gas-gap width"
                        )
                    center_z = gap_hi - radius
                elif contact_side == "center":
                    center_z = 0.5 * (gap_lo + gap_hi)
                else:
                    raise WorldDefinitionError(
                        "geometry.fishing_line_contact_side must be center, lower, or upper"
                    )
                x_lo = max(center_x - radius, detector_bounds.x_min_m)
                x_hi = min(center_x + radius, detector_bounds.x_max_m)
                z_lo = max(center_z - radius, gap_lo)
                z_hi = min(center_z + radius, gap_hi)
                if x_hi <= x_lo + 1e-15 or z_hi <= z_lo + 1e-15:
                    continue
                spacer_bounds = WorldBounds2D(x_lo, x_hi, z_lo, z_hi)
                geometry = {
                    "type": "circle",
                    "center_x_m": center_x,
                    "center_z_m": center_z,
                    "radius_m": radius,
                }
            else:
                raise WorldDefinitionError(
                    "spacer_shape must be 'disk' or 'fishing_line'"
                )
            regions.append(
                WorldRegion2D(
                    region_id=spacer_id,
                    material_id=RUNTIME_SPACER_ID,
                    object_id=RPC_OBJECT_ID,
                    bounds=spacer_bounds,
                    role="spacer",
                    geometry=geometry,
                    metadata={
                        "gap_index": gap_index,
                        "spacer_index": spacer_index,
                        "spacer_shape": spacer_shape,
                        "disk_profile": disk_profile if spacer_shape == "disk" else None,
                    },
                    priority=100,
                )
            )
            region_ids.append(spacer_id)

            if spacer_shape == "disk" and core_enabled:
                center_z = 0.5 * (gap_lo + gap_hi)
                core_id = f"rpc_spacer_core_g{gap_index}_{spacer_index}"
                core_bounds = WorldBounds2D(
                    center_x - core_radius_m,
                    center_x + core_radius_m,
                    center_z - core_radius_m,
                    center_z + core_radius_m,
                )
                regions.append(
                    WorldRegion2D(
                        region_id=core_id,
                        material_id=RUNTIME_SPACER_CORE_ID,
                        object_id=RPC_OBJECT_ID,
                        bounds=core_bounds,
                        role="spacer",
                        geometry={
                            "type": "circle",
                            "center_x_m": center_x,
                            "center_z_m": center_z,
                            "radius_m": core_radius_m,
                        },
                        metadata={
                            "gap_index": gap_index,
                            "spacer_index": spacer_index,
                            "component": "conductive_core",
                        },
                        priority=110,
                    )
                )
                region_ids.append(core_id)

    voltage_per_gap = float(e["voltage_per_gap_V"])
    V_HV = n_gaps * voltage_per_gap
    surfaces = (
        WorldSurface2D(
            surface_id="rpc_electrode_bottom",
            orientation="horizontal",
            coordinate_m=origin_z,
            span_min_m=origin_x,
            span_max_m=origin_x + detector_width_m,
            object_id=RPC_OBJECT_ID,
            role="electrode",
            boundary_condition={"type": "dirichlet", "value_V": 0.0},
            metadata={"electrode": "bottom"},
        ),
        WorldSurface2D(
            surface_id="rpc_electrode_top",
            orientation="horizontal",
            coordinate_m=origin_z + detector_height_m,
            span_min_m=origin_x,
            span_max_m=origin_x + detector_width_m,
            object_id=RPC_OBJECT_ID,
            role="electrode",
            boundary_condition={"type": "dirichlet", "value_V": V_HV},
            metadata={"electrode": "top"},
        ),
    )
    detector = WorldObject2D(
        object_id=RPC_OBJECT_ID,
        kind="rpc_detector",
        region_ids=tuple(region_ids),
        surface_ids=tuple(surface.surface_id for surface in surfaces),
        metadata={
            "bounds": detector_bounds,
            "origin_x_m": origin_x,
            "origin_z_m": origin_z,
            "width_m": detector_width_m,
            "depth_m": detector_depth_m,
            "height_m": detector_height_m,
            "gap_bounds_z_m": tuple(gap_bounds),
            "layout": layout,
            "spacer_shape": spacer_shape,
            "disk_profile": disk_profile if spacer_shape == "disk" else None,
            "disk_core_enabled": bool(core_enabled and spacer_shape == "disk"),
        },
    )
    world = World2D(
        world_id=str((cfg.get("world", {}) or {}).get("world_id", "rpc_world")),
        bounds=bounds,
        fill_material_id=fill_material_id,
        regions=tuple(regions),
        surfaces=surfaces,
        objects=(detector,),
        outer_boundary={"type": "natural_insulating"},
        metadata={"source": "rpc_config_compatibility_factory"},
    )
    setup = RPCWorldSetup(world=world, materials=materials)
    if cfg.get("hv_feed") is not None:
        from mrpc_sim.stage0_setup.hv_feed_2d import add_finite_hv_feed

        setup = add_finite_hv_feed(setup, cfg)
    return setup


def _extend_axis(
    detector_nodes: np.ndarray,
    world_min: float,
    world_max: float,
    exterior_step_m: float,
) -> np.ndarray:
    detector_nodes = np.asarray(detector_nodes, dtype=float)
    if not np.isfinite(exterior_step_m) or exterior_step_m <= 0.0:
        raise WorldDefinitionError("WORLD mesh step must be finite and positive")
    if not world_max > world_min:
        raise WorldDefinitionError("WORLD mesh bounds must have positive extent")

    # The historical implementation only extended detector_nodes. A DOMAIN
    # may instead cut through the detector, so discard out-of-DOMAIN nodes and
    # make its faces exact mesh coordinates. Missing edges at those faces give
    # the finite-volume operator its natural insulating boundary condition.
    tolerance = 1e-14
    interior = detector_nodes[
        (detector_nodes > world_min + tolerance)
        & (detector_nodes < world_max - tolerance)
    ]
    pieces = [[world_min], interior, [world_max]]
    if world_min < detector_nodes[0] - tolerance:
        right = min(world_max, float(detector_nodes[0]))
        count = max(1, int(np.ceil((right - world_min) / exterior_step_m - 1e-12)))
        pieces.append(np.linspace(world_min, right, count + 1))
    if world_max > detector_nodes[-1] + tolerance:
        left = max(world_min, float(detector_nodes[-1]))
        count = max(1, int(np.ceil((world_max - left) / exterior_step_m - 1e-12)))
        pieces.append(np.linspace(left, world_max, count + 1))
    out = np.unique(np.concatenate(pieces))
    if np.any(np.diff(out) <= 0.0):
        raise WorldDefinitionError("extended WORLD mesh is not strictly increasing")
    return out


def _insert_mesh_coordinates(
    nodes: np.ndarray,
    coordinates: list[float],
    *,
    atol_m: float = 1e-14,
) -> np.ndarray:
    """Insert missing WORLD coordinates without perturbing existing nodes."""

    out = list(np.asarray(nodes, dtype=float))
    for coordinate in coordinates:
        if not np.any(np.isclose(out, coordinate, rtol=0.0, atol=atol_m)):
            out.append(float(coordinate))
    return np.asarray(sorted(out), dtype=float)


def build_rpc_world_mesh(
    cfg: dict,
    setup: RPCWorldSetup,
    layout: str,
    spacer_shape: str,
) -> tuple[np.ndarray, np.ndarray]:
    """Build the locally refined detector mesh over the active simulation DOMAIN.

    With no configured DOMAIN, this retains the historical WORLD mesh. For a
    clipped DOMAIN, out-of-domain detector nodes are removed and coarse exterior
    cells are added only where the selected region extends beyond the detector.
    """

    local_x, _, _ = build_temporal_2d_x_mesh(cfg, layout, spacer_shape)
    local_z, _, _ = build_temporal_2d_z_mesh(cfg, spacer_shape)
    detector = setup.detector
    origin_x = float(detector.metadata["origin_x_m"])
    origin_z = float(detector.metadata["origin_z_m"])
    cross_section = setup.world.metadata.get("cross_section", {})
    if cross_section.get("type") == "theta_b":
        local_span = float(local_x[-1] - local_x[0])
        detector_span = float(detector.metadata["width_m"])
        detector_x = origin_x + (local_x - local_x[0]) * (detector_span / local_span)
    else:
        detector_x = local_x + origin_x
    detector_z = local_z + origin_z

    mesh_cfg = cfg["temporal2d"]["mesh"]
    shape_overrides = cfg["temporal2d"].get("mesh_by_shape", {}).get(spacer_shape, {})
    effective_mesh = dict(mesh_cfg)
    effective_mesh.update(shape_overrides)
    world_cfg = cfg.get("world", {}) or {}
    exterior_dx = float(
        world_cfg.get("exterior_dx_mm", effective_mesh["x_coarse_dx_mm"])
    ) * 1e-3
    exterior_dz = float(
        world_cfg.get(
            "exterior_dz_mm",
            max(
                float(effective_mesh["z_gap_dz_mm"]),
                float(effective_mesh["z_glass_dz_mm"]),
            ),
        )
    ) * 1e-3
    if exterior_dx <= 0.0 or exterior_dz <= 0.0:
        raise WorldDefinitionError("WORLD exterior mesh steps must be positive")

    world = setup.active_world
    b = world.bounds
    x = _extend_axis(detector_x, b.x_min_m, b.x_max_m, exterior_dx)
    z = _extend_axis(detector_z, b.z_min_m, b.z_max_m, exterior_dz)
    surface_x: list[float] = []
    surface_z: list[float] = []
    for surface in world.surfaces:
        if surface.orientation == "horizontal":
            surface_x.extend([surface.span_min_m, surface.span_max_m])
            surface_z.append(surface.coordinate_m)
        else:
            surface_x.append(surface.coordinate_m)
            surface_z.extend([surface.span_min_m, surface.span_max_m])
    surface_x.extend(point.x_m for point in world.points)
    surface_z.extend(point.z_m for point in world.points)
    for region in world.regions:
        region_bounds = getattr(region, "bounds", None)
        if region_bounds is not None:
            surface_x.extend(
                [region_bounds.x_min_m, region_bounds.x_max_m]
            )
            surface_z.extend(
                [region_bounds.z_min_m, region_bounds.z_max_m]
            )
    if cross_section.get("type") == "theta_b":
        mesh = dict(cfg["temporal2d"]["mesh"])
        shape_overrides = cfg["temporal2d"].get("mesh_by_shape", {}).get(spacer_shape, {})
        mesh.update(shape_overrides)
        fine_step = float(mesh["x_fine_dx_mm"]) * 1e-3
        medium_step = float(mesh["x_medium_dx_mm"]) * 1e-3
        fine_hw = float(mesh["x_fine_halfwidth_mm"]) * 1e-3
        medium_hw = float(mesh["x_medium_halfwidth_mm"]) * 1e-3

        def add_interval_nodes(lo, hi, step):
            lo, hi = max(lo, b.x_min_m), min(hi, b.x_max_m)
            if hi <= lo or step <= 0.0:
                return []
            count = max(1, int(np.ceil((hi - lo) / step)))
            return np.linspace(lo, hi, count + 1).tolist()

        for region in world.regions:
            if region.role != "spacer":
                continue
            lo, hi = region.bounds.x_min_m, region.bounds.x_max_m
            center = 0.5 * (lo + hi)
            half = 0.5 * (hi - lo)
            fine_lo, fine_hi = center - half - fine_hw, center + half + fine_hw
            medium_lo, medium_hi = center - half - medium_hw, center + half + medium_hw
            surface_x.extend(add_interval_nodes(medium_lo, fine_lo, medium_step))
            surface_x.extend(add_interval_nodes(fine_lo, fine_hi, fine_step))
            surface_x.extend(add_interval_nodes(fine_hi, medium_hi, medium_step))
    x = _insert_mesh_coordinates(x, surface_x)
    z = _insert_mesh_coordinates(z, surface_z)
    adaptation = cfg.get("temporal2d", {}).get("mesh_adaptation")
    if adaptation and adaptation.get("enabled", False):
        from mrpc_sim.stage0_setup.mesh_adaptation_2d import adapt_world_mesh_2d

        # Every configured geometry edge is retained; adaptation only changes
        # the subdivisions between those edges.
        x, z = adapt_world_mesh_2d(
            world,
            dict(setup.materials),
            x,
            z,
            protected_x_m=[b.x_min_m, b.x_max_m, *surface_x],
            protected_z_m=[b.z_min_m, b.z_max_m, *surface_z],
            policy=adaptation,
        )
    return x, z
