# Example 01: Irradiation and recovery of a planar RPC

This introductory example demonstrates the macroscopic transient gas-field response to a finite irradiation pulse at constant applied high voltage (HV). It is a runnable 2D central cut through a planar, spacer-free, single-gap detector, using the ordinary EQS solver and field-dependent Lippmann–Riegler charge closure.

!!! note "Scope"
    This is an illustrative numerical experiment, not an experimental validation, finite-feed simulation or active 3D calculation. The prescribed voltage remains constant. The initial state is capacitive, not a relaxed DC equilibrium.

| Input | Value |
| --- | --- |
| Detector lateral width | 30 mm |
| Gas gap / glass thickness | 0.3 / 3 mm |
| Resistive plate resistivity | 10¹² Ω cm |
| Other plate (effectively conducting) | 10⁻⁶ Ω cm |
| Applied electrode voltage | 3 kV |
| Incident flux before 20 s | 0 Hz/cm² |
| Incident flux from 20 to 120 s | 600 Hz/cm² |
| Incident flux after 120 s | 0 Hz/cm² |
| Physical stop | 200 s |
| Simulation mesh | 29 × 28 nodes (812 nodes) |

## 1. Explore the reference without running a simulation

From the repository root with the environment activated (see [installation](getting-started.md)), the distributed result is in:

`results/example_01_rpc_irradiation/reference/`

It contains the complete 200 s run, the potential history (514 stored states), ten snapshots and the numerical diagnostics. Its manifests record the producing revision, resolved physical inputs and payload hashes.

### GUI

Start the GUI:

```bash
python software/gui/mrpc_gui.py
```

Open **ANALYZE**, select Example 01 and the run `reference`. Inspect the saved timeline and potential/field quantities. To generate common analysis products, use the analysis action for this run. This does not execute the solver or change the primitive data.

### CLI

```bash
make analyze PROPOSAL=example_01_rpc_irradiation RUN=reference
```

Alternatively, analyse an external copy of the complete reference directory with:

```bash
python software/orchestration/analyze_proposal.py /path/to/reference
```

Analysis generates derived products under the run's `analysis/` directory. The raw manifests and primitive arrays remain unchanged. The simulation-input digest must be compatible; never modify provenance or use an override merely to open the reference.

## 2. Inspect geometry and mesh

```bash
make proposal-plan PROPOSAL=example_01_rpc_irradiation DIMENSION=2D
python software/orchestration/plot_proposal_geometry_mesh.py --proposal example_01_rpc_irradiation
```

The plan resolves one fixed experiment, with a 200 s physical stop. Neither command evolves the detector. The geometry/mesh plot and index are written under `results/example_01_rpc_irradiation/geometry_mesh/`.

In the GUI, select Example 01 and its only abstract experiment on **PROPOSAL**, inspect the physical/computational inputs and choose the geometry preview. The auxiliary 3D view shows the 2D section in context; the actual simulated mesh is 2D.

## 3. Reproduce the full run

Use a distinct run ID, such as:

```bash
make proposal-run PROPOSAL=example_01_rpc_irradiation DIMENSION=2D RUN=reproduction_01
```

Confirm the plan. The Make workflow runs analysis after completion. For the direct CLI workflow:

```bash
python software/orchestration/run_proposal.py --proposal example_01_rpc_irradiation --dimension 2D --run-id reproduction_02
python software/orchestration/analyze_proposal.py results/example_01_rpc_irradiation/reproduction_02
```

In **SIMULATE**, select Example 01, set a new run ID, leave the step limit empty, resolve the plan and confirm execution. After completion select the new result under **ANALYZE**. Do not overwrite or resume the distributed reference. To explore other physical parameters, create a separately named proposal rather than editing the teaching inputs.

## 4. Interpret the numerical response

The gas-gap voltage is the magnitude of the potential difference between the two gas-facing interfaces at the central position, x = 15 mm, z = 3.0 and 3.3 mm. It is not a spatial average or the applied electrode voltage.

![Central gas-gap voltage at the ten recorded snapshot times](figures/example-01-gas-voltage.svg)

| Time (s) | Central gas-gap voltage (V) | Physical stage |
| ---: | ---: | --- |
| 0 | 857.14 | Initial capacitive state |
| 19 | 2999.95 | Charging before irradiation |
| 20 | 2999.97 | Flux switched on |
| 21 | 2828.31 | Irradiation transient |
| 30 | 2770.00 | Irradiation |
| 119 | 2769.99 | Irradiation |
| 120 | 2769.99 | Flux switched off |
| 121 | 2876.71 | Recovery |
| 140 | 2999.99 | Recovery |
| 200 | 3000.00 | End of run |

The central gas voltage drops by approximately 230 V (7.7% of 3 kV) during irradiation and recovers after flux removal. The finite-time response is not a formal equilibrium stopping criterion. The closure's accepted-state field samples are within the tabulated range; this does not certify every nonlinear trial field. The recorded outputs include potential history, not time-resolved deposited or terminal current histories. Do not infer a measured current from the deposited-charge closure alone.

## 5. Reproduction and regression evidence

The original CLI run and independent GUI reproduction completed in approximately 14 s each on the verification machine (Python 3.10.12, NumPy 2.2.6, SciPy 1.14.1). All compared physical arrays were exactly equal, including the 514-state potential history, ten snapshots, mesh coordinates, final state and selected time-step diagnostics; the four primitive NPZ files also had identical hashes.

The automated tests cover proposal planning, geometry, GUI confirmation and ordinary analysis of a relocated reference with unchanged primitive hashes. Exact equality is an observed same-environment reproduction result, not a general cross-platform tolerance or an estimate of discretization error. No measurement validation is claimed. See [scientific scope](scope.md).
