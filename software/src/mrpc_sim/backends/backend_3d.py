from __future__ import annotations

"""3D backend for transient EQS proposal runs."""

from copy import deepcopy
from dataclasses import replace

import numpy as np

from mrpc_sim.shared.physics import EPS0


class ThreeDBackend:
    dimension = "3D"

    def numerical_policy(self, cfg: dict) -> dict[str, dict]:
        block = cfg.get("temporal3d", {})
        return {
            "mesh": deepcopy(block.get("mesh", {})),
            "time_integration": deepcopy(block.get("adaptive_time", {})),
            "solver": deepcopy(block.get("newton", {})),
        }

    def physical_config_projection(self, cfg: dict) -> dict:
        from mrpc_sim.backends.backend_2d import TwoDBackend

        projected = TwoDBackend().physical_config_projection(cfg)
        projected.pop("geometry_slice_2d", None)
        temporal = projected.get("temporal3d")
        if isinstance(temporal, dict):
            for key in ("mesh", "newton", "adaptive_time"):
                temporal.pop(key, None)
            if not temporal:
                projected.pop("temporal3d", None)
        return projected

    def point_manifest(self, spec) -> dict:
        from mrpc_sim.storage.fingerprint import world_point_physical_fingerprint
        from mrpc_sim.shared.phase_space import WorldRPCSpec

        if not isinstance(spec, WorldRPCSpec):
            raise TypeError(f"unsupported 3D point specification {type(spec)!r}")
        from mrpc_sim.backends.serialization import jsonable

        return {
            "type": "WorldRPCSpec",
            "point_id": spec.point_id,
            "label": spec.label,
            "layout": spec.layout,
            "spacer_shape": spec.spacer_shape,
            "dimension": "3D",
            "cfg": jsonable(spec.cfg),
            "physical_fingerprint": world_point_physical_fingerprint(spec),
            "rho_ohm_cm": float(spec.rho_ohm_cm),
            "rate_hz_cm2": float(spec.rate_hz_cm2),
        }

    def build_model(self, spec):
        from mrpc_sim.shared.phase_space import WorldRPCSpec
        from mrpc_sim.stage0_setup.rpc_world import build_rpc_world_setup
        from mrpc_sim.stage0_setup.simulation_domain import (
            clip_world_setup_to_domain,
            config_for_domain,
        )
        from mrpc_sim.stage1_run.step_2_eqs_evolution.spatial_model_3d import RPC3DSpatialModel

        if not isinstance(spec, WorldRPCSpec):
            raise TypeError("3D fixed experiments require a WORLD-based RPC point")
        if str(spec.dimension).upper() != "3D":
            raise ValueError("3D backend received a point not tagged dimension='3D'")
        setup = build_rpc_world_setup(
            spec.cfg,
            spec.layout,
            spec.spacer_shape,
            float(spec.rho_ohm_cm) / 100.0,
        )
        setup = clip_world_setup_to_domain(setup, spec.cfg, dimension="3D")
        model_cfg = config_for_domain(spec.cfg, dimension="3D")
        spec = replace(spec, cfg=model_cfg)
        # The 2D factory supplies the x-z route cross-section; the 3D model
        # assigns finite y-width and end effects to those regions.
        return RPC3DSpatialModel(spec, setup)

    def build_from_world_setup(self, spec, setup, mesh_nodes=None):
        from dataclasses import replace
        from mrpc_sim.stage0_setup.simulation_domain import (
            clip_world_setup_to_domain,
            config_for_domain,
        )
        from mrpc_sim.stage1_run.step_2_eqs_evolution.spatial_model_3d import RPC3DSpatialModel

        if mesh_nodes is not None:
            raise ValueError("3D backend builds all three mesh axes from temporal3d config")
        setup = clip_world_setup_to_domain(setup, spec.cfg, dimension="3D")
        spec = replace(spec, cfg=config_for_domain(spec.cfg, dimension="3D"))
        return RPC3DSpatialModel(spec, setup)

    def primitive_spatial_arrays(self, model) -> dict[str, np.ndarray]:
        return {
            "x_nodes_m": np.asarray(model.x, dtype=float),
            "y_nodes_m": np.asarray(model.y, dtype=float),
            "z_nodes_m": np.asarray(model.z, dtype=float),
            "region_elem": np.asarray(model.region_elem),
            "gap_index_elem": np.asarray(model.gap_index_elem),
            "material_conductivity_S_m": np.asarray(model.sigma_elem, dtype=float),
            "material_permittivity_F_m": EPS0 * np.asarray(model.epsr_elem, dtype=float),
        }
