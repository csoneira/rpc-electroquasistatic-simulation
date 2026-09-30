# True 2D local spacer electrostatics

This branch introduces the first genuinely two-dimensional electric-field solver
in the project.

## Scope

The existing distributed-RC model remains the global detector model. It resolves
lateral variation in `x` and the discrete glass/gap stack, but it does not solve
for a continuous `V(x,z)` inside a gas gap.

The new module `src/mrpc_sim/electrostatics2d.py` solves

```text
div(epsilon_r(x,z) grad(V)) = 0
```

on a Cartesian `x-z` mesh. It then computes

```text
Ex = -dV/dx
Ez = -dV/dz
|E| = sqrt(Ex^2 + Ez^2)
```

The top and bottom gas-facing surfaces are Dirichlet boundaries. The side
boundaries use zero normal derivative. The boundary potentials may be scalars,
arrays, or callables, specifically so a later step can feed in surface-potential
profiles from the distributed-RC model.

## Geometries

Two local geometries are implemented:

- `disk_edge`: one vertical edge of a wide disk spacer. The local spacer fills
  the gap for `x <= 0`.
- `fishing_line`: a true circle in the profile cut. The default diameter is
  exactly 0.25 mm, equal to the gas-gap thickness, so the line touches both
  glass-facing surfaces.

The 2D comparison is intentionally local. There is no reason to mesh the full
80 mm detector at micron-scale resolution merely to resolve a 0.25 mm spacer
cross section.

## Important first result

At nominal 3 kV across a 0.25 mm gap and with perfectly equipotential top and
bottom glass-facing surfaces, a vertical disk edge does **not** bend the field:
the nominal solution `V(z)` satisfies the dielectric-interface boundary
conditions exactly because the gas/spacer boundary is parallel to the applied
field.

The circular fishing line is different. Its curved dielectric boundary has a
normal component relative to the applied field and therefore creates a genuine
2D perturbation with non-zero `Ex`, curved equipotentials and local field
enhancement/suppression.

This is also an important warning: a realistic disk-edge perturbation at rate
must come from nonuniform glass-surface potentials, surface charge, finite
contact geometry, or a more complete glass/spacer/gas domain. The new solver
already accepts nonuniform top/bottom potential profiles for the planned
coupling to the RC model.

## Contact singularity

The default fishing line has diameter equal to the gap, so a mathematically
sharp circle is tangent to each glass-facing surface. The ideal dielectric
geometry therefore produces a mesh-sensitive high-field tail at the two contact
points. The raw maximum should not be interpreted as a converged physical peak.

For this reason the comparison workflow:

- stores raw field arrays and raw extrema;
- uses 1st/99th gas-field percentiles for detailed color limits;
- writes an explicit mesh-convergence diagnostic for the 95th percentile,
  99th percentile and raw maximum.

A future physically quantitative contact model should add a finite contact
patch, microscopic rounding, deformation, adhesive/contact material if present,
or another experimentally justified contact geometry.

## Running

```bash
python3 scripts/run_2d_spacer_comparison.py \
  --config configs/default.json \
  --out results/electrostatics2d
```

The workflow writes:

- `disk_edge_2d_solution.npz`
- `fishing_line_2d_solution.npz`
- `field_statistics.json`
- `disk_edge_vs_fishing_line_2d_shared_scale.png`
- `disk_edge_2d_field_detail.png`
- `fishing_line_2d_field_detail.png`
- `fishing_line_2d_field_vectors_equipotentials.png`
- `fishing_line_2d_mesh_convergence.png`
- `fishing_line_mesh_convergence.json`

## Next coupling step

The next implementation step is to use the equilibrium surface potentials of
the existing distributed-RC model as the upper and lower Dirichlet profiles for
each local 2D gap solve. That will preserve the validated long-range rate and
glass-resistivity behavior while resolving the local field around the spacer in
true two dimensions.
