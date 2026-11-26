# Literature comparison and novelty boundary

**Prepared:** 23 November 2026  
**Purpose:** Record the focused literature audit supporting the current article draft. This is an analytical comparison, not a systematic review or proof of priority. It distinguishes a general multigap rate simulation from the narrower capability claimed in the draft: one spatially resolved, current-conserving EQS state for a heterogeneous multigap stack, with deposited charge coupled to that state through an explicit source-to-receiver operator.

## Executive finding

The manuscript must not suggest that RPCs have not previously been simulated under irradiation, that rate-dependent field feedback is new, or that no spatially resolved high-rate model exists. Those broad statements would be contradicted by established work, including MRPC performance simulations and recent spatial/stochastic RPC rate models.

The potentially distinct contribution is narrower: **a global nodal EQS solve over the detector stack, with shared and floating internal electrodes, material-resolved conduction and displacement currents, and an independently specified deposition map from incident/source states to physical receiving surfaces.** A field-dependent local mean-charge closure is exercised in an archived three-gap calculation. The matrix contract is a natural integration boundary for deposition data from microscopic avalanche calculations, but the manuscript must say plainly that this project has not yet imported and validated a matrix produced by an external microscopic code.

This creates two separable claims:

1. **Demonstrated capability:** the passive electrical response of a heterogeneous stack is evolved globally, and an implemented local, field-dependent mean-charge source drives an archived three-gap calculation.
2. **Extensibility claim:** the source-to-receiver matrix contract is designed to accept richer spatial or species-resolved deposition information without rewriting the EQS evolution. This is supported by the code/formalism, but its microphysics-to-EQS integration remains undemonstrated and is not a result of the present calculations.

The manuscript's novelty should be stated as a contribution to *representation and computational coupling*, not as new EQS physics, a new avalanche theory, or the first irradiation simulation of an MRPC.

## Scope and method

The comparison prioritizes primary publications and repository records closest to the claimed combination: classical RPC EQS and layered-response theory; early spatial field/current calculations; passive heterogeneous finite-element RPC modelling; RPC/MRPC rate and performance simulation; and recent spatial or stochastic voltage-response models. Where the publisher's primary full text was inaccessible, that limitation is stated instead of filling the gap with a more specific claim.

Repository sources inspected for this comparison include:

- [`paper_scheme.tex`](paper_scheme.tex) and its archived predecessor [`paper_scheme_saved_nov23.tex`](paper_scheme_saved_nov23.tex);
- the project bibliography ledger at [`2026_10_13_PUBLICATION_BIBLIOGRAPHY.md`](../publication/2026_10_13_PUBLICATION_BIBLIOGRAPHY.md);
- the derivation and coupling discussion in [`2026_10_04_PUBLICATION_EQS_AND_DEPOSITION_MATRIX_FORMALISM.md`](../publication/2026_10_04_PUBLICATION_EQS_AND_DEPOSITION_MATRIX_FORMALISM.md);
- the proposed microscopic-kernel workflow in [`2026_10_04_PUBLICATION_MICROSCOPIC_K_GENERATION_PLAN.md`](../publication/2026_10_04_PUBLICATION_MICROSCOPIC_K_GENERATION_PLAN.md);
- the current deposition contracts and implementations under `software/src/mrpc_sim/stage1_run/step_1_deposition/`.

## Comparison of the nearest work

| Work | What it establishes | Relation to this project | Boundary that must be respected |
|---|---|---|---|
| Heubrandtner and Schnizer (2002) | Quasistatic electromagnetic treatment for weakly conducting media. | Provides the physical approximation behind the slow field evolution. | The approximation itself is established theory, not this paper's novelty. |
| Ammosov, Korablev and Zaets (1997) | Three-dimensional RPC field/current calculation including surface currents, with design variants and current measurements. The available abstract/records support this summary; the original NIM A full text was not available in this audit. | Early numerical RPC field/current precedent; rules out broad “first numerical RPC field solver” language. | Do not infer from the accessible abstract that it solves an irradiated, time-dependent multigap EQS system. Its detailed scope should be checked against the original article before making finer comparisons. |
| Riegler, Lippmann and Veenhof (2003); Lippmann and Riegler (2003, 2004) | Detailed microscopic RPC avalanche, space-charge, signal and detector-response treatments. | Supplies the relevant avalanche and detector-simulation lineage; Lippmann–Riegler charge-versus-field results also inform the present closure. | It is inaccurate to say that these works “do not simulate the avalanche.” Their scope includes microscopic avalanche physics; the 2006 rate-effect calculation uses an avalanche response as input to its distinct slow charging treatment. |
| Carboni et al. (2003); Abbrescia (2004); González-Díaz et al. (2006) | Stationary rate/voltage relations and reduced or event-driven descriptions of field loss and recovery. | Establish rate-induced voltage loss and recovery as known RPC physics and provide complementary limits. | Their reduced electrical state is not the same object as a globally spatially discretized heterogeneous stack. Avoid treating reduced models as physically invalid simply because they answer a different question. |
| Lippmann, Riegler and Kalweit (2006) | Quasistatic Maxwell response of layered resistive structures to deposited avalanche charge, with rate effects calculated using charge information obtained from avalanche simulations. | Closest classical physical benchmark for deposited-charge-driven electrode response; validates a planar limit of the present model. | Do not claim the EQS response to avalanche deposition, or coupling to an externally calculated charge law in principle, as new. The distinction is geometrical/general numerical treatment and the chosen global discretization. |
| Das et al. (2022) | Three-dimensional FEM of RPC electrical properties with material and spacer detail, including passive current and transient behavior and comparisons with calculations/measurements. Their reported applications set the impressed particle-current source to zero. | Very close precedent for heterogeneous 3D passive electrical modelling. The present irradiation-driven calculation adds a deposited-current source to the global electrical state. | Do not claim that 3D heterogeneous RPC electrical modelling, spacer modelling, or passive transient response is new. The distinction concerns the irradiated coupled use, not the passive solver alone. |
| Liu et al. (2021) | A multigap RPC performance simulation at varying rates, using Geant4 for particle interaction, avalanche and signal simulation, plus a model for high-rate field establishment/recovery; the paper reports comparisons with experimental performance. | Essential counterexample to any statement that “a proper multigap irradiation simulation has not been performed” without qualification. It is a full detector-performance simulation and directly addresses irradiated MRPCs. | The present article must distinguish *detector-performance simulation* from the specific claim of globally solving one heterogeneous, spatial EQS state across all gaps with source-to-receiver deposition mapped onto shared electrical nodes. The publisher full text was not accessible in this audit, so details of Liu et al.'s internal field-recovery model remain to be checked before asserting exactly how it differs. |
| Riegler (2016) | Analytical time-dependent electric fields, weighting fields, signals and charge diffusion in detectors with resistive materials, including multilayer structures under stated geometrical assumptions. | Demonstrates the depth of established analytical layered-medium theory and reinforces the value of solving non-planar heterogeneity numerically. | The novelty is not “multiple layers” or time-dependent fields alone. State the lateral heterogeneity and globally coupled finite detector representation that motivate the numerical method. |
| Stocco and Franck (2025) | Semi-analytical stochastic distribution of gap voltage under irradiation, including a two-dimensional extension for lateral influence of localized charge, with comparison to Monte Carlo. | Recent and close prior art for spatial rate-induced voltage variation and stochastic effects. | Spatial high-rate response is not new in general. Their analyzed model geometries and voltage-statistics objective differ from the present global heterogeneous multigap nodal solve. |
| Stocco, Pulver and Franck (2025) | Piecewise-deterministic Markov description of irradiated RPC voltage/performance, including arbitrary charge spectra and voltage-conditioned charge response; applications include single-cell and spatial extensions. | Establishes that field/voltage-conditioned rate feedback is not novel by itself. | Do not claim the feedback loop (E\to q(E)\to E) as the novelty. Emphasize the heterogeneous multigap electrical state and deposition representation. |
| Spacer and detector engineering work (Jash et al.; Mao et al.; Wang et al.; Yao et al.; Sun et al.) | Spacer field distortions, effects on signal/timing, mechanical/gas-flow choices, ageing and experimental comparisons across spacer designs. | Shows that spacer field and performance consequences have substantial prior study. | The specific proposed contribution is coupling spacer-induced heterogeneity to distributed resistive relaxation and irradiation loading. The current fixed-source 2D aligned/staggered comparison is not enough for a universal design conclusion. |

### Important interpretation of Liu et al.

Liu et al. cannot be dismissed as a “test of a test” or as not simulating an MRPC under irradiation. Its stated objective is a multigap detector-performance simulation at different counting rates, and it combines particle interaction, avalanche, signal formation, and a model for internal-field establishment/recovery. The article abstract describes avalanche multiplication while considering space charge. This is directly relevant prior work. The archived `paper_scheme_saved_nov23.tex` contains a blanket characterization of the Liu avalanche model as “extremely simplified” and “non-space-charge”; that characterization is not retained in the revised manuscript because the accessible abstract contradicts its categorical wording. Any more specific criticism needs direct methodological evidence from the full paper.

The defensible distinction is one of *state representation and coupling*. The current manuscript solves the slow electrical degrees of freedom over a spatially heterogeneous stack as a single global EQS network. The implemented deposition closure supplies a mean source locally as a function of the evolving effective field. This produces a direct field-to-charge-to-field feedback in the three-gap example, but it does not calculate avalanche trajectories or event-level detector observables. The Liu article's exact internal field-recovery equations and whether any implementation has comparable global spatial coupling should be checked in the full paper before a stronger side-by-side statement is published. Until then, phrase the contrast as a difference in stated modelling objective and avoid asserting undocumented implementation details.

## What the matrix formulation contributes

The physical EQS law and the finite-volume/nodal form are not novel by themselves:

\[
\mathbf C\dot{\mathbf V}+\mathbf G\mathbf V=\mathbf I_{\rm dep}.
\]

The architectural contribution is that the irradiation source is represented independently through source states, receiver surface patches, a signed sparse deposition map, receiving areas, physical surface identities, and a mapping from receivers to EQS degrees of freedom. In the current code contract, a source flux and source area determine event rates; the kernel maps them to receiver current density; receiver area converts this to current; and only receivers assigned an EQS node alter the nodal state. This makes the slow electrical solver agnostic to whether deposition comes from a local (q(E,P,g)) law or, in a future provider, an externally generated spatial/species-resolved kernel.

That separation is scientifically useful because microphysical avalanche simulation and slow material relaxation operate on very different scales. A microscopic calculation can supply conditional charge deposition by incident source state, receiving material/surface and carrier species; the macroscopic EQS solver can then integrate the resulting current against the evolving global electrical state. This provides a clear path for combining the two levels without requiring the EQS solver to reproduce the microscopic avalanche model.

The claim must remain bounded by what is implemented. The repository has a sparse kernel contract and local/approximate kernel construction, including species components and receiver bookkeeping. It does **not** yet have a general production adapter that reads a kernel generated by an external microscopic code, nor a demonstrated coupled run using such an input. A field-dependent imported kernel also requires a consistent derivative/Jacobian in the implicit solve. Therefore, describe this as a designed extension point and mathematical/software architecture, not as completed microscopic coupling or validated microphysical prediction.

## Novelty wording recommended for the manuscript

The central contribution can be stated as follows:

> This work develops and applies a globally coupled nodal electroquasistatic treatment of the slow electrical state of a heterogeneous multigap RPC. Irradiation-induced charge is introduced through an explicit source-to-receiver deposition operator that is separate from the passive conductance and capacitance network. An implemented local, field-dependent mean-charge closure demonstrates feedback in a three-gap calculation. The operator interface is designed to accept more detailed deposition data from independent microscopic calculations, although such external-kernel coupling is not yet demonstrated here.

Follow this with a direct qualification:

> Earlier studies have simulated multigap RPC performance under irradiation and have modelled high-rate field changes using analytical, stochastic, reduced electrical, or spatially resolved formulations. The distinction claimed here is not the existence of multigap rate simulation or field feedback, but the direct global EQS representation of the heterogeneous stack and its explicit coupling to receiving-surface deposition.

Avoid “first,” “complete,” “fully realistic,” and “arbitrary geometry” unless a bounded, documented search and quantitative evidence justify those terms. “Complete stack” should mean all electrical layers/gaps represented in the stated computational geometry; it must not imply complete avalanche microphysics, all spacer-surface charge dynamics, or validated finite 3D geometry.

## Article-level consequences

1. Treat Liu et al. as a direct prior art comparison in the Introduction, not merely as one citation in a broad list.
2. Define “global multigap EQS” in operational terms: one coupled electrical state spanning all represented gaps/material layers, including floating shared plates, with deposition sources applied to identified receiving surfaces. Do not use “global” as an undefined synonym for “detailed.”
3. Separate the demonstrated local (q(E,P,g)) mean-source calculation from the future external microscopic-kernel capability in the abstract, introduction, methods and conclusion.
4. Frame the three-gap result as evidence that the framework can perform irradiated multigap EQS evolution, not as proof of general quantitative accuracy. It still needs archived-run provenance, mesh/time convergence and sensitivity analysis.
5. Frame the five-gap staggered/aligned result as a fixed-source 2D sensitivity study. It does not yet establish the article's headline claim about staggered spacers at high rate.
6. Avoid calling planar agreement with a reference using the same closure an independent validation of the closure. It is a solver/model verification plus an input-data comparison, as the current draft now says.

## Primary-source links and access notes

- Heubrandtner and Schnizer (2002), DOI: <https://doi.org/10.1016/S0168-9002(01)01799-5>.
- Ammosov, Korablev and Zaets (1997), DOI: <https://doi.org/10.1016/S0168-9002(97)00800-0>. The original publisher full text was not accessible during this pass; only bibliographic metadata and the article abstract were checked.
- Riegler, Lippmann and Veenhof (2003), DOI: <https://doi.org/10.1016/S0168-9002(03)00337-1>.
- Lippmann and Riegler (2003), DOI: <https://doi.org/10.1109/TNS.2003.814536>.
- Lippmann and Riegler (2004), DOI: <https://doi.org/10.1016/j.nima.2003.08.174>.
- Lippmann, Riegler and Kalweit (2006), DOI: <https://doi.org/10.1016/j.nuclphysbps.2006.07.037>; GSI copy: <https://web-docs.gsi.de/~lippmann/files/paper/NPhysB-2006-158-127.pdf>.
- Das et al. (2022), JINST 17 P09041, DOI: <https://doi.org/10.1088/1748-0221/17/09/P09041>; open preprint: <https://arxiv.org/abs/2204.12986>.
- Liu et al. (2021), JINST 16 P11010, DOI: <https://doi.org/10.1088/1748-0221/16/11/P11010>. The publisher full text was inaccessible in this audit; the abstract was cross-checked against bibliographic records, while detailed equation-level comparison remains open.
- Riegler (2016), JINST 11 P11002, DOI: <https://doi.org/10.1088/1748-0221/11/11/P11002>; preprint: <https://arxiv.org/abs/1602.07949>.
- Stocco and Franck (2025), J. Phys. D 58 265204, DOI: <https://doi.org/10.1088/1361-6463/ade3e9>; full text: <https://www.research-collection.ethz.ch/server/api/core/bitstreams/6a5cea3c-5afe-4f87-a16a-8213fac86f1d/content>.
- Stocco, Pulver and Franck (2025), EPJC 85 1381, DOI: <https://doi.org/10.1140/epjc/s10052-025-15105-w>.

