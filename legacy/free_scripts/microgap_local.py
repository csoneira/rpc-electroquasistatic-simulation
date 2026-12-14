from __future__ import annotations

"""Local electrostatic solver for circular fishing-line spacers and microgaps.

This module isolates the geometric dielectric-field perturbation created by a
circular fishing-line spacer inside a gas gap.  ``microgap_m > 0`` represents a
line tangent to the lower surface with a residual gas clearance to the upper
surface.  ``microgap_m == 0`` represents the corresponding full-contact line,
with diameter equal to the gas-gap thickness.  The two gas-facing surfaces are
held at prescribed potentials; bulk resistive rate loading is outside this
local model.

The solved quantity is the nodal potential V(x,z), from

    div(epsilon_r grad V) = 0,

with fixed top/bottom potentials and zero-normal-flux lateral boundaries.
"""

from dataclasses import dataclass

import numpy as np
from scipy.sparse import csr_matrix, lil_matrix
from scipy.sparse.linalg import spsolve


@dataclass(frozen=True)
class MicrogapSpec:
    domain_width_m: float = 1.5e-3
    gap_m: float = 0.25e-3
    microgap_m: float = 25e-6
    voltage_V: float = 3000.0
    epsilon_r_gas: float = 1.0
    epsilon_r_spacer: float = 3.2
    mesh_step_m: float = 2.5e-6

    @property
    def spacer_diameter_m(self) -> float:
        return self.gap_m - self.microgap_m

    @property
    def nominal_field_V_m(self) -> float:
        return self.voltage_V / self.gap_m

    def validate(self) -> None:
        if self.domain_width_m <= 0 or self.gap_m <= 0 or self.mesh_step_m <= 0:
            raise ValueError("domain, gap and mesh step must be positive")
        if not 0 <= self.microgap_m < self.gap_m:
            raise ValueError("microgap must lie between zero (inclusive) and the gas gap")
        if self.epsilon_r_gas <= 0 or self.epsilon_r_spacer <= 0:
            raise ValueError("relative permittivities must be positive")


def _harmonic(a: float, b: float) -> float:
    return 2.0 * a * b / (a + b)


def solve_fishing_line_microgap(spec: MicrogapSpec) -> dict[str, np.ndarray | float]:
    """Solve one circular fishing line in the local gas-gap domain.

    The spacer diameter is ``gap - microgap``.  Its circular cross-section is
    tangent to z=0.  For ``microgap > 0`` this leaves the requested gas
    clearance to z=gap; for ``microgap == 0`` the line bridges the gap and is
    tangent to both surfaces.
    """
    spec.validate()

    nx = int(round(spec.domain_width_m / spec.mesh_step_m)) + 1
    nz = int(round(spec.gap_m / spec.mesh_step_m)) + 1
    x = np.linspace(0.0, spec.domain_width_m, nx)
    z = np.linspace(0.0, spec.gap_m, nz)
    dx = float(x[1] - x[0])
    dz = float(z[1] - z[0])
    X, Z = np.meshgrid(x, z)

    radius = 0.5 * spec.spacer_diameter_m
    xc = 0.5 * spec.domain_width_m
    zc = radius
    spacer = (X - xc) ** 2 + (Z - zc) ** 2 <= radius**2
    eps = np.where(spacer, spec.epsilon_r_spacer, spec.epsilon_r_gas)

    n = nx * nz
    A = lil_matrix((n, n), dtype=float)
    rhs = np.zeros(n, dtype=float)

    def node(j: int, i: int) -> int:
        return j * nx + i

    for j in range(nz):
        for i in range(nx):
            p = node(j, i)
            if j == 0:
                A[p, p] = 1.0
                continue
            if j == nz - 1:
                A[p, p] = 1.0
                rhs[p] = spec.voltage_V
                continue

            diag = 0.0
            if i > 0:
                c = _harmonic(float(eps[j, i]), float(eps[j, i - 1])) / dx**2
                A[p, node(j, i - 1)] = -c
                diag += c
            if i < nx - 1:
                c = _harmonic(float(eps[j, i]), float(eps[j, i + 1])) / dx**2
                A[p, node(j, i + 1)] = -c
                diag += c

            c = _harmonic(float(eps[j, i]), float(eps[j - 1, i])) / dz**2
            A[p, node(j - 1, i)] = -c
            diag += c
            c = _harmonic(float(eps[j, i]), float(eps[j + 1, i])) / dz**2
            A[p, node(j + 1, i)] = -c
            diag += c
            A[p, p] = diag

    V = spsolve(csr_matrix(A), rhs).reshape(nz, nx)
    dV_dz, dV_dx = np.gradient(V, dz, dx, edge_order=2)
    Ex = -dV_dx
    Ez = -dV_dz
    E = np.hypot(Ex, Ez)

    return {
        "x_m": x,
        "z_m": z,
        "V_V": V,
        "Ex_V_m": Ex,
        "Ez_V_m": Ez,
        "E_V_m": E,
        "spacer_mask": spacer,
        "spacer_center_x_m": xc,
        "spacer_center_z_m": zc,
        "spacer_radius_m": radius,
        "nominal_field_V_m": spec.nominal_field_V_m,
    }


def centerline_microgap_statistics(solution: dict, spec: MicrogapSpec) -> dict[str, float]:
    """Return robust statistics inside the residual gas clearance above the line."""
    if spec.microgap_m <= 0:
        raise ValueError("centerline microgap statistics require microgap_m > 0")
    x = np.asarray(solution["x_m"])
    z = np.asarray(solution["z_m"])
    E = np.asarray(solution["E_V_m"])
    ic = int(np.argmin(np.abs(x - 0.5 * spec.domain_width_m)))
    top_of_line = spec.gap_m - spec.microgap_m
    mask = (z > top_of_line + 0.1 * spec.mesh_step_m) & (
        z < spec.gap_m - 0.1 * spec.mesh_step_m
    )
    values = E[mask, ic]
    return {
        "mean_E_V_m": float(np.mean(values)),
        "max_E_V_m": float(np.max(values)),
        "mean_E_over_E0": float(np.mean(values) / spec.nominal_field_V_m),
        "max_E_over_E0": float(np.max(values) / spec.nominal_field_V_m),
    }


def series_center_estimate_E_V_m(spec: MicrogapSpec) -> float:
    """1D dielectric-series estimate through spacer center and gas clearance."""
    d = spec.spacer_diameter_m
    return spec.voltage_V / (
        spec.microgap_m + d * spec.epsilon_r_gas / spec.epsilon_r_spacer
    )
