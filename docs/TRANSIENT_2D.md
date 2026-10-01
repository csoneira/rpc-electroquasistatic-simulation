# Full temporal 2D MRPC model

## Canonical and legacy implementations

The canonical implementation described in this document is:

```text
src/mrpc_sim/model2d_nodal.py
src/mrpc_sim/mesh2d.py
src/mrpc_sim/runner2d_nodal_adaptive.py
scripts/run_corners_2d.py
configs/default.json → temporal2d
```

The earlier `src/mrpc_sim/transient2d.py`, `src/mrpc_sim/runner2d.py`, and the
`transient2d` configuration block are retained only as a tested legacy
prototype and provenance reference. They are not selected by any current Make
target or production script. This deliberate retention makes old numerical
experiments reproducible without obscuring that the nodal model is canonical.

## Purpose

The temporal 2D pipeline is the direct extension of the original distributed-RC
model to one continuous x-z discretization of the complete MRPC stack. It is
designed specifically to avoid a hybrid local/global treatment.

The validated implementation uses a nodal finite-volume representation in which
every glass/gas/spacer interface is an explicit mesh line. Potential is continuous
across material interfaces, and the same full-stack model is advanced at every
accepted time step.

The governing semi-discrete equation is

```text
C dV/dt + G V = I_load(V)
```

where C and G are the sparse finite-volume capacitance and glass-conduction
matrices. Gas and polymer spacer are ideal dielectrics in the present model.
The source current is derived from the externally specified uniform incident
flux and the deposited-charge closure,

```text
j = flux * q_dep(E_eff)
```

and is deposited with equal and opposite signs on the exact gas-facing
interface nodes. The electroquasistatic solver does not postulate a separate
phenomenological j(E) law.

## Uniform numerical treatment

There is no switch between 1D and 2D regions and no switch between static and
dynamic field solvers at different times. The complete 80 mm x-domain and the
complete 2.15 mm z-stack are solved simultaneously at every implicit time step.

Cost is controlled by mesh sparsity instead:

- 0.025 mm x cells around spacer features;
- 0.25 mm x cells in the surrounding transition zone;
- 2.0 mm x cells in smooth far-field regions;
- 0.025 mm z cells in every gas gap;
- 0.07 mm z cells in glass.

The full 16-case validation matrix used 3.9k-9.4k unknowns per run with this
default sparse mesh.

## Geometry

The full stack contains four glass plates and three gas gaps. Two spacer shapes
are supported by the same solver:

- `disk`: a rectangular x-z cross section spanning the full gas gap, with the
  configured 2 mm lateral width;
- `fishing_line`: a circular x-z cross section whose default diameter is
  0.25 mm, equal to the gas-gap thickness.

Aligned and staggered layouts use the same positions as the existing 1D
pipeline.

## Rate loading and the deposited-charge closure

The canonical source model is

```text
j(x,t) = flux * q_dep(E_eff(x,t))
```

with a spatially uniform and time-independent incident flux for each operating
point.

The effective gap field is evaluated from the potential difference between the
two glass-facing interface rows for every x node. Columns intersecting spacer
material do not generate source current. The resulting current is deposited on
the lower and upper glass-facing interface nodes.

All strong detector-response phenomenology in this feedback chain is isolated
in `q_dep(E_eff)`. The historical normalized logistic is now explicitly one
possible q(E) model,

```text
q_dep(E) = q0 * f(|E|/E0)
```

rather than being described as a fundamental j(E) law. The code also provides a
constant-q baseline, an empirical-table model, and a registry for arbitrary
custom q(E) functions. The reference scale q0 can come either from the
historical toy avalanche estimate or directly from a fixed empirical value.

Once q_dep is specified, `j = flux * q_dep` is simply the conversion from mean
charge per event to mean current density. The subsequent field redistribution
is solved by the EQS model.

See `docs/RATE_LOADING_AND_PHENOMENOLOGY.md` for the full robustness/assumption
map and extension examples.

## Time integration

The model uses backward Euler with Newton iterations and backtracking. The
physical model is unchanged throughout a run.

The adaptive controller changes only the time-step size:

- initial and minimum dt: 0.002 s;
- maximum dt: 500 s;
- attempted dt doubles when the solution changes very slowly;
- an attempted step is reduced when the maximum effective-gap field change is
  larger than 1% of E0.

This is numerical adaptivity only, not a change of physical regime.

## Outputs

For every shape/case/layout the pipeline stores:

- `time_history_2d.csv`, including incident flux and mean/median q_dep at
  every recorded time;
- `equilibrium_gap_profiles_2d.csv`, including E_eff, q_dep and the derived
  source current density at each active gap/x position;
- `equilibrium_2d.npz` with V, Ex, Ez, |E|, material map, incident flux,
  selected deposited-charge model, and reference charge scale;
- `time_snapshots_2d.npz` with solved potential snapshots.

The top-level `summary_2d.csv` also stores runtime, mesh size, effective-field
statistics, current-conservation diagnostics, incident flux, selected q(E)
model, reference q0, and final mean/median deposited charge. A complete
`resolved_config_snapshot.json` is written so that the selected q(E) closure
and all of its parameters are preserved with the result.

## Running

Run the complete 16-case matrix:

```bash
make transient2d
```

Generate the 2D figures:

```bash
make plots2d
```

A selected subset can be run directly, for example:

```bash
python3 scripts/run_corners_2d.py \
  --cases highR_hi \
  --shapes disk fishing_line \
  --layouts aligned staggered
```

## Validation status

The complete validation matrix has been run:

```text
2 spacer shapes × 4 operating corners × 2 layouts = 16 runs
```

All runs reached their configured end times:

- high-rate cases: 300 s;
- Low-R cosmic: 10,000 s;
- float-glass cosmic: 50,000 s.

Final numerical diagnostics over the complete matrix were:

- worst DC nodal residual / gap current: 1.61e-7;
- worst external-electrode current-balance error: 2.07e-6;
- worst gap-current spread: 1.17e-5;
- largest final accepted-step field change / E0: 7.84e-6.

A representative time-step convergence test for high-R/high-rate aligned
fishing line tightened the accepted per-step field-change criterion from 2% to
1% to 0.5%. The final mean, median and P99 fields were unchanged to numerical
precision, while the number of time steps increased as expected.

A representative spatial-convergence test for the same case gave:

```text
mesh       mean effective E    median effective E    gas P99
coarse       96.6781             96.2182             130.1 kV/cm
default      96.6293             96.2182             169.4 kV/cm
fine         96.6258             96.2182             172.7 kV/cm
```

Thus the global/effective field is well converged at the default mesh. The raw
field maximum at the mathematically sharp fishing-line/glass tangency is not
converged: it rises from about 179 kV/cm on the default mesh to about 227 kV/cm
on the fine mesh. Raw contact maxima must therefore not be treated as physical
observables without a finite contact/rounding model.

## 1D regression comparison

The original 1D distributed-RC solver remains valuable as a regression and
mechanism reference.

Aligned disk cases agree extremely closely in the median effective field.
Staggered high-rate cases differ more because the 2D model allows continuous
lateral redistribution throughout the actual glass volumes. In the current
comparison:

- Low-R/high-rate staggered median: about 8% lower in 2D than in the 1D reference;
- float-glass/high-rate staggered median: about 1.2% lower in 2D.

These differences are retained as model predictions to investigate; they are
not calibrated away.

## Current status

The temporal 2D path has passed the first validation ladder:

1. complete four-corner × two-layout × two-shape execution;
2. late-time stationarity diagnostics;
3. current-conservation checks;
4. time-step convergence;
5. representative spatial convergence;
6. comparison against the established 1D reference.

It can now be used as the primary research pipeline for comparative spacer-field
studies. The original 1D solver should be retained as a fast regression/reference
model.

## Remaining physical limitations

The calculation is genuinely two-dimensional and time dependent, but it remains
a macroscopic detector model rather than a microscopic avalanche simulation.

- the deposited-charge closure q_dep(E_eff) is phenomenological;
- gas transport is not yet derived from a named Magboltz/Garfield++ gas mixture;
- spacer and gas bulk conductivities are zero;
- the fishing-line/glass tangency is geometrically sharp;
- mechanical stress/strain is not included.

For publication-quality peak-field statements at the fishing-line contact, a
finite contact patch, rounding radius or experimentally justified deformation
model should be introduced.
