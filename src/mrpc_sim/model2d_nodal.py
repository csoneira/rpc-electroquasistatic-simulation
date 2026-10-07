from __future__ import annotations

import numpy as np
from scipy.sparse import lil_matrix, coo_matrix, csc_matrix
from scipy.sparse.linalg import spsolve

from .geometry2d import spacer_centers_by_gap_mm
from .irradiation import local_flux_density_Hz_cm2
from .physics import EPS0
from .rate_loading import (
    deposited_charge_derivative_C_per_ratio,
    deposited_charge_per_event_C,
)

REGION_GLASS = 0
REGION_GAS = 1
REGION_SPACER = 2


class RPC2DNodalTemporal:
    """Full-stack x-z electroquasistatic nodal finite-volume model.

    The z mesh contains every material interface as an explicit node. A single
    potential degree of freedom is shared by glass/gas/spacer at the interface,
    enforcing potential continuity.

    Rate loading is deliberately factored as

        j(x) = Phi(x) * q_dep(E_eff(x)).

    ``flux_Hz_cm2`` remains the scalar operating-point reference flux. The
    optional ``irradiation`` configuration converts it into a mesh-resolved
    ``local_flux_Hz_cm2``. With the default uniform profile the historical
    behavior is recovered exactly. The deposited-charge closure q_dep(E_eff)
    remains the detector-response phenomenology and is not modified by the
    spatial irradiation profile.

    Glass, gas, and spacer all participate in the passive EQS conductance matrix.
    Gas/spacer bulk conductivities are configurable and remain distinct from the
    rate-loading interface source.
    """

    def __init__(
        self,
        x_nodes_m,
        z_nodes_m,
        layout,
        spacer_shape,
        rho_ohm_m,
        flux_Hz_cm2,
        cfg,
    ):
        self.cfg = cfg
        self.x = np.asarray(x_nodes_m, float)
        self.z = np.asarray(z_nodes_m, float)
        self.nx = len(self.x)
        self.nz = len(self.z)
        self.N = self.nx * self.nz
        self.dx = np.diff(self.x)
        self.dz = np.diff(self.z)
        self.layout = layout
        self.spacer_shape = spacer_shape
        self.rho = float(rho_ohm_m)
        self._flux_Hz_cm2 = float(flux_Hz_cm2)
        if not np.isfinite(self._flux_Hz_cm2) or self._flux_Hz_cm2 < 0.0:
            raise ValueError("incident flux must be finite and non-negative")
        self.depth = 1.0

        g = cfg["geometry"]
        e = cfg["electrical"]
        self.n_gaps = int(g["n_gaps"])
        self.n_plates = self.n_gaps + 1
        self.gap = float(g["gap_mm"]) * 1e-3
        self.glass_t = float(g["glass_thickness_mm"]) * 1e-3
        self.spacer_width = float(g["spacer_width_mm"]) * 1e-3
        t2 = cfg["temporal2d"]
        self.fishing_line_diameter = float(
            t2.get("fishing_line_diameter_mm", g["gap_mm"])
        ) * 1e-3
        self.domain = float(g["domain_mm"]) * 1e-3
        self.epsr_glass = float(e["epsilon_r_glass"])
        self.epsr_gas = float(e["epsilon_r_gas"])
        self.epsr_spacer = float(e["epsilon_r_spacer"])
        self.sigma_gas = float(e.get("sigma_gas_S_m", 0.0))
        self.sigma_spacer = float(e.get("sigma_spacer_S_m", 0.0))
        if (
            not np.isfinite(self.sigma_gas)
            or not np.isfinite(self.sigma_spacer)
            or self.sigma_gas < 0.0
            or self.sigma_spacer < 0.0
        ):
            raise ValueError(
                "gas/spacer bulk conductivities must be finite and non-negative"
            )
        self.V_per_gap = float(e["voltage_per_gap_V"])
        self.V_HV = self.n_gaps * self.V_per_gap
        self.E0 = self.V_per_gap / self.gap

        self.spacer_centers_by_gap = [
            centers_mm * 1e-3
            for centers_mm in spacer_centers_by_gap_mm(cfg, layout)
        ]
        if all(len(centers) == 1 for centers in self.spacer_centers_by_gap):
            self.spacer_centers = np.asarray(
                [centers[0] for centers in self.spacer_centers_by_gap]
            )

        self._build_elements()
        self._identify_interface_rows()
        self._build_dual_widths()
        self._refresh_irradiation_profile()
        self.C, self.G = self._build_matrices()
        self._setup_fixed()

    @property
    def flux_Hz_cm2(self) -> float:
        """Scalar reference incident flux used to scale the spatial profile."""

        return self._flux_Hz_cm2

    @flux_Hz_cm2.setter
    def flux_Hz_cm2(self, value: float) -> None:
        value = float(value)
        if not np.isfinite(value) or value < 0.0:
            raise ValueError("incident flux must be finite and non-negative")
        self._flux_Hz_cm2 = value
        if hasattr(self, "wx"):
            self._refresh_irradiation_profile()

    def _refresh_irradiation_profile(self) -> None:
        block = self.cfg.get("irradiation", {})
        self.irradiation_profile_name = str(block.get("profile", "uniform"))
        self.irradiation_normalization = str(block.get("normalization", "mean"))
        self.local_flux_Hz_cm2 = local_flux_density_Hz_cm2(
            self.x,
            self.wx,
            self._flux_Hz_cm2,
            self.cfg,
        )

    def node(self, j, i):
        return j * self.nx + i

    def _layer_at(self, z):
        cursor = 0.0
        for p in range(self.n_plates):
            if cursor <= z < cursor + self.glass_t:
                return REGION_GLASS, -1
            cursor += self.glass_t
            if p < self.n_gaps:
                if cursor <= z < cursor + self.gap:
                    return REGION_GAS, p
                cursor += self.gap
        return REGION_GLASS, -1

    def _build_elements(self):
        xc = 0.5 * (self.x[:-1] + self.x[1:])
        zc = 0.5 * (self.z[:-1] + self.z[1:])
        X, Z = np.meshgrid(xc, zc)
        self.region_elem = np.empty(
            (self.nz - 1, self.nx - 1),
            np.int8,
        )
        self.gap_index_elem = np.full(
            (self.nz - 1, self.nx - 1),
            -1,
            np.int8,
        )
        self.epsr_elem = np.empty_like(X, float)
        self.sigma_elem = np.zeros_like(X, float)
        sigma_glass = 1.0 / self.rho

        for j, zz in enumerate(zc):
            region, gap = self._layer_at(float(zz))
            self.region_elem[j, :] = region
            if region == REGION_GLASS:
                self.epsr_elem[j, :] = self.epsr_glass
                self.sigma_elem[j, :] = sigma_glass
            else:
                self.gap_index_elem[j, :] = gap
                self.epsr_elem[j, :] = self.epsr_gas
                self.sigma_elem[j, :] = self.sigma_gas
                if self.spacer_shape == "disk":
                    spacer = np.zeros_like(xc, dtype=bool)
                    for center in self.spacer_centers_by_gap[gap]:
                        spacer |= np.abs(xc - center) <= 0.5 * self.spacer_width
                elif self.spacer_shape == "fishing_line":
                    lower = self.glass_t + gap * (
                        self.gap + self.glass_t
                    )
                    zmid = lower + 0.5 * self.gap
                    radius = 0.5 * self.fishing_line_diameter
                    spacer = np.zeros_like(xc, dtype=bool)
                    for center in self.spacer_centers_by_gap[gap]:
                        spacer |= (
                            (xc - center) ** 2
                            + (zz - zmid) ** 2
                            <= radius**2
                        )
                else:
                    raise ValueError(
                        "spacer_shape must be 'disk' or 'fishing_line'"
                    )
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
        for _ in range(self.n_gaps):
            cursor += self.glass_t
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

        blocked = np.zeros(
            (self.n_gaps, self.nx),
            bool,
        )
        for g, centers in enumerate(self.spacer_centers_by_gap):
            if self.spacer_shape == "disk":
                for center in centers:
                    blocked[g] |= (
                        np.abs(self.x - center)
                        <= 0.5 * self.spacer_width + 1e-15
                    )
            else:
                for center in centers:
                    blocked[g] |= (
                        np.abs(self.x - center)
                        <= 0.5 * self.fishing_line_diameter + 1e-15
                    )
        self.blocked_columns = blocked

    def _build_dual_widths(self):
        self.wx = np.empty(self.nx)
        self.wz = np.empty(self.nz)
        self.wx[0] = 0.5 * self.dx[0]
        self.wx[-1] = 0.5 * self.dx[-1]
        self.wx[1:-1] = 0.5 * (
            self.dx[:-1] + self.dx[1:]
        )
        self.wz[0] = 0.5 * self.dz[0]
        self.wz[-1] = 0.5 * self.dz[-1]
        self.wz[1:-1] = 0.5 * (
            self.dz[:-1] + self.dz[1:]
        )

    @staticmethod
    def _add(matrix, a, b, value):
        if value == 0:
            return
        matrix[a, a] += value
        matrix[b, b] += value
        matrix[a, b] -= value
        matrix[b, a] -= value

    def _build_matrices(self):
        C = lil_matrix(
            (self.N, self.N),
            dtype=float,
        )
        G = lil_matrix(
            (self.N, self.N),
            dtype=float,
        )

        for j in range(self.nz):
            adjacent = []
            if j > 0:
                adjacent.append(
                    (j - 1, 0.5 * self.dz[j - 1])
                )
            if j < self.nz - 1:
                adjacent.append(
                    (j, 0.5 * self.dz[j])
                )
            for i in range(self.nx - 1):
                c_int = 0.0
                g_int = 0.0
                for je, height in adjacent:
                    c_int += (
                        EPS0
                        * self.epsr_elem[je, i]
                        * height
                    )
                    g_int += (
                        self.sigma_elem[je, i]
                        * height
                    )
                a = self.node(j, i)
                b = self.node(j, i + 1)
                self._add(
                    C,
                    a,
                    b,
                    c_int * self.depth / self.dx[i],
                )
                self._add(
                    G,
                    a,
                    b,
                    g_int * self.depth / self.dx[i],
                )

        for j in range(self.nz - 1):
            for i in range(self.nx):
                adjacent = []
                if i > 0:
                    adjacent.append(
                        (i - 1, 0.5 * self.dx[i - 1])
                    )
                if i < self.nx - 1:
                    adjacent.append(
                        (i, 0.5 * self.dx[i])
                    )
                c_int = 0.0
                g_int = 0.0
                for ie, width in adjacent:
                    c_int += (
                        EPS0
                        * self.epsr_elem[j, ie]
                        * width
                    )
                    g_int += (
                        self.sigma_elem[j, ie]
                        * width
                    )
                a = self.node(j, i)
                b = self.node(j + 1, i)
                self._add(
                    C,
                    a,
                    b,
                    c_int * self.depth / self.dz[j],
                )
                self._add(
                    G,
                    a,
                    b,
                    g_int * self.depth / self.dz[j],
                )

        return csc_matrix(C), csc_matrix(G)

    def _setup_fixed(self):
        bottom = np.array(
            [self.node(0, i) for i in range(self.nx)],
            int,
        )
        top = np.array(
            [self.node(self.nz - 1, i) for i in range(self.nx)],
            int,
        )
        self.fixed_idx = np.r_[bottom, top]
        self.fixed_V = np.r_[
            np.zeros(self.nx),
            np.full(self.nx, self.V_HV),
        ]
        mask = np.ones(self.N, bool)
        mask[self.fixed_idx] = False
        self.free_idx = np.where(mask)[0]
        self.global_to_free = -np.ones(
            self.N,
            int,
        )
        self.global_to_free[
            self.free_idx
        ] = np.arange(len(self.free_idx))
        self.Cff = self.C[
            self.free_idx, :
        ][:, self.free_idx].tocsc()
        self.Cfb = self.C[
            self.free_idx, :
        ][:, self.fixed_idx].tocsc()
        self.Gff = self.G[
            self.free_idx, :
        ][:, self.free_idx].tocsc()
        self.Gfb = self.G[
            self.free_idx, :
        ][:, self.fixed_idx].tocsc()

    def full_from_free(self, vf):
        V = np.empty(self.N)
        V[self.free_idx] = vf
        V[self.fixed_idx] = self.fixed_V
        return V

    def initial_state(self):
        vf = spsolve(
            self.Cff,
            -self.Cfb @ self.fixed_V,
        )
        return self.full_from_free(vf)

    def potential_grid(self, V):
        return np.asarray(V).reshape(
            self.nz,
            self.nx,
        )

    def gap_effective_fields(self, V):
        grid = self.potential_grid(V)
        out = np.empty(
            (self.n_gaps, self.nx)
        )
        for g, (lo, hi) in enumerate(
            zip(
                self.lower_interface_rows,
                self.upper_interface_rows,
            )
        ):
            out[g] = (
                grid[hi] - grid[lo]
            ) / self.gap
        return out

    def source_vector(self, V):
        I = np.zeros(self.N)
        jmap = np.zeros(
            (self.n_gaps, self.nx)
        )
        E = self.gap_effective_fields(V)
        for g in range(self.n_gaps):
            ratio = np.abs(E[g]) / self.E0
            jmag = (
                self.local_flux_Hz_cm2
                * deposited_charge_per_event_C(ratio, self.cfg)
            )
            jmag[self.blocked_columns[g]] = 0.0
            signed = np.sign(E[g]) * jmag
            jmap[g] = signed
            Icell = (
                signed
                * 1e4
                * self.wx
                * self.depth
            )
            lo = self.lower_interface_rows[g]
            hi = self.upper_interface_rows[g]
            for i, current in enumerate(Icell):
                I[self.node(lo, i)] += current
                I[self.node(hi, i)] -= current
        return I, jmap

    def _source_jac(self, V):
        E = self.gap_effective_fields(V)
        rows = []
        cols = []
        vals = []
        for g in range(self.n_gaps):
            ratio = np.abs(E[g]) / self.E0
            dj_dratio = (
                self.local_flux_Hz_cm2
                * deposited_charge_derivative_C_per_ratio(ratio, self.cfg)
            )
            coeff = (
                dj_dratio
                / (self.E0 * self.gap)
                * 1e4
                * self.wx
                * self.depth
            )
            coeff[self.blocked_columns[g]] = 0.0
            lo = self.lower_interface_rows[g]
            hi = self.upper_interface_rows[g]
            for i, value in enumerate(coeff):
                if value == 0:
                    continue
                nlo = self.node(lo, i)
                nhi = self.node(hi, i)
                flo = self.global_to_free[nlo]
                fhi = self.global_to_free[nhi]
                rows.extend(
                    [flo, flo, fhi, fhi]
                )
                cols.extend(
                    [flo, fhi, flo, fhi]
                )
                vals.extend(
                    [value, -value, -value, value]
                )
        nf = len(self.free_idx)
        return coo_matrix(
            (vals, (rows, cols)),
            shape=(nf, nf),
        ).tocsc()

    def implicit_step(
        self,
        Vold,
        dt,
        tol=1e-7,
        max_iter=20,
    ):
        vf_old = Vold[self.free_idx].copy()
        V = Vold.copy()
        base = self.Cff / dt + self.Gff
        rhs_const = (
            self.Cff @ vf_old
        ) / dt - self.Gfb @ self.fixed_V

        for _ in range(max_iter):
            vf = V[self.free_idx]
            I, _ = self.source_vector(V)
            F = (
                base @ vf
                - rhs_const
                - I[self.free_idx]
            )
            J = (
                base
                + self._source_jac(V)
            )
            delta = spsolve(J, -F)
            old = float(
                np.max(np.abs(F))
            )
            lam = 1.0

            for _ in range(8):
                trial = V.copy()
                trial[self.free_idx] = (
                    vf + lam * delta
                )
                trial[
                    self.fixed_idx
                ] = self.fixed_V
                It, _ = self.source_vector(
                    trial
                )
                ft = trial[self.free_idx]
                Ft = (
                    base @ ft
                    - rhs_const
                    - It[self.free_idx]
                )
                if (
                    np.max(np.abs(Ft))
                    <= old
                    or lam <= 1 / 128
                ):
                    V = trial
                    break
                lam *= 0.5

            if (
                np.max(
                    np.abs(lam * delta)
                )
                < tol
            ):
                return V

        raise RuntimeError(
            "nodal 2D Newton did not converge"
        )

    def field_elements(self, V):
        grid = self.potential_grid(V)
        Ex = -0.5 * (
            (
                grid[:-1, 1:]
                - grid[:-1, :-1]
            )
            / self.dx[None, :]
            + (
                grid[1:, 1:]
                - grid[1:, :-1]
            )
            / self.dx[None, :]
        )
        Ez = -0.5 * (
            (
                grid[1:, :-1]
                - grid[:-1, :-1]
            )
            / self.dz[:, None]
            + (
                grid[1:, 1:]
                - grid[:-1, 1:]
            )
            / self.dz[:, None]
        )
        return Ex, Ez, np.hypot(Ex, Ez)

    def gas_field_values(self, V):
        return self.field_elements(V)[2][
            self.gas_elem
        ]
