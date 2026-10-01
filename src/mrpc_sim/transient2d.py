from __future__ import annotations

"""Legacy cell-centered temporal-2D prototype.

This module is retained as a tested historical/regression implementation.  The
canonical temporal pipeline is the nodal full-stack model in
``model2d_nodal.py`` driven by ``runner2d_nodal_adaptive.py``.  Production
workflows must not select this implementation implicitly.
"""

from dataclasses import dataclass

import numpy as np
from scipy.sparse import coo_matrix, csr_matrix
from scipy.sparse.linalg import spsolve

from .physics import EPS0
from .rate_loading import current_density_A_cm2


def _subdivide_critical_intervals(critical_mm, target_spacing):
    edges = [float(critical_mm[0])]
    for left, right in zip(critical_mm[:-1], critical_mm[1:]):
        midpoint = 0.5 * (left + right)
        target = float(target_spacing(midpoint))
        n_cells = max(1, int(np.ceil((right - left) / target - 1e-12)))
        edges.extend(np.linspace(left, right, n_cells + 1)[1:])
    return np.asarray(edges, dtype=float)


def spacer_centers_mm(cfg: dict, layout: str) -> np.ndarray:
    g = cfg["geometry"]
    n_gaps = int(g["n_gaps"])
    center = 0.5 * float(g["domain_mm"])
    if layout == "aligned":
        offsets = np.full(n_gaps, float(g["aligned_offset_mm"]))
    elif layout == "staggered":
        offsets = np.asarray(g["stagger_offsets_mm"], dtype=float)
    else:
        raise ValueError("layout must be 'aligned' or 'staggered'")
    return center + offsets


def build_transient2d_x_edges(cfg: dict, layout: str, spacer_shape: str) -> np.ndarray:
    """Static nonuniform x mesh, refined at spacer boundaries only.

    The same mesh is used for the complete time integration. Physics is not
    split into local/global regions; only spatial resolution changes.
    """

    g = cfg["geometry"]
    m = cfg["transient2d"]["mesh"]
    domain = float(g["domain_mm"])
    centers = spacer_centers_mm(cfg, layout)

    if spacer_shape == "disk":
        halfwidth = 0.5 * float(g["spacer_width_mm"])
        features = np.unique(np.r_[centers - halfwidth, centers + halfwidth])
    elif spacer_shape == "fishing_line":
        features = np.unique(centers)
    else:
        raise ValueError("spacer_shape must be 'disk' or 'fishing_line'")

    fine = float(m["fine_dx_mm"])
    medium = float(m["medium_dx_mm"])
    coarse = float(m["coarse_dx_mm"])
    fine_hw = float(m["fine_halfwidth_mm"])
    medium_hw = float(m["medium_halfwidth_mm"])

    critical = {0.0, domain}
    for x0 in features:
        for offset in (-medium_hw, -fine_hw, 0.0, fine_hw, medium_hw):
            x = float(x0 + offset)
            if 0.0 < x < domain:
                critical.add(x)
    critical = sorted(critical)

    def target(x_mm):
        distance = float(np.min(np.abs(features - x_mm)))
        if distance <= fine_hw:
            return fine
        if distance <= medium_hw:
            return medium
        return coarse

    return _subdivide_critical_intervals(critical, target) * 1e-3


def build_transient2d_z_edges(cfg: dict) -> np.ndarray:
    """Nonuniform z mesh with fine gas gaps and coarser glass volumes."""

    g = cfg["geometry"]
    m = cfg["transient2d"]["mesh"]
    n_gaps = int(g["n_gaps"])
    gap = float(g["gap_mm"])
    glass = float(g["glass_thickness_mm"])
    gap_dz = float(m["gap_dz_mm"])
    glass_dz = float(m["glass_dz_mm"])

    edges = [0.0]
    z = 0.0
    for plate in range(n_gaps + 1):
        n = max(1, int(np.ceil(glass / glass_dz - 1e-12)))
        edges.extend(np.linspace(z, z + glass, n + 1)[1:])
        z += glass
        if plate < n_gaps:
            n = max(1, int(np.ceil(gap / gap_dz - 1e-12)))
            edges.extend(np.linspace(z, z + gap, n + 1)[1:])
            z += gap
    return np.asarray(edges, dtype=float) * 1e-3


def _harmonic_array(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    denominator = a + b
    out = np.zeros_like(denominator, dtype=float)
    good = (a > 0.0) & (b > 0.0) & (denominator > 0.0)
    out[good] = 2.0 * a[good] * b[good] / denominator[good]
    return out


@dataclass
class RPC2DTransient:
    """Full-stack 2D electroquasistatic MRPC model.

    A single equation and a single time integrator are used over the complete
    x-z detector cross section for every operating case:

        div(sigma(E, x, z) grad(V)
            + epsilon(x, z) d/dt grad(V)) = 0

    Glass conduction, gas displacement current, spacer dielectric response and
    field-dependent avalanche conduction therefore coexist in one sparse system.
    The mesh is static in time and is only spatially refined near spacer
    boundaries.
    """

    cfg: dict
    layout: str
    spacer_shape: str
    rho_ohm_m: float
    flux_Hz_cm2: float

    def __post_init__(self):
        self.x_edges = build_transient2d_x_edges(
            self.cfg, self.layout, self.spacer_shape
        )
        self.z_edges = build_transient2d_z_edges(self.cfg)
        self.x = 0.5 * (self.x_edges[:-1] + self.x_edges[1:])
        self.z = 0.5 * (self.z_edges[:-1] + self.z_edges[1:])
        self.dx = np.diff(self.x_edges)
        self.dz = np.diff(self.z_edges)
        self.nx = len(self.x)
        self.nz = len(self.z)
        self.N = self.nx * self.nz

        g = self.cfg["geometry"]
        e = self.cfg["electrical"]
        self.n_gaps = int(g["n_gaps"])
        self.gap_m = float(g["gap_mm"]) * 1e-3
        self.glass_m = float(g["glass_thickness_mm"]) * 1e-3
        self.V_per_gap = float(e["voltage_per_gap_V"])
        self.V_HV = self.n_gaps * self.V_per_gap
        self.E0 = self.V_per_gap / self.gap_m

        self._build_material_maps()
        self.K_eps, self.g_eps = self._assemble_operator(EPS0 * self.epsilon_r)
        self.K_glass, self.g_glass = self._assemble_operator(self.sigma_glass)

    def _build_material_maps(self):
        g = self.cfg["geometry"]
        e = self.cfg["electrical"]
        t2 = self.cfg["transient2d"]
        X, Z = np.meshgrid(self.x, self.z)

        # material: 0=glass, 1=gas, 2=spacer
        material = np.zeros((self.nz, self.nx), dtype=np.int8)
        gap_index = np.full((self.nz, self.nx), -1, dtype=np.int8)
        gap_bounds = []

        z0 = 0.0
        for plate in range(self.n_gaps + 1):
            z0 += self.glass_m
            if plate < self.n_gaps:
                lower = z0
                upper = z0 + self.gap_m
                in_gap = (Z >= lower) & (Z < upper)
                material[in_gap] = 1
                gap_index[in_gap] = plate
                gap_bounds.append((lower, upper))
                z0 = upper

        centers = spacer_centers_mm(self.cfg, self.layout) * 1e-3
        for gap, (lower, upper) in enumerate(gap_bounds):
            xc = centers[gap]
            if self.spacer_shape == "disk":
                halfwidth = 0.5 * float(g["spacer_width_mm"]) * 1e-3
                spacer = (
                    (np.abs(X - xc) <= halfwidth)
                    & (Z >= lower)
                    & (Z < upper)
                )
            elif self.spacer_shape == "fishing_line":
                radius = 0.5 * float(t2["fishing_line_diameter_mm"]) * 1e-3
                zc = 0.5 * (lower + upper)
                spacer = (
                    ((X - xc) ** 2 + (Z - zc) ** 2 <= radius**2)
                    & (Z >= lower)
                    & (Z < upper)
                )
            else:
                raise ValueError("spacer_shape must be 'disk' or 'fishing_line'")
            material[spacer] = 2
            gap_index[spacer] = -1

        self.material = material
        self.gap_index = gap_index
        self.glass_mask = material == 0
        self.gas_mask = material == 1
        self.spacer_mask = material == 2
        self.epsilon_r = np.where(
            self.glass_mask,
            float(e["epsilon_r_glass"]),
            np.where(
                self.spacer_mask,
                float(e["epsilon_r_spacer"]),
                float(e["epsilon_r_gas"]),
            ),
        )
        self.sigma_glass = np.where(
            self.glass_mask, 1.0 / self.rho_ohm_m, 0.0
        )
        self.cell_area = self.dz[:, None] * self.dx[None, :]

    def _assemble_operator(
        self, coefficient: np.ndarray
    ) -> tuple[csr_matrix, np.ndarray]:
        """Assemble a conservative cell-centred finite-volume operator.

        Side boundaries have zero normal flux. The two external electrode faces
        are fixed at 0 V and V_HV. g is the Dirichlet contribution such that a
        steady problem is K @ V = g.
        """

        k = np.asarray(coefficient, dtype=float)
        if k.shape != (self.nz, self.nx):
            raise ValueError(
                f"coefficient shape must be {(self.nz, self.nx)}"
            )

        index = np.arange(self.N, dtype=int).reshape(self.nz, self.nx)
        diagonal = np.zeros(self.N, dtype=float)
        rows = []
        cols = []
        values = []

        if self.nx > 1:
            k_face = _harmonic_array(k[:, :-1], k[:, 1:])
            a = (
                k_face
                * self.dz[:, None]
                / (self.x[1:] - self.x[:-1])[None, :]
            )
            p = index[:, :-1].ravel()
            q = index[:, 1:].ravel()
            av = a.ravel()
            np.add.at(diagonal, p, av)
            np.add.at(diagonal, q, av)
            rows.extend((p, q))
            cols.extend((q, p))
            values.extend((-av, -av))

        if self.nz > 1:
            k_face = _harmonic_array(k[:-1, :], k[1:, :])
            a = (
                k_face
                * self.dx[None, :]
                / (self.z[1:] - self.z[:-1])[:, None]
            )
            p = index[:-1, :].ravel()
            q = index[1:, :].ravel()
            av = a.ravel()
            np.add.at(diagonal, p, av)
            np.add.at(diagonal, q, av)
            rows.extend((p, q))
            cols.extend((q, p))
            values.extend((-av, -av))

        bottom_a = k[0, :] * self.dx / (0.5 * self.dz[0])
        top_a = k[-1, :] * self.dx / (0.5 * self.dz[-1])
        bottom_index = index[0, :].ravel()
        top_index = index[-1, :].ravel()
        np.add.at(diagonal, bottom_index, bottom_a)
        np.add.at(diagonal, top_index, top_a)

        g = np.zeros(self.N, dtype=float)
        # Bottom potential is zero, so only the top contributes to g.
        g[top_index] += top_a * self.V_HV

        diag_index = np.arange(self.N, dtype=int)
        rows.append(diag_index)
        cols.append(diag_index)
        values.append(diagonal)

        matrix = coo_matrix(
            (
                np.concatenate(values),
                (np.concatenate(rows), np.concatenate(cols)),
            ),
            shape=(self.N, self.N),
        ).tocsr()
        return matrix, g

    def initial_state(self) -> np.ndarray:
        """Purely capacitive HV-step initial condition."""
        return np.asarray(spsolve(self.K_eps, self.g_eps), dtype=float)

    def field_components(
        self, V: np.ndarray
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        potential = np.asarray(V, dtype=float).reshape(self.nz, self.nx)
        dV_dz, dV_dx = np.gradient(
            potential, self.z, self.x, edge_order=2
        )
        Ex = -dV_dx
        Ez = -dV_dz
        return Ex, Ez, np.hypot(Ex, Ez)

    def avalanche_conductivity(self, V: np.ndarray) -> np.ndarray:
        """Equivalent gas conductivity for the legacy prototype.

        The loading magnitude is evaluated from j = flux*q_dep(E).  This legacy
        prototype then converts that current density to a local equivalent gas
        conductivity sigma_av = j/|E|.  The canonical nodal 2D model does not
        use this bulk-conductivity construction.
        """

        _, _, field = self.field_components(V)
        t2 = self.cfg["transient2d"]
        floor = (
            float(t2.get("avalanche_field_floor_over_E0", 0.05)) * self.E0
        )
        current_A_m2 = (
            current_density_A_cm2(
                self.flux_Hz_cm2,
                field / self.E0,
                self.cfg,
            )
            * 1e4
        )
        sigma = np.zeros_like(field)
        sigma[self.gas_mask] = (
            current_A_m2[self.gas_mask]
            / np.maximum(field[self.gas_mask], floor)
        )
        return sigma

    def avalanche_current_density_A_cm2(
        self, V: np.ndarray
    ) -> np.ndarray:
        _, _, field = self.field_components(V)
        j = np.zeros_like(field)
        j[self.gas_mask] = current_density_A_cm2(
            self.flux_Hz_cm2,
            field[self.gas_mask] / self.E0,
            self.cfg,
        )
        return j

    def implicit_step(
        self, V_old: np.ndarray, dt: float
    ) -> tuple[np.ndarray, dict]:
        """Backward-Euler step with one uniform nonlinear Picard treatment."""

        if dt <= 0.0:
            raise ValueError("dt must be positive")
        t2 = self.cfg["transient2d"]
        max_iter = int(t2.get("nonlinear_max_iter", 12))
        tolerance = float(t2.get("nonlinear_tolerance_V", 0.01))
        relaxation = float(t2.get("nonlinear_relaxation", 1.0))

        guess = np.asarray(V_old, dtype=float).copy()
        cap_rhs = self.K_eps.dot(V_old) / dt
        last_error = np.inf

        for iteration in range(1, max_iter + 1):
            sigma_av = self.avalanche_conductivity(guess)
            K_av, g_av = self._assemble_operator(sigma_av)
            A = self.K_glass + K_av + self.K_eps / dt
            rhs = self.g_glass + g_av + cap_rhs
            solved = np.asarray(spsolve(A, rhs), dtype=float)
            updated = relaxation * solved + (1.0 - relaxation) * guess
            error = float(np.max(np.abs(updated - guess)))
            guess = updated
            last_error = error
            if error <= tolerance:
                break

        return guess, {
            "iterations": iteration,
            "max_delta_V": last_error,
            "converged": last_error <= tolerance,
        }

    def active_field_statistics(
        self, V: np.ndarray
    ) -> dict[str, float]:
        _, _, field = self.field_components(V)
        weights = self.cell_area[self.gas_mask]
        values = field[self.gas_mask] / 1e5
        mean = float(np.average(values, weights=weights))
        variance = float(
            np.average((values - mean) ** 2, weights=weights)
        )
        return {
            "mean_active_E_kVcm": mean,
            "median_active_E_kVcm": float(np.median(values)),
            "std_active_E_kVcm": variance**0.5,
            "min_active_E_kVcm": float(np.min(values)),
            "max_active_E_kVcm": float(np.max(values)),
        }

    def gap_profiles(self, V: np.ndarray) -> list[dict]:
        """Area-weighted z profiles collapsed only for compact CSV diagnostics."""

        Ex, Ez, field = self.field_components(V)
        rows = []
        for gap in range(self.n_gaps):
            gap_cells = self.gap_index == gap
            for ix, x in enumerate(self.x):
                mask = gap_cells[:, ix]
                if not np.any(mask):
                    rows.append(
                        {
                            "gap": gap + 1,
                            "x_mm": x * 1e3,
                            "dx_mm": self.dx[ix] * 1e3,
                            "gas_fraction": 0.0,
                            "mean_abs_E_kVcm": np.nan,
                            "mean_Ex_kVcm": np.nan,
                            "mean_Ez_kVcm": np.nan,
                        }
                    )
                    continue
                weights = self.dz[mask]
                rows.append(
                    {
                        "gap": gap + 1,
                        "x_mm": x * 1e3,
                        "dx_mm": self.dx[ix] * 1e3,
                        "gas_fraction": float(
                            np.sum(weights) / self.gap_m
                        ),
                        "mean_abs_E_kVcm": float(
                            np.average(field[mask, ix], weights=weights)
                            / 1e5
                        ),
                        "mean_Ex_kVcm": float(
                            np.average(Ex[mask, ix], weights=weights)
                            / 1e5
                        ),
                        "mean_Ez_kVcm": float(
                            np.average(Ez[mask, ix], weights=weights)
                            / 1e5
                        ),
                    }
                )
        return rows
