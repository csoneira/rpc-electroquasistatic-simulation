from __future__ import annotations

"""One-way equilibrium electrostatic-to-beam post-processing utilities."""

from dataclasses import dataclass

import numpy as np
from scipy.integrate import trapezoid
from scipy.sparse import lil_matrix
from scipy.sparse.linalg import spsolve

from mrpc_sim.shared.physics import EPS0


@dataclass(frozen=True)
class BeamSolution:
    x_m: np.ndarray
    deflection_m: np.ndarray
    rotation_rad: np.ndarray
    support_reactions_N: np.ndarray
    integrated_load_N: float


def maxwell_quantities_pa(
    ex_v_m: np.ndarray,
    ez_v_m: np.ndarray,
    epsilon_r: float | np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return scalar energy density, z-normal stress, and x-z shear stress.

    The normal component is ``T_zz = eps/2 * (Ez**2 - Ex**2)`` and the shear
    component is ``T_xz = eps * Ex * Ez``. All returned quantities are in Pa.
    """

    ex = np.asarray(ex_v_m, dtype=float)
    ez = np.asarray(ez_v_m, dtype=float)
    if ex.shape != ez.shape:
        raise ValueError("Ex and Ez must have the same shape")
    relative_permittivity = np.asarray(epsilon_r, dtype=float)
    if np.any(relative_permittivity <= 0.0):
        raise ValueError("relative permittivity must be positive")
    epsilon = EPS0 * relative_permittivity
    scalar = 0.5 * epsilon * (ex**2 + ez**2)
    normal = 0.5 * epsilon * (ez**2 - ex**2)
    shear = epsilon * ex * ez
    return scalar, normal, shear


def gaussian_regularize_profile(
    x_m: np.ndarray,
    values: np.ndarray,
    cell_widths_m: np.ndarray,
    sigma_m: float,
    preserve_between_m: tuple[float, float] | None = None,
) -> np.ndarray:
    """Gaussian-average a cell profile and preserve its selected integral.

    Non-finite values represent non-gas/contact cells and enter the average as
    zero traction. The result is rescaled so smoothing does not change the
    integrated force over the mechanical span.
    """

    x = np.asarray(x_m, dtype=float)
    values = np.asarray(values, dtype=float)
    widths = np.asarray(cell_widths_m, dtype=float)
    if x.ndim != 1 or values.shape != x.shape or widths.shape != x.shape:
        raise ValueError("x, values, and cell widths must be equal 1D arrays")
    if sigma_m <= 0.0:
        raise ValueError("regularization sigma must be positive")
    filled = np.where(np.isfinite(values), values, 0.0)
    distance = x[:, None] - x[None, :]
    weights = np.exp(-0.5 * (distance / sigma_m) ** 2) * widths[None, :]
    regularized = (weights @ filled) / np.sum(weights, axis=1)

    if preserve_between_m is None:
        selected = np.ones_like(x, dtype=bool)
    else:
        left, right = preserve_between_m
        selected = (x >= left) & (x <= right)
    raw_integral = float(np.sum(filled[selected] * widths[selected]))
    smooth_integral = float(np.sum(regularized[selected] * widths[selected]))
    if abs(smooth_integral) > np.finfo(float).tiny:
        regularized *= raw_integral / smooth_integral
    return regularized


def solve_simply_supported_beam(
    x_m: np.ndarray,
    line_load_n_m: np.ndarray,
    youngs_modulus_pa: float,
    width_m: float,
    thickness_m: float,
    *,
    shear_modulus_pa: float | None = None,
    shear_correction_factor: float = 5.0 / 6.0,
) -> BeamSolution:
    """Solve a variable-load simply supported beam with 2-node elements.

    When ``shear_modulus_pa`` is omitted, the Euler--Bernoulli element is used.
    Supplying it activates the locking-free standard Timoshenko stiffness.
    Positive load and deflection point toward the gas gap.
    """

    x = np.asarray(x_m, dtype=float)
    load = np.asarray(line_load_n_m, dtype=float)
    if x.ndim != 1 or load.shape != x.shape or len(x) < 3:
        raise ValueError("beam x/load must be equal 1D arrays with at least 3 nodes")
    if np.any(np.diff(x) <= 0.0):
        raise ValueError("beam coordinates must increase strictly")
    if not np.isfinite(load).all():
        raise ValueError("beam load must be finite")
    E = float(youngs_modulus_pa)
    width = float(width_m)
    thickness = float(thickness_m)
    if E <= 0.0 or width <= 0.0 or thickness <= 0.0:
        raise ValueError("beam material and section dimensions must be positive")
    area = width * thickness
    inertia = width * thickness**3 / 12.0
    use_shear = shear_modulus_pa is not None
    if use_shear:
        G = float(shear_modulus_pa)
        kappa = float(shear_correction_factor)
        if G <= 0.0 or kappa <= 0.0:
            raise ValueError("Timoshenko shear parameters must be positive")

    ndof = 2 * len(x)
    stiffness = lil_matrix((ndof, ndof), dtype=float)
    forces = np.zeros(ndof, dtype=float)
    for element in range(len(x) - 1):
        length = float(x[element + 1] - x[element])
        if use_shear:
            phi = 12.0 * E * inertia / (kappa * G * area * length**2)
        else:
            phi = 0.0
        factor = E * inertia / (length**3 * (1.0 + phi))
        local_k = factor * np.asarray(
            [
                [12.0, 6.0 * length, -12.0, 6.0 * length],
                [
                    6.0 * length,
                    (4.0 + phi) * length**2,
                    -6.0 * length,
                    (2.0 - phi) * length**2,
                ],
                [-12.0, -6.0 * length, 12.0, -6.0 * length],
                [
                    6.0 * length,
                    (2.0 - phi) * length**2,
                    -6.0 * length,
                    (4.0 + phi) * length**2,
                ],
            ]
        )
        q_average = 0.5 * (load[element] + load[element + 1])
        local_f = q_average * np.asarray(
            [length / 2.0, length**2 / 12.0, length / 2.0, -length**2 / 12.0]
        )
        dofs = np.asarray(
            [2 * element, 2 * element + 1, 2 * element + 2, 2 * element + 3]
        )
        for local_row, global_row in enumerate(dofs):
            forces[global_row] += local_f[local_row]
            for local_col, global_col in enumerate(dofs):
                stiffness[global_row, global_col] += local_k[local_row, local_col]

    stiffness = stiffness.tocsr()
    fixed = np.asarray([0, 2 * (len(x) - 1)], dtype=int)
    free = np.setdiff1d(np.arange(ndof), fixed)
    displacement = np.zeros(ndof, dtype=float)
    displacement[free] = spsolve(stiffness[free][:, free], forces[free])
    residual = stiffness @ displacement - forces
    integrated_load = float(trapezoid(load, x))
    return BeamSolution(
        x_m=x,
        deflection_m=displacement[0::2],
        rotation_rad=displacement[1::2],
        support_reactions_N=-np.asarray(residual[fixed]),
        integrated_load_N=integrated_load,
    )
