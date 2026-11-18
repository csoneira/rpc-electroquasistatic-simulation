# Trapezoidal spacer with finite-material HV routing

This controlled study compares the existing directly biased detector with a
WORLD containing finite-width electrode coatings and routed HV leads. The
routing follows the same passive-material logic as glass, gas and spacers:
each element contributes its configured conductivity to `G` and permittivity
to `C`.

## Routing and boundary conditions

The baseline applies Dirichlet conditions directly to the two detector
electrode surfaces. The routed variant instead uses, for each polarity:

```text
finite electrode coating
        |
        |  first leg: normal to the electrode
        +---------------- second leg: first 90° turn
                         |
                         | third leg: second 90° turn
                         o one Dirichlet source point
```

The coating and all three legs are connected rectangular material regions.
They are not forced to be equipotential. Any voltage drop is obtained from the
ordinary EQS solution using the route conductivity, cross-section and length.
Only the final source node is fixed by a Dirichlet condition.

The default exploratory material and geometry are:

```text
routing width       0.10 mm
conductivity        5.8e7 S/m
relative permittivity 1.0
normal exit length  1.0 mm
```

These values are configurable through `--route-width-mm`,
`--route-conductivity-S-m` and `--route-epsilon-r`. The route does not have an
independent lumped capacitance: its capacitance is assembled geometrically in
the WORLD `C` matrix from its permittivity and surroundings.

## Controlled comparison and execution gate

The representative point remains `lowR_hi`, aligned, with the 2 mm to 1 mm
staircase trapezoid. Both variants share the same detector stack, glass/gas/
spacer properties, charge closure, deposition backend and mesh nodes. The
changed quantity is the HV boundary/feed geometry.

Generate the geometry map and zero-rate fast-relaxation check with:

```bash
.venv/bin/python scripts/studies/compare_external_hv_feed.py --stage static
```

Outputs are stored under:

```text
results/trapezoid_external_hv_feed_study/manual/
```

The earlier study outputs are archived at
`legacy/PAST_ARTIFACTS/trapezoid_external_hv_feed_study/`.

The zero-rate check resolves the fast conductive-route relaxation on timesteps
far shorter than the resistive-glass relaxation time. This verifies finite
potentials and source connectivity before a long detector transient.

After inspecting `geometry_material_map.png`, the single controlled high-rate
transient can be launched with:

```bash
.venv/bin/python scripts/studies/compare_external_hv_feed.py \
  --stage transient \
  --approve-geometry
```

The approval flag prevents the expensive run from starting before visual
inspection. The taper remains a staircase in a 2D x-z model extruded through
unit out-of-plane depth; it is not a 3D conical disk.
