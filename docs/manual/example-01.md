# Example 01: Irradiation and recovery of a planar RPC

!!! warning "Development candidate"
    The tutorial inputs are available on the development branch. The distributed reference result, runtime and physical checks are pending RPC-102 acceptance. Do not interpret this draft as a completed or validated example.

## Scientific purpose

Observe the time-dependent gas field and resistive electrode charging following a finite irradiation pulse at constant prescribed HV. This introductory case uses a 2D central cut through a planar, spacer-free, single-gap detector. It uses the ordinary EQS solver and field-dependent Lippmann–Riegler charge closure. No finite-feed model, active 3D solve, equilibrium claim or experimental validation is implied.

| Parameter | Value |
| --- | --- |
| Detector lateral width | 30 mm |
| Gas gap / glass thickness | 0.3 / 3 mm |
| Nominal glass resistivity | 10¹² Ω cm |
| Applied electrode voltage | 3 kV |
| Flux, 0–20 s | 0 Hz/cm² |
| Flux, 20–120 s | 600 Hz/cm² |
| Flux, 120–200 s | 0 Hz/cm² |
| Physical stop | 200 s |

The initial state is capacitive with HV already applied; it is not prescribed to be a relaxed DC state. Source current transfers charge at gas-facing interfaces. Flux removal does not remove HV. Expect relaxation and a rate-dependent gas-field response; examine the stored values rather than assuming stabilization or a particular measured magnitude.

## 1. Inspect geometry and mesh (no simulation)

From the repository root with the environment activated (see [installation](getting-started.md)):

```bash
make proposal-plan PROPOSAL=example_01_rpc_irradiation DIMENSION=2D
python software/orchestration/plot_proposal_geometry_mesh.py --proposal example_01_rpc_irradiation
```

Open the generated geometry/mesh PNG and index in `results/example_01_rpc_irradiation/geometry_mesh/`.

For GUI inspection, run `python software/gui/mrpc_gui.py` (Tkinter required), select Example 01 and its only abstract experiment, inspect the physical and computational tabs, and select **Preview in GUI**. Do not save changes to the teaching proposal; create a separately named study to explore modifications.

## 2. Explore stored results (no simulation)

After the accepted reference is distributed, select Example 01 and run `reference` under **ANALYZE** in the GUI. Inspect the stored timeline, potential and available field quantities. The equivalent CLI is:

```bash
make analyze PROPOSAL=example_01_rpc_irradiation RUN=reference
```

This produces derived products under the run's analysis directory, not new physics. The stored manifests and primitive arrays must remain unchanged. The reference must match the simulation-input digest; never override provenance merely to open it. This step is not yet available in the candidate checkout.

## 3. Reproduce the full run

```bash
make proposal-run PROPOSAL=example_01_rpc_irradiation DIMENSION=2D RUN=reproduction_01
```

Confirm the plan. Use a new run name each time; never use `reference` for execution or resume. Leave the accepted-step limit unset so the physical stop is reached. The CLI runs analysis after completion. For GUI execution, use **SIMULATE**, select Example 01, set a distinct result ID, leave the step limit empty, resolve the plan and confirm simulation. Select the new result under **ANALYZE** to generate products and compare with the reference.

## 4. Interpret the results

Inspect the gas-field response before irradiation, during the pulse and after flux removal. Compare like observables at the same physical time. Distinguish the prescribed voltage from the voltage across the gas gap; quantify recovery without asserting equilibrium. Review actual applied events, completion status, closure-domain warnings and the stored numerical diagnostics. Reference quantitative values and reproduction tolerances will be added only after the actual run is accepted.
