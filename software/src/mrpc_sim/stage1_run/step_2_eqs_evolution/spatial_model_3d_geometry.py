from __future__ import annotations

"""3D WORLD-to-mesh construction, material mapping, and deposition geometry."""

import warnings

import numpy as np
from scipy.ndimage import label as label_components

from mrpc_sim.shared.config import preserve_3d_material_interfaces
from mrpc_sim.shared.physics import EPS0
from mrpc_sim.stage0_setup.world import WorldDefinitionError
from mrpc_sim.stage0_setup.geometry_dimensions import detector_domain_y_mm
from mrpc_sim.stage0_setup.world_mesh import EQSMaterial2D
from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import LocalGapColumnGeometry
from .projected_area import active_patch_areas, clipped_dual_edges


class RPC3DGeometryMixin:
    """Construct spatial axes and geometry-derived per-cell material fields."""

    def _install_electrode_materials(self):
        """Register finite-volume materials for optional patterned 3D coatings."""
        if self.electrode_cfg is None:
            return
        block = self.electrode_cfg
        base = str(block.get("base_material", "")).strip().lower()
        if base not in {"copper", "resistive_paint"}:
            raise WorldDefinitionError(
                "geometry3d.electrode_model.base_material must be copper or resistive_paint"
            )
        film_thickness_m = float(block["layer_thickness_mm"])*1e-3
        if not np.isfinite(film_thickness_m) or film_thickness_m <= 0.0:
            raise WorldDefinitionError("electrode layer thickness must be positive")
        epsilon = float(block.get("epsilon_r", 1.0))
        if not np.isfinite(epsilon) or epsilon <= 0.0:
            raise WorldDefinitionError("electrode_model.epsilon_r must be positive")
        if base == "copper":
            material_id = "__runtime_rpc_copper_electrode__"
            conductivity = float(block.get("conductivity_S_m", 5.8e7))
            kind = "copper_electrode"
        else:
            material_id = "__runtime_rpc_paint_electrode__"
            sheet_resistance = float(block["surface_resistivity_ohm_square"])
            if not np.isfinite(sheet_resistance) or sheet_resistance <= 0.0:
                raise WorldDefinitionError("paint surface resistivity must be positive")
            conductivity = 1.0 / (sheet_resistance * film_thickness_m)
            kind = "resistive_paint_electrode"
        if not np.isfinite(conductivity) or conductivity <= 0.0:
            raise WorldDefinitionError("electrode conductivity must be positive")
        self.materials[material_id] = EQSMaterial2D(
            material_id, epsilon_r=epsilon, sigma_S_m=conductivity, kind=kind,
            metadata={"geometry3d_electrode_model": block},
        )
        pattern = str(block.get("silver_pattern", "none")).strip().lower()
        if pattern not in {"none", "frame", "frame_cross"}:
            raise WorldDefinitionError(
                "electrode_model.silver_pattern must be none, frame, or frame_cross"
            )
        if pattern != "none":
            if base != "resistive_paint":
                raise WorldDefinitionError("silver pattern overlays require resistive_paint")
            width_m = float(block["silver_width_mm"]) * 1e-3
            thickness_m = float(block["silver_thickness_mm"]) * 1e-3
            inset_m = float(block.get(
                "frame_centerline_inset_mm", block.get("frame_inset_mm")
            )) * 1e-3
            detector_side_m = min(
                float(self.cfg["geometry"]["domain_mm"]),
                detector_domain_y_mm(self.cfg),
            ) * 1e-3
            if min(width_m, thickness_m, inset_m) <= 0.0:
                raise WorldDefinitionError("silver width, thickness and frame inset must be positive")
            if inset_m <= 0.5*width_m or inset_m+0.5*width_m >= detector_side_m/2.0:
                raise WorldDefinitionError("silver frame must fit inside the detector footprint")
            silver_sigma = float(block.get("silver_conductivity_S_m", 6.3e7))
            if not np.isfinite(silver_sigma) or silver_sigma <= 0.0:
                raise WorldDefinitionError("silver conductivity must be positive")
            silver_epsilon = float(block.get("silver_epsilon_r", 1.0))
            if not np.isfinite(silver_epsilon) or silver_epsilon <= 0.0:
                raise WorldDefinitionError("silver relative permittivity must be positive")
            self.materials["__runtime_rpc_silver_electrode__"] = EQSMaterial2D(
                "__runtime_rpc_silver_electrode__",
                epsilon_r=silver_epsilon,
                sigma_S_m=silver_sigma,
                kind="silver_electrode",
                metadata={"geometry3d_electrode_model": block},
            )

    def _electrode_feature_edges_m(self, axis: str) -> list[float]:
        """Feature boundaries for mesh conformity/refinement around ribbons."""
        block = self.electrode_cfg
        if not block or str(block.get("silver_pattern", "none")) == "none":
            return []
        origin_x = float(self.cfg.get("world", {}).get("detector_origin_x_mm", 0.0)) * 1e-3
        lengths = {
            "x": float(self.cfg["geometry"]["domain_mm"]) * 1e-3,
            "y": detector_domain_y_mm(self.cfg) * 1e-3,
        }
        length = lengths[axis]
        inset = float(block.get("frame_centerline_inset_mm", block.get("frame_inset_mm"))) * 1e-3
        width = float(block["silver_width_mm"]) * 1e-3
        values = [
            (origin_x + value if axis == "x" else value - 0.5 * length)
            for value in (inset-0.5*width, inset+0.5*width,
                          length-inset-0.5*width, length-inset+0.5*width)
        ]
        if block.get("silver_pattern") == "frame_cross":
            values.extend(
                (origin_x + 0.5*length + offset if axis == "x" else offset)
                for offset in (-0.5*width, 0.5*width)
            )
        if axis == "x":
            values.extend((origin_x, origin_x + length))
        return values

    def _electrode_z_interfaces_m(self) -> list[float]:
        block = self.electrode_cfg
        if not block:
            return []
        detector = self.world.object("rpc_detector_0").metadata["bounds"]
        base_thickness = float(block["layer_thickness_mm"]) * 1e-3
        silver_thickness = (
            float(block.get("silver_thickness_mm", 0.0))*1e-3
            if block.get("silver_pattern", "none") != "none" else 0.0
        )
        return [
            detector.z_min_m-base_thickness-silver_thickness,
            detector.z_min_m-base_thickness,
            detector.z_min_m,
            detector.z_max_m,
            detector.z_max_m+base_thickness,
            detector.z_max_m+base_thickness+silver_thickness,
        ]

    def _electrode_lateral_mask(self, X, Y, *, silver_only=False):
        block = self.electrode_cfg
        origin_x = float(self.cfg.get("world", {}).get("detector_origin_x_mm", 0.0))*1e-3
        width_x = float(self.cfg["geometry"]["domain_mm"])*1e-3
        width_y = detector_domain_y_mm(self.cfg)*1e-3
        x_local = X-origin_x
        y_local = Y+0.5*width_y
        inside = (x_local >= 0.0) & (x_local <= width_x) & (y_local >= 0.0) & (y_local <= width_y)
        pattern = str(block.get("silver_pattern", "none")).lower()
        if not silver_only or pattern == "none":
            return inside
        width = float(block["silver_width_mm"])*1e-3
        inset = float(block.get("frame_centerline_inset_mm", block.get("frame_inset_mm")))*1e-3
        left_lo, left_hi = inset-0.5*width, inset+0.5*width
        right_lo, right_hi = width_x-inset-0.5*width, width_x-inset+0.5*width
        low_lo, low_hi = inset-0.5*width, inset+0.5*width
        high_lo, high_hi = width_y-inset-0.5*width, width_y-inset+0.5*width
        inner_x = (x_local >= inset) & (x_local <= width_x-inset)
        inner_y = (y_local >= inset) & (y_local <= width_y-inset)
        frame = (
            ((((x_local >= left_lo) & (x_local <= left_hi))
              | ((x_local >= right_lo) & (x_local <= right_hi))) & inner_y)
            | ((((y_local >= low_lo) & (y_local <= low_hi))
                | ((y_local >= high_lo) & (y_local <= high_hi))) & inner_x)
        )
        if pattern == "frame_cross":
            center_x, center_y = 0.5*width_x, 0.5*width_y
            inner_x_start, inner_x_end = inset+0.5*width, width_x-inset-0.5*width
            inner_y_start, inner_y_end = inset+0.5*width, width_y-inset-0.5*width
            cross = (
                ((x_local >= inner_x_start) & (x_local <= inner_x_end)
                 & (np.abs(y_local-center_y) <= 0.5*width))
                | ((y_local >= inner_y_start) & (y_local <= inner_y_end)
                   & (np.abs(x_local-center_x) <= 0.5*width))
            )
            frame |= cross
        return inside & frame

    def _rasterize_electrode_layers(self, X, Y, Z):
        """Add full-area electrode films and optional silver traces in x-y."""
        if not self.electrode_cfg:
            return
        block = self.electrode_cfg
        detector = self.world.object("rpc_detector_0").metadata["bounds"]
        thickness = float(block["layer_thickness_mm"])*1e-3
        base_id = (
            "__runtime_rpc_copper_electrode__"
            if str(block["base_material"]).lower() == "copper"
            else "__runtime_rpc_paint_electrode__"
        )
        lateral = self._electrode_lateral_mask(X, Y)
        bottom = lateral & (Z <= detector.z_min_m) & (Z >= detector.z_min_m-thickness)
        top = lateral & (Z >= detector.z_max_m) & (Z <= detector.z_max_m+thickness)
        self.material_id_elem[bottom | top] = base_id
        self.role_elem[bottom | top] = "electrode_coating"
        if str(block.get("silver_pattern", "none")).lower() == "none":
            return
        silver_thickness = float(block["silver_thickness_mm"])*1e-3
        silver_mask_xy = self._electrode_lateral_mask(X, Y, silver_only=True)
        silver_bottom = (
            silver_mask_xy & (Z < detector.z_min_m-thickness)
            & (Z >= detector.z_min_m-thickness-silver_thickness)
        )
        silver_top = (
            silver_mask_xy & (Z > detector.z_max_m+thickness)
            & (Z <= detector.z_max_m+thickness+silver_thickness)
        )
        self.material_id_elem[silver_bottom | silver_top] = "__runtime_rpc_silver_electrode__"
        self.role_elem[silver_bottom | silver_top] = "electrode_trace"

    def _disk_spacer_centers_m(self, gap_index: int | None = None):
        geometry3d = self.cfg.get("geometry3d", {})
        if geometry3d.get("spacer_geometry") != "disk":
            return []
        centers_by_gap = geometry3d.get("disk_spacer_centers_xy_mm_by_gap")
        if centers_by_gap is not None:
            if (
                not isinstance(centers_by_gap, list)
                or len(centers_by_gap) != int(self.cfg["geometry"]["n_gaps"])
            ):
                raise WorldDefinitionError(
                    "geometry3d.disk_spacer_centers_xy_mm_by_gap must have one list per gas gap"
                )
            if gap_index is None:
                raw_centers = [pair for layer in centers_by_gap for pair in layer]
            else:
                raw_centers = centers_by_gap[gap_index]
        else:
            raw_centers = geometry3d.get("disk_spacer_centers_xy_mm", [])
        centers = np.asarray(raw_centers, dtype=float)
        if centers.ndim != 2 or centers.shape[1] != 2 or not len(centers) or not np.isfinite(centers).all():
            raise WorldDefinitionError(
                "3D disk spacers require finite [x,y] center pairs in every gas gap"
            )
        diameter = float(geometry3d.get("disk_spacer_diameter_mm", 0.0))
        if not np.isfinite(diameter) or diameter <= 0.0:
            raise WorldDefinitionError("3D disk spacers require positive disk_spacer_diameter_mm")
        radius_mm = 0.5 * diameter
        domain_x_mm = float(self.cfg["geometry"]["domain_mm"])
        domain_y_mm = detector_domain_y_mm(self.cfg)
        if (
            np.any(centers[:, 0] < radius_mm)
            or np.any(centers[:, 0] > domain_x_mm - radius_mm)
            or np.any(np.abs(centers[:, 1]) > 0.5 * domain_y_mm - radius_mm)
        ):
            raise WorldDefinitionError(
                "3D disk spacers must fit inside the configured detector x-y footprint"
            )
        x_origin = float(self.cfg.get("world", {}).get("detector_origin_x_mm", 0.0))
        # x is local to the detector's left edge; y is relative to the RPC centre.
        return [(x_origin * 1e-3 + x * 1e-3, y * 1e-3) for x, y in centers]

    def _disk_spacer_refinement_m(self):
        geometry3d = self.cfg.get("geometry3d", {})
        if geometry3d.get("spacer_geometry") != "disk":
            return self._spacer_refinement_mm()
        diameter_mm = float(geometry3d["disk_spacer_diameter_mm"])
        mesh_cfg = self.cfg.get("temporal3d", {}).get("mesh", {})
        requested_mm = float(mesh_cfg.get(
            "disk_spacer_refinement_mm",
            mesh_cfg.get("spacer_refinement_mm", diameter_mm / 4.0),
        ))
        if not np.isfinite(requested_mm) or requested_mm <= 0.0:
            raise WorldDefinitionError("temporal3d.mesh disk-spacer refinement must be positive")
        # Disk refinement is a computational choice. The mesh may deliberately
        # under-resolve spacers for setup checks and coarse preflight runs.
        return requested_mm * 1e-3

    def _build_deposition_geometry(self):
        """Create a local avalanche source patch for each x-y cell and gap."""
        detector_x0 = float(self.cfg.get("world", {}).get("detector_origin_x_mm", 0.0)) * 1e-3
        detector_x1 = detector_x0 + float(self.cfg["geometry"]["domain_mm"]) * 1e-3
        detector_y_half = 0.5 * detector_domain_y_mm(self.cfg) * 1e-3
        X, Y = np.meshgrid(self.x, self.y, indexing="xy")
        def clipped_dual_widths(nodes, lower, upper):
            edges = np.empty(len(nodes) + 1, dtype=float)
            edges[0], edges[-1] = nodes[0], nodes[-1]
            edges[1:-1] = 0.5 * (nodes[:-1] + nodes[1:])
            return np.maximum(0.0, np.minimum(edges[1:], upper) - np.maximum(edges[:-1], lower))

        wx_patch = clipped_dual_widths(self.x, detector_x0, detector_x1)
        wy_patch = clipped_dual_widths(self.y, -detector_y_half, detector_y_half)
        active = (wy_patch[:, None] * wx_patch[None, :]) > 0.0
        blocked_xy = np.broadcast_to(
            ~active, (int(self.cfg["geometry"]["n_gaps"]), *active.shape)
        ).copy()
        for region in self.world.regions:
            if region.role not in {"spacer", "side_closure"}:
                continue
            geometry = region.geometry
            z_mid = 0.5 * (region.bounds.z_min_m + region.bounds.z_max_m)
            if geometry.get("type") == "circle":
                cx = float(geometry["center_x_m"])
                cz = float(geometry["center_z_m"])
                radius = float(geometry["radius_m"])
                in_cross_section = (X - cx) ** 2 + (z_mid - cz) ** 2 <= radius**2 + 1e-18
            else:
                in_cross_section = (
                    (X >= region.bounds.x_min_m) & (X <= region.bounds.x_max_m)
                    & (z_mid >= region.bounds.z_min_m - 1e-12)
                    & (z_mid <= region.bounds.z_max_m + 1e-12)
                )
            y_half = self._region_y_half_width(region)
            blocked = in_cross_section & (np.abs(Y) <= y_half + 1e-12)
            gap_index = region.metadata.get("gap_index")
            if gap_index is None:
                blocked_xy |= blocked
            else:
                blocked_xy[int(gap_index)] |= blocked

        # A true disk spacer is a cylinder whose axis is normal to the plates:
        # its circular footprint lies in x-y and it spans the gas gap in z.
        # Keep its irradiation footprint out of the avalanche source patches.
        disk_cfg = self.cfg.get("geometry3d", {})
        if disk_cfg.get("spacer_geometry") == "disk":
            radius = 0.5 * float(disk_cfg["disk_spacer_diameter_mm"]) * 1e-3
            for gap_index in range(int(self.cfg["geometry"]["n_gaps"])):
                for center_x, center_y in self._disk_spacer_centers_m(gap_index):
                    blocked_xy[gap_index] |= (
                        (X - center_x) ** 2 + (Y - center_y) ** 2 <= radius**2 + 1e-18
                    )

        patch_area = np.where(active, wy_patch[:, None] * wx_patch[None, :], 0.0)
        rule = self.cfg.get("temporal3d", {}).get("mesh", {}).get(
            "deposition_patch_rule", "node_mask"
        )
        if rule not in {"node_mask", "fractional"}:
            raise WorldDefinitionError("deposition_patch_rule must be node_mask or fractional")
        fractional_areas = None
        if rule == "fractional":
            x_edges = clipped_dual_edges(self.x, detector_x0, detector_x1)
            y_edges = clipped_dual_edges(self.y, -detector_y_half, detector_y_half)
            fractional_areas = np.empty(blocked_xy.shape)
            for gap_index in range(self.n_gaps):
                rectangles = []
                for region in self.world.regions:
                    if region.role not in {"spacer", "side_closure"}:
                        continue
                    if region.metadata.get("gap_index", gap_index) != gap_index:
                        continue
                    bounds = region.bounds
                    x0, x1 = bounds.x_min_m, bounds.x_max_m
                    # A vertical trajectory is obstructed anywhere along the
                    # gas gap, hence the maximum x projection of the x-z shape.
                    if region.geometry.get("type") == "circle":
                        cx = float(region.geometry["center_x_m"])
                        cz = float(region.geometry["center_z_m"])
                        radius = float(region.geometry["radius_m"])
                        offset = max(bounds.z_min_m-cz, cz-bounds.z_max_m, 0.0)
                        half = np.sqrt(max(0.0, radius*radius-offset*offset))
                        x0, x1 = max(x0, cx-half), min(x1, cx+half)
                    center_y = self._region_y_center(region)
                    half_y = self._region_y_half_width(region)
                    if x1 > x0 and half_y > 0.0:
                        rectangles.append((x0, x1, center_y-half_y, center_y+half_y))
                disks = []
                if disk_cfg.get("spacer_geometry") == "disk":
                    radius = 0.5 * float(disk_cfg["disk_spacer_diameter_mm"]) * 1e-3
                    disks = [(cx, cy, radius) for cx, cy in self._disk_spacer_centers_m(gap_index)]
                area = active_patch_areas(x_edges, y_edges, rectangles, disks)
                # Clip only roundoff: both rules use the same nominal dual patches.
                fractional_areas[gap_index] = np.minimum(area, patch_area)
            blocked_xy = fractional_areas == 0.0
        lower_nodes = np.empty((self.n_gaps, self.ny * self.nx), dtype=int)
        upper_nodes = np.empty_like(lower_nodes)
        for gap_index, (lo, hi) in enumerate(self.gap_rows):
            lower_nodes[gap_index] = [
                self.node(lo, j, i) for j in range(self.ny) for i in range(self.nx)
            ]
            upper_nodes[gap_index] = [
                self.node(hi, j, i) for j in range(self.ny) for i in range(self.nx)
            ]
        return LocalGapColumnGeometry(
            lower_nodes=lower_nodes,
            upper_nodes=upper_nodes,
            # Flatten x-y patch area into the width coordinate with unit depth.
            dual_width_x_m=patch_area.reshape(-1),
            depth_m=1.0,
            blocked_columns=blocked_xy.reshape(self.n_gaps, self.ny * self.nx),
            n_eqs_nodes=self.N,
            x_m=None,
            surface_id_prefix="rpc_detector_0",
            fractional_patch_area_m2=(
                None if fractional_areas is None
                else fractional_areas.reshape(self.n_gaps, self.ny * self.nx)
            ),
        )

    @staticmethod
    def _dual_widths(nodes):
        widths = np.empty_like(nodes)
        widths[0] = 0.5 * (nodes[1] - nodes[0])
        widths[-1] = 0.5 * (nodes[-1] - nodes[-2])
        if len(nodes) > 2:
            widths[1:-1] = 0.5 * (nodes[2:] - nodes[:-2])
        return widths

    @staticmethod
    def _subdivide_axis(lower, upper, critical, target_for_interval):
        """Subdivide each geometry-conforming interval with local spacing.

        Unlike inserting feature coordinates into an already uniform grid,
        this avoids accidental tiny sliver cells where a feature nearly
        coincides with a coarse-grid node.
        """
        values = np.asarray(critical, dtype=float)
        values = values[(values >= lower - 1e-12) & (values <= upper + 1e-12)]
        values = np.unique(np.round(np.append(values, (lower, upper)), 14))
        if len(values) < 2 or not np.isclose(values[0], lower) or not np.isclose(values[-1], upper):
            raise WorldDefinitionError("3D mesh must span the WORLD bounds")
        nodes = [float(values[0])]
        for left, right in zip(values[:-1], values[1:]):
            step = float(target_for_interval(0.5 * (left + right)))
            if not np.isfinite(step) or step <= 0.0:
                raise WorldDefinitionError("3D mesh spacing must be finite and positive")
            count = max(1, int(np.ceil((right - left) / step - 1e-12)))
            nodes.extend(np.linspace(left, right, count + 1)[1:].tolist())
        return np.asarray(nodes, dtype=float)

    def _spacer_refinement_mm(self):
        mesh_cfg = self.cfg.get("temporal3d", {}).get("mesh", {})
        spacing_mm = float(mesh_cfg.get("spacer_refinement_mm", 0.0))
        if spacing_mm < 0.0 or not np.isfinite(spacing_mm):
            raise WorldDefinitionError("temporal3d.mesh.spacer_refinement_mm must be finite and non-negative")
        return spacing_mm * 1e-3

    @staticmethod
    def _refine_local_features(mesh_cfg):
        """Whether the mesh should anchor/refine around small geometry details."""
        return bool(mesh_cfg.get("refine_local_features", True))

    @staticmethod
    def _refined_interval(lower, upper, spacing):
        if spacing <= 0.0 or upper <= lower:
            return []
        count = max(1, int(np.ceil((upper - lower) / spacing)))
        return np.linspace(lower, upper, count + 1).tolist()

    def _critical_x(self):
        points = [self.world.bounds.x_min_m, self.world.bounds.x_max_m]
        mesh_cfg = self.cfg.get("temporal3d", {}).get("mesh", {})
        refine_features = self._refine_local_features(mesh_cfg)
        preserve_interfaces = preserve_3d_material_interfaces(mesh_cfg)
        # Finite HV routing is physical geometry, not an optional refinement
        # feature.  Its box boundaries must split the mesh even on deliberately
        # coarse meshes, otherwise cell-centre rasterization can erase a lead.
        points.extend(
            coordinate
            for region in self.world.regions
            if region.role in {"conductive_lead", "metal_electrode"}
            for coordinate in (region.bounds.x_min_m, region.bounds.x_max_m)
        )
        if preserve_interfaces:
            points.extend(
                coordinate
                for region in self.world.regions
                for coordinate in (region.bounds.x_min_m, region.bounds.x_max_m)
            )
        if refine_features:
            points.extend(self._electrode_feature_edges_m("x"))
            for region in self.world.regions:
                points.extend((region.bounds.x_min_m, region.bounds.x_max_m))
                geometry = region.geometry
                if region.role == "spacer" and geometry.get("type") == "circle":
                    center_x = float(geometry["center_x_m"])
                    radius = float(geometry["radius_m"])
                    points.extend((center_x - radius, center_x, center_x + radius))
                    fine = float(mesh_cfg.get("spacer_fine_halfwidth_mm", 0.5)) * 1e-3
                    medium = float(mesh_cfg.get("spacer_medium_halfwidth_mm", 1.5)) * 1e-3
                    for edge in (center_x - radius, center_x, center_x + radius):
                        points.extend((edge - medium, edge - fine, edge + fine, edge + medium))
        disk_cfg = self.cfg.get("geometry3d", {})
        if (refine_features or preserve_interfaces) and disk_cfg.get("spacer_geometry") == "disk":
            radius = 0.5 * float(disk_cfg["disk_spacer_diameter_mm"]) * 1e-3
            near = self._disk_spacer_refinement_m() * 2.0
            for center, _ in self._disk_spacer_centers_m():
                points.extend((center - radius - near, center - radius, center,
                               center + radius, center + radius + near))
        for surface in self.world.surfaces:
            if surface.orientation != "horizontal":
                points.append(surface.coordinate_m)
            else:
                points.extend((surface.span_min_m, surface.span_max_m))
        for point in self.world.points:
            points.append(point.x_m)
        return points

    def _build_x_axis(self, mesh_cfg):
        lower, upper = self.world.bounds.x_min_m, self.world.bounds.x_max_m
        detector_min = float(self.cfg.get("world", {}).get("detector_origin_x_mm", 0.0)) * 1e-3
        detector_max = detector_min + float(self.cfg["geometry"]["domain_mm"]) * 1e-3
        background = float(mesh_cfg.get("dx_background_mm", mesh_cfg.get("dx_mm", 0.5))) * 1e-3
        exterior = float(mesh_cfg.get("dx_exterior_mm", 4.0 * background * 1e3)) * 1e-3
        fine = float(mesh_cfg.get("spacer_fine_dx_mm", 0.125)) * 1e-3
        medium = float(mesh_cfg.get("spacer_medium_dx_mm", 0.25)) * 1e-3
        fine_half = float(mesh_cfg.get("spacer_fine_halfwidth_mm", 0.5)) * 1e-3
        medium_half = float(mesh_cfg.get("spacer_medium_halfwidth_mm", 1.5)) * 1e-3
        spacer_spacing = self._spacer_refinement_mm()
        refine_features = self._refine_local_features(mesh_cfg)
        preserve_interfaces = preserve_3d_material_interfaces(mesh_cfg)
        feature_x = []
        spacer_intervals = []
        disk_centers_x = []
        electrode_edges = self._electrode_feature_edges_m("x") if (refine_features or preserve_interfaces) else []
        electrode_step = float(mesh_cfg.get(
            "electrode_refinement_mm",
            self.electrode_cfg.get("silver_width_mm", 5.0) / 2.0
            if self.electrode_cfg else 2.5,
        )) * 1e-3
        for region in self.world.regions if refine_features else ():
            if region.role != "spacer" or region.geometry.get("type") != "circle":
                continue
            cx = float(region.geometry["center_x_m"])
            radius = float(region.geometry["radius_m"])
            feature_x.extend((cx - radius, cx, cx + radius))
            spacer_intervals.append((cx - radius, cx + radius))
        disk_cfg = self.cfg.get("geometry3d", {})
        if (refine_features or preserve_interfaces) and disk_cfg.get("spacer_geometry") == "disk":
            disk_centers_x = [cx for cx, _ in self._disk_spacer_centers_m()]
            disk_radius = 0.5 * float(disk_cfg["disk_spacer_diameter_mm"]) * 1e-3
            disk_spacing = self._disk_spacer_refinement_m()
            if preserve_interfaces:
                feature_x.extend(
                    coordinate
                    for center_x in disk_centers_x
                    for coordinate in (center_x - disk_radius, center_x, center_x + disk_radius)
                )
                spacer_intervals.extend(
                    (center_x - disk_radius, center_x + disk_radius)
                    for center_x in disk_centers_x
                )
        critical = self._critical_x()

        def target(x):
            if not detector_min <= x <= detector_max:
                return exterior
            distance = min((abs(x - f) for f in feature_x), default=np.inf)
            if distance <= fine_half:
                step = fine
            elif distance <= medium_half:
                step = medium
            else:
                step = background
            if any(a <= x <= b for a, b in spacer_intervals):
                step = min(step, spacer_spacing) if spacer_spacing else step
            if refine_features and disk_centers_x:
                disk_distance = min(abs(x - center) for center in disk_centers_x)
                if disk_distance <= disk_radius + 2.0 * disk_spacing:
                    step = min(step, disk_spacing)
            if electrode_edges and min(abs(x-edge) for edge in electrode_edges) <= 2.0*electrode_step:
                step = min(step, electrode_step)
            return step

        return self._subdivide_axis(lower, upper, critical, target)

    def _critical_z(self):
        points = [self.world.bounds.z_min_m, self.world.bounds.z_max_m]
        points.extend(self._electrode_z_interfaces_m())
        points.extend(
            coordinate
            for region in self.world.regions
            if region.role in {"conductive_lead", "metal_electrode"}
            for coordinate in (region.bounds.z_min_m, region.bounds.z_max_m)
        )
        gap_bounds = self.world.object("rpc_detector_0").metadata["gap_bounds_z_m"]
        for lower, upper in gap_bounds:
            points.extend((lower, upper))
        mesh_cfg = self.cfg.get("temporal3d", {}).get("mesh", {})
        refine_features = self._refine_local_features(mesh_cfg)
        preserve_interfaces = preserve_3d_material_interfaces(mesh_cfg)
        spacer_spacing = self._spacer_refinement_mm()
        if preserve_interfaces:
            points.extend(
                coordinate
                for region in self.world.regions
                for coordinate in (region.bounds.z_min_m, region.bounds.z_max_m)
            )
        if refine_features:
            for region in self.world.regions:
                points.extend((region.bounds.z_min_m, region.bounds.z_max_m))
                if region.geometry.get("type") == "circle":
                    cz = float(region.geometry["center_z_m"])
                    radius = float(region.geometry["radius_m"])
                    points.extend((cz - radius, cz, cz + radius))
                    if spacer_spacing and region.role == "spacer":
                        points.extend(self._refined_interval(
                            cz - radius, cz + radius, spacer_spacing
                        ))
        for surface in self.world.surfaces:
            if surface.orientation == "horizontal":
                points.append(surface.coordinate_m)
            else:
                points.extend((surface.span_min_m, surface.span_max_m))
        for point in self.world.points:
            points.append(point.z_m)
        return points

    def _build_z_axis(self, mesh_cfg):
        lower, upper = self.world.bounds.z_min_m, self.world.bounds.z_max_m
        detector_min = float(self.cfg.get("world", {}).get("detector_origin_z_mm", 0.0)) * 1e-3
        detector_max = detector_min + (
            (self.n_gaps + 1) * float(self.cfg["geometry"]["glass_thickness_mm"])
            + self.n_gaps * float(self.cfg["geometry"]["gap_mm"])
        ) * 1e-3
        gap_step = float(mesh_cfg.get("dz_gap_mm", mesh_cfg.get("dz_mm", 0.25))) * 1e-3
        solid_step = float(mesh_cfg.get("dz_solid_mm", mesh_cfg.get("dz_mm", 0.25))) * 1e-3
        exterior = float(mesh_cfg.get("dz_exterior_mm", 4.0 * solid_step * 1e3)) * 1e-3
        spacer_step = self._spacer_refinement_mm()
        refine_features = self._refine_local_features(mesh_cfg)
        spacer_bands = []
        gap_bounds = self.world.object("rpc_detector_0").metadata["gap_bounds_z_m"]
        for region in self.world.regions if refine_features else ():
            if region.role == "spacer" and region.geometry.get("type") == "circle":
                cz = float(region.geometry["center_z_m"])
                radius = float(region.geometry["radius_m"])
                spacer_bands.append((cz - radius, cz + radius))
        critical = self._critical_z()

        def target(z):
            if not detector_min <= z <= detector_max:
                return exterior
            if any(a <= z <= b for a, b in gap_bounds):
                step = gap_step
            else:
                step = solid_step
            if refine_features and spacer_step and any(a <= z <= b for a, b in spacer_bands):
                step = min(step, spacer_step)
            return step

        return self._subdivide_axis(lower, upper, critical, target)

    def _build_y_axis(self, mesh_cfg):
        step = float(mesh_cfg.get("dy_mm", 2.0)) * 1e-3
        feature_step = float(mesh_cfg.get("dy_feature_mm", step * 1e3)) * 1e-3
        refine_features = self._refine_local_features(mesh_cfg)
        preserve_interfaces = preserve_3d_material_interfaces(mesh_cfg)
        detector_y_half = 0.5 * detector_domain_y_mm(self.cfg) * 1e-3
        critical = [self.y_min_m, self.y_max_m, -detector_y_half, 0.0, detector_y_half]
        geometry3d = self.cfg.get("geometry3d", {})
        detector_length_mm = detector_domain_y_mm(self.cfg)
        spacer_length = min(float(geometry3d.get("spacer_length_mm", detector_length_mm)),
                            detector_length_mm) * 1e-3
        if refine_features:
            critical.extend((-0.5 * spacer_length, 0.5 * spacer_length))
        feed = self.cfg.get("hv_feed", {})
        feed_center = float(feed.get("detector_tap_y_mm", 0.0)) * 1e-3
        feed_depth = float(feed.get("depth_mm", feed.get("width_mm", 2.0))) * 1e-3
        housing_depth = float(feed.get(
            "housing_depth_mm", feed.get("depth_mm", feed.get("width_mm", 2.0))
        )) * 1e-3
        insulation_depth = feed_depth + 2.0 * float(feed.get("insulation_thickness_mm", 0.0)) * 1e-3
        # Keep the physical lead depth and terminal plane represented even if
        # local mesh refinement is disabled.  This guarantees at least one
        # cell-centred material sample inside a finite-depth lead.
        for depth in (feed_depth, housing_depth, insulation_depth):
            critical.extend((feed_center - 0.5 * depth, feed_center + 0.5 * depth))
        critical.append(feed_center)
        if refine_features or preserve_interfaces:
            for region in self.world.regions:
                half_width = self._region_y_half_width(region)
                center = self._region_y_center(region)
                critical.extend((center - half_width, center + half_width))
        disk_cfg = self.cfg.get("geometry3d", {})
        disk_radius = 0.0
        disk_spacing = self._disk_spacer_refinement_m()
        if (refine_features or preserve_interfaces) and disk_cfg.get("spacer_geometry") == "disk":
            disk_radius = 0.5 * float(disk_cfg["disk_spacer_diameter_mm"]) * 1e-3
            for _, center_y in self._disk_spacer_centers_m():
                near = 2.0 * disk_spacing
                if preserve_interfaces:
                    critical.extend((center_y - disk_radius, center_y, center_y + disk_radius))
                if refine_features:
                    critical.extend((center_y - disk_radius - near, center_y - disk_radius,
                                     center_y, center_y + disk_radius,
                                     center_y + disk_radius + near))
        electrode_edges = self._electrode_feature_edges_m("y") if (refine_features or preserve_interfaces) else []
        critical.extend(electrode_edges)
        electrode_step = float(mesh_cfg.get(
            "dy_electrode_refinement_mm",
            self.electrode_cfg.get("silver_width_mm", 5.0) / 2.0
            if self.electrode_cfg else 2.5,
        )) * 1e-3
        feature_half_width = max(0.5 * housing_depth, 0.5 * insulation_depth) if refine_features else 0.0
        return self._subdivide_axis(
            self.y_min_m, self.y_max_m, critical,
            lambda y: (
                disk_spacing if refine_features and disk_radius and
                any(abs(y - center_y) <= disk_radius + 2.0 * disk_spacing
                    for _, center_y in self._disk_spacer_centers_m())
                else min(feature_step, electrode_step)
                if electrode_edges and min(abs(y-edge) for edge in electrode_edges) <= 2.0*electrode_step
                else feature_step if abs(y - feed_center) <= feature_half_width else step
            ),
        )

    def _region_y_center(self, region):
        """Return the finite-y center for a source/feed object or a spacer."""
        if region.role in {"conductive_lead", "connector_insulation", "hv_source_enclosure"}:
            return float(self.cfg.get("hv_feed", {}).get("detector_tap_y_mm", 0.0)) * 1e-3
        return 0.0

    def _region_y_half_width(self, region):
        role = region.role
        block = self.cfg.get("hv_feed", {})
        if role in {"conductive_lead", "connector_insulation"}:
            depth = float(block.get("depth_mm", block.get("width_mm", 2.0))) * 1e-3
            if role == "connector_insulation":
                depth += 2.0 * float(block.get("insulation_thickness_mm", 0.0)) * 1e-3
            return 0.5 * depth
        if role == "hv_source_enclosure":
            return 0.5 * float(
                block.get("housing_depth_mm", block.get("depth_mm", block.get("width_mm", 2.0)))
            ) * 1e-3
        if role == "spacer":
            detector_length_mm = detector_domain_y_mm(self.cfg)
            length = float(self.cfg.get("geometry3d", {}).get(
                "spacer_length_mm", detector_length_mm
            )) * 1e-3
            return 0.5 * min(length, detector_length_mm * 1e-3)
        if region.object_id == "rpc_detector_0":
            # DOMAIN/WORLD clipping must not change the physical detector width.
            return 0.5 * detector_domain_y_mm(self.cfg) * 1e-3
        return 0.5 * (self.y_max_m - self.y_min_m)

    def _rasterize_materials(self):
        xc, yc, zc = 0.5 * (self.x[:-1] + self.x[1:]), 0.5 * (self.y[:-1] + self.y[1:]), 0.5 * (self.z[:-1] + self.z[1:])
        X, Y, Z = np.meshgrid(xc, yc, zc, indexing="xy")
        X, Y, Z = (array.transpose(2, 0, 1) for array in (X, Y, Z))
        shape = (len(zc), len(yc), len(xc))
        self.material_id_elem = np.full(shape, self.world.fill_material_id, dtype=object)
        self.role_elem = np.full(shape, "world_fill", dtype=object)
        self.gap_index_elem = np.full(shape, -1, dtype=np.int8)
        self._rasterize_electrode_layers(X, Y, Z)
        regions = sorted(enumerate(self.world.regions), key=lambda item: (item[1].priority, item[0]))
        for _, region in regions:
            bounds = region.bounds
            mask = ((X >= bounds.x_min_m) & (X <= bounds.x_max_m)
                    & (Z >= bounds.z_min_m) & (Z <= bounds.z_max_m))
            geometry = region.geometry
            kind = str(geometry.get("type", "box"))
            if kind == "circle":
                cx, cz, radius = (float(geometry[key]) for key in ("center_x_m", "center_z_m", "radius_m"))
                mask &= (X - cx) ** 2 + (Z - cz) ** 2 <= radius ** 2
            elif kind == "convex_polygon":
                vertices = np.asarray(geometry["vertices_m"], dtype=float)
                inside = np.ones_like(mask)
                for a, b in zip(vertices, np.roll(vertices, -1, axis=0)):
                    inside &= (b[0] - a[0]) * (Z - a[1]) - (b[1] - a[1]) * (X - a[0]) >= -1e-14
                mask &= inside
            elif kind not in {"box", "rectangle"}:
                raise WorldDefinitionError(f"unsupported 3D WORLD geometry {kind!r}")
            y_half = self._region_y_half_width(region)
            y_center = self._region_y_center(region)
            mask &= np.abs(Y - y_center) <= y_half + 1e-14
            self.material_id_elem[mask] = region.material_id
            self.role_elem[mask] = region.role
            if region.role == "gas_gap":
                self.gap_index_elem[mask] = int(region.metadata["gap_index"])

        # Override gas cells with the physical volume of disk spacers. The
        # base WORLD remains x-z based; this 3D-only inclusion adds the proper
        # circular x-y footprint and full gap-height extent.
        disk_cfg = self.cfg.get("geometry3d", {})
        if disk_cfg.get("spacer_geometry") == "disk":
            diameter_mm = float(disk_cfg["disk_spacer_diameter_mm"])
            gap_bounds = self.world.object("rpc_detector_0").metadata["gap_bounds_z_m"]
            radius = 0.5 * diameter_mm * 1e-3
            material_id = "__runtime_rpc_spacer__"
            if material_id not in self.materials:
                raise WorldDefinitionError("3D disk spacers require the RPC spacer material")
            for gap_index, (z_lo, z_hi) in enumerate(gap_bounds):
                in_gap = (Z >= float(z_lo)) & (Z <= float(z_hi))
                gap_centers = self._disk_spacer_centers_m(gap_index)
                for center_x, center_y in gap_centers:
                    mask = in_gap & ((X - center_x) ** 2 + (Y - center_y) ** 2 <= radius**2)
                    self.material_id_elem[mask] = material_id
                    self.role_elem[mask] = "spacer"
                    self.gap_index_elem[mask] = gap_index

        missing = set(np.unique(self.material_id_elem)).difference(self.materials)
        if missing:
            raise WorldDefinitionError("3D WORLD references undefined materials: " + ", ".join(sorted(missing)))
        self.sigma_elem = np.zeros(shape, dtype=float)
        self.epsr_elem = np.zeros(shape, dtype=float)
        for material_id in np.unique(self.material_id_elem):
            material = self.materials[material_id]
            mask = self.material_id_elem == material_id
            self.sigma_elem[mask] = float(material.sigma_S_m)
            self.epsr_elem[mask] = float(material.epsilon_r)
        self.region_elem = np.full(shape, -1, dtype=np.int8)
        self.region_elem[self.role_elem == "resistive_plate"] = 0
        self.region_elem[self.role_elem == "gas_gap"] = 1
        self.region_elem[self.role_elem == "spacer"] = 2

    def _validate_feed_mesh_connectivity(self):
        """Reject 3D HV-feed meshes whose rasterized lead misses the RPC.

        The source terminals are fixed-potential nodes, but that alone does not
        prove that the cell-centred finite-conductivity feed reaches the plate.
        Check each branch on the actual active mesh after DOMAIN clipping.
        """
        terminals = [
            point for point in self.world.points
            if point.boundary_condition.get("type") == "dirichlet"
            and point.metadata.get("terminal") in {"positive", "return"}
        ]
        if not terminals:
            return

        x = 0.5 * (self.x[:-1] + self.x[1:])
        y = 0.5 * (self.y[:-1] + self.y[1:])
        z = 0.5 * (self.z[:-1] + self.z[1:])
        structure = np.zeros((3, 3, 3), dtype=bool)
        structure[1, 1, :] = True
        structure[1, :, 1] = True
        structure[:, 1, 1] = True

        def region_mask(regions):
            mask = np.zeros(self.material_id_elem.shape, dtype=bool)
            for region in regions:
                bounds = region.bounds
                x_inside = (x >= bounds.x_min_m - 1e-14) & (x <= bounds.x_max_m + 1e-14)
                z_inside = (z >= bounds.z_min_m - 1e-14) & (z <= bounds.z_max_m + 1e-14)
                center_y = self._region_y_center(region)
                half_y = self._region_y_half_width(region)
                y_inside = np.abs(y - center_y) <= half_y + 1e-14
                mask |= z_inside[:, None, None] & y_inside[None, :, None] & x_inside[None, None, :]
            return mask & np.isin(
                self.role_elem,
                ("conductive_lead", "metal_electrode"),
            )

        regions = [
            region for region in self.world.regions
            if region.role in {"conductive_lead", "metal_electrode"}
            and region.metadata.get("electrical_branch") in {"positive", "return"}
        ]

        def branch_was_cut_by_domain(branch):
            full_world = getattr(self.setup, "world", self.world)
            full_regions = {
                region.region_id: region
                for region in full_world.regions
                if region.metadata.get("electrical_branch") == branch
            }
            active_regions = {
                region.region_id: region
                for region in self.world.regions
                if region.metadata.get("electrical_branch") == branch
            }
            if full_regions.keys() != active_regions.keys():
                return True
            for region_id, full in full_regions.items():
                active = active_regions[region_id]
                if any(
                    not np.isclose(getattr(full.bounds, name), getattr(active.bounds, name), atol=1e-12, rtol=0.0)
                    for name in ("x_min_m", "x_max_m", "z_min_m", "z_max_m")
                ):
                    return True
            return False

        for terminal in terminals:
            branch = str(terminal.metadata["terminal"])
            domain_cut = branch_was_cut_by_domain(branch)
            branch_regions = [
                region for region in regions
                if region.metadata.get("electrical_branch") == branch
            ]
            source_regions = [
                region for region in branch_regions if "source_leg" in region.region_id
            ]
            contact_regions = [
                region for region in branch_regions
                if "electrode_coating" in region.region_id
            ]
            if not source_regions or not contact_regions:
                if domain_cut:
                    warnings.warn(
                        f"3D HV {branch} branch is open because DOMAIN clips its "
                        "connector path; the source terminal remains at its finite "
                        "prescribed voltage.",
                        RuntimeWarning,
                        stacklevel=2,
                    )
                    continue
                raise WorldDefinitionError(
                    f"3D HV {branch} feed is missing its source leg or electrode contact "
                    "inside the active DOMAIN"
                )

            branch_mask = region_mask(branch_regions)
            component_ids, _ = label_components(branch_mask, structure=structure)
            source_mask = region_mask(source_regions)
            contact_mask = region_mask(contact_regions)
            ix = int(np.argmin(np.abs(x - terminal.x_m)))
            iy = int(np.argmin(np.abs(y - float(self.cfg.get("hv_feed", {}).get("detector_tap_y_mm", 0.0)) * 1e-3)))
            iz = int(np.argmin(np.abs(z - terminal.z_m)))
            near = tuple(
                slice(max(0, index - 1), min(size, index + 2))
                for index, size in zip((iz, iy, ix), branch_mask.shape)
            )
            seed_labels = np.unique(component_ids[near][source_mask[near]])
            seed_labels = seed_labels[seed_labels != 0]
            reaches_contact = any(
                np.any((component_ids == component_id) & contact_mask)
                for component_id in seed_labels
            )
            if not reaches_contact and not domain_cut:
                raise WorldDefinitionError(
                    f"3D HV {branch} feed is not electrically connected from its terminal "
                    "to the RPC electrode on the active mesh. Increase the mesh resolution "
                    "to resolve the finite lead geometry."
                )
            if not reaches_contact:
                warnings.warn(
                    f"3D HV {branch} branch is open because DOMAIN clips its connector "
                    "path; the source terminal remains at its finite prescribed voltage.",
                    RuntimeWarning,
                    stacklevel=2,
                )
