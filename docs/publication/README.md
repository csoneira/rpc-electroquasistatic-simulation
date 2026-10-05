# Publication-related discussions

This directory collects literature analysis, modelling arguments, transcript material, validation references, and manuscript-oriented remarks that are directly relevant to a potential publication based on the MRPC spacer/high-rate field project.

## Documents

- [PUBLICATION_POSITIONING_VALIDATION_AND_MULTIPHYSICS_ROADMAP.md](PUBLICATION_POSITIONING_VALIDATION_AND_MULTIPHYSICS_ROADMAP.md)  
  **Publication-level map of the complete project.** Consolidates the scientific thesis developed in the discussion: numerical heterogeneous EQS as the generalization of the classical planar layered limit; the species-resolved deposition-response operator \(K\); the single-gap → multigap → spacer → high-rate application hierarchy; the completed Lippmann–Riegler Fig. 3b validation; the remaining validation ladder; and the final electromechanical loop in which the irradiated EQS state drives structural displacements, the geometry is updated, and the electrical/microscopic problem is iterated. It records irradiation-dependent structural stability of heterogeneous MRPC configurations as an explicit research target and novelty axis.

- [HIGH_RATE_AVALANCHE_MODELING_CONVERSATION_TRANSCRIPT.md](HIGH_RATE_AVALANCHE_MODELING_CONVERSATION_TRANSCRIPT.md)  
  Earlier verbatim discussion tracing the high-rate RPC/MRPC literature, avalanche modelling, the original \(Q(E)\) closure problem, the comparison with the present EQS model, and the critique of Lippmann and Liu/Wang. Later refinements are consolidated in the summary, formalism note, and publication roadmap rather than continuously appended to this transcript.

- [HIGH_RATE_AVALANCHE_MODELING_SUMMARY.md](HIGH_RATE_AVALANCHE_MODELING_SUMMARY.md)  
  Publication-oriented synthesis and principal conclusions from the high-rate/avalanche discussion, updated to use the species-resolved deposition matrix \(K\) as the preferred microscopic closure.

- [EQS_AND_DEPOSITION_MATRIX_FORMALISM.md](EQS_AND_DEPOSITION_MATRIX_FORMALISM.md)  
  **Canonical formalism note.** Derives charge conservation from the full Maxwell equations, states the electroquasistatic approximation carefully, derives the strong and weak forms and the nodal system \(\mathbf C\dot{\mathbf V}+\mathbf G\mathbf V=\mathbf I_{\rm dep}\), explains deposition as an impressed internal-interface current rather than bulk conductivity, and defines the mesh-robust \(K\) normalization and its direct assembly into the EQS right-hand side.

- [MICROSCOPIC_K_GENERATION_PLAN.md](MICROSCOPIC_K_GENERATION_PLAN.md)  
  Practical plan for building \(K\) from microscopic simulations: one incident particle with correlated primary clusters, species-resolved carrier endpoints, TrackHeed/Geant4/Magboltz/Garfield++/PIC roles, source/receiver mesh separation, adaptive Monte Carlo, bulk translational reuse, slow-step response reuse, offline interpolation, spacer-hit diagnostics, source-angle generalization, a finite-spread species-resolved toy \(K\) for intermediate validation, and the final validation strategy.

- [MULTIPHYSICS_EQS_MECHANICAL_COUPLING.md](MULTIPHYSICS_EQS_MECHANICAL_COUPLING.md)  
  **Canonical electromechanical extension note.** Appends a structural solve to the high-rate EQS loop: field-dependent mechanical/electrostatic loads produce glass/spacer displacements, the geometry is updated, and the EQS/microscopic deposition problem is iterated on the deformed configuration. It records the proposed hierarchy from one-way structural post-processing to fully two-way high-rate EQS–mechanics coupling and the literature-qualified novelty of testing the structural stability/robustness of heterogeneous multigap spacer configurations under irradiation with geometry feedback.

- [SPACER_ALIGNMENT_RATE_MECHANICS_LITERATURE_REVIEW.md](SPACER_ALIGNMENT_RATE_MECHANICS_LITERATURE_REVIEW.md)  
  Literature review connecting spacer alignment/staggering, local fields, high-rate behaviour, finite conductivity, and mechanical deformation. It establishes important precedents for spacer-layout mechanics while identifying the complete transient high-rate electromechanical MRPC coupling as the stronger open combination to test.

- [INTRODUCTION_REMARKS_TIMESCALE_SEPARATION_AND_AVALANCHE_OVERLAP.md](INTRODUCTION_REMARKS_TIMESCALE_SEPARATION_AND_AVALANCHE_OVERLAP.md)  
  **Marked specifically for the Introduction.** Contains the Maxwell-relaxation estimate and Poisson overlap toy model, now extended to include the positive-ion clearing time as well as the electron-avalanche time. This is the core quantitative justification for freezing the macroscopic EQS state during a complete microscopic electron/ion event and treating successive incident particles sequentially over the relevant rate range.

- [INTRODUCTION_REMARKS_COARSE_GRAINED_SURFACE_DEPOSITION.md](INTRODUCTION_REMARKS_COARSE_GRAINED_SURFACE_DEPOSITION.md)  
  **Marked specifically for the Introduction.** Develops the slow-frame or “blink” picture: the microscopic avalanche is fully resolved only in the fast model, while the slow EQS model sees the event through the species-resolved charge deposited on glass and spacer surfaces. It also fixes the preferred deposition-matrix convention: \(K_{ji}^{(\alpha)}\) is receiving-surface charge density per incident particle (physical units \(\mathrm{C/m^2/particle}\)); source-bin area enters through the incident rate \(R_i=\Phi_iA_i\), not as an additional normalization of \(K\).

## Reference data and validation

The [`reference_data/`](reference_data/) directory contains digitized literature data and publication-oriented validation material that should be kept under version control.

In particular:

- [`reference_data/lippmann_riegler_fig11a_reference.md`](reference_data/lippmann_riegler_fig11a_reference.md) archives the 0.1, 0.2 and 0.3 mm timing-RPC average-charge curves from Lippmann & Riegler (2004), including the pressure/reduced-field convention used for the 0.3 mm high-rate benchmark.
- [`reference_data/lippmann_riegler_fig3b_validation.md`](reference_data/lippmann_riegler_fig3b_validation.md) is the canonical validation of the present EQS model against the constant-\(q\) and field-dependent-\(q\) cases of Lippmann, Riegler & Kalweit (2006), Fig. 3b. It records the full three-way comparison between the published Monte Carlo means, the DC Eq. 6 reference, and the present EQS solution.
- [`reference_data/lippmann_riegler_fig3b_validation.svg`](reference_data/lippmann_riegler_fig3b_validation.svg) places both validation cases on the same axes, with the original DC reference lines, the digitized Monte Carlo symbols, and the present EQS markers.
- `tests/test_lippmann_riegler_fig3b_validation.py` makes the benchmark a permanent numerical regression test, including the requirement that the planar stationary EQS solution collapse to the corresponding DC model.

## Organization convention

Documents whose title begins with **INTRODUCTION_REMARKS_** are intended to preserve arguments, toy calculations, caveats, or physical motivations that are likely to appear in the Introduction or early modelling section of a future paper.

The publication roadmap is the single high-level map. More detailed derivations and implementation notes remain in the specialized documents linked above.
