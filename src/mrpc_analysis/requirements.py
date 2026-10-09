from __future__ import annotations

"""Declare simulation outputs required by one or more analyses.

Analysis may specify what primitive information it needs, but it never advances
or reruns the simulation. Requirements are merged before a phase-space region is
launched and converted into one :class:`mrpc_sim.simulation.RecordingPolicy`.
"""

from dataclasses import dataclass
from math import isfinite

from mrpc_sim.simulation import RecordingPolicy


@dataclass(frozen=True)
class OutputRequirements:
    """Primitive histories required by an analysis plan."""

    potential_history: bool = False
    gap_field_history: bool = False
    current_density_history: bool = False
    stationary_residual_history: bool = False
    snapshot_times_s: tuple[float, ...] = ()

    def __post_init__(self):
        times = tuple(float(t) for t in self.snapshot_times_s)
        if any((not isfinite(t) or t < 0.0) for t in times):
            raise ValueError("snapshot_times_s must be finite and non-negative")
        if times != tuple(sorted(set(times))):
            raise ValueError("snapshot_times_s must be unique and sorted")

    def __or__(self, other: "OutputRequirements") -> "OutputRequirements":
        if not isinstance(other, OutputRequirements):
            return NotImplemented
        return OutputRequirements(
            potential_history=self.potential_history or other.potential_history,
            gap_field_history=self.gap_field_history or other.gap_field_history,
            current_density_history=(
                self.current_density_history or other.current_density_history
            ),
            stationary_residual_history=(
                self.stationary_residual_history
                or other.stationary_residual_history
            ),
            snapshot_times_s=tuple(
                sorted(set(self.snapshot_times_s) | set(other.snapshot_times_s))
            ),
        )

    def recording_policy(self) -> RecordingPolicy:
        """Translate pre-launch analysis requirements into core recording policy."""

        return RecordingPolicy(
            record_potential_history=self.potential_history,
            record_gap_field_history=self.gap_field_history,
            record_current_density_history=self.current_density_history,
            record_stationary_residual_history=self.stationary_residual_history,
            snapshot_times_s=self.snapshot_times_s,
        )


FINAL_STATE_ONLY = OutputRequirements()
TEMPORAL_FIELD_HISTORY = OutputRequirements(
    gap_field_history=True,
    current_density_history=True,
)
VOLTAGE_RELAXATION_HISTORY = OutputRequirements(
    potential_history=True,
    stationary_residual_history=True,
)

# Named downstream-analysis requirements used by the campaign launcher. These are
# declarations only: selecting one does not execute any analysis during the
# simulation. New analysis modules can register a new requirement here without
# changing the simulation core.
ANALYSIS_REQUIREMENTS = {
    "final-state": FINAL_STATE_ONLY,
    "temporal-fields": TEMPORAL_FIELD_HISTORY,
    "voltage-relaxation": VOLTAGE_RELAXATION_HISTORY,
}


def merge_requirements(*requirements: OutputRequirements) -> OutputRequirements:
    """Return the union of all primitive outputs needed by selected analyses."""

    merged = FINAL_STATE_ONLY
    for requirement in requirements:
        merged = merged | requirement
    return merged


def requirements_for_analyses(
    analysis_names: tuple[str, ...] | list[str],
    *,
    snapshot_times_s: tuple[float, ...] = (),
) -> OutputRequirements:
    """Resolve named planned analyses into one pre-launch output requirement."""

    requested: list[OutputRequirements] = []
    for name in analysis_names:
        try:
            requested.append(ANALYSIS_REQUIREMENTS[str(name)])
        except KeyError as exc:
            choices = ", ".join(sorted(ANALYSIS_REQUIREMENTS))
            raise ValueError(
                f"unknown analysis requirement {name!r}; available: {choices}"
            ) from exc
    if snapshot_times_s:
        requested.append(OutputRequirements(snapshot_times_s=snapshot_times_s))
    return merge_requirements(*requested)
