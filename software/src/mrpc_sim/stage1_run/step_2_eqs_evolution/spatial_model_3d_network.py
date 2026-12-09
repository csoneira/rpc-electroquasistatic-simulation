from __future__ import annotations

"""3D finite-volume network assembly and boundary-node reduction."""

import numpy as np
from scipy.sparse import coo_matrix

from mrpc_sim.stage0_setup.world import register_terminal_id
from mrpc_sim.shared.config import preserve_3d_material_interfaces
from mrpc_sim.shared.physics import EPS0
from mrpc_sim.stage0_setup.geometry_dimensions import detector_domain_y_mm
from mrpc_sim.stage0_setup.world import WorldDefinitionError


class RPC3DNetworkMixin:
    """Build the sparse capacitance and conductance networks from the mesh."""

    def node(self, k, j, i):
        return (k * self.ny + j) * self.nx + i

    def _node_material_average(self, cell_values):
        """Map cell properties to nodes without changing their volume integral.

        The node values are used with tensor-product dual-cell volumes in the
        finite-volume operators. Weighting by the adjacent physical cell
        volumes makes ``sum(node_value * dual_volume)`` equal
        ``sum(cell_value * cell_volume)``. An unweighted corner average does
        not have this property on nonuniform meshes and can badly distort
        thin, mesh-conforming layers such as the painted electrodes.
        """
        cell_values = np.asarray(cell_values, dtype=float)
        cell_volumes = (
            self.dz[:, None, None]
            * self.dy[None, :, None]
            * self.dx[None, None, :]
        )
        padded_values = np.pad(
            cell_values, ((1, 1), (1, 1), (1, 1)), mode="edge"
        )
        padded_volumes = np.pad(
            cell_volumes, ((1, 1), (1, 1), (1, 1)), mode="edge"
        )
        weighted_total = np.zeros((self.nz, self.ny, self.nx), dtype=float)
        total_weight = np.zeros_like(weighted_total)
        for dk in (0, 1):
            for dj in (0, 1):
                for di in (0, 1):
                    cell_slice = (
                        slice(dk, dk + self.nz),
                        slice(dj, dj + self.ny),
                        slice(di, di + self.nx),
                    )
                    weights = padded_volumes[cell_slice]
                    weighted_total += padded_values[cell_slice] * weights
                    total_weight += weights
        return weighted_total / total_weight

    @staticmethod
    def _dual_cell_overlaps(nodes):
        """Return each node's dual-cell overlap with the adjacent cells."""
        nodes = np.asarray(nodes, dtype=float)
        cell_lower, cell_upper = nodes[:-1], nodes[1:]
        dual_faces = np.empty(len(nodes) + 1, dtype=float)
        dual_faces[0], dual_faces[-1] = nodes[0], nodes[-1]
        dual_faces[1:-1] = 0.5 * (nodes[:-1] + nodes[1:])
        return np.maximum(
            0.0,
            np.minimum(dual_faces[1:, None], cell_upper[None, :])
            - np.maximum(dual_faces[:-1, None], cell_lower[None, :]),
        )

    def _cell_material_to_directional_edges(self, cell_values):
        """Area-average cell materials onto edges without mixing along edges.

        Each edge spans exactly one mesh interval along its own direction.
        Adjacent transverse cell sections contribute in parallel, so their
        material coefficient is area averaged. This preserves the series
        resistance and capacitance of layers whose interfaces are mesh faces.
        """
        values = np.asarray(cell_values, dtype=float)
        x_overlap = self._dual_cell_overlaps(self.x)
        y_overlap = self._dual_cell_overlaps(self.y)
        z_overlap = self._dual_cell_overlaps(self.z)
        x_width, y_width, z_width = self.wx, self.wy, self.wz

        if values.shape != (self.nz - 1, self.ny - 1, self.nx - 1):
            raise ValueError("cell material field must have shape (nz-1, ny-1, nx-1)")

        edge_x = np.einsum(
            "kz,jy,zyi->kji", z_overlap, y_overlap, values, optimize=True
        ) / (z_width[:, None, None] * y_width[None, :, None])
        edge_y = np.einsum(
            "kz,ix,zjx->kji", z_overlap, x_overlap, values, optimize=True
        ) / (z_width[:, None, None] * x_width[None, None, :])
        edge_z = np.einsum(
            "jy,ix,zyx->zji", y_overlap, x_overlap, values, optimize=True
        ) / (y_width[None, :, None] * x_width[None, None, :])
        return edge_x, edge_y, edge_z

    @staticmethod
    def _harmonic(a, b):
        return np.divide(2.0 * a * b, a + b, out=np.zeros_like(a), where=(a + b) > 0.0)

    def _build_network(self):
        mesh_cfg = self.cfg.get("temporal3d", {}).get("mesh", {})
        # Nodal averaging smears normal material jumps. Keep it available
        # only for explicitly requested comparisons with historical runs.
        preserve_interfaces = preserve_3d_material_interfaces(mesh_cfg)
        if preserve_interfaces:
            sigma_x, sigma_y, sigma_z = self._cell_material_to_directional_edges(
                self.sigma_elem
            )
            epsilon_x, epsilon_y, epsilon_z = self._cell_material_to_directional_edges(
                self.epsr_elem
            )
        else:
            sigma = self._node_material_average(self.sigma_elem)
            epsilon = self._node_material_average(self.epsr_elem)
        c_rows, c_cols, c_values = [], [], []
        g_rows, g_cols, g_values = [], [], []
        k, j, i = np.indices((self.nz, self.ny, self.nx - 1))
        u, v = self.node(k, j, i), self.node(k, j, i + 1)
        area = self.wz[k] * self.wy[j]
        distance = self.dx[i]
        if preserve_interfaces:
            c_x = EPS0 * epsilon_x * area / distance
            g_x = sigma_x * area / distance
        else:
            c_x = EPS0 * 0.5 * (epsilon[:, :, :-1] + epsilon[:, :, 1:]) * area / distance
            g_x = self._harmonic(sigma[:, :, :-1], sigma[:, :, 1:]) * area / distance
        self._append_edges(c_rows, c_cols, c_values, u, v,
                           c_x)
        self._append_edges(g_rows, g_cols, g_values, u, v, g_x)

        k, j, i = np.indices((self.nz, self.ny - 1, self.nx))
        u, v = self.node(k, j, i), self.node(k, j + 1, i)
        area = self.wz[k] * self.wx[i]
        distance = self.dy[j]
        if preserve_interfaces:
            c_y = EPS0 * epsilon_y * area / distance
            g_y = sigma_y * area / distance
        else:
            c_y = EPS0 * 0.5 * (epsilon[:, :-1, :] + epsilon[:, 1:, :]) * area / distance
            g_y = self._harmonic(sigma[:, :-1, :], sigma[:, 1:, :]) * area / distance
        self._append_edges(c_rows, c_cols, c_values, u, v,
                           c_y)
        self._append_edges(g_rows, g_cols, g_values, u, v, g_y)

        k, j, i = np.indices((self.nz - 1, self.ny, self.nx))
        u, v = self.node(k, j, i), self.node(k + 1, j, i)
        area = self.wy[j] * self.wx[i]
        distance = self.dz[k]
        if preserve_interfaces:
            c_z = EPS0 * epsilon_z * area / distance
            g_z = sigma_z * area / distance
        else:
            c_z = EPS0 * 0.5 * (epsilon[:-1, :, :] + epsilon[1:, :, :]) * area / distance
            g_z = self._harmonic(sigma[:-1, :, :], sigma[1:, :, :]) * area / distance
        self._append_edges(c_rows, c_cols, c_values, u, v,
                           c_z)
        self._append_edges(g_rows, g_cols, g_values, u, v, g_z)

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
        terminal_ids = {}

        def prescribe(node, value, boundary):
            if node in fixed and not np.isclose(fixed[node], value, rtol=0.0, atol=1e-12):
                raise WorldDefinitionError("conflicting Dirichlet values on one 3D WORLD mesh node")
            fixed[node] = value
            register_terminal_id(terminal_ids, node, boundary)

        detector_y_half = 0.5 * detector_domain_y_mm(self.cfg) * 1e-3
        detector_j = np.flatnonzero(np.abs(self.y) <= detector_y_half + 1e-12)
        for surface in self.world.surfaces:
            bc = surface.boundary_condition
            if bc.get("type") != "dirichlet":
                continue
            value = float(bc["value_V"])
            if not np.isfinite(value):
                raise WorldDefinitionError(
                    f"Dirichlet voltage on {surface.surface_id!r} must be finite"
                )
            if surface.orientation == "horizontal":
                k = int(np.argmin(abs(self.z - surface.coordinate_m)))
                if abs(self.z[k] - surface.coordinate_m) > 1e-10:
                    raise WorldDefinitionError(
                        f"3D mesh misses Dirichlet surface {surface.surface_id!r}"
                    )
                ii = np.flatnonzero((self.x >= surface.span_min_m - 1e-12) & (self.x <= surface.span_max_m + 1e-12))
                if not ii.size or not detector_j.size:
                    raise WorldDefinitionError(
                        f"3D Dirichlet surface {surface.surface_id!r} contains no mesh nodes"
                    )
                for j in detector_j:
                    for i in ii:
                        prescribe(self.node(k, j, int(i)), value, bc)
            else:
                i = int(np.argmin(abs(self.x - surface.coordinate_m)))
                if abs(self.x[i] - surface.coordinate_m) > 1e-10:
                    raise WorldDefinitionError(
                        f"3D mesh misses Dirichlet surface {surface.surface_id!r}"
                    )
                kk = np.flatnonzero((self.z >= surface.span_min_m - 1e-12) & (self.z <= surface.span_max_m + 1e-12))
                if not kk.size or not detector_j.size:
                    raise WorldDefinitionError(
                        f"3D Dirichlet surface {surface.surface_id!r} contains no mesh nodes"
                    )
                for j in detector_j:
                    for k in kk:
                        prescribe(self.node(int(k), j, i), value, bc)
        point_y = float(self.cfg.get("hv_feed", {}).get("detector_tap_y_mm", 0.0)) * 1e-3
        j_point = int(np.argmin(abs(self.y - point_y)))
        for point in self.world.points:
            if point.boundary_condition.get("type") != "dirichlet":
                continue
            i = int(np.argmin(abs(self.x - point.x_m)))
            k = int(np.argmin(abs(self.z - point.z_m)))
            if (
                abs(self.x[i] - point.x_m) > 1e-10
                or abs(self.z[k] - point.z_m) > 1e-10
                or abs(self.y[j_point] - point_y) > 1e-10
            ):
                raise WorldDefinitionError(
                    f"3D HV terminal {point.point_id!r} is not represented at its "
                    "configured x, y, z position by the mesh"
                )
            value = float(point.boundary_condition["value_V"])
            if not np.isfinite(value):
                raise WorldDefinitionError(
                    f"HV terminal voltage on {point.point_id!r} must be finite"
                )
            prescribe(self.node(k, j_point, i), value, point.boundary_condition)
        if not fixed:
            raise WorldDefinitionError("3D EQS WORLD requires at least one Dirichlet surface or point")
        self.fixed_idx = np.asarray(sorted(fixed), dtype=int)
        self.fixed_V = np.asarray([fixed[index] for index in self.fixed_idx])
        self._nominal_fixed_V = self.fixed_V.copy()
        self.fixed_terminal_ids = tuple(terminal_ids.get(i) for i in self.fixed_idx)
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
