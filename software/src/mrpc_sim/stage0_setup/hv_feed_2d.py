from __future__ import annotations

"""2D WORLD construction for finite-material HV leads and source housing.

This module is intentionally backend-specific. Abstract experiment definitions select the
feed setup and its physical dimensions; the 2D WORLD builder realizes them.
"""

from dataclasses import replace

from mrpc_sim.stage0_setup.rpc_world import RPCWorldSetup
from mrpc_sim.stage0_setup.world import (
    WorldBounds2D,
    WorldObject2D,
    WorldPoint2D,
    WorldRegion2D,
)
from mrpc_sim.stage0_setup.world_mesh import EQSMaterial2D

SOURCE_OBJECT_ID = "external_hv_supply_0"
ROUTING_MATERIAL_ID = "__runtime_finite_hv_routing__"
HOUSING_REGION_ID = "runtime_hv_source_housing"


def _box(region_id: str, bounds: tuple[float, float, float, float], role: str, branch: str):
    return WorldRegion2D(
        region_id=region_id,
        material_id=ROUTING_MATERIAL_ID,
        object_id=SOURCE_OBJECT_ID,
        bounds=WorldBounds2D(*bounds),
        role=role,
        geometry={"type": "box"},
        metadata={"electrical_branch": branch},
        priority=200,
    )


def add_finite_hv_feed(setup: RPCWorldSetup, cfg: dict) -> RPCWorldSetup:
    """Attach finite-material leads to finite-voltage ideal-source terminals.

    The source setpoint is prescribed at the terminal nodes; source internal
    impedance is not inferred because it is detector- and supply-specific.
    """

    block = cfg.get("hv_feed")
    if not isinstance(block, dict):
        raise ValueError("hv_feed configuration must be an object")
    world = setup.world
    detector = setup.detector
    width = float(block["width_mm"]) * 1e-3
    sigma = float(block["sigma_S_m"])
    epsilon_r = float(block.get("epsilon_r", 1.0))
    if min(width, sigma, epsilon_r) <= 0.0:
        raise ValueError("HV feed width, conductivity, and epsilon_r must be positive")

    materials = dict(setup.materials)
    materials[ROUTING_MATERIAL_ID] = EQSMaterial2D(
        ROUTING_MATERIAL_ID,
        epsilon_r=epsilon_r,
        sigma_S_m=sigma,
        kind="finite_conductivity_hv_routing",
        metadata={"width_m": width},
    )
    x0 = float(detector.metadata["origin_x_m"])
    x1 = x0 + float(detector.metadata["width_m"])
    zb = float(detector.metadata["origin_z_m"])
    zt = zb + float(detector.metadata["height_m"])
    tap = float(block["detector_tap_x_mm"]) * 1e-3
    source_x = float(block["source_route_x_mm"]) * 1e-3
    exit_length = float(block["normal_exit_length_mm"]) * 1e-3
    top_turn = zt + exit_length
    bottom_turn = zb - exit_length
    top_terminal = float(block["top_terminal_z_mm"]) * 1e-3
    return_terminal = float(block["return_terminal_z_mm"]) * 1e-3
    half = 0.5 * width
    # A feed is a local contact by default.  A full-face metal coating is a
    # separate electrode model and must be requested explicitly with a null
    # contact span; silently making the whole plate copper bypasses its
    # resistive lateral response.
    contact_span_mm = block.get("electrode_contact_span_mm", width * 1e3)
    if contact_span_mm is None:
        coating_x0, coating_x1 = x0, x1
        coating_role = "metal_electrode"
    else:
        contact_span = float(contact_span_mm) * 1e-3
        if not (contact_span > 0.0):
            raise ValueError("HV electrode contact span must be positive")
        coating_x0 = max(x0, tap - 0.5 * contact_span)
        coating_x1 = min(x1, tap + 0.5 * contact_span)
        if coating_x1 <= coating_x0:
            raise ValueError("HV electrode contact span does not overlap the RPC")
        # A local source contact can be finite-width in y in the 3D model; it
        # must not become a full-area conductive coating over the detector.
        coating_role = "conductive_lead"

    housing_half_width = float(block.get("housing_half_width_mm", 1.0)) * 1e-3
    housing_margin = float(block.get("housing_margin_mm", 0.25)) * 1e-3
    housing = WorldRegion2D(
        region_id=HOUSING_REGION_ID,
        material_id=str(block.get("housing_material_id", "reference_spacer")),
        object_id=SOURCE_OBJECT_ID,
        bounds=WorldBounds2D(
            source_x - housing_half_width,
            source_x + housing_half_width,
            return_terminal - housing_margin,
            top_terminal + housing_margin,
        ),
        role="hv_source_enclosure",
        metadata={"electrical_role": "insulating_housing"},
        priority=20,
    )
    routes = (
        _box("return_electrode_coating", (coating_x0, coating_x1, zb - width, zb), coating_role, "return"),
        _box("return_exit_normal", (tap - half, tap + half, bottom_turn, zb), "conductive_lead", "return"),
        _box("return_middle_leg", (source_x, tap + half, bottom_turn, bottom_turn + width), "conductive_lead", "return"),
        _box("return_source_leg", (source_x, source_x + width, bottom_turn, return_terminal), "conductive_lead", "return"),
        _box("positive_electrode_coating", (coating_x0, coating_x1, zt, zt + width), coating_role, "positive"),
        _box("positive_exit_normal", (tap - half, tap + half, zt, top_turn), "conductive_lead", "positive"),
        _box("positive_middle_leg", (source_x, tap + half, top_turn - width, top_turn), "conductive_lead", "positive"),
        _box("positive_source_leg", (source_x, source_x + width, top_terminal, top_turn), "conductive_lead", "positive"),
    )
    insulation = float(block.get("insulation_thickness_mm", 0.0)) * 1e-3
    if not (insulation >= 0.0):
        raise ValueError("HV connector insulation thickness must be non-negative")
    insulation_regions = ()
    if insulation > 0.0:
        wrappers = []
        for route in routes:
            if "electrode_coating" in route.region_id:
                continue
            x_min = route.bounds.x_min_m - insulation
            x_max = route.bounds.x_max_m + insulation
            z_min = route.bounds.z_min_m - insulation
            z_max = route.bounds.z_max_m + insulation
            branch = route.metadata["electrical_branch"]
            if branch == "positive":
                z_min = max(z_min, zt)
            else:
                z_max = min(z_max, zb)
            wrappers.append(
                WorldRegion2D(
                    region_id=f"{route.region_id}_insulation",
                    material_id=str(
                        block.get("insulation_material_id", "reference_spacer")
                    ),
                    object_id=SOURCE_OBJECT_ID,
                    bounds=WorldBounds2D(x_min, x_max, z_min, z_max),
                    role="connector_insulation",
                    geometry={"type": "box"},
                    priority=150,
                )
            )
        insulation_regions = tuple(wrappers)
    terminal_x = source_x + half
    hv_value = float(world.surface("rpc_electrode_top").boundary_condition["value_V"])
    terminals = (
        WorldPoint2D(
            "hv_return_terminal", terminal_x, return_terminal,
            object_id=SOURCE_OBJECT_ID, role="hv_source_terminal",
            boundary_condition={"type": "dirichlet", "value_V": 0.0},
            metadata={"terminal": "return"},
        ),
        WorldPoint2D(
            "hv_positive_terminal", terminal_x, top_terminal,
            object_id=SOURCE_OBJECT_ID, role="hv_source_terminal",
            boundary_condition={"type": "dirichlet", "value_V": hv_value},
            metadata={"terminal": "positive"},
        ),
    )
    detector_surfaces = tuple(
        replace(
            surface,
            boundary_condition={"type": "natural"},
            metadata={**dict(surface.metadata), "bias": "finite_material_route"},
        )
        for surface in world.surfaces
    )
    source = WorldObject2D(
        object_id=SOURCE_OBJECT_ID,
        kind="finite_material_hv_supply_and_routing",
        region_ids=(
            HOUSING_REGION_ID,
            *(region.region_id for region in routes),
            *(region.region_id for region in insulation_regions),
        ),
        point_ids=tuple(point.point_id for point in terminals),
        metadata={"dirichlet_is_terminal_point_only": True},
    )
    routed_world = replace(
        world,
        regions=(*world.regions, housing, *insulation_regions, *routes),
        surfaces=detector_surfaces,
        points=terminals,
        objects=(*world.objects, source),
        metadata={**dict(world.metadata), "hv_feed": "finite_material_routing"},
    )
    return replace(setup, world=routed_world, materials=materials)
