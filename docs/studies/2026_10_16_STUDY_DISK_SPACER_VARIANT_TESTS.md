# Disk-spacer profile and conductive-inclusion tests

This study isolates two extensions of the existing disk-spacer model in the fast
one-gap geometry. Both tests use the canonical phase-space executor and persist
ordinary raw `PointResult` data before any comparison is made.

## Test A: trapezoidal disk profile

Catalog id: `test_disk_trapezoid_profile`

The two points are identical except for the disk cross-section in the x-z plane:

- `p0001`: historical flat profile, a 2.0 mm-wide through-gap rectangle;
- `p0002`: trapezoid, 2.0 mm wide on the lower face and 1.0 mm wide on the upper face.

The projected x width remains 2.0 mm in both points, so the local-column
irradiation/deposition footprint is unchanged. The EQS material geometry differs:
the trapezoid returns gas in the portions removed by the sloped side faces.

The trapezoid currently supports only the historical zero-spread deposition
backend. Finite-spread K backends can intercept charge on disk side surfaces, and
their current receiver assembly still assumes vertical side faces. The code rejects
that unsupported combination instead of silently applying the rectangular-surface
approximation to a sloped spacer.

## Test B: disk with a conductive central inclusion

Catalog id: `test_disk_conductive_core`

The two points use the same flat 2.0 mm disk:

- `p0001`: homogeneous dielectric spacer;
- `p0002`: same dielectric spacer with a centered circular inclusion of radius
  0.25 mm.

The inclusion has the same relative permittivity as the surrounding spacer
(`epsilon_r = 3.2`) and a finite bulk conductivity of `1e-4 S/m`. This isolates the
conductivity contrast from a dielectric-permittivity change.

The inclusion is a passive material region inside WORLD. It is **not** an
additional electrode, has no imposed voltage, and is not treated as a perfect
conductor. Its potential is solved as part of the same EQS field problem.

## Numerical base

Both tests inherit `configs/validation/physics/test_physics_fast.json`: one 1 mm gas gap, two 2 mm
Low-R glass plates, 6 kV, 10 kHz/cm2 and a 20 mm lateral domain. The dedicated
`configs/validation/spacer_variants/test_disk_spacer_variants.json` numerical base refines the complete disk
interior at 0.05 mm laterally so the 0.5 mm-diameter conductive inclusion is
resolved by multiple cells.

## Focused structural tests

```bash
.venv/bin/python -m pytest -q \
  tests/test_world_polygon_geometry.py \
  tests/test_disk_spacer_variants.py \
  tests/test_scan2d.py \
  tests/test_operational_world.py
```

These tests verify polygon containment, flat/trapezoid material replacement,
finite-spread rejection for the trapezoid, core material properties, and core
rasterization into the EQS model.

## Run the trapezoid comparison

```bash
.venv/bin/python scripts/01_phase_space/run_phase_space_region.py \
  --catalog configs/validation/spacer_variants/spacer_variant_tests.json \
  --scan test_disk_trapezoid_profile \
  --output results/test_disk_trapezoid_profile/full_manual

.venv/bin/python legacy/analyze_disk_spacer_variants.py \
  results/test_disk_trapezoid_profile/full_manual
```

## Run the conductive-core comparison

```bash
.venv/bin/python scripts/01_phase_space/run_phase_space_region.py \
  --catalog configs/validation/spacer_variants/spacer_variant_tests.json \
  --scan test_disk_conductive_core \
  --output results/test_disk_conductive_core/full_manual

.venv/bin/python legacy/analyze_disk_spacer_variants.py \
  results/test_disk_conductive_core/full_manual
```

The analysis is downstream-only. It reads the two completed stored points and
writes:

```text
<campaign>/analysis/disk_spacer_variants/
├── local_reduced_field_shared_scale.png
└── local_reduced_field_metrics.json
```

The map quantity is

```text
100 * (|E| / E0 - 1) [%]
```

with one symmetric color scale shared by both points. White therefore denotes the
nominal field in both panels and equal colors are directly comparable.
