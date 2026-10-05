# Publication positioning, validation, and multiphysics roadmap

> **Purpose:** Consolidate the publication-level interpretation developed during the high-rate MRPC discussion. This note does not replace the detailed formalism, microscopic-generation, literature-review, or validation documents. It records the central scientific thesis, the defensible novelty boundaries, the completed validation status, and the intended electromechanical extension in one place so that these points are not lost across separate notes.

## 1. Central scientific thesis

The project is not only a spacer-field calculation and not only a replacement for a scalar high-rate charge closure. The intended architecture is a multiscale, multiphysics framework for heterogeneous resistive gaseous detectors:

\[
\boxed{
\text{incident particle}
\rightarrow
\text{microscopic species-resolved deposition}
\rightarrow
\text{distributed heterogeneous EQS}
\rightarrow
\text{mechanical response}
\rightarrow
\text{updated geometry}
\rightarrow
\text{repeat}.
}
\]

At the slow scale, the electrical state obeys

\[
\boxed{
\mathbf C(\mathbf X)\dot{\mathbf V}
+
\mathbf G(\mathbf X)\mathbf V
=
\mathbf I_{\rm dep},
}
\]

where the material matrices depend on the current geometry \(\mathbf X\). The microscopic source is not restricted to a scalar deposited charge. It can be supplied by a species-resolved deposition-response operator \(K\). The final intended extension appends a structural solve and feeds the resulting displacement back into the electrical and microscopic problems.

The complete conceptual loop is

\[
\boxed{
\mathbf X^{(n)}
\rightarrow
\mathbf V^{(n)}
\rightarrow
\mathbf E_{\rm bg}^{(n)}
\rightarrow
K[\mathbf E_{\rm bg}^{(n)},\mathbf X^{(n)}]
\rightarrow
\mathbf I_{\rm dep}^{(n)}
\rightarrow
\text{EQS advance}
\rightarrow
\mathbf E^{(n+1)}
\rightarrow
\mathbf f_{\rm mech}
\rightarrow
\mathbf u^{(n+1)}
\rightarrow
\mathbf X^{(n+1)}.
}
\]

This architecture is intended explicitly for spatially heterogeneous MRPCs under sustained irradiation.

---

## 2. First generalization: from planar layered analytic response to heterogeneous numerical EQS

The classical Riegler-Lippmann treatment is a strong exact/semi-analytic reference for ideal planar, stratified RPC geometries. Its Green-function machinery exploits translational symmetry parallel to the electrodes and a material structure that can be represented as parallel layers.

The appropriate publication statement is **not** that the Maxwell physics of Riegler-Lippmann fails in heterogeneous media. The underlying physics remains valid. The limitation is that the elegant analytic response construction relies on the symmetry of the layered geometry.

The present model retains the same electroquasistatic Maxwell physics but permits

\[
\epsilon=\epsilon(\mathbf r),
\qquad
\sigma=\sigma(\mathbf r),
\]

with explicit gas, glass, spacer, finite spacer conductivity, multiple floating internal plates, arbitrary spacer placement, and later deformed geometries.

Thus the macroscopic generalization is

\[
\boxed{
\text{planar layered analytic Green response}
\longrightarrow
\text{numerical distributed heterogeneous EQS}.
}
\]

The planar Riegler-Lippmann problem should therefore be presented as a **validation limit**, not as an obsolete competing theory.

Far from geometric perturbations,

\[
\epsilon(x,z)\rightarrow\epsilon(z),
\qquad
\sigma(x,z)\rightarrow\sigma(z),
\]

and the heterogeneous numerical solution should converge to the classical layered result.

A useful publication phrasing is:

> The classical Riegler-Lippmann formalism provides an exact electroquasistatic treatment of deposited-charge relaxation in ideal planar, stratified RPC geometries. The present framework retains the same underlying Maxwell physics but replaces the geometry-specific analytic response by a numerical heterogeneous EQS formulation, permitting spatially varying material properties, multigap structures and explicit spacer geometries.

---

## 3. Second generalization: from local scalar \(q(E)\) to a microscopic deposition-response operator

The current local closure has the structure

\[
\boxed{
j=\Phi q_{\rm dep}(E).}
\]

This is useful and remains the correct simplest baseline. However, near a spacer or other heterogeneous material boundary, a single scalar charge is insufficient to specify the physical source seen by the slow Maxwell problem.

For one incident particle entering at exact position \(x_0\), define the continuum species-resolved deposition kernel

\[
\boxed{
\kappa^{(\alpha)}(s\mid x_0;\mathbf E_{\rm bg})
=
\left\langle
\frac{dQ_{\rm dep}^{(\alpha)}}{dA_s}(s)
\;\middle|\;
 x_0,\mathbf E_{\rm bg}
\right\rangle,
}
\]

with

\[
[\kappa]={\rm C\,m^{-2}\,particle^{-1}}.
\]

For source bin \(i\), area \(A_i\), and receiving surface bin \(j\), area \(A_j^{\rm surf}\),

\[
\boxed{
K^{(\alpha)}_{ji}
=
\frac{1}{A_i}
\int_{A_i}
\left[
\frac{1}{A_j^{\rm surf}}
\int_{A_j^{\rm surf}}
\kappa^{(\alpha)}(s\mid x_0;\mathbf E_{\rm bg})\,dA_s
\right]
dA_0,
}
\]

so

\[
\boxed{[K^{(\alpha)}_{ji}]={\rm C\,m^{-2}\,particle^{-1}}.}
\]

The receiver area is divided out so that \(K\) represents deposited surface-charge density and remains well behaved under receiver-mesh refinement. The source factor \(1/A_i\) averages incident positions within the source bin; the source-bin width must **not** be divided out again later.

For source-bin flux \(\Phi_i\),

\[
R_i=\Phi_iA_i,
\]

and

\[
\boxed{
j_j^{(\alpha)}=\sum_i\Phi_iA_iK^{(\alpha)}_{ji}}
\]

or equivalently

\[
\boxed{
I_j^{(\alpha)}
=A_j^{\rm surf}
\sum_i\Phi_iA_iK^{(\alpha)}_{ji}.
}
\]

After signed species summation and projection to the electrical degrees of freedom,

\[
\mathbf I_{\rm dep}
\]

enters directly on the right-hand side of the EQS equation.

The local scalar closure is recovered as the diagonal limit

\[
\boxed{
K_{ji}
\rightarrow
\frac{q_{\rm dep}(E_i)}{A_j^{\rm surf}}\delta_{ji}.
}
\]

This gives a controlled hierarchy:

\[
\boxed{
q(E)\delta_{ji}
\rightarrow
\text{finite-spread toy }K
\rightarrow
\text{microscopic species-resolved }K[\mathbf E].
}
\]

---

## 4. Microscopic event definition and operator splitting

One microscopic event is **one incident particle crossing one gas column**, not one artificial independent seed electron.

For slow state \(n\), freeze

\[
\mathbf E_{\rm bg}^{(n)}=-\nabla V(\mathbf r,t_n).
\]

Then for each microscopic event:

1. generate the full primary-cluster pattern along the incident track;
2. evolve all clusters together;
3. include their common avalanche space-charge field where the microscopic method permits it;
4. track electrons, positive ions and negative ions where relevant;
5. record real signed charge terminating on glass, spacer and other receiving surfaces.

The microscopic field is

\[
\boxed{
\mathbf E_{\rm micro}
=
\mathbf E_{\rm bg}^{(n)}+\mathbf E_{\rm SC}.
}
\]

A minimal endpoint record is

\[
(\alpha,q,x_{\rm end},y_{\rm end},z_{\rm end},t_{\rm end},{\rm boundaryID}).
\]

The coupling variable is **actual deposited carrier charge**, not Ramo/weighting-field induced readout charge and not simply the instantaneous charge contained in an avalanche.

The intended mean high-rate operator splitting is

\[
\boxed{
\text{freeze }\mathbf E
\rightarrow
\text{simulate many complete microscopic events}
\rightarrow
\text{estimate }K[\mathbf E]
\rightarrow
\text{convert }K\text{ to mean deposited current}
\rightarrow
\text{advance EQS}
\rightarrow
\text{new }\mathbf E.
}
\]

The EQS state is **not** updated after every microscopic avalanche in the mean model.

The intended timescale ordering is

\[
\boxed{
\tau_e<\tau_i\ll\Delta t_{\rm local}<\tau_{\rm EQS},
}
\]

within the regime where independent microscopic events remain a defensible approximation.

A possible overlap diagnostic is

\[
\Lambda_\epsilon
=
\Phi\int_0^\infty A_\epsilon(t)\,dt,
\qquad
P_{\rm interference}=1-e^{-\Lambda_\epsilon}.
\]

If inter-event microscopic space-charge overlap becomes appreciable, the independent-event \(K\) closure must be revised.

---

## 5. Multigap and spacer-specific structure of \(K\)

For a multigap detector the natural indexing is

\[
i=(g,x_i),
\qquad
j=(S,x_j),
\]

so that

\[
\boxed{
K_{(S,x_j),(g,x_i)}^{(\alpha)}
}
\]

retains source gap, receiving physical surface, lateral coordinate and species.

This permits separate deposition onto upper/lower glass faces, shared internal glass plates, spacer surfaces, and other material boundaries.

A useful decomposition is

\[
\boxed{K=K_{\rm bulk}+\Delta K_{\rm geometry},}
\]

or specifically

\[
\Delta K_{\rm spacer}=K_{\rm spacer}-K_{\rm bulk}.
\]

This gives a microscopic definition of spacer influence rather than defining spacer effects only through static field perturbations.

Useful observables include

\[
P_{\rm spacer}^{(\alpha)}(i)
=
\frac{
\sum_{j\in\rm spacer}A_jK_{ji}^{(\alpha)}
}{
\sum_jA_jK_{ji}^{(\alpha)}
},
\]

with charge-sign conventions handled explicitly, and deposition centroids such as

\[
\bar x_{\rm dep}^{(\alpha)}(i)
=
\frac{\sum_jx_jA_jK_{ji}^{(\alpha)}}{\sum_jA_jK_{ji}^{(\alpha)}}.
\]

Far from spacers one may exploit approximate translational invariance,

\[
K^{(\alpha)}_{ji}
\approx
K_{\rm bulk}^{(\alpha)}(x_j-x_i),
\]

while source/receiver meshes and Monte Carlo statistics can be refined adaptively near spacer perturbations.

---

## 6. Application hierarchy and scientific target

The intended application progression is

\[
\boxed{
\begin{array}{lll}
\text{planar single-gap RPC} &\Rightarrow& K\text{ approximately homogeneous/local},\\
\text{MRPC} &\Rightarrow& K\text{ gap/surface structured},\\
\text{MRPC + spacers} &\Rightarrow& K\text{ spatially heterogeneous/nonlocal},\\
\text{high-rate MRPC + spacers} &\Rightarrow& K=K[\mathbf E(t)]\text{ coupled back to EQS}.
\end{array}
}
\]

At high rate the central feedback is

\[
\boxed{
\text{geometry}
\rightarrow
\mathbf E(x,z,t)
\rightarrow
K[\mathbf E]
\rightarrow
j_{\rm dep}(x,z,t)
\rightarrow
\mathbf E(x,z,t+\Delta t).
}
\]

This is why arbitrary heterogeneous geometry and the microscopic deposition operator are complementary rather than competing extensions.

---

## 7. Electromechanical extension and structural stability under irradiation

The electrical calculation is deliberately designed so that the slow loop can continue naturally into structural mechanics.

After an EQS state is obtained, the local field and detector state can be used to construct the mechanical loading problem, including as appropriate:

- assembly preload and stack compression;
- pressure differences;
- gravity;
- spacer contact forces and contact constraints;
- glass bending/membrane stresses;
- frame/support boundary conditions;
- Maxwell/electromechanical tractions from the local field.

For a quasi-static structural solve,

\[
\boxed{
\mathbf K_{\rm mech}(\mathbf u)\mathbf u
=
\mathbf f_{\rm ordinary}
+
\mathbf f_{\rm EM}(\mathbf E).
}
\]

Then

\[
\mathbf X^{(n+1)}=\mathbf X_0+\mathbf u^{(n+1)},
\]

and the electrical geometry/material map is rebuilt or deformed consistently.

The resulting coupled fixed-point loop is

\[
\boxed{
\mathbf X^{(k)}
\rightarrow
\text{EQS / deposition solve}
\rightarrow
\mathbf E^{(k)}
\rightarrow
\text{mechanical loads}
\rightarrow
\mathbf u^{(k+1)}
\rightarrow
\mathbf X^{(k+1)}
}
\]

until electrical and structural convergence criteria are satisfied.

### Why this is a distinct scientific target

For heterogeneous MRPCs, spacer layout is simultaneously an electrical and structural design variable.

Aligned spacers may correlate electrical perturbations across gaps but can behave mechanically like through-stack support columns. Staggered layouts can reduce electrical alignment while changing unsupported spans and glass bending conditions.

The high-rate problem therefore becomes a design competition between

\[
\boxed{
\text{rate capability / field uniformity}
\quad\text{and}\quad
\text{structural stability / gap preservation}.
}
\]

The intended novelty is **not** that RPC mechanics has never been simulated. The defensible novelty target is a good structural simulation embedded in the high-rate heterogeneous MRPC loop, allowing the stability/robustness of different multigap spacer configurations to be tested under irradiation and allowing deformation to feed back into the field and microscopic deposition response.

A literature-qualified claim is therefore:

> The framework is intended to couple heterogeneous multigap electroquasistatic rate evolution and microscopic deposition to structural deformation, enabling irradiation-dependent stability studies of realistic spacer configurations with geometry feedback.

Before publication, the novelty claim must be re-checked against the latest RPC/MRPC electromechanical literature.

Key structural observables should include

- maximum glass displacement;
- RMS and maximum gap-thickness variation;
- minimum local gas gap;
- glass stress maxima;
- spacer/contact stresses;
- changes in local reduced field caused by deformation;
- changes in \(K\) or deposited-current patterns caused by deformation;
- coupled fixed-point convergence or loss of convergence as a possible stability diagnostic.

The detailed mechanics plan is maintained in `MULTIPHYSICS_EQS_MECHANICAL_COUPLING.md`.

---

## 8. Spacer geometry observations already established in the project

The disk-spacer/fishing-line comparison uses equal gap obstruction in the vertical direction, with fishing-line diameter equal to the disk-spacer thickness/gap dimension.

The current qualitative conclusions are:

- the disk spacer produces a broad blocked-gap / suppressed-field region;
- the fishing line produces a narrower lateral perturbation;
- the circular fishing-line profile can create stronger local field concentration close to the line/glass contact region;
- the exact peak near tangent contact is mesh/contact-model sensitive;
- finite contact width, rounding, deformation and full 3D contact geometry may be required before interpreting the numerical peak quantitatively.

High local electric field alone should not be used to overclaim detector noise or aging. Surface conduction, adsorption, gas exchange, chemistry and material condition may also matter.

These spacer-field observations motivate both the microscopic \(K\) calculation and the mechanical/contact extension.

---

## 9. Defensible novelty structure

The project has several independent but coupled novelty axes.

### 9.1 Macroscopic geometry generalization

\[
\boxed{
\text{ideal planar stratified analytic response}
\rightarrow
\text{arbitrary heterogeneous numerical EQS}.
}
\]

### 9.2 Microscopic source generalization

\[
\boxed{
\text{scalar/local }q_{\rm dep}(E)
\rightarrow
\text{species-resolved source-to-receiver }K_{ji}^{(\alpha)}[\mathbf E].
}
\]

### 9.3 Application generalization

The target is not only a classical single-gap RPC far from spacers, but multigap detectors, different spacer topologies/alignment patterns, and explicitly high-rate operation.

### 9.4 Electromechanical generalization

The slow electrical iteration can be followed by a structural solve and geometry update, giving an irradiation-dependent electromechanical stability calculation for heterogeneous MRPC configurations.

### 9.5 Conservative novelty wording

Do **not** claim:

- first surface-charging simulation;
- first Garfield-to-field-solver coupling;
- first response matrix in detector simulation;
- first mechanical simulation of an RPC;
- first ever high-rate RPC model.

The stronger narrow claim to test in the literature is the assembly of these ingredients into one architecture:

\[
\boxed{
\text{heterogeneous multigap geometry}
+
\text{distributed transient EQS}
+
\text{field-dependent species-resolved deposition operator}
+
\text{high-rate feedback}
+
\text{structural deformation with geometry feedback}.
}
\]

For the microscopic component, a cautiously stated candidate claim remains:

> To our knowledge, no published gaseous-detector simulation has been identified that explicitly defines and uses a field-dependent, species-resolved source-to-receiver deposition operator \(K_{ji}^{(\alpha)}\), normalized as deposited surface-charge density per incident particle, and contracts it with arbitrary incident flux to obtain impressed source current for a separate distributed EQS model.

This wording should only be used after a final literature review including journal papers, proceedings, theses and available code.

---

## 10. Relation to closest prior art

Several nearby approaches must be acknowledged clearly.

- **Riegler/Lippmann:** deposited charge \(\rightarrow\) exact planar layered electrodynamic response. Strong analytic validation limit, but not a source-to-deposition operator for arbitrary heterogeneous geometry.
- **GEM/THGEM charging-up simulations:** microscopic electron/ion endpoints and dielectric surface charging are already established. Some work also uses surface-charge-to-field response matrices. These are close precedents but conceptually different from retaining a reusable incident-source-to-receiver deposition operator \(K\).
- **Modern stochastic RPC models:** can model deposited-charge distributions and voltage statistics more richly than a deterministic mean \(q(E)\), but generally retain a scalar/local deposited-charge closure rather than a species-resolved destination map conditioned on source position.
- **RPC mechanical/spacer studies:** establish that spacer layout, plate deformation and field geometry have been studied. The novelty target is the complete coupling to high-rate heterogeneous EQS and microscopic deposition, not mechanics alone.

The project should therefore be positioned as a **generalization and integration**, not as a replacement of all previous methods.

---

## 11. Completed Lippmann-Riegler Fig. 3b validation

The first publication-grade high-rate benchmark is now archived under `docs/publication/reference_data/`.

The benchmark uses the classical timing-RPC configuration

\[
b=0.3\ \mathrm{mm},
\qquad
E_0=100\ \mathrm{kV/cm},
\qquad
V_{\rm gap}=3\ \mathrm{kV},
\]

\[
\rho=10^{12}\ \Omega\,\mathrm{cm},
\qquad
a_{\rm resistive,total}=3\ \mathrm{mm}.
\]

The historical geometry contains one 3 mm resistive plate and one ideal electrode. The present one-gap solver uses two resistive plates, so the stationary benchmark is represented by two 1.5 mm resistive plates. This preserves the total resistance-area product exactly and is therefore equivalent for the stationary DC field sag. No dedicated one-resistive-plate geometry is required for this validation.

### 11.1 Constant avalanche charge

For

\[
q_{\rm av}=3\ \mathrm{pC},
\]

the exact DC relation is

\[
\boxed{
\delta_E[\%]
=-0.03\,\Phi[\mathrm{Hz/cm^2}].
}
\]

The EQS solver reproduces this relation to numerical precision. The digitized Lippmann-Riegler Monte Carlo means lie very close to the same DC line.

This establishes the clean planar stationary limit

\[
\boxed{
\langle E\rangle_{\rm discrete\ MC}
\simeq
E_{\rm DC}
=
E_{\rm present\ EQS}.
}
\]

### 11.2 Field-dependent avalanche charge

The 0.3 mm microscopic charge-vs-field curve from Lippmann & Riegler (2004), Fig. 11a, has been digitized and archived together with the 0.1 and 0.2 mm curves.

The microscopic timing-RPC data are interpreted with the reduced-field pressure mapping

\[
\boxed{
E_{970}=E_{1013}\frac{970}{1013}
}
\]

before interpolation.

The resulting self-consistent closure

\[
E
\rightarrow
q_{\rm av}(E)
\rightarrow
j=\Phi q_{\rm av}(E)
\rightarrow
E
\]

reproduces the nonlinear Fig. 3b trend with an RMS discrepancy of approximately

\[
\boxed{0.326\ \text{percentage points}}
\]

relative to the digitized Monte Carlo symbols.

The validation figure now contains three clearly separated layers:

1. Lippmann-Riegler Monte Carlo symbols;
2. the Riegler DC Eq. 6 reference lines;
3. the present EQS results.

For both constant \(q\) and the pressure-mapped \(q(E)\) closure, the present homogeneous stationary EQS calculation lies on the corresponding DC solution to numerical precision. The remaining discrepancy with the published MC points is therefore associated with historical microscopic-input/interpolation/statistical reconstruction rather than a failure of the stationary EQS solver.

The relevant files are:

- `reference_data/lippmann_riegler_2004_fig11a_digitized.csv`;
- `reference_data/lippmann_riegler_fig11a_reference.md`;
- `reference_data/lippmann_riegler_fig3b_reference_points.csv`;
- `reference_data/lippmann_riegler_fig3b_validation.csv`;
- `reference_data/lippmann_riegler_fig3b_validation.svg`;
- `reference_data/lippmann_riegler_fig3b_validation.md`;
- `scripts/validation/plot_lippmann_riegler_fig3b.py`;
- `tests/test_lippmann_riegler_fig3b_validation.py`.

This benchmark is a permanent regression test.

---

## 12. Validation roadmap after Fig. 3b

Validation should proceed from quantities that isolate one physical layer to quantities that mix many layers.

### Priority A: static homogeneous electrostatics

A simple planar reference such as the published COMSOL/neBEM RPC field profiles can test material interfaces and static field assembly independently of rate loading.

### Priority B: heterogeneous spacer electrostatics

Published button-spacer or related RPC spacer calculations with independently reported COMSOL/neBEM field profiles are strong tests of the heterogeneous field solver.

For the present 2D model, comparisons to genuinely 3D spacer geometries must be labelled as cross-sectional/qualitative unless the geometry is made equivalent.

### Priority C: modern MRPC spacer geometry

Fishline-versus-pad MRPC field studies are particularly relevant to the current application. Useful comparison quantities include local reduced-field maps, field enhancement factors and lateral perturbation lengths.

### Priority D: stochastic field fluctuations

Riegler-Lippmann field-fluctuation distributions are valuable once the model includes event-level stochastic deposition. The deterministic mean-current EQS model should not be expected to reproduce their RMS distributions.

### Priority E: stationary voltage distributions and stochastic rate models

Modern stochastic RPC calculations can provide benchmarks for \(P(V_{\rm gap})\), voltage variance and other distribution-level quantities after a stochastic source layer is implemented.

### Priority F: end-to-end detector performance

Efficiency and timing versus flux should be treated as late-stage benchmarks because they mix primary ionization, avalanche multiplication, space charge, deposition, field recovery, induced signal formation and electronics.

### Point-charge transient note

The exact Riegler point-charge transient remains scientifically useful as an analytic reference for the passive relaxation physics. However, the present validation programme does **not** require introducing a dedicated one-resistive-plate benchmark geometry solely for that test. The completed stationary Fig. 3b validation already uses the electrically equivalent two-plate representation appropriate to the current solver architecture.

---

## 13. Future statistical and temporal extensions of \(K\)

The mean matrix \(K\) is a mean-loading closure. It does not contain all information about event fluctuations or rare deposits.

Possible extensions include

\[
p(\mathbf Q_{\rm dep}\mid i,E)
\]

or covariance information when voltage/field fluctuations become relevant.

A static integrated \(K\) also discards the detailed deposition-time distribution. If ion-arrival timing matters on the slow-step scale, one can generalize to

\[
K_{ji}^{(\alpha)}(\tau).
\]

These are future extensions, not requirements for the first mean high-rate implementation.

---

## 14. General operator interpretation

The continuum source operator can be written as

\[
\boxed{
\mathcal K_{\mathbf E}:\Phi(\xi)\mapsto j_{\rm dep}^{(\alpha)}(s),
}
\]

with

\[
\boxed{
 j_{\rm dep}^{(\alpha)}(s)
=
\int
\Phi(\xi)
\kappa^{(\alpha)}(s\mid\xi;\mathbf E_{\rm bg})
\,d\xi.
}
\]

For the current normal-incidence problem, \(\xi=x_0\). More generally,

\[
\xi=(x_0,y_0,\theta,\phi,E_{\rm particle},\text{particle species},\ldots).
\]

This makes clear that the deposition matrix is a discretization of a physical conditional-response operator rather than an arbitrary numerical matrix.

The same conceptual architecture may eventually be useful beyond RPC/MRPC systems for gaseous detectors in which microscopic avalanches deposit charge on slowly responding resistive or dielectric boundaries, but such broader application claims should be kept secondary to the present MRPC validation programme.

---

## 15. Preferred publication narrative

A strong manuscript progression is:

1. **Classical planar limit:** establish that the numerical EQS model reproduces the known DC/high-rate result.
2. **Controlled symmetry breaking:** introduce explicit heterogeneous spacer geometry and compare with independent electrostatic references.
3. **Multigap structure:** demonstrate that different gaps/surfaces see different heterogeneous material environments that cannot be represented by one global 1D layered stack.
4. **Microscopic source generalization:** move from local \(q(E)\) to finite-spread and then microscopic \(K\).
5. **High-rate feedback:** demonstrate \(E\leftrightarrow K\) coupling under irradiation.
6. **Spacer design comparison:** aligned/staggered, disk/fishing-line/pad or other realistic configurations.
7. **Electromechanical extension:** compute structural displacement from the irradiated electrical state and feed geometry changes back, testing the stability of heterogeneous MRPC configurations under irradiation.

This sequence makes the classical planar theory an anchor rather than an adversary and makes each new physical layer independently testable.

---

## 16. Canonical one-paragraph positioning statement

> We develop a multiscale framework for high-rate resistive gaseous detectors in which microscopic avalanche transport is coarse-grained into a field-dependent, species-resolved deposition-response operator that maps incident-particle phase space onto real charge deposited on detector material surfaces. The resulting impressed interface current drives a distributed electroquasistatic model with spatially varying conductivity and permittivity, allowing multigap structures and explicit heterogeneous spacer geometries beyond the ideal planar layered limit of classical analytic treatments. The planar single-gap RPC is retained as a validation limit. The slow architecture is further designed to couple naturally to structural mechanics, so that irradiation-dependent electric fields generate mechanical loads, detector displacements update the geometry, and the electrical/microscopic problem can be iterated. This enables a unified study of rate capability, spacer-induced deposition and field perturbations, and the structural stability of heterogeneous MRPC configurations under sustained irradiation.

---

## 17. Links to detailed project notes

The authoritative detailed notes remain:

- `EQS_AND_DEPOSITION_MATRIX_FORMALISM.md` for Maxwell/EQS and the mathematical definition of \(K\);
- `MICROSCOPIC_K_GENERATION_PLAN.md` for microscopic construction of \(K\);
- `HIGH_RATE_AVALANCHE_MODELING_SUMMARY.md` for the rate-model literature synthesis;
- `MULTIPHYSICS_EQS_MECHANICAL_COUPLING.md` for the structural coupling plan;
- `SPACER_ALIGNMENT_RATE_MECHANICS_LITERATURE_REVIEW.md` for the spacer/mechanics literature;
- `INTRODUCTION_REMARKS_TIMESCALE_SEPARATION_AND_AVALANCHE_OVERLAP.md` for the event-timescale argument;
- `INTRODUCTION_REMARKS_COARSE_GRAINED_SURFACE_DEPOSITION.md` for the slow-frame deposition picture;
- `reference_data/lippmann_riegler_fig3b_validation.md` for the completed classical high-rate validation.

This document is the publication-level map connecting those pieces.
