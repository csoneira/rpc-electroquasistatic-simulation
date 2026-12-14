# Running simulations

## Execute a proposal

After inspecting its plan, use a unique run name. The following direct-electrode 2D reference proposal is a complete configured study, not a short smoke test; it can require substantial computation.

```bash
make proposal-run PROPOSAL=abbrescia_alice_direct_electrode RUN=reference_2d DIMENSION=2D
```

The runner asks for confirmation. The Make workflow executes the simulation and persistence before analysis. Use `SKIP_ANALYSIS=1` to defer analysis.

## Execution controls

| Make variable | Purpose |
| --- | --- |
| `PROPOSAL` | Select the study |
| `RUN` | Select an explicit output run name |
| `DIMENSION` | Select 2D, 3D or all available dimensions |
| `ABSTRACT_EXPERIMENTS` | Select abstract experiments by identifier |
| `STOP_AFTER_STEPS` | Limit accepted solver supersteps (including 0 for initialized state) |
| `STOP_AFTER_WALL_SECONDS` | Override the wall-clock budget |
| `SKIP_ANALYSIS=1` | Defer analysis |
| `COMMON_ONLY=1` | Skip proposal-specific analysis hooks |

The default dimension is 2D. Selected 3D runs use a wall-clock budget and skip automatic analysis by default. Check the proposal and resolved plan for the applicable stopping conditions.

## Resume a compatible run

For a compatible partial wall-clock run, reuse its original proposal, run name, dimension and experiment selection, and the original physical stop policy and execution configuration. The producing Git revision and simulation-input digest must match.

For example, the passive middle-mesh 3D reference is selected using:

```bash
make proposal-run PROPOSAL=microgap_potential_mesh_benchmark_3d DIMENSION=3D ABSTRACT_EXPERIMENTS=middle_3d RUN=passive_3d_reference
```

If that run is incomplete, use the same selection and run name:

```bash
make proposal-resume PROPOSAL=microgap_potential_mesh_benchmark_3d DIMENSION=3D ABSTRACT_EXPERIMENTS=middle_3d RUN=passive_3d_reference
```

A documentation-only commit changes the Git revision and therefore does not automatically qualify as the same producing revision. Final-state-seeded continuation is not supported. Do not bypass identity or integrity checks. Resume is not a general method for extending an arbitrary completed study to a new physical stop condition.

Use a distinct run directory for a fresh execution when previous results must be preserved.
