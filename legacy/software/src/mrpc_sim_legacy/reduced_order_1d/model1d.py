from __future__ import annotations

"""Historical reduced-order 1D distributed-RC detector model.

This module is retained for reference/regression work. Production MRPC
simulation uses the full x-z nodal model through :mod:`mrpc_sim.stage1_run.step_2_eqs_evolution.simulation`.
"""

import numpy as np
from scipy.sparse import lil_matrix, csr_matrix, coo_matrix
from scipy.sparse.linalg import spsolve

from mrpc_sim.shared.physics import EPS0
from mrpc_sim.stage1_run.step_1_deposition.rate_loading import (
    current_density_A_cm2,
    current_density_derivative_A_cm2_per_ratio,
)


class RPC1DVariableMesh:
    """Distributed-RC lateral model for a multigap RPC.

    Each glass plate is represented by two lateral node chains (its two faces),
    linked through the bulk resistivity and capacitance. Gas/spacer gaps are
    capacitive links. Rate loading is factored as j = flux*q_dep(E_eff), with
    q_dep(E_eff) supplied by the deposited-charge closure.

    This is a 1D lateral proof-of-concept model, not a full 2D/3D electrostatic FEM.
    """

    def __init__(self, x_edges_m, layout: str, rho_ohm_m: float, flux_Hz_cm2: float, cfg: dict):
        self.cfg = cfg
        self.x_edges = np.asarray(x_edges_m, dtype=float)
        self.x = 0.5 * (self.x_edges[:-1] + self.x_edges[1:])
        self.dx = np.diff(self.x_edges)
        self.nx = len(self.dx)
        self.layout = layout
        self.rho = float(rho_ohm_m)
        self.flux_Hz_cm2 = float(flux_Hz_cm2)

        g = cfg["geometry"]
        e = cfg["electrical"]
        self.n_gaps = int(g["n_gaps"])
        self.n_plates = self.n_gaps + 1
        self.gap = float(g["gap_mm"]) * 1e-3
        self.glass_t = float(g["glass_thickness_mm"]) * 1e-3
        self.spacer_width = float(g["spacer_width_mm"]) * 1e-3
        self.domain = float(g["domain_mm"]) * 1e-3
        self.epsr_glass = float(e["epsilon_r_glass"])
        self.epsr_spacer = float(e["epsilon_r_spacer"])
        self.epsr_gas = float(e["epsilon_r_gas"])
        self.V_per_gap = float(e["voltage_per_gap_V"])
        self.V_HV = self.n_gaps * self.V_per_gap
        self.E0 = self.V_per_gap / self.gap
        self.depth = 1.0
        self.cell_area = self.dx * self.depth

        center = 0.5 * self.domain
        if layout == "aligned":
            offsets = np.full(self.n_gaps, float(g["aligned_offset_mm"])) * 1e-3
        elif layout == "staggered":
            offsets = np.asarray(g["stagger_offsets_mm"], dtype=float) * 1e-3
        else:
            raise ValueError("layout must be 'aligned' or 'staggered'")
        self.positions = np.array([[center + offsets[k]] for k in range(self.n_gaps)])

        self.N = self.n_plates * 2 * self.nx
        self.fixed = {}
        for ix in range(self.nx):
            self.fixed[self.node(0, 0, ix)] = 0.0
            self.fixed[self.node(self.n_plates - 1, 1, ix)] = self.V_HV
        self.fixed_idx = np.array(sorted(self.fixed), dtype=int)
        self.fixed_V = np.array([self.fixed[i] for i in self.fixed_idx], dtype=float)
        self.is_fixed = np.zeros(self.N, dtype=bool)
        self.is_fixed[self.fixed_idx] = True
        self.free_idx = np.where(~self.is_fixed)[0]
        self.global_to_free = -np.ones(self.N, dtype=int)
        self.global_to_free[self.free_idx] = np.arange(len(self.free_idx))

        self.G, self.C, self.spacer_mask = self._build_network()
        self._Gff = self.G[self.free_idx, :][:, self.free_idx].tocsc()
        self._Gfb = self.G[self.free_idx, :][:, self.fixed_idx].tocsc()
        self._Cff = self.C[self.free_idx, :][:, self.free_idx].tocsc()

    def node(self, plate, face, ix):
        return ((plate * 2 + face) * self.nx + ix)

    @staticmethod
    def _add_link(M, i, j, value):
        M[i, i] += value
        M[j, j] += value
        M[i, j] -= value
        M[j, i] -= value

    def _mask_for_positions(self, positions):
        mask = np.zeros(self.nx, dtype=bool)
        for xc in positions:
            mask |= np.abs(self.x - xc) <= self.spacer_width / 2
        return mask

    def _build_network(self):
        sigma = 1.0 / self.rho
        G = lil_matrix((self.N, self.N), dtype=float)
        C = lil_matrix((self.N, self.N), dtype=float)

        for p in range(self.n_plates):
            for ix in range(self.nx):
                area = self.cell_area[ix]
                self._add_link(G, self.node(p, 0, ix), self.node(p, 1, ix), sigma * area / self.glass_t)
                self._add_link(C, self.node(p, 0, ix), self.node(p, 1, ix), EPS0 * self.epsr_glass * area / self.glass_t)

        lateral_area = (self.glass_t / 2) * self.depth
        for p in range(self.n_plates):
            for ix in range(self.nx - 1):
                distance = self.x[ix + 1] - self.x[ix]
                for face in (0, 1):
                    self._add_link(G, self.node(p, face, ix), self.node(p, face, ix + 1), sigma * lateral_area / distance)
                    self._add_link(C, self.node(p, face, ix), self.node(p, face, ix + 1), EPS0 * self.epsr_glass * lateral_area / distance)

        sm = np.zeros((self.n_gaps, self.nx), dtype=bool)
        for gap_idx in range(self.n_gaps):
            sm[gap_idx] = self._mask_for_positions(self.positions[gap_idx])
            for ix in range(self.nx):
                er = self.epsr_spacer if sm[gap_idx, ix] else self.epsr_gas
                self._add_link(
                    C,
                    self.node(gap_idx, 1, ix),
                    self.node(gap_idx + 1, 0, ix),
                    EPS0 * er * self.cell_area[ix] / self.gap,
                )
        return csr_matrix(G), csr_matrix(C), sm

    def surface(self, V, plate, face):
        start = (plate * 2 + face) * self.nx
        return V[start:start + self.nx]

    def gap_field(self, V, gap_idx):
        return (self.surface(V, gap_idx + 1, 0) - self.surface(V, gap_idx, 1)) / self.gap

    def all_gap_fields(self, V):
        return np.array([self.gap_field(V, g) for g in range(self.n_gaps)])

    def source_vector(self, V):
        I = np.zeros(self.N)
        jmap = np.zeros((self.n_gaps, self.nx))
        for gap_idx in range(self.n_gaps):
            E = self.gap_field(V, gap_idx)
            jmag = current_density_A_cm2(
                self.flux_Hz_cm2,
                np.abs(E) / self.E0,
                self.cfg,
            )
            jmag[self.spacer_mask[gap_idx]] = 0.0
            jsigned = np.sign(E) * jmag
            jmap[gap_idx] = jsigned
            Icell = jsigned * 1e4 * self.cell_area
            lo = ((gap_idx * 2 + 1) * self.nx) + np.arange(self.nx)
            hi = (((gap_idx + 1) * 2) * self.nx) + np.arange(self.nx)
            I[lo] += Icell
            I[hi] -= Icell
        return I, jmap

    def initial_state(self):
        Cfb = self.C[self.free_idx, :][:, self.fixed_idx].tocsc()
        Vf = spsolve(self._Cff, -(Cfb @ self.fixed_V))
        V = np.empty(self.N)
        V[self.free_idx] = Vf
        V[self.fixed_idx] = self.fixed_V
        return V

    def _nonlinear_K(self, V):
        rows, cols, vals = [], [], []
        nf = len(self.free_idx)
        for gap_idx in range(self.n_gaps):
            E = self.gap_field(V, gap_idx)
            dj_dratio = current_density_derivative_A_cm2_per_ratio(
                self.flux_Hz_cm2,
                np.abs(E) / self.E0,
                self.cfg,
            )
            a = (dj_dratio / (self.E0 * self.gap)) * 1e4 * self.cell_area
            a[self.spacer_mask[gap_idx]] = 0.0
            lo_nodes = ((gap_idx * 2 + 1) * self.nx) + np.arange(self.nx)
            hi_nodes = (((gap_idx + 1) * 2) * self.nx) + np.arange(self.nx)
            for ix, aa in enumerate(a):
                if aa == 0.0:
                    continue
                lo, hi = lo_nodes[ix], hi_nodes[ix]
                flo, fhi = self.global_to_free[lo], self.global_to_free[hi]
                if not self.is_fixed[lo]:
                    rows.append(flo); cols.append(flo); vals.append(aa)
                if not self.is_fixed[hi]:
                    rows.append(fhi); cols.append(fhi); vals.append(aa)
                if not self.is_fixed[lo] and not self.is_fixed[hi]:
                    rows.extend([flo, fhi]); cols.extend([fhi, flo]); vals.extend([-aa, -aa])
        return coo_matrix((vals, (rows, cols)), shape=(nf, nf)).tocsc()

    def implicit_step(self, Vold, dt, tol=1e-7, max_iter=25):
        vf_old = Vold[self.free_idx].copy()
        V = Vold.copy()
        for _ in range(max_iter):
            vf = V[self.free_idx]
            I, _ = self.source_vector(V)
            F = (self._Cff @ (vf - vf_old)) / dt + self._Gff @ vf + self._Gfb @ self.fixed_V - I[self.free_idx]
            J = (self._Cff / dt + self._Gff + self._nonlinear_K(V)).tocsc()
            delta = spsolve(J, -F)

            lam = 1.0
            old_norm = float(np.max(np.abs(F)))
            for _ in range(8):
                trial = V.copy()
                trial[self.free_idx] = vf + lam * delta
                trial[self.fixed_idx] = self.fixed_V
                Itrial, _ = self.source_vector(trial)
                vft = trial[self.free_idx]
                Ftrial = (self._Cff @ (vft - vf_old)) / dt + self._Gff @ vft + self._Gfb @ self.fixed_V - Itrial[self.free_idx]
                if np.max(np.abs(Ftrial)) <= old_norm or lam <= 1 / 128:
                    V = trial
                    break
                lam *= 0.5
            if np.max(np.abs(lam * delta)) < tol:
                break
        return V
