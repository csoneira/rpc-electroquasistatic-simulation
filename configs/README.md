# Configuration bookkeeping

There are now two configuration layers.

1. The existing standalone JSON files in this directory remain supported for backward compatibility and for current solver scripts.
2. `configs/registry/` is the canonical bookkeeping layer for new work:
   - `materials.json`: reusable material codenames;
   - `detectors.json`: geometry + electrodes + material references;
   - `cases.json`: phase-space studies referencing detector codenames.

See `docs/configuration/CASE_DETECTOR_MATERIAL_REGISTRIES.md`.

Quick inspection:

```bash
python scripts/registry.py list detectors
python scripts/registry.py list cases
python scripts/registry.py expand-case riegler_exact_vs_expanded_validation
```
