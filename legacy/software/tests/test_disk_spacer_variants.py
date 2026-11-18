from __future__ import annotations

import numpy as np
import pytest

from mrpc_sim.stage0_setup.rpc_world import (
    RUNTIME_GAS_ID,
    RUNTIME_SPACER_CORE_ID,
    RUNTIME_SPACER_ID,
    build_rpc_world_setup,
)
from mrpc_sim_legacy.frontends.two_d_nodal import build_operating_point_model
from mrpc_sim.proposal.expansion import (
    config_for_point,
    expand_scan,
    load_scan_catalog,
    resolve_base_config,
)
from mrpc_sim.stage0_setup.world import WorldDefinitionError


CATALOG_PATH = "software/tests/fixtures/configs/validation/spacer_variants/spacer_variant_tests.json"


def _expanded(label: str):
    catalog = load_scan_catalog(CATALOG_PATH)
    definition, points = expand_scan(catalog, label)
    _, base_cfg = resolve_base_config(CATALOG_PATH, definition)
    return base_cfg, points


def test_trapezoid_scan_compares_flat_and_tapered_disk_profiles():
    base_cfg, points = _expanded("test_disk_trapezoid_profile")

    assert [point["parameters"]["disk_profile"] for point in points] == [
        "flat",
        "trapezoid",
    ]
    assert all(point["parameters"]["disk_spacer_diameter_mm"] == 2.0 for point in points)

    flat_cfg = config_for_point(base_cfg, points[0]["parameters"])
    trapezoid_cfg = config_for_point(base_cfg, points[1]["parameters"])
    flat = build_rpc_world_setup(flat_cfg, "aligned", "disk", 2.1e8)
    trapezoid = build_rpc_world_setup(trapezoid_cfg, "aligned", "disk", 2.1e8)

    flat_region = flat.world.region("rpc_spacer_g0_0")
    trapezoid_region = trapezoid.world.region("rpc_spacer_g0_0")
    assert flat_region.geometry["type"] == "box"
    assert trapezoid_region.geometry["type"] == "convex_polygon"

    gap_lo, gap_hi = trapezoid.detector.metadata["gap_bounds_z_m"][0]
    center_x = 0.5 * (
        trapezoid.detector.metadata["bounds"].x_min_m
        + trapezoid.detector.metadata["bounds"].x_max_m
    )
    # x = center + 0.75 mm is inside the 2 mm-wide flat disk everywhere,
    # but outside the 1 mm-wide top face of the trapezoid.
    probe_x = center_x + 0.75e-3
    near_bottom_z = gap_lo + 0.05 * (gap_hi - gap_lo)
    near_top_z = gap_lo + 0.95 * (gap_hi - gap_lo)

    assert flat.world.region_at_point(probe_x, near_top_z).material_id == RUNTIME_SPACER_ID
    assert trapezoid.world.region_at_point(probe_x, near_bottom_z).material_id == RUNTIME_SPACER_ID
    assert trapezoid.world.region_at_point(probe_x, near_top_z).material_id == RUNTIME_GAS_ID


def test_trapezoid_rejects_finite_spread_spacer_receiver_approximation():
    base_cfg, points = _expanded("test_disk_trapezoid_profile")
    cfg = config_for_point(base_cfg, points[1]["parameters"])
    cfg["deposition"] = {
        "backend": "local_gap_column_qE_gaussian_species_spread",
    }

    with pytest.raises(WorldDefinitionError, match="zero-spread"):
        build_rpc_world_setup(cfg, "aligned", "disk", 2.1e8)


def test_conductive_core_scan_adds_floating_material_not_electrode():
    base_cfg, points = _expanded("test_disk_conductive_core")

    assert [point["parameters"]["disk_core_enabled"] for point in points] == [
        False,
        True,
    ]

    plain_cfg = config_for_point(base_cfg, points[0]["parameters"])
    core_cfg = config_for_point(base_cfg, points[1]["parameters"])
    plain = build_rpc_world_setup(plain_cfg, "aligned", "disk", 2.1e8)
    core = build_rpc_world_setup(core_cfg, "aligned", "disk", 2.1e8)

    assert RUNTIME_SPACER_CORE_ID not in plain.materials
    assert RUNTIME_SPACER_CORE_ID in core.materials
    assert np.isclose(core.materials[RUNTIME_SPACER_CORE_ID].sigma_S_m, 1.0e-4)
    assert np.isclose(core.materials[RUNTIME_SPACER_CORE_ID].epsilon_r, 3.2)

    gap_lo, gap_hi = core.detector.metadata["gap_bounds_z_m"][0]
    center_x = 0.5 * (
        core.detector.metadata["bounds"].x_min_m
        + core.detector.metadata["bounds"].x_max_m
    )
    center_z = 0.5 * (gap_lo + gap_hi)
    center_region = core.world.region_at_point(center_x, center_z)
    assert center_region is not None
    assert center_region.material_id == RUNTIME_SPACER_CORE_ID
    assert center_region.metadata["component"] == "conductive_core"

    # The inclusion is a passive finite-conductivity material region. It does
    # not add any Dirichlet/floating-electrode surface to the WORLD boundary set.
    assert len(core.world.surfaces) == len(plain.world.surfaces) == 2
    assert all(surface.role == "electrode" for surface in core.world.surfaces)


def test_conductive_core_is_rasterized_inside_the_disk_electrical_model():
    base_cfg, points = _expanded("test_disk_conductive_core")
    cfg = config_for_point(base_cfg, points[1]["parameters"])
    model = build_operating_point_model(
        cfg,
        rho_ohm_cm=2.1e10,
        rate_hz_cm2=10000.0,
        layout="aligned",
        shape="disk",
    )

    core_mask = model.material_id_elem == RUNTIME_SPACER_CORE_ID
    spacer_mask = model.material_id_elem == RUNTIME_SPACER_ID
    assert np.any(core_mask)
    assert np.any(spacer_mask)
    assert np.allclose(model.sigma_elem[core_mask], 1.0e-4)
    assert np.all(model.region_elem[core_mask] == model.region_elem[spacer_mask][0])
