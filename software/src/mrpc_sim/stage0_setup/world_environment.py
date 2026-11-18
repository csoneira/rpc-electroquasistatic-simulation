from __future__ import annotations

"""Spatial environmental state attached to WORLD material regions.

Passive material properties and thermodynamic state are deliberately separate.
For example, ``dry_air_passive`` in the material registry defines epsilon_r and
sigma for EQS assembly; the classes in this module define pressure, temperature,
phase and gas identity for the same physical region.

The environmental state is spatial: WORLD fill has one state and every embedded
material region has an explicit state. This gives Step 1 a well-defined local gas
state and gives future mechanics a clean way to inspect the two sides of a
surface without encoding pressure as an electrical material property.
"""

from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Mapping

import numpy as np

from mrpc_sim.stage0_setup.world import World2D, WorldDefinitionError, WorldSurface2D


BOLTZMANN_J_K = 1.380649e-23
WORLD_FILL_REGION_ID = "__world_fill__"


@dataclass(frozen=True)
class GasComponent:
    species: str
    fraction: float

    def __post_init__(self) -> None:
        if not self.species.strip():
            raise WorldDefinitionError("gas component species must be non-empty")
        if not np.isfinite(self.fraction) or self.fraction < 0.0:
            raise WorldDefinitionError("gas component fraction must be finite and non-negative")


@dataclass(frozen=True)
class GasMixtureState:
    """Gas identity carried with the local environmental state."""

    status: str = "unspecified"
    basis: str | None = None
    components: tuple[GasComponent, ...] = ()

    def __post_init__(self) -> None:
        if self.status not in {"specified", "unspecified"}:
            raise WorldDefinitionError("gas mixture status must be 'specified' or 'unspecified'")
        if self.status == "unspecified":
            if self.components:
                raise WorldDefinitionError("unspecified gas mixture cannot contain components")
            return
        if self.basis not in {"volume_fraction", "mole_fraction"}:
            raise WorldDefinitionError(
                "specified gas mixture basis must be 'volume_fraction' or 'mole_fraction'"
            )
        if not self.components:
            raise WorldDefinitionError("specified gas mixture requires at least one component")
        species = [component.species for component in self.components]
        if len(set(species)) != len(species):
            raise WorldDefinitionError("gas mixture species must be unique")
        total = float(sum(component.fraction for component in self.components))
        if abs(total - 1.0) > 1e-6:
            raise WorldDefinitionError(f"gas mixture fractions must sum to 1; got {total}")

    @classmethod
    def from_mapping(cls, raw: Mapping[str, Any] | None) -> "GasMixtureState":
        if raw is None:
            return cls()
        if not isinstance(raw, Mapping):
            raise WorldDefinitionError("gas mixture must be a mapping")
        status = str(raw.get("status", "specified"))
        basis = raw.get("basis")
        components = tuple(
            GasComponent(str(component["species"]), float(component["fraction"]))
            for component in raw.get("components", [])
        )
        return cls(status=status, basis=None if basis is None else str(basis), components=components)

    def as_mapping(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "basis": self.basis,
            "components": [
                {"species": component.species, "fraction": component.fraction}
                for component in self.components
            ],
        }

    @property
    def identity(self) -> str:
        if self.status == "unspecified":
            return "unspecified"
        body = "+".join(
            f"{component.species}:{component.fraction:.12g}"
            for component in self.components
        )
        return f"{self.basis}:{body}"


@dataclass(frozen=True)
class RegionEnvironmentState:
    """Thermodynamic/environment state associated with one WORLD region."""

    medium_id: str
    phase: str = "unspecified"
    pressure_Pa: float | None = None
    temperature_K: float | None = None
    gas_mixture: GasMixtureState = field(default_factory=GasMixtureState)
    sealed: bool | None = None
    relative_humidity_percent: float | None = None
    gas_flow_rate_sccm: float | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.medium_id.strip():
            raise WorldDefinitionError("environment medium_id must be non-empty")
        if self.phase not in {"gas", "liquid", "solid", "unspecified"}:
            raise WorldDefinitionError(
                "environment phase must be gas, liquid, solid or unspecified"
            )
        if self.pressure_Pa is not None:
            if not np.isfinite(self.pressure_Pa) or self.pressure_Pa < 0.0:
                raise WorldDefinitionError("environment pressure_Pa must be non-negative or null")
            if self.phase not in {"gas", "liquid", "unspecified"}:
                raise WorldDefinitionError("thermodynamic pressure cannot be attached to a solid region")
        if self.temperature_K is not None and (
            not np.isfinite(self.temperature_K) or self.temperature_K <= 0.0
        ):
            raise WorldDefinitionError("environment temperature_K must be positive or null")
        if self.phase != "gas" and self.gas_mixture.status == "specified":
            raise WorldDefinitionError("a specified gas mixture requires phase='gas'")
        if self.sealed is not None and not isinstance(self.sealed, bool):
            raise WorldDefinitionError("environment sealed must be boolean or null")
        if self.relative_humidity_percent is not None and (
            not np.isfinite(self.relative_humidity_percent)
            or not 0.0 <= self.relative_humidity_percent <= 100.0
        ):
            raise WorldDefinitionError(
                "relative_humidity_percent must be between 0 and 100 or null"
            )
        if self.gas_flow_rate_sccm is not None and (
            not np.isfinite(self.gas_flow_rate_sccm) or self.gas_flow_rate_sccm < 0.0
        ):
            raise WorldDefinitionError("gas_flow_rate_sccm must be non-negative or null")
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))

    @property
    def pressure_mbar(self) -> float | None:
        return None if self.pressure_Pa is None else float(self.pressure_Pa / 100.0)

    @property
    def ideal_gas_number_density_m3(self) -> float | None:
        if self.phase != "gas" or self.pressure_Pa is None or self.temperature_K is None:
            return None
        return float(self.pressure_Pa / (BOLTZMANN_J_K * self.temperature_K))


@dataclass(frozen=True)
class SurfaceEnvironmentSides:
    surface_id: str
    negative_region_id: str
    positive_region_id: str
    negative: RegionEnvironmentState
    positive: RegionEnvironmentState

    @property
    def pressure_jump_positive_minus_negative_Pa(self) -> float | None:
        if self.negative.pressure_Pa is None or self.positive.pressure_Pa is None:
            return None
        return float(self.positive.pressure_Pa - self.negative.pressure_Pa)


@dataclass(frozen=True)
class WorldEnvironment2D:
    """Complete environmental state over one WORLD."""

    fill_state: RegionEnvironmentState
    region_states: Mapping[str, RegionEnvironmentState]
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        states = dict(self.region_states)
        if WORLD_FILL_REGION_ID in states:
            raise WorldDefinitionError(
                f"{WORLD_FILL_REGION_ID!r} is reserved for the WORLD fill state"
            )
        if any(not str(region_id).strip() for region_id in states):
            raise WorldDefinitionError("environment region ids must be non-empty")
        if not all(isinstance(state, RegionEnvironmentState) for state in states.values()):
            raise WorldDefinitionError("all environment region states must be RegionEnvironmentState")
        object.__setattr__(self, "region_states", MappingProxyType(states))
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))

    def validate_for_world(self, world: World2D) -> None:
        known = {region.region_id for region in world.regions}
        supplied = set(self.region_states)
        missing = sorted(known.difference(supplied))
        unknown = sorted(supplied.difference(known))
        if missing:
            raise WorldDefinitionError(
                "WORLD environment is missing region state(s): " + ", ".join(missing)
            )
        if unknown:
            raise WorldDefinitionError(
                "WORLD environment references unknown region state(s): " + ", ".join(unknown)
            )

    def state_for_region(self, region_id: str | None) -> RegionEnvironmentState:
        if region_id in {None, WORLD_FILL_REGION_ID}:
            return self.fill_state
        try:
            return self.region_states[str(region_id)]
        except KeyError as exc:
            raise KeyError(f"no environmental state for WORLD region {region_id!r}") from exc

    def state_at(
        self,
        world: World2D,
        x_m: float,
        z_m: float,
        *,
        atol_m: float = 1e-15,
    ) -> RegionEnvironmentState:
        region = world.region_at_point(x_m, z_m, atol_m=atol_m)
        return self.state_for_region(None if region is None else region.region_id)

    def region_id_at(
        self,
        world: World2D,
        x_m: float,
        z_m: float,
        *,
        atol_m: float = 1e-15,
    ) -> str:
        region = world.region_at_point(x_m, z_m, atol_m=atol_m)
        return WORLD_FILL_REGION_ID if region is None else region.region_id

    def surface_sides(
        self,
        world: World2D,
        surface: WorldSurface2D | str,
    ) -> SurfaceEnvironmentSides:
        if isinstance(surface, str):
            surface = world.surface(surface)
        midpoint = 0.5 * (surface.span_min_m + surface.span_max_m)
        minus = float(np.nextafter(surface.coordinate_m, -np.inf))
        plus = float(np.nextafter(surface.coordinate_m, np.inf))
        if surface.orientation == "horizontal":
            negative_point = (midpoint, minus)
            positive_point = (midpoint, plus)
        else:
            negative_point = (minus, midpoint)
            positive_point = (plus, midpoint)

        negative_id = self.region_id_at(world, *negative_point, atol_m=0.0)
        positive_id = self.region_id_at(world, *positive_point, atol_m=0.0)
        return SurfaceEnvironmentSides(
            surface_id=surface.surface_id,
            negative_region_id=negative_id,
            positive_region_id=positive_id,
            negative=self.state_for_region(negative_id),
            positive=self.state_for_region(positive_id),
        )
