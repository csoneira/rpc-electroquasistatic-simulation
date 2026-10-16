# MRPC phase-space simulation

A phase-space-driven 2D electroquasistatic simulator for RPC/MRPC detector studies.

The public workflow of this repository is deliberately simple:

```text
phase-space selection
        ↓
resolve physical points
        ↓
build detector WORLD / geometry for each point
        ↓
run one simulation per point
        ↓
persist primitive point results
        ↓
analyze the completed phase-space dataset
```

The central rule is: **simulation advances physics; analysis never does**. A phase-space point is a fully specified detector and operating condition. Geometry is therefore part of resolving a point into a physical WORLD; it is not a separate simulation workflow. Once a campaign has been swept and stored, any number of analyses can be applied to the same persisted results without rerunning the detector physics.

## Core architecture

```text
PhaseSpaceRegion
        ↓
SimulationPoint / WorldRPCSpec
        ↓
WORLD + mesh + materials + sources
        ↓
SlowRPCSimulation
        ↓
PointResult
        ↓
result_store
        ↓
mrpc_analysis
```

The production electrical model solves the complete x-z detector stack as one coupled nodal electroquasistatic system,

```text
C dV/dt + G V = I_dep(V),
```

with irradiation represented through the explicit chain

```text
incident flux Phi
    → deposited charge per event q_dep(E_eff)
    → j = Phi q_dep
    → physical interface deposition
    → EQS redistribution
    → updated E_eff.
```

The main implementation lives in:

- `src/mrpc_sim/phase_space.py`, `scan_region.py`, `campaign.py` — phase-space definition and execution;
- `src/mrpc_sim/rpc_world.py`, `world.py`, `world_mesh.py` — detector WORLD and geometry construction;
- `src/mrpc_sim/simulation.py` — canonical single-point simulation facade;
- `src/mrpc_sim/model2d_nodal.py`, `eqs_solver.py` — full-stack x-z EQS model and nonlinear solve;
- `src/mrpc_sim/result_store.py` — persisted primitive results and provenance;
- `src/mrpc_analysis/` — analysis of stored campaigns.

See `docs/SIMULATION_ANALYSIS_ARCHITECTURE.md` for the execution contract and `docs/MODEL.md` for the physical model.

## Quick start

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e .[dev]
```

List the available phase-space selections:

```bash
make scan-list
```

Resolve one selection into its concrete points without solving anything:

```bash
make scan-plan SCAN=rate_test
```

Sweep the phase space and persist one result per point:

```bash
make scan SCAN=rate_test
```

Resume a partially completed compatible campaign:

```bash
make scan-resume SCAN=rate_test
```

Analyze the stored campaign without advancing physics:

```bash
make analyze SCAN=rate_test
```

The two normal user-facing Python entry points are therefore:

```bash
python scripts/run_phase_space_region.py --scan rate_test
python scripts/analyze_phase_space_region.py results/phase_space/rate_test
```

## Defining a study

The canonical execution inputs are:

- `configs/default.json` — a resolved detector/material/source/numerical base configuration;
- `configs/parameter_scans.json` — named phase-space selections using fixed coordinates, independent axes and coupled axes.

A point can vary detector geometry, material properties and operating conditions through the same phase-space machinery. Typical coordinates include rate, bulk resistivity, gap width, glass thickness, voltage, spacer shape, spacer size and spacer registration.

If a new scientific question can be expressed as another phase-space coordinate or another named phase-space selection, add it there rather than creating a new simulation runner.

Reusable detector/material metadata also exists under `configs/registry/`. The registry is bookkeeping and construction metadata; it is **not** a second execution engine.

## Repository layout

The repository is organized around the canonical workflow:

```text
src/
  mrpc_sim/          production phase-space, WORLD, simulation and persistence code
  mrpc_analysis/     analyses that consume stored results

configs/             canonical phase-space inputs plus reusable metadata
scripts/
  run_phase_space_region.py       canonical execution entry point
  analyze_phase_space_region.py   canonical analysis entry point
  studies/                        focused research consumers of the core
  validation/                     literature and physics-validation campaigns

tools/               maintenance, registry inspection and regression utilities
legacy/              historical/reference/publication workflows; not public API
results/             generated campaign and validation stores
artifacts/           deliberately committed evidence from selected studies
data/                production inputs and external/reference datasets
docs/                model, architecture, validation and research documentation
tests/               software, architecture and physics-regression tests
```

### What is the shareable core?

For reuse as a clean skeleton, the essential pieces are:

- `src/mrpc_sim/`;
- `src/mrpc_analysis/`;
- the canonical configuration format in `configs/`;
- `scripts/run_phase_space_region.py`;
- `scripts/analyze_phase_space_region.py`;
- `Makefile`, `pyproject.toml`, core tests and architecture/model documentation.

`legacy/`, publication material, committed study artifacts and experiment-specific studies preserve scientific provenance, but they are not required to understand or extend the execution architecture.

## Focused studies and validation

`scripts/studies/` contains explicit detector-design investigations. They may construct specialized WORLDS or perform study-specific reductions, but new simulations must still pass through the canonical simulation machinery rather than carrying copied Newton loops, timestep controllers or alternate production solvers.

`scripts/validation/` contains literature benchmarks and independent scientific checks. The principal validation anchors are exposed as:

```bash
make validate-riegler
make validate-carboni
make validate-abbrescia
make validate-core
```

For code integrity:

```bash
make smoke
make test
make architecture
```

Maintenance/regression utilities live under `tools/`; they are not normal study entry points.

## Results and reproducibility

Canonical campaigns are stored under:

```text
results/phase_space/<scan>/
```

Each completed point carries its resolved physical definition, numerical policy/provenance and primitive outputs. Compatible completed points can therefore be reused during `--resume`, and analyses can be added later without recomputing the physical campaign.

`artifacts/<study>/` is reserved for deliberately committed, compact scientific evidence from selected focused studies. Arbitrary generated scans do not belong there.

## Historical code

Older reduced-order, pandas-oriented, publication-specific and presentation workflows are retained under `legacy/` for provenance and reproducibility. They are intentionally outside the normal user path. When an old scientific workflow becomes active research again, migrate it to the phase-space/result-store architecture instead of extending the legacy runner.

The reduced-order 1D implementation and compatibility facades inside `src/mrpc_sim/` are likewise retained only where they support reference/regression behavior. New production work should extend `mrpc_sim.simulation`, the WORLD construction layer, phase-space resolution, persistence, or `mrpc_analysis`.

## Interpretation limits

The model is macroscopic. In particular:

- microscopic avalanche/transport fluctuations are not simulated event by event;
- the selected `q_dep(E,gap)` closure carries important phenomenology;
- spacer surface charge is not yet evolved as an independent surface-state PDE;
- electromechanics is currently one-way;
- the production WORLD is x-z with an implicit out-of-plane depth;
- true 3D current paths around finite circular spacer buttons are outside the present model;
- ideal tangent/contact peak fields are mesh/contact-model sensitive.

Use profiles, percentiles, active-column fractions and finite-region metrics rather than over-interpreting raw pointwise contact maxima.

## Documentation

Start with:

- `docs/README.md` — documentation map;
- `docs/SIMULATION_ANALYSIS_ARCHITECTURE.md` — canonical execution/persistence/analysis contract;
- `docs/PHASE_SPACE.md` — phase-space coordinates and supplied selections;
- `docs/MODEL.md` — detector/electrical model;
- `docs/TRANSIENT_2D.md` — temporal 2D solver;
- `docs/RATE_LOADING_CLOSURE.md` — deposited-charge closure;
- `docs/SCIENTIFIC_DATA_BOUNDARIES.md` — production inputs versus external evidence;
- `docs/STUDIES_AND_TESTS_SUMMARY.md` — completed scientific-study history;
- `docs/REPOSITORY_STUDY_AUDIT_AND_CLEANUP_2026-10-16.md` — repository audit that motivated the cleanup;
- `docs/REAL_DETECTOR_SIMULATION_TARGETS_2026-10-16.md` — literature-driven detector targets.

For AI-assisted development, `AGENTS.md` states the architecture and branch conventions.
