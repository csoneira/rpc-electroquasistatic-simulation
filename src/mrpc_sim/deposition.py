from __future__ import annotations

"""Step-1 surface-deposition API and discrete K backends.

The contract of Step 1 is

    (t, WORLD geometry, V, irradiation, microscopic/deposition model) -> I_dep

The EQS layer consumes only the assembled nodal current vector. K itself may
contain additional physical receiver surfaces that are not yet represented by
an EQS node (for example dielectric spacer sidewalls). Those rows remain part
of the physical charge accounting but are excluded from nodal RHS assembly.

Implemented local-gap q(E) K generators:

* ``local_gap_column_qE_zero_spread``: historical compatibility backend;
* ``local_gap_column_qE_gaussian_species_spread``: deterministic lateral
  spreading with explicit spacer interception;
* ``local_gap_column_qE_lightweight_monte_carlo``: a very small deterministic
  Monte-Carlo transport surrogate using fixed-seed lateral samples.

The total deposited endpoint charge magnitude still comes from the configured
q(E) closure. The transport backends determine where that charge lands.
"""

from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping

import numpy as np
from scipy.sparse import csc_matrix, coo_matrix, diags

from .charge_closures import (
    configured_charge_closure_id,
    evaluate_charge_closure,
)


ZERO_SPREAD_BACKEND = "local_gap_column_qE_zero_spread"
GAUSSIAN_SPECIES_SPREAD_BACKEND = "local_gap_column_qE_gaussian_species_spread"
LIGHTWEIGHT_MONTE_CARLO_BACKEND = "local_gap_column_qE_lightweight_monte_carlo"


class DepositionError(ValueError):
    """Raised when a Step-1 deposition input is dimensionally inconsistent."""


@dataclass(frozen=True)
class SurfaceDepositionComponent:
    """Named signed contribution to K, such as electron or positive-ion charge."""

    component_id: str
    K_sigma_C_m2_per_event: csc_matrix

    def __post_init__(self) -> None:
        component_id = str(self.component_id).strip()
        if not component_id:
            raise DepositionError("deposition component id must be non-empty")
        matrix = csc_matrix(self.K_sigma_C_m2_per_event, dtype=float)
        matrix.eliminate_zeros()
        if np.any(~np.isfinite(matrix.data)):
            raise DepositionError("deposition component contains non-finite entries")
        object.__setattr__(self, "component_id", component_id)
        object.__setattr__(self, "K_sigma_C_m2_per_event", matrix)


@dataclass(frozen=True)
class SurfaceDepositionKernel:
    """Discrete physical surface-deposition operator K.

    ``K_sigma`` maps source-bin event rates [event/s] to signed receiver-surface
    current density [A/m^2]. Matrix entries therefore have units
    [C/m^2/event].

    ``receiver_surface_ids`` and ``receiver_kinds`` make the physical receiving
    surfaces explicit. Multiple receiver rows may belong to the same physical
    surface.

    ``receiver_nodes`` maps a receiver patch to an EQS node. ``-1`` means that
    the physical receiver exists in K but does not yet have a dedicated EQS
    state/DOF. Spacer-side deposition uses this deliberately: its charge is
    accounted physically rather than being reassigned to a glass node.

    Zero-area slots are legal for inactive source/receiver bins created by
    embedding detector surfaces in a larger WORLD mesh. Such rows/columns must
    contain no K entries.
    """

    K_sigma_C_m2_per_event: csc_matrix
    receiver_nodes: np.ndarray
    receiver_area_m2: np.ndarray
    source_area_m2: np.ndarray
    n_eqs_nodes: int
    source_shape: tuple[int, ...]
    backend_id: str
    components: tuple[SurfaceDepositionComponent, ...] = ()
    receiver_surface_ids: tuple[str, ...] = ()
    receiver_kinds: tuple[str, ...] = ()
    receiver_metadata: tuple[Mapping[str, object], ...] = ()

    def __post_init__(self) -> None:
        matrix = csc_matrix(self.K_sigma_C_m2_per_event, dtype=float)
        matrix.eliminate_zeros()
        if np.any(~np.isfinite(matrix.data)):
            raise DepositionError("K contains non-finite entries")

        receiver_nodes = np.asarray(self.receiver_nodes, dtype=int)
        receiver_area = np.asarray(self.receiver_area_m2, dtype=float)
        source_area = np.asarray(self.source_area_m2, dtype=float)
        n_receivers, n_sources = matrix.shape

        if receiver_nodes.shape != (n_receivers,):
            raise DepositionError("receiver_nodes shape must match K receiver rows")
        if receiver_area.shape != (n_receivers,):
            raise DepositionError("receiver_area_m2 shape must match K receiver rows")
        if source_area.shape != (n_sources,):
            raise DepositionError("source_area_m2 shape must match K source columns")
        if int(np.prod(self.source_shape)) != n_sources:
            raise DepositionError("source_shape is inconsistent with K source columns")
        if self.n_eqs_nodes <= 0:
            raise DepositionError("n_eqs_nodes must be positive")
        if np.any(receiver_nodes < -1) or np.any(receiver_nodes >= self.n_eqs_nodes):
            raise DepositionError(
                "receiver node index must be -1 (unassembled) or lie inside the EQS vector"
            )
        if np.any(~np.isfinite(receiver_area)) or np.any(receiver_area < 0.0):
            raise DepositionError("receiver areas must be finite and non-negative")
        if np.any(~np.isfinite(source_area)) or np.any(source_area < 0.0):
            raise DepositionError("source areas must be finite and non-negative")
        if not np.any(source_area > 0.0):
            raise DepositionError("K must contain at least one positive-area source bin")

        zero_receiver_rows = np.where(receiver_area == 0.0)[0]
        if len(zero_receiver_rows) and matrix[zero_receiver_rows, :].nnz:
            raise DepositionError("zero-area receiver rows must have zero K entries")

        zero_source_cols = np.where(source_area == 0.0)[0]
        if len(zero_source_cols) and matrix[:, zero_source_cols].nnz:
            raise DepositionError("zero-area source columns must have zero K entries")

        components = tuple(self.components)
        component_ids = [component.component_id for component in components]
        if len(set(component_ids)) != len(component_ids):
            raise DepositionError("deposition component ids must be unique")
        if components:
            component_sum = csc_matrix(matrix.shape, dtype=float)
            for component in components:
                if component.K_sigma_C_m2_per_event.shape != matrix.shape:
                    raise DepositionError(
                        f"component {component.component_id!r} shape must match total K"
                    )
                component_sum = component_sum + component.K_sigma_C_m2_per_event
            diff = (component_sum - matrix).tocsc()
            diff.eliminate_zeros()
            if diff.nnz and not np.allclose(
                diff.data, 0.0, rtol=1e-12, atol=1e-30
            ):
                raise DepositionError("named deposition components must sum exactly to K")

        surface_ids = tuple(str(v).strip() for v in self.receiver_surface_ids)
        kinds = tuple(str(v).strip() for v in self.receiver_kinds)
        metadata = tuple(dict(v) for v in self.receiver_metadata)

        if not surface_ids:
            surface_ids = tuple(f"receiver_surface_{i}" for i in range(n_receivers))
        if not kinds:
            kinds = tuple("unspecified" for _ in range(n_receivers))
        if not metadata:
            metadata = tuple({} for _ in range(n_receivers))
        if len(surface_ids) != n_receivers:
            raise DepositionError("receiver_surface_ids must have one entry per K row")
        if len(kinds) != n_receivers:
            raise DepositionError("receiver_kinds must have one entry per K row")
        if len(metadata) != n_receivers:
            raise DepositionError("receiver_metadata must have one entry per K row")
        if any(not v for v in surface_ids):
            raise DepositionError("receiver surface ids must be non-empty")
        if any(not v for v in kinds):
            raise DepositionError("receiver kinds must be non-empty")

        object.__setattr__(self, "K_sigma_C_m2_per_event", matrix)
        object.__setattr__(self, "receiver_nodes", receiver_nodes)
        object.__setattr__(self, "receiver_area_m2", receiver_area)
        object.__setattr__(self, "source_area_m2", source_area)
        object.__setattr__(self, "components", components)
        object.__setattr__(self, "backend_id", str(self.backend_id))
        object.__setattr__(self, "receiver_surface_ids", surface_ids)
        object.__setattr__(self, "receiver_kinds", kinds)
        object.__setattr__(
            self,
            "receiver_metadata",
            tuple(MappingProxyType(v) for v in metadata),
        )

    @property
    def component_ids(self) -> tuple[str, ...]:
        return tuple(component.component_id for component in self.components)

    @property
    def surface_ids(self) -> tuple[str, ...]:
        return tuple(dict.fromkeys(self.receiver_surface_ids))

    @property
    def assembled_receiver_mask(self) -> np.ndarray:
        return self.receiver_nodes >= 0

    @property
    def unassembled_receiver_mask(self) -> np.ndarray:
        return self.receiver_nodes < 0

    def component_matrix(self, component_id: str) -> csc_matrix:
        for component in self.components:
            if component.component_id == component_id:
                return component.K_sigma_C_m2_per_event
        raise KeyError(component_id)

    def surface_receiver_rows(self, surface_id: str) -> np.ndarray:
        return np.asarray(
            [i for i, sid in enumerate(self.receiver_surface_ids) if sid == surface_id],
            dtype=int,
        )

    def _validated_event_rate_Hz(self, source_flux_Hz_m2) -> np.ndarray:
        flux = np.asarray(source_flux_Hz_m2, dtype=float)
        if flux.shape != self.source_shape:
            raise DepositionError(
                f"source flux shape {flux.shape} does not match {self.source_shape}"
            )
        if np.any(~np.isfinite(flux)) or np.any(flux < 0.0):
            raise DepositionError("source flux must be finite and non-negative")
        return flux.reshape(-1) * self.source_area_m2

    def _integrate_matrix(
        self,
        matrix: csc_matrix,
        event_rate_Hz: np.ndarray,
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        receiver_j_A_m2 = np.asarray(matrix @ event_rate_Hz).reshape(-1)
        receiver_current_A = receiver_j_A_m2 * self.receiver_area_m2
        current_A = np.zeros(self.n_eqs_nodes, dtype=float)
        mask = self.assembled_receiver_mask
        if np.any(mask):
            np.add.at(
                current_A,
                self.receiver_nodes[mask],
                receiver_current_A[mask],
            )
        return current_A, receiver_j_A_m2, receiver_current_A

    def integrate_flux_Hz_m2(
        self,
        source_flux_Hz_m2,
    ) -> tuple[np.ndarray, np.ndarray]:
        """Return assembled nodal I_dep [A] and receiver j [A/m^2]."""

        event_rate_Hz = self._validated_event_rate_Hz(source_flux_Hz_m2)
        current_A, receiver_j, _ = self._integrate_matrix(
            self.K_sigma_C_m2_per_event,
            event_rate_Hz,
        )
        return current_A, receiver_j

    def integrate_flux_accounting_Hz_m2(
        self,
        source_flux_Hz_m2,
    ) -> Mapping[str, np.ndarray | float]:
        """Return nodal and physical-receiver current accounting."""

        event_rate_Hz = self._validated_event_rate_Hz(source_flux_Hz_m2)
        current_A, receiver_j, receiver_current = self._integrate_matrix(
            self.K_sigma_C_m2_per_event,
            event_rate_Hz,
        )
        return MappingProxyType(
            {
                "nodal_current_A": current_A,
                "receiver_current_density_A_m2": receiver_j,
                "receiver_current_A": receiver_current,
                "assembled_receiver_current_A": float(
                    np.sum(receiver_current[self.assembled_receiver_mask])
                ),
                "unassembled_receiver_current_A": float(
                    np.sum(receiver_current[self.unassembled_receiver_mask])
                ),
                "net_physical_receiver_current_A": float(np.sum(receiver_current)),
            }
        )

    def integrate_component_flux_Hz_m2(
        self,
        source_flux_Hz_m2,
    ) -> Mapping[str, tuple[np.ndarray, np.ndarray]]:
        """Return named component nodal currents and receiver current densities."""

        event_rate_Hz = self._validated_event_rate_Hz(source_flux_Hz_m2)
        out = {}
        for component in self.components:
            current, receiver_j, _ = self._integrate_matrix(
                component.K_sigma_C_m2_per_event,
                event_rate_Hz,
            )
            out[component.component_id] = (current, receiver_j)
        return MappingProxyType(out)

    def nodal_current_operator_A_per_source(
        self,
        source_flux_Hz_m2,
    ) -> csc_matrix:
        """Return source-wise assembled nodal current contributions."""

        event_rate_Hz = self._validated_event_rate_Hz(source_flux_Hz_m2)
        n_receivers = self.K_sigma_C_m2_per_event.shape[0]
        mask = self.assembled_receiver_mask
        if not np.any(mask):
            return csc_matrix((self.n_eqs_nodes, len(event_rate_Hz)), dtype=float)
        rows = self.receiver_nodes[mask]
        cols = np.flatnonzero(mask)
        vals = self.receiver_area_m2[mask]
        receiver_to_node = coo_matrix(
            (vals, (rows, cols)),
            shape=(self.n_eqs_nodes, n_receivers),
        ).tocsc()
        return (
            receiver_to_node
            @ self.K_sigma_C_m2_per_event
            @ diags(event_rate_Hz, format="csc")
        ).tocsc()

    def column_charge_balance_C(self) -> np.ndarray:
        """Return net signed physical deposited charge per event for every K column."""

        weighted = self.K_sigma_C_m2_per_event.multiply(
            self.receiver_area_m2[:, None]
        )
        return np.asarray(weighted.sum(axis=0)).reshape(-1)

    def assembled_column_charge_C(self) -> np.ndarray:
        """Return signed event charge assembled onto EQS-backed receivers."""

        mask = self.assembled_receiver_mask
        weighted = self.K_sigma_C_m2_per_event[mask, :].multiply(
            self.receiver_area_m2[mask, None]
        )
        return np.asarray(weighted.sum(axis=0)).reshape(-1)

    def unassembled_column_charge_C(self) -> np.ndarray:
        """Return signed event charge landing on physical receivers without EQS DOFs."""

        mask = self.unassembled_receiver_mask
        weighted = self.K_sigma_C_m2_per_event[mask, :].multiply(
            self.receiver_area_m2[mask, None]
        )
        return np.asarray(weighted.sum(axis=0)).reshape(-1)

    def component_column_charge_C(self, component_id: str) -> np.ndarray:
        """Return integrated event charge of one named K component by source."""

        matrix = self.component_matrix(component_id)
        weighted = matrix.multiply(self.receiver_area_m2[:, None])
        return np.asarray(weighted.sum(axis=0)).reshape(-1)

    def surface_column_charge_C(
        self,
        surface_id: str,
        component_id: str | None = None,
    ) -> np.ndarray:
        """Return event charge deposited on one physical receiver surface."""

        rows = self.surface_receiver_rows(surface_id)
        n_sources = self.K_sigma_C_m2_per_event.shape[1]
        if rows.size == 0:
            return np.zeros(n_sources, dtype=float)
        matrix = (
            self.K_sigma_C_m2_per_event
            if component_id is None
            else self.component_matrix(component_id)
        )
        weighted = matrix[rows, :].multiply(self.receiver_area_m2[rows, None])
        return np.asarray(weighted.sum(axis=0)).reshape(-1)


@dataclass(frozen=True)
class LocalGapColumnGeometry:
    """Geometry used by the local-gap q(E) K generators.

    ``x_m`` is optional for the zero-spread compatibility backend and mandatory
    for finite lateral spreading.

    ``spacer_side_area_m2`` is the physical gas-facing area of one spacer side
    represented by a contiguous blocked segment. It is required by finite
    spreading whenever such a segment can intercept charge. For a rectangular
    spacer extruded through unit depth this is ``gap * depth``; for a circular
    fishing line it can be chosen as the corresponding half-cylinder area.
    """

    lower_nodes: np.ndarray
    upper_nodes: np.ndarray
    dual_width_x_m: np.ndarray
    depth_m: float
    blocked_columns: np.ndarray
    n_eqs_nodes: int
    x_m: np.ndarray | None = None
    spacer_side_area_m2: float | None = None
    surface_id_prefix: str = "rpc_detector_0"

    def __post_init__(self) -> None:
        lower = np.asarray(self.lower_nodes, dtype=int)
        upper = np.asarray(self.upper_nodes, dtype=int)
        widths = np.asarray(self.dual_width_x_m, dtype=float)
        blocked = np.asarray(self.blocked_columns, dtype=bool)
        if lower.ndim != 2 or upper.shape != lower.shape:
            raise DepositionError("lower_nodes and upper_nodes must share (gap, x) shape")
        if widths.shape != (lower.shape[1],):
            raise DepositionError("dual_width_x_m must have one value per x column")
        if blocked.shape != lower.shape:
            raise DepositionError("blocked_columns must share the (gap, x) shape")
        if not np.isfinite(self.depth_m) or self.depth_m <= 0.0:
            raise DepositionError("depth_m must be finite and positive")
        if np.any(~np.isfinite(widths)) or np.any(widths < 0.0):
            raise DepositionError("dual x widths must be finite and non-negative")
        if not np.any(widths > 0.0):
            raise DepositionError("at least one local-column width must be positive")
        zero_width = widths == 0.0
        if np.any(zero_width) and np.any(~blocked[:, zero_width]):
            raise DepositionError(
                "zero-width local columns are legal only when blocked in every gap"
            )
        if np.any(lower < 0) or np.any(upper < 0):
            raise DepositionError("surface node indices must be non-negative")
        if np.any(lower >= self.n_eqs_nodes) or np.any(upper >= self.n_eqs_nodes):
            raise DepositionError("surface node indices lie outside the EQS vector")

        x = self.x_m
        if x is not None:
            x = np.asarray(x, dtype=float)
            if x.shape != (lower.shape[1],):
                raise DepositionError("x_m must have one coordinate per x column")
            if np.any(~np.isfinite(x)) or np.any(np.diff(x) <= 0.0):
                raise DepositionError("x_m must be finite and strictly increasing")

        spacer_area = self.spacer_side_area_m2
        if spacer_area is not None:
            spacer_area = float(spacer_area)
            if not np.isfinite(spacer_area) or spacer_area <= 0.0:
                raise DepositionError("spacer_side_area_m2 must be finite and positive")

        prefix = str(self.surface_id_prefix).strip()
        if not prefix:
            raise DepositionError("surface_id_prefix must be non-empty")

        object.__setattr__(self, "lower_nodes", lower)
        object.__setattr__(self, "upper_nodes", upper)
        object.__setattr__(self, "dual_width_x_m", widths)
        object.__setattr__(self, "blocked_columns", blocked)
        object.__setattr__(self, "x_m", x)
        object.__setattr__(self, "spacer_side_area_m2", spacer_area)
        object.__setattr__(self, "surface_id_prefix", prefix)

    @property
    def source_shape(self) -> tuple[int, int]:
        return self.lower_nodes.shape

    @property
    def patch_area_m2(self) -> np.ndarray:
        return np.broadcast_to(
            self.dual_width_x_m[None, :] * float(self.depth_m),
            self.source_shape,
        ).copy()

    @property
    def spacer_columns(self) -> np.ndarray:
        # Outside-detector WORLD columns have zero deposition area. Positive-area
        # blocked columns are therefore the local-gap spacer footprint.
        return self.blocked_columns & (self.patch_area_m2 > 0.0)


@dataclass(frozen=True)
class DepositionResult:
    """Complete Step-1 result used by the current EQS coupling."""

    current_A: np.ndarray
    gap_current_density_A_cm2: np.ndarray
    charge_C_per_event: np.ndarray
    dcharge_dratio_C: np.ndarray
    dcurrent_density_dratio_A_cm2: np.ndarray
    dcurrent_dratio_A_per_source: csc_matrix
    field_sign: np.ndarray
    kernel: SurfaceDepositionKernel
    closure_id: str
    receiver_current_A: np.ndarray

    @property
    def net_deposition_current_A(self) -> float:
        """Legacy net current assembled onto EQS-backed receivers."""
        return float(np.sum(self.current_A))

    @property
    def net_physical_deposition_current_A(self) -> float:
        """Net current over all physical K receivers, including spacer surfaces."""
        return float(np.sum(self.receiver_current_A))

    @property
    def unassembled_receiver_current_A(self) -> float:
        mask = self.kernel.unassembled_receiver_mask
        return float(np.sum(self.receiver_current_A[mask]))


def configured_deposition_backend(cfg: dict) -> str:
    block = cfg.get("deposition", {}) or {}
    return str(block.get("backend", ZERO_SPREAD_BACKEND))


def _append_sparse_entry(
    rows: list[int],
    cols: list[int],
    vals: list[float],
    row: int,
    col: int,
    value: float,
) -> None:
    if value == 0.0:
        return
    rows.append(int(row))
    cols.append(int(col))
    vals.append(float(value))


def _build_sparse(
    rows: list[int],
    cols: list[int],
    vals: list[float],
    shape: tuple[int, int],
) -> csc_matrix:
    matrix = coo_matrix((vals, (rows, cols)), shape=shape, dtype=float).tocsc()
    matrix.eliminate_zeros()
    return matrix


def _spacer_runs(mask: np.ndarray) -> list[tuple[int, int]]:
    idx = np.flatnonzero(mask)
    if idx.size == 0:
        return []
    runs: list[tuple[int, int]] = []
    start = prev = int(idx[0])
    for raw in idx[1:]:
        value = int(raw)
        if value != prev + 1:
            runs.append((start, prev))
            start = value
        prev = value
    runs.append((start, prev))
    return runs


def _base_plate_receiver_layout(
    geometry: LocalGapColumnGeometry,
) -> tuple[np.ndarray, list[int], list[float], list[str], list[str], list[dict]]:
    area = geometry.patch_area_m2.reshape(-1)
    nx = geometry.source_shape[1]
    nodes: list[int] = []
    areas: list[float] = []
    surface_ids: list[str] = []
    kinds: list[str] = []
    metadata: list[dict] = []

    for side, node_matrix in (
        ("lower", geometry.lower_nodes),
        ("upper", geometry.upper_nodes),
    ):
        for g in range(geometry.source_shape[0]):
            surface_id = f"{geometry.surface_id_prefix}:gap{g}:{side}_resistive_surface"
            for i in range(nx):
                source = g * nx + i
                nodes.append(int(node_matrix[g, i]))
                areas.append(float(area[source]))
                surface_ids.append(surface_id)
                kinds.append("resistive_plate_gas_face")
                metadata.append(
                    {
                        "gap_index": g,
                        "x_index": i,
                        "side": side,
                        "assembled_to_eqs": True,
                    }
                )
    return area, nodes, areas, surface_ids, kinds, metadata


def _extended_receiver_layout(
    geometry: LocalGapColumnGeometry,
    *,
    include_spacer_surfaces: bool,
) -> tuple[
    np.ndarray,
    np.ndarray,
    np.ndarray,
    tuple[str, ...],
    tuple[str, ...],
    tuple[Mapping[str, object], ...],
    dict[tuple[int, int, str], int],
]:
    area, nodes, areas, surface_ids, kinds, metadata = _base_plate_receiver_layout(
        geometry
    )
    spacer_rows: dict[tuple[int, int, str], int] = {}

    if include_spacer_surfaces:
        if np.any(geometry.spacer_columns) and geometry.spacer_side_area_m2 is None:
            raise DepositionError(
                "finite spreading near a spacer requires spacer_side_area_m2 so "
                "intercepted charge can be assigned to a physical receiver surface"
            )
        for g in range(geometry.source_shape[0]):
            for segment, (lo, hi) in enumerate(_spacer_runs(geometry.spacer_columns[g])):
                for side in ("left", "right"):
                    row = len(nodes)
                    spacer_rows[(g, segment, side)] = row
                    nodes.append(-1)
                    areas.append(float(geometry.spacer_side_area_m2))
                    surface_ids.append(
                        f"{geometry.surface_id_prefix}:gap{g}:spacer{segment}:{side}_side"
                    )
                    kinds.append("spacer_gas_face")
                    metadata.append(
                        {
                            "gap_index": g,
                            "segment_index": segment,
                            "side": side,
                            "x_index_lo": lo,
                            "x_index_hi": hi,
                            "assembled_to_eqs": False,
                        }
                    )

    return (
        area,
        np.asarray(nodes, dtype=int),
        np.asarray(areas, dtype=float),
        tuple(surface_ids),
        tuple(kinds),
        tuple(metadata),
        spacer_rows,
    )


def _plate_row(
    geometry: LocalGapColumnGeometry,
    *,
    gap_index: int,
    x_index: int,
    side: str,
) -> int:
    n_sources = int(np.prod(geometry.source_shape))
    nx = geometry.source_shape[1]
    base = gap_index * nx + x_index
    return base if side == "lower" else n_sources + base


def _first_spacer_intersection(
    geometry: LocalGapColumnGeometry,
    *,
    gap_index: int,
    source_i: int,
    target_i: int,
) -> tuple[int, str] | None:
    if source_i == target_i:
        return None
    runs = _spacer_runs(geometry.spacer_columns[gap_index])
    if not runs:
        return None
    if target_i > source_i:
        for segment, (lo, hi) in enumerate(runs):
            if hi < source_i:
                continue
            if lo <= target_i and hi >= source_i + 1:
                return segment, "left"
    else:
        for segment in range(len(runs) - 1, -1, -1):
            lo, hi = runs[segment]
            if lo > source_i:
                continue
            if hi >= target_i and lo <= source_i - 1:
                return segment, "right"
    return None


def _gaussian_destination_weights(
    geometry: LocalGapColumnGeometry,
    *,
    gap_index: int,
    source_i: int,
    sigma_m: float,
    truncate_sigma: float,
    respect_blocked_segments: bool,
    spacer_rows: Mapping[tuple[int, int, str], int],
    endpoint_side: str,
) -> dict[int, float]:
    """Return normalized endpoint charge fractions by physical receiver row."""

    area_x = geometry.patch_area_m2[gap_index]
    detector = area_x > 0.0
    if not detector[source_i] or geometry.blocked_columns[gap_index, source_i]:
        return {}
    if sigma_m == 0.0:
        return {
            _plate_row(
                geometry,
                gap_index=gap_index,
                x_index=source_i,
                side=endpoint_side,
            ): 1.0
        }
    if geometry.x_m is None:
        raise DepositionError(
            "finite species spreading requires LocalGapColumnGeometry.x_m"
        )

    candidates = np.flatnonzero(detector)
    dx = geometry.x_m[candidates] - geometry.x_m[source_i]
    keep = np.abs(dx) <= truncate_sigma * sigma_m + 1e-15
    candidates = candidates[keep]
    dx = dx[keep]
    if candidates.size == 0:
        candidates = np.asarray([source_i], dtype=int)
        dx = np.asarray([0.0], dtype=float)

    raw = np.exp(-0.5 * (dx / sigma_m) ** 2)
    projected_mass = raw * area_x[candidates]
    norm = float(np.sum(projected_mass))
    if not np.isfinite(norm) or norm <= 0.0:
        raise DepositionError("species-spread normalization is non-positive")

    out: dict[int, float] = {}
    runs = _spacer_runs(geometry.spacer_columns[gap_index])
    for target_i, mass in zip(candidates, projected_mass / norm):
        target_i = int(target_i)
        destination: int | None = None

        if geometry.spacer_columns[gap_index, target_i]:
            for segment, (lo, hi) in enumerate(runs):
                if lo <= target_i <= hi:
                    side = "left" if source_i < lo else "right"
                    destination = spacer_rows[(gap_index, segment, side)]
                    break
        elif respect_blocked_segments:
            hit = _first_spacer_intersection(
                geometry,
                gap_index=gap_index,
                source_i=source_i,
                target_i=target_i,
            )
            if hit is not None:
                segment, side = hit
                destination = spacer_rows[(gap_index, segment, side)]

        if destination is None:
            destination = _plate_row(
                geometry,
                gap_index=gap_index,
                x_index=target_i,
                side=endpoint_side,
            )
        out[destination] = out.get(destination, 0.0) + float(mass)

    total = float(sum(out.values()))
    if not np.isclose(total, 1.0, rtol=1e-12, atol=1e-15):
        raise DepositionError("Gaussian transport fractions do not sum to unity")
    return out


def _truncated_normal_samples(
    rng: np.random.Generator,
    *,
    sigma_m: float,
    truncate_sigma: float,
    n: int,
) -> np.ndarray:
    if sigma_m == 0.0:
        return np.zeros(n, dtype=float)
    limit = truncate_sigma * sigma_m
    out = np.empty(n, dtype=float)
    filled = 0
    while filled < n:
        draw = rng.normal(0.0, sigma_m, size=max(8, 2 * (n - filled)))
        draw = draw[np.abs(draw) <= limit]
        take = min(len(draw), n - filled)
        if take:
            out[filled : filled + take] = draw[:take]
            filled += take
    return out


def _nearest_detector_index(
    geometry: LocalGapColumnGeometry,
    *,
    target_x_m: float,
) -> int:
    detector = geometry.patch_area_m2[0] > 0.0
    candidates = np.flatnonzero(detector)
    return int(candidates[np.argmin(np.abs(geometry.x_m[candidates] - target_x_m))])


def _mc_destination_weights(
    geometry: LocalGapColumnGeometry,
    *,
    gap_index: int,
    source_i: int,
    sigma_m: float,
    truncate_sigma: float,
    respect_blocked_segments: bool,
    spacer_rows: Mapping[tuple[int, int, str], int],
    endpoint_side: str,
    samples: int,
    seed: int,
    species_code: int,
) -> dict[int, float]:
    """Return fixed-seed Monte-Carlo endpoint fractions by receiver row."""

    if samples <= 0:
        raise DepositionError("Monte-Carlo samples must be positive")
    area_x = geometry.patch_area_m2[gap_index]
    if area_x[source_i] <= 0.0 or geometry.blocked_columns[gap_index, source_i]:
        return {}
    if sigma_m == 0.0:
        return {
            _plate_row(
                geometry,
                gap_index=gap_index,
                x_index=source_i,
                side=endpoint_side,
            ): 1.0
        }
    if geometry.x_m is None:
        raise DepositionError(
            "finite Monte-Carlo spreading requires LocalGapColumnGeometry.x_m"
        )

    rng = np.random.default_rng(
        np.random.SeedSequence([int(seed), int(gap_index), int(source_i), int(species_code)])
    )
    accepted: list[float] = []
    x_min = float(np.min(geometry.x_m[area_x > 0.0]))
    x_max = float(np.max(geometry.x_m[area_x > 0.0]))
    # Edge treatment intentionally matches the deterministic backend's current
    # conditioned-domain convention: samples outside the modeled detector span
    # are resampled. Spacer interception is never renormalized away.
    while len(accepted) < samples:
        draw = _truncated_normal_samples(
            rng,
            sigma_m=sigma_m,
            truncate_sigma=truncate_sigma,
            n=max(8, samples - len(accepted)),
        )
        target = geometry.x_m[source_i] + draw
        keep = target[(target >= x_min) & (target <= x_max)]
        accepted.extend(float(v) for v in keep[: samples - len(accepted)])

    counts: dict[int, int] = {}
    runs = _spacer_runs(geometry.spacer_columns[gap_index])
    for target_x in accepted:
        target_i = _nearest_detector_index(geometry, target_x_m=target_x)
        destination: int | None = None

        if geometry.spacer_columns[gap_index, target_i]:
            for segment, (lo, hi) in enumerate(runs):
                if lo <= target_i <= hi:
                    side = "left" if source_i < lo else "right"
                    destination = spacer_rows[(gap_index, segment, side)]
                    break
        elif respect_blocked_segments:
            hit = _first_spacer_intersection(
                geometry,
                gap_index=gap_index,
                source_i=source_i,
                target_i=target_i,
            )
            if hit is not None:
                segment, side = hit
                destination = spacer_rows[(gap_index, segment, side)]

        if destination is None:
            destination = _plate_row(
                geometry,
                gap_index=gap_index,
                x_index=target_i,
                side=endpoint_side,
            )
        counts[destination] = counts.get(destination, 0) + 1

    return {row: count / float(samples) for row, count in counts.items()}


def _species_spread_settings(cfg: dict) -> tuple[float, float, float, bool]:
    block = cfg.get("deposition", {}) or {}
    spread = block.get("gaussian_species_spread", {}) or {}

    electron_sigma_m = float(spread.get("electron_sigma_mm", 0.20)) * 1e-3
    ion_sigma_m = float(spread.get("ion_sigma_mm", 0.05)) * 1e-3
    truncate_sigma = float(spread.get("truncate_sigma", 4.0))
    respect_blocked_segments = bool(spread.get("respect_blocked_segments", True))

    if (
        not np.isfinite(electron_sigma_m)
        or not np.isfinite(ion_sigma_m)
        or electron_sigma_m < 0.0
        or ion_sigma_m < 0.0
    ):
        raise DepositionError("electron/ion spread sigmas must be finite and non-negative")
    if not np.isfinite(truncate_sigma) or truncate_sigma <= 0.0:
        raise DepositionError("deposition spread truncate_sigma must be finite and positive")
    return (
        electron_sigma_m,
        ion_sigma_m,
        truncate_sigma,
        respect_blocked_segments,
    )


def _light_mc_settings(cfg: dict) -> tuple[float, float, float, bool, int, int]:
    dep = cfg.get("deposition", {}) or {}
    block = dep.get("lightweight_monte_carlo", {}) or {}
    gaussian = dep.get("gaussian_species_spread", {}) or {}

    electron_sigma_m = float(
        block.get("electron_sigma_mm", gaussian.get("electron_sigma_mm", 0.20))
    ) * 1e-3
    ion_sigma_m = float(
        block.get("ion_sigma_mm", gaussian.get("ion_sigma_mm", 0.05))
    ) * 1e-3
    truncate_sigma = float(
        block.get("truncate_sigma", gaussian.get("truncate_sigma", 4.0))
    )
    respect = bool(
        block.get(
            "respect_blocked_segments",
            gaussian.get("respect_blocked_segments", True),
        )
    )
    samples = int(block.get("samples_per_species", 256))
    seed = int(block.get("seed", 1729))

    if electron_sigma_m < 0.0 or ion_sigma_m < 0.0:
        raise DepositionError("Monte-Carlo species sigmas must be non-negative")
    if not np.isfinite(electron_sigma_m) or not np.isfinite(ion_sigma_m):
        raise DepositionError("Monte-Carlo species sigmas must be finite")
    if not np.isfinite(truncate_sigma) or truncate_sigma <= 0.0:
        raise DepositionError("Monte-Carlo truncate_sigma must be finite and positive")
    if samples <= 0:
        raise DepositionError("samples_per_species must be positive")
    if seed < 0:
        raise DepositionError("Monte-Carlo seed must be non-negative")
    return (
        electron_sigma_m,
        ion_sigma_m,
        truncate_sigma,
        respect,
        samples,
        seed,
    )


def _local_gap_species_kernel(
    *,
    geometry: LocalGapColumnGeometry,
    field_sign: np.ndarray,
    amplitude_C_per_event: np.ndarray,
    backend_id: str,
    electron_sigma_m: float,
    ion_sigma_m: float,
    truncate_sigma: float,
    respect_blocked_segments: bool,
    include_components: bool,
    transport: str,
    mc_samples: int = 256,
    mc_seed: int = 1729,
) -> SurfaceDepositionKernel:
    """Build a local-gap K with explicit physical surface receivers."""

    sign = np.asarray(field_sign, dtype=float)
    amplitude = np.asarray(amplitude_C_per_event, dtype=float)
    if sign.shape != geometry.source_shape or amplitude.shape != geometry.source_shape:
        raise DepositionError("field sign and event amplitude must share source shape")
    if np.any(~np.isfinite(sign)) or np.any(~np.isfinite(amplitude)):
        raise DepositionError("field sign and event amplitude must be finite")
    if np.any(~np.isin(sign, (-1.0, 0.0, 1.0))):
        raise DepositionError("field sign entries must be -1, 0, or +1")
    if include_components and np.any(amplitude < 0.0):
        raise DepositionError("physical deposition component amplitudes must be non-negative")

    finite_transport = (
        electron_sigma_m > 0.0 or ion_sigma_m > 0.0 or transport == "monte_carlo"
    )
    include_spacers = finite_transport and np.any(geometry.spacer_columns)
    (
        source_area,
        receiver_nodes,
        receiver_area,
        surface_ids,
        receiver_kinds,
        receiver_metadata,
        spacer_rows,
    ) = _extended_receiver_layout(
        geometry,
        include_spacer_surfaces=include_spacers,
    )

    n_sources = int(np.prod(geometry.source_shape))
    nx = geometry.source_shape[1]
    n_receivers = len(receiver_nodes)

    total_rows: list[int] = []
    total_cols: list[int] = []
    total_vals: list[float] = []
    ion_rows: list[int] = []
    ion_cols: list[int] = []
    ion_vals: list[float] = []
    electron_rows: list[int] = []
    electron_cols: list[int] = []
    electron_vals: list[float] = []

    def destinations(
        *,
        g: int,
        i: int,
        sigma: float,
        endpoint_side: str,
        species_code: int,
    ) -> dict[int, float]:
        if transport == "zero":
            return {
                _plate_row(
                    geometry,
                    gap_index=g,
                    x_index=i,
                    side=endpoint_side,
                ): 1.0
            }
        if transport == "gaussian":
            return _gaussian_destination_weights(
                geometry,
                gap_index=g,
                source_i=i,
                sigma_m=sigma,
                truncate_sigma=truncate_sigma,
                respect_blocked_segments=respect_blocked_segments,
                spacer_rows=spacer_rows,
                endpoint_side=endpoint_side,
            )
        if transport == "monte_carlo":
            return _mc_destination_weights(
                geometry,
                gap_index=g,
                source_i=i,
                sigma_m=sigma,
                truncate_sigma=truncate_sigma,
                respect_blocked_segments=respect_blocked_segments,
                spacer_rows=spacer_rows,
                endpoint_side=endpoint_side,
                samples=mc_samples,
                seed=mc_seed,
                species_code=species_code,
            )
        raise DepositionError(f"unsupported transport mode {transport!r}")

    for g in range(geometry.source_shape[0]):
        for i in range(nx):
            source = g * nx + i
            value = float(amplitude[g, i])
            source_sign = int(sign[g, i])
            if value == 0.0 or source_sign == 0:
                continue
            if source_area[source] == 0.0 or geometry.blocked_columns[g, i]:
                raise DepositionError(
                    "inactive/zero-area source bins must have zero event amplitude"
                )

            ion_side = "lower" if source_sign > 0 else "upper"
            electron_side = "upper" if source_sign > 0 else "lower"
            ion_dest = destinations(
                g=g,
                i=i,
                sigma=ion_sigma_m,
                endpoint_side=ion_side,
                species_code=1,
            )
            electron_dest = destinations(
                g=g,
                i=i,
                sigma=electron_sigma_m,
                endpoint_side=electron_side,
                species_code=2,
            )

            for row, fraction in ion_dest.items():
                entry = value * float(fraction) / receiver_area[row]
                _append_sparse_entry(total_rows, total_cols, total_vals, row, source, entry)
                if include_components:
                    _append_sparse_entry(ion_rows, ion_cols, ion_vals, row, source, entry)

            for row, fraction in electron_dest.items():
                entry = -value * float(fraction) / receiver_area[row]
                _append_sparse_entry(total_rows, total_cols, total_vals, row, source, entry)
                if include_components:
                    _append_sparse_entry(
                        electron_rows,
                        electron_cols,
                        electron_vals,
                        row,
                        source,
                        entry,
                    )

    shape = (n_receivers, n_sources)
    total = _build_sparse(total_rows, total_cols, total_vals, shape)
    components: tuple[SurfaceDepositionComponent, ...] = ()
    if include_components:
        components = (
            SurfaceDepositionComponent(
                "positive_ion",
                _build_sparse(ion_rows, ion_cols, ion_vals, shape),
            ),
            SurfaceDepositionComponent(
                "electron",
                _build_sparse(electron_rows, electron_cols, electron_vals, shape),
            ),
        )

    return SurfaceDepositionKernel(
        K_sigma_C_m2_per_event=total,
        receiver_nodes=receiver_nodes,
        receiver_area_m2=receiver_area,
        source_area_m2=source_area,
        n_eqs_nodes=geometry.n_eqs_nodes,
        source_shape=geometry.source_shape,
        backend_id=backend_id,
        components=components,
        receiver_surface_ids=surface_ids,
        receiver_kinds=receiver_kinds,
        receiver_metadata=receiver_metadata,
    )


def _evaluate_qe_backend(
    *,
    E_V_m,
    E0_V_m: float,
    local_flux_Hz_cm2,
    geometry: LocalGapColumnGeometry,
    cfg: dict,
    backend_id: str,
    electron_sigma_m: float,
    ion_sigma_m: float,
    truncate_sigma: float,
    respect_blocked_segments: bool,
    transport: str,
    mc_samples: int = 256,
    mc_seed: int = 1729,
) -> DepositionResult:
    E = np.asarray(E_V_m, dtype=float)
    if E.shape != geometry.source_shape:
        raise DepositionError(
            f"E shape {E.shape} does not match local source shape {geometry.source_shape}"
        )
    if not np.isfinite(E0_V_m) or E0_V_m <= 0.0:
        raise DepositionError("E0_V_m must be finite and positive")
    flux_x = np.asarray(local_flux_Hz_cm2, dtype=float)
    if flux_x.shape != (geometry.source_shape[1],):
        raise DepositionError("local flux must have one value per x column")
    if np.any(~np.isfinite(flux_x)) or np.any(flux_x < 0.0):
        raise DepositionError("local flux must be finite and non-negative")

    ratio = np.abs(E) / float(E0_V_m)
    charge_C, dcharge_C = evaluate_charge_closure(ratio, cfg)
    charge_C = np.asarray(charge_C, dtype=float).copy()
    dcharge_C = np.asarray(dcharge_C, dtype=float).copy()
    charge_C[geometry.blocked_columns] = 0.0
    dcharge_C[geometry.blocked_columns] = 0.0

    sign = np.sign(E)
    kernel = _local_gap_species_kernel(
        geometry=geometry,
        field_sign=sign,
        amplitude_C_per_event=charge_C,
        backend_id=backend_id,
        electron_sigma_m=electron_sigma_m,
        ion_sigma_m=ion_sigma_m,
        truncate_sigma=truncate_sigma,
        respect_blocked_segments=respect_blocked_segments,
        include_components=True,
        transport=transport,
        mc_samples=mc_samples,
        mc_seed=mc_seed,
    )

    derivative_kernel = _local_gap_species_kernel(
        geometry=geometry,
        field_sign=sign,
        amplitude_C_per_event=dcharge_C,
        backend_id=f"{backend_id}:dq_dratio",
        electron_sigma_m=electron_sigma_m,
        ion_sigma_m=ion_sigma_m,
        truncate_sigma=truncate_sigma,
        respect_blocked_segments=respect_blocked_segments,
        include_components=False,
        transport=transport,
        mc_samples=mc_samples,
        mc_seed=mc_seed,
    )

    flux_Hz_cm2 = np.broadcast_to(flux_x[None, :], geometry.source_shape)
    flux_Hz_m2 = flux_Hz_cm2 * 1e4
    accounting = kernel.integrate_flux_accounting_Hz_m2(flux_Hz_m2)
    current_A = np.asarray(accounting["nodal_current_A"], dtype=float)
    receiver_current_A = np.asarray(accounting["receiver_current_A"], dtype=float)
    dcurrent_dratio = derivative_kernel.nodal_current_operator_A_per_source(
        flux_Hz_m2
    )

    gap_j_A_cm2 = sign * flux_Hz_cm2 * charge_C
    dgap_j_dratio_A_cm2 = flux_Hz_cm2 * dcharge_C

    return DepositionResult(
        current_A=current_A,
        gap_current_density_A_cm2=gap_j_A_cm2,
        charge_C_per_event=charge_C,
        dcharge_dratio_C=dcharge_C,
        dcurrent_density_dratio_A_cm2=dgap_j_dratio_A_cm2,
        dcurrent_dratio_A_per_source=dcurrent_dratio,
        field_sign=sign,
        kernel=kernel,
        closure_id=configured_charge_closure_id(cfg),
        receiver_current_A=receiver_current_A,
    )


def evaluate_local_gap_column_deposition(
    *,
    E_V_m,
    E0_V_m: float,
    local_flux_Hz_cm2,
    geometry: LocalGapColumnGeometry,
    cfg: dict,
) -> DepositionResult:
    """Evaluate the historical local q(E), zero-spread compatibility backend."""

    return _evaluate_qe_backend(
        E_V_m=E_V_m,
        E0_V_m=E0_V_m,
        local_flux_Hz_cm2=local_flux_Hz_cm2,
        geometry=geometry,
        cfg=cfg,
        backend_id=ZERO_SPREAD_BACKEND,
        electron_sigma_m=0.0,
        ion_sigma_m=0.0,
        truncate_sigma=1.0,
        respect_blocked_segments=True,
        transport="zero",
    )


def evaluate_gaussian_species_spread_deposition(
    *,
    E_V_m,
    E0_V_m: float,
    local_flux_Hz_cm2,
    geometry: LocalGapColumnGeometry,
    cfg: dict,
) -> DepositionResult:
    """Evaluate q(E) with deterministic species spreading and spacer interception.

    The Gaussian distribution is normalized before spacer interception. Charge
    whose trajectory enters/crosses a spacer is assigned to the corresponding
    first-hit spacer side receiver; it is never redistributed onto remaining
    glass surface.
    """

    electron_sigma_m, ion_sigma_m, truncate_sigma, respect = (
        _species_spread_settings(cfg)
    )
    return _evaluate_qe_backend(
        E_V_m=E_V_m,
        E0_V_m=E0_V_m,
        local_flux_Hz_cm2=local_flux_Hz_cm2,
        geometry=geometry,
        cfg=cfg,
        backend_id=GAUSSIAN_SPECIES_SPREAD_BACKEND,
        electron_sigma_m=electron_sigma_m,
        ion_sigma_m=ion_sigma_m,
        truncate_sigma=truncate_sigma,
        respect_blocked_segments=respect,
        transport="gaussian",
    )


def evaluate_lightweight_monte_carlo_deposition(
    *,
    E_V_m,
    E0_V_m: float,
    local_flux_Hz_cm2,
    geometry: LocalGapColumnGeometry,
    cfg: dict,
) -> DepositionResult:
    """Evaluate q(E) using a fixed-seed extremely lightweight transport MC.

    For each active source bin and carrier species, a small number of lateral
    endpoint displacements is sampled from a truncated Gaussian. Samples that
    encounter a spacer are assigned to the first spacer side hit. The fixed seed
    makes the generated K deterministic across Newton evaluations, so the
    analytic q(E) derivative remains usable.
    """

    (
        electron_sigma_m,
        ion_sigma_m,
        truncate_sigma,
        respect,
        samples,
        seed,
    ) = _light_mc_settings(cfg)
    return _evaluate_qe_backend(
        E_V_m=E_V_m,
        E0_V_m=E0_V_m,
        local_flux_Hz_cm2=local_flux_Hz_cm2,
        geometry=geometry,
        cfg=cfg,
        backend_id=LIGHTWEIGHT_MONTE_CARLO_BACKEND,
        electron_sigma_m=electron_sigma_m,
        ion_sigma_m=ion_sigma_m,
        truncate_sigma=truncate_sigma,
        respect_blocked_segments=respect,
        transport="monte_carlo",
        mc_samples=samples,
        mc_seed=seed,
    )


def evaluate_gap_column_deposition(
    *,
    E_V_m,
    E0_V_m: float,
    local_flux_Hz_cm2,
    geometry: LocalGapColumnGeometry,
    cfg: dict,
) -> DepositionResult:
    """Dispatch the configured local-gap Step-1 K generator."""

    backend = configured_deposition_backend(cfg)
    kwargs = dict(
        E_V_m=E_V_m,
        E0_V_m=E0_V_m,
        local_flux_Hz_cm2=local_flux_Hz_cm2,
        geometry=geometry,
        cfg=cfg,
    )
    if backend == ZERO_SPREAD_BACKEND:
        return evaluate_local_gap_column_deposition(**kwargs)
    if backend == GAUSSIAN_SPECIES_SPREAD_BACKEND:
        return evaluate_gaussian_species_spread_deposition(**kwargs)
    if backend == LIGHTWEIGHT_MONTE_CARLO_BACKEND:
        return evaluate_lightweight_monte_carlo_deposition(**kwargs)
    raise DepositionError(
        f"unsupported deposition backend {backend!r}; choose "
        f"{ZERO_SPREAD_BACKEND!r}, {GAUSSIAN_SPECIES_SPREAD_BACKEND!r}, "
        f"or {LIGHTWEIGHT_MONTE_CARLO_BACKEND!r}"
    )


def deposition_residual_jacobian(
    *,
    result: DepositionResult,
    geometry: LocalGapColumnGeometry,
    E0_V_m: float,
    gap_m: float,
    global_to_free,
) -> csc_matrix:
    """Return the Step-1 contribution to d(base*V - I_dep)/dV.

    The implementation is nonlocal: ``dcurrent_dratio_A_per_source`` may
    populate arbitrary EQS-backed receiver nodes. Physical K receivers with no
    EQS node are intentionally absent from this Jacobian until a dedicated
    surface-charge state is added.
    """

    if not np.isfinite(E0_V_m) or E0_V_m <= 0.0:
        raise DepositionError("E0_V_m must be finite and positive")
    if not np.isfinite(gap_m) or gap_m <= 0.0:
        raise DepositionError("gap_m must be finite and positive")

    mapping = np.asarray(global_to_free, dtype=int)
    if mapping.shape != (geometry.n_eqs_nodes,):
        raise DepositionError("global_to_free has incompatible shape")

    n_sources = int(np.prod(geometry.source_shape))
    D = csc_matrix(result.dcurrent_dratio_A_per_source, dtype=float)
    if D.shape != (geometry.n_eqs_nodes, n_sources):
        raise DepositionError("dcurrent_dratio_A_per_source has incompatible shape")

    sign = np.asarray(result.field_sign, dtype=float).reshape(-1)
    scale = sign / (float(E0_V_m) * float(gap_m))
    source = np.arange(n_sources, dtype=int)
    lower = geometry.lower_nodes.reshape(-1)
    upper = geometry.upper_nodes.reshape(-1)

    source_to_voltage = coo_matrix(
        (
            np.r_[-scale, scale],
            (
                np.r_[source, source],
                np.r_[lower, upper],
            ),
        ),
        shape=(n_sources, geometry.n_eqs_nodes),
    ).tocsc()

    dI_dV = (D @ source_to_voltage).tocsc()
    free_global = np.flatnonzero(mapping >= 0)
    if free_global.size == 0:
        return csc_matrix((0, 0), dtype=float)
    order = np.argsort(mapping[free_global])
    free_global = free_global[order]
    return (-dI_dV[free_global, :][:, free_global]).tocsc()


def local_gap_column_residual_jacobian(
    *,
    result: DepositionResult,
    geometry: LocalGapColumnGeometry,
    E0_V_m: float,
    gap_m: float,
    global_to_free,
) -> csc_matrix:
    """Backward-compatible alias for the generalized Step-1 Jacobian."""

    return deposition_residual_jacobian(
        result=result,
        geometry=geometry,
        E0_V_m=E0_V_m,
        gap_m=gap_m,
        global_to_free=global_to_free,
    )
