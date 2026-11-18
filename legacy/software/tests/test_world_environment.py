from copy import deepcopy

import numpy as np
import pytest

from mrpc_sim.shared.config import load_shared_default_config
from mrpc_sim_legacy.frontends.two_d_nodal import build_operating_point_model
from mrpc_sim.stage0_setup.world import (
    World2D,
    WorldBounds2D,
    WorldDefinitionError,
    WorldRegion2D,
    WorldSurface2D,
)
from mrpc_sim.stage0_setup.world_environment import (
    GasComponent,
    GasMixtureState,
    RegionEnvironmentState,
    WORLD_FILL_REGION_ID,
    WorldEnvironment2D,
)


def _small_environment_cfg():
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
    cfg["world"] = {
        "world_id": "environment-test-world",
        "margin_x_mm": 1.0,
        "margin_z_bottom_mm": 0.5,
        "margin_z_top_mm": 0.5,
        "fill_material_id": "dry_air_passive",
        "exterior_dx_mm": 0.5,
        "exterior_dz_mm": 0.25,
    }
    cfg["environment"] = {
        "gas_mixture": {
            "status": "specified",
            "basis": "volume_fraction",
            "components": [
                {"species": "C2F4H2", "fraction": 0.85},
                {"species": "i-C4H10", "fraction": 0.05},
                {"species": "SF6", "fraction": 0.10},
            ],
        },
        "internal_pressure_mbar": 970.0,
        "external_pressure_mbar": 1013.0,
        "temperature_K": 296.15,
        "sealed": True,
        "relative_humidity_percent": 35.0,
        "gas_flow_rate_sccm": 12.0,
    }
    return cfg


def test_canonical_rpc_world_maps_internal_external_and_solid_environment():
    cfg = _small_environment_cfg()
    model = build_operating_point_model(
        cfg,
        rho_ohm_cm=2.1e10,
        rate_hz_cm2=0.0,
        layout="aligned",
        shape="fishing_line",
    )
    environment = model.world.environment
    assert environment is not None

    fill = environment.fill_state
    assert fill.phase == "gas"
    assert np.isclose(fill.pressure_mbar, 1013.0)
    assert fill.temperature_K == 296.15
    # The current case schema identifies the detector gas, not the external gas.
    assert fill.gas_mixture.status == "unspecified"

    gap = environment.state_for_region("rpc_gap_0")
    assert gap.phase == "gas"
    assert np.isclose(gap.pressure_mbar, 970.0)
    assert gap.sealed is True
    assert gap.gas_flow_rate_sccm == 12.0
    assert gap.gas_mixture.status == "specified"
    assert gap.gas_mixture.identity.startswith("volume_fraction:")
    assert gap.ideal_gas_number_density_m3 is not None

    glass = environment.state_for_region("rpc_plate_0")
    assert glass.phase == "solid"
    assert glass.pressure_Pa is None
    assert glass.temperature_K == 296.15
    assert glass.gas_mixture.status == "unspecified"


def test_environment_point_lookup_uses_same_region_priority_as_material_rasterizer():
    cfg = _small_environment_cfg()
    model = build_operating_point_model(
        cfg,
        rho_ohm_cm=2.1e10,
        rate_hz_cm2=0.0,
        layout="aligned",
        shape="fishing_line",
    )
    environment = model.world.environment
    assert environment is not None

    gap_lo, gap_hi = model.detector_object.metadata["gap_bounds_z_m"][0]
    z_mid = 0.5 * (gap_lo + gap_hi)
    gas_state = environment.state_at(model.world, 1.0e-3, z_mid)
    spacer_state = environment.state_at(model.world, 4.0e-3, z_mid)
    external_state = environment.state_at(model.world, -0.5e-3, z_mid)

    assert gas_state.phase == "gas"
    assert np.isclose(gas_state.pressure_mbar, 970.0)
    assert spacer_state.phase == "solid"
    assert spacer_state.pressure_Pa is None
    assert external_state is environment.fill_state
    assert np.isclose(external_state.pressure_mbar, 1013.0)


def test_surface_side_query_resolves_pressure_jump_without_geometric_epsilon():
    internal = WorldRegion2D(
        region_id="inside_gas",
        material_id="gas",
        bounds=WorldBounds2D(0.0, 1.0, 0.0, 0.5),
        role="gas_volume",
        priority=10,
    )
    membrane = WorldSurface2D(
        surface_id="membrane",
        orientation="horizontal",
        coordinate_m=0.5,
        span_min_m=0.0,
        span_max_m=1.0,
        role="mechanical_interface",
    )
    environment = WorldEnvironment2D(
        fill_state=RegionEnvironmentState(
            medium_id="external_air",
            phase="gas",
            pressure_Pa=100_000.0,
            temperature_K=293.15,
        ),
        region_states={
            "inside_gas": RegionEnvironmentState(
                medium_id="detector_gas",
                phase="gas",
                pressure_Pa=110_000.0,
                temperature_K=293.15,
            )
        },
    )
    world = World2D(
        world_id="pressure-interface",
        bounds=WorldBounds2D(0.0, 1.0, 0.0, 1.0),
        fill_material_id="external_air",
        regions=(internal,),
        surfaces=(membrane,),
        environment=environment,
    )

    sides = environment.surface_sides(world, "membrane")
    assert sides.negative_region_id == "inside_gas"
    assert sides.positive_region_id == WORLD_FILL_REGION_ID
    assert sides.negative.pressure_Pa == 110_000.0
    assert sides.positive.pressure_Pa == 100_000.0
    assert sides.pressure_jump_positive_minus_negative_Pa == -10_000.0


def test_attached_environment_must_cover_every_world_region():
    environment = WorldEnvironment2D(
        fill_state=RegionEnvironmentState("air", phase="gas"),
        region_states={},
    )
    with pytest.raises(WorldDefinitionError, match="missing region"):
        World2D(
            world_id="incomplete-environment",
            bounds=WorldBounds2D(0.0, 1.0, 0.0, 1.0),
            fill_material_id="air",
            regions=(
                WorldRegion2D(
                    region_id="gas",
                    material_id="gas",
                    bounds=WorldBounds2D(0.1, 0.9, 0.1, 0.9),
                ),
            ),
            environment=environment,
        )


def test_gas_mixture_validation_and_identity_are_explicit():
    mixture = GasMixtureState(
        status="specified",
        basis="mole_fraction",
        components=(
            GasComponent("A", 0.8),
            GasComponent("B", 0.2),
        ),
    )
    assert mixture.identity == "mole_fraction:A:0.8+B:0.2"
    with pytest.raises(WorldDefinitionError, match="sum to 1"):
        GasMixtureState(
            status="specified",
            basis="mole_fraction",
            components=(GasComponent("A", 0.7), GasComponent("B", 0.2)),
        )
