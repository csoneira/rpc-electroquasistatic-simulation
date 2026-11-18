# Codex / AI-agent working notes

Read `README.md`, `docs/documentation/SIMULATION_ANALYSIS_ARCHITECTURE.md`,
`docs/documentation/MODEL.md`, `docs/documentation/RATE_LOADING_CLOSURE.md`,
and `docs/documentation/TRANSIENT_2D.md` before modifying
physics or execution architecture.

## Branch discipline

Do not develop directly on `main` unless explicitly requested. Start substantial
work on a dedicated branch from the branch/ref that contains the user's current
work. Do not assume `main` is the correct base when an active study branch has
newer geometry, artifacts, or solver changes.

Before editing, record the current branch/head and keep unrelated generated
outputs out of commits. Never force-push over work you did not create.

## Canonical architecture

The authoritative execution path is:

```text
PhaseSpaceRegion
    -> SimulationPoint / WorldRPCSpec
    -> physical WORLD / geometry
    -> SlowRPCSimulation
       Step 1: deposition / I_dep
       Step 2: EQS solve
       Step 3: optional one-way diagnostics
    -> explicit StopPolicy
    -> PointResult
    -> result_store persistence
    -> mrpc_analysis
```

A geometry choice is part of resolving a physical phase-space point into a WORLD;
it is not a separate execution architecture. If a new research question can be
represented as another phase-space coordinate or named selection, extend the
phase-space configuration instead of creating another simulation runner.

Key modules:

- `software/src/mrpc_sim/step_2_eqs_evolution/simulation.py` — canonical simulation facade and point execution;
- `software/src/mrpc_sim/step_2_eqs_evolution/model2d_nodal.py` — nodal full-stack x-z EQS model;
- `software/src/mrpc_sim/step_2_eqs_evolution/eqs_solver.py` — nonlinear Step-2 solve;
- `software/src/mrpc_sim/campaign.py` / `scan_region.py` — independent point campaigns;
- `software/src/mrpc_sim/result_store.py` — raw primitive persistence;
- `software/src/mrpc_analysis/general/` — shared downstream analysis;
- `software/src/mrpc_analysis/specific/` — proposal-specific downstream analysis.

The normal workflow has two command-line entry points:

```text
software/orchestration/run_phase_space_region.py
software/orchestration/analyze_phase_space_region.py
```

The normal user-facing entry points are deliberately limited to:

- `software/orchestration/run_phase_space_region.py` — phase-space resolution, canonical campaign execution and persistence;
- `software/orchestration/analyze_phase_space_region.py` — common analysis of stored results, followed by proposal-specific analysis.

`make scan` sequences campaign execution/persistence and analysis, and analysis
starts only after a successful campaign. Do not add placeholder orchestration
stages for work already owned by `mrpc_sim.campaign`, `mrpc_sim.step_2_eqs_evolution.simulation`, or
`mrpc_sim.result_store`.

Proposal-specific literature comparisons and figures belong beside their analysis
under `software/src/mrpc_analysis/specific/<proposal>/`.
Automated tests and regression gates live under `software/tests/`; the archived
registry inspector is under `legacy/tools/`. Historical and
exploratory standalone studies belong in `legacy/studies/`; they are not part of
the active campaign path. `legacy/` also contains archived workflows and
outputs. Do not add unclassified top-level scripts; place workflow
code in `software/orchestration/`, proposal-specific comparisons beside their
analysis, and automated checks in `software/tests/`.

`runner2d_nodal_adaptive.py` is a **compatibility adapter only** for historical
scripts that expect the old pandas-oriented result ABI. It must not acquire new
physics, timestepping, Newton logic, geometry construction, or analysis policy.
New studies and validations must use `mrpc_sim.step_2_eqs_evolution.simulation` directly.

The reduced-order 1D reference implementation is explicitly namespaced as
`mesh1d.py -> model1d.py -> runner1d.py`. The generic `mesh.py`, `model.py`, and
`runner.py` modules are thin compatibility facades for old imports only. Neither
the explicit 1D path nor those facades are the production detector model. Shared
named operating-point metadata belongs in `mrpc_sim.operating_points`; new
production or study code must not import `mrpc_sim.runner` merely to obtain case
definitions, end times, or default snapshots.

Prepared-WORLD studies must construct the simulator through
`SlowRPCSimulation.from_world_setup(...)`. Do not add study-specific simulation
subclasses, constructor aliases, copied Newton loops, or copied timestep logic.

Do not describe the canonical solver as FEM. It is a nodal
finite-volume/distributed-network discretization on a nonuniform Cartesian
mesh.

## Simulation / analysis boundary

Production simulation code must not import plotting or analysis packages.
`mrpc_analysis` may consume simulation results; `mrpc_sim` must not depend on
`mrpc_analysis`, except for the explicitly isolated historical compatibility
adapter mentioned above.

Plotting code belongs in `mrpc_analysis` or scripts that consume stored results,
not in `mrpc_sim`.

Analysis never advances or reruns physics. Required outputs must be declared
before execution through the recording policy. If an analysis needs unavailable
history/snapshots, fail clearly rather than silently rerunning a point.

Validation scripts may derive independent analytic/reference calculations, but
must not rebuild unofficial copies of the production Newton/EQS loop. Production
solver comparisons go through the canonical simulation facade.

## Non-negotiable physical conventions

1. Preserve both aligned and staggered spacer configurations when that
   comparison is part of the scientific question.
2. Default reference geometry: 3 gas gaps, 0.25 mm gap, 0.35 mm glass, 80 mm
   lateral domain; staggered offsets `[0, -17.5, +17.5]` mm and centered aligned
   spacers.
3. The 2D mesh retains explicit material/interface node rows. A canonical run
   does not switch between local/global or 1D/2D physical models in time.
4. High-rate reference cases normally use 300 s. Cosmic references use the
   validated long-time endpoints (10,000 s Low-R; 50,000 s high-R) unless a
   separately validated stopping policy supersedes them.
5. Gas, spacer, and glass passive conductivities belong in the EQS conductance
   matrix. Keep passive leakage distinct from irradiation deposition.
6. The WORLD is fixed in the current electrical model. Mechanics is one-way
   diagnostic/post-processing unless an explicitly coupled model is introduced.
7. Raw pointwise field maxima at ideal tangent contacts are mesh/contact-model
   sensitive; prefer profiles, percentiles, and finite-contact observables.

## Rate-loading convention

The source chain remains explicit:

```text
incident flux Phi
    -> deposited charge per event q_dep(E_eff)
    -> j = Phi * q_dep
    -> physical receiver / interface deposition
    -> 2D EQS redistribution
    -> E_eff feedback into q_dep
```

`q_dep(E_eff)` is the detector-response closure. `j = Phi*q_dep` is bookkeeping,
not an independent empirical current law. Step 1 supplies deposition/current;
Step 2 owns the implicit field derivative/Newton coupling.

The canonical production closure is `lippmann_riegler_qEg_lut` where applicable.
Other registered closures are explicit alternatives or validation/toy models.
Do not silently change the selected closure, its normalization, rate, material
properties, spacer blocking/interception semantics, or environment metadata.

## Command-line workflow

Prefer the Makefile surface:

```bash
make scan-list
make scan-plan SCAN=<id>
make scan SCAN=<id>
make scan-resume SCAN=<id>
make analyze SCAN=<id>
```

The equivalent direct entry points are:

```bash
python software/orchestration/run_phase_space_region.py --scan <id>
python software/orchestration/analyze_phase_space_region.py results/<proposal>/<run>
```

For accepted validation anchors:

```bash
make validate-riegler
make validate-carboni
make validate-abbrescia
```

Use `make reference-1d-corners` or `make compatibility-2d-corners` only when a
historical/reference output path is specifically required.

## Development discipline

- One physical/numerical issue -> one explicit change -> one focused test.
- Do not weaken tolerances or tune physics merely to recover a historical result.
- Prefer deleting dead alternate implementations over keeping multiple solver
  paths "for provenance"; Git history is the provenance archive.
- Prefer small reusable construction helpers over study-specific simulation
  subclasses or copied Newton/timestep loops.
- New physics should extend Step 1, WORLD/material definitions, Step 3, or an
  explicit coupling contract rather than rewriting campaign infrastructure.
- Preserve raw results/provenance separately from analysis products.
- Expensive scientific GitHub Actions workflows are manual-only; run local
  validation first and dispatch remote workflows deliberately when needed.

When a refactor touches production execution, rerun the architecture boundary and
the Riegler, Carboni, and Abbrescia validation anchors before declaring the
refactor physics-preserving.
