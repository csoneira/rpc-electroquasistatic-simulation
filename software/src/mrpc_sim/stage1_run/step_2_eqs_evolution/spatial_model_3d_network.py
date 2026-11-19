from __future__ import annotations

"""3D finite-volume network assembly and boundary-node reduction."""

import numpy as np
from scipy.sparse import coo_matrix

from mrpc_sim.shared.physics import EPS0
from mrpc_sim.stage0_setup.geometry_dimensions import detector_domain_y_mm
from mrpc_sim.stage0_setup.world import WorldDefinitionError


class RPC3DNetworkMixin:
    """Build the sparse capacitance and conductance networks from the mesh."""

    def node(self, k, j, i):
        return (k * self.ny + j) * self.nx + i

    def _node_material_average(self, cell_values):
        padded = np.pad(cell_values, ((1, 1), (1, 1), (1, 1)), mode="edge")
        total = np.zeros((self.nz, self.ny, self.nx), dtype=float)
        for dk in (0, 1):
            for dj in (0, 1):
                for di in (0, 1):
                    total += padded[dk:dk + self.nz,
                                    dj:dj + self.ny,
                                    di:di + self.nx]
        return total / 8.0

    @staticmethod
    def _harmonic(a, b):
        return np.divide(2.0 * a * b, a + b, out=np.zeros_like(a), where=(a + b) > 0.0)

    def _build_network(self):
        sigma = self._node_material_average(self.sigma_elem)
        epsilon = self._node_material_average(self.epsr_elem)
        c_rows, c_cols, c_values = [], [], []
        g_rows, g_cols, g_values = [], [], []
        k, j, i = np.indices((self.nz, self.ny, self.nx - 1))
        u, v = self.node(k, j, i), self.node(k, j, i + 1)
        area = self.wz[k] * self.wy[j]
        distance = self.dx[i]
        self._append_edges(c_rows, c_cols, c_values, u, v,
                           EPS0 * 0.5 * (epsilon[:, :, :-1] + epsilon[:, :, 1:]) * area / distance)
        self._append_edges(g_rows, g_cols, g_values, u, v,
                           self._harmonic(sigma[:, :, :-1], sigma[:, :, 1:]) * area / distance)

        k, j, i = np.indices((self.nz, self.ny - 1, self.nx))
        u, v = self.node(k, j, i), self.node(k, j + 1, i)
        area = self.wz[k] * self.wx[i]
        distance = self.dy[j]
        self._append_edges(c_rows, c_cols, c_values, u, v,
                           EPS0 * 0.5 * (epsilon[:, :-1, :] + epsilon[:, 1:, :]) * area / distance)
        self._append_edges(g_rows, g_cols, g_values, u, v,
                           self._harmonic(sigma[:, :-1, :], sigma[:, 1:, :]) * area / distance)

        k, j, i = np.indices((self.nz - 1, self.ny, self.nx))
        u, v = self.node(k, j, i), self.node(k + 1, j, i)
        area = self.wy[j] * self.wx[i]
        distance = self.dz[k]
        self._append_edges(c_rows, c_cols, c_values, u, v,
                           EPS0 * 0.5 * (epsilon[:-1, :, :] + epsilon[1:, :, :]) * area / distance)
        self._append_edges(g_rows, g_cols, g_values, u, v,
                           self._harmonic(sigma[:-1, :, :], sigma[1:, :, :]) * area / distance)

        self.C = self._matrix_from_edges(c_rows, c_cols, c_values)
        self.G = self._matrix_from_edges(g_rows, g_cols, g_values)

    @staticmethod
    def _append_edges(rows, cols, values, u, v, weights):
        u, v, weights = np.asarray(u).ravel(), np.asarray(v).ravel(), np.asarray(weights).ravel()
        rows.extend((u, v))
        cols.extend((u, v))
        values.extend((weights, weights))
        rows.extend((u, v))
        cols.extend((v, u))
        values.extend((-weights, -weights))

    def _matrix_from_edges(self, rows, cols, values):
        return coo_matrix((np.concatenate(values), (np.concatenate(rows), np.concatenate(cols))),
                          shape=(self.N, self.N)).tocsc()

    def _setup_fixed_values(self):
        fixed = {}
        detector_y_half = 0.5 * detector_domain_y_mm(self.cfg) * 1e-3
        detector_j = np.flatnonzero(np.abs(self.y) <= detector_y_half + 1e-12)
        for surface in self.world.surfaces:
            bc = surface.boundary_condition
            if bc.get("type") != "dirichlet":
                continue
            value = float(bc["value_V"])
            if surface.orientation == "horizontal":
                k = int(np.argmin(abs(self.z - surface.coordinate_m)))
                ii = np.flatnonzero((self.x >= surface.span_min_m - 1e-12) & (self.x <= surface.span_max_m + 1e-12))
                for j in detector_j:
                    for i in ii:
                        fixed[self.node(k, j, int(i))] = value
            else:
                i = int(np.argmin(abs(self.x - surface.coordinate_m)))
                kk = np.flatnonzero((self.z >= surface.span_min_m - 1e-12) & (self.z <= surface.span_max_m + 1e-12))
                for j in detector_j:
                    for k in kk:
                        fixed[self.node(int(k), j, i)] = value
        point_y = float(self.cfg.get("hv_feed", {}).get("detector_tap_y_mm", 0.0)) * 1e-3
        j_point = int(np.argmin(abs(self.y - point_y)))
        for point in self.world.points:
            if point.boundary_condition.get("type") != "dirichlet":
                continue
            i = int(np.argmin(abs(self.x - point.x_m)))
            k = int(np.argmin(abs(self.z - point.z_m)))
            fixed[self.node(k, j_point, i)] = float(point.boundary_condition["value_V"])
        if not fixed:
            raise WorldDefinitionError("3D EQS WORLD requires at least one Dirichlet surface or point")
        self.fixed_idx = np.asarray(sorted(fixed), dtype=int)
        self.fixed_V = np.asarray([fixed[index] for index in self.fixed_idx])
        self._nominal_fixed_V = self.fixed_V.copy()
        free = np.ones(self.N, dtype=bool)
        free[self.fixed_idx] = False
        self.free_idx = np.flatnonzero(free)
        self.Cff = self.C[self.free_idx, :][:, self.free_idx].tocsc()
        self.Cfb = self.C[self.free_idx, :][:, self.fixed_idx].tocsc()
        self.Gff = self.G[self.free_idx, :][:, self.free_idx].tocsc()
        self.Gfb = self.G[self.free_idx, :][:, self.fixed_idx].tocsc()

    def full_from_free(self, vf):
        potential = np.empty(self.N)
        potential[self.free_idx] = vf
        potential[self.fixed_idx] = self.fixed_V
        return potential
