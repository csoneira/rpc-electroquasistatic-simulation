from __future__ import annotations

"""Validation-only layered-glass extension of the canonical nodal EQS model.

The production :class:`RPC2DNodalTemporal` assumes a single glass thickness and
bulk resistivity for every plate. Several literature validation chambers do
not: Liu et al. use thin high-resistivity outer plates with thicker
low-resistivity inner plates. This module keeps the production capacitance,
conductance, source, Newton and reaction-current machinery unchanged while
allowing the z stack to assign thickness and resistivity plate by plate.

It is deliberately narrow in scope. It is not a second field solver and it
must not be described as FEM. It subclasses the same nodal finite-volume /
distributed-network EQS implementation used elsewhere in the repository.
"""

import numpy as np

from .model2d_nodal import (
    REGION_GAS,
    REGION_GLASS,
    REGION_SPACER,
    RPC2DNodalTemporal,
)


def layered_stack_z_nodes_m(
    plate_thicknesses_mm,
    gap_mm: float,
) -> np.ndarray:
    """Return exact material-interface z nodes for a uniform-gap layered stack.

    One finite-volume element is used through each homogeneous glass or gas
    layer. For a planar validation this is sufficient: the potential is linear
    inside each homogeneous layer and every physical material interface remains
    an explicit node.
    """

    plates = np.asarray(plate_thicknesses_mm, dtype=float)
    gap = float(gap_mm)
    if plates.ndim != 1 or len(plates) < 2:
        raise ValueError("plate_thicknesses_mm must contain at least two plates")
    if not np.isfinite(plates).all() or np.any(plates <= 0.0):
        raise ValueError("all plate thicknesses must be finite and positive")
    if not np.isfinite(gap) or gap <= 0.0:
        raise ValueError("gap_mm must be finite and positive")

    z_mm = [0.0]
    z = 0.0
    for plate_index, thickness in enumerate(plates):
        z += float(thickness)
        z_mm.append(z)
        if plate_index < len(plates) - 1:
            z += gap
            z_mm.append(z)
    return np.asarray(z_mm, dtype=float) * 1e-3


def stack_resistance_area_ohm_cm2(
    plate_thicknesses_mm,
    plate_rho_ohm_cm,
) -> float:
    """Return sum(rho_i * d_i), the planar DC resistance-area product."""

    thickness = np.asarray(plate_thicknesses_mm, dtype=float)
    rho = np.asarray(plate_rho_ohm_cm, dtype=float)
    if thickness.shape != rho.shape or thickness.ndim != 1:
        raise ValueError("plate thickness and resistivity arrays must have equal 1-D shape")
    if (
        not np.isfinite(thickness).all()
        or not np.isfinite(rho).all()
        or np.any(thickness <= 0.0)
        or np.any(rho <= 0.0)
    ):
        raise ValueError("plate thicknesses and resistivities must be finite and positive")
    return float(np.sum(rho * thickness * 0.1))  # mm -> cm


class LayeredGlassRPC2DNodalTemporal(RPC2DNodalTemporal):
    """Canonical EQS machinery with plate-specific glass thickness and rho.

    Only the z material map differs from ``RPC2DNodalTemporal``. The sparse
    C/G assembly, nonlinear source ``j = Phi*q_dep(E)``, implicit Newton solve,
    Dirichlet boundaries, and reaction-current diagnostics are inherited from
    the production implementation.
    """

    def __init__(
        self,
        x_nodes_m,
        z_nodes_m,
        layout: str,
        spacer_shape: str,
        plate_thicknesses_mm,
        plate_rho_ohm_cm,
        flux_Hz_cm2: float,
        cfg: dict,
    ):
        n_gaps = int(cfg["geometry"]["n_gaps"])
        n_plates = n_gaps + 1
        thickness = np.asarray(plate_thicknesses_mm, dtype=float)
        rho_cm = np.asarray(plate_rho_ohm_cm, dtype=float)
        if thickness.shape != (n_plates,):
            raise ValueError(
                f"plate_thicknesses_mm must contain {n_plates} values for {n_gaps} gaps"
            )
        if rho_cm.shape != (n_plates,):
            raise ValueError(
                f"plate_rho_ohm_cm must contain {n_plates} values for {n_gaps} gaps"
            )
        if (
            not np.isfinite(thickness).all()
            or not np.isfinite(rho_cm).all()
            or np.any(thickness <= 0.0)
            or np.any(rho_cm <= 0.0)
        ):
            raise ValueError("plate thicknesses and resistivities must be finite and positive")

        self.plate_thicknesses_m = thickness * 1e-3
        self.plate_rho_ohm_m = rho_cm / 100.0

        # The scalar rho argument is retained only because it is part of the
        # parent constructor signature. Our overridden material-map builder
        # uses ``plate_rho_ohm_m`` for every glass element.
        super().__init__(
            x_nodes_m,
            z_nodes_m,
            layout,
            spacer_shape,
            float(self.plate_rho_ohm_m[0]),
            flux_Hz_cm2,
            cfg,
        )

    def _layer_and_index(self, z: float) -> tuple[int, int]:
        cursor = 0.0
        for plate_index, thickness in enumerate(self.plate_thicknesses_m):
            if cursor <= z < cursor + thickness:
                return REGION_GLASS, plate_index
            cursor += thickness
            if plate_index < self.n_gaps:
                if cursor <= z < cursor + self.gap:
                    return REGION_GAS, plate_index
                cursor += self.gap
        return REGION_GLASS, self.n_plates - 1

    def _layer_at(self, z):
        region, index = self._layer_and_index(float(z))
        return region, index if region == REGION_GAS else -1

    def _gap_lower_z(self, gap_index: int) -> float:
        return float(
            np.sum(self.plate_thicknesses_m[: gap_index + 1])
            + gap_index * self.gap
        )

    def _build_elements(self):
        xc = 0.5 * (self.x[:-1] + self.x[1:])
        zc = 0.5 * (self.z[:-1] + self.z[1:])
        X, _ = np.meshgrid(xc, zc)
        self.region_elem = np.empty((self.nz - 1, self.nx - 1), np.int8)
        self.gap_index_elem = np.full((self.nz - 1, self.nx - 1), -1, np.int8)
        self.glass_plate_index_elem = np.full(
            (self.nz - 1, self.nx - 1), -1, np.int16
        )
        self.epsr_elem = np.empty_like(X, float)
        self.sigma_elem = np.zeros_like(X, float)

        for j, zz in enumerate(zc):
            region, index = self._layer_and_index(float(zz))
            self.region_elem[j, :] = region
            if region == REGION_GLASS:
                self.glass_plate_index_elem[j, :] = index
                self.epsr_elem[j, :] = self.epsr_glass
                self.sigma_elem[j, :] = 1.0 / self.plate_rho_ohm_m[index]
                continue

            gap = index
            self.gap_index_elem[j, :] = gap
            self.epsr_elem[j, :] = self.epsr_gas
            self.sigma_elem[j, :] = self.sigma_gas

            if self.spacer_shape == "disk":
                spacer = np.zeros_like(xc, dtype=bool)
                for center in self.spacer_centers_by_gap[gap]:
                    spacer |= np.abs(xc - center) <= 0.5 * self.spacer_width
            elif self.spacer_shape == "fishing_line":
                zmid = self._gap_lower_z(gap) + 0.5 * self.gap
                radius = 0.5 * self.fishing_line_diameter
                spacer = np.zeros_like(xc, dtype=bool)
                for center in self.spacer_centers_by_gap[gap]:
                    spacer |= (
                        (xc - center) ** 2 + (zz - zmid) ** 2 <= radius**2
                    )
            else:
                raise ValueError("spacer_shape must be 'disk' or 'fishing_line'")

            self.region_elem[j, spacer] = REGION_SPACER
            self.gap_index_elem[j, spacer] = -1
            self.epsr_elem[j, spacer] = self.epsr_spacer
            self.sigma_elem[j, spacer] = self.sigma_spacer

        self.gas_elem = self.region_elem == REGION_GAS
        self.spacer_elem = self.region_elem == REGION_SPACER
        self.elem_area = self.dz[:, None] * self.dx[None, :]

    def _identify_interface_rows(self):
        lowers = []
        uppers = []
        cursor = 0.0
        for gap_index in range(self.n_gaps):
            cursor += self.plate_thicknesses_m[gap_index]
            lo = int(np.argmin(np.abs(self.z - cursor)))
            if abs(self.z[lo] - cursor) > 1e-10:
                raise ValueError("z mesh missing lower gap interface")
            lowers.append(lo)

            cursor += self.gap
            hi = int(np.argmin(np.abs(self.z - cursor)))
            if abs(self.z[hi] - cursor) > 1e-10:
                raise ValueError("z mesh missing upper gap interface")
            uppers.append(hi)

        self.lower_interface_rows = np.asarray(lowers)
        self.upper_interface_rows = np.asarray(uppers)

        blocked = np.zeros((self.n_gaps, self.nx), bool)
        for gap, centers in enumerate(self.spacer_centers_by_gap):
            if self.spacer_shape == "disk":
                for center in centers:
                    blocked[gap] |= (
                        np.abs(self.x - center)
                        <= 0.5 * self.spacer_width + 1e-15
                    )
            elif self.spacer_shape == "fishing_line":
                for center in centers:
                    blocked[gap] |= (
                        np.abs(self.x - center)
                        <= 0.5 * self.fishing_line_diameter + 1e-15
                    )
            else:
                raise ValueError("spacer_shape must be 'disk' or 'fishing_line'")
        self.blocked_columns = blocked
