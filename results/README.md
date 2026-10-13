# Results

This directory is reserved for **tracked reference evidence** and local generated
campaign/validation outputs.

- `reference/` contains curated historical/reference result sets that are part of
  the repository.
- `phase_space/` is the default location for canonical campaign stores generated
  by `run_phase_space_region.py`; it is ignored by Git unless a result is
  deliberately promoted to tracked evidence.
- `validation/` contains regenerated validation outputs; it is also ignored by
  default.

Focused design-study outputs that are intentionally committed for comparison live
under `artifacts/`, not here.

Do not infer scientific authority merely from a file being under `results/`.
Reference provenance and interpretation are documented alongside the relevant
files or validation notes.
