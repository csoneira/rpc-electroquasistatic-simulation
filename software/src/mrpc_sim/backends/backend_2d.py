from __future__ import annotations

"""Current x-z implementation of the simulation backend contract.

Keep WORLD construction, mesh interpretation, and model selection here. A 3D
backend should implement the same entry points in a sibling module without
changing proposal expansion or operation scheduling.
"""

import numpy as np
from copy import deepcopy

from mrpc_sim.backends.serialization import jsonable


class TwoDBackend:
    dimension = "2D"

    def physical_config_projection(self, cfg: dict) -> dict:
        """Remove 2D numerical controls while retaining resolved physics inputs."""

        projected = deepcopy(cfg)
        # DOMAIN selects the numerical subregion and its natural insulating
        # cut faces; it does not alter the physical detector definition.
        projected.pop("domain", None)
        projected.pop("electrostatics2d", None)
        projected.pop("storage", None)
        temporal = projected.get("temporal2d")
        if isinstance(temporal, dict):
            for key in ("mesh", "newton", "adaptive_time", "spacer_shapes"):
                temporal.pop(key, None)
            if not temporal:
                projected.pop("temporal2d", None)
        return projected

    def numerical_policy(self, cfg: dict) -> dict[str, dict]:
        """Extract this backend's mesh and solver settings from its config."""

        block = cfg.get("temporal2d", {})
        return {
            "mesh": block.get("mesh", {}),
            "time_integration": block.get("adaptive_time", {}),
            "solver": block.get("newton", {}),
        }

    def point_manifest(self, spec) -> dict:
        """Serialize the 2D backend's supported point specifications."""

        from mrpc_sim.storage.fingerprint import world_point_physical_fingerprint
        from mrpc_sim.shared.phase_space import WorldRPCSpec
        from mrpc_sim.backends.two_d_types import DirectRPC2DSpec, LayeredGlassRPC2DSpec

        common = {
            "point_id": spec.point_id,
            "label": spec.label,
            "layout": spec.layout,
            "spacer_shape": spec.spacer_shape,
            "dimension": getattr(spec, "dimension", "2D"),
            "cfg": jsonable(spec.cfg),
        }
        if isinstance(spec, WorldRPCSpec):
            return {
                "type": "WorldRPCSpec",
                **common,
                "physical_fingerprint": world_point_physical_fingerprint(spec),
                "rho_ohm_cm": float(spec.rho_ohm_cm),
                "rate_hz_cm2": float(spec.rate_hz_cm2),
            }
        if isinstance(spec, DirectRPC2DSpec):
            return {
                "type": "DirectRPC2DSpec",
                **common,
                "x_nodes_m": jsonable(spec.x_nodes_m),
                "z_nodes_m": jsonable(spec.z_nodes_m),
                "rho_ohm_m": float(spec.rho_ohm_m),
                "rate_hz_cm2": float(spec.rate_hz_cm2),
            }
        if isinstance(spec, LayeredGlassRPC2DSpec):
            return {
                "type": "LayeredGlassRPC2DSpec",
                **common,
                "x_nodes_m": jsonable(spec.x_nodes_m),
                "z_nodes_m": jsonable(spec.z_nodes_m),
                "plate_thicknesses_mm": jsonable(spec.plate_thicknesses_mm),
                "plate_rho_ohm_cm": jsonable(spec.plate_rho_ohm_cm),
                "rate_hz_cm2": float(spec.rate_hz_cm2),
            }
        raise TypeError(f"unsupported 2D point specification {type(spec)!r}")

    def build_model(self, spec):
        """Build the 2D model for a canonical point or explicit-grid validation."""

        # Import types lazily to keep the backend independent of proposal planning
        # initialization and avoid a simulation <-> backend import cycle.
        from mrpc_sim.stage0_setup.rpc_environment import build_rpc_world_environment
        from mrpc_sim.stage0_setup.rpc_world import build_rpc_world_mesh, build_rpc_world_setup
        from mrpc_sim.stage0_setup.world_slice import slice_rpc_world_setup
        from mrpc_sim.stage0_setup.simulation_domain import clip_world_setup_to_domain
        from mrpc_sim.shared.phase_space import WorldRPCSpec
        from mrpc_sim.backends.two_d_types import DirectRPC2DSpec, LayeredGlassRPC2DSpec
        from mrpc_sim.stage1_run.step_2_eqs_evolution.spatial_model_2d import RPC2DSpatialModel
        from dataclasses import replace

        if isinstance(spec, LayeredGlassRPC2DSpec):
            from mrpc_sim.stage1_run.step_2_eqs_evolution.validation_layered_stack import LayeredGlassRPC2DSpatialModel

            return LayeredGlassRPC2DSpatialModel(
                np.asarray(spec.x_nodes_m, dtype=float),
                np.asarray(spec.z_nodes_m, dtype=float),
                layout=spec.layout,
                spacer_shape=spec.spacer_shape,
                plate_thicknesses_mm=np.asarray(spec.plate_thicknesses_mm, dtype=float),
                plate_rho_ohm_cm=np.asarray(spec.plate_rho_ohm_cm, dtype=float),
                flux_Hz_cm2=float(spec.rate_hz_cm2),
                cfg=spec.cfg,
            )

        if isinstance(spec, DirectRPC2DSpec):
            setup = build_rpc_world_setup(
                spec.cfg,
                spec.layout,
                spec.spacer_shape,
                float(spec.rho_ohm_m),
            )
            return RPC2DSpatialModel(
                np.asarray(spec.x_nodes_m, dtype=float),
                np.asarray(spec.z_nodes_m, dtype=float),
                spec.layout,
                spec.spacer_shape,
                float(spec.rho_ohm_m),
                float(spec.rate_hz_cm2),
                spec.cfg,
                world=setup.active_world,
                materials=setup.materials,
            )

        if not isinstance(spec, WorldRPCSpec):
            raise TypeError(f"unsupported 2D simulation point {type(spec)!r}")

        if spec.cfg.get("geometry_slice_2d") is not None:
            cfg = deepcopy(spec.cfg)
            geometry3d = cfg.get("geometry3d", {}) or {}
            if geometry3d.get("spacer_geometry") == "disk":
                cfg["geometry"]["spacer_width_mm"] = float(
                    geometry3d["disk_spacer_diameter_mm"]
                )
            spec = replace(spec, cfg=cfg)

        rho_ohm_m = float(spec.rho_ohm_cm) / 100.0
        setup = build_rpc_world_setup(spec.cfg, spec.layout, spec.spacer_shape, rho_ohm_m)
        if spec.cfg.get("geometry_slice_2d") is not None:
            setup = slice_rpc_world_setup(setup, spec.cfg)
        setup = clip_world_setup_to_domain(setup, spec.cfg, dimension="2D")
        world = setup.active_world
        environment = build_rpc_world_environment(world, setup.materials, spec.cfg)
        world = replace(world, environment=environment)
        x_nodes, z_nodes = build_rpc_world_mesh(spec.cfg, setup, spec.layout, spec.spacer_shape)
        return RPC2DSpatialModel(
            x_nodes,
            z_nodes,
            spec.layout,
            spec.spacer_shape,
            rho_ohm_m,
            float(spec.rate_hz_cm2),
            spec.cfg,
            world=world,
            materials=setup.materials,
        )

    def build_from_world_setup(self, spec, setup, mesh_nodes=None):
        """Construct the 2D model from an explicitly prepared 2D WORLD."""

        from dataclasses import replace
        from mrpc_sim.stage0_setup.rpc_environment import build_rpc_world_environment
        from mrpc_sim.stage0_setup.rpc_world import RPCWorldSetup, build_rpc_world_mesh
        from mrpc_sim.stage0_setup.simulation_domain import clip_world_setup_to_domain
        from mrpc_sim.shared.phase_space import WorldRPCSpec
        from mrpc_sim.stage1_run.step_2_eqs_evolution.spatial_model_2d import RPC2DSpatialModel

        if not isinstance(spec, WorldRPCSpec):
            raise TypeError("prepared WORLD studies require WorldRPCSpec")
        if not isinstance(setup, RPCWorldSetup):
            raise TypeError("setup must be RPCWorldSetup")
        setup = clip_world_setup_to_domain(setup, spec.cfg, dimension="2D")
        materials = dict(setup.materials)
        world = setup.active_world
        environment = build_rpc_world_environment(world, materials, spec.cfg)
        world = replace(world, environment=environment)
        prepared = replace(setup, simulation_domain=world, materials=materials)
        if mesh_nodes is None:
            x_nodes, z_nodes = build_rpc_world_mesh(
                spec.cfg, prepared, spec.layout, spec.spacer_shape
            )
        else:
            x_nodes = np.asarray(mesh_nodes[0], dtype=float)
            z_nodes = np.asarray(mesh_nodes[1], dtype=float)
        rho_ohm_m = float(spec.rho_ohm_cm) / 100.0
        return RPC2DSpatialModel(
            x_nodes,
            z_nodes,
            spec.layout,
            spec.spacer_shape,
            rho_ohm_m,
            float(spec.rate_hz_cm2),
            spec.cfg,
            world=world,
            materials=materials,
        )

    def primitive_spatial_arrays(self, model) -> dict[str, np.ndarray]:
        """Return mesh topology and materials independently of the potential."""

        from mrpc_sim.shared.physics import EPS0

        return {
            "x_nodes_m": np.asarray(model.x, dtype=float),
            "z_nodes_m": np.asarray(model.z, dtype=float),
            "region_elem": np.asarray(model.region_elem),
            "gap_index_elem": np.asarray(model.gap_index_elem),
            "material_conductivity_S_m": np.asarray(model.sigma_elem, dtype=float),
            "material_permittivity_F_m": EPS0 * np.asarray(model.epsr_elem, dtype=float),
            "blocked_columns": np.asarray(model.blocked_columns),
        }
