# MRPC high-rate field simulation

### Current project status for Mariana Petris — IFIN

**From spacer electrostatics to a multiscale, heterogeneous, high-rate MRPC simulator**

> **Main question:** How does the local electric field evolve, and what state does it approach, in an MRPC with staggered spacers under sustained irradiation?

---

# 1 — Where the project started

## A deliberately simple question

The first version contained **no avalanche physics**.

Its purpose was to calculate the local electric field in a multigap RPC containing **staggered disk spacers**, without reducing the chamber to a one-dimensional voltage-drop model.

The quantity of interest from the beginning was the full spatial field:

`E = E(x, z, t)`

The important design choice was also present from the beginning: **do not impose lateral symmetry on a detector whose geometry is not laterally symmetric.**

![Spacer geometry evolution](status_figures/spacer_geometry_evolution.svg)

---

# 2 — Geometry became part of the physics

## Disk spacer → fishing line

The same EQS engine was extended from broad disk spacers to **circular fishing-line spacers**, with line diameter equal to the gas-gap scale.

The comparison immediately showed that spacer shape is not a cosmetic detail:

| Disk spacer | Fishing line |
|---|---|
| broad perturbed region | much narrower perturbation footprint |
| broad geometric obstruction | small lateral obstruction |
| smoother local field topology | stronger local concentration near contact |

The sharp fishing-line contact peak is mesh/contact-model sensitive, but the spatial extent and topology of the perturbation are robust design observables.

![Spacer geometry evolution](status_figures/spacer_geometry_evolution.svg)

---

# 3 — Irradiation enters as deposited surface current

The next step was to let avalanche charge modify the field.

The key physical decision was to inject the real deposited charge where carriers reach material surfaces, rather than modifying an effective resistivity or inventing a separate surface-conduction rule.

The present local closure is simply:

`j_dep = Phi * q_dep(E)`

and the slow electrical problem is:

`C dV/dt + G V = I_dep`

Here:

- `I_dep` is the impressed current from microscopic carrier deposition;
- `G V` is passive conduction through the detector materials;
- `C dV/dt` is dielectric/displacement-current storage.

Those are distinct pieces of physics.

---

# 4 — The conceptual breakthrough: two physical time regimes

The detector naturally separates into:

- a **fast microscopic event**: primary ionization, avalanche growth, avalanche space charge, electron/ion transport and surface collection;
- a **slow EQS response**: dielectric storage, conductive relaxation and the evolving detector field.

The hierarchy is approximately:

`electron avalanche time < ion transport time << resistive/EQS evolution time`

This is what makes the microscopic calculation modular: the background field can be frozen during one microscopic event, the deposited charge can be collected, and the slow electrical state can then be advanced.

![Two-timescale architecture](status_figures/two_timescale_architecture.svg)

---

# 5 — The microscopic module can become as sophisticated as necessary

The slow EQS solver does **not** need to know how the avalanche was produced.

A microscopic module may contain, for example:

**Geant4 / TrackHeed → Magboltz → Garfield++ / PIC / fluid → electron and ion endpoints**

What the slow solver needs is the physical result:

> how much signed charge of each carrier species reached each glass or spacer surface.

This keeps the most difficult microscopic physics replaceable without rebuilding the macroscopic solver.

![Two-timescale architecture](status_figures/two_timescale_architecture.svg)

---

# 6 — Generalizing q(E): the deposition-response operator K

A scalar `q(E)` is enough in a homogeneous planar region because deposition is effectively local.

Near a spacer, the physically important question becomes:

> **A particle enters at this position. On which material surface, and at which lateral position, do its electrons and ions actually terminate?**

The operator `K` stores that source-to-destination response.

Conceptually:

`incident position + local field → K → deposited charge on glass/spacer surfaces`

The source current for the EQS solver is then obtained by contracting `K` with the incident flux distribution.

The current `q(E)` model is simply the local/diagonal limit of this more general interface.

**Current status:** the `K` formalism and normalization are defined; the full microscopic production database is the next implementation layer.

![K and mechanics coupling](status_figures/k_and_mechanics_coupling.svg)

---

# 7 — Why the slow engine remains EQS

Once charge is deposited, the subsequent field evolution follows continuously from:

- local permittivity;
- local conductivity;
- the real heterogeneous geometry;
- the imposed electrode voltages;
- the deposited interface current.

The numerical EQS treatment therefore does **not** require:

- an assumed surface-spreading law;
- one prescribed RC time constant;
- translational symmetry parallel to the electrodes;
- a new analytic Green function every time the spacer geometry changes.

That is precisely why the same solver can continue from a planar validation region directly into a disk-spacer, fishing-line, multigap or finite-conductivity region.

---

# 8 — The natural next coupling is mechanics

After an EQS iteration, the simulation already knows the spatial electric field and the detector geometry.

The next operator can therefore be a structural solve:

`field → mechanical/electrostatic loads → glass/spacer displacement → updated geometry → new field`

This is important because staggered spacers create a genuine electrical/mechanical design competition:

- staggering can decorrelate electrical perturbations between gaps;
- alignment can provide stronger through-stack mechanical support;
- bending changes local gap thickness;
- gap changes alter the local field;
- the changed field modifies avalanche deposition.

The intended final problem is therefore an **irradiated electromechanical stability problem**, not mechanics as isolated post-processing.

![K and mechanics coupling](status_figures/k_and_mechanics_coupling.svg)

---

# 9 — What the simulator is becoming

The same architecture now supports a hierarchy of increasing physical detail:

1. passive heterogeneous EQS;
2. staggered disk spacers;
3. fishing-line spacers;
4. deposited avalanche charge as surface current;
5. local field-dependent `q(E)` closure;
6. source-to-surface microscopic operator `K`;
7. EQS ↔ structural geometry feedback.

The central application is the type of heterogeneous MRPC being developed in the DFH laboratory at IFIN.

The main design question is no longer only “what is the mean voltage drop?” It is:

> **Where is the field reduced or enhanced, in which gap, around which spacer, how does that pattern evolve with rate, and what stable electrical/mechanical configuration does the detector reach?**

---

# 10 — Demonstration: put the validated Lippmann–Riegler q(E) into a staggered MRPC

To connect the classical planar literature with the intended MRPC application, the validated 0.3 mm Lippmann–Riegler charge closure was inserted into a three-gap staggered geometry.

| Demonstration parameter | Value |
|---|---:|
| gas gaps | 3 × 0.3 mm |
| voltage | 3 kV per gap |
| nominal field | 100 kV/cm |
| glass | 0.35 mm, epsilon_r = 8 |
| glass resistivity | 10^12 ohm cm |
| disk spacer width | 2 mm |
| staggered centers | 22.5, 40.0, 57.5 mm |
| avalanche source | pressure-mapped Lippmann–Riegler q(E) |

This is an **illustrative Riegler-like MRPC**, not yet a calibrated prediction for one specific DFH chamber.

---

# 11 — 300 Hz/cm²: small average loss, clear local structure

![300 Hz/cm2 effective field map](status_figures/mrpc_staggered_effective_field_map_300.svg)

The practically stationary state gives:

- mean effective field: **97.85 kV/cm**;
- active-column range: approximately **93.9–104.5 kV/cm**;
- mean deposited-charge closure: approximately **2.56 pC/event**.

So an average field loss of only about 2% does **not** imply a spatially uniform chamber.

![300 Hz/cm2 gap profiles](status_figures/mrpc_staggered_gap_profiles_300.svg)

---

# 12 — 10 kHz/cm²: CBM-like rate, strong global sag plus spacer modulation

![10 kHz/cm2 effective field map](status_figures/mrpc_staggered_effective_field_map_10000.svg)

At 10 kHz/cm² the practically stationary state gives:

- mean effective field: **87.31 kV/cm**;
- active-column range: approximately **81.3–95.5 kV/cm**;
- mean deposited-charge closure: approximately **0.67 pC/event**.

The nonlinear feedback is now strong:

`higher flux → lower local field → smaller q(E) → smaller deposited current`

The spacer pattern remains superimposed on that global rate-induced field sag.

![10 kHz/cm2 gap profiles](status_figures/mrpc_staggered_gap_profiles_10000.svg)

---

# 13 — Why a single global number is not enough

![Rate comparison](status_figures/mrpc_staggered_rate_summary.svg)

A classical one-dimensional rate model can tell us that the average gap field decreases.

The actual detector-design problem requires more:

- the local field around every spacer;
- gap-to-gap coupling through floating resistive plates;
- the influence of staggered versus aligned support positions;
- the local deposited-current pattern;
- eventually, the geometry change caused by structural deformation.

This is the domain for which the heterogeneous EQS framework was built.

---

# 14 — The microscopic closure used here comes from Lippmann & Riegler

The field-dependent source used in the demonstration is not an arbitrary fit.

It is based on the digitized timing-RPC simulations of Lippmann & Riegler for 0.1, 0.2 and 0.3 mm gaps. For the present benchmark, the 0.3 mm curve is used with the documented reduced-field pressure mapping.

![Lippmann Riegler q(E) reference](reference_data/lippmann_riegler_fig11a_reconstructed.svg)

This provides a realistic historical `q(E)` closure while keeping the slow field evolution entirely inside our EQS solver.

---

# 15 — Validation: recover the classical planar result

Before using the model in spacer regions, it was collapsed back to the planar single-gap limit studied by Lippmann, Riegler and Kalweit.

For constant average avalanche charge `q_av = 3 pC`, the exact DC reference is:

`field reduction [%] = -0.03 × flux [Hz/cm²]`

Our EQS solution reproduces this DC line to numerical precision.

For the field-dependent `q(E)` case, after the reduced-field pressure mapping, the RMS difference between our predicted field reduction and the digitized Lippmann–Riegler Monte Carlo values is approximately:

**0.326 percentage points**

![Lippmann Riegler Fig 3b validation](reference_data/lippmann_riegler_fig3b_validation.svg)

### Final message

**The Lippmann–Riegler planar RPC is a validation limit of the present framework.**

Their calculation tests the homogeneous region in which planar symmetry makes an analytic treatment possible. Our solver reproduces that limit, but the same continuous EQS equations then continue directly into the multigap, staggered-spacer, finite-conductivity and eventually mechanically deformed detector geometry that is the actual IFIN/DFH problem.
