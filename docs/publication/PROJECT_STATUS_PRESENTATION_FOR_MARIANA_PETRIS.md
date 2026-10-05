# MRPC high-rate field simulation

### Current project status for Mariana Petris — IFIN

**From spacer electrostatics to a multiscale, heterogeneous, high-rate MRPC simulator**

> Core question: **How does the local electric field evolve, and what state does it approach, in an MRPC with staggered spacers under high irradiation?**

---

# 1 — The project started with one simple problem

## What do staggered disk spacers do to the local field?

The first model contained **no avalanche physics**.

```mermaid
flowchart LR
    A[Multigap RPC] --> B[Staggered disk spacers]
    B --> C[Spatially heterogeneous ε and σ]
    C --> D[EQS field solution]
    D --> E[Local field distortion]
```

The goal was not a global voltage-drop estimate. It was to resolve

\[
\boxed{E(x,z,t)}
\]

through the complete stack, including floating internal glass plates.

The macroscopic equation was already the equation we still use today:

\[
\boxed{
\nabla\cdot\left[
\sigma(\mathbf r)\nabla V+
\epsilon(\mathbf r)\nabla\dot V
\right]=0.
}
\]

**Key design choice from day one:** do not assume lateral symmetry if the detector itself is not laterally symmetric.

---

# 2 — Geometry became a real design variable

## Disk spacer → fishing line

The same EQS engine was extended to a circular fishing-line profile.

```mermaid
flowchart LR
    D[Disk spacer<br/>broad lateral obstruction] --> S[Same EQS solver]
    F[Fishing line<br/>narrow circular obstruction] --> S
    S --> M[Compare local field topology]
```

### Qualitative result

| Disk | Fishing line |
|---|---|
| broad perturbed region | narrow perturbed region |
| broad blocking of the gap | small geometric footprint |
| smoother spatial footprint | stronger local concentration near contact |

**Important:** the ideal fishing-line contact peak is mesh/contact-model sensitive. The robust observable is the spatial extent and topology of the perturbation.

---

# 3 — Then irradiation entered the model

## Deposited avalanche charge is an interface current

Instead of changing an effective resistivity or adding an empirical voltage-drop rule, the avalanche loads the detector where the carriers actually arrive:

\[
\boxed{
j_{\rm dep}=\Phi\,q_{\rm dep}(E)}
\]

and this current is injected on gas-facing material interfaces.

The slow solver becomes

\[
\boxed{
\mathbf C\dot{\mathbf V}
+\mathbf G\mathbf V
=\mathbf I_{\rm dep}.
}
\]

```mermaid
flowchart LR
    P[Incident flux Φ] --> Q[deposited charge/event q(E)]
    Q --> I[interface current]
    I --> EQS[distributed EQS]
    EQS --> E[new local field]
    E --> Q
```

### Crucial distinction

\[
\boxed{j_{\rm dep}\neq\sigma E}
\]

- **deposition current:** microscopic carrier arrival;
- **\(\sigma E\):** passive material conduction.

---

# 4 — The conceptual breakthrough: two time regimes

The detector naturally separates into a fast microscopic event and a slow electrical recovery:

\[
\boxed{
\tau_e<\tau_i\ll\Delta t_{\rm slow}<\tau_{\rm EQS}.
}
\]

```mermaid
flowchart LR
    E0[Slow background field] --> FREEZE[freeze E]
    FREEZE --> MICRO[FAST<br/>primary ionization<br/>avalanche<br/>space charge<br/>electrons + ions]
    MICRO --> DEP[real surface deposition]
    DEP --> SLOW[SLOW<br/>heterogeneous EQS]
    SLOW --> E1[new background field]
    E1 --> E0
```

### Why this is powerful

The fast model can become as sophisticated as required without rewriting the slow solver.

Possible microscopic modules:

**Geant4 / TrackHeed → Magboltz → Garfield++ / PIC / fluid → carrier endpoints**

The EQS solver only needs the final deposited charge on material surfaces.

---

# 5 — The microscopic interface is the deposition operator K

A scalar \(q(E)\) assumes local deposition.

Near a spacer, the real question is:

> **An incident particle enters here. Where do its electrons and ions actually end?**

\[
\boxed{
K_{ji}^{(\alpha)}
=
\text{species-}\alpha\text{ surface charge density deposited in receiver }j
\text{ per incident particle in source bin }i.
}
\]

```mermaid
flowchart LR
    S1[source i₁] --> K[Kᵅⱼᵢ]
    S2[source i₂] --> K
    S3[source i₃] --> K
    K --> G1[glass surface]
    K --> G2[other glass surface]
    K --> SP[spacer surface]
```

Flux contracts with the operator:

\[
\boxed{
 j_j^{(\alpha)}
 =\sum_i\Phi_iA_iK_{ji}^{(\alpha)}.
}
\]

And the old model is simply the local limit:

\[
\boxed{
q(E)\delta_{ji}
\longrightarrow
K_{ji}[E].
}
\]

**Status:** the formalism and coupling are defined; the full microscopic production database is the next implementation layer.

---

# 6 — Why EQS remains the right slow engine

The slow model is a continuous current-conservation problem.

After charge is injected, relaxation follows from

\[
\epsilon(\mathbf r),\quad \sigma(\mathbf r),\quad \text{geometry}.
\]

It does **not** require:

- a prescribed surface-spreading law;
- a single assumed RC relaxation time;
- an analytical Green function for every new geometry;
- translational symmetry parallel to the electrodes.

```mermaid
flowchart TB
    PLANAR[Planar layered RPC<br/>analytic solution possible]
    HET[Heterogeneous MRPC<br/>ε(x,z), σ(x,z)]
    SP[Disk / fishing line / finite-conductivity spacer]
    RATE[High-rate local deposition]
    PLANAR --> HET --> SP --> RATE
```

### The classical planar case is not discarded

It becomes the **validation limit** of the numerical heterogeneous model.

---

# 7 — The next natural operator is mechanics

After an EQS step, we know the spatial field and geometry.

So the chain can continue:

```mermaid
flowchart LR
    X[geometry X] --> E[EQS field]
    E --> K[microscopic deposition]
    K --> EQS[slow EQS update]
    EQS --> LOAD[mechanical / Maxwell loads]
    LOAD --> U[glass + spacer displacement]
    U --> X2[updated geometry X′]
    X2 --> E
```

### Why this matters for staggered spacers

Electrical and mechanical optima may compete:

- staggering can decorrelate electrical perturbations;
- alignment can provide stronger through-stack mechanical support;
- bending changes the gap;
- changed gap changes \(E\);
- changed \(E\) changes deposition.

**Target:** structural stability of heterogeneous MRPC configurations **under irradiation**, not mechanics as an isolated post-processing problem.

**Status:** coupling architecture and equations are defined; fixed-geometry EQS is currently production-ready, structural feedback is the next multiphysics implementation stage.

---

# 8 — What the simulator is becoming

## One architecture, several levels of fidelity

```mermaid
flowchart TB
    L1[1. Passive heterogeneous EQS]
    L2[2. Disk / fishing-line spacers]
    L3[3. High-rate interface current]
    L4[4. Local q(E) microscopic closure]
    L5[5. Species-resolved K(E)]
    L6[6. EQS ↔ mechanical geometry feedback]
    L1 --> L2 --> L3 --> L4 --> L5 --> L6
```

### Main questions it can address

- local field evolution in each gap;
- aligned vs staggered spacer layouts;
- disk vs fishing line;
- finite spacer conductivity;
- high-rate equilibrium and recovery;
- gap-to-gap coupling through floating plates;
- where avalanche charge actually lands;
- how deformation changes field and deposition;
- which geometry is electrically **and** mechanically stable.

---

# 9 — Demonstration: put the validated q(E) into a staggered MRPC

To show the jump from the classical planar problem to our intended application, we use the **Lippmann–Riegler 0.3 mm \(q(E)\)** closure inside a three-gap heterogeneous stack.

### Demonstration geometry

| | |
|---|---:|
| gaps | 3 × 0.3 mm |
| voltage | 3 kV / gap |
| nominal field | 100 kV/cm |
| glass | 0.35 mm, \(\epsilon_r=8\) |
| resistivity | \(10^{12}\ \Omega\,\mathrm{cm}\) |
| disk spacer | 2 mm |
| spacer centers | 40.0, 22.5, 57.5 mm |
| source | pressure-mapped Lippmann–Riegler \(q(E)\) |

This is an **illustrative Riegler-like MRPC**, not yet a calibrated model of one specific chamber.

---

# 10 — 300 Hz/cm²: modest global sag, clearly local spacer structure

![300 Hz/cm2 effective field map](status_figures/mrpc_staggered_effective_field_map_300.svg)

### Equilibrium means

\[
\boxed{E_{\rm mean}\approx97.85\ \mathrm{kV/cm}}
\]

with active-column values approximately between

\[
94\ \text{and}\ 104.5\ \mathrm{kV/cm}.
\]

![300 Hz/cm2 profiles](status_figures/mrpc_staggered_gap_profiles_300.svg)

Mean avalanche/deposited-charge closure:

\[
\boxed{q_{\rm av}\approx2.56\ \mathrm{pC/event}.}
\]

**Message:** even when the average rate loss is only about 2%, the detector is not spatially uniform around staggered spacers.

---

# 11 — 10 kHz/cm²: high-rate sag + heterogeneous spacer modulation

![10 kHz/cm2 effective field map](status_figures/mrpc_staggered_effective_field_map_10000.svg)

### Equilibrium means

\[
\boxed{E_{\rm mean}\approx87.31\ \mathrm{kV/cm}}
\]

with active-column values approximately between

\[
81.3\ \text{and}\ 95.5\ \mathrm{kV/cm}.
\]

![10 kHz/cm2 profiles](status_figures/mrpc_staggered_gap_profiles_10000.svg)

The nonlinear source responds to the reduced field:

\[
\boxed{q_{\rm av}\approx0.67\ \mathrm{pC/event}.}
\]

So the feedback loop is already active:

\[
\Phi\uparrow\Rightarrow E\downarrow\Rightarrow q(E)\downarrow\Rightarrow j_{\rm dep}\downarrow.
\]

---

# 12 — The global number is not enough

![Rate comparison](status_figures/mrpc_staggered_rate_summary.svg)

A classical one-dimensional rate model can tell us that the field falls.

Our actual design question is richer:

> **Where does it fall, by how much in each gap, how does each spacer modify the neighboring gaps, and what geometry will the detector reach after electrical and eventually mechanical feedback?**

That is the role of the heterogeneous solver.

---

# 13 — Validation: recover Lippmann–Riegler before leaving the planar limit

The microscopic closure used above is not arbitrary. It comes from the 0.3 mm timing-RPC simulations of Lippmann & Riegler.

![Lippmann Riegler q(E) reference](reference_data/lippmann_riegler_fig11a_reconstructed.svg)

The historical rate benchmark has

\[
E_0=100\ \mathrm{kV/cm},\qquad
\rho=10^{12}\ \Omega\,\mathrm{cm}.
\]

For constant \(q_{\rm av}=3\) pC,

\[
\boxed{\delta_E[\%]=-0.03\,\Phi[\mathrm{Hz/cm^2}]}
\]

and our EQS solver reproduces the DC line to numerical precision.

For their field-dependent \(q(E)\), after the documented reduced-field pressure mapping, the RMS difference between our predicted field reduction and their digitized Monte Carlo values is approximately

\[
\boxed{0.326\ \text{percentage points}.}
\]

![Lippmann Riegler Fig 3b validation](reference_data/lippmann_riegler_fig3b_validation.svg)

### Final message

> **The Lippmann–Riegler planar RPC is a validation limit of the present framework.**  
> Their calculation establishes that the simplified \(q(E)\) source behaves correctly in the homogeneous region. Our solver reproduces that result, but is not restricted to that region: the same continuous EQS equations continue directly into the multigap, staggered-spacer, finite-conductivity and eventually mechanically deformed detector geometry that is the actual IFIN/DFH problem.
