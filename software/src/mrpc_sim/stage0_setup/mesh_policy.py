"""Selected-dimension mesh configuration key and flag contracts.

Requested spacings are not measured mesh spacings. This module does not
modify the geometric subdivision or material representation algorithms.
"""
from __future__ import annotations

from collections.abc import Mapping

from mrpc_sim.stage0_setup.world import WorldDefinitionError


_2D_SPACING = frozenset({
    "x_fine_dx_mm", "x_medium_dx_mm", "x_coarse_dx_mm",
    "x_fine_halfwidth_mm", "x_medium_halfwidth_mm",
    "z_gap_dz_mm", "z_glass_dz_mm",
})
_2D_KEYS = _2D_SPACING | {"deposition_patch_rule"}
_3D_KEYS = frozenset({
    "dx_mm", "dx_background_mm", "dx_exterior_mm",
    "dy_mm", "dy_feature_mm", "dy_electrode_refinement_mm",
    "dz_mm", "dz_gap_mm", "dz_solid_mm", "dz_exterior_mm",
    "spacer_fine_dx_mm", "spacer_medium_dx_mm",
    "spacer_fine_halfwidth_mm", "spacer_medium_halfwidth_mm",
    "spacer_refinement_mm", "disk_spacer_refinement_mm",
    "electrode_refinement_mm", "refine_local_features",
    "preserve_material_interfaces", "deposition_patch_rule",
})
_ADAPTATION_KEYS = frozenset({
    "enabled", "refine", "thicken", "relative_property_tolerance",
    "subcell_samples", "spacing_mm",
})


def _mapping(block, name, keys=None):
    if not isinstance(block, Mapping):
        raise WorldDefinitionError(f"{name} must be an object")
    if keys is not None:
        unknown = set(block) - keys
        if unknown:
            raise WorldDefinitionError(f"unknown {name} controls: {sorted(map(str, unknown))}")
    return block


def _flags(block, name, keys):
    for key in keys:
        if key in block and not isinstance(block[key], bool):
            raise WorldDefinitionError(f"{name}.{key} must be a boolean")


def validate_adaptation(policy):
    name = "temporal2d.mesh_adaptation"
    block = _mapping(policy, name, _ADAPTATION_KEYS)
    _flags(block, name, ("enabled", "refine", "thicken"))
    _mapping(block.get("spacing_mm", {}), f"{name}.spacing_mm",
             {"x_min", "x_max", "z_min", "z_max"})
    return block


def validate_mesh_configuration(cfg, dimension):
    """Check selected mesh keys, including optional 2D auxiliary blocks."""
    dimension = str(dimension).upper()
    if dimension not in {"2D", "3D"}:
        raise WorldDefinitionError(f"unsupported mesh dimension {dimension!r}")
    name = f"temporal{dimension.lower()}"
    temporal = _mapping(cfg.get(name, {}), name)
    mesh = _mapping(temporal.get("mesh", {}), f"{name}.mesh",
                    _2D_KEYS if dimension == "2D" else _3D_KEYS)
    if "deposition_patch_rule" in mesh and mesh["deposition_patch_rule"] not in ("node_mask", "fractional"):
        raise WorldDefinitionError(f"{name}.mesh.deposition_patch_rule must be node_mask or fractional")
    if dimension == "3D":
        _flags(mesh, f"{name}.mesh", ("refine_local_features", "preserve_material_interfaces"))
    else:
        by_shape = _mapping(temporal.get("mesh_by_shape", {}), f"{name}.mesh_by_shape",
                            {"disk", "fishing_line"})
        for shape, overrides in by_shape.items():
            # Only spatial spacing overrides are consumed by the existing
            # mesh builders. Deposition/material policy is not shape-local.
            _mapping(overrides, f"{name}.mesh_by_shape.{shape}", _2D_SPACING)
        adaptation = temporal.get("mesh_adaptation")
        if adaptation is not None:
            validate_adaptation(adaptation)
        averaging = _mapping(temporal.get("material_averaging", {}),
                             f"{name}.material_averaging", {"enabled", "subcell_samples"})
        _flags(averaging, f"{name}.material_averaging", ("enabled",))
    return mesh


def effective_2d_mesh(cfg, spacer_shape=None):
    """Resolve the same spacing overrides for detector and WORLD builders."""
    mesh = dict(validate_mesh_configuration(cfg, "2D"))
    if spacer_shape is not None:
        mesh.update(cfg.get("temporal2d", {}).get("mesh_by_shape", {}).get(spacer_shape, {}))
    return mesh
