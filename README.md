# MRPC spacer-field simulation

Reduced-order numerical study of electric-field redistribution in a multigap resistive plate chamber (MRPC), with particular emphasis on **aligned versus staggered polymer disk spacers**.

This repository consolidates the complete reproducible code path developed during an exploratory detector-design study. It is intentionally structured so that **Codex or another researcher can continue directly from the repository without reconstructing the original chat session**.

> **Status:** proof of concept / reduced-order model. It is useful for mechanism studies, design scans, thesis figures and conference material, but it is not a substitute for a full 2D/3D electrostatic FEM plus microscopic gas-transport simulation.

## What is modeled

All gas gaps and glass plates are treated together as one coupled distributed RC system. The two outer glass surfaces are fixed HV electrodes. Internal glass plates float electrically and acquire their potentials through capacitive coupling, resistive conduction and deposited avalanche charge.

The central feedback loop is

```text
field -> avalanche/current -> glass charge redistribution -> field
```

The present implementation includes:

- three gas gaps and four glass plates;
- aligned and fully staggered spacer layouts;
- low-resistivity glass and ordinary float-glass corners;
- cosmic-rate and 10 kHz/cm² high-rate corners;
- field-dependent avalanche current;
- nonlinear backward-Euler/Newton time integration;
- static nonuniform lateral mesh;
- equilibrium local-field maps;
- mean field and reduced-field profiles;
- approximate vertical-track efficiency versus x;
- time-series diagnostics;
- cosmic-rate equilibrium validation;
- uniform-versus-nonuniform mesh benchmarking.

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
- **Cosmic-rate cases:** the validated reference uses 10,000 s. With extremely small deposited current, floating-plate charge redistribution can remain transient long after 300 s.

For future parameter scans, a direct stationary nonlinear solve or explicit stationarity criterion is preferable to integrating every point blindly to 10,000 s.

## Installation

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e .[dev]
```

Run the tests:

```bash
pytest -q
```

The current repository tests were passing when the project was prepared.

## Reproduce the four corners

```bash
python scripts/run_corners.py \
  --config configs/default.json \
  --out results/generated
```

Then create the figures:

```bash
python scripts/make_plots.py \
  --config configs/default.json \
  --results results/generated \
  --out results/generated/figures
```

Equivalent Make targets are available:

```bash
make test
make corners
make plots
```

Generated numerical outputs include:

- `equilibrium_local_field_per_gap.csv`
- `equilibrium_summary.csv`
- `time_history.csv`

Generated figures include:

- local gas-field maps;
- mean field versus x;
- reduced field `100*(<|E|>/E0 - 1)` versus x;
- approximate efficiency versus x;
- mean field versus time;
- mean avalanche current versus time.

## Validate slow cosmic relaxation

```bash
python scripts/validate_equilibrium.py \
  --config configs/default.json
```

This explicitly checks the cosmic cases at late checkpoints. The float-glass/staggered case was the important reason not to assume 300 s is always equilibrium at cosmic rate.

## Benchmark the mesh

```bash
python scripts/benchmark_mesh.py \
  --config configs/default.json
```

This compares the locally refined mesh against the original uniform 0.1 mm mesh on the float-glass/high-rate corner.

## Plot conventions

The plotting code follows the conventions established during the study:

- every scientific plot has gridlines;
- ordinary result plots show equilibrium only;
- time-overlaid curves are reserved for explicit time-evolution studies;
- aligned and staggered configurations are compared side by side;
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

Each gas gap contributes a local capacitive link between facing glass surfaces. In spacer cells, the dielectric constant is changed to the spacer value and avalanche current is disabled.

### Avalanche/current feedback

The nominal field is

```text
E0 = V_per_gap / gap
```

and the local current is represented phenomenologically as

```text
j(E) = j0 * f(E/E0)
```

where `f` is a normalized logistic response. The avalanche charge estimate uses an effective Townsend coefficient and a hard space-charge saturation electron count.

### Efficiency model

The current efficiency estimate is qualitative. It uses the same field response to scale an effective Townsend coefficient, estimates the length required for a primary cluster to reach a configurable electron threshold, converts the remaining active length into a Poisson mean number of detectable clusters, and combines all gaps:

```text
eff = 1 - exp(-sum(mu_gap))
```

This is **not** yet a detector-performance prediction.

## Important limitations

1. The model has one lateral dimension only.
2. A disk spacer is represented as a strip in x; its true circular boundary is not resolved.
3. The gas is still an effective model, not yet a named mixture with Magboltz tables.
4. Microscopic electron/ion transport is not simulated.
5. Spacer-edge electrostatic singularities are not quantitatively resolved.
6. No reliable mechanical fracture/stress conclusion should be drawn from this model.
7. A full 2D/3D electrostatic-conduction solver is required before quantitative spacer-edge claims.

See `docs/MODEL.md` for the model definition and `docs/DEVELOPMENT_NOTES.md` for the numerical history.

## Project structure

```text
.
├── AGENTS.md
├── README.md
├── configs/
│   └── default.json
├── docs/
│   ├── DEVELOPMENT_NOTES.md
│   └── MODEL.md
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
- do not silently alter the avalanche/current law or efficiency model;
- document physical-model changes in both the README and development notes.

## High-value next steps

1. specify the actual RPC gas mixture;
2. obtain `alpha_eff(E)`, attachment, drift velocity and other transport data from Magboltz/Garfield++;
3. implement a direct stationary nonlinear solve;
4. perform formal mesh-convergence tests;
5. scan applied HV and compare requested nominal field against median achieved field;
6. upgrade to 2D/3D electrostatic/conduction geometry for true disk spacers;
7. calibrate the efficiency model against measurement or microscopic simulation;
8. only then consider coupled mechanical stress calculations.

## Research status and licensing

This repository is currently **private research work**. No public license is granted by default. Add a license only when the owner decides how the work should be distributed.
