from __future__ import annotations

"""Interfaces shared by dimension-specific simulation implementations."""

from typing import Any, Protocol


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
    def initial_split_state(self, *, min_conductance_S: float | None = None) -> Any: ...
    def apply_operations(self, *, hv_scale: float, flux_scale: float, potential_V=None) -> Any: ...
    def implicit_step(self, potential_V: Any, dt: float, tol=None, max_iter=None) -> Any: ...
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
