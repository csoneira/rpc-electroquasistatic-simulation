from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import numpy as np
from scipy.sparse import lil_matrix
from scipy.sparse.linalg import spsolve


@dataclass
class Electrostatic2DResult:
    """Solution of the local 2D electrostatic gap problem.

    Coordinates are stored in metres, V in volts and electric-field components
    in V/m. ``spacer_mask`` identifies nodes lying inside the spacer dielectric.
    """

    x_m: np.ndarray
    z_m: np.ndarray
    epsilon_r: np.ndarray
    spacer_mask: np.ndarray
    V: np.ndarray
    Ex_V_m: np.ndarray
    Ez_V_m: np.ndarray
    E_V_m: np.ndarray
    nominal_E_V_m: float
    shape: str


def _harmonic_mean(a: float, b: float) -> float:
    if a <= 0.0 or b <= 0.0:
        raise ValueError("Relative permittivity must be positive.")
    return 2.0 * a * b / (a + b)


def _as_boundary_values(value, x_m: np.ndarray) -> np.ndarray:
    if callable(value):
        out = np.asarray(value(x_m), dtype=float)
    else:
        arr = np.asarray(value, dtype=float)
        if arr.ndim == 0:
            out = np.full_like(x_m, float(arr), dtype=float)
        else:
            out = arr
    if out.shape != x_m.shape:
        raise ValueError(
            f"Boundary-potential profile must have shape {x_m.shape}, got {out.shape}."
        )
    return out


def local_spacer_geometry(
    x_m: np.ndarray,
    z_m: np.ndarray,
    *,
    shape: str,
    gap_m: float,
    epsilon_r_gas: float,
    epsilon_r_spacer: float,
    fishing_line_diameter_m: float | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    """Return ``(epsilon_r, spacer_mask)`` for a local gas-gap cross section.

    ``disk_edge`` is a local representation of one vertical edge of a much wider
    disk spacer.  The edge is at x=0 and the spacer occupies x<=0 throughout the
    gap.  This is equivalent to zooming tightly on one edge of a disk whose
    lateral width is large compared with the local window.

    ``fishing_line`` is a circle centred at x=0, z=gap/2.  By default its
    diameter is exactly the gas-gap thickness, so it touches both glass faces.
    """

    X, Z = np.meshgrid(x_m, z_m)
    if shape == "disk_edge":
        mask = X <= 0.0
    elif shape == "fishing_line":
        diameter = gap_m if fishing_line_diameter_m is None else fishing_line_diameter_m
        radius = 0.5 * diameter
        mask = X**2 + (Z - 0.5 * gap_m) ** 2 <= radius**2
    else:
        raise ValueError("shape must be 'disk_edge' or 'fishing_line'")

    eps = np.full_like(X, float(epsilon_r_gas), dtype=float)
    eps[mask] = float(epsilon_r_spacer)
    return eps, mask


def solve_local_gap_2d(
    *,
    shape: str,
    gap_mm: float,
    voltage_V: float,
    epsilon_r_gas: float = 1.0,
    epsilon_r_spacer: float = 3.2,
    x_halfwidth_mm: float = 0.75,
    dx_mm: float = 0.005,
    dz_mm: float = 0.0025,
    fishing_line_diameter_mm: float | None = None,
    bottom_potential_V: float | np.ndarray | Callable[[np.ndarray], np.ndarray] = 0.0,
    top_potential_V: float | np.ndarray | Callable[[np.ndarray], np.ndarray] | None = None,
) -> Electrostatic2DResult:
    """Solve ``div(epsilon grad(V)) = 0`` on a true 2D x-z grid.

    The top and bottom glass-facing surfaces are Dirichlet boundaries.  The left
    and right boundaries use zero normal derivative (electrically remote side
    boundaries).  ``bottom_potential_V`` and ``top_potential_V`` may be scalars,
    arrays sampled at the x grid, or callables; this is the hook used later to
    couple the local solver to surface-potential profiles from the distributed-RC
    model.
    """

    gap_m = float(gap_mm) * 1e-3
    x_half_m = float(x_halfwidth_mm) * 1e-3
    dx_m_req = float(dx_mm) * 1e-3
    dz_m_req = float(dz_mm) * 1e-3
    if gap_m <= 0 or x_half_m <= 0 or dx_m_req <= 0 or dz_m_req <= 0:
        raise ValueError("Gap and grid dimensions must be positive.")

    nx = int(np.ceil((2.0 * x_half_m) / dx_m_req)) + 1
    nz = int(np.ceil(gap_m / dz_m_req)) + 1
    # Exact endpoints; actual spacing is therefore never coarser than requested.
    x_m = np.linspace(-x_half_m, x_half_m, nx)
    z_m = np.linspace(0.0, gap_m, nz)
    dx_m = float(x_m[1] - x_m[0])
    dz_m = float(z_m[1] - z_m[0])

    eps_r, spacer_mask = local_spacer_geometry(
        x_m,
        z_m,
        shape=shape,
        gap_m=gap_m,
        epsilon_r_gas=epsilon_r_gas,
        epsilon_r_spacer=epsilon_r_spacer,
        fishing_line_diameter_m=(
            None if fishing_line_diameter_mm is None else float(fishing_line_diameter_mm) * 1e-3
        ),
    )

    bottom = _as_boundary_values(bottom_potential_V, x_m)
    top = _as_boundary_values(voltage_V if top_potential_V is None else top_potential_V, x_m)

    N = nx * nz
    A = lil_matrix((N, N), dtype=float)
    b = np.zeros(N, dtype=float)

    def idx(i: int, j: int) -> int:
        return j * nx + i

    # Node-centred finite-volume discretization. Face permittivities use the
    # harmonic mean, which enforces normal-displacement continuity robustly at
    # gas/spacer interfaces on a Cartesian mesh.
    for j in range(nz):
        for i in range(nx):
            p = idx(i, j)

            if j == 0:
                A[p, p] = 1.0
                b[p] = bottom[i]
                continue
            if j == nz - 1:
                A[p, p] = 1.0
                b[p] = top[i]
                continue
            if i == 0:
                # dV/dx = 0 at the left side.
                A[p, p] = 1.0
                A[p, idx(i + 1, j)] = -1.0
                continue
            if i == nx - 1:
                # dV/dx = 0 at the right side.
                A[p, p] = 1.0
                A[p, idx(i - 1, j)] = -1.0
                continue

            e_p = float(eps_r[j, i])
            e_w = _harmonic_mean(e_p, float(eps_r[j, i - 1]))
            e_e = _harmonic_mean(e_p, float(eps_r[j, i + 1]))
            e_s = _harmonic_mean(e_p, float(eps_r[j - 1, i]))
            e_n = _harmonic_mean(e_p, float(eps_r[j + 1, i]))

            aw = e_w / dx_m**2
            ae = e_e / dx_m**2
            a_s = e_s / dz_m**2
            an = e_n / dz_m**2
            A[p, p] = aw + ae + a_s + an
            A[p, idx(i - 1, j)] = -aw
            A[p, idx(i + 1, j)] = -ae
            A[p, idx(i, j - 1)] = -a_s
            A[p, idx(i, j + 1)] = -an

    V = spsolve(A.tocsr(), b).reshape(nz, nx)

    # np.gradient returns derivatives in axis order (z, x).
    dV_dz, dV_dx = np.gradient(V, z_m, x_m, edge_order=2)
    Ex = -dV_dx
    Ez = -dV_dz
    Emag = np.hypot(Ex, Ez)

    return Electrostatic2DResult(
        x_m=x_m,
        z_m=z_m,
        epsilon_r=eps_r,
        spacer_mask=spacer_mask,
        V=V,
        Ex_V_m=Ex,
        Ez_V_m=Ez,
        E_V_m=Emag,
        nominal_E_V_m=float(voltage_V) / gap_m,
        shape=shape,
    )


def gas_field_statistics(result: Electrostatic2DResult, boundary_margin_nodes: int = 2) -> dict[str, float]:
    """Return basic |E| statistics in the gas, excluding outer grid boundaries."""

    gas = ~result.spacer_mask.copy()
    margin = max(0, int(boundary_margin_nodes))
    if margin:
        gas[:margin, :] = False
        gas[-margin:, :] = False
        gas[:, :margin] = False
        gas[:, -margin:] = False
    values = result.E_V_m[gas]
    return {
        "min_kV_cm": float(np.min(values) / 1e5),
        "max_kV_cm": float(np.max(values) / 1e5),
        "mean_kV_cm": float(np.mean(values) / 1e5),
        "median_kV_cm": float(np.median(values) / 1e5),
        "nominal_kV_cm": float(result.nominal_E_V_m / 1e5),
    }
