"""Numerical primitives for conservative physical K projection (output interface).

Overlap construction and validation against actual DOMAIN geometry belong to
the future geometry adapter. These routines operate on explicitly supplied
physical overlap areas, not EQS node indices or a particular mesh format.
"""
from __future__ import annotations

import numpy as np
from scipy.sparse import coo_matrix, csc_matrix, issparse

from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import DepositionError


def _real_array(values, name):
    a = np.asarray(values)
    if a.dtype.kind not in "iuf":
        raise DepositionError(f"{name} must contain real numeric values")
    a = np.array(a, dtype=float, copy=True)
    if not np.all(np.isfinite(a)):
        raise DepositionError(f"{name} must be finite")
    return a


def _areas(values, name):
    a = _real_array(values, name)
    if a.ndim != 1 or a.size == 0 or np.any(a <= 0):
        raise DepositionError(f"{name} must be a nonempty vector of positive areas")
    return a


def _matrix(values, shape, name, *, nonnegative=False):
    if issparse(values):
        raw = coo_matrix(values, copy=True)
        data = _real_array(raw.data, name)
        if nonnegative and np.any(data < 0):
            raise DepositionError(f"{name} must be nonnegative")
        m = coo_matrix((data, (raw.row, raw.col)), shape=raw.shape).tocsc()
    else:
        raw = _real_array(values, name)
        if raw.ndim != 2:
            raise DepositionError(f"{name} must be a matrix")
        if nonnegative and np.any(raw < 0):
            raise DepositionError(f"{name} must be nonnegative")
        m = csc_matrix(raw)
    if m.shape != shape:
        raise DepositionError(f"{name} shape {m.shape} does not match {shape}")
    m.sum_duplicates()
    m.eliminate_zeros()
    if not np.all(np.isfinite(m.data)):
        raise DepositionError(f"{name} contains nonfinite canonical entries")
    return m


def _vector(values, size, name, *, nonnegative=False):
    a = _real_array(values, name)
    if a.shape != (size,):
        raise DepositionError(f"{name} must have shape ({size},)")
    if nonnegative and np.any(a < 0):
        raise DepositionError(f"{name} must be nonnegative")
    return a


def _finite(values, name):
    a = values.data if issparse(values) else values
    if not np.all(np.isfinite(a)):
        raise DepositionError(f"{name} is not finite")
    return values


class ConservativeSurfaceOverlap:
    """Full-coverage physical overlap O[target, input] in m².

    Input and target tessellations must describe the same physical surface
    measure. The caller must establish that geometrically: equal row/column
    area sums alone cannot prove the patch locations or identity. This
    primitive deliberately rejects incomplete coverage rather than rescaling
    it. Only positive-area physical patches belong here; EQS zero-area
    placeholders are introduced separately by receiver/source assembly.
    The input arrays and sparse data are copied; public accessors return copies.
    """

    def __init__(self, overlap_m2, *, input_area_m2, target_area_m2):
        self._input = _areas(input_area_m2, "input areas")
        self._target = _areas(target_area_m2, "target areas")
        self._overlap = _matrix(
            overlap_m2, (self._target.size, self._input.size),
            "overlap areas", nonnegative=True,
        )
        row_area = np.asarray(self._overlap.sum(axis=1)).ravel()
        col_area = np.asarray(self._overlap.sum(axis=0)).ravel()
        # A relative criterion with no absolute area floor: very small
        # physical patches cannot disappear under a macroscopic tolerance.
        if (not np.allclose(row_area, self._target, rtol=1e-12, atol=0)
                or not np.allclose(col_area, self._input, rtol=1e-12, atol=0)):
            raise DepositionError("overlap does not cover both physical tessellations")
        coo = self._overlap.tocoo()
        weights = coo.data / self._target[coo.row]
        self._transfer = csc_matrix((weights, (coo.row, coo.col)), shape=coo.shape)

    @property
    def input_area_m2(self):
        return self._input.copy()

    @property
    def target_area_m2(self):
        return self._target.copy()

    def density_transfer(self):
        """T = diag(target areas)^(-1) O, dimensionless."""
        return self._transfer.copy()

    def input_event_rates_Hz(self, target_flux_Hz_m2):
        """Integrate target-piecewise-constant flux over each input patch."""
        flux = _vector(target_flux_Hz_m2, self._target.size, "target flux",
                       nonnegative=True)
        return _finite(self._overlap.T @ flux, "input event rates")

    def project_density(self, input_density):
        """Area-weighted projection of an input-piecewise-constant density."""
        density = _vector(input_density, self._input.size, "input density")
        return _finite(self._transfer @ density, "projected density")

    def local_kernel_density(self, charge_C_per_event):
        """Exact lateral-delta K for one aligned planar receiving role.

        Both tessellations use the same planar area measure. Charge is
        piecewise constant on input/source patches; the target tessellation
        represents receivers. Species/role sign is included in charge.
        For curved surfaces with different source/receiver area measures,
        this shortcut is not the appropriate physical mapping.
        """
        q = _vector(charge_C_per_event, self._input.size, "local charge")
        coo = self._transfer.tocoo()
        with np.errstate(over="ignore", invalid="ignore"):
            values = coo.data * (q[coo.col] / self._input[coo.col])
        k = csc_matrix((values, (coo.row, coo.col)), shape=coo.shape)
        k.eliminate_zeros()
        return _finite(k, "local K density")

    def local_receiver_current_A(self, charge_C_per_event, input_flux_Hz_m2):
        """Exact local action O @ (q * Phi), without materializing K.

        Both q and Phi are piecewise constant on input/source patches.
        Multiple species or receiving roles are handled separately.
        """
        q = _vector(charge_C_per_event, self._input.size, "local charge")
        flux = _vector(input_flux_Hz_m2, self._input.size, "input flux",
                       nonnegative=True)
        with np.errstate(over="ignore", invalid="ignore"):
            current = self._overlap @ (q * flux)
        return _finite(current, "local receiver current")


def project_kernel_density(K_sigma_C_m2_per_event, *, receiver, source):
    """Project a finite-resolution, cell-pair-constant physical K.

    K_target = T_receiver K_input T_source.T. This is not a reconstruction
    of a singular delta: use the analytic local mapping for a known delta.
    Apply independently to each signed species component.
    """
    k = _matrix(K_sigma_C_m2_per_event,
                (receiver._input.size, source._input.size), "K density")
    out = (receiver._transfer @ k @ source._transfer.T).tocsc()
    out.eliminate_zeros()
    return _finite(out, "projected K density")


def receiver_current_from_input_rates_A(K_sigma_C_m2_per_event, *,
                                        receiver, input_event_rate_Hz):
    """Integrate physical K with already resolved source event rates.

    O_receiver K_input rates gives target receiver current [A] directly.
    This avoids replacing nonuniform flux by an independently averaged flux
    when its correlation with the source-resolved K matters.
    """
    rates = _real_array(input_event_rate_Hz, "input event rates")
    if rates.ndim != 1 or np.any(rates < 0):
        raise DepositionError("input event rates must be a nonnegative vector")
    k = _matrix(K_sigma_C_m2_per_event,
                (receiver._input.size, rates.size), "K density")
    out = receiver._overlap @ (k @ rates)
    return _finite(out, "receiver current")
