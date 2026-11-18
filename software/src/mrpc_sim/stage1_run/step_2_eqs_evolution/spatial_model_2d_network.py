from __future__ import annotations

"""2D finite-volume conductance/capacitance networks and electrode boundaries."""

import numpy as np
from scipy.sparse import lil_matrix, csc_matrix

from mrpc_sim.shared.physics import EPS0
from mrpc_sim.stage0_setup.world import WorldDefinitionError


class RPC2DNetworkMixin:
    """Assemble passive EQS matrices and reduce fixed-potential nodes."""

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
        fixed: dict[int, float] = {}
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
                if node in fixed and not np.isclose(fixed[node], value, atol=1e-12):
                    raise WorldDefinitionError(
                        "conflicting Dirichlet values on one WORLD mesh node"
                    )
                fixed[node] = value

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
            if node in fixed and not np.isclose(fixed[node], value, atol=1e-12):
                raise WorldDefinitionError(
                    "conflicting Dirichlet values on one WORLD mesh node"
                )
            fixed[node] = value

        if not fixed:
            raise WorldDefinitionError(
                "EQS WORLD requires at least one Dirichlet surface or point"
            )
        self.fixed_idx = np.asarray(sorted(fixed), dtype=int)
        self.fixed_V = np.asarray([fixed[i] for i in self.fixed_idx], dtype=float)
        self._nominal_fixed_V = self.fixed_V.copy()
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
