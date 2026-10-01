# Final 2D analysis workflow

This document records the current end-to-end 2D workflow after the validated
full temporal solver, the final figure suite, the temporal GIFs, and the focused
fishing-line border refinement were added.

## 1. Full temporal 2D calculation

The primary research calculation remains the validated nodal full-stack x-z
model:

```bash
make transient2d
```

This runs the selected shape/case/layout matrix with one physical model across
the complete detector and complete simulated time. Spatial cost is controlled
with a sparse nonuniform mesh rather than by switching to a different model far
from spacers.

The standard output root is:

```text
results/temporal2d/
```

Each case/layout contains:

- `equilibrium_2d.npz`;
- `time_snapshots_2d.npz`;
- `time_history_2d.csv`;
- `equilibrium_gap_profiles_2d.csv`.

## 2. Final figure suite

Generate the complete publication-oriented figure suite with:

```bash
make figures2d-final
```

The suite contains, for each shape and operating corner:

- full-stack local |E| maps;
- tightly zoomed middle-gap |E|, Ex and Ez maps;
- field-vector and equipotential plots;
- temporal mean/median field histories;
- solved middle-gap profile evolution using actual stored checkpoints.

Generate equilibrium current-flow maps zoomed around the middle-gap spacer with:

```bash
make currents2d
```

Their logarithmic color scale shows current-density magnitude. Normalized arrows
show direction. All material regions include the passive bulk current
`J = sigma E`. Active gas additionally includes the separate rate-loading
current channel `j = flux*q_dep(E_eff)`. Spacer material therefore carries its
configured weak bulk leakage current. Equilibrium displacement current is zero.

## 3. Temporal GIFs

Generate the zoomed temporal spacer animations with:

```bash
make gifs2d
```

The GIFs use stored 2D potential snapshots and reconstruct the local field at
the solved times. They therefore do not interpolate between only the initial and
final states.

## 4. Brute-force fishing-line border refinement

For the specific illustrative case

```text
lowR_hi + fishing_line
```

the final workflow includes a much denser local equilibrium reconstruction of
the middle-gap fishing-line border.

Run it with:

```bash
make refine-line-border
```

For a substantially finer complete rerun, including validation, static 2D
comparison, all 16 temporal cases, all figure suites, GIFs, and the local
fishing-line border refinement, use:

```bash
make PYTHON=.venv/bin/python all2d-very-fine
```

This uses `configs/temporal2d_very_fine.json` and writes to separate
`*_very_fine` result directories. The temporal meshes contain roughly
45,000–127,000 unknowns per case, depending on spacer shape and layout, so this
workflow is intentionally much more expensive than the validated default.

or explicitly:

```bash
python3 scripts/refine_fishing_line_border.py \
  --config configs/default.json \
  --settings configs/fishing_line_border_refinement.json \
  --results results/temporal2d \
  --out results/fishing_line_border_refinement
```

The reference settings use:

- aligned and staggered layouts;
- middle gap (index 1);
- a 0.90 mm × 0.60 mm local patch;
- 0.0015 mm spacing in both x and z;
- approximately 601 × 401 local nodes.

The local patch boundary potentials are interpolated directly from the final
full temporal 2D equilibrium solution. Inside the patch, the electrostatic
problem

```text
div(epsilon grad(V)) = 0
```

is re-solved at much higher spatial density with the actual circular
fishing-line dielectric geometry.

The workflow writes:

- aligned/staggered compressed local field arrays;
- local |E| maps;
- very tight right-border close-ups;
- a nominal-centered percent-deviation close-up;
- a numerical summary comparing the refined field with the interpolated
  full-model field on the same patch.

## Interpretation of the local refinement

The border refinement is a **post-processing electrostatic reconstruction of the
temporal equilibrium state**, not a second transient solver. It is deliberately
used only where the global temporal mesh is visually too coarse to resolve the
fishing-line boundary in detail.

This means:

- the global detector rate behavior and glass charging still come from the
  validated full temporal 2D model;
- the local patch inherits that state through its boundary potentials;
- the dense local solve is used only to reconstruct the equilibrium field near
  the curved dielectric interface.

This is a useful and computationally efficient way to visualize the border, but
it does not regularize the mathematically sharp fishing-line/glass tangency.
Raw pointwise maximum fields at the tangent contact remain mesh-sensitive and
should not be quoted as physical peak fields without a finite contact patch,
rounding radius or deformation model.

## Recommended working order

For a clean reproduction from scratch:

```bash
make validate2d
make transient2d
make plots2d
make figures2d-final
make gifs2d
make refine-line-border
```

The original 1D distributed-RC model should remain available as a fast
regression/reference path.
