import numpy as np
import pytest

from mrpc_sim.phase_space import NumericalPolicy, PhysicalPhaseSpacePoint
from mrpc_sim.world import (
    SlowWorldState,
    World2D,
    WorldBounds2D,
    WorldDefinitionError,
    WorldObject2D,
    WorldRegion2D,
)


def test_detector_regions_live_inside_world_with_background_fill():
    bounds = WorldBounds2D(0.0, 0.10, -0.02, 0.02)
    chamber = WorldRegion2D(
        region_id="sealed_detector",
        material_id="detector_gas",
        object_id="rpc0",
        bounds=WorldBounds2D(0.02, 0.08, -0.005, 0.005),
        geometry={"type": "box"},
    )
    detector = WorldObject2D(
        object_id="rpc0",
        kind="rpc_detector",
        region_ids=("sealed_detector",),
    )
    world = World2D(
        world_id="sealed_chamber_world",
        bounds=bounds,
        fill_material_id="air",
        regions=(chamber,),
        objects=(detector,),
    )

    assert world.fill_material_id == "air"
    assert world.object("rpc0").region_ids == ("sealed_detector",)
    assert world.region("sealed_detector").material_id == "detector_gas"


def test_zoomed_world_does_not_require_external_air():
    world = World2D(
        world_id="riegler_zoom",
        bounds=WorldBounds2D(0.0, 1e-3, 0.0, 3.3e-3),
        fill_material_id="riegler_gas",
    )
    assert world.fill_material_id == "riegler_gas"


def test_region_outside_world_is_rejected():
    with pytest.raises(WorldDefinitionError):
        World2D(
            world_id="bad",
            bounds=WorldBounds2D(0.0, 1.0, 0.0, 1.0),
            fill_material_id="air",
            regions=(
                WorldRegion2D(
                    region_id="outside",
                    material_id="glass",
                    bounds=WorldBounds2D(0.5, 1.5, 0.0, 1.0),
                ),
            ),
        )


def test_physical_phase_space_is_separate_from_numerical_policy():
    world = World2D(
        world_id="w",
        bounds=WorldBounds2D(0.0, 1.0, 0.0, 1.0),
        fill_material_id="gas",
    )
    point = PhysicalPhaseSpacePoint(
        point_id="p0",
        world=world,
        environment={"temperature_K": 293.15},
        irradiation={"profile": "uniform"},
        deposition={"backend": "local_gap_column_qE_zero_spread"},
    )
    policy = NumericalPolicy(
        mesh={"dx_m": 1e-3},
        time_integration={"dt_s": 1.0},
        coupling={"mode": "newton"},
    )
    state = SlowWorldState(
        time_s=0.0,
        world=point.world,
        potential_V=np.array([0.0, 1000.0]),
        mesh_id="mesh0",
    )

    assert point.world is state.world
    assert policy.mesh["dx_m"] == 1e-3
