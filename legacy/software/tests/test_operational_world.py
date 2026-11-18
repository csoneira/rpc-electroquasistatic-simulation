from copy import deepcopy

import numpy as np

from mrpc_sim.shared.config import load_shared_default_config
from mrpc_sim.stage0_setup.mesh2d import build_temporal_2d_x_mesh, build_temporal_2d_z_mesh
from mrpc_sim.stage1_run.step_2_eqs_evolution.model2d_nodal import REGION_GAS, REGION_GLASS, REGION_SPACER
from mrpc_sim.stage0_setup.rpc_world import (
    RPC_OBJECT_ID,
    RUNTIME_GAS_ID,
    RUNTIME_GLASS_ID,
    RUNTIME_SPACER_ID,
    build_rpc_world_mesh,
    build_rpc_world_setup,
)
from mrpc_sim_legacy.frontends.two_d_nodal import build_operating_point_model
from mrpc_sim.stage0_setup.world import World2D, WorldBounds2D, WorldRegion2D
from mrpc_sim.stage0_setup.world_mesh import (
    EQSMaterial2D,
    build_world_conforming_mesh,
    rasterize_world_materials,
)


def _small_cfg():
    cfg = deepcopy(load_shared_default_config())
    cfg["geometry"]["domain_mm"] = 8.0
    cfg["geometry"]["stagger_offsets_mm"] = [0.0, -2.0, 2.0]
    cfg["temporal2d"]["mesh"].update(
        {
            "x_fine_dx_mm": 0.05,
            "x_medium_dx_mm": 0.2,
            "x_coarse_dx_mm": 1.0,
            "x_fine_halfwidth_mm": 0.4,
            "x_medium_halfwidth_mm": 1.0,
            "z_gap_dz_mm": 0.025,
            "z_glass_dz_mm": 0.07,
        }
    )
    return cfg


def test_default_rpc_world_preserves_historical_detector_mesh():
    cfg = _small_cfg()
    setup = build_rpc_world_setup(cfg, "aligned", "fishing_line", 2.1e8)
    world_x, world_z = build_rpc_world_mesh(
        cfg, setup, "aligned", "fishing_line"
    )
    old_x, _, _ = build_temporal_2d_x_mesh(cfg, "aligned", "fishing_line")
    old_z, _, _ = build_temporal_2d_z_mesh(cfg, "fishing_line")

    assert np.array_equal(world_x, old_x)
    assert np.array_equal(world_z, old_z)
    detector = setup.world.object(RPC_OBJECT_ID)
    assert detector.metadata["origin_x_m"] == 0.0
    assert detector.metadata["origin_z_m"] == 0.0
    assert setup.world.fill_material_id == RUNTIME_GAS_ID


def test_world_rasterization_drives_legacy_region_masks_and_materials():
    cfg = _small_cfg()
    model = build_operating_point_model(
        cfg,
        rho_ohm_cm=2.1e10,
        rate_hz_cm2=0.0,
        layout="aligned",
        shape="fishing_line",
    )

    assert np.any(model.region_elem == REGION_GLASS)
    assert np.any(model.region_elem == REGION_GAS)
    assert np.any(model.region_elem == REGION_SPACER)
    assert np.all(
        model.material_id_elem[model.region_elem == REGION_GLASS]
        == RUNTIME_GLASS_ID
    )
    assert np.all(
        model.material_id_elem[model.region_elem == REGION_GAS]
        == RUNTIME_GAS_ID
    )
    assert np.all(
        model.material_id_elem[model.region_elem == REGION_SPACER]
        == RUNTIME_SPACER_ID
    )
    assert np.allclose(
        model.sigma_elem[model.region_elem == REGION_GLASS],
        1.0 / 2.1e8,
    )


def test_air_filled_world_places_detector_and_electrodes_inside_world():
    cfg = _small_cfg()
    cfg["world"] = {
        "world_id": "sealed_chamber_test",
        "margin_x_mm": 1.0,
        "margin_z_bottom_mm": 0.5,
        "margin_z_top_mm": 0.75,
        "fill_material_id": "dry_air_passive",
        "exterior_dx_mm": 0.5,
        "exterior_dz_mm": 0.25,
    }
    model = build_operating_point_model(
        cfg,
        rho_ohm_cm=2.1e10,
        rate_hz_cm2=123.0,
        layout="aligned",
        shape="fishing_line",
    )

    assert model.world.world_id == "sealed_chamber_test"
    assert np.isclose(model.x[0], -1.0e-3)
    assert np.isclose(model.x[-1], 9.0e-3)
    assert np.isclose(model.z[0], -0.5e-3)
    assert np.isclose(model.z[-1], model.detector_object.metadata["height_m"] + 0.75e-3)
    assert np.any(model.material_id_elem == "dry_air_passive")
    assert np.any(model.world_role_elem == "world_fill")

    fixed_rows = np.unique(model.fixed_idx // model.nx)
    assert 0 not in fixed_rows
    assert model.nz - 1 not in fixed_rows
    expected_rows = {
        int(np.argmin(np.abs(model.z - model.detector_origin_z_m))),
        int(
            np.argmin(
                np.abs(
                    model.z
                    - (
                        model.detector_origin_z_m
                        + model.detector_object.metadata["height_m"]
                    )
                )
            )
        ),
    }
    assert set(fixed_rows) == expected_rows

    outside = (
        (model.x < model.detector_x_min_m - 1e-15)
        | (model.x > model.detector_x_max_m + 1e-15)
    )
    assert np.all(model.deposition_wx[outside] == 0.0)
    assert np.all(model.local_flux_Hz_cm2[outside] == 0.0)
    assert np.all(model.blocked_columns[:, outside])

    V = model.initial_state()
    assert np.all(np.isfinite(V))
    I_dep, _ = model.source_vector(V)
    assert abs(np.sum(I_dep)) < 1e-18


def test_generic_world_rasterizer_respects_region_priority():
    world = World2D(
        world_id="priority-test",
        bounds=WorldBounds2D(0.0, 1.0, 0.0, 1.0),
        fill_material_id="air",
        regions=(
            WorldRegion2D(
                region_id="gas",
                material_id="gas",
                bounds=WorldBounds2D(0.1, 0.9, 0.1, 0.9),
                role="gas_gap",
                priority=10,
            ),
            WorldRegion2D(
                region_id="spacer",
                material_id="spacer",
                bounds=WorldBounds2D(0.4, 0.6, 0.4, 0.6),
                role="spacer",
                priority=100,
            ),
        ),
    )
    materials = {
        "air": EQSMaterial2D("air", 1.0, 0.0),
        "gas": EQSMaterial2D("gas", 2.0, 1e-12),
        "spacer": EQSMaterial2D("spacer", 4.0, 2e-12),
    }
    x, z = build_world_conforming_mesh(world, max_dx_m=0.1, max_dz_m=0.1)
    raster = rasterize_world_materials(world, x, z, materials)
    center_j = int(np.argmin(np.abs(0.5 * (z[:-1] + z[1:]) - 0.5)))
    center_i = int(np.argmin(np.abs(0.5 * (x[:-1] + x[1:]) - 0.5)))
    assert raster.material_id_elem[center_j, center_i] == "spacer"
    assert raster.role_elem[center_j, center_i] == "spacer"
    assert raster.epsilon_r_elem[center_j, center_i] == 4.0
