# Configuration bookkeeping

The repository has two complementary configuration surfaces with different
roles.

## Canonical campaign execution

New phase-space campaigns use:

- `default.json` (or another explicit base configuration) for resolved detector,
  material, source, and numerical defaults;
- `parameter_scans.json` for named physical scan coordinates and stopping policy;
- `mrpc_sim.scan_region` to resolve those definitions into canonical
  `WorldRPCSpec` points plus a separate numerical policy.

Use `make scan-list` and `make scan-plan SCAN=<id>` to inspect this path without
running physics.

## Registry / reusable metadata

`configs/registry/` provides reusable detector/material/environment bookkeeping:

- `materials.json`: reusable material codenames;
- `detectors.json`: geometry, electrodes, and material references;
- `cases.json`: named cases referencing detector codenames.

The registry is useful for structured metadata and registry-driven construction,
but it is not a second campaign execution engine and should not be described as
replacing the canonical phase-space launcher.

Standalone study/validation JSON files in this directory remain supported when a
focused script has a deliberately specialized configuration.

See `docs/configuration/CASE_DETECTOR_MATERIAL_REGISTRIES.md` for the registry
schema.

Quick registry inspection:

```bash
python scripts/registry.py list detectors
python scripts/registry.py list cases
python scripts/registry.py expand-case riegler_exact_vs_expanded_validation
```
