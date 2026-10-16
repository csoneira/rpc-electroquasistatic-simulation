# Configuration surface

The canonical execution model has one phase-space configuration surface.

## Canonical campaign execution

New campaigns use:

- `default.json` (or another explicit base configuration) for resolved detector, material, source and numerical defaults;
- `parameter_scans.json` for named physical phase-space selections, scan axes and stopping policy;
- `mrpc_sim.scan_region` to expand those definitions into concrete `SimulationPoint` / `WorldRPCSpec` objects plus numerical policy.

The intended lifecycle is:

```text
base configuration + phase-space selection
        -> resolved physical points
        -> WORLD / geometry construction per point
        -> canonical simulation
        -> persisted point results
        -> downstream analyses
```

Use:

```bash
make scan-list
make scan-plan SCAN=<id>
make scan SCAN=<id>
make analyze SCAN=<id>
```

If a new scientific question can be represented by adding or varying a physical coordinate, prefer extending the phase-space catalog over creating another runner.

## Registry / reusable metadata

`configs/registry/` provides reusable detector, material, source and environment bookkeeping:

- `materials.json` — reusable constitutive presets;
- `detectors.json` — detector geometry/electrode/material references;
- `cases.json` — named metadata cases referencing detector codenames;
- family fragments `*.materials.json`, `*.detectors.json`, `*.cases.json` — validation or study-specific metadata families.

The registry is useful for structured construction/provenance but is **not a second campaign execution engine**. The phase-space launcher remains the canonical execution path.

Quick registry inspection is a maintenance operation under `tools/`:

```bash
python tools/registry.py list materials
python tools/registry.py list detectors
python tools/registry.py list cases
python tools/registry.py expand-case riegler_exact_vs_expanded_validation
```

See `docs/configuration/CASE_DETECTOR_MATERIAL_REGISTRIES.md` for the registry schema.

## Study- and validation-specific configuration files

Several standalone JSON files are retained because focused studies and literature validations require source-specific assumptions, detector reconstructions or historical provenance. They are inputs to those studies; their presence does not imply multiple competing simulation architectures.

For a clean shared skeleton, the essential configuration concept is simply: **one base physical configuration plus one explicit phase-space selection that resolves to self-describing points**.
