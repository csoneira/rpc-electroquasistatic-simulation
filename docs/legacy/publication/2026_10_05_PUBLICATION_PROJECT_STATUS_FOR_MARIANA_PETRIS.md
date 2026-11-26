# Current state of the MRPC high-rate field project

**Prepared for discussion with Mariana Petris, IFIN**  
**Project focus:** heterogeneous multigap RPC electroquasistatics, high-rate charge deposition, spacer geometry and electromechanical extension

---

## Executive summary

This project began with a deliberately narrow question: **how much can staggered disk spacers distort the local electric field in a multigap RPC?** The first solver therefore contained no avalanche model. It was built as a spatially resolved electroquasistatic (EQS) model of a heterogeneous stack of resistive glass, gas gaps and dielectric spacers, with floating internal plates and fixed external high voltage.

That original problem has progressively become a more general multiscale simulation architecture.

1. The original disk-spacer geometry was generalized to **fishing-line spacers**, allowing a direct comparison between a broad disk spacer and a circular line whose diameter is equal to the gas-gap thickness.
2. Repeated irradiation was introduced through the physically correct slow-scale coupling variable: **real avalanche charge deposited on gas-facing material surfaces, represented as an impressed interface current**.
3. The avalanche source was factored cleanly as
   \[
   j=\Phi\,q_{\rm dep}(E),
   \]
   so the EQS solver is independent of the particular avalanche closure.
4. The project then developed a more general microscopic interface, the **species-resolved deposition-response operator** \(K\), which maps incident-particle position/phase space to charge deposited on glass and spacer surfaces.
5. The complete problem is now understood as two physically separated time regimes: a fast microscopic avalanche/transport problem and a slow continuous EQS relaxation problem. This separation is not merely computational convenience; it follows from the hierarchy of electron, ion and resistive-relaxation times.
6. The same slow-state architecture naturally accepts a subsequent **structural mechanics solve**. The electric state can generate electromechanical loads, the glass/spacer structure can deform, and the changed geometry can be sent back to both the EQS and microscopic deposition calculations.

The central scientific question has therefore become:

> **How does the local electric field evolve, and what state does it approach, in a multigap RPC with staggered heterogeneous spacer structures under high irradiation?**

The intended final tool is consequently much closer to a simulator of the type of MRPC structures being developed in the DFH laboratory at IFIN than to a conventional one-dimensional RPC rate-capability calculation.

A major milestone has already been reached on validation. In the homogeneous planar single-gap limit, the model reproduces the classical Lippmann–Riegler high-rate result. Their simplified microscopic relation \(q_{\rm av}(E)\) can be inserted directly as one of our source closures, and our EQS solution reproduces their DC/high-rate benchmark. The important point is that the planar geometry in which their analytical treatment works is only a **validation limit** of the present solver; the same equations continue through the spacer region without requiring translational symmetry or a new phenomenological relaxation prescription.

---

# 1. Where the project started: a spacer-field problem, not an avalanche simulation

The first objective was geometrical and electrodynamic rather than microscopic. We wanted to determine whether staggering spacers from gap to gap could produce correlated or compensating perturbations of the gas field in an MRPC stack.

The initial model therefore contained:

- multiple gas gaps;
- multiple resistive glass plates, including floating internal plates;
- staggered disk-spacer positions;
- spatially varying permittivity and conductivity;
- fixed external high-voltage electrodes;
- no avalanche multiplication and no phenomenological event-by-event discharge model.

The physical equation was the electroquasistatic current-conservation equation

\[
\boxed{
\nabla\cdot\left[
\sigma(\mathbf r)\nabla V
+\epsilon(\mathbf r)\nabla\dot V
\right]=0,
}
\]

with

\[
\mathbf E=-\nabla V.
\]

After discretization, the same physics is represented by

\[
\boxed{
\mathbf C\dot{\mathbf V}
+\mathbf G\mathbf V
=\mathbf I_{\rm dep}.
}
\]

In the original no-avalanche calculation, \(\mathbf I_{\rm dep}=0\). The model therefore answered a clean first question: **given only geometry, material properties and applied voltage, what field structure is produced by a staggered spacer arrangement?**

This remains the macroscopic backbone of the project.

```mermaid
flowchart LR
    A[Initial question:<br/>staggered disk spacers] --> B[Heterogeneous x-z EQS solver]
    B --> C[Local E-field distortion<br/>in every gas gap]
    C --> D[Compare aligned / staggered layouts]
```

The important design choice was made at this early stage: the solver did not assume that the detector could be reduced to a one-dimensional stack. It represented material properties as spatial fields,

\[
\epsilon=\epsilon(x,z),\qquad \sigma=\sigma(x,z),
\]

so lateral symmetry could be broken explicitly by the spacer geometry.

---

# 2. Extension from disk spacers to fishing-line spacers

The next step was geometric. A disk spacer appears as a broad rectangular obstruction in an x-z profile cut, while a fishing line appears as a circle. The implementation was therefore generalized so the same EQS equations can be solved with either geometry.

For a fair comparison, the fishing-line diameter was chosen equal to the nominal gas-gap thickness. This keeps the minimum gap separation consistent while changing the lateral footprint dramatically.

The simulations established a useful qualitative distinction:

- **disk spacer:** broad excluded/perturbed region and comparatively wide lateral field distortion;
- **fishing line:** much narrower geometric obstruction, but strong local field concentration near the circular contact/tangent region.

The second observation must be interpreted carefully. The pointwise field maximum at an idealized line/glass tangent contact is mesh- and contact-model-sensitive. A final engineering interpretation should include a finite contact area, rounding/deformation, or eventually a three-dimensional mechanical/contact model. The robust result at the present stage is the difference in **spatial extent and topology** of the perturbation, not an absolute mathematical corner peak.

This extension was important conceptually because it confirmed that the solver could operate on materially and geometrically heterogeneous regions without changing its electrodynamic formalism.

---

# 3. Introducing irradiation: avalanche charge becomes an interface current

A high-rate detector cannot be described only by the field of the passive geometry. Avalanches transfer real charge from the gas to material surfaces, and this loading modifies the local potentials and subsequent fields.

The key modeling decision was to avoid treating irradiation as an artificial change of glass conductivity or as an empirical voltage-drop correction. Instead, microscopic deposited charge enters the slow model where it physically enters the detector: **as current crossing a gas/material interface**.

For the current local closure,

\[
\boxed{
j(x)=\Phi(x)\,q_{\rm dep}[E_{\rm eff}(x)]}
\]

where

- \(\Phi\) is incident particle flux;
- \(q_{\rm dep}\) is mean deposited/transferred charge per event;
- the source is applied to gas-facing interface nodes;
- the EQS solver then determines how that injected charge is stored capacitively and relaxed through finite conductivity.

This distinction is fundamental:

\[
\boxed{j_{\rm dep}\neq \sigma E.}
\]

The first quantity is an impressed source caused by arriving avalanche carriers. The second is the passive constitutive current of a material.

The source implementation is deliberately modular. The present code supports, among other simple closures:

- constant \(q_{\rm dep}\);
- a historical normalized logistic deposited-charge closure (now removed);
- arbitrary tabulated \(q_{\rm dep}(E/E_0)\).

The field solver itself does not care which microscopic closure produced the current.

---

# 4. The central conceptual step: two physical time regimes

The most important conceptual development of the project is the explicit separation of the detector problem into a **fast microscopic regime** and a **slow macroscopic regime**.

The hierarchy is schematically

\[
\boxed{
\tau_e<\tau_i\ll\Delta t_{\rm slow}<\tau_{\rm EQS},
}
\]

where \(\tau_e\) is the electron-avalanche/collection time, \(\tau_i\) the relevant ion-transport/clearing time, and \(\tau_{\rm EQS}\) the much slower resistive/dielectric field-evolution scale.

This leads to a clean operator-splitting picture:

```mermaid
flowchart LR
    A[Slow state:<br/>background E field] --> B[Freeze E]
    B --> C[Fast microscopic event ensemble<br/>primary clusters + avalanche + ions]
    C --> D[Surface deposition response K]
    D --> E[Mean deposited current]
    E --> F[Slow heterogeneous EQS step]
    F --> G[New background E field]
    G --> A
```

During a microscopic event, the slow detector state is effectively frozen. The microscopic calculation may then be as detailed as required:

- realistic primary ionization from TrackHeed or Geant4;
- Magboltz transport coefficients;
- microscopic electron tracking;
- attachment and negative ions where relevant;
- positive-ion transport;
- self-consistent avalanche space charge using a PIC, fluid or other appropriate method.

The slow EQS model does **not** need every electron trajectory. It needs the real charge that finally crosses each gas/material boundary.

This separation makes the microphysics modular without compromising the macroscopic electrodynamics.

---

# 5. The deposition-response operator K

A scalar \(q(E)\) is sufficient only when charge is assumed to deposit locally and when the receiving surface is unambiguous. Near spacers those assumptions become weak: electrons and ions can terminate on different surfaces, deposition can spread laterally, and the result depends on the complete local field geometry.

The more general microscopic object is therefore a conditional deposition kernel. Its discrete form is

\[
\boxed{
K_{ji}^{(\alpha)}
=\text{mean species-}\alpha\text{ surface-charge density deposited in receiver }j
\text{ per incident particle in source bin }i.
}
\]

Its physical units are

\[
[K_{ji}^{(\alpha)}]
=\mathrm{C\,m^{-2}\,particle^{-1}}.
\]

For source-bin area \(A_i\) and flux \(\Phi_i\),

\[
R_i=\Phi_iA_i,
\]

and the deposited surface-current density becomes

\[
\boxed{
 j_j^{(\alpha)}
 =\sum_i\Phi_iA_iK_{ji}^{(\alpha)}.
}
\]

The receiving-bin current is

\[
I_j^{(\alpha)}
=A_j^{\rm surf}
\sum_i\Phi_iA_iK_{ji}^{(\alpha)}.
\]

Signed species contributions are summed and projected directly into \(\mathbf I_{\rm dep}\).

```mermaid
flowchart LR
    P[Incident-particle bins i] -->|microscopic simulation| K[Kᵅⱼᵢ]
    K --> S1[glass face]
    K --> S2[opposite glass face]
    K --> S3[spacer surface]
    S1 --> I[interface-current vector]
    S2 --> I
    S3 --> I
    I --> EQS[C Vdot + G V = I_dep]
```

The existing local closure is recovered as the diagonal limit

\[
K_{ji}\rightarrow
\frac{q_{\rm dep}(E_i)}{A_j^{\rm surf}}\delta_{ji}.
\]

Thus the project has a controlled hierarchy rather than two unrelated models:

\[
\boxed{
q(E)\delta_{ji}
\rightarrow
\text{finite-spread toy }K
\rightarrow
\text{microscopic species-resolved }K[\mathbf E].
}
\]

### Current status of K

The normalization, continuum interpretation, source/receiver discretization, Monte Carlo estimator, conservation tests and coupling to EQS are already defined in the repository documentation. A full production microscopic generator is the next implementation layer; current production high-rate runs still use local \(q(E)\)-type closures.

This distinction is important: the architecture is already designed for the general microscopic problem, but we do not claim that the final microscopic \(K\) database has already been produced.

---

# 6. Why the slow EQS formulation is particularly useful

The slow solver is deliberately conservative in its physics. Once charge has been injected at an interface, the subsequent evolution follows from continuous charge conservation with the material properties \(\epsilon(\mathbf r)\) and \(\sigma(\mathbf r)\).

It does not require us to prescribe an independent phenomenological rule saying that a surface charge must spread with a particular exponential radius or disappear according to an assumed local relaxation law. Multiple relaxation times and spatial modes emerge from the distributed \(\mathbf C\) and \(\mathbf G\) system itself.

It also does not require an analytic Green function derived from translational symmetry. The same numerical equation is solved in

- bulk planar regions;
- near disk spacers;
- near fishing lines;
- across different gap/spacer alignments;
- with finite spacer conductivity;
- with floating internal glass plates.

This is the main macroscopic generalization relative to classical analytical planar RPC treatments.

The point is **not** that the Riegler–Lippmann planar solution is incorrect. On the contrary, it is an excellent exact solution inside its symmetry domain and therefore an ideal validation benchmark. The present approach keeps the same Maxwell/EQS physics but replaces the geometry-specific analytical response construction by a heterogeneous numerical one.

Schematically,

\[
\boxed{
\text{planar analytical limit}
\longrightarrow
\text{controlled symmetry breaking}
\longrightarrow
\text{heterogeneous MRPC + spacers}.
}
\]

---

# 7. Natural electromechanical extension

The slow-state calculation need not terminate after obtaining the field. At the end of an EQS iteration the model knows the spatial electric field and the complete material geometry. These are natural inputs to a structural calculation.

The intended final loop is

```mermaid
flowchart LR
    X[Geometry X] --> E[Heterogeneous EQS field E]
    E --> K[Microscopic deposition K(E,X)]
    K --> I[Deposited current I_dep]
    I --> E2[Advance EQS]
    E2 --> F[Mechanical + electrostatic loads]
    F --> U[Structural displacement u]
    U --> X2[Updated geometry X']
    X2 --> E
```

The structural problem may include

- glass bending;
- assembly preload;
- gas pressure differences;
- spacer contact forces;
- support/frame constraints;
- gravity if relevant;
- electric Maxwell stresses.

Once the glass bends, the gas-gap thickness and spacer contact geometry change. Consequently

\[
\mathbf C=\mathbf C(\mathbf X),\qquad
\mathbf G=\mathbf G(\mathbf X),\qquad
K=K[\mathbf E,\mathbf X],
\]

so deformation can feed back into both the macroscopic field and microscopic deposition.

This is especially interesting for staggered spacers because electrical and mechanical preferences need not coincide. Alignment may provide strong through-stack mechanical support, while staggering may reduce correlated electrical dead regions. A coupled model can quantify that design competition.

### Current status of mechanics

The complete electromechanical formulation, loading hierarchy and coupling strategy are documented. The current production runs still use a fixed geometry; the structural solver and geometry-remeshing/update loop are a planned next stage. This is therefore an **architected extension and research target**, not yet a completed production capability.

A publication-level novelty claim should remain careful: mechanics has been studied before in RPCs. The potentially novel combination is the coupling of **heterogeneous multigap spacer geometry + irradiation-driven EQS + microscopic deposition + structural deformation with geometry feedback**.

---

# 8. What questions the architecture can answer

The present architecture is designed to move beyond a single global rate-capability number. Examples include:

- How far laterally does a disk or fishing-line spacer perturb the effective gas field?
- Does staggering distribute or amplify local field losses across different gaps?
- How do floating internal glass plates couple perturbations between gaps?
- How does the field pattern evolve after irradiation is switched on?
- What local equilibrium is reached at a specified flux?
- Which regions see reduced avalanche charge because \(q(E)\) feeds back on the loading current?
- How much charge terminates on spacer surfaces once microscopic \(K\) is available?
- Does finite spacer conductivity alter the stationary or transient perturbation?
- Which spacer arrangement gives the best compromise between local field uniformity and structural stability?
- How does glass bending alter local gas-gap thickness, deposited-charge routing and field recovery?

The principal laboratory question can therefore be stated compactly as:

> **For a realistic DFH-style MRPC stack, with its actual staggered spacer distribution and irradiation environment, what is the time-dependent local field in every gap and what heterogeneous state does the detector approach?**

---

# 9. Current implementation status

| Capability | Status | Comment |
|---|---|---|
| Full-stack 2D heterogeneous EQS | **Implemented** | Spatial \(\epsilon\), \(\sigma\), floating internal plates, adaptive implicit time stepping |
| Staggered / aligned disk spacers | **Implemented** | Original project target |
| Fishing-line spacers | **Implemented** | Circular profile with configurable diameter |
| Finite gas/spacer conductivity | **Implemented** | Kept distinct from avalanche deposition current |
| Interface deposition source \(j=\Phi q(E)\) | **Implemented** | Constant, tabulated and registered empirical closures |
| Lippmann–Riegler \(q(E)\) dataset | **Archived** | 0.1, 0.2 and 0.3 mm curves stored at digitized precision |
| Planar Lippmann–Riegler validation | **Implemented + regression tested** | Constant-q and field-dependent-q branches |
| Species-resolved \(K\) formalism | **Defined** | Complete normalization/coupling plan; microscopic generator pending |
| Microscopic event database | **Planned implementation** | Track/avalanche/ion endpoint sampling |
| One-way mechanical solve | **Architected** | Formulation documented; runtime coupling pending |
| Two-way EQS–mechanics iteration | **Architected** | Geometry feedback is final multiphysics target |

---

# 10. Demonstration beyond the validation domain: a staggered three-gap MRPC

To test the conceptual bridge from the classical planar benchmark to the actual heterogeneous use case, a new demonstration was run using the **same validated Lippmann–Riegler 0.3 mm \(q(E)\) closure**, but inside a three-gap staggered-spacer geometry.

This is intentionally not presented as a calibrated prediction of one specific built detector. It is a controlled demonstration of what becomes possible as soon as the planar source closure is placed inside the heterogeneous EQS solver.

## 10.1 Demonstration configuration

| Parameter | Value |
|---|---:|
| gas gaps | 3 |
| gap thickness | 0.3 mm |
| voltage per gap | 3 kV |
| nominal field | 100 kV/cm |
| resistive plate thickness | 0.35 mm |
| glass relative permittivity | 8 |
| glass resistivity | \(10^{12}\ \Omega\,\mathrm{cm}\) |
| disk spacer width | 2 mm |
| domain width | 80 mm |
| spacer centers, gaps 1–3 | 40.0, 22.5, 57.5 mm |
| source closure | Lippmann–Riegler 0.3 mm \(q(E)\) |
| microscopic-pressure mapping | equal \(E/p\), 970 → 1013 mbar |
| fluxes | 300 Hz/cm² and 10 kHz/cm² |

The 300 Hz/cm² point was selected because it sits near the center of the digitized Lippmann–Riegler validation interval. The 10 kHz/cm² point is a useful CBM-like high-rate benchmark.

The run uses the current production nodal EQS model, staggered disk spacers and the tabulated \(q(E)\) closure. The calculation was advanced for 120 s; the final accepted-step field changes were approximately \(5.0\times10^{-6}E_0\) at 300 Hz/cm² and \(2.6\times10^{-7}E_0\) at 10 kHz/cm², indicating a practically stationary state on the modeled EQS timescale.

## 10.2 300 Hz/cm²

![Staggered MRPC effective field at 300 Hz/cm²](./status_figures/mrpc_staggered_effective_field_map_300.svg)

![Gap profiles at 300 Hz/cm²](./status_figures/mrpc_staggered_gap_profiles_300.svg)

At 300 Hz/cm², the mean effective fields are approximately

| Gap | Spacer center [mm] | Mean E [kV/cm] | Min E [kV/cm] | Max E [kV/cm] | Mean q [pC] |
|---:|---:|---:|---:|---:|---:|
| 1 | 40.0 | 97.863 | 93.900 | 103.452 | 2.557 |
| 2 | 22.5 | 97.835 | 94.478 | 104.475 | 2.559 |
| 3 | 57.5 | 97.866 | 93.900 | 103.461 | 2.558 |

The broad rate-induced field loss is modest, around 2.1%, but the spacer geometry adds a clearly nonuniform local perturbation. Because the internal glass plates are floating and the problem is solved across the complete stack, the field structure is not simply three independent copies of a one-gap solution.

## 10.3 10 kHz/cm²

![Staggered MRPC effective field at 10 kHz/cm²](./status_figures/mrpc_staggered_effective_field_map_10000.svg)

![Gap profiles at 10 kHz/cm²](./status_figures/mrpc_staggered_gap_profiles_10000.svg)

At 10 kHz/cm², the mean effective fields become

| Gap | Spacer center [mm] | Mean E [kV/cm] | Min E [kV/cm] | Max E [kV/cm] | Mean q [pC] |
|---:|---:|---:|---:|---:|---:|
| 1 | 40.0 | 87.306 | 81.297 | 95.116 | 0.669 |
| 2 | 22.5 | 87.317 | 82.324 | 95.455 | 0.672 |
| 3 | 57.5 | 87.307 | 81.297 | 95.118 | 0.669 |

The average field is now about 12.7% below nominal. The nonlinear microscopic closure provides negative feedback: the mean charge per event decreases from about 2.56 pC at 300 Hz/cm² to about 0.67 pC at 10 kHz/cm² as the field falls.

The important feature, however, is spatial. The detector does not merely acquire a uniform global voltage loss. The staggered spacer pattern is superimposed on the broad rate sag, producing local effective fields in the approximate range 81–95 kV/cm in this demonstration.

![Summary of the two demonstration rates](./status_figures/mrpc_staggered_rate_summary.svg)

This is exactly the class of result that a planar one-dimensional rate model cannot provide: the microscopic source law can be inherited from a validated planar calculation, while the macroscopic response is solved in the actual heterogeneous multigap geometry.

### Interpretation caveat

Sharp disk edges can generate mesh-sensitive pointwise extrema. The quoted values above are effective gap-field values on active columns and are useful as a demonstration of the broad heterogeneous response. A final detector-design result should be rerun with the actual DFH geometry/material data, convergence studies, realistic spacer contact geometry and eventually mechanical deformation.

---

# 11. Relation to classical Riegler–Lippmann physics

The classical work of Lippmann and Riegler is particularly useful because it treats deposited-charge relaxation more rigorously than a single-cell RC approximation. For an ideal planar layered RPC, they derive the time-dependent Green response of a deposited charge and obtain a spectrum of relaxation modes.

The analytical strength of that method follows from the layered planar symmetry. The present solver does not discard that physics; it numerically solves the underlying distributed EQS problem when the symmetry is removed.

There are therefore two independent generalizations in the current project:

1. **Macroscopic:** planar analytical layered response → numerical heterogeneous EQS with arbitrary x-z material structure.
2. **Microscopic:** scalar/local \(q(E)\) → species-resolved source-to-receiver deposition operator \(K[\mathbf E]\).

And there is a third multiphysics extension:

3. **Structural:** fixed geometry → irradiation-dependent electromechanical deformation and geometry feedback.

The planar Riegler–Lippmann problem should therefore be viewed as a particularly valuable limiting case, not as the final application domain.

---

# 12. Selected technical references underlying the current direction

The repository contains a longer literature review. The most directly relevant classical references for the present status are:

- C. Lippmann and W. Riegler, *Space charge effects in Resistive Plate Chambers*, Nucl. Instrum. Meth. A 517 (2004) 54–76.
- C. Lippmann, W. Riegler and A. Kalweit, *Rate effects in resistive plate chambers*, Nucl. Phys. B Proc. Suppl. 158 (2006) 127–130.
- W. Riegler, work on fields/signals in detectors containing resistive materials and layered Green-function formulations.
- G. Carboni et al., *A model for RPC detectors operating at high rate*, Nucl. Instrum. Meth. A 498 (2003) 135–142.
- M. Abbrescia, *The dynamic behaviour of Resistive Plate Chambers*, Nucl. Instrum. Meth. A 533 (2004) 7–10.
- D. González-Díaz et al., *An analytical description of rate effects in timing RPCs*, Nucl. Phys. B Proc. Suppl. 158 (2006) 111–117.

These references motivate the high-rate closure and provide validation limits. They do not remove the need for a heterogeneous multigap solution near spacers.

---

# 13. Validation: the planar limit is recovered before breaking the symmetry

The status of the project should ultimately be judged by whether the more general solver reproduces established results when reduced to their assumptions. The Lippmann–Riegler timing-RPC benchmark provides exactly that test.

Their reference configuration is a single 0.3 mm gas gap at 3 kV,

\[
E_0=100\ \mathrm{kV/cm},
\]

with a total 3 mm resistive thickness, \(\epsilon_r=8\) and \(\rho=10^{12}\ \Omega\,\mathrm{cm}\).

## Constant avalanche charge

For \(q_{\rm av}=3\) pC, the exact DC relation is

\[
\boxed{
\delta_E[\%]=-0.03\,\Phi[\mathrm{Hz/cm^2}].
}
\]

The present EQS solver reproduces this relation to numerical precision. The digitized Lippmann–Riegler Monte Carlo points fluctuate slightly around the same DC line, as reported by the authors.

## Field-dependent avalanche charge

The 0.3 mm microscopic charge curve from Lippmann & Riegler (2004) has been digitized and permanently archived in the repository:

![Digitized Lippmann–Riegler microscopic q(E) curves](./reference_data/lippmann_riegler_fig11a_reconstructed.svg)

The rate calculation uses the documented microscopic-pressure condition through equal reduced field,

\[
E_{970}=E_{1013}\frac{970}{1013},
\]

before interpolating \(q_{\rm av}(E)\). With this closure, the heterogeneous EQS code reduced to the planar stationary limit reproduces the DC calculation exactly and agrees closely with the digitized Lippmann–Riegler nonlinear Monte Carlo series, with an RMS difference of approximately **0.326 percentage points** in average field reduction.

The complete three-way comparison is:

![Lippmann–Riegler validation: Monte Carlo, DC and present EQS](./reference_data/lippmann_riegler_fig3b_validation.svg)

This is the key validation statement for the present state of the project:

> **When the heterogeneous solver is restricted to the homogeneous planar domain in which the classical Lippmann–Riegler calculation applies, it reproduces that limit. The same solver can then be used without changing the macroscopic electrodynamic formulation when planar symmetry is broken by multigap floating plates, staggered spacers, fishing lines, finite spacer conductivity and, ultimately, geometry deformation.**
