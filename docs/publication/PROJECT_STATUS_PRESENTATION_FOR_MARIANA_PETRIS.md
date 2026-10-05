# MRPC high-rate field simulation

### Current project status for Mariana Petris — IFIN

**From spacer electrostatics to a heterogeneous high-rate MRPC simulator**

> **Main question:** How does the local electric field evolve, and what state does it approach, in an MRPC with staggered spacers under irradiation?

---

# 1 — The project started from the spacer problem

The first model contained **no avalanche physics**.

Its purpose was simple: calculate the local field distortion created by staggered disk spacers in a multigap RPC, without forcing the detector into a one-dimensional approximation.

The solver was therefore built from the beginning as a spatially heterogeneous EQS model with floating internal glass plates.

![Spacer geometry evolution](status_figures/spacer_geometry_evolution.svg)

**First result:** spacer geometry changes the local field over a finite lateral region, so the full local field matters, not only the average voltage drop.

---

# 2 — Geometry became a design variable

The same solver was extended from broad disk spacers to circular fishing-line spacers.

| Disk spacer | Fishing line |
|---|---|
| broad perturbed region | narrow perturbation footprint |
| broad gap obstruction | small lateral obstruction |
| smoother local structure | stronger local concentration near contact |

The precise fishing-line contact peak is mesh/contact-model sensitive, but the difference in spatial topology is robust.

![Spacer geometry evolution](status_figures/spacer_geometry_evolution.svg)

---

# 3 — Irradiation was added without changing the EQS physics

Avalanche charge is introduced as a real current deposited on gas-facing material surfaces.

The slow solver receives only the deposited current. Passive conduction through glass, gas and spacers remains a separate part of the EQS problem.

This led naturally to two physical time regimes:

- **fast:** primary ionization, avalanche, space charge, electron/ion transport, surface collection;
- **slow:** dielectric storage, conductive relaxation and local field evolution.

![Two-timescale architecture](status_figures/two_timescale_architecture.svg)

This separation allows the microscopic model to become as sophisticated as necessary without rewriting the EQS solver.

---

# 4 — The general microscopic interface is K, and mechanics comes after EQS

A local `q(E)` closure is sufficient in a planar homogeneous region.

Near a spacer, the real question is: **where do electrons and ions produced by a particle entering here actually terminate?**

The deposition-response operator `K` is designed to store that source-to-surface response and convert an incident flux distribution into deposited current on glass and spacer surfaces.

After the EQS step, the same architecture can continue into mechanics:

`field -> mechanical loads -> glass/spacer displacement -> updated geometry -> new field and new deposition`

![K and mechanics coupling](status_figures/k_and_mechanics_coupling.svg)

**Long-term target:** electrical and mechanical stability of heterogeneous MRPC spacer configurations under irradiation.

---

# 5 — Canonical irradiation regimes

The project now uses a common set of rate anchors:

| Case | Rate | Meaning |
|---|---:|---|
| no-avalanche limit | 0 Hz/cm2 | passive geometry/EQS limit |
| cosmic reference | 0.013 Hz/cm2 | negligible-loading reference |
| Riegler-Lippmann point | 300 Hz/cm2 | classical validation region |
| CBM Inner ToF target | 50 kHz/cm2 | high-rate design-study point |
| extreme extrapolation | 1 MHz/cm2 | future-experiment stress test |

These same rates are now used in the planar HV/current operating scan, while the corresponding heterogeneous MRPC cases remain the next design-study layer.

---

# 6 — Example: move the validated source into a staggered MRPC

A first demonstration already uses the Lippmann-Riegler 0.3 mm field-dependent deposited-charge curve inside a three-gap staggered MRPC geometry.

At **300 Hz/cm2**:

- nominal field: 100 kV/cm;
- mean effective field: about **97.85 kV/cm**;
- active-column range: about **93.9 to 104.5 kV/cm**;
- mean deposited-charge closure: about **2.56 pC/event**.

![300 Hz/cm2 effective field map](status_figures/mrpc_staggered_effective_field_map_300.svg)

The important point is not only the approximately 2 percent mean loss. The spacers generate a clear local structure around that mean.

![300 Hz/cm2 gap profiles](status_figures/mrpc_staggered_gap_profiles_300.svg)

This is an illustrative Riegler-like MRPC, not yet a calibrated prediction for one specific DFH chamber.

---

# 7 — The microscopic input comes from Lippmann and Riegler

The current field-dependent source is based on their simulated average avalanche/signal charge versus electric field for timing RPC gaps.

For the present validation and demonstration, the 0.3 mm curve is used with the pressure/reduced-field mapping documented in the repository.

![Lippmann Riegler q(E) reference](reference_data/lippmann_riegler_fig11a_reconstructed.svg)

This is deliberately a simplified microscopic closure. In the future, the same slot can be replaced by the nonlocal species-resolved `K` response.

---

# 8 — The model also predicts the current demanded from the HV supply

The top and bottom HV currents are **not new source terms**. They are the reaction currents required to keep the prescribed electrode voltages fixed.

For a compact two-terminal observable we use:

`I_mean = (|I+| + |I-|) / 2`

The figure below scans both irradiation rate and applied gap voltage. The 1.8–3.3 kV range was chosen so all canonical curves remain inside the available Lippmann-Riegler `q(E)` field domain.

![Steady HV current versus voltage and rate](reference_data/lippmann_riegler_Imean_vs_HV_by_rate.svg)

At 3.0 kV for the 3 x 3 cm2 reference RPC:

- 300 Hz/cm2 -> **4.70 nA**;
- 50 kHz/cm2 -> **20.84 nA**;
- 1 MHz/cm2 -> **26.43 nA**.

The high-rate current grows much more slowly than the incident flux because the local field drops and the mean avalanche charge collapses.

---

# 9 — Validation: recover the classical planar limit

Before trusting the solver in spacer regions, it was collapsed back to the planar single-gap problem treated by Lippmann, Riegler and Kalweit.

For constant average avalanche charge of 3 pC, our EQS result reproduces their exact DC reference line to numerical precision.

For their field-dependent charge model, after the documented pressure mapping, the RMS difference between our predicted field reduction and their digitized Monte Carlo values is approximately **0.326 percentage points**.

![Lippmann Riegler Fig 3b validation](reference_data/lippmann_riegler_fig3b_validation.svg)

## Final message

**The Lippmann-Riegler planar RPC is a validation limit of the present framework, not the limit of what the framework can calculate.**

The same continuous EQS solver that reproduces the planar result continues directly into multigap stacks, staggered spacers, fishing lines, finite conductivity and, in the planned coupled model, mechanically deformed detector geometry.
