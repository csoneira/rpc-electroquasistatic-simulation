from __future__ import annotations

"""Simulation-side declarations for primitive data retained from a run.

This module intentionally contains no analysis implementation. A proposal definition
chooses which primitive histories/snapshots to retain; analysis code consumes
the persisted result later.
"""

from dataclasses import dataclass
from math import isfinite
from typing import Mapping

import numpy as np


@dataclass(frozen=True)
class RecordingPolicy:
    """Resolved primitive-output policy used by the simulation engine."""

    record_potential_history: bool = False
    record_gap_field_history: bool = False
    record_current_density_history: bool = False
    record_stationary_residual_history: bool = False
    snapshot_times_s: tuple[float, ...] = ()
    record_terminal_reaction_history: bool = False

    def __post_init__(self):
        if any((not np.isfinite(t) or t < 0.0) for t in self.snapshot_times_s):
            raise ValueError("snapshot_times_s must be finite and non-negative")
        if tuple(sorted(set(self.snapshot_times_s))) != self.snapshot_times_s:
            raise ValueError("snapshot_times_s must be unique and sorted")

    @classmethod
    def final_only(cls, *, snapshot_times_s=()) -> "RecordingPolicy":
        return cls(snapshot_times_s=tuple(float(t) for t in snapshot_times_s))

    @classmethod
    def temporal_analysis(cls, *, snapshot_times_s=()) -> "RecordingPolicy":
        return cls(
            record_gap_field_history=True,
            record_current_density_history=True,
            snapshot_times_s=tuple(float(t) for t in snapshot_times_s),
        )

    @classmethod
    def full_state_history(cls, *, snapshot_times_s=()) -> "RecordingPolicy":
        return cls(
            record_potential_history=True,
            record_gap_field_history=True,
            record_current_density_history=True,
            record_stationary_residual_history=True,
            snapshot_times_s=tuple(float(t) for t in snapshot_times_s),
        )


@dataclass(frozen=True)
class SimulationOutputRequest:
    """Primary simulation data requested by a proposal definition."""

    potential_history: bool = False
    snapshot_times_s: tuple[float, ...] = ()
    terminal_reaction_history: bool = False

    def __post_init__(self):
        times = tuple(float(t) for t in self.snapshot_times_s)
        if any((not isfinite(t) or t < 0.0) for t in times):
            raise ValueError("snapshot_times_s must be finite and non-negative")
        if times != tuple(sorted(set(times))):
            raise ValueError("snapshot_times_s must be unique and sorted")

    def __or__(self, other: "SimulationOutputRequest") -> "SimulationOutputRequest":
        if not isinstance(other, SimulationOutputRequest):
            return NotImplemented
        return SimulationOutputRequest(
            potential_history=self.potential_history or other.potential_history,
            terminal_reaction_history=self.terminal_reaction_history or other.terminal_reaction_history,
            snapshot_times_s=tuple(
                sorted(set(self.snapshot_times_s) | set(other.snapshot_times_s))
            ),
        )

    def recording_policy(self) -> RecordingPolicy:
        """Translate the proposal's primitive-output request to the solver policy."""

        return RecordingPolicy(
            record_potential_history=self.potential_history,
            record_terminal_reaction_history=self.terminal_reaction_history,
            snapshot_times_s=tuple(float(t) for t in self.snapshot_times_s),
        )


def outputs_from_definition(raw: Mapping[str, object] | None) -> SimulationOutputRequest:
    """Parse the declarative ``outputs`` block from one proposal definition."""

    if raw is None:
        return SimulationOutputRequest()
    if not isinstance(raw, Mapping):
        raise TypeError("proposal outputs must be a mapping")
    allowed = {"potential_history", "snapshot_times_s", "terminal_reaction_history"}
    unknown = set(raw) - allowed
    if unknown:
        raise ValueError(f"unknown proposal output requests: {sorted(unknown)}")
    if "potential_history" in raw and not isinstance(
        raw["potential_history"], bool
    ):
        raise TypeError("proposal output 'potential_history' must be a boolean")
    if "terminal_reaction_history" in raw and not isinstance(raw["terminal_reaction_history"], bool):
        raise TypeError("proposal output terminal_reaction_history must be a boolean")
    snapshots = raw.get("snapshot_times_s", ())
    if not isinstance(snapshots, (list, tuple)):
        raise TypeError("proposal output 'snapshot_times_s' must be a list")
    return SimulationOutputRequest(
        potential_history=bool(raw.get("potential_history", False)),
        terminal_reaction_history=bool(raw.get("terminal_reaction_history", False)),
        snapshot_times_s=tuple(float(t) for t in snapshots),
    )
