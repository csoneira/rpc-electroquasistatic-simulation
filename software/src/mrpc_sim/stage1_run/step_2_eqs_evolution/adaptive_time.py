"""Adaptive integration policy shared by proposal validation and the driver."""
from __future__ import annotations

from dataclasses import dataclass, fields
from typing import Mapping

import numpy as np


@dataclass(frozen=True)
class AdaptiveTimeControl:
    dt_min_s: float
    dt_initial_s: float
    dt_max_s: float
    growth_factor: float
    shrink_factor: float
    max_gap_field_change_fraction: float
    grow_below_fraction: float
    potential_atol_V: float
    potential_rtol: float
    gap_field_atol_V_m: float | None = None
    gap_field_rtol: float = 0.0
    enforce_max_gap_field_change: bool = False

    @classmethod
    def from_mapping(cls, block: Mapping[str, object]) -> "AdaptiveTimeControl":
        if not isinstance(block, Mapping):
            raise ValueError("adaptive_time must be a mapping")
        unknown = set(block) - {field.name for field in fields(cls)}
        if unknown:
            raise ValueError(f"unknown adaptive_time controls: {sorted(map(str, unknown))}")
        hard_limit = block.get("enforce_max_gap_field_change", False)
        if not isinstance(hard_limit, bool):
            raise ValueError("enforce_max_gap_field_change must be a boolean")
        out = cls(
            dt_min_s=float(block.get("dt_min_s", 0.002)),
            dt_initial_s=float(block.get("dt_initial_s", 0.002)),
            dt_max_s=float(block.get("dt_max_s", 500.0)),
            growth_factor=float(block.get("growth_factor", 2.0)),
            shrink_factor=float(block.get("shrink_factor", 0.5)),
            max_gap_field_change_fraction=float(
                block.get("max_gap_field_change_fraction", 0.01)
            ),
            grow_below_fraction=float(block.get("grow_below_fraction", 0.001)),
            potential_atol_V=float(block.get("potential_atol_V", 1.0)),
            potential_rtol=float(block.get("potential_rtol", 1e-3)),
            gap_field_atol_V_m=(None if block.get("gap_field_atol_V_m") is None else float(block["gap_field_atol_V_m"])),
            gap_field_rtol=float(block.get("gap_field_rtol", 0.0)),
            enforce_max_gap_field_change=hard_limit,
        )
        if not all(np.isfinite(value) for value in (
            out.dt_min_s, out.dt_initial_s, out.dt_max_s, out.growth_factor,
            out.shrink_factor, out.max_gap_field_change_fraction,
            out.grow_below_fraction,
        )):
            raise ValueError("adaptive time controls must be finite")
        if out.dt_min_s <= 0.0 or out.dt_initial_s <= 0.0 or out.dt_max_s <= 0.0:
            raise ValueError("adaptive timesteps must be positive")
        if out.dt_min_s > out.dt_max_s:
            raise ValueError("dt_min_s must not exceed dt_max_s")
        if out.growth_factor <= 1.0:
            raise ValueError("growth_factor must exceed one")
        if not 0.0 < out.shrink_factor < 1.0:
            raise ValueError("shrink_factor must lie in (0,1)")
        if out.max_gap_field_change_fraction <= 0.0:
            raise ValueError("max_gap_field_change_fraction must be positive")
        if out.grow_below_fraction < 0.0:
            raise ValueError("grow_below_fraction must be non-negative")
        if not np.isfinite(out.potential_atol_V) or out.potential_atol_V <= 0.0:
            raise ValueError("potential_atol_V must be finite and positive")
        if not np.isfinite(out.potential_rtol) or out.potential_rtol < 0.0:
            raise ValueError("potential_rtol must be finite and non-negative")
        if out.gap_field_atol_V_m is not None and (
            not np.isfinite(out.gap_field_atol_V_m) or out.gap_field_atol_V_m <= 0.0
        ):
            raise ValueError("gap_field_atol_V_m must be finite and positive")
        if not np.isfinite(out.gap_field_rtol) or out.gap_field_rtol < 0.0:
            raise ValueError("gap_field_rtol must be finite and non-negative")
        if out.gap_field_atol_V_m is None and out.gap_field_rtol != 0.0:
            raise ValueError("gap_field_rtol requires gap_field_atol_V_m")
        return out
