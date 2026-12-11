from __future__ import annotations

"""Dimension-independent, piecewise-constant experimental operations."""

from dataclasses import asdict, dataclass
from math import isfinite
from typing import Mapping


@dataclass(frozen=True)
class PotentialEquilibriumCriterion:
    """Criterion on full-potential change over a configured time window."""

    window_s: float
    relative_tolerance: float
    min_time_s: float = 0.0

    def __post_init__(self) -> None:
        if not isfinite(self.window_s) or self.window_s <= 0.0:
            raise ValueError("equilibrium criterion window_s must be finite and positive")
        if not isfinite(self.relative_tolerance) or not 0.0 < self.relative_tolerance < 1.0:
            raise ValueError("equilibrium criterion relative_tolerance must lie in (0, 1)")
        if not isfinite(self.min_time_s) or self.min_time_s < 0.0:
            raise ValueError("equilibrium criterion min_time_s must be finite and non-negative")

    def as_dict(self) -> dict:
        return asdict(self)


# Compatibility alias for code that used the original HV-cutoff-only name.
EquilibriumHVCutoff = PotentialEquilibriumCriterion


@dataclass(frozen=True)
class OperationEvent:
    """Change the applied HV and/or incident flux at one physical time."""

    time_s: float
    hv_scale: float | None = None
    flux_scale: float | None = None

    def __post_init__(self) -> None:
        if not isfinite(self.time_s) or self.time_s <= 0.0:
            raise ValueError("operation event time_s must be finite and positive")
        for name, value in (("hv_scale", self.hv_scale), ("flux_scale", self.flux_scale)):
            if value is not None and (not isfinite(value) or value < 0.0):
                raise ValueError(f"{name} must be finite and non-negative")
        if self.hv_scale is None and self.flux_scale is None:
            raise ValueError("operation event must change HV and/or flux")


@dataclass(frozen=True)
class OperationSchedule:
    """Initial operation state followed by ordered HV/flux setpoint changes.

    Scales multiply the physical point's nominal HV boundary values and flux.
    Keeping schedules in physical time and independent of mesh dimensionality
    lets each solver backend apply the same experimental protocol.
    """

    events: tuple[OperationEvent, ...]
    initial_hv_scale: float = 1.0
    initial_flux_scale: float = 1.0
    equilibrium_hv_off: PotentialEquilibriumCriterion | None = None
    equilibrium_stop_after_hv_off: PotentialEquilibriumCriterion | None = None

    def __post_init__(self) -> None:
        for name, value in (
            ("initial_hv_scale", self.initial_hv_scale),
            ("initial_flux_scale", self.initial_flux_scale),
        ):
            if not isfinite(value) or value < 0.0:
                raise ValueError(f"{name} must be finite and non-negative")
        times = tuple(event.time_s for event in self.events)
        if times != tuple(sorted(set(times))):
            raise ValueError("operation event times must be unique and increasing")

    def validate_horizon(self, end_time_s: float) -> None:
        if self.events and self.events[-1].time_s > end_time_s:
            raise ValueError("operation events must lie within the simulation horizon")

    def as_dict(self) -> dict:
        result = {
            "initial_hv_scale": self.initial_hv_scale,
            "initial_flux_scale": self.initial_flux_scale,
            "events": [asdict(event) for event in self.events],
        }
        if self.equilibrium_hv_off is not None:
            result["equilibrium_hv_off"] = self.equilibrium_hv_off.as_dict()
        if self.equilibrium_stop_after_hv_off is not None:
            result["equilibrium_stop_after_hv_off"] = self.equilibrium_stop_after_hv_off.as_dict()
        return result


def operation_schedule_from_definition(
    raw: Mapping[str, object] | None,
) -> OperationSchedule | None:
    """Parse a declarative operations block from an abstract-experiment definition."""

    if raw is None:
        return None
    if not isinstance(raw, Mapping):
        raise TypeError("proposal operations must be a mapping")
    allowed = {
        "initial_hv_scale", "initial_flux_scale", "events", "equilibrium_hv_off",
        "equilibrium_stop_after_hv_off",
    }
    unknown = set(raw) - allowed
    if unknown:
        raise ValueError(f"unknown operation schedule keys: {sorted(unknown)}")
    event_rows = raw.get("events", ())
    if not isinstance(event_rows, (list, tuple)):
        raise TypeError("operation events must be a list")
    events = []
    for index, row in enumerate(event_rows):
        if not isinstance(row, Mapping):
            raise TypeError(f"operation event {index} must be a mapping")
        event_unknown = set(row) - {"time_s", "hv_scale", "flux_scale"}
        if event_unknown:
            raise ValueError(
                f"unknown keys in operation event {index}: {sorted(event_unknown)}"
            )
        if "time_s" not in row:
            raise ValueError(f"operation event {index} needs time_s")
        events.append(
            OperationEvent(
                time_s=float(row["time_s"]),
                hv_scale=(float(row["hv_scale"]) if row.get("hv_scale") is not None else None),
                flux_scale=(
                    float(row["flux_scale"]) if row.get("flux_scale") is not None else None
                ),
            )
        )
    def parse_equilibrium_policy(key: str):
        value = raw.get(key)
        if value is None:
            return None
        if not isinstance(value, Mapping):
            raise TypeError(f"{key} must be a mapping")
        unknown = set(value) - {"window_s", "relative_tolerance", "min_time_s"}
        if unknown:
            raise ValueError(f"unknown {key} keys: {sorted(unknown)}")
        if "window_s" not in value or "relative_tolerance" not in value:
            raise ValueError(f"{key} needs window_s and relative_tolerance")
        return PotentialEquilibriumCriterion(
            window_s=float(value["window_s"]),
            relative_tolerance=float(value["relative_tolerance"]),
            min_time_s=float(value.get("min_time_s", 0.0)),
        )

    equilibrium_hv_off = parse_equilibrium_policy("equilibrium_hv_off")
    equilibrium_stop_after_hv_off = parse_equilibrium_policy(
        "equilibrium_stop_after_hv_off"
    )
    return OperationSchedule(
        events=tuple(events),
        initial_hv_scale=float(raw.get("initial_hv_scale", 1.0)),
        initial_flux_scale=float(raw.get("initial_flux_scale", 1.0)),
        equilibrium_hv_off=equilibrium_hv_off,
        equilibrium_stop_after_hv_off=equilibrium_stop_after_hv_off,
    )


def final_operation_scales(schedule, applied_events=()):
    """Recover actual final setpoints, never the unapplied planned events."""
    if applied_events:
        last = applied_events[-1]
        scales = float(last["hv_scale"]), float(last["flux_scale"])
    else:
        schedule = schedule or {}
        scales = (float(schedule.get("initial_hv_scale", 1.0)),
                  float(schedule.get("initial_flux_scale", 1.0)))
    if any(not isfinite(scale) or scale < 0.0 for scale in scales):
        raise ValueError("stored operating scales must be finite and non-negative")
    return scales
