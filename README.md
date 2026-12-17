# MRPC phase-space simulation

A phase-space-driven 2D/3D electroquasistatic simulator for RPC/MRPC detector studies.

The public workflow of this repository is deliberately simple:

```text
01 proposal and fixed-experiment resolution
        ↓
02 simulation of each resolved WORLD
        ↓
03 persistence of primitive SimulationResult data
        ↓
04 analysis of completed proposal runs
```

The central rule is: **simulation advances physics; analysis never does**. A fixed experiment is a fully specified detector and operating condition. Geometry is therefore part of resolving a fixed experiment into a physical WORLD; it is not a separate simulation workflow. Once a proposal run has been stored, any number of analyses can be applied to its persisted results without rerunning detector physics.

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
SimulationResult
        ↓
result_store
        ↓
mrpc_analysis
```

The production electrical model solves the detector stack as one coupled nodal electroquasistatic system,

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

The production implementation lives in:

- `software/src/mrpc_sim/proposal/` — proposal expansion, fixed-experiment planning, execution and run manifests;
- `software/src/mrpc_sim/stage0_setup/` — WORLD, geometry and mesh construction;
- `software/src/mrpc_sim/stage1_run/step_1_deposition/` — irradiation, charge closures and deposited-current calculation;
- `software/src/mrpc_sim/stage1_run/step_2_eqs_evolution/` — transient driver and EQS evolution;
- `software/src/mrpc_sim/stage1_run/step_3_electromechanics/` — reserved electromechanical stage (idle in current runs);
- `software/src/mrpc_sim/backends/` — dimension-specific solver/model construction and shared backend contracts;
- `software/src/mrpc_sim/storage/` — persisted primitive results, fingerprints and execution timing;
- `software/src/mrpc_analysis/shared/` and `specific/` — common and proposal-specific analysis of stored runs.

To optimize the numerical solve, start in `stage1_run/step_2_eqs_evolution/spatial_model_2d.py` for 2D or `spatial_model_3d.py` for 3D. `eqs_solver.py` contains shared stationary/nonlinear solve routines, while `simulation.py` controls adaptive time stepping and calls the model. Step 1 changes belong in `step_1_deposition/`; WORLD and mesh changes belong in `stage0_setup/`.

See the ordered [project book](docs/library/00_BOOK_GUIDE.md) for the physical model, numerical stages, proposal workflow, evidence, bibliography, and historical-source register. The current manuscript is in `docs/article/`; previous documentation and article drafts are in `docs/legacy/`.

For the open scientific research and validation backlog, see [Scientific limitations](docs/research/SCIENTIFIC_LIMITATIONS.md). For the current production scope, proposal classification, outstanding validation and limitations, see [release readiness](docs/release/READINESS.md), the [proposal register](docs/release/PROPOSALS.md), and the [production code map](docs/release/ARCHITECTURE.md). These are revision-specific operational documents; the scientific reference book remains separate.

Development coordination and audit records are indexed in [docs/audit/](docs/audit/README.md). Agents must explicitly read the [protocol](docs/audit/coordination/AGENTS.md) and [current handover](docs/audit/coordination/CONTINUATION.md); no root-level agent instructions are required by the simulator.

## Modular microphysics workflow (v0.5.0 release candidate)

The mandatory input interface exposes the electrical state and resolved DOMAIN
geometry. The mandatory output interface accepts a signed physical surface
deposition kernel K in C/(event m²). Every intermediate physics operation is
independently replaceable.

```text
        EQS: accepted or trial electrical state, resolved DOMAIN
                              |
                              v
     +-------------------------------------------------------+
     | 00  INPUT INTERFACE                       MANDATORY   |
     | HV(t), Phi(t,x,y), V(t,x,y,z), DOMAIN geometry          |
     +------------------------+------------------------------+
                              |
                              v
     .-------------------------------------------------------.
     | REPLACEABLE MICROPHYSICS (strictly inside DOMAIN)      |
     |                                                       |
     | 01  Electrical preprocessing                          |
     |     x,y,z coordinates; geometry-independent           |
     |                         |  E(x,y), local conditions   |
     | User fields ----------->+                             |
     |                         v                             |
     | 02  Charge response / q(E) LUT                        |
     |     x,y coordinates; geometry-independent             |
     |                         |  q(x,y), profile parameters |
     | Custom q(E) or q(x,y) -->+                             |
     |                         v                             |
     | 03  Deposition profiles                               |
     |     f_g(delta x,delta y; x,y); geometry-independent    |
     |                         |  local signed profiles      |
     | User profiles/tables -->+                             |
     |                         v                             |
     | 04  Physical kernel assembly                          |
     |     distributes profiles over DOMAIN surfaces         |
     |                         |                             |
     '-------------------------|-----------------------------'
                               v
     External microscopic ---> physical K on any valid mesh
     simulator or fixed K      |
                               v
     +-------------------------------------------------------+
     | 05  OUTPUT INTERFACE                      MANDATORY   |
     | Validate physical K; conservative transfer; accounting |
     | Exact zero-spread fast path; final EQS node assembly    |
     +------------------------+------------------------------+
                              |
                              v
                   deposition current -> EQS -> updated V

     VISUALIZATION: optional read-only inspection of all stages
                    and final current; not a computation stage.
```

User entry points: provide local physical conditions to charge response,
replace the charge law alone, provide charge/profile parameters to profile
generation, arbitrary profiles to physical kernel assembly, or a full
geometry-resolved kernel directly to the output interface. Both interfaces
are always present, including for a precomputed K and identity mesh transfer.
An exact zero-spread descriptor bypasses unnecessary profile discretization
and matrix materialization; it still obeys both interfaces. Irradiation is
separate from the per-event kernel; source masking never removes receivers.

### Common 2D and 3D interface

The same public quantities are used in both dimensions: HV(t), Phi(x,y,t)
and V(x,y,z,t), in SI. The development accessor provides `fields.HV(t)`,
`fields.Phi(x,y,t)`, `fields.V(x,y,z,t)` and
`fields.delta_V(upper_xyz,lower_xyz,t)` on a bound electrical snapshot.
Coordinates can be broadcast arrays; time must be the snapshot time.
Native 2D section coordinates map to global coordinates through the resolved
section transform; off-section sampling is rejected, not silently extruded.
Native 3D uses its x,y,z grid. No redundant 3D arrays are required in 2D.
The sampler uses piecewise multilinear reconstruction; use the precise
difference operation and native numerical descriptors for physical coupling,
not subtraction of rounded absolute voltages. Numerical access does not yet constitute automatic solver integration.

For an existing resolved 2D or supported 3D EQS model, the development adapter
`MicrophysicsInputAdapter(model)` caches its geometry and numerical gap
sampling descriptors. Explicitly capture a matching ordinary or split
voltage state with `adapter.capture(voltage, time_s=..., state_id=...,
state_kind="accepted")` (or `"trial"`). The result provides the same
coordinate methods, the actual incident flux and applied commands,
`domain_geometry`, and precise `gap_voltage_drop_V` with numerical
`gap_geometry` descriptors. Time and state identity are supplied by the
caller; the model must already be at the corresponding operation.
The adapter is currently an explicit snapshot/export path, not an
automatic solver callback. The 3D exporter uses the model's actual resolved
region extents, disk cylinders and clipped y bounds. Finite-thickness copper and paint films, and supported silver frame and
frame_cross patterns, are exported as clipped physical regions using the
existing geometry helpers. Supported overlay regression cases have been verified.
3D irradiation remains uniform as in the current production solver.

### Ordered implementation modules

All new microphysics modules live in
[`step_1_deposition/`](software/src/mrpc_sim/stage1_run/step_1_deposition/).
Consecutive numeric prefixes indicate the default data flow, not mandatory
execution of intermediate stages. Multiple helpers in one stage share its
prefix. Visualization is not numbered because it is an optional observer.
Names explicitly identify mandatory interfaces and optional intermediate implementations, as well as their responsibilities. Optional means replaceable or bypassable by supplying a compatible intermediate result, not that the physical output contract can be omitted. Provisional letter labels are retired.

| Prefix | Stage | Interface status | Implementation |
| --- | --- | --- | --- |
| `step_00_mandatory_` | Input interface | Mandatory | Actual-model DOMAIN/state/field access, numerical gap geometry, ordinary/split snapshots and lightweight local sampling for supported cases |
| `step_01_optional_` | Electrical preprocessing | Optional, replaceable | Signed gap field, physical magnitude (V/m), polarity and source-work masks |
| `step_02_optional_` | Charge response | Optional, replaceable | Absolute-field response and physical derivative; normalized charge models retired |
| `step_03_optional_` | Deposition profiles | Optional, replaceable | Signed source-indexed Dirac, tabulated and separable continuous intrinsic profiles |
| `step_04_optional_` | Physical kernel assembly | Optional, replaceable | Scoped rectangular integration, exact obstructed Dirac assembly, restricted offline tabulated disk integration |
| `step_05_mandatory_` | Output interface | Mandatory | Physical K, conservative overlap, matched full/structured/direct evaluations, explicit independent finite-cell and descriptor-aware disk EQS binding |
| `visualize_optional_` | Visualization | Optional, read-only | Unified inspection remains planned |

The new numerical interfaces are implemented and covered by scoped regression tests. Existing production execution and its supported physical configurations remain distinct from explicit reference and experimental microphysics paths. Independent external kernels are explicit evaluations, not automatically selected implicit solver callbacks. Arbitrary curved finite-spread integration, independent multigap external providers, additional extruded/clipped adapters and runtime selection are deferred. The final-version local suite passed all 1,296 tests, including the genuinely regenerated Example 01 reference; complete resolved plans match v0.4.0 (30 proposals, 546 points). Hosted promotion checks remain pending. See the [release convergence plan](docs/release/V050_CONVERGENCE.md).

See the [scientific and numerical specification](docs/research/MICROPHYSICS_ARCHITECTURE.md)
and [development roadmap](docs/research/DEVELOPMENT_ROADMAP.md).

## Development and versioning

The permanent branches are `develop` (implementation), `test` (consolidated verification), and `main` (accepted releases). Releases follow [Semantic Versioning 2.0.0](https://semver.org/). See the [development and release policy](docs/release/DEVELOPMENT.md) for promotion, scientific regression gates and version compatibility. The official released snapshots are identified by immutable version tags; development copies are not releases.

## Verified reference workflows

The restricted release candidate has passed representative direct-electrode 2D
and passive 3D workflows (see [release readiness](docs/release/READINESS.md)).
On develop, one full finite-feed 2D HV cycle with experimental grouped split storage and growth policy has passed independent current, energy and temporal-convergence checks at three resolutions ([numerical evidence](docs/audit/reports/RPC-149-review.md)). This is a bounded configuration, not a new default or general certification. Active 3D and continuum peak-field convergence have not been established. Proposal availability does
not imply numerical or experimental validation. The existing smooth HV
program is verified for the direct-electrode reference only.

## Quick start

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e .[dev]
```

List the available proposals:

```bash
make proposal-list
```

Resolve a proposal into its fixed experiments without solving anything:

```bash
make proposal-plan PROPOSAL=abbrescia_alice_direct_electrode
```

Run the two verified 2D direct-electrode reference points to their configured
physical stop condition, persist the results, then run common and specific
analysis:

```bash
make proposal-run PROPOSAL=abbrescia_alice_direct_electrode
```

Select the verified passive middle-mesh 3D point with a resumable 180 s
wall-clock budget (the full mesh-comparison hook needs other points):

```bash
make proposal-run PROPOSAL=microgap_potential_mesh_benchmark_3d DIMENSION=3D ABSTRACT_EXPERIMENTS=middle_3d RUN=passive_3d_reference
```

After the selected run completes, generate common products with
`make analyze PROPOSAL=microgap_potential_mesh_benchmark_3d RUN=passive_3d_reference COMMON_ONLY=1`.

The 3D wall-clock run skips analysis because its points may be incomplete. Use
the same `RUN` with `make proposal-resume ... DIMENSION=3D` to continue; after
all points complete, use `make analyze` (or set `SKIP_ANALYSIS=0` on the final
resume). The proposal's `runtime.wall_clock_limit_s_by_dimension.3D` value
controls this budget; `STOP_AFTER_WALL_SECONDS` overrides it. A 2D-only selection
also honors an explicitly declared `runtime.wall_clock_limit_s_by_dimension.2D`.
Without that setting, a 2D-only run uses its physical stop policy. `DIMENSION=all`
selects all available dimensions; if 3D is present, the configured 3D budget
(or the 180 s default) applies to the whole selected plan. Explicit step-count
or wall-clock overrides take precedence.

After each completed run (unless analysis was explicitly skipped), the same command launches the common stored-result
analysis (summary and mesh maps), then any proposal-specific analysis as a
separate process.

Resume a partially completed compatible proposal run:

```bash
make proposal-resume PROPOSAL=passive_hv_turn_on RUN=<existing-run>
```

Run a short start-of-simulation smoke segment without changing the proposal:

```bash
make proposal-run PROPOSAL=passive_hv_turn_on STOP_AFTER_STEPS=1
```

`STOP_AFTER_STEPS=1` builds the normal proposal WORLD and mesh, accepts one
solver superstep, persists the normal final-state arrays and runs the analysis.
It does not alter the proposal's physical-time horizon or scheduled operations.
Smoke and full runs both live under `results/<proposal>/<run>/`; run names are
timestamped by default and can be selected with `RUN=<name>`. The direct
launcher offers the same option as `--stop-after-steps N`.

Rerun common analysis followed by the proposal-specific analysis recorded in
the run manifest, without advancing physics:

```bash
make analyze PROPOSAL=passive_hv_turn_on RUN=<existing-run>
```

For a completed selected-point run whose campaign analyzer requires other
meshes or control points, use the same analysis launcher with an explicit
common-only selection:

```bash
make analyze PROPOSAL=microgap_potential_mesh_benchmark_3d RUN=<existing-run> COMMON_ONLY=1
# Equivalent direct command:
python software/orchestration/analyze_proposal.py <run-directory> --common-only
```

This still verifies the persisted inputs and writes the derived fields,
closure report, final-state summary and mesh maps. It does not launch a
proposal-specific comparison or relax completion/provenance checks. The
default remains common plus configured campaign analysis. For a selected
run, do not interpret a missing reference/control as a zero difference.

Execution profiling is stored beside the run, at
`<run-directory>/../metadata/execution_timing.csv`; filter rows by the
actual run ID (directory basename) and fixed point ID. This is separate
from primitive point payloads.

The normal Python entry points follow the same ordered hierarchy. To resume a
run through the Python launcher, pass the same `--run-id` used to create it and
add `--resume`:

```bash
python software/orchestration/run_proposal.py --proposal passive_hv_turn_on
python software/orchestration/analyze_proposal.py results/passive_hv_turn_on/<run>
```

The Makefile owns the order: `make proposal-run` runs the proposal command, waits for
successful simulation and persistence, then runs analysis. The proposal
command does not call analysis itself. Solver and persistence responsibilities
are implemented by `mrpc_sim`; they are not represented by empty orchestration
directories or extra command-line runners.

## Defining a study

The canonical execution inputs are:

- `configs/shared/physical/` and `configs/shared/computational/` — reusable physical and numerical defaults;
- `configs/specific/proposals/<proposal-id>/proposal.json` — defines the abstract experiments, proposal-wide values/axes, requested outputs, and analysis entry points. The runner discovers these files directly; no registration index is required.

A proposal can vary detector geometry, material properties and operating conditions through the same phase-space machinery. Typical variables include rate, bulk resistivity, gap width, glass thickness, voltage, spacer shape, spacer size and spacer registration.

An abstract experiment pairs a physical setup (detector, materials, charge closure, and HV/flux program) with a computational setup (dimension, mesh, solver, and computational stopping rules). Each setup declares sweepable properties in `_variables`; config-backed properties are explicitly undetermined there. The proposal's `fixed` values or `axes` resolve those properties into fixed experiments. Output requests and proposal-specific analysis are configured in `proposal.json`.

Reusable passive WORLD-fill materials are defined in `configs/shared/physical/materials.json`. Each proposal owns paired setup files under `setups/physical/` and `setups/computational/`.

Each entry under `abstract_experiments` references a physical setup and a computational setup, for example `physical_setup: "setups/physical/rpc.json"` and `computational_setup: "setups/computational/rpc_3d.json"`. Both paths are relative to the proposal folder. Put one set of values under `fixed` for a single fixed experiment; add `axes` or `coupled_axes` to expand the proposal's phase-space region into multiple fixed experiments.

## Terminology

- **Proposal**: the runnable scientific study, identified by `proposal_id`. It defines abstract experiments, values or sweep axes, requested outputs, and analysis entry points.
- **Physical setup**: detector geometry, material properties, charge closure, and HV/irradiation programs.
- **Computational setup**: dimension, mesh, solver, and numerical stopping configuration.
- **Abstract experiment**: a physical setup paired with a computational setup. Its declared variables may be fixed or swept by the proposal.
- **Fixed experiment**: one fully resolved choice of all abstract-experiment variables. The solver executes one fixed experiment and stores it internally as a point.
- **Phase-space region**: the set of parameter combinations generated by the proposal's fixed values and axes.
- **Scan**: the act of expanding fixed values and axes into fixed experiments. It is an operation, not a separate configuration object.
- **Run**: one execution record for some or all of a proposal's fixed experiments, stored under `results/<proposal>/<run>/`.

`proposal-*` commands are the active interface. Historical campaign and scan launchers are kept under `legacy/`; they are not aliases for the current workflow.

## Repository layout

The root retains conventional entry points: `README.md`, `.gitignore`, `Makefile`, `pyproject.toml` and `MANIFEST.in`. The Makefile delegates to `software/orchestration/Makefile`; packaging logic is in `software/packaging/`; website tooling is in `docs/website/`. Scientific input definitions remain in `configs/`.

The repository is organized so the filesystem itself mirrors the project architecture:

```text
software/
  src/
    mrpc_sim/        production phase-space, WORLD, simulation and persistence code
    mrpc_analysis/
      shared/        shared analysis of stored results
      specific/      proposal-specific analysis entry points
  orchestration/
    run_proposal.py                 resolve, simulate and persist fixed experiments
    analyze_proposal.py             analyze persisted proposal results
    plot_proposal_geometry_mesh.py  setup preflight; no time evolution
  tests/             software tests and local regression-gate runner

configs/             shared inputs and study-specific definitions
  shared/
    physical/         reusable physical defaults and WORLD materials
    computational/    reusable mesh, timestep and solver defaults
    charge_closures/  reusable q(E,g) tables and their catalog
  specific/
    proposals/<id>/
      proposal.json   abstract experiments, values/axes, outputs and analysis hooks
      setups/
        physical/      geometry, materials, charge closure and HV/flux programs
        computational/ dimension, mesh and solver configuration for that setup

legacy/              historical workflows, archived inputs and old results
results/             generated proposal-run and validation stores
legacy/PAST_RESULTS/   archived simulation outputs
data/                measurements and simulations
docs/library/        ordered project book: model, workflow, tutorials, evidence
docs/audit/          audit coordination, reports and historical archive index
docs/release/        verification scope, proposal register and architecture
docs/article/        current clean-start LaTeX manuscript
docs/legacy/         previous documentation, article drafts and historical files
```

`make proposal-run` runs the proposal entry point and then the analysis entry point in
order. Each script has one responsibility; reusable solver and persistence
implementation lives in `software/src/`. Historical standalone studies are
isolated under `legacy/studies/`.

### What is the shareable core?

For reuse as a clean skeleton, the essential pieces are:

- `software/src/mrpc_sim/`;
- `software/src/mrpc_analysis/`;
- the canonical configuration format in `configs/`;
- `software/orchestration/run_proposal.py` and
  `software/orchestration/analyze_proposal.py`;
- `Makefile`, `pyproject.toml`, core tests and architecture/model documentation.

`legacy/`, publication material, committed study artifacts and experiment-specific studies preserve scientific provenance, but they are not required to understand or extend the execution architecture. The current scientific and workflow documentation is consolidated in [`docs/library/`](docs/library/00_BOOK_GUIDE.md); old documentation is retained under [`docs/legacy/`](docs/legacy/README.md).

## Focused studies and validation

Proposal-specific post-analysis is stored under `software/src/mrpc_analysis/specific/<proposal>/`. The proposal definition names its entry point; the analysis entry point launches it after shared analysis. `make proposal-run` sequences proposal execution and analysis, while the proposal runner itself never calls analysis. Historical standalone studies are isolated under `legacy/studies/`.

Scientific comparisons should be run as proposal campaigns so setup resolution, fixed-experiment planning, simulation, storage and proposal-specific analysis all use the production path. For example:

```bash
make proposal-plan PROPOSAL=lippmann_riegler
make proposal-run PROPOSAL=lippmann_riegler
make proposal-plan PROPOSAL=carboni_high_rate
make proposal-run PROPOSAL=carboni_high_rate
make proposal-plan PROPOSAL=abbrescia_alice
make proposal-run PROPOSAL=abbrescia_alice
```

These campaigns produce scientific results; they are intentionally separate from software tests. Historical direct-solver validation drivers and their regression wrapper are archived under `legacy/validation/` and `legacy/tests/`.

For code integrity:

```bash
make test-fast
make test
make architecture
```

`test-fast` runs the selected quick regression subset. `test` runs every pytest
test. The named literature-validation targets are separate from both. The set
of tests to present as article validation will be selected explicitly for the
article; no pytest test is treated as an article result by default.

Automated tests and the local regression-gate runner live under `software/tests/`.
The old registry inspector lives under `legacy/tools/` and is not part of proposal
execution.

## Results and reproducibility

Proposal runs are stored under:

```text
results/<proposal>/<run>/
```

Each completed fixed experiment (stored internally as a point) carries its resolved physical definition, numerical
policy/provenance and primitive outputs. The proposal directory groups all of
its runs; each full run or smoke run has its own subdirectory. Compatible
completed fixed experiments can therefore be reused during `--resume`, and analyses can
be added later without recomputing the simulation. Historical study payloads
from the former `legacy/PAST_ARTIFACTS/` directory are retained at the
`v0.1.0-preproduction` tag, not in current main. See the [archive retrieval
instructions](docs/audit/archive/historical_artifacts.md). New proposal
results and analysis outputs belong under `results/<proposal>/<run>/`.

## Historical code

Older reduced-order, pandas-oriented, publication-specific and presentation workflows are retained under `legacy/` for provenance and reproducibility. They are intentionally outside the normal user path. When an old scientific workflow becomes active research again, migrate it to the phase-space/result-store architecture instead of extending the legacy runner.

Their optional Make targets are kept in `legacy/Makefile` so the root `Makefile`
shows only the canonical workflow and its current checks. For example,
`make -f legacy/Makefile reference-1d-corners` runs the historical 1D reference.

The reduced-order 1D implementation and compatibility facades inside `software/src/mrpc_sim/` are likewise retained only where they support reference/regression behavior. New production work should extend `mrpc_sim.stage1_run.step_2_eqs_evolution.simulation`, the WORLD construction layer, proposal planning, persistence, or `mrpc_analysis`.

## Interpretation limits

The model is macroscopic. In particular:

- microscopic avalanche/transport fluctuations are not simulated event by event;
- the selected `q_dep(E,gap)` closure carries important phenomenology;
- spacer surface charge is not yet evolved as an independent surface-state PDE;
- electromechanics is currently one-way;
- 2D runs use an x-z WORLD with implicit out-of-plane depth; the 3D backend solves a finite x-y-z WORLD;
- the current 3D solver supports uniform irradiation and local, zero-spread charge deposition;
- ideal tangent/contact peak fields are mesh/contact-model sensitive.

Use profiles, percentiles, active-column fractions and finite-region metrics rather than over-interpreting raw pointwise contact maxima.

## Documentation

- [Prototype user manual](docs/manual/index.md) and [website maintenance](docs/website/README.md). The MkDocs site publishes only the curated manual.

- Start with [`docs/README.md`](docs/README.md), then follow the numbered
  [project book](docs/library/00_BOOK_GUIDE.md). It includes the current
  workflow, physical and numerical model, tutorial, evidence limits, research
  programme, bibliography, and file-by-file source register.
- The clean-start article source is [`docs/article/paper.tex`](docs/article/paper.tex);
  article-writing guidance is in the [article workspace index](docs/article/README.md), and unresolved scientific questions are in the [research register](docs/research/SCIENTIFIC_LIMITATIONS.md).
- Superseded documentation and article versions are preserved in
  [`docs/legacy/`](docs/legacy/README.md), with low-value circumstantial material
  identified under `docs/legacy/junk/`.

For implementation responsibilities and current scientific boundaries, use
the numbered [project book](docs/library/00_BOOK_GUIDE.md) and the root
architecture summary above.

# Scientific data and continuation

Installed wheels include the simulation configuration resources, but external
measurement and literature-reference CSV files are supplied separately. Set
`MRPC_DATA_ROOT` to an existing directory containing the repository-compatible
`measurements/` and `simulations/` subdirectories before running analysis that
uses external datasets. A checkout uses its `data/` directory by default.
Individual dataset loaders also accept an explicit `data_root` argument.

Proposal continuation is intentionally tied to the exact Git revision and
simulation-input digest that produced the stored run. To resume, check out
that producing revision and use its original configuration, stop policy and
point plan. A documentation-only commit changes the revision, so it is not
accepted as the same run even if its simulation-input digest is unchanged.
This conservative rule preserves the recorded producing provenance.

The manual Abbrescia and Carboni workflows run native 2D study proposals.
They do not establish direct-electrode literature validation or quantitative
Carboni agreement on their own.
