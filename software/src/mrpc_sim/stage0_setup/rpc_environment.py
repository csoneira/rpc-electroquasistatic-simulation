from __future__ import annotations

"""Map fixed-experiment configuration metadata onto a spatial RPC WORLD state."""

from typing import Mapping

from mrpc_sim.stage0_setup.world import World2D, WorldDefinitionError
from mrpc_sim.stage0_setup.world_environment import (
    GasMixtureState,
    RegionEnvironmentState,
    WorldEnvironment2D,
)
from mrpc_sim.stage0_setup.world_mesh import EQSMaterial2D


def _pressure_pa_from_mbar(value) -> float | None:
    if value is None:
        return None
    value = float(value)
    if value < 0.0:
        raise WorldDefinitionError("environment pressure must be non-negative")
    return value * 100.0


def _phase_from_material(material: EQSMaterial2D) -> str:
    kind = material.kind.lower()
    if "gas" in kind or "air" in kind:
        return "gas"
    if any(token in kind for token in ("glass", "spacer", "solid", "dielectric")):
        return "solid"
    return "unspecified"


def build_rpc_world_environment(
    world: World2D,
    materials: Mapping[str, EQSMaterial2D],
    cfg: dict,
) -> WorldEnvironment2D:
    """Translate the physical environment schema into spatial WORLD state.

    The current registry schema has one detector-internal gas mixture/pressure
    and one external pressure. Gas-gap regions receive the internal state.
    Exterior gas fill receives the external pressure. If the zoomed WORLD fill
    itself is the detector gas, it receives the internal state instead.

    Solids carry temperature but no fictitious thermodynamic gas pressure.
    ``external_gas_mixture`` is accepted as an optional forward-compatible field;
    when absent, the external gas identity remains explicitly unspecified even
    if the passive EQS material is named ``dry_air_passive``.
    """

    raw = cfg.get("environment", {}) or {}
    if not isinstance(raw, Mapping):
        raise WorldDefinitionError("environment configuration must be a mapping")

    internal_pressure = _pressure_pa_from_mbar(raw.get("internal_pressure_mbar"))
    external_pressure = _pressure_pa_from_mbar(raw.get("external_pressure_mbar"))
    temperature = raw.get("temperature_K")
    if temperature is not None:
        temperature = float(temperature)
        if temperature <= 0.0:
            raise WorldDefinitionError("environment temperature_K must be positive")

    internal_mixture = GasMixtureState.from_mapping(raw.get("gas_mixture"))
    external_mixture = GasMixtureState.from_mapping(raw.get("external_gas_mixture"))
    sealed = raw.get("sealed")
    humidity = raw.get("relative_humidity_percent")
    flow = raw.get("gas_flow_rate_sccm")
    humidity = None if humidity is None else float(humidity)
    flow = None if flow is None else float(flow)

    try:
        fill_material = materials[world.fill_material_id]
    except KeyError as exc:
        raise WorldDefinitionError(
            f"WORLD fill material {world.fill_material_id!r} is absent from material catalog"
        ) from exc
    fill_phase = _phase_from_material(fill_material)
    fill_is_internal_detector_gas = fill_material.kind == "detector_gas"
    fill_state = RegionEnvironmentState(
        medium_id=world.fill_material_id,
        phase=fill_phase,
        pressure_Pa=(
            internal_pressure
            if fill_phase == "gas" and fill_is_internal_detector_gas
            else external_pressure if fill_phase == "gas" else None
        ),
        temperature_K=temperature,
        gas_mixture=(
            internal_mixture
            if fill_phase == "gas" and fill_is_internal_detector_gas
            else external_mixture if fill_phase == "gas" else GasMixtureState()
        ),
        sealed=sealed if fill_phase == "gas" and fill_is_internal_detector_gas else None,
        relative_humidity_percent=humidity if fill_phase == "gas" else None,
        gas_flow_rate_sccm=flow if fill_phase == "gas" and fill_is_internal_detector_gas else None,
        metadata={
            "scope": "detector_internal" if fill_is_internal_detector_gas else "world_external",
            "source": "config.environment",
        },
    )

    region_states: dict[str, RegionEnvironmentState] = {}
    for region in world.regions:
        try:
            material = materials[region.material_id]
        except KeyError as exc:
            raise WorldDefinitionError(
                f"WORLD region {region.region_id!r} material is absent from material catalog"
            ) from exc
        phase = _phase_from_material(material)
        internal_gas = phase == "gas" and (
            region.role == "gas_gap"
            or str(region.metadata.get("environment_scope", "")) == "detector_internal"
        )
        external_gas = phase == "gas" and not internal_gas
        region_states[region.region_id] = RegionEnvironmentState(
            medium_id=region.material_id,
            phase=phase,
            pressure_Pa=(
                internal_pressure if internal_gas else external_pressure if external_gas else None
            ),
            temperature_K=temperature,
            gas_mixture=(
                internal_mixture
                if internal_gas
                else external_mixture if external_gas else GasMixtureState()
            ),
            sealed=sealed if internal_gas else None,
            relative_humidity_percent=humidity if phase == "gas" else None,
            gas_flow_rate_sccm=flow if internal_gas else None,
            metadata={
                "scope": "detector_internal" if internal_gas else "world_external" if external_gas else "solid",
                "role": region.role,
                "source": "config.environment",
            },
        )

    environment = WorldEnvironment2D(
        fill_state=fill_state,
        region_states=region_states,
        metadata={
            "schema": "project_case_environment_v2",
            "notes": raw.get("notes"),
        },
    )
    environment.validate_for_world(world)
    return environment
