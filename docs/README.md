# Documentation map

This directory contains both current model documentation and historical/research notes. The categories below indicate which documents should guide new development.

## Authoritative architecture and model

Start here when changing production simulation code:

- `SIMULATION_ANALYSIS_ARCHITECTURE.md` — canonical phase-space execution, recording, persistence, and analysis boundaries.
- `PHASE_SPACE.md` — physical scan coordinates and supplied phase-space selections.
- `MODEL.md` — detector and electrical model.
- `TRANSIENT_2D.md` — current temporal 2D EQS implementation.
- `RATE_LOADING_CLOSURE.md` — deposited-charge closure and rate-loading convention.
- `K_GAUSSIAN_SPECIES_SPREAD.md` — physical Step-1 deposition/receiver treatment.
- `SCIENTIFIC_DATA_BOUNDARIES.md` — separation between production physics inputs and external validation evidence.
- `IRRADIATION_PROFILES.md` — irradiation-profile definitions and extension points.

The repository root `README.md` is the public workflow: phase-space selection -> resolved point/WORLD -> simulation -> persisted result -> analysis. `AGENTS.md` summarizes the same architecture for AI-assisted development. If an older note conflicts with the documents above, the canonical architecture/model documents take precedence.

## Numerical and specialized model notes

These describe supported but more specialized parts of the codebase:

- `ELECTROSTATICS_2D.md` — static/local 2D electrostatics.
- `ELECTROMECHANICAL_POSTPROCESS.md` — one-way electromechanical post-processing.
- `DISCUSSION_MODEL_DIMENSIONALITY.md` — interpretation of the 2D approximation and dimensionality limits.
- `FINAL_2D_WORKFLOW.md` — retained workflow/reference notes; use the root README/Make targets for current commands.

## Completed focused studies

Recent design-study documentation includes:

- `CLOSED_RPC_HV_BOUNDARY_STUDY.md`
- `TRAPEZOID_EXTERNAL_HV_FEED_STUDY.md`
- `SMALL_DISK_ASSEMBLY_STAGGER_STUDY.md`
- `STUDIES_AND_TESTS_SUMMARY.md` — compact completed-study history.

Numerical outputs for selected focused studies are committed under `artifacts/<study>/`. Generated validation and phase-space campaign outputs are normally local and ignored unless deliberately promoted to reference evidence.

## Proposed near-term work

- [ ] Add a time-dependent HV source schedule to the canonical transient path.
  It must switch the external source to zero at a specified `t0` after
  equilibration, preserve the detector's internal state, and record the
  post-switch voltage history. See `HV_SHUTDOWN_RELAXATION_PROPOSAL.md`.
- [ ] Use the calculated relaxation spectrum to identify the temporal/frequency
  range that controls detector recovery, then compare it with measured
  frequency-dependent electrode `epsilon` and `sigma` data. Use that comparison
  to decide whether a dispersive material response is warranted; see the
  proposal and the archived [DRD1 material-response discussion](conversation_archive/2026-11-02_DRD1_MATERIAL_RESPONSE_AND_EQS.md).
- [ ] Add anisotropic material tensors and directional conductive/capacitive
  matrix assembly for the electrode material, retaining the scalar isotropic
  model as the equal-components limit. See
  `ANISOTROPIC_ELECTRODE_MATERIAL_PROPOSAL.md`.
- `HV_SHUTDOWN_RELAXATION_PROPOSAL.md` — establish a uniformly irradiated
  equilibrium, switch the external geometric HV source off, and map the
  resulting voltage-relaxation modes and amplitudes over initial HV and flux.
  The proposal separates an HV trip from irradiation-stop and combined-shutdown
  controls, and distinguishes geometry/material time constants from
  operating-point-dependent transient amplitudes. This is a proposed study, not
  an implemented campaign.
- `ANISOTROPIC_ELECTRODE_MATERIAL_PROPOSAL.md` — assess electrodes with higher
  in-plane than through-thickness conductivity. The proposal specifies the
  tensor-capability audit, material/geometry controls, validation, and current
  and field observables. It treats charge spreading separately from charge
  evacuation. Breakdown and discharge physics are outside the scope of this
  work.

## Repository organization notes

- `REPOSITORY_STUDY_AUDIT_AND_CLEANUP_2026-10-16.md` records the study/configuration audit that motivated the public-surface cleanup.
- `REAL_DETECTOR_SIMULATION_TARGETS_2026-10-16.md` records the literature-driven detector targets for future phase-space studies.
- `scripts/` now exposes only the canonical execution/analysis entry points plus `studies/` and `validation/`.
- `tools/` contains maintenance and regression utilities.
- `legacy/` contains old reduced-order, publication, presentation and compatibility workflows retained for provenance.

## Exploratory ideas and rejected/provisional models

Documents with names such as `*_IDEA.md`, `*_DEVELOPMENT_NOTE.md`, and literature surveys record research directions, hypotheses, or previously investigated alternatives. They are useful scientific provenance but are **not automatically production physics**.

In particular, ion-collection-factor material documents a model that was investigated and rejected as a production closure because removing charge without an explicit physical outlet violates the intended charge-accounting convention. Do not re-enable such mechanisms merely because a historical note exists.

## Historical material

- `DEVELOPMENT_NOTES.md` records chronological implementation history.
- `conversation_archive/` contains project handoff/conversation provenance.
- `publication/` contains publication/presentation-specific material and reference figures.
- root-level `legacy/` contains historical executable workflows that were intentionally removed from the normal `scripts/` surface on 2026-10-16.
- Historical notes may mention superseded script locations, module names, or command lines. Git history is the code-level provenance archive; do not restore removed solver implementations solely to reproduce old names.

## Development rule

New production work should normally extend the current `mrpc_sim.simulation` / WORLD / phase-space / persistence interfaces and put derived metrics or plotting in `mrpc_analysis`. Avoid creating parallel solvers or study-specific execution frameworks. If a new question can be represented as another phase-space coordinate or named selection, prefer that over adding another runner.
