# Operational WORLD mesh and EQS assembly

This document describes the first operational implementation of the `WORLD`
architecture defined in `SLOW_RPC_WORLD_ARCHITECTURE.md`.

## What is now operational

The canonical 2D runner no longer treats detector geometry as synonymous with
the computational domain.

The construction sequence is now:

```text
physical RPC configuration
        |
        v
build RPC object inside WORLD
        |
        v
mesh the complete WORLD
        |
        v
rasterize WORLD material regions on element centres
        |
        +--> epsilon_r(x,z)
        +--> sigma(x,z)
        |
        v
assemble C and G on the complete WORLD mesh
        |
        v
apply embedded WORLD electrode surfaces
        |
        v
Step 1 I_dep + Step 2 EQS evolution
```

The RPC-specific compatibility factory is `mrpc_sim.rpc_world`. Generic WORLD
rasterization and conforming-mesh utilities are in `mrpc_sim.world_mesh`.

## WORLD regions

Every finite-area material region is a `WorldRegion2D`. WORLD itself has a
mandatory fill material; regions override that fill.

Overlapping regions use explicit integer `priority`. Higher priority wins. This
is required for cases such as a fishing line or disk spacer embedded inside a
gas-gap rectangle.

The passive EQS assembler does not infer material properties from detector role.
It consumes the rasterized material fields:

- relative permittivity `epsilon_r_elem`;
- conductivity `sigma_elem`.

Legacy `REGION_GLASS`, `REGION_GAS`, and `REGION_SPACER` masks are retained only
for compatibility with diagnostics and plotting scripts. They are now derived
from WORLD region roles.

## WORLD surfaces and electrodes

Zero-thickness physical surfaces are distinct from finite-area material regions.
A `WorldSurface2D` can carry a boundary condition.

For the current RPC object the outer detector electrodes are explicit horizontal
Dirichlet surfaces:

- bottom electrode: `V = 0`;
- top electrode: `V = n_gaps * voltage_per_gap`.

This distinction is essential when WORLD is larger than the detector. The
detector electrodes then remain internal prescribed-potential surfaces, while
the WORLD outer boundary is independent. The current outer-boundary policy is
natural/insulating.

## Default compatibility WORLD

If the configuration has no `world` block, the compatibility factory constructs
a zoomed WORLD exactly coincident with the historical detector domain.

The detector-local x and z meshes are unchanged. Therefore existing production
and validation cases retain their previous discretization while obtaining their
material map through WORLD.

## Enlarged air-filled WORLD

A larger WORLD can be requested without changing detector geometry. For example:

```json
{
  "world": {
    "world_id": "sealed_chamber",
    "margin_x_mm": 5.0,
    "margin_z_bottom_mm": 5.0,
    "margin_z_top_mm": 5.0,
    "fill_material_id": "dry_air_passive",
    "exterior_dx_mm": 1.0,
    "exterior_dz_mm": 0.5
  }
}
```

Margin-based expansion preserves the legacy detector origin. The added WORLD
volume is filled with `dry_air_passive` unless another fill material is chosen.

The detector-local refined mesh is preserved and coarse exterior cells are added
to cover the rest of WORLD. All of those cells enter the same EQS matrices.

Absolute WORLD bounds can instead be specified with all four keys
`x_min_mm`, `x_max_mm`, `z_min_mm`, and `z_max_mm`. With explicit bounds the
detector is centered by default, unless `detector_origin_x_mm` and/or
`detector_origin_z_mm` are supplied.

## Air is electrical material, not pressure

`dry_air_passive` stores only passive EQS constitutive properties. It does not
hard-code atmospheric pressure.

Pressure and temperature belong to the physical environmental/region state. This
is deliberate because the later mechanics step must compare pressure on the two
sides of a surface using the actual simulated environmental state rather than a
material-name convention.

## Step-1 source support in enlarged WORLD

Irradiation and K integration remain detector-surface quantities.

When WORLD extends beyond the detector:

- outside-detector x columns are blocked for the local K backend;
- their physical source area is zero;
- local irradiation is evaluated in detector-local x coordinates;
- edge dual areas are clipped to the detector electrode span.

Therefore adding surrounding air does not silently increase the incident event
rate or deposited current.

## Current limitations

This is deliberately an incremental implementation.

- The current compatibility RPC factory still builds the historical layered RPC
  geometry from the existing configuration schema.
- Generic WORLD meshing currently supports axis-aligned rectangles and circles.
- The production detector mesher retains the existing detector-local refinement
  policy and only coarsely extends it outside the detector.
- WORLD outer boundaries currently use the natural/insulating policy.
- Mechanical pressure/state fields are not yet assembled.
- Mechanics-driven geometry updates, remeshing and potential projection remain a
  later superstep implementation.

The important architectural boundary is already in place: passive EQS assembly
now consumes WORLD, not an implicit detector-only material map.
