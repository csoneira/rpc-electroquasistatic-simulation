# MRPC spacer-field simulation

Reduced-order numerical study of electric-field redistribution in a multigap resistive plate chamber (MRPC), with particular emphasis on **aligned versus staggered polymer disk spacers**.

This repository consolidates the complete reproducible code path developed during an exploratory detector-design study. It is intentionally structured so that **Codex or another researcher can continue directly from the repository without reconstructing the original chat session**.

> **Status:** the repository now contains a validated nodal full-stack temporal 2D x-z pipeline for comparative spacer-field studies, plus the original reduced-order distributed-RC model as a fast regression/reference path. The 2D model is macroscopic and still does not replace microscopic gas transport.

## What is modeled

All gas gaps and glass plates are treated together as one coupled distributed RC system. The two outer glass surfaces are fixed HV electrodes. Internal glass plates float electrically and acquire their potentials through capacitive coupling, resistive conduction and deposited avalanche charge.

The central rate-loading/field loop is

```text
constant incident flux
        -> q_dep(E_eff)
        -> j = flux * q_dep
        -> glass/interface loading
        -> 2D electroquasistatic redistribution
        -> E_eff feedback into q_dep
```

Within this chain, the **strong detector-response phenomenology is isolated in
the mean deposited charge per event `q_dep(E_eff)`**. The relation
`j = flux * q_dep` is an averaging identity, not an independently fitted
`j(E)` law. The field response downstream of the current source is computed
by the RC/EQS solver. See `docs/RATE_LOADING_CLOSURE.md`.

The present implementation includes:

- three gas gaps and four glass plates;
- aligned and fully staggered spacer layouts;
- low-resistivity glass and ordinary float-glass corners;
- cosmic-rate and 10 kHz/cm² high-rate corners;
- pluggable deposited-charge closures `q_dep(E_eff)` feeding `j = flux*q_dep`;
- nonlinear backward-Euler/Newton time integration;
- static nonuniform lateral mesh;
- equilibrium local-field maps;
- mean field and reduced-field profiles;
- approximate vertical-track efficiency versus x;
- time-series diagnostics;
- cosmic-rate equilibrium validation;
- uniform-versus-nonuniform mesh benchmarking.

## Scientific data boundary

External measurements and published benchmark curves are analysis inputs, not
hidden solver dependencies. Production simulation code may consume only tables
explicitly adopted under `data/physics_inputs`; experimental and reference
evidence live under `data/experimental` and `data/reference` and are loaded by
`mrpc_analysis`.

This distinction is role-based. The production Lippmann–Riegler Fig. 11a
`q(E,gap)` table is a physics input, while the published Fig. 3b points used to
test it are reference evidence. See `data/README.md` and
`docs/SCIENTIFIC_DATA_BOUNDARIES.md` for the inventory, loader APIs,
provenance requirements, and automated dependency guards.

## Current reference geometry

| Parameter | Value |
|---|---:|
| Number of gas gaps | 3 |
| Gas gap | 0.25 mm |
| Glass thickness | 0.35 mm |
| Lateral domain | 80 mm |
| Spacer width in reduced 1D model | 2.0 mm |
| Nominal voltage per gap | 3.0 kV |
| Nominal field | 120 kV/cm |
| Staggered offsets, gaps 1/2/3 | 0, -17.5, +17.5 mm |
| Aligned spacer position | center in every gap |

The staggered set is centered as a group. In the 80 mm domain the spacer centers are therefore at x = 22.5, 40.0 and 57.5 mm.

## Operating corners

The default configuration defines four corners:

| Case | Glass resistivity | Rate |
|---|---:|---:|
| `lowR_cos` | 2.1e10 ohm cm | 0.013 Hz/cm² |
| `lowR_hi` | 2.1e10 ohm cm | 10 kHz/cm² |
| `highR_cos` | 1.3e12 ohm cm | 0.013 Hz/cm² |
| `highR_hi` | 1.3e12 ohm cm | 10 kHz/cm² |

All values are configurable in `configs/default.json`.

## Numerical mesh

The default mesh is static and nonuniform:

- 0.1 mm within 2 mm of a spacer center;
- 0.25 mm from 2 to 5 mm away;
- 0.5 mm in smooth regions;
- explicit cell boundaries at spacer edges and refinement-zone boundaries.

A uniform 0.1 mm mode is retained for validation. In the hardest float-glass/high-rate benchmark, the nonuniform mesh reduced the lateral cell count from 800 to roughly 200–300 and substantially reduced runtime while preserving the large-scale solution.

## Equilibrium policy

The exploratory work showed that one end time does not fit every operating corner.

- **High-rate cases:** 300 s is sufficient for the present model and parameters.
- **Low-R cosmic cases:** the validated reference uses 10,000 s.
- **Float-glass cosmic cases:** the validated reference uses 50,000 s. The staggered layout still showed measurable local relaxation at 10,000 s even though its global mean was already close to nominal.

Before equilibrium figures are created, the plotting workflow compares the last
two solved spatial snapshots. It rejects the result if any active-cell field
changes by more than 0.001 kV/cm.

For future parameter scans, a direct stationary nonlinear solve is preferable to integrating every point blindly to a fixed long time.

## Installation

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install --upgrade pip
pip install -e .[dev]
```

Run the tests:

```bash
pytest -q
```

The current repository tests were passing when the project was prepared.

### Continuous physics regression

GitHub Actions runs `.github/workflows/physical-fast.yml` on pushes, pull
requests, and manual dispatches. The job runs the ordinary tests, the focused
2D validation, and then forces a fresh complete 300 s `test_physics_fast`
calculation in the runner's temporary directory. A dedicated checker verifies
finite outputs, convergence and conservation limits, zero loading under the
spacer, and `j = flux*q_dep` in every active column. The resulting data and
figures are retained as a short-lived workflow artifact and are never committed
as reference results.

## Experimental true-2D pipelines

Two true-2D paths are now available alongside the validated 1D reference.

The local static solver:

```bash
make electrostatics2d
```

resolves `V(x,z)`, `Ex`, `Ez` and `|E|` around a disk edge or a circular
fishing line.

The full temporal solver:

```bash
make transient2d
make plots2d
make validate2d
```

uses one nodal full-stack x-z electroquasistatic model for the complete detector and for the complete simulated time. It does **not** hand off between local 2D and global 1D solvers. Cost is controlled by a static sparse nonuniform mesh: fine around spacer features and coarse in smooth far-field regions. Time-step size adapts, but the physical model does not change between early and late times.

The complete 16-run matrix (2 shapes × 4 operating corners × 2 layouts) has been executed to the configured end times and checked for late-time stationarity, current conservation, time-step convergence and representative mesh convergence. The 1D solver remains a regression/reference path rather than the primary comparative field solver.

See `docs/ELECTROSTATICS_2D.md`, `docs/TRANSIENT_2D.md` and `docs/TEMPORAL_2D_VALIDATION.md`.

### Configurable 2D phase-space scans

The temporal 2D solver can also run arbitrary named scans instead of only the
four historical rate/resistivity corners. The supplied catalog has `rate_test`,
`disk_diameter_high_rate`, `width_test_fixed_hv`,
`width_test_fixed_reduced_field`, `hv_scan`, the dedicated `minitrasgo_rpc`
geometry, `minitrasgo_hv_scan`, and
`minitrasgo_noise_scan`; every scan writes its numerical data and figures under
its own `results/scans/<label>/` directory and resumes exact completed points
automatically. Independent axes form a Cartesian product, while coupled axes
allow quantities such as gap width/HV or noise/total source rate to move
together.

Physics-regression presets are also available. `test_physics_fast` is a small
one-gap, one-point fishing-line run intended for quick checks after model
changes. `test_physics_charge_models` is the consolidated 18-point 250 µm scan:
six ALICE-TOF field/HV setpoints crossed with constant, normalized-logistic,
and absolute-field `alice_250um_empirical` deposited-charge closures. It also
generates direct `q_dep` versus field and nominal-charge versus HV comparisons.
`test_physics_complete` retains the original narrow three-gap chamber and
covers both rate/resistivity corners with staggered fishing lines. Their full
point-level field, current, profile, and temporal diagnostics use the same scan
plotting pipeline.

`test_electromechanical_two_lines` is a separate exploratory one-way test. It
uses the FAST one-gap detector with two fishing-line supports, then converts
the saved equilibrium field into Maxwell surface traction and independent
Euler–Bernoulli/Timoshenko glass-beam deflections. Run both stages with:

```bash
make PYTHON=.venv/bin/python electromechanics-test
```

This does not feed deformation back into the electrical calculation. See
`docs/ELECTROMECHANICAL_POSTPROCESS.md` before interpreting its stress or
deflection outputs. Its configuration explicitly preserves the historical
zero-gas/zero-spacer-conductivity baseline under which the local results were
obtained; it does not silently inherit the newer finite-leakage defaults.

The related `electromechanical_250um_distance_scan` repeats the full 300 s
electrical solution for twelve two-spacer separations using 250 µm glass, gas,
and fishing lines at a fixed 100 kV/cm nominal field. It then plots maximum
Euler–Bernoulli/Timoshenko deflection versus support distance, with a secondary
axis normalized by the gas-gap thickness:

```bash
make PYTHON=.venv/bin/python electromechanics-250um-scan
```

The `timing_rpc_flux_saturation` scan tests a distinct question using the same
250 µm timing-RPC geometry at 100 kV/cm: whether the equilibrium local field at
the gas-gap midplane, far from both fishing lines, approaches a high-flux
plateau. It spans 100 to 1e9 Hz/cm² and generates
`midgap_far_field_vs_flux.png`:

```bash
make PYTHON=.venv/bin/python flux-saturation-test
```

With the present normalized-logistic `q_dep(E)` closure, the calculated local
field does **not** saturate over that range; it continues decreasing through the
highest simulated decade. This field result should not be conflated with an
experimental claim that total RPC current saturates.

```bash
make PYTHON=.venv/bin/python scan2d-list
make PYTHON=.venv/bin/python scan2d SCAN=rate_test
make PYTHON=.venv/bin/python scan2d SCAN=disk_diameter_high_rate SCAN_FLAGS=--dry-run
make PYTHON=.venv/bin/python scan2d SCAN=rate_test SCAN_FLAGS=--ask-for-confirm
```

The confirmation flag prints the physical scan coordinates separately from
the runtime/numerical controls, including the requested and actual mesh sizes,
before asking `Proceed? [Y/n]`.

Each completed scan point now produces a full figure suite: representative-gap
field zoom, full-stack field view, an equal-mm-aspect full-stack view cropped to
contain every spacer, full-stack and spacer-zoom conductive-current maps in the
glass, equilibrium field profiles for every gas gap, and temporal field/current
diagnostics. Matched aligned and staggered points additionally receive
shared-scale comparison figures. Existing solved points are reused when the
command is rerun, so missing/new figures do not require recomputation.

The scan catalog is `configs/parameter_scans.json`. See
`docs/PHASE_SPACE.md` for the complete coordinate list, the fixed and swept
variables in each supplied scan, interpretation cautions, outputs, and examples.

The stored `disk_diameter_high_rate` case is an unrun future sensitivity scan:
seven disk diameters from 0.25 to 4 mm, at 10 kHz/cm² and with both aligned and
staggered layouts. In the x-z solver, diameter sets the lateral width of the
through-gap disk cross-section; it does not reproduce the out-of-plane current
flow around a real 3D circular button. See `docs/PHASE_SPACE.md` before drawing
quantitative experimental conclusions from it.

### Final 2D visualization and border-refinement workflow

After `make transient2d`, the current final analysis workflow is:

```bash
make plots2d
make figures2d-final
make gifs2d
make refine-line-border
```

`figures2d-final` generates the dense publication-oriented suite: full-stack
local-field maps, tightly zoomed `|E|`/`Ex`/`Ez` maps, field vectors,
equipotentials, temporal histories and solved profile evolution.

`gifs2d` reconstructs the local field from the stored temporal 2D voltage
snapshots and creates spacer-zoom animations through the solved temporal
checkpoints.

`refine-line-border` is the latest focused analysis. It takes the
`lowR_hi + fishing_line` temporal equilibrium state and uses its solved
potential as Dirichlet boundary data for a brute-force local x-z electrostatic
reconstruction around the middle-gap fishing-line border. The reference patch
uses 0.0015 mm spacing in x and z (about 601 × 401 nodes over a 0.90 mm ×
0.60 mm window). This gives much finer border detail without rerunning the
entire 80 mm detector at micron-scale resolution.

The local border reconstruction is a post-processing equilibrium refinement,
not a replacement temporal model. Global rate behavior and glass charging are
still supplied by the validated full temporal 2D calculation. Raw pointwise
field maxima at the ideal tangent fishing-line/glass contact remain
mesh-sensitive and should not be interpreted as physical peaks without a
finite contact/rounding model.

See `docs/FINAL_2D_WORKFLOW.md` and
`configs/fishing_line_border_refinement.json`.

## Reproduce the four corners

```bash
python3 scripts/run_corners.py \
  --config configs/default.json \
  --out results/generated
```

Generate the uniform-versus-nonuniform mesh comparison used by the mesh figures:

```bash
python3 scripts/benchmark_mesh.py \
  --config configs/default.json \
  --out results/generated/mesh_benchmark.csv
```

Then create the figures:

```bash
python3 scripts/make_plots.py \
  --config configs/fine_nonuniform.json \
  --results results/fine_nonuniform \
  --mesh-results results/generated \
  --selection configs/figure_selection_fine_nonuniform.json \
  --out results/selected_figures
```

The canonical figure directory combines the fine-nonuniform scientific results
with the mesh-validation data from the standard run. This keeps all 27 fresh
figures together in `results/selected_figures/` without duplicate filenames.

`configs/figure_selection_fine_nonuniform.json` is the canonical figure manifest. Move a figure ID between
its `plot` and `non-plot` lists, then rerun the command. Only IDs in `plot` are
generated. Figures are first rendered in a staging directory. After a successful
run, the figures previously in `results/selected_figures/` replace the contents
of `results/selected_figures/LAST/`, and the newly generated figures are moved
into the destination root. Thus the root contains only the latest successful
execution and `LAST/` contains exactly the preceding execution. Every known
figure ID must occur exactly once across the two manifest lists; misspellings,
missing IDs and duplicates produce a clear error.

Equivalent Make targets are available:

```bash
make test
make corners
make mesh
make plots
```

Generated numerical outputs include:

- `equilibrium_local_field_per_gap.csv`
- `equilibrium_summary.csv`
- `equilibrium_glass_charge_density.csv`
- `equilibrium_glass_current_density.csv`
- `time_history.csv`
- `time_snapshots_local_field_per_gap.csv`
- `mesh_benchmark.csv`
- `mesh_benchmark_profiles.csv`

Generated figures include:

- four corrected-equilibrium local gas-field maps with symmetric color limits,
  plus one combined eight-panel map sharing a single scale across all four cases;
- equilibrium distributed-RC surface-charge maps using thin schematic face
  bands: full-domain linear, spacer-focused linear zoom, and signed symmetric-log;
- equilibrium conductive-current maps in the glass, with full-domain and
  spacer-focused views, logarithmic magnitude coloring, and reduced-order
  lateral/through-thickness direction arrows;
- equilibrium field per gap and across-gap mean reduced field versus x, sharing x with glass/spacer maps;
- full-domain and left-spacer efficiency versus x, sharing x with stack maps;
- float-glass/high-rate detectable-cluster mean and efficiency;
- mean and median field versus time with a mean ± spatial-standard-deviation band;
- mean avalanche current versus time;
- solved multitime spatial field profiles for cosmic and high-rate cases;
- median achieved effective field versus the requested nominal field;
- cosmic stationarity relative to each case's configured final spatial field;
- mesh resolution, mean-field comparison, and relative mesh error for both layouts.

The default manifest enables all 27 figures. These are genuine regenerated
plots: the multitime profiles use stored solver checkpoints rather than
interpolation between initial and final states.

## Validate slow cosmic relaxation

```bash
python3 scripts/validate_equilibrium.py \
  --config configs/default.json
```

This explicitly checks the cosmic cases at late checkpoints. The float-glass/staggered case was the important reason not to assume 300 s is always equilibrium at cosmic rate.

## Benchmark the mesh

```bash
python3 scripts/benchmark_mesh.py \
  --config configs/default.json
```

This compares the locally refined mesh against the original uniform 0.1 mm mesh on the float-glass/high-rate corner.

## Finer nonuniform run

`configs/fine_nonuniform.json` halves all three lateral cell widths while
retaining the same spacer-centered refinement zones:

- 0.05 mm close to spacers;
- 0.125 mm in the intermediate region;
- 0.25 mm far from spacers.

Run it separately so the default reference results are preserved:

```bash
python3 scripts/run_corners.py \
  --config configs/fine_nonuniform.json \
  --out results/fine_nonuniform \
  --mesh nonuniform

python3 scripts/make_plots.py \
  --config configs/fine_nonuniform.json \
  --selection configs/figure_selection_fine_nonuniform.json \
  --results results/fine_nonuniform \
  --mesh-results results/generated \
  --out results/selected_figures
```

The fine-run figure manifest enables all 27 outputs. Twenty-one use the fine
nonuniform simulation, while the six mesh-comparison figures use the standard
benchmark profiles selected through `--mesh-results`.

## Thinner nonuniform run

`configs/thinner_nonuniform.json` halves the fine-nonuniform cell widths again:

- 0.01 mm within 0.25 mm of each spacer border;
- 0.025 mm close to spacers;
- 0.0625 mm in the intermediate region;
- 0.125 mm far from spacers.

The broader refinement-zone sizes, geometry, physics, end times, and stationarity gate
are unchanged. Run the simulation and then replace the canonical figure set with
the thinner-mesh results using:

```bash
make thinner
make plots-thinner
```

The numerical tables are written to `results/thinner_nonuniform/`. The plotting
step uses a benchmark generated from that same edge-refined configuration and
writes the selected figures to `results/selected_figures/`. `make thinner`
recomputes both the four-corner results and this matching benchmark. Its uniform
convergence reference remains explicitly fixed at 0.1 mm; the configured
nonuniform curve contains the 0.01 mm spacer-edge cells.

## Plot conventions

The plotting code follows the conventions established during the study:

- every scientific plot has gridlines;
- `plotting.cases` selects and orders the four-corner cases included in plots;
  the thinner configuration currently selects only `lowR_cos` and `lowR_hi`;
- ordinary result plots show equilibrium only;
- time-overlaid curves are reserved for explicit time-evolution studies;
- aligned and staggered configurations are compared side by side;
- aligned and staggered panels share y-limits within each directly comparable row;
- `plotting.gas_only_field_curves=true` hides each per-gap field curve inside
  that gap's spacer and hides mean-field curves wherever any gap has a spacer;
- local field uses the diverging `seismic` colormap;
- blue means below nominal, red means above nominal;
- white corresponds to `E = E0` and therefore 0% reduced deviation;
- reduced field is `100*(E/E0 - 1)`;
- color progression is symmetric around 0% so equal numerical deviations map to equal color distances;
- actual calculated min/max can be marked independently from colorbar limits;
- scientific-offset notation is avoided on field colorbars;
- `plotting.equal_aspect` controls true 1:1 millimetre scaling in x and z;
- the default is `false` because the physical 2.15 mm stack is visually very thin across an 80 mm lateral domain.

## Physics assumptions

The current model is deliberately reduced order.

### Electrical network

Each glass plate is represented by two lateral node chains, one per face.

At lateral cell i:

- through-glass conductance: `G_perp = sigma*A_i/t_g`;
- through-glass capacitance: `C_perp = eps0*epsr_glass*A_i/t_g`;
- neighboring cells are coupled laterally through the glass using their center-to-center distance.

That description is retained for the legacy 1D reference. In the canonical
temporal 2D solver, glass, gas, and spacer are finite-volume material regions
with their own permittivity and bulk conductivity. The default passive leakage
values are `sigma_gas_S_m = 1e-17` and
`sigma_spacer_S_m = 1e-16`. They are deliberately small effective inputs, not
material-calibrated measurements. Spacer-blocked columns still disable the
separate avalanche/rate-loading source.

### Rate loading and deposited-charge closure

The nominal field is

```text
E0 = V_per_gap / gap
```

and the loading is always constructed as

```text
j = flux * q_dep(E_eff)
```

The incident flux is prescribed by the operating point. The field dependence
belongs only to `q_dep(E_eff)`, the mean deposited/transferred charge per event.

The historical normalized logistic response is retained as one optional model
for `q_dep(E)/q_ref`, not as a separate current law. A field-independent
constant-charge model and directly tabulated empirical `q_dep(E/E0)` curves
are also supported. The reference charge can come from the existing simplified
Townsend/saturation estimate or be supplied directly in pC.

See `src/mrpc_sim/rate_loading.py` and `docs/RATE_LOADING_CLOSURE.md`.

### Efficiency model

The current efficiency estimate is qualitative. It uses the same field response to scale an effective Townsend coefficient, estimates the length required for a primary cluster to reach a configurable electron threshold, converts the remaining active length into a Poisson mean number of detectable clusters, and combines all gaps:

```text
eff = 1 - exp(-sum(mu_gap))
```

This is **not** yet a detector-performance prediction.

## Important limitations

1. The validated nodal temporal-2D path is the primary comparative spacer-field model; the original 1D distributed-RC solver remains a fast regression/reference model.
2. The legacy 1D disk spacer is represented as a strip in x; the 2D paths resolve disk-edge or circular fishing-line cross sections explicitly.
3. The gas is still an effective model, not yet a named mixture with Magboltz tables.
4. Microscopic electron/ion transport is not simulated.
5. The ideal tangent fishing-line/glass contact has a mesh-sensitive local field tail. The brute-force local border refinement improves spatial resolution but does not regularize that singular contact.
6. The optional one-way Maxwell-traction/beam post-processor provides exploratory pressure, load, and deflection scale estimates only; no reliable fracture/stress conclusion should be drawn from it.
7. Quantitative contact-peak claims require an experimentally justified finite contact patch, rounding/deformation model, and eventually a 3D treatment if out-of-plane geometry matters.

For the detailed theory sequence, begin with
`docs/RC_CIRCUIT_FORMALIZATION_TUTORIAL.md` (Part I: circuits and distributed
RC networks), then continue with
`docs/MAXWELL_2D_ELECTROQUASISTATIC_TUTORIAL.md` (Part II: Maxwell equations,
electroquasistatics, numerical discretization, and the canonical 2D solver).
See `docs/TUTORIAL.md` for the shorter didactic derivation and output-variable
guide, `docs/MODEL.md` for the compact model definition, and
`docs/DEVELOPMENT_NOTES.md` for the numerical history.

## Project structure

```text
.
├── AGENTS.md
├── README.md
├── configs/
│   └── default.json
├── docs/
│   ├── DEVELOPMENT_NOTES.md
│   ├── MAXWELL_2D_ELECTROQUASISTATIC_TUTORIAL.md
│   ├── MODEL.md
│   └── RC_CIRCUIT_FORMALIZATION_TUTORIAL.md
├── scripts/
│   ├── benchmark_mesh.py
│   ├── make_plots.py
│   ├── run_corners.py
│   └── validate_equilibrium.py
├── src/mrpc_sim/
│   ├── config.py
│   ├── io.py
│   ├── mesh.py
│   ├── model.py
│   ├── physics.py
│   ├── plotting.py
│   └── runner.py
└── tests/
    ├── test_mesh.py
    └── test_physics.py
```

## Guidance for Codex

**Read `AGENTS.md` before changing the model.**

The current choices are deliberate. In particular:

- do not revert to independent-gap boundary conditions;
- preserve floating internal plates;
- keep both aligned and staggered geometries in comparisons;
- use the nonuniform mesh by default;
- retain uniform 0.1 mm mode for convergence checks;
- keep the rate-loading factorization `j = flux*q_dep(E_eff)` explicit; do not hide a new field dependence inside an independent `j(E)` law;
- document physical-model changes in both the README and development notes.

## High-value next steps

1. specify the actual RPC gas mixture;
2. obtain `alpha_eff(E)`, attachment, drift velocity and other transport data from Magboltz/Garfield++;
3. implement a direct stationary nonlinear solve;
4. perform formal mesh-convergence tests;
5. scan applied HV and compare requested nominal field against median achieved field;
6. upgrade to 2D/3D electrostatic/conduction geometry for true disk spacers;
7. calibrate the efficiency model against measurement or microscopic simulation;
8. validate the one-way beam estimate against plate/solid mechanics and measured contact geometry before considering coupled electromechanics.

## Research status and licensing

This repository is currently **private research work**. No public license is granted by default. Add a license only when the owner decides how the work should be distributed.
