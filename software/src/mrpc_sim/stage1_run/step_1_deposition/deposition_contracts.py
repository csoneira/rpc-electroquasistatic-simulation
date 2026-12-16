from __future__ import annotations

"""Data contracts for the Step 1 deposited-current operator."""

from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping

import numpy as np
from scipy.sparse import coo_matrix, csc_matrix, diags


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

        # Validate before converting: truncation could silently move charge
        # to a different EQS node or convert a fractional negative to zero.
        raw_nodes = np.asarray(self.receiver_nodes)
        if (raw_nodes.dtype.kind not in "iuf"
                or np.any(~np.isfinite(raw_nodes))
                or (raw_nodes.dtype.kind == "f"
                    and np.any(raw_nodes != np.floor(raw_nodes)))):
            raise DepositionError("receiver node indices must be finite integers")
        receiver_area = np.asarray(self.receiver_area_m2, dtype=float)
        source_area = np.asarray(self.source_area_m2, dtype=float)
        n_receivers, n_sources = matrix.shape

        if raw_nodes.shape != (n_receivers,):
            raise DepositionError("receiver_nodes shape must match K receiver rows")
        if receiver_area.shape != (n_receivers,):
            raise DepositionError("receiver_area_m2 shape must match K receiver rows")
        if source_area.shape != (n_sources,):
            raise DepositionError("source_area_m2 shape must match K source columns")
        if int(np.prod(self.source_shape)) != n_sources:
            raise DepositionError("source_shape is inconsistent with K source columns")
        if self.n_eqs_nodes <= 0:
            raise DepositionError("n_eqs_nodes must be positive")
        if np.any(raw_nodes < -1) or np.any(raw_nodes >= self.n_eqs_nodes):
            raise DepositionError(
                "receiver node index must be -1 (unassembled) or lie inside the EQS vector"
            )
        receiver_nodes = raw_nodes.astype(int)
        if np.any(receiver_nodes != raw_nodes):
            raise DepositionError("receiver node indices exceed the supported integer range")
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
                # Total K can hide invalid species deposition by cancellation.
                # Apply the same geometric support restriction to each component.
                if (len(zero_receiver_rows)
                        and component.K_sigma_C_m2_per_event[zero_receiver_rows, :].nnz):
                    raise DepositionError(
                        f"component {component.component_id!r}: zero-area receiver rows must have zero K entries"
                    )
                if (len(zero_source_cols)
                        and component.K_sigma_C_m2_per_event[:, zero_source_cols].nnz):
                    raise DepositionError(
                        f"component {component.component_id!r}: zero-area source columns must have zero K entries"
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
    fractional_patch_area_m2: np.ndarray | None = None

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
        if self.fractional_patch_area_m2 is not None:
            areas = np.asarray(self.fractional_patch_area_m2, dtype=float)
            full = np.broadcast_to(widths[None, :] * float(self.depth_m), lower.shape)
            if (areas.shape != lower.shape or np.any(~np.isfinite(areas))
                    or np.any(areas < 0.0) or np.any(areas > full)
                    or not np.array_equal(blocked, areas == 0.0)):
                raise DepositionError("invalid fractional gas-facing patch areas")
            object.__setattr__(self, "fractional_patch_area_m2", areas.copy())

    @property
    def source_shape(self) -> tuple[int, int]:
        return self.lower_nodes.shape

    @property
    def patch_area_m2(self) -> np.ndarray:
        if self.fractional_patch_area_m2 is not None:
            return self.fractional_patch_area_m2.copy()
        return np.broadcast_to(
            self.dual_width_x_m[None, :] * float(self.depth_m),
            self.source_shape,
        ).copy()

    @property
    def spacer_columns(self) -> np.ndarray:
        # Outside-detector WORLD columns have zero deposition area. Positive-area
        # blocked columns are therefore the local-gap spacer footprint.
        return self.blocked_columns & (self.dual_width_x_m[None, :] > 0.0)

@dataclass(frozen=True)
class DepositionResult:
    """Complete Step-1 result used by the current EQS coupling.

    At nonzero field, dcurrent_dfield_A_m_V_per_source is the current derivative
    with respect to the magnitude of the physical field (A m/V per source)
    at fixed polarity. At zero field
    with zero charge and nonzero closure slope, its column encodes the common
    signed-field derivative (positive orientation), if established by the
    transport backend. Otherwise that column is zero, a numerical
    linearization convention rather than a claim of differentiability.
    """

    current_A: np.ndarray
    gap_current_density_A_cm2: np.ndarray
    charge_C_per_event: np.ndarray
    dcharge_dfield_C_m_V: np.ndarray
    dcurrent_density_dfield_A_cm2_m_V: np.ndarray
    dcurrent_dfield_A_m_V_per_source: csc_matrix
    field_sign: np.ndarray
    kernel: SurfaceDepositionKernel
    closure_id: str
    receiver_current_A: np.ndarray
    # Retain physical derivative rows when some receivers still need EQS
    # assembly. This is a derivative operator, not deposited charge:
    # its coefficients are K slopes with respect to the physical field.
    derivative_kernel: SurfaceDepositionKernel | None = None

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
