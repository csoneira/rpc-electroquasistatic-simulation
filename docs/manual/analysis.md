# Results and analysis

## Locate a run

A normal run is stored in:

```text
results/<proposal>/<run>/
  region_manifest.json
  points/
    <point-id>/
      manifest.json
      final_state.npz
      diagnostics.npz
```

Additional history, snapshot and checkpoint files depend on the recording and execution policy. The manifest describes the execution and primitive payloads. Treat these raw data as the record of the simulation, not as editable analysis input.

Execution timing is stored beside the run in the proposal's `metadata/execution_timing.csv`; select rows using the actual run name and point identifier.

## Rerun analysis

For a complete compatible run:

```bash
make analyze PROPOSAL=abbrescia_alice_direct_electrode RUN=reference_2d
```

This analyses persisted data without advancing the simulation. The default workflow produces common derived quantities and runs the configured proposal-specific analysis.

For a completed selected-point run that does not contain all the reference or comparison points required by a campaign hook, request common analysis only:

```bash
make analyze PROPOSAL=microgap_potential_mesh_benchmark_3d RUN=passive_3d_reference COMMON_ONLY=1
```

Do not interpret missing comparison points as zero differences. Common derived products depend on the raw data and analysis implementation; regenerate historical campaign products before treating them as current.

## External scientific data

A repository checkout uses its `data/` directory by default. Installed wheels include configuration resources, but external measurement and literature-reference CSVs are supplied separately. Set `MRPC_DATA_ROOT` to the appropriate directory containing `measurements/` and `simulations/` when required.

Do not change a run's stored provenance to make it compatible with a different implementation.
