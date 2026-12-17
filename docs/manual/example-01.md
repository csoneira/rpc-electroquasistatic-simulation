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

## Before choosing a workflow

Install the software as described in [Getting started](getting-started.md). Use a repository checkout and the activated Python environment. The GUI additionally requires Tkinter. The distributed reference is located at `results/example_01_rpc_irradiation/reference/` and contains the full 200 s result, 514 recorded potential states, ten snapshots and numerical diagnostics. Its manifests record the producing revision, resolved inputs and payload hashes.

Choose either workflow below. Both use the same configuration, solver and persisted-result format. Neither requires completing the other. The reference is protected against execution and resume; use an unused run ID for a new simulation. To change the physics, create a separately named proposal rather than editing the distributed example.

## 1. GUI workflow

Launch the graphical application once from the repository root:

```bash
python software/gui/mrpc_gui.py
```

All subsequent operations in this section are performed in the graphical interface; no CLI simulation or analysis commands are needed.

### 1.1. Open and analyze the distributed reference (no simulation)

1. Select **ANALYZE**.
2. In **Proposal**, select **Example 01 — Irradiation and recovery of a planar RPC**.
3. In **Results run**, select `reference`. If necessary, use **Refresh results** or **Browse…** to select the complete reference directory.
4. Choose the only **Fixed experiment**. In the **Common result viewer**, select a quantity, choose the timeline source (for example **Saved snapshots**), and inspect the saved time points.
5. Select **Run full analysis** to generate derived products. This reads the existing result and does not execute the solver.

### 1.2. Inspect physical inputs, geometry and mesh (no simulation)

1. Select **PROPOSAL / SETUP** and choose Example 01 and **Planar single-gap RPC (2D central cut)**.
2. Under **SETUP**, inspect **PHYSICAL SETUP** (geometry, materials, charge closure, irradiation, HV and flux program) and **COMPUTATIONAL SETUP** (mesh, numerical controls, stopping and outputs).
3. Open **REALIZATION / VISUALIZATION** and select **Generate realization**. The GUI constructs the geometry and mesh without advancing the simulation.
4. Inspect the 3D context and the 2D cut. The actual simulated mesh is two-dimensional, with 29 × 28 nodes. Do not save modifications to the distributed teaching proposal.

### 1.3. Reproduce the complete simulation

1. Select **SIMULATE** and choose Example 01.
2. In **Result directory ID (optional)**, enter a new name, such as `reproduction_gui_01`. Leave the stop-after-steps control empty.
3. Select **Resolve fixed experiments**. Verify that the plan contains one fixed 2D experiment and a 200 s physical stop.
4. Select **Simulate proposal**, review the confirmation dialog, and confirm. Inspect progress and the Activity output until execution completes.
5. Select **Open results in ANALYZE**, or open **ANALYZE** directly, and choose the new result. Inspect the timeline and select **Run full analysis**.
6. Compare the new result with `reference` at matched physical times using the quantities described in Section 3.

## 2. CLI workflow

Run all commands below from the repository root with the Python environment activated. No graphical application is required.

### 2.1. Analyze the distributed reference (no simulation)

```bash
make analyze PROPOSAL=example_01_rpc_irradiation RUN=reference
```

For an external copy of the complete reference directory, the equivalent direct analyzer command is:

```bash
python software/orchestration/analyze_proposal.py /path/to/reference
```

### 2.2. Inspect the plan, geometry and mesh (no simulation)

```bash
make proposal-plan PROPOSAL=example_01_rpc_irradiation DIMENSION=2D
python software/orchestration/plot_proposal_geometry_mesh.py --proposal example_01_rpc_irradiation
```

The plan resolves one fixed 2D experiment with a 200 s physical stop. The geometry/mesh plot and index are written under `results/example_01_rpc_irradiation/geometry_mesh/`. Inspect the saved plot and the 29 × 28 mesh; neither command evolves detector physics.

### 2.3. Reproduce the complete simulation

Choose an unused run name and execute the Make workflow:

```bash
make proposal-run PROPOSAL=example_01_rpc_irradiation DIMENSION=2D RUN=reproduction_cli_01
```

Confirm the plan. The Make workflow runs analysis after completion. Alternatively, use the direct runner and analyzer (a different run name avoids overwriting the first run):

```bash
python software/orchestration/run_proposal.py --proposal example_01_rpc_irradiation --dimension 2D --run-id reproduction_cli_02
python software/orchestration/analyze_proposal.py results/example_01_rpc_irradiation/reproduction_cli_02
```

Do not impose a step limit; let the 200 s physical stop be reached. Inspect the generated outputs and compare with `reference` using Section 3.

## 3. Interpret and compare the results

Both workflows write derived products under the chosen run's `analysis/` directory, leaving primitive arrays and manifests unchanged. The simulation-input digest must be compatible; never modify provenance or use an override merely to open the reference.

### 3.1. Applied conditions and calculated field

The nominal gas field is the prescribed electrode voltage divided by the gas thickness: E_nom = |V_HV|/g = 100 kV/cm for 3 kV and g = 0.3 mm. This is a nominal reference, not the calculated field during the transient. At x = 15 mm, the magnitude of the potential difference between the two gas-facing interfaces (z = 3.0 and 3.3 mm) gives the central gas-gap voltage. Dividing by the gap thickness gives the magnitude of the gap-averaged normal field along that central line, not a local peak or a spatial average over the detector.

![Applied high voltage, irradiation flux and central gap-averaged field on a common time axis](figures/example-01-gas-voltage.svg)

**Figure.** Top: prescribed electrode HV (kV). Middle: incident flux (Hz/cm²), reconstructed as a step function from the recorded initial state and applied events at 20 and 120 s. Bottom: calculated central gap-averaged field (kV/cm) evaluated at all 514 stored potential-history states; each state has a small marker and the ten saved snapshots are highlighted with larger markers. Closely spaced adaptive-time samples can overlap at this display scale. The dashed line is the constant nominal field. The aligned time axes and shaded irradiation interval identify the imposed conditions and response. The field curve connects actual stored states in chronological order, without interpolation to additional samples or a new simulation. Lines between stored states are guides to the eye; the table below retains the ten selected snapshots.

| Time (s) | Central gas-gap voltage (V) | Central gap-averaged field (kV/cm) | Physical stage |
| ---: | ---: | ---: | --- |
| 0 | 857.14 | 28.57 | Initial capacitive state |
| 19 | 2999.95 | 100.00 | Charging before irradiation |
| 20 | 2999.97 | 100.00 | Flux switched on |
| 21 | 2828.31 | 94.28 | Irradiation transient |
| 30 | 2770.00 | 92.33 | Irradiation |
| 119 | 2769.99 | 92.33 | Irradiation |
| 120 | 2769.99 | 92.33 | Flux switched off |
| 121 | 2876.71 | 95.89 | Recovery |
| 140 | 2999.99 | 100.00 | Recovery |
| 200 | 3000.00 | 100.00 | End of run |

### 3.2. Physical interpretation

The applied HV remains constant at 3 kV throughout, so the nominal field does not change. The calculated field initially rises as the resistive electrode charges. During irradiation, the central gas voltage decreases by approximately 230 V, corresponding to a field reduction from 100 to approximately 92.33 kV/cm (7.7%). After flux removal, the field recovers toward the nominal value while HV remains applied. This separates the influence of electrode charging and irradiation from a change in supply voltage.

The finite-time response is not a formal equilibrium stopping criterion. The closure's accepted-state field samples are within the tabulated range; this does not certify every nonlinear trial field. The recorded outputs include potential history, not time-resolved deposited or terminal current histories. Do not infer a measured current from the deposited-charge closure alone.

## 4. Reproduction and regression evidence

The original CLI run and independent GUI reproduction completed in approximately 14 s each on the verification machine (Python 3.10.12, NumPy 2.2.6, SciPy 1.14.1). All compared physical arrays were exactly equal, including the 514-state potential history, ten snapshots, mesh coordinates, final state and selected time-step diagnostics; the four primitive NPZ files also had identical hashes.

The distributed reference was regenerated with scientific revision `b793cf902ee1912b6d97802aad8a3cd83a859eca` following the numerical reliability corrections. The 514 history times, accepted time steps, ten snapshot times, mesh and material arrays are identical to the historical reference. The maximum nodal potential difference over the complete history is below 1 nV. The historical figure is retained because its central field curve differs from the regenerated curve by approximately 5.002e-13 kV/cm; all tabulated values agree at the displayed precision. The genuine regenerated store passed the unchanged strict relocated-reference regression, including payload integrity, accepted-state closure support and read-only analysis. This comparison establishes numerical equivalence at the stated precision, not bitwise identity of the regenerated potentials.

For the proposed 0.4.0 package, the reference was genuinely regenerated at versioned producing revision `07e4e9077ed8804b90c6e8bf7e16039c65da8120`, with simulation-input digest `e581e43b6fa3a5d68cc15f93b914a0bff2f506f4ce623f4c23f20cfd804e8620`. All 514 history times and ten snapshot times are unchanged; the approved numerical equivalence bounds and all displayed table entries passed. The maximum central field difference from the preceding reference is 0 kV/cm. The unchanged strict relocated read-only regression passed. The historical figure is retained on the basis of these quantified comparisons. No new experimental validation is implied.

For the proposed 0.5.0 package, the reference was genuinely regenerated at versioned producing revision `e110d13dd5cb80e5c2ac69d73ce4bd1333992079`, with simulation-input digest `6ca925c1df807e7a3758d6186887079d731f81790687edd7c01265bed2839bcd`. All 514 history times and ten snapshot times are unchanged; the approved numerical equivalence bounds and all displayed table entries passed. The maximum central field difference from the preceding reference is 4.24431e-13 kV/cm. The unchanged strict relocated read-only regression passed. The historical figure is retained on the basis of these quantified comparisons. No new experimental validation is implied.

The automated tests cover proposal planning, geometry, GUI confirmation and ordinary analysis of a relocated reference with unchanged primitive hashes. Exact equality is an observed same-environment reproduction result, not a general cross-platform tolerance or an estimate of discretization error. No measurement validation is claimed. See [scientific scope](scope.md).
