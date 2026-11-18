from __future__ import annotations

"""Generic Step-1 source phase space and event-rate integration.

The deposition operator K maps source-state event rates ``dN_s/dt`` to signed
receiver-surface current density.  The source index ``s`` is therefore not
intrinsically a ``(gap, x)`` column.  It may represent any discretized incident
state needed by a future microscopic provider, for example

    s = (x, z, theta, E_particle, species, ...).

The present production q(E) providers still use the historical ``(gap, x)``
basis.  ``local_gap_column_source_space`` exposes that basis explicitly and
keeps the existing flux-density convention as a compatibility adapter:

    dN_s/dt = Phi_s * A_s.

Step 2 remains unaware of source phase space and consumes only assembled
``I_dep``.
"""

from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping

import numpy as np
from scipy.sparse import csc_matrix, coo_matrix

from mrpc_sim.stage1_run.step_1_deposition.deposition import DepositionError, LocalGapColumnGeometry, SurfaceDepositionKernel


@dataclass(frozen=True)
class DepositionSourceSpace:
    """Discrete source-state basis for the columns of a deposition kernel.

    ``source_shape`` defines only the indexing layout.  Physical meaning is
    carried by ``source_ids``, ``source_kinds`` and ``source_metadata``.

    ``source_area_m2`` is optional because an arbitrary phase-space source may
    already be specified directly by an event rate [event/s].  It is required
    only when converting an areal flux density [event/(s m^2)] into event rate.
    """

    source_shape: tuple[int, ...]
    source_ids: tuple[str, ...] = ()
    source_kinds: tuple[str, ...] = ()
    source_metadata: tuple[Mapping[str, object], ...] = ()
    source_area_m2: np.ndarray | None = None

    def __post_init__(self) -> None:
        shape = tuple(int(v) for v in self.source_shape)
        if not shape or any(v <= 0 for v in shape):
            raise DepositionError("source_shape must contain positive dimensions")
        n_sources = int(np.prod(shape))

        source_ids = tuple(str(v).strip() for v in self.source_ids)
        source_kinds = tuple(str(v).strip() for v in self.source_kinds)
        metadata = tuple(dict(v) for v in self.source_metadata)

        if not source_ids:
            source_ids = tuple(f"source_{i}" for i in range(n_sources))
        if not source_kinds:
            source_kinds = tuple("unspecified" for _ in range(n_sources))
        if not metadata:
            metadata = tuple({} for _ in range(n_sources))

        if len(source_ids) != n_sources:
            raise DepositionError("source_ids must have one entry per source state")
        if len(source_kinds) != n_sources:
            raise DepositionError("source_kinds must have one entry per source state")
        if len(metadata) != n_sources:
            raise DepositionError("source_metadata must have one entry per source state")
        if any(not value for value in source_ids):
            raise DepositionError("source ids must be non-empty")
        if len(set(source_ids)) != n_sources:
            raise DepositionError("source ids must be unique")
        if any(not value for value in source_kinds):
            raise DepositionError("source kinds must be non-empty")

        area = self.source_area_m2
        if area is not None:
            area = np.asarray(area, dtype=float)
            if area.shape != (n_sources,):
                raise DepositionError("source_area_m2 must have one value per source state")
            if np.any(~np.isfinite(area)) or np.any(area < 0.0):
                raise DepositionError("source areas must be finite and non-negative")

        object.__setattr__(self, "source_shape", shape)
        object.__setattr__(self, "source_ids", source_ids)
        object.__setattr__(self, "source_kinds", source_kinds)
        object.__setattr__(
            self,
            "source_metadata",
            tuple(MappingProxyType(value) for value in metadata),
        )
        object.__setattr__(self, "source_area_m2", area)

    @property
    def n_sources(self) -> int:
        return int(np.prod(self.source_shape))

    def source_index(self, source_id: str) -> int:
        try:
            return self.source_ids.index(str(source_id))
        except ValueError as exc:
            raise KeyError(source_id) from exc

    def validated_event_rate_Hz(self, source_event_rate_Hz) -> np.ndarray:
        """Validate and flatten a source-state event-rate field [event/s]."""

        rate = np.asarray(source_event_rate_Hz, dtype=float)
        if rate.shape != self.source_shape:
            raise DepositionError(
                f"source event-rate shape {rate.shape} does not match {self.source_shape}"
            )
        if np.any(~np.isfinite(rate)) or np.any(rate < 0.0):
            raise DepositionError("source event rates must be finite and non-negative")
        return rate.reshape(-1)

    def event_rate_from_flux_Hz_m2(self, source_flux_Hz_m2) -> np.ndarray:
        """Convert an areal source flux to flattened source event rate [event/s]."""

        if self.source_area_m2 is None:
            raise DepositionError(
                "source_area_m2 is required to convert flux density to event rate"
            )
        flux = np.asarray(source_flux_Hz_m2, dtype=float)
        if flux.shape != self.source_shape:
            raise DepositionError(
                f"source flux shape {flux.shape} does not match {self.source_shape}"
            )
        if np.any(~np.isfinite(flux)) or np.any(flux < 0.0):
            raise DepositionError("source flux must be finite and non-negative")
        return flux.reshape(-1) * self.source_area_m2


def local_gap_column_source_space(
    geometry: LocalGapColumnGeometry,
) -> DepositionSourceSpace:
    """Expose the historical ``(gap, x)`` source basis explicitly."""

    ngap, nx = geometry.source_shape
    area = geometry.patch_area_m2.reshape(-1)
    source_ids: list[str] = []
    source_kinds: list[str] = []
    metadata: list[dict[str, object]] = []

    for gap_index in range(ngap):
        for x_index in range(nx):
            source_ids.append(f"gap{gap_index}:x{x_index}")
            source_kinds.append("local_gap_column")
            item: dict[str, object] = {
                "gap_index": int(gap_index),
                "x_index": int(x_index),
                "blocked": bool(geometry.blocked_columns[gap_index, x_index]),
                "source_area_m2": float(geometry.patch_area_m2[gap_index, x_index]),
            }
            if geometry.x_m is not None:
                item["x_m"] = float(geometry.x_m[x_index])
            metadata.append(item)

    return DepositionSourceSpace(
        source_shape=geometry.source_shape,
        source_ids=tuple(source_ids),
        source_kinds=tuple(source_kinds),
        source_metadata=tuple(metadata),
        source_area_m2=area,
    )


def validate_kernel_source_space(
    kernel: SurfaceDepositionKernel,
    source_space: DepositionSourceSpace,
) -> None:
    """Require one source-space state for every K column, with identical layout."""

    n_kernel_sources = kernel.K_sigma_C_m2_per_event.shape[1]
    if source_space.n_sources != n_kernel_sources:
        raise DepositionError(
            "source-space size does not match the number of deposition-kernel columns"
        )
    if tuple(kernel.source_shape) != tuple(source_space.source_shape):
        raise DepositionError(
            "source-space shape does not match the deposition-kernel source_shape"
        )


def nodal_current_operator_C_per_event(
    kernel: SurfaceDepositionKernel,
    source_space: DepositionSourceSpace,
) -> csc_matrix:
    """Return the linear map from source event rate [event/s] to nodal I [A].

    The returned matrix has units C/event.  Multiplication by a source event-rate
    vector therefore yields the assembled nodal deposition current in amperes.
    """

    validate_kernel_source_space(kernel, source_space)
    n_receivers = kernel.K_sigma_C_m2_per_event.shape[0]
    mask = kernel.assembled_receiver_mask
    if not np.any(mask):
        return csc_matrix((kernel.n_eqs_nodes, source_space.n_sources), dtype=float)

    rows = kernel.receiver_nodes[mask]
    cols = np.flatnonzero(mask)
    vals = kernel.receiver_area_m2[mask]
    receiver_to_node = coo_matrix(
        (vals, (rows, cols)),
        shape=(kernel.n_eqs_nodes, n_receivers),
    ).tocsc()
    return (receiver_to_node @ kernel.K_sigma_C_m2_per_event).tocsc()


def integrate_source_event_rate_Hz(
    kernel: SurfaceDepositionKernel,
    source_space: DepositionSourceSpace,
    source_event_rate_Hz,
) -> Mapping[str, np.ndarray | float]:
    """Integrate arbitrary source-state event rates through K.

    This is the phase-space-generic form of Step 1 integration.  No source area,
    local-gap indexing, particle angle, energy, or species assumption appears in
    the integration itself; those belong to the provider that constructs the
    source space and event-rate field.
    """

    validate_kernel_source_space(kernel, source_space)
    event_rate = source_space.validated_event_rate_Hz(source_event_rate_Hz)
    receiver_j = np.asarray(kernel.K_sigma_C_m2_per_event @ event_rate).reshape(-1)
    receiver_current = receiver_j * kernel.receiver_area_m2

    nodal_current = np.zeros(kernel.n_eqs_nodes, dtype=float)
    mask = kernel.assembled_receiver_mask
    if np.any(mask):
        np.add.at(
            nodal_current,
            kernel.receiver_nodes[mask],
            receiver_current[mask],
        )

    return MappingProxyType(
        {
            "nodal_current_A": nodal_current,
            "receiver_current_density_A_m2": receiver_j,
            "receiver_current_A": receiver_current,
            "assembled_receiver_current_A": float(
                np.sum(receiver_current[kernel.assembled_receiver_mask])
            ),
            "unassembled_receiver_current_A": float(
                np.sum(receiver_current[kernel.unassembled_receiver_mask])
            ),
            "net_physical_receiver_current_A": float(np.sum(receiver_current)),
        }
    )


def integrate_source_flux_Hz_m2(
    kernel: SurfaceDepositionKernel,
    source_space: DepositionSourceSpace,
    source_flux_Hz_m2,
) -> Mapping[str, np.ndarray | float]:
    """Compatibility adapter: areal flux -> event rate -> generic K integration."""

    event_rate = source_space.event_rate_from_flux_Hz_m2(source_flux_Hz_m2)
    return integrate_source_event_rate_Hz(
        kernel,
        source_space,
        event_rate.reshape(source_space.source_shape),
    )
