from __future__ import annotations

"""2D detector geometry, mesh indexing, and deposition-source geometry."""

import numpy as np

from mrpc_sim.stage0_setup.world import RPC_OBJECT_ID, WorldDefinitionError
from mrpc_sim.stage0_setup.world_mesh import deposition_dual_widths_on_span, rasterize_world_materials
from mrpc_sim.stage0_setup.mesh_adaptation_2d import cell_average_material_properties_2d
from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import LocalGapColumnGeometry
from mrpc_sim.stage1_run.step_1_deposition.spacer_idep import spacer_side_area_m2
from mrpc_sim.stage1_run.step_1_deposition.irradiation import local_flux_density_Hz_cm2
from mrpc_sim.stage1_run.step_1_deposition.deposition_models import (
    configured_deposition_backend, ZERO_SPREAD_BACKEND,
)
from .projected_area import active_patch_lengths, clipped_dual_edges, projected_x_interval

REGION_GLASS = 0
REGION_GAS = 1
REGION_SPACER = 2
REGION_OTHER = -1


class RPC2DGeometryMixin:
    """Prepare the x-z finite-volume mesh and detector-specific source geometry."""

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
        averaging = self.cfg.get("temporal2d", {}).get("material_averaging", {})
        if averaging.get("enabled", False):
            samples = int(averaging.get("subcell_samples", 4))
            if samples < 2 or samples > 16:
                raise WorldDefinitionError(
                    "temporal2d.material_averaging.subcell_samples must be between 2 and 16"
                )
            self.epsr_elem, self.sigma_elem = cell_average_material_properties_2d(
                self.world,
                self.materials,
                self.x,
                self.z,
                samples,
            )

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
        for gap_index in range(self.n_gaps):
            lo = int(self.lower_interface_rows[gap_index])
            hi = int(self.upper_interface_rows[gap_index])
            blocked_elements = np.any(
                np.isin(
                    self.world_role_elem[lo:hi, :],
                    ("spacer", "side_closure"),
                ),
                axis=0,
            )
            # Material roles are cell-centered (nx - 1 columns), while the
            # deposition profile is node-centered (nx columns). Block both
            # endpoints of any obstructed cell.
            blocked[gap_index, :-1] |= blocked_elements
            blocked[gap_index, 1:] |= blocked_elements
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
        rule = self.cfg.get("temporal2d", {}).get("mesh", {}).get(
            "deposition_patch_rule", "node_mask"
        )
        if rule not in {"node_mask", "fractional"}:
            raise WorldDefinitionError("deposition_patch_rule must be node_mask or fractional")
        fractional_areas = None
        if rule == "fractional":
            if configured_deposition_backend(self.cfg) != ZERO_SPREAD_BACKEND:
                raise WorldDefinitionError(
                    "fractional deposition patches currently support only zero-spread deposition"
                )
            edges = clipped_dual_edges(self.x, self.detector_x_min_m, self.detector_x_max_m)
            fractional_areas = np.empty((self.n_gaps, self.nx))
            for gap in range(self.n_gaps):
                intervals = [
                    projected_x_interval(region)
                    for region in self.world.regions
                    if region.role in {"spacer", "side_closure"}
                    and region.metadata.get("gap_index", gap) == gap
                ]
                widths = np.minimum(active_patch_lengths(edges, intervals), self.deposition_wx)
                fractional_areas[gap] = widths * self.depth
            self.blocked_columns = fractional_areas == 0.0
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
            fractional_patch_area_m2=fractional_areas,
        )
