# Documentation map

This directory contains both current model documentation and historical/research notes. The categories below indicate which documents should guide new development.

## Authoritative architecture and model

Start here when changing production simulation code:

- `SIMULATION_ANALYSIS_ARCHITECTURE.md` — canonical execution, recording, persistence, and analysis boundaries.
- `MODEL.md` — detector and electrical model.
- `TRANSIENT_2D.md` — current temporal 2D EQS implementation.
- `RATE_LOADING_CLOSURE.md` — deposited-charge closure and rate-loading convention.
- `K_GAUSSIAN_SPECIES_SPREAD.md` — physical Step-1 deposition/receiver treatment.
- `SCIENTIFIC_DATA_BOUNDARIES.md` — separation between production physics inputs and external validation evidence.
- `IRRADIATION_PROFILES.md` — irradiation-profile definitions and extension points.

`README.md` at the repository root and `AGENTS.md` summarize the current canonical workflow. If an older note conflicts with the documents above, the canonical architecture/model documents take precedence.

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

Numerical outputs for recent focused studies are normally committed under `artifacts/<study>/`. Generated validation and phase-space campaign outputs are normally local and ignored unless deliberately promoted to reference evidence.

## Exploratory ideas and rejected/provisional models

Documents with names such as `*_IDEA.md`, `*_DEVELOPMENT_NOTE.md`, and literature surveys record research directions, hypotheses, or previously investigated alternatives. They are useful scientific provenance but are **not automatically production physics**.

In particular, ion-collection-factor material documents a model that was investigated and rejected as a production closure because removing charge without an explicit physical outlet violates the intended charge-accounting convention. Do not re-enable such mechanisms merely because a historical note exists.

## Historical material

- `DEVELOPMENT_NOTES.md` records chronological implementation history.
- `conversation_archive/` contains project handoff/conversation provenance.
- `publication/` contains publication/presentation-specific material.
- Historical notes may mention superseded scripts, module names, or command lines. Git history is the code-level provenance archive; do not restore removed solver implementations solely to reproduce old module names.

## Development rule

New production work should normally extend the current `mrpc_sim.simulation` / WORLD / deposition / EQS interfaces and put derived metrics or plotting in `mrpc_analysis`. Avoid creating parallel solvers or study-specific execution frameworks.
