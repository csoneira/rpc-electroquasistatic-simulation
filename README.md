# MRPC spacer-field simulation

Macroscopic 2D electroquasistatic simulation of multigap resistive plate
chambers (MRPCs), focused on rate-induced field redistribution, spacer geometry,
and detector-design comparisons.

The production model solves the complete x-z detector stack as one coupled
nodal system. The original reduced-order 1D distributed-RC model is retained
only as a reference/regression path.

## Canonical architecture

```text
PhaseSpaceRegion
        ↓
SimulationPoint / WorldRPCSpec
        ↓
SlowRPCSimulation
        ↓
Step 1: physical deposition / I_dep
Step 2: nonlinear EQS solve
Step 3: optional one-way diagnostics
        ↓
StopPolicy
        ↓
PointResult
        ↓
result_store
        ↓
mrpc_analysis
```

The important rule is simple: **simulation advances physics; analysis never
does**. Recording requirements are chosen before execution, raw primitive
results are persisted, and downstream analyses consume those stored results.

Core modules:

- `src/mrpc_sim/simulation.py` — canonical execution facade;
- `src/mrpc_sim/model2d_nodal.py` — full-stack nodal x-z electrical model;
- `src/mrpc_sim/eqs_solver.py` — implicit nonlinear Step-2 solver;
- `src/mrpc_sim/rpc_world.py`, `world.py`, `world_mesh.py` — physical WORLD,
  geometry and material rasterization;
- `src/mrpc_sim/deposition.py`, `spacer_idep.py` — Step-1 deposition;
- `src/mrpc_sim/campaign.py`, `scan_region.py` — phase-space execution;
- `src/mrpc_sim/result_store.py` — raw persistence;
- `src/mrpc_analysis/` — analysis and visualization.

See `docs/SIMULATION_ANALYSIS_ARCHITECTURE.md` for the execution contract.

## Physical model

The electrical state satisfies the semi-discrete EQS equation

```text
C dV/dt + G V = I_dep(V)
```

on one nonuniform Cartesian x-z mesh. Glass, gas and spacer contribute their
configured dielectric and Ohmic response to the same system.

Irradiation enters separately:

```text
incident flux Phi
    → deposited charge per event q_dep(E_eff)
    → j = Phi q_dep
    → physical receiver/interface deposition
    → EQS redistribution
    → updated E_eff
```

`q_dep(E_eff)` is the detector-response closure. `j = Phi*q_dep` is bookkeeping,
not an independently fitted current law.

The default reference detector has:

| Quantity | Value |
|---|---:|
| gas gaps | 3 |
| gas-gap thickness | 0.25 mm |
| glass thickness | 0.35 mm |
| lateral detector width | 80 mm |
| nominal voltage per gap | 3 kV |
| nominal field | 120 kV/cm |
| disk-spacer width | 2 mm |
| staggered offsets | 0, -17.5, +17.5 mm |

The model is 2D with an implicit unit out-of-plane depth. A disk spacer is
therefore represented by its x-z profile, not by a complete 3D circular button.

## Install

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e .[dev]
```

## Canonical workflow

List available phase-space studies:

```bash
make scan-list
```

Inspect a scan without solving anything:

```bash
make scan-plan SCAN=rate_test
```

Run it:

```bash
make scan SCAN=rate_test
```

Resume compatible completed points:

```bash
make scan-resume SCAN=rate_test
```

Analyze the persisted campaign:

```bash
make analyze SCAN=rate_test
```

The launcher itself can also be used directly:

```bash
python scripts/run_phase_space_region.py --scan rate_test --plan-only
python scripts/run_phase_space_region.py --scan rate_test --resume
```

## Tests and physics validation

Run the cheap structural/reference smoke gate first:

```bash
make smoke
```

Run the full unit/integration suite:

```bash
make test
```

Run the architecture-boundary regression:

```bash
make architecture
```

The three principal physics-validation anchors are:

```bash
make validate-riegler
make validate-carboni
make validate-abbrescia
```

Their roles are different:

- **Lippmann-Riegler:** quantitative stationary planar electrodynamic validation.
  With the same `q(E)` closure, the EQS solution reproduces the Riegler DC
  fixed point to numerical precision.
- **Carboni:** qualitative high-rate mechanism cross-check. The model reproduces
  current saturation and high-rate I-V linearization; no absolute calibration
  of Carboni's irradiation coordinate is claimed.
- **Abbrescia 2024 ALICE STD:** independent rate/current cross-validation of the
  macroscopic `flux → charge → current → resistive voltage loss` chain. The
  accepted leave-one-condition-out comparison predicts the other irradiation
  condition to about 4% in current and within about 13 V in corrected gas
  voltage.

After major execution-architecture changes, run all three:

```bash
make validate-core
```

`make local-ci` runs the broader and more expensive local scientific regression
suite.

## Current research studies

Study scripts live in `scripts/studies/`; committed numerical outputs for recent
geometry studies live under `artifacts/`.

Recent questions include:

- aligned versus staggered spacer layouts;
- disk versus fishing-line profiles;
- finite-width versus diagonal deposition kernels;
- trapezoidal disk profiles;
- insulating spacers with floating conductive cores;
- explicit external HV routing versus direct electrode Dirichlet conditions;
- small assembly misalignment/staggering of nominally aligned disks;
- closed-RPC boundary-condition comparisons.

The recent spacer studies are intentionally implemented as modifications of the
physical WORLD while reusing the same canonical simulation mechanics.

## Result locations

There are two output conventions because the repository contains both current
campaign infrastructure and archived study/publication work:

- `results/phase_space/<scan>/` — canonical persisted phase-space campaigns;
- `artifacts/<study>/` — committed outputs for focused recent design studies;
- `results/validation/` — regenerated validation outputs, normally local unless
  deliberately promoted to tracked reference evidence;
- `docs/publication/` — archived publication/presentation material and reference
  figures.

Experimental/reference evidence and production physics inputs are deliberately
separated under `data/`; see `docs/SCIENTIFIC_DATA_BOUNDARIES.md`.

## Compatibility and historical code

Historical paths are intentionally retained only where they still reproduce a
reference result or archived output:

- `src/mrpc_sim/mesh1d.py` → `model1d.py` → `runner1d.py` — reduced-order 1D
  reference implementation;
- `src/mrpc_sim/mesh.py`, `model.py`, `runner.py` — thin compatibility facades
  for old 1D imports;
- `runner2d_nodal_adaptive.py` — adapter for older scripts that expect the former
  pandas-oriented 2D result ABI.

The independent pre-nodal 2D transient solver has been removed; Git history is
the provenance archive. New studies must use `mrpc_sim.simulation` directly.

When an old output pipeline is specifically needed:

```bash
make reference-1d-corners
make compatibility-2d-corners
```

Do not build new physics on either compatibility path.

## Important interpretation limits

The current simulation is a macroscopic detector model. In particular:

- microscopic avalanche/transport fluctuations are not simulated event by event;
- the production `q_dep(E,gap)` closure carries important phenomenology;
- extrapolation of Lippmann-Riegler charge data far beyond its native gap range
  is provisional;
- spacer surface charge is not yet evolved as an independent surface-state PDE;
- the WORLD is fixed during the electrical solve;
- electromechanics is presently one-way;
- ideal tangent/contact field maxima are mesh/contact-model sensitive;
- genuine 3D current paths around finite disk spacers are outside the x-z model.

Use field profiles, percentiles, active-column fractions and finite-region
metrics instead of over-interpreting raw pointwise contact maxima.

## Documentation

Start here for details:

- `docs/SIMULATION_ANALYSIS_ARCHITECTURE.md` — execution and analysis contract;
- `docs/MODEL.md` — detector/electrical model;
- `docs/TRANSIENT_2D.md` — temporal 2D solver;
- `docs/RATE_LOADING_CLOSURE.md` — deposited-charge closure;
- `docs/K_GAUSSIAN_SPECIES_SPREAD.md` — physical deposition receivers;
- `docs/SCIENTIFIC_DATA_BOUNDARIES.md` — production inputs vs external evidence;
- `docs/DEVELOPMENT_NOTES.md` — historical development notes;
- `docs/STUDIES_AND_TESTS_SUMMARY.md` — completed scientific-study and validation
  inventory accumulated through the October 2026 spacer-engineering work;
- `docs/REPOSITORY_STUDY_AUDIT_AND_CLEANUP_2026-10-16.md` — dated audit of active
  geometries, scan definitions, study drivers, result status, and cleanup plan;
- `docs/REAL_DETECTOR_SIMULATION_TARGETS_2026-10-16.md` — dated literature survey
  and ranked real-detector targets for spacer-registration and rate-loading work.

For script navigation see `scripts/README.md`. For AI-assisted development,
`AGENTS.md` states the current architecture and non-negotiable conventions.
