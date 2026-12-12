from __future__ import annotations

"""Dimension-neutral point-region and stop-policy contracts."""

from dataclasses import dataclass
from numbers import Integral
from typing import Mapping

import numpy as np

from mrpc_sim.backends.api import SimulationPointSpec
from mrpc_sim.shared.store_paths import safe_component


@dataclass(frozen=True)
class PhaseSpaceRegion:
    """Finite set of independent fixed experiments to execute."""

    region_id: str
    points: tuple[SimulationPointSpec, ...]
    metadata: Mapping[str, object] | None = None

    def __post_init__(self):
        if not self.region_id:
            raise ValueError("region_id must be non-empty")
        if not self.points:
            raise ValueError("phase-space region must contain at least one point")
        ids = [safe_component(point.point_id, "point ID") for point in self.points]
        if len(set(ids)) != len(ids):
            raise ValueError("point_id values must be unique inside a phase-space region")


@dataclass(frozen=True)
class FixedTimeStop:
    """Advance physical supersteps until a requested physical time is reached."""

    end_time_s: float

    def __post_init__(self):
        if isinstance(self.end_time_s, bool):
            raise ValueError("end_time_s must be numeric")
        if not np.isfinite(self.end_time_s) or self.end_time_s < 0.0:
            raise ValueError("end_time_s must be finite and non-negative")


@dataclass(frozen=True)
class EquilibriumStop:
    """Advance physical supersteps until stationary EQS residual convergence."""

    residual_inf_A: float = 1e-10
    min_time_s: float = 0.0
    max_time_s: float = 1e6
    consecutive_steps: int = 2
    current_density_atol_A_m3: float | None = None
    local_current_rtol: float = 0.0
    surface_current_atol_A_m2: float | None = None
    stability_window_s: float | None = None
    stability_atol_V: float | None = None

    def __post_init__(self):
        numeric = (self.residual_inf_A, self.min_time_s, self.max_time_s,
                   self.current_density_atol_A_m3, self.local_current_rtol,
                   self.surface_current_atol_A_m2, self.stability_window_s,
                   self.stability_atol_V)
        if any(isinstance(value, bool) for value in numeric):
            raise ValueError("equilibrium limits must be numeric")
        if not np.isfinite(self.residual_inf_A) or self.residual_inf_A <= 0.0:
            raise ValueError("residual_inf_A must be finite and positive")
        if not np.isfinite(self.min_time_s) or self.min_time_s < 0.0:
            raise ValueError("min_time_s must be finite and non-negative")
        if not np.isfinite(self.max_time_s) or self.max_time_s <= 0.0:
            raise ValueError("max_time_s must be finite and positive")
        if self.min_time_s > self.max_time_s:
            raise ValueError("min_time_s must not exceed max_time_s")
        if self.current_density_atol_A_m3 is not None and (
            not np.isfinite(self.current_density_atol_A_m3)
            or self.current_density_atol_A_m3 < 0
        ):
            raise ValueError("current_density_atol_A_m3 must be finite and non-negative")
        if self.surface_current_atol_A_m2 is not None and (
            not np.isfinite(self.surface_current_atol_A_m2)
            or self.surface_current_atol_A_m2 < 0
        ):
            raise ValueError("surface_current_atol_A_m2 must be finite and non-negative")
        if not np.isfinite(self.local_current_rtol) or not 0 <= self.local_current_rtol < 1:
            raise ValueError("local_current_rtol must be finite and in [0, 1)")
        if (self.stability_window_s is None) != (self.stability_atol_V is None):
            raise ValueError("stability_window_s and stability_atol_V must be specified together")
        if self.stability_window_s is not None and (
            not np.isfinite(self.stability_window_s)
            or not 0 < self.stability_window_s <= self.max_time_s
            or not np.isfinite(self.stability_atol_V)
            or self.stability_atol_V <= 0
        ):
            raise ValueError("equilibrium stability needs a positive voltage tolerance and a window within the horizon")
        if (isinstance(self.consecutive_steps, bool)
                or not isinstance(self.consecutive_steps, Integral)
                or self.consecutive_steps <= 0):
            raise ValueError("consecutive_steps must be a positive integer")


@dataclass(frozen=True)
class StepCountStop:
    """Stop after accepted supersteps, with a safety time horizon."""

    max_steps: int
    max_time_s: float

    def __post_init__(self):
        if isinstance(self.max_time_s, bool):
            raise ValueError("max_time_s must be numeric")
        if isinstance(self.max_steps, bool) or int(self.max_steps) != self.max_steps or self.max_steps < 0:
            raise ValueError("max_steps must be a non-negative integer")
        if not np.isfinite(self.max_time_s) or self.max_time_s <= 0.0:
            raise ValueError("max_time_s must be finite and positive")


@dataclass(frozen=True)
class WallClockStop:
    """Stop one launch at a safe solver boundary after a wall-clock budget.

    The simulated-time horizon is a safety limit. Re-launching with ``--resume``
    starts a fresh wall-clock budget and continues from the persisted checkpoint.
    """

    max_wall_time_s: float
    max_time_s: float = 1e6
    target_policy: FixedTimeStop | EquilibriumStop | StepCountStop | None = None

    def __post_init__(self):
        if not isinstance(self.target_policy, (FixedTimeStop, EquilibriumStop, StepCountStop, type(None))):
            raise ValueError("target_policy must be a supported stop policy or None")
        if isinstance(self.max_wall_time_s, bool) or isinstance(self.max_time_s, bool):
            raise ValueError("wall-clock limits must be numeric")
        if not np.isfinite(self.max_wall_time_s) or self.max_wall_time_s <= 0.0:
            raise ValueError("max_wall_time_s must be finite and positive")
        if not np.isfinite(self.max_time_s) or self.max_time_s <= 0.0:
            raise ValueError("max_time_s must be finite and positive")


StopPolicy = FixedTimeStop | EquilibriumStop | StepCountStop | WallClockStop
