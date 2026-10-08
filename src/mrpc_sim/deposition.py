from __future__ import annotations

"""Step-1 surface-deposition API and the first discrete K backend.

The contract of Step 1 is

    (t, WORLD geometry, V, irradiation, microscopic/deposition model) -> I_dep

The EQS layer downstream must consume only the assembled nodal current vector.
Microscopic avalanche and ion-transport decisions are contained here.

The first backend is intentionally the historical local-column approximation.
It rewrites the existing ``j = Phi q(E)`` model as a discrete K operator with
zero lateral spread. This preserves validated results while making that model a
special case of the general K formalism rather than a hard-coded EQS source.
"""

from dataclasses import dataclass

import numpy as np
from scipy.sparse import csc_matrix, coo_matrix

from .charge_closures import (
    configured_charge_closure_id,
    evaluate_charge_closure,
)


class DepositionError(ValueError):
    """Raised when a Step-1 deposition input is dimensionally inconsistent."""


@dataclass(frozen=True)
class SurfaceDepositionKernel:
    """Discrete surface-deposition operator K.

    ``K_sigma`` maps source-bin event rates [event/s] to signed receiver-surface
    current density [A/m^2]. Therefore each matrix element has units
    [C/m^2/event]. Receiver current density is integrated over receiver area and
    accumulated onto the EQS node indicated by ``receiver_nodes``.

    Zero-area bins are permitted for inactive source/receiver slots introduced
    by embedding a detector surface in a larger WORLD mesh. Their K entries must
    be zero, so they make no contribution to I_dep.
    """

    K_sigma_C_m2_per_event: csc_matrix
    receiver_nodes: np.ndarray
    receiver_area_m2: np.ndarray
    source_area_m2: np.ndarray
    n_eqs_nodes: int
    source_shape: tuple[int, ...]
    backend_id: str

    def __post_init__(self) -> None:
        receiver_nodes = np.asarray(self.receiver_nodes, dtype=int)
        receiver_area = np.asarray(self.receiver_area_m2, dtype=float)
        source_area = np.asarray(self.source_area_m2, dtype=float)
        n_receivers, n_sources = self.K_sigma_C_m2_per_event.shape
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
        if len(zero_receiver_rows):
            if self.K_sigma_C_m2_per_event[zero_receiver_rows, :].nnz:
                raise DepositionError("zero-area receiver rows must have zero K entries")
        object.__setattr__(self, "receiver_nodes", receiver_nodes)
        object.__setattr__(self, "receiver_area_m2", receiver_area)
        object.__setattr__(self, "source_area_m2", source_area)

    def integrate_flux_Hz_m2(
        self,
        source_flux_Hz_m2,
    ) -> tuple[np.ndarray, np.ndarray]:
        """Return nodal I_dep [A] and receiver j [A/m^2]."""

        flux = np.asarray(source_flux_Hz_m2, dtype=float)
        if flux.shape != self.source_shape:
            raise DepositionError(
                f"source flux shape {flux.shape} does not match {self.source_shape}"
            )
        if np.any(~np.isfinite(flux)) or np.any(flux < 0.0):
            raise DepositionError("source flux must be finite and non-negative")
        event_rate_Hz = flux.reshape(-1) * self.source_area_m2
        receiver_j_A_m2 = np.asarray(
            self.K_sigma_C_m2_per_event @ event_rate_Hz
        ).reshape(-1)
        current_A = np.zeros(self.n_eqs_nodes, dtype=float)
        np.add.at(
            current_A,
            self.receiver_nodes,
            receiver_j_A_m2 * self.receiver_area_m2,
        )
        return current_A, receiver_j_A_m2


@dataclass(frozen=True)
class LocalGapColumnGeometry:
    """Geometry needed by the compatibility local-column K backend."""

    lower_nodes: np.ndarray
    upper_nodes: np.ndarray
    dual_width_x_m: np.ndarray
    depth_m: float
    blocked_columns: np.ndarray
    n_eqs_nodes: int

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
        object.__setattr__(self, "lower_nodes", lower)
        object.__setattr__(self, "upper_nodes", upper)
        object.__setattr__(self, "dual_width_x_m", widths)
        object.__setattr__(self, "blocked_columns", blocked)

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
    kernel: SurfaceDepositionKernel
    closure_id: str

    @property
    def net_deposition_current_A(self) -> float:
        return float(np.sum(self.current_A))


def _local_gap_column_kernel(
    *,
    geometry: LocalGapColumnGeometry,
    signed_charge_C_per_event: np.ndarray,
) -> SurfaceDepositionKernel:
    signed_q = np.asarray(signed_charge_C_per_event, dtype=float)
    if signed_q.shape != geometry.source_shape:
        raise DepositionError("signed charge must share the local source shape")

    area = geometry.patch_area_m2.reshape(-1)
    q = signed_q.reshape(-1)
    n_sources = q.size
    source_cols = np.arange(n_sources, dtype=int)
    zero_area = area == 0.0
    if np.any(np.abs(q[zero_area]) > 0.0):
        raise DepositionError("zero-area source bins must have zero deposited charge")
    q_density = np.zeros_like(q)
    active = area > 0.0
    q_density[active] = q[active] / area[active]

    receiver_nodes = np.r_[
        geometry.lower_nodes.reshape(-1),
        geometry.upper_nodes.reshape(-1),
    ]
    receiver_area = np.r_[area, area]
    rows = np.arange(2 * n_sources, dtype=int)
    cols = np.r_[source_cols, source_cols]
    values = np.r_[q_density, -q_density]
    kernel = coo_matrix(
        (values, (rows, cols)),
        shape=(2 * n_sources, n_sources),
    ).tocsc()
    kernel.eliminate_zeros()
    return SurfaceDepositionKernel(
        K_sigma_C_m2_per_event=kernel,
        receiver_nodes=receiver_nodes,
        receiver_area_m2=receiver_area,
        source_area_m2=area,
        n_eqs_nodes=geometry.n_eqs_nodes,
        source_shape=geometry.source_shape,
        backend_id="local_gap_column_qE_zero_spread",
    )


def evaluate_local_gap_column_deposition(
    *,
    E_V_m,
    E0_V_m: float,
    local_flux_Hz_cm2,
    geometry: LocalGapColumnGeometry,
    cfg: dict,
) -> DepositionResult:
    """Evaluate the historical local q(E) source through the K formalism.

    Each source bin is one modeled gas-gap/x column. Its K column deposits the
    closure charge locally onto the two gas-facing interface patches, with no
    lateral spread. This is a compatibility backend, not the final track-level
    K discretization planned for heterogeneous microscopic transport.
    """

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
    signed_charge_C = sign * charge_C
    kernel = _local_gap_column_kernel(
        geometry=geometry,
        signed_charge_C_per_event=signed_charge_C,
    )

    flux_Hz_cm2 = np.broadcast_to(flux_x[None, :], geometry.source_shape)
    current_A, _ = kernel.integrate_flux_Hz_m2(flux_Hz_cm2 * 1e4)
    gap_j_A_cm2 = sign * flux_Hz_cm2 * charge_C
    dgap_j_dratio_A_cm2 = flux_Hz_cm2 * dcharge_C
    return DepositionResult(
        current_A=current_A,
        gap_current_density_A_cm2=gap_j_A_cm2,
        charge_C_per_event=charge_C,
        dcharge_dratio_C=dcharge_C,
        dcurrent_density_dratio_A_cm2=dgap_j_dratio_A_cm2,
        kernel=kernel,
        closure_id=configured_charge_closure_id(cfg),
    )


def local_gap_column_residual_jacobian(
    *,
    result: DepositionResult,
    geometry: LocalGapColumnGeometry,
    E0_V_m: float,
    gap_m: float,
    global_to_free,
) -> csc_matrix:
    """Return the Step-1 contribution to d(base*V - I_dep)/dV.

    This preserves the Newton coupling used by the existing production solver.
    A future operator-split mode can ignore this derivative and consume only
    ``DepositionResult.current_A``.
    """

    if not np.isfinite(gap_m) or gap_m <= 0.0:
        raise DepositionError("gap_m must be finite and positive")
    mapping = np.asarray(global_to_free, dtype=int)
    if mapping.shape != (geometry.n_eqs_nodes,):
        raise DepositionError("global_to_free has incompatible shape")

    area_m2 = geometry.patch_area_m2
    coeff = (
        result.dcurrent_density_dratio_A_cm2
        * 1e4
        * area_m2
        / (float(E0_V_m) * float(gap_m))
    )

    n_free = int(np.max(mapping)) + 1 if np.any(mapping >= 0) else 0
    rows: list[int] = []
    cols: list[int] = []
    vals: list[float] = []
    for nlo, nhi, value in zip(
        geometry.lower_nodes.reshape(-1),
        geometry.upper_nodes.reshape(-1),
        coeff.reshape(-1),
    ):
        if value == 0.0:
            continue
        flo = int(mapping[nlo])
        fhi = int(mapping[nhi])
        # Residual contribution is -dI_dep/dV. Include only free rows/columns;
        # derivatives with respect to prescribed-potential nodes are constants.
        entries = (
            (flo, flo, value),
            (flo, fhi, -value),
            (fhi, flo, -value),
            (fhi, fhi, value),
        )
        for row, col, entry in entries:
            if row >= 0 and col >= 0:
                rows.append(row)
                cols.append(col)
                vals.append(float(entry))
    return coo_matrix(
        (vals, (rows, cols)),
        shape=(n_free, n_free),
    ).tocsc()
