from __future__ import annotations

"""Interfaces shared by dimension-specific simulation implementations."""

from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Mapping, Protocol, TYPE_CHECKING

import numpy as np

if TYPE_CHECKING:
    from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitVoltageState


@dataclass(frozen=True)
class ImplicitStepReport:
    """One ordinary implicit advance and its call-local diagnostics."""

    potential_V: np.ndarray
    diagnostics: Mapping[str, object]

    def __post_init__(self):
        object.__setattr__(self, "diagnostics", MappingProxyType(dict(self.diagnostics)))


@dataclass(frozen=True)
class BoundaryStateReport:
    """One initialization or setpoint update and its call-local diagnostics.

    A setpoint-only update has no voltage state. Its diagnostics are not an
    electrostatic initialization certificate.
    """

    state: np.ndarray | SplitVoltageState | None
    diagnostics: Mapping[str, object]

    def __post_init__(self):
        object.__setattr__(self, "diagnostics", MappingProxyType(dict(self.diagnostics)))


class ImplicitStepFailure(RuntimeError):
    """A failed ordinary advance; diagnostics describe recorded work only."""

    def __init__(self, message: str, diagnostics: Mapping[str, object]):
        super().__init__(message)
        self.diagnostics = MappingProxyType(dict(diagnostics))


class SimulationPointSpec(Protocol):
    """Dimension-neutral attributes required by proposal execution."""

    cfg: dict
    point_id: str
    label: str
    layout: str
    spacer_shape: str
    dimension: str


class EQSSpatialModel(Protocol):
    """Spatial operator contract consumed by the shared transient driver.

    The transient integrator treats potentials and source terms as flattened
    degrees of freedom. Coordinates, mesh topology, and field components belong
    to the concrete spatial backend.
    """

    cfg: dict
    N: int
    E0: float
    fixed_idx: Any
    fixed_V: Any
    free_idx: Any
    G: Any
    Gff: Any
    Gfb: Any

    def initial_state(self) -> Any: ...
    def initial_state_report(self) -> BoundaryStateReport: ...
    def initial_split_state(self, *, min_conductance_S: float | None = None) -> Any: ...
    def initial_split_state_report(self, *, min_conductance_S: float | None = None) -> BoundaryStateReport: ...
    def apply_operations(self, *, hv_scale: float, flux_scale: float, potential_V=None) -> Any: ...
    def apply_operations_report(self, *, hv_scale: float, flux_scale: float, potential_V=None) -> BoundaryStateReport: ...
    def implicit_step(self, potential_V: Any, dt: float, tol=None, max_iter=None) -> Any: ...
    def implicit_step_report(self, potential_V: Any, dt: float, tol=None, max_iter=None) -> ImplicitStepReport: ...
    def gap_effective_fields(self, potential_V: Any) -> Any: ...
    def deposition_result(self, potential_V: Any) -> Any: ...
    def full_from_free(self, free_potential_V: Any) -> Any: ...
    def _source_jac(self, potential_V: Any, deposition: Any) -> Any: ...


class SpatialBackend(Protocol):
    """Dimension-specific construction/configuration contract."""

    dimension: str

    def numerical_policy(self, cfg: dict) -> dict[str, dict]: ...
    def build_model(self, spec: Any) -> EQSSpatialModel: ...
    def build_from_world_setup(self, spec: Any, setup: Any, mesh_nodes=None) -> EQSSpatialModel: ...
    def primitive_spatial_arrays(self, model: EQSSpatialModel) -> dict[str, Any]: ...
    def point_manifest(self, spec: Any) -> dict[str, Any]: ...
    def physical_config_projection(self, cfg: dict) -> dict: ...
