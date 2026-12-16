from __future__ import annotations

"""Interfaces shared by dimension-specific simulation implementations."""

from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Mapping, Protocol, TYPE_CHECKING

import numpy as np

if TYPE_CHECKING:
    from scipy.sparse import spmatrix
    from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import (
        DepositionResult, LocalGapColumnGeometry,
    )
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
    """Shared spatial data and operations used by EQS evolution and diagnostics.

    Nodal vectors are flat; C (F) and G (S) are the assembled sparse
    operators. Subscripts f and b refer to free and prescribed nodes.
    Coordinates and gap/depth are in metres and fixed_V in V. E0 (V/m)
    is retained for relative field diagnostics and time-step control only;
    it is not an input to the deposition or charge-response calculation.
    The operators, indices and deposition geometry are borrowed scientific
    data: consumers must not mutate them. Only the backend owns construction,
    boundary updates, numerical caches and dimension-specific rasterization.
    The y axis exists only for 3D models.
    """

    cfg: dict
    dimension: str
    N: int
    E0: float
    gap: float
    depth: float
    x: np.ndarray
    z: np.ndarray
    fixed_idx: np.ndarray
    fixed_V: np.ndarray
    free_idx: np.ndarray
    fixed_terminal_ids: tuple[str | None, ...]
    C: spmatrix
    Cff: spmatrix
    Cfb: spmatrix
    G: spmatrix
    Gff: spmatrix
    Gfb: spmatrix

    @property
    def flux_Hz_cm2(self) -> float:
        """Applied reference incident flux, in events/(s cm²)."""
        ...

    @property
    def nominal_flux_Hz_cm2(self) -> float:
        """Nominal reference incident flux, before operation scaling."""
        ...

    @property
    def nominal_fixed_V(self) -> np.ndarray:
        """Detached nominal prescribed voltages (V), ordered by fixed_idx."""
        ...

    @property
    def deposition_geometry(self) -> LocalGapColumnGeometry: ...

    def construction_diagnostics(self) -> dict[str, float]: ...

    def initial_state(self) -> Any: ...
    def initial_state_report(self) -> BoundaryStateReport: ...
    def initial_split_state(self, *, min_conductance_S: float | None = None) -> Any: ...
    def initial_split_state_report(self, *, min_conductance_S: float | None = None) -> BoundaryStateReport: ...
    def apply_operations(self, *, hv_scale: float, flux_scale: float, potential_V=None) -> Any: ...
    def apply_operations_report(self, *, hv_scale: float, flux_scale: float, potential_V=None) -> BoundaryStateReport: ...
    def implicit_step(self, potential_V: Any, dt: float, tol=None, max_iter=None) -> Any: ...
    def implicit_step_report(self, potential_V: Any, dt: float, tol=None, max_iter=None) -> ImplicitStepReport: ...
    def gap_effective_fields(self, potential_V: np.ndarray) -> np.ndarray: ...
    def deposition_current_A(self, potential_V: np.ndarray) -> np.ndarray:
        """Signed nodal deposition currents (A), for ordinary nodal voltages."""
        ...

    def deposition_result(self, potential_V: np.ndarray, *, structural_polarity=None) -> DepositionResult: ...
    def deposition_from_gap_fields(self, fields: np.ndarray, *, structural_polarity=None) -> DepositionResult: ...
    def deposition_connectivity_kernels(self, potential_V: np.ndarray) -> tuple: ...
    def full_from_free(self, free_potential_V: np.ndarray) -> np.ndarray: ...
    def deposition_residual_jacobian(self, deposition: DepositionResult) -> spmatrix:
        """Return -dI_dep,f/dV_f (S) in free_idx order.

        Use the evaluated deposition result for the current Newton iterate,
        with the same model geometry and applied flux. Preserve the producer's
        linearization convention at nonsmooth fields; never reconstruct an
        absolute voltage from a split state for this operation.
        """
        ...


class SpatialBackend(Protocol):
    """Dimension-specific construction/configuration contract."""

    dimension: str

    def numerical_policy(self, cfg: dict) -> dict[str, dict]: ...
    def build_model(self, spec: Any) -> EQSSpatialModel: ...
    def build_from_world_setup(self, spec: Any, setup: Any, mesh_nodes=None) -> EQSSpatialModel: ...
    def primitive_spatial_arrays(self, model: EQSSpatialModel) -> dict[str, Any]: ...
    def point_manifest(self, spec: Any) -> dict[str, Any]: ...
    def physical_config_projection(self, cfg: dict) -> dict: ...
