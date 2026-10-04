# Publication-related discussions

This directory collects literature analysis, modelling arguments, transcript material, and manuscript-oriented remarks that are directly relevant to a potential publication based on the MRPC spacer/high-rate field project.

## Documents

- [HIGH_RATE_AVALANCHE_MODELING_CONVERSATION_TRANSCRIPT.md](HIGH_RATE_AVALANCHE_MODELING_CONVERSATION_TRANSCRIPT.md)  
  Earlier verbatim discussion tracing the high-rate RPC/MRPC literature, avalanche modelling, the original \(Q(E)\) closure problem, the comparison with the present EQS model, and the critique of Lippmann and Liu/Wang. Later refinements are consolidated in the summary and canonical formalism note rather than continuously appended to this transcript.

- [HIGH_RATE_AVALANCHE_MODELING_SUMMARY.md](HIGH_RATE_AVALANCHE_MODELING_SUMMARY.md)  
  Publication-oriented synthesis and principal conclusions from the high-rate/avalanche discussion, updated to use the species-resolved deposition matrix \(K\) as the preferred microscopic closure.

- [EQS_AND_DEPOSITION_MATRIX_FORMALISM.md](EQS_AND_DEPOSITION_MATRIX_FORMALISM.md)  
  **Canonical formalism note.** Derives charge conservation from the full Maxwell equations, states the electroquasistatic approximation carefully, derives the strong and weak forms and the nodal system \(\mathbf C\dot{\mathbf V}+\mathbf G\mathbf V=\mathbf I_{\rm dep}\), explains deposition as an impressed internal-interface current rather than bulk conductivity, and defines the mesh-robust \(K\) normalization and its direct assembly into the EQS right-hand side.

- [MICROSCOPIC_K_GENERATION_PLAN.md](MICROSCOPIC_K_GENERATION_PLAN.md)  
  Practical plan for building \(K\) from microscopic simulations: one incident particle with correlated primary clusters, species-resolved carrier endpoints, TrackHeed/Geant4/Magboltz/Garfield++/PIC roles, source/receiver mesh separation, adaptive Monte Carlo, bulk translational reuse, slow-step response reuse, offline interpolation, spacer-hit diagnostics, source-angle generalization, a finite-spread species-resolved toy \(K\) for intermediate validation, and the final validation strategy.

- [SPACER_ALIGNMENT_RATE_MECHANICS_LITERATURE_REVIEW.md](SPACER_ALIGNMENT_RATE_MECHANICS_LITERATURE_REVIEW.md)  
  Literature review connecting spacer alignment/staggering, local fields, high-rate behaviour, finite conductivity, and mechanical deformation.

- [INTRODUCTION_REMARKS_TIMESCALE_SEPARATION_AND_AVALANCHE_OVERLAP.md](INTRODUCTION_REMARKS_TIMESCALE_SEPARATION_AND_AVALANCHE_OVERLAP.md)  
  **Marked specifically for the Introduction.** Contains the Maxwell-relaxation estimate and Poisson overlap toy model, now extended to include the positive-ion clearing time as well as the electron-avalanche time. This is the core quantitative justification for freezing the macroscopic EQS state during a complete microscopic electron/ion event and treating successive incident particles sequentially over the relevant rate range.

- [INTRODUCTION_REMARKS_COARSE_GRAINED_SURFACE_DEPOSITION.md](INTRODUCTION_REMARKS_COARSE_GRAINED_SURFACE_DEPOSITION.md)  
  **Marked specifically for the Introduction.** Develops the slow-frame or “blink” picture: the microscopic avalanche is fully resolved only in the fast model, while the slow EQS model sees the event through the species-resolved charge deposited on glass and spacer surfaces. It also fixes the preferred deposition-matrix convention: \(K_{ji}^{(\alpha)}\) is receiving-surface charge density per incident particle (physical units \(\mathrm{C/m^2/particle}\)); source-bin area enters through the incident rate \(R_i=\Phi_iA_i\), not as an additional normalization of \(K\).

## Organization convention

Documents whose title begins with **INTRODUCTION_REMARKS_** are intended to preserve arguments, toy calculations, caveats, or physical motivations that are likely to appear in the Introduction or early modelling section of a future paper.

More detailed derivations and implementation notes can be added separately as the publication structure develops.
