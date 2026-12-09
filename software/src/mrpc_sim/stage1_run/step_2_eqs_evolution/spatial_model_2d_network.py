from __future__ import annotations

"""2D finite-volume conductance/capacitance networks and electrode boundaries."""

import numpy as np
from scipy.sparse import coo_matrix, csc_matrix

from mrpc_sim.stage0_setup.world import register_terminal_id
from mrpc_sim.shared.physics import EPS0
from mrpc_sim.stage0_setup.world import WorldDefinitionError


class RPC2DNetworkMixin:
    """Assemble passive EQS matrices and reduce fixed-potential nodes."""

    def _build_matrices(self):
        """Assemble the passive networks from vectorized edge triplets.

        The previous scalar LIL insertion loop dominated 2D model-build time.
        Each finite-volume edge contributes the same four Laplacian entries;
        COO sums shared-node diagonal contributions when converted to CSC.
        """

        nx, nz = self.nx, self.nz
        xz_cells = np.asarray(self.epsr_elem, dtype=float)
        sigma_cells = np.asarray(self.sigma_elem, dtype=float)

        h_eps = np.zeros((nz, nx - 1), dtype=float)
        h_sigma = np.zeros_like(h_eps)
        half_dz = 0.5 * self.dz[:, None]
        h_eps[:-1, :] += xz_cells * half_dz
        h_eps[1:, :] += xz_cells * half_dz
        h_sigma[:-1, :] += sigma_cells * half_dz
        h_sigma[1:, :] += sigma_cells * half_dz
        h_eps *= EPS0
        h_capacitance = h_eps * self.depth / self.dx[None, :]
        h_conductance = h_sigma * self.depth / self.dx[None, :]

        v_eps = np.zeros((nz - 1, nx), dtype=float)
        v_sigma = np.zeros_like(v_eps)
        half_dx = 0.5 * self.dx[None, :]
        v_eps[:, :-1] += xz_cells * half_dx
        v_eps[:, 1:] += xz_cells * half_dx
        v_sigma[:, :-1] += sigma_cells * half_dx
        v_sigma[:, 1:] += sigma_cells * half_dx
        v_eps *= EPS0
        v_capacitance = v_eps * self.depth / self.dz[:, None]
        v_conductance = v_sigma * self.depth / self.dz[:, None]

        horizontal_a = (
            np.arange(nz, dtype=np.int64)[:, None] * nx
            + np.arange(nx - 1, dtype=np.int64)[None, :]
        ).reshape(-1)
        horizontal_b = horizontal_a + 1
        vertical_a = (
            np.arange(nz - 1, dtype=np.int64)[:, None] * nx
            + np.arange(nx, dtype=np.int64)[None, :]
        ).reshape(-1)
        vertical_b = vertical_a + nx
        edge_a = np.concatenate((horizontal_a, vertical_a))
        edge_b = np.concatenate((horizontal_b, vertical_b))
        capacitance_weights = np.concatenate(
            (h_capacitance.reshape(-1), v_capacitance.reshape(-1))
        )
        conductance_weights = np.concatenate(
            (h_conductance.reshape(-1), v_conductance.reshape(-1))
        )

        def from_edge_weights(weights):
            keep = weights != 0.0
            a, b, values = edge_a[keep], edge_b[keep], weights[keep]
            rows = np.concatenate((a, b, a, b))
            columns = np.concatenate((a, b, b, a))
            data = np.concatenate((values, values, -values, -values))
            return coo_matrix((data, (rows, columns)), shape=(self.N, self.N)).tocsc()

        return from_edge_weights(capacitance_weights), from_edge_weights(conductance_weights)

    def _setup_fixed(self):
        fixed: dict[int, float] = {}
        terminal_ids = {}
        for surface in self.world.surfaces:
            bc = surface.boundary_condition
            if bc.get("type") != "dirichlet":
                continue
            value = float(bc["value_V"])
            if surface.orientation == "horizontal":
                row = int(np.argmin(np.abs(self.z - surface.coordinate_m)))
                if abs(self.z[row] - surface.coordinate_m) > 1e-10:
                    raise WorldDefinitionError(
                        f"mesh misses Dirichlet surface {surface.surface_id!r}"
                    )
                indices = np.where(
                    (self.x >= surface.span_min_m - 1e-12)
                    & (self.x <= surface.span_max_m + 1e-12)
                )[0]
                nodes = [self.node(row, int(i)) for i in indices]
            else:
                column = int(np.argmin(np.abs(self.x - surface.coordinate_m)))
                if abs(self.x[column] - surface.coordinate_m) > 1e-10:
                    raise WorldDefinitionError(
                        f"mesh misses Dirichlet surface {surface.surface_id!r}"
                    )
                indices = np.where(
                    (self.z >= surface.span_min_m - 1e-12)
                    & (self.z <= surface.span_max_m + 1e-12)
                )[0]
                nodes = [self.node(int(j), column) for j in indices]
            if not nodes:
                raise WorldDefinitionError(
                    f"Dirichlet surface {surface.surface_id!r} contains no mesh nodes"
                )
            for node in nodes:
                if node in fixed and not np.isclose(fixed[node], value, rtol=0.0, atol=1e-12):
                    raise WorldDefinitionError(
                        "conflicting Dirichlet values on one WORLD mesh node"
                    )
                fixed[node] = value
                register_terminal_id(terminal_ids, node, bc)

        for point in self.world.points:
            bc = point.boundary_condition
            if bc.get("type") != "dirichlet":
                continue
            column = int(np.argmin(np.abs(self.x - point.x_m)))
            row = int(np.argmin(np.abs(self.z - point.z_m)))
            if (
                abs(self.x[column] - point.x_m) > 1e-10
                or abs(self.z[row] - point.z_m) > 1e-10
            ):
                raise WorldDefinitionError(
                    f"mesh misses Dirichlet point {point.point_id!r}"
                )
            node = self.node(row, column)
            value = float(bc["value_V"])
            if node in fixed and not np.isclose(fixed[node], value, rtol=0.0, atol=1e-12):
                raise WorldDefinitionError(
                    "conflicting Dirichlet values on one WORLD mesh node"
                )
            fixed[node] = value
            register_terminal_id(terminal_ids, node, bc)

        if not fixed:
            raise WorldDefinitionError(
                "EQS WORLD requires at least one Dirichlet surface or point"
            )
        self.fixed_idx = np.asarray(sorted(fixed), dtype=int)
        self.fixed_V = np.asarray([fixed[i] for i in self.fixed_idx], dtype=float)
        self._nominal_fixed_V = self.fixed_V.copy()
        self.fixed_terminal_ids = tuple(terminal_ids.get(i) for i in self.fixed_idx)
        self._nominal_flux_Hz_cm2 = self._flux_Hz_cm2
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
        # C is fixed for a point, while only the boundary voltage changes at
        # scheduled HV events. Reuse this factorization for initialization and
        # capacitive jumps instead of refactorizing Cff at each call site.
        self._factorize_capacitance()

    def full_from_free(self, vf):
        V = np.empty(self.N)
        V[self.free_idx] = vf
        V[self.fixed_idx] = self.fixed_V
        return V
