from __future__ import annotations

"""Fast 2D mesh adaptation from cell material-property representation error."""

import numpy as np

from mrpc_sim.stage0_setup.world import World2D, WorldDefinitionError
from mrpc_sim.stage0_setup.world_mesh import (
    EQSMaterial2D,
    _region_mask,
)


def _refined_nodes(nodes: np.ndarray, samples: int) -> np.ndarray:
    """Return subcell edges, preserving every existing edge exactly."""
    return np.concatenate(
        [np.linspace(a, b, samples + 1)[:-1] for a, b in zip(nodes[:-1], nodes[1:])]
        + [nodes[-1:]]
    )


def cell_average_material_properties_2d(
    world: World2D,
    materials: dict[str, EQSMaterial2D],
    x_nodes: np.ndarray,
    z_nodes: np.ndarray,
    samples: int,
) -> tuple[np.ndarray, np.ndarray]:
    """Estimate per-cell epsilon and sigma using regular subcell samples."""
    def sample(x_nodes_sample, z_nodes_sample):
        xc = 0.5 * (x_nodes_sample[:-1] + x_nodes_sample[1:])
        zc = 0.5 * (z_nodes_sample[:-1] + z_nodes_sample[1:])
        X, Z = np.meshgrid(xc, zc)
        fill = materials[world.fill_material_id]
        epsr = np.full(X.shape, fill.epsilon_r, dtype=float)
        sigma = np.full(X.shape, fill.sigma_S_m, dtype=float)
        for region in sorted(world.regions, key=lambda item: item.priority):
            mask = _region_mask(region, X, Z)
            material = materials[region.material_id]
            epsr[mask] = material.epsilon_r
            sigma[mask] = material.sigma_S_m
        return epsr, sigma

    fine_eps, fine_sigma = sample(
        _refined_nodes(x_nodes, samples),
        _refined_nodes(z_nodes, samples),
    )
    nz, nx = len(z_nodes) - 1, len(x_nodes) - 1
    eps_avg = fine_eps.reshape(nz, samples, nx, samples).mean(axis=(1, 3))
    sigma_avg = fine_sigma.reshape(nz, samples, nx, samples).mean(axis=(1, 3))
    return eps_avg, sigma_avg


def _property_error(
    world: World2D,
    materials: dict[str, EQSMaterial2D],
    x_nodes: np.ndarray,
    z_nodes: np.ndarray,
    samples: int,
) -> np.ndarray:
    """Compare used subcell averages with a finer subcell property estimate."""
    eps_avg, sigma_avg = cell_average_material_properties_2d(
        world, materials, x_nodes, z_nodes, samples
    )
    fine_samples = min(4 * samples, 16)
    eps_fine, sigma_fine = cell_average_material_properties_2d(
        world, materials, x_nodes, z_nodes, fine_samples
    )

    # Global scales make the indicator proportional to the amount of a
    # material-property feature represented within each cell.
    eps_scale = max(max(abs(material.epsilon_r) for material in materials.values()), 1e-30)
    eps_error = np.abs(eps_fine - eps_avg) / eps_scale
    sigma_scale = max(max(abs(material.sigma_S_m) for material in materials.values()), 1e-30)
    sigma_error = np.abs(sigma_fine - sigma_avg) / sigma_scale
    return np.maximum(eps_error, sigma_error)


def adapt_world_mesh_2d(
    world: World2D,
    materials: dict[str, EQSMaterial2D],
    x_nodes_m,
    z_nodes_m,
    *,
    protected_x_m,
    protected_z_m,
    policy: dict,
) -> tuple[np.ndarray, np.ndarray]:
    """Refine and/or thicken an existing mesh using only epsilon/sigma maps.

    The initial mesh is the configured middle mesh. Material boundaries remain
    exact protected edges. A low-cost subcell quadrature compares the configured
    cell averages with a finer property-map estimate; no field solve is performed.
    """
    if not isinstance(policy, dict):
        raise WorldDefinitionError("temporal2d.mesh_adaptation must be an object")
    refine = bool(policy.get("refine", False))
    thicken = bool(policy.get("thicken", False))
    if not refine and not thicken:
        return np.asarray(x_nodes_m, dtype=float), np.asarray(z_nodes_m, dtype=float)

    tolerance = float(policy.get("relative_property_tolerance", 0.05))
    samples = int(policy.get("subcell_samples", 4))
    limits = policy.get("spacing_mm", {})
    dx_min = float(limits.get("x_min", 0.0)) * 1e-3
    dz_min = float(limits.get("z_min", 0.0)) * 1e-3
    dx_max = float(limits.get("x_max", np.inf)) * 1e-3
    dz_max = float(limits.get("z_max", np.inf)) * 1e-3
    if not np.isfinite(tolerance) or tolerance < 0.0:
        raise WorldDefinitionError("mesh adaptation tolerance must be finite and non-negative")
    if samples < 2 or samples > 8:
        raise WorldDefinitionError("mesh adaptation subcell_samples must be between 2 and 8")
    if dx_min < 0.0 or dz_min < 0.0 or dx_max <= 0.0 or dz_max <= 0.0:
        raise WorldDefinitionError("mesh adaptation spacing limits must be positive")
    if refine and (dx_min <= 0.0 or dz_min <= 0.0):
        raise WorldDefinitionError("refinement requires positive x_min and z_min spacing limits")
    if not np.isfinite(dx_min) or not np.isfinite(dz_min):
        raise WorldDefinitionError("mesh adaptation minimum spacings must be finite")

    x = np.asarray(x_nodes_m, dtype=float)
    z = np.asarray(z_nodes_m, dtype=float)
    protect_x = np.asarray(protected_x_m, dtype=float)
    protect_z = np.asarray(protected_z_m, dtype=float)

    if refine:
        for _ in range(32):
            error = _property_error(world, materials, x, z, samples)
            needs = error > tolerance
            split_x = np.any(needs, axis=0) & (np.diff(x) > dx_min * (1.0 + 1e-12))
            split_z = np.any(needs, axis=1) & (np.diff(z) > dz_min * (1.0 + 1e-12))
            if not np.any(split_x) and not np.any(split_z):
                break
            if np.any(split_x):
                x = np.sort(np.concatenate((x, 0.5 * (x[:-1][split_x] + x[1:][split_x]))))
            if np.any(split_z):
                z = np.sort(np.concatenate((z, 0.5 * (z[:-1][split_z] + z[1:][split_z]))))

    if thicken:
        # Test each proposed merged strip directly. This is still inexpensive:
        # only the candidate x- or z-strip is subcell sampled, not the full map.
        for axis, protected, maximum in ((0, protect_x, dx_max), (1, protect_z, dz_max)):
            nodes = x if axis == 0 else z
            index = 1
            while index < len(nodes) - 1:
                if np.any(np.isclose(protected, nodes[index], rtol=0.0, atol=1e-12)):
                    index += 1
                    continue
                if nodes[index + 1] - nodes[index - 1] > maximum * (1.0 + 1e-12):
                    index += 1
                    continue
                if axis == 0:
                    merged_error = _property_error(
                        world,
                        materials,
                        np.asarray([nodes[index - 1], nodes[index + 1]]),
                        z,
                        samples,
                    )
                else:
                    merged_error = _property_error(
                        world,
                        materials,
                        x,
                        np.asarray([nodes[index - 1], nodes[index + 1]]),
                        samples,
                    )
                if np.max(merged_error, initial=0.0) > tolerance:
                    index += 1
                    continue
                nodes = np.delete(nodes, index)
            if axis == 0:
                x = nodes
            else:
                z = nodes

    return x, z
