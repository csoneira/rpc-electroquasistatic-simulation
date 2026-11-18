# True 2D spacer electrostatics

This document describes the local static 2D electrostatic solver that was the
first genuinely two-dimensional field solver added to the project.

> **Current architecture:** this local solver is no longer the global detector
> model. The canonical comparative simulation is now the validated nodal
> full-stack temporal 2D x-z model described in `docs/model_reference/2026_10_13_MODEL_TRANSIENT_2D.md`,
> `docs/validation/2026_09_30_VALIDATION_TEMPORAL_2D_VALIDATION.md` and `docs/archive/2026_10_16_HISTORY_FINAL_2D_WORKFLOW.md`.
> The original distributed-RC 1D model is retained only as a fast
> regression/reference model.

## Scope of this local static solver

The module `src/mrpc_sim/electrostatics2d.py` solves

```text
div(epsilon_r(x,z) grad(V)) = 0
```

on a Cartesian `x-z` mesh and computes

```text
Ex = -dV/dx
Ez = -dV/dz
|E| = sqrt(Ex^2 + Ez^2)
```

The top and bottom gas-facing surfaces are Dirichlet boundaries and the side
boundaries use zero normal derivative. Boundary potentials may be scalars,
arrays or callables.

This solver is useful for isolated local electrostatic studies and for
high-resolution post-processing. It should not be confused with the current
full temporal detector solver.

## Current full temporal 2D model

The current primary model is implemented through the nodal temporal-2D path,
including:

- `src/mrpc_sim/model2d_nodal.py`;
- `src/mrpc_sim/mesh2d.py`;
- `src/mrpc_sim/runner2d_nodal_adaptive.py`;
- `scripts/run_corners_2d.py`.

It solves one full-stack x-z electroquasistatic model over the complete detector
and over the complete simulated time. Glass, gas and spacer regions share one
continuous nodal potential field `V(x,z,t)`. The model does not switch from a
1D global treatment to a 2D local treatment as time evolves or as the solution
moves away from a spacer.

Computational cost is controlled through a sparse nonuniform x-z mesh rather
than by changing the physical model in different regions.

The original distributed-RC model remains in the repository as a regression and
mechanism reference, not as the canonical global detector calculation.

## Geometries in the local static solver

Two local geometries are implemented:

- `disk_edge`: one vertical edge of a wide disk spacer. The local spacer fills
  the gap for `x <= 0`.
- `fishing_line`: a true circle in the profile cut. The default diameter is
  exactly 0.25 mm, equal to the gas-gap thickness, so the line touches both
  glass-facing surfaces.

The local static comparison is intentionally small because micron-scale
resolution over the complete 80 mm detector would be unnecessarily expensive
for a purely local electrostatic check.

## Important local electrostatic result

At nominal 3 kV across a 0.25 mm gap and with perfectly equipotential top and
bottom gas-facing surfaces, a vertical disk edge does **not** bend the field:
the nominal solution `V(z)` satisfies the dielectric-interface boundary
conditions because the gas/spacer boundary is parallel to the applied field.

A circular fishing line is different. Its curved dielectric boundary has a
normal component relative to the applied field and produces a genuine 2D
perturbation with non-zero `Ex`, curved equipotentials and local field
enhancement/suppression.

In the full temporal detector model, nonuniform glass potentials and resistive
charging are solved self-consistently rather than being supplied by a separate
1D global model.

## Contact singularity

The default fishing line has diameter equal to the gap, so a mathematically
sharp circle is tangent to each glass-facing surface. The ideal dielectric
geometry therefore produces a mesh-sensitive high-field tail at the two contact
points. The raw maximum should not be interpreted as a converged physical peak.

For this reason the local workflows use robust field statistics and explicit
mesh-sensitivity checks. A physically quantitative contact model should add a
finite contact patch, microscopic rounding, deformation, adhesive/contact
material if present, or another experimentally justified contact geometry.

## Running the local static solver

```bash
python3 scripts/run_2d_spacer_comparison.py \
  --config configs/core/default.json \
  --out results/electrostatics2d
```

The workflow writes:

- `disk_edge_2d_solution.npz`;
- `fishing_line_2d_solution.npz`;
- `field_statistics.json`;
- `disk_edge_vs_fishing_line_2d_shared_scale.png`;
- `disk_edge_2d_field_detail.png`;
- `fishing_line_2d_field_detail.png`;
- `fishing_line_2d_field_vectors_equipotentials.png`;
- `fishing_line_2d_mesh_convergence.png`;
- `fishing_line_mesh_convergence.json`.

## Relationship to the latest border refinement

The latest fishing-line-border workflow,
`scripts/refine_fishing_line_border.py`, is also a local equilibrium
post-processing calculation, but it uses the **validated temporal-2D equilibrium
solution** as its boundary condition. It is intended only to reconstruct the
curved border at much finer spatial resolution.

The hierarchy is therefore:

1. full nodal temporal 2D detector model — canonical comparative simulation;
2. original 1D distributed-RC model — fast regression/reference;
3. local static/border solvers — optional high-resolution electrostatic
   post-processing and geometry studies.
