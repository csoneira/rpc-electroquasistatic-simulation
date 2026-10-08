from __future__ import annotations

"""Step-1 surface-deposition API and discrete K backends.

The contract of Step 1 is

    (t, WORLD geometry, V, irradiation, microscopic/deposition model) -> I_dep

The EQS layer downstream consumes only the assembled nodal current vector.

Two local-gap q(E) K generators are currently implemented:

* ``local_gap_column_qE_zero_spread`` reproduces the historical local model;
* ``local_gap_column_qE_gaussian_species_spread`` keeps the same total q(E)
  closure but spreads positive-ion and electron endpoint charge laterally on
  the gas-facing receiver surfaces.

Both generators use the same sparse ``SurfaceDepositionKernel`` container.
The container itself is nonlocal: a source column may populate any compatible
receiver rows. Locality is a property of a generator, not of K.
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
    """Discrete surface-deposition operator K.

    ``K_sigma`` maps source-bin event rates [event/s] to signed receiver-surface
    current density [A/m^2]. Matrix entries therefore have units
    [C/m^2/event].

    The matrix is intentionally general and may be nonlocal. ``components`` can
    retain named microscopic contributions whose exact sparse sum equals the
    total K. Current built-in q(E) generators expose ``positive_ion`` and
    ``electron`` components.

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
        if np.any(receiver_nodes < 0) or np.any(receiver_nodes >= self.n_eqs_nodes):
            raise DepositionError("receiver node index lies outside the EQS vector")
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

        object.__setattr__(self, "K_sigma_C_m2_per_event", matrix)
        object.__setattr__(self, "receiver_nodes", receiver_nodes)
        object.__setattr__(self, "receiver_area_m2", receiver_area)
        object.__setattr__(self, "source_area_m2", source_area)
        object.__setattr__(self, "components", components)
        object.__setattr__(self, "backend_id", str(self.backend_id))

    @property
    def component_ids(self) -> tuple[str, ...]:
        return tuple(component.component_id for component in self.components)

    def component_matrix(self, component_id: str) -> csc_matrix:
        for component in self.components:
            if component.component_id == component_id:
                return component.K_sigma_C_m2_per_event
        raise KeyError(component_id)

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
    ) -> tuple[np.ndarray, np.ndarray]:
        receiver_j_A_m2 = np.asarray(matrix @ event_rate_Hz).reshape(-1)
        current_A = np.zeros(self.n_eqs_nodes, dtype=float)
        np.add.at(
            current_A,
            self.receiver_nodes,
            receiver_j_A_m2 * self.receiver_area_m2,
        )
        return current_A, receiver_j_A_m2

    def integrate_flux_Hz_m2(
        self,
        source_flux_Hz_m2,
    ) -> tuple[np.ndarray, np.ndarray]:
        """Return total nodal I_dep [A] and receiver j [A/m^2]."""

        event_rate_Hz = self._validated_event_rate_Hz(source_flux_Hz_m2)
        return self._integrate_matrix(
            self.K_sigma_C_m2_per_event,
            event_rate_Hz,
        )

    def integrate_component_flux_Hz_m2(
        self,
        source_flux_Hz_m2,
    ) -> Mapping[str, tuple[np.ndarray, np.ndarray]]:
        """Return named component nodal currents and receiver current densities."""

        event_rate_Hz = self._validated_event_rate_Hz(source_flux_Hz_m2)
        out = {
            component.component_id: self._integrate_matrix(
                component.K_sigma_C_m2_per_event,
                event_rate_Hz,
            )
            for component in self.components
        }
        return MappingProxyType(out)

    def nodal_current_operator_A_per_source(
        self,
        source_flux_Hz_m2,
    ) -> csc_matrix:
        """Return source-wise nodal current contributions.

        The returned matrix has shape ``(n_eqs_nodes, n_sources)``. Column s is
        the nodal current vector produced by source bin s at the supplied flux,
        with all other source bins set to zero.
        """

        event_rate_Hz = self._validated_event_rate_Hz(source_flux_Hz_m2)
        n_receivers = self.K_sigma_C_m2_per_event.shape[0]
        receiver_to_node = coo_matrix(
            (
                self.receiver_area_m2,
                (
                    self.receiver_nodes,
                    np.arange(n_receivers, dtype=int),
                ),
            ),
            shape=(self.n_eqs_nodes, n_receivers),
        ).tocsc()
        return (
            receiver_to_node
            @ self.K_sigma_C_m2_per_event
            @ diags(event_rate_Hz, format="csc")
        ).tocsc()

    def column_charge_balance_C(self) -> np.ndarray:
        """Return net signed deposited charge per event for every K column."""

        weighted = self.K_sigma_C_m2_per_event.multiply(
            self.receiver_area_m2[:, None]
        )
        return np.asarray(weighted.sum(axis=0)).reshape(-1)

    def component_column_charge_C(self, component_id: str) -> np.ndarray:
        """Return integrated event charge of one named K component by source."""

        matrix = self.component_matrix(component_id)
        weighted = matrix.multiply(self.receiver_area_m2[:, None])
        return np.asarray(weighted.sum(axis=0)).reshape(-1)


@dataclass(frozen=True)
class LocalGapColumnGeometry:
    """Geometry used by the local-gap q(E) K generators.

    ``x_m`` is optional for the zero-spread compatibility backend and mandatory
    for finite lateral spreading.
    """

    lower_nodes: np.ndarray
    upper_nodes: np.ndarray
    dual_width_x_m: np.ndarray
    depth_m: float
    blocked_columns: np.ndarray
    n_eqs_nodes: int
    x_m: np.ndarray | None = None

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

        object.__setattr__(self, "lower_nodes", lower)
        object.__setattr__(self, "upper_nodes", upper)
        object.__setattr__(self, "dual_width_x_m", widths)
        object.__setattr__(self, "blocked_columns", blocked)
        object.__setattr__(self, "x_m", x)

    @property
    def source_shape(self) -> tuple[int, int]:
        return self.lower_nodes.shape

    @property
    def patch_area_m2(self) -> np.ndarray:
        return np.broadcast_to(
            self.dual_width_x_m[None, :] * float(self.depth_m),
            self.source_shape,
        ).copy()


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

    @property
    def net_deposition_current_A(self) -> float:
        return float(np.sum(self.current_A))


def configured_deposition_backend(cfg: dict) -> str:
    block = cfg.get("deposition", {}) or {}
    return str(block.get("backend", ZERO_SPREAD_BACKEND))


def _receiver_layout(
    geometry: LocalGapColumnGeometry,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    area = geometry.patch_area_m2.reshape(-1)
    receiver_nodes = np.r_[
        geometry.lower_nodes.reshape(-1),
        geometry.upper_nodes.reshape(-1),
    ]
    receiver_area = np.r_[area, area]
    return area, receiver_nodes, receiver_area


def _connected_active_indices(active: np.ndarray, source_i: int) -> np.ndarray:
    if not active[source_i]:
        return np.empty(0, dtype=int)
    lo = source_i
    hi = source_i
    while lo > 0 and active[lo - 1]:
        lo -= 1
    while hi + 1 < active.size and active[hi + 1]:
        hi += 1
    return np.arange(lo, hi + 1, dtype=int)


def _spread_receiver_indices_and_density_weights(
    geometry: LocalGapColumnGeometry,
    *,
    gap_index: int,
    source_i: int,
    sigma_m: float,
    truncate_sigma: float,
    respect_blocked_segments: bool,
) -> tuple[np.ndarray, np.ndarray]:
    """Return receiver x indices and normalized density weights [1/m^2]."""

    area_x = geometry.patch_area_m2[gap_index]
    active = (area_x > 0.0) & (~geometry.blocked_columns[gap_index])
    if not active[source_i]:
        return np.empty(0, dtype=int), np.empty(0, dtype=float)

    if sigma_m == 0.0:
        return (
            np.asarray([source_i], dtype=int),
            np.asarray([1.0 / area_x[source_i]], dtype=float),
        )

    if geometry.x_m is None:
        raise DepositionError("finite species spreading requires LocalGapColumnGeometry.x_m")

    if respect_blocked_segments:
        candidates = _connected_active_indices(active, source_i)
    else:
        candidates = np.flatnonzero(active)

    dx = geometry.x_m[candidates] - geometry.x_m[source_i]
    keep = np.abs(dx) <= truncate_sigma * sigma_m + 1e-15
    candidates = candidates[keep]
    dx = dx[keep]
    if candidates.size == 0:
        candidates = np.asarray([source_i], dtype=int)
        dx = np.asarray([0.0], dtype=float)

    raw = np.exp(-0.5 * (dx / sigma_m) ** 2)
    norm = float(np.sum(raw * area_x[candidates]))
    if not np.isfinite(norm) or norm <= 0.0:
        raise DepositionError("species-spread normalization is non-positive")
    return candidates, raw / norm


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
) -> SurfaceDepositionKernel:
    """Build a local-gap K with optionally nonlocal carrier endpoint spreading.

    ``amplitude_C_per_event`` multiplies the unit signed carrier-transfer
    pattern. For physical K it is q(E)>=0. For derivative K it may have either
    sign and components are therefore intentionally disabled.
    """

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

    area, receiver_nodes, receiver_area = _receiver_layout(geometry)
    n_sources = int(np.prod(geometry.source_shape))
    nx = geometry.source_shape[1]

    total_rows: list[int] = []
    total_cols: list[int] = []
    total_vals: list[float] = []
    ion_rows: list[int] = []
    ion_cols: list[int] = []
    ion_vals: list[float] = []
    electron_rows: list[int] = []
    electron_cols: list[int] = []
    electron_vals: list[float] = []

    for gap_index in range(geometry.source_shape[0]):
        for source_i in range(nx):
            source = gap_index * nx + source_i
            value = float(amplitude[gap_index, source_i])
            source_sign = int(sign[gap_index, source_i])
            if value == 0.0 or source_sign == 0:
                continue
            if area[source] == 0.0 or geometry.blocked_columns[gap_index, source_i]:
                raise DepositionError(
                    "inactive/zero-area source bins must have zero event amplitude"
                )

            ion_indices, ion_density = _spread_receiver_indices_and_density_weights(
                geometry,
                gap_index=gap_index,
                source_i=source_i,
                sigma_m=ion_sigma_m,
                truncate_sigma=truncate_sigma,
                respect_blocked_segments=respect_blocked_segments,
            )
            electron_indices, electron_density = (
                _spread_receiver_indices_and_density_weights(
                    geometry,
                    gap_index=gap_index,
                    source_i=source_i,
                    sigma_m=electron_sigma_m,
                    truncate_sigma=truncate_sigma,
                    respect_blocked_segments=respect_blocked_segments,
                )
            )

            ion_on_lower = source_sign > 0
            ion_offset = 0 if ion_on_lower else n_sources
            electron_offset = n_sources if ion_on_lower else 0

            for receiver_i, density_weight in zip(ion_indices, ion_density):
                row = ion_offset + gap_index * nx + int(receiver_i)
                entry = value * float(density_weight)
                total_rows.append(row)
                total_cols.append(source)
                total_vals.append(entry)
                if include_components:
                    ion_rows.append(row)
                    ion_cols.append(source)
                    ion_vals.append(entry)

            for receiver_i, density_weight in zip(
                electron_indices, electron_density
            ):
                row = electron_offset + gap_index * nx + int(receiver_i)
                entry = -value * float(density_weight)
                total_rows.append(row)
                total_cols.append(source)
                total_vals.append(entry)
                if include_components:
                    electron_rows.append(row)
                    electron_cols.append(source)
                    electron_vals.append(entry)

    shape = (2 * n_sources, n_sources)

    def build(rows, cols, vals) -> csc_matrix:
        matrix = coo_matrix((vals, (rows, cols)), shape=shape, dtype=float).tocsc()
        matrix.eliminate_zeros()
        return matrix

    total = build(total_rows, total_cols, total_vals)
    components: tuple[SurfaceDepositionComponent, ...] = ()
    if include_components:
        components = (
            SurfaceDepositionComponent(
                "positive_ion",
                build(ion_rows, ion_cols, ion_vals),
            ),
            SurfaceDepositionComponent(
                "electron",
                build(electron_rows, electron_cols, electron_vals),
            ),
        )

    return SurfaceDepositionKernel(
        K_sigma_C_m2_per_event=total,
        receiver_nodes=receiver_nodes,
        receiver_area_m2=receiver_area,
        source_area_m2=area,
        n_eqs_nodes=geometry.n_eqs_nodes,
        source_shape=geometry.source_shape,
        backend_id=backend_id,
        components=components,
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
    )

    flux_Hz_cm2 = np.broadcast_to(flux_x[None, :], geometry.source_shape)
    flux_Hz_m2 = flux_Hz_cm2 * 1e4
    current_A, _ = kernel.integrate_flux_Hz_m2(flux_Hz_m2)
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
    )


def evaluate_gaussian_species_spread_deposition(
    *,
    E_V_m,
    E0_V_m: float,
    local_flux_Hz_cm2,
    geometry: LocalGapColumnGeometry,
    cfg: dict,
) -> DepositionResult:
    """Evaluate q(E) with approximate Gaussian electron/ion lateral spreading.

    The q(E) closure still fixes the total positive/negative endpoint charge per
    event. This backend changes only *where* those two signed charges are
    deposited along the gas-facing surfaces. It is an intentionally simple
    transport surrogate, not a Garfield++ replacement.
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
    if backend == ZERO_SPREAD_BACKEND:
        return evaluate_local_gap_column_deposition(
            E_V_m=E_V_m,
            E0_V_m=E0_V_m,
            local_flux_Hz_cm2=local_flux_Hz_cm2,
            geometry=geometry,
            cfg=cfg,
        )
    if backend == GAUSSIAN_SPECIES_SPREAD_BACKEND:
        return evaluate_gaussian_species_spread_deposition(
            E_V_m=E_V_m,
            E0_V_m=E0_V_m,
            local_flux_Hz_cm2=local_flux_Hz_cm2,
            geometry=geometry,
            cfg=cfg,
        )
    raise DepositionError(
        f"unsupported deposition backend {backend!r}; choose "
        f"{ZERO_SPREAD_BACKEND!r} or {GAUSSIAN_SPECIES_SPREAD_BACKEND!r}"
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
    populate arbitrary receiver nodes. Only the source-coordinate definition
    remains local-gap specific here, because each source ratio is currently
    |V_upper - V_lower|/(E0*gap).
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
