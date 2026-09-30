# Full transient 2D pipeline

The project now has a second, more expensive simulation path in addition to the
validated reduced-order 1D distributed-RC model.

The guiding design principle is **uniform treatment of the whole detector**:

- one full-stack x-z domain;
- one electroquasistatic equation;
- one backward-Euler time integrator;
- one field-dependent avalanche law;
- one material map;
- one static mesh for the entire run.

There is no local-FEM/global-RC handoff during a run and no change of physical
model between early and late times. Computational cost is controlled primarily
by **spatial sparsity**: the mesh is fine around spacer boundaries and coarse
where the field is smooth.

## Governing equation

The transient solver in `src/mrpc_sim/transient2d.py` uses the quasistatic
current-continuity form

```text
div( sigma(E,x,z) grad(V)
   + epsilon(x,z) d/dt grad(V) ) = 0
```

over the complete detector cross section.

Material terms are:

- glass: finite bulk conductivity `1/rho` and glass permittivity;
- gas: gas permittivity plus the phenomenological avalanche conductivity;
- spacer: spacer permittivity and no avalanche conductivity.

The external detector faces are held at 0 V and the configured total HV.
The left and right x boundaries are zero-normal-current boundaries.

## Avalanche feedback

The existing current law is retained:

```text
j(E) = j0 f(|E|/E0)
```

For the 2D model this is represented locally as an equivalent gas conductivity

```text
sigma_av(E) = j(E) / max(|E|, E_floor)
```

so the avalanche-current vector follows the local electric-field direction.
This preserves the established phenomenological rate law while allowing a true
2D current and field distribution.

The nonlinear conductivity is solved by implicit fixed-point iterations inside
each backward-Euler time step.

## Spatial mesh

The mesh is static in time and nonuniform in both directions.

Default x resolution:

- 0.025 mm near spacer features;
- 0.1 mm in the intermediate zone;
- 0.5 mm far from spacers.

Default z resolution:

- 0.0125 mm in every gas gap;
- 0.05 mm in glass.

Thus the solver does not use a different model far from spacers; it simply uses
fewer cells there. Disk spacers refine around both vertical edges. Fishing lines
refine around the line centre over a configurable local half-width.

The full default 80 mm detector is therefore typically tens of thousands of
unknowns rather than millions.

## Time stepping

The physical equation is unchanged throughout the run. Only the time-step size
is adaptive.

A step is accepted when the maximum active-gas field change is below the
configured fraction of `E0`. Small field changes allow the next time step to
grow; large changes cause the attempted time step to shrink and be retried.

This is numerical adaptivity only. It does not split the simulation into
different early/late physical regimes.

## Spacer shapes

Both shapes use the same transient solver:

- `disk`: the original 2 mm wide rectangular profile-cut spacer;
- `fishing_line`: a circular profile with diameter 0.25 mm by default.

All four operating corners and both aligned/staggered layouts can be run for
both shapes.

## Running the complete pipeline

```bash
make transient2d
make plots2d
```

or directly:

```bash
python3 scripts/run_corners_2d.py \
  --config configs/default.json \
  --out results/transient2d

python3 scripts/make_plots_2d.py \
  --config configs/default.json \
  --results results/transient2d \
  --out results/transient2d/figures
```

For a smaller first run:

```bash
python3 scripts/run_corners_2d.py \
  --cases lowR_hi highR_hi \
  --shapes fishing_line
```

## Output structure

Each `shape/case/layout` directory contains:

- `equilibrium_2d.npz`: final V, Ex, Ez, |E| and material maps;
- `time_snapshots_2d.npz`: solved 2D potential snapshots;
- `time_history_2d.csv`: temporal field/current diagnostics and solver data;
- `equilibrium_gap_profiles_2d.csv`: z-collapsed per-gap profiles for compact
  comparisons with the legacy 1D pipeline.

The top-level `summary_2d.csv` stores runtime, mesh size, time-step counts and
equilibrium field statistics.

## Current validation status

A prototype of the same discretization was exercised locally before committing
the pipeline. On an 80 mm domain with the configured sparse mesh, representative
models contained roughly 20k-40k unknowns depending on spacer shape and layout.
Single implicit steps completed in fractions of a second on the available
runtime for those prototype cases.

This is not yet a complete physics validation. Before treating the temporal 2D
results as the new reference, the next checks should be:

1. reproduce the no-spacer / effectively 1D parallel-plate limit;
2. compare coarse, default and finer 2D meshes;
3. compare z-collapsed 2D results against the existing 1D distributed-RC model;
4. inspect conservation of total current through horizontal cuts;
5. quantify sensitivity of fishing-line contact peaks to mesh and contact
   regularization;
6. run the complete four-corner, two-layout, two-shape matrix and verify late
   stationarity using local 2D fields.

Until those checks pass, the temporal 2D path should be treated as an
experimental pipeline alongside, not a replacement for, the validated 1D
reference.
