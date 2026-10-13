from __future__ import annotations

from collections.abc import Mapping

import numpy as np
from scipy.sparse import lil_matrix, csc_matrix
from scipy.sparse.linalg import spsolve

from .deposition import (
    LocalGapColumnGeometry,
    evaluate_gap_column_deposition,
    local_gap_column_residual_jacobian,
)
from .geometry2d import spacer_centers_by_gap_mm
from .irradiation import local_flux_density_Hz_cm2
from .physics import EPS0
from .rpc_world import RPC_OBJECT_ID, build_rpc_world_setup
from .spacer_idep import assemble_spacer_idep_to_eqs, spacer_side_area_m2
from .world import World2D, WorldDefinitionError
from .world_mesh import (
    EQSMaterial2D,
    deposition_dual_widths_on_span,
    rasterize_world_materials,
)

REGION_GLASS = 0
REGION_GAS = 1
REGION_SPACER = 2
REGION_OTHER = -1


class RPC2DNodalTemporal:
    """Full-WORLD x-z electroquasistatic nodal finite-volume model.

    The entire WORLD supplied to the model is meshed and enters the passive EQS
    matrices. The RPC is one object embedded inside WORLD. For the historical
    zoomed configuration, RPC and WORLD bounds coincide and the numerical model
    is unchanged. For an enlarged WORLD, surrounding material participates in C
    and G while detector electrodes remain explicit internal Dirichlet surfaces.

    Microscopic/rate-loading physics is delegated to Step 1. The compatibility
    backend remains the local zero-spread K model recovering

        j(x) = Phi(x) * q_dep(E_eff(x)).

    Finite-spread K backends may also deposit charge on spacer gas-facing
    surfaces. Those physical receivers are conservatively split onto the
    corresponding spacer-boundary EQS nodes before Step 2 consumes I_dep.

    The legacy integer region masks are retained for analysis scripts, but they
    are derived from WORLD region roles rather than used to construct physics.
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
        world: World2D | None = None,
        materials: Mapping[str, EQSMaterial2D] | None = None,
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

        if world is None or materials is None:
            setup = build_rpc_world_setup(
                cfg,
                layout,
                spacer_shape,
                self.rho,
            )
            if world is None:
                world = setup.world
            if materials is None:
                materials = setup.materials
        self.world = world
        self.materials = dict(materials)
        try:
            self.detector_object = self.world.object(RPC_OBJECT_ID)
        except KeyError as exc:
            raise WorldDefinitionError(
                f"WORLD must contain detector object {RPC_OBJECT_ID!r}"
            ) from exc

        detector_meta = self.detector_object.metadata
        self.detector_origin_x_m = float(detector_meta["origin_x_m"])
        self.detector_origin_z_m = float(detector_meta["origin_z_m"])
        self.detector_x_min_m = self.detector_origin_x_m
        self.detector_x_max_m = self.detector_origin_x_m + float(
            detector_meta["width_m"]
        )
        self.gap_bounds_z_m = tuple(
            (float(lo), float(hi))
            for lo, hi in detector_meta["gap_bounds_z_m"]
        )
        if len(self.gap_bounds_z_m) != self.n_gaps:
            raise WorldDefinitionError(
                "RPC WORLD object gap metadata does not match configuration"
            )

        self.spacer_centers_by_gap = [
            self.detector_origin_x_m + centers_mm * 1e-3
            for centers_mm in spacer_centers_by_gap_mm(cfg, layout)
        ]
        if all(len(centers) == 1 for centers in self.spacer_centers_by_gap):
            self.spacer_centers = np.asarray(
                [centers[0] for centers in self.spacer_centers_by_gap]
            )

        self._build_elements()
        self._identify_interface_rows()
        self._build_dual_widths()
        self._build_deposition_geometry()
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
        if hasattr(self, "deposition_wx"):
            self._refresh_irradiation_profile()

    def _refresh_irradiation_profile(self) -> None:
        block = self.cfg.get("irradiation", {})
        self.irradiation_profile_name = str(block.get("profile", "uniform"))
        self.irradiation_normalization = str(block.get("normalization", "mean"))
        active = self.deposition_wx > 0.0
        if np.count_nonzero(active) < 2:
            raise WorldDefinitionError(
                "detector surface must contain at least two x nodes for irradiation"
            )
        local_x = self.x[active] - self.detector_origin_x_m
        local_flux = local_flux_density_Hz_cm2(
            local_x,
            self.deposition_wx[active],
            self._flux_Hz_cm2,
            self.cfg,
        )
        self.local_flux_Hz_cm2 = np.zeros(self.nx, dtype=float)
        self.local_flux_Hz_cm2[active] = local_flux

    def node(self, j, i):
        return j * self.nx + i

    def _build_elements(self):
        raster = rasterize_world_materials(
            self.world,
            self.x,
            self.z,
            self.materials,
        )
        self.world_raster = raster
        self.material_id_elem = raster.material_id_elem
        self.world_region_id_elem = raster.region_id_elem
        self.world_object_id_elem = raster.object_id_elem
        self.world_role_elem = raster.role_elem
        self.epsr_elem = raster.epsilon_r_elem
        self.sigma_elem = raster.sigma_S_m_elem

        self.region_elem = np.full(
            self.epsr_elem.shape,
            REGION_OTHER,
            dtype=np.int8,
        )
        self.region_elem[self.world_role_elem == "resistive_plate"] = REGION_GLASS
        self.region_elem[self.world_role_elem == "gas_gap"] = REGION_GAS
        self.region_elem[self.world_role_elem == "spacer"] = REGION_SPACER
        self.gap_index_elem = np.full(
            self.epsr_elem.shape,
            -1,
            dtype=np.int8,
        )
        for region in self.world.regions:
            if region.role != "gas_gap":
                continue
            gap_index = int(region.metadata["gap_index"])
            self.gap_index_elem[self.world_region_id_elem == region.region_id] = gap_index

        self.gas_elem = self.region_elem == REGION_GAS
        self.spacer_elem = self.region_elem == REGION_SPACER
        self.elem_area = self.dz[:, None] * self.dx[None, :]

    def _identify_interface_rows(self):
        lowers = []
        uppers = []
        for gap_lo, gap_hi in self.gap_bounds_z_m:
            lo = int(np.argmin(np.abs(self.z - gap_lo)))
            hi = int(np.argmin(np.abs(self.z - gap_hi)))
            if abs(self.z[lo] - gap_lo) > 1e-10:
                raise ValueError("z mesh missing lower gap interface")
            if abs(self.z[hi] - gap_hi) > 1e-10:
                raise ValueError("z mesh missing upper gap interface")
            lowers.append(lo)
            uppers.append(hi)

        self.lower_interface_rows = np.asarray(lowers)
        self.upper_interface_rows = np.asarray(uppers)

        outside_detector = (
            (self.x < self.detector_x_min_m - 1e-15)
            | (self.x > self.detector_x_max_m + 1e-15)
        )
        blocked = np.broadcast_to(
            outside_detector,
            (self.n_gaps, self.nx),
        ).copy()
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
        self.deposition_wx = deposition_dual_widths_on_span(
            self.x,
            self.detector_x_min_m,
            self.detector_x_max_m,
        )

    def _build_deposition_geometry(self):
        x_index = np.arange(self.nx, dtype=int)
        lower_nodes = np.vstack(
            [row * self.nx + x_index for row in self.lower_interface_rows]
        )
        upper_nodes = np.vstack(
            [row * self.nx + x_index for row in self.upper_interface_rows]
        )
        self.deposition_geometry = LocalGapColumnGeometry(
            lower_nodes=lower_nodes,
            upper_nodes=upper_nodes,
            dual_width_x_m=self.deposition_wx,
            depth_m=self.depth,
            blocked_columns=self.blocked_columns,
            n_eqs_nodes=self.N,
            x_m=self.x,
            spacer_side_area_m2=spacer_side_area_m2(
                self.spacer_shape,
                gap_m=self.gap,
                fishing_line_diameter_m=self.fishing_line_diameter,
                depth_m=self.depth,
            ),
            surface_id_prefix=RPC_OBJECT_ID,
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

    def deposition_result(self, V):
        """Run Step 1 and assemble all physical receivers into EQS I_dep."""

        result = evaluate_gap_column_deposition(
            E_V_m=self.gap_effective_fields(V),
            E0_V_m=self.E0,
            local_flux_Hz_cm2=self.local_flux_Hz_cm2,
            geometry=self.deposition_geometry,
            cfg=self.cfg,
        )
        return assemble_spacer_idep_to_eqs(
            result,
            local_flux_Hz_cm2=self.local_flux_Hz_cm2,
            x_m=self.x,
            z_m=self.z,
            nx=self.nx,
            gap_bounds_z_m=self.gap_bounds_z_m,
            spacer_shape=self.spacer_shape,
            depth_m=self.depth,
        )

    def source_vector(self, V):
        """Compatibility wrapper returning (I_dep, local gap j)."""

        deposition = self.deposition_result(V)
        return deposition.current_A, deposition.gap_current_density_A_cm2

    def _source_jac(self, V, deposition=None):
        if deposition is None:
            deposition = self.deposition_result(V)
        return local_gap_column_residual_jacobian(
            result=deposition,
            geometry=self.deposition_geometry,
            E0_V_m=self.E0,
            gap_m=self.gap,
            global_to_free=self.global_to_free,
        )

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
            deposition = self.deposition_result(V)
            I = deposition.current_A
            F = (
                base @ vf
                - rhs_const
                - I[self.free_idx]
            )
            J = (
                base
                + self._source_jac(V, deposition)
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
