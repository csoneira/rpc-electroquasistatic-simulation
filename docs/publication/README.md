# Publication-related discussions

This directory collects literature analysis, modelling arguments, transcript material, validation references, status material, and manuscript-oriented remarks that are directly relevant to the MRPC spacer/high-rate field project.

## Current project-status material

- [PROJECT_STATUS_FOR_MARIANA_PETRIS.md](PROJECT_STATUS_FOR_MARIANA_PETRIS.md)  
  **Complete project-status document prepared for discussion with Mariana Petris at IFIN.** Follows the development from the original no-avalanche staggered-disk EQS calculation, through fishing-line geometry and deposited-current loading, to the fast/slow multiscale interpretation, the deposition-response operator K, and the planned electromechanical geometry-feedback loop. The Lippmann–Riegler comparison must be read with the current validation distinction: the stationary planar EQS/DC electrodynamics is validated independently, while the public Fig. 11a microscopic charge curves define a reconstructed source whose exact correspondence to the unpublished effective 2006 rate closure remains a separate question.

- [PROJECT_STATUS_PRESENTATION_FOR_MARIANA_PETRIS.md](PROJECT_STATUS_PRESENTATION_FOR_MARIANA_PETRIS.md)  
  **Short figure-led presentation version.** Organized as slide-like Markdown sections separated by `---`. It presents the Lippmann–Riegler benchmark in two layers: source reconstruction versus stationary EQS electrodynamics, followed separately by the Exact-Riegler-geometry → Expanded-Riegler bulk-limit demonstration. The primary field-dependent validation source is now the same canonical `lippmann_riegler_qEg_lut` used by the production solver.

- [CANONICAL_IRRADIATION_RATE_CASES.md](CANONICAL_IRRADIATION_RATE_CASES.md)  
  **Canonical rate ladder for future studies.** Defines the explicit no-avalanche limit, the repo cosmic reference, 300 Hz/cm2 as the Riegler–Lippmann bridge point, 50 kHz/cm2 as the CBM Inner ToF project design-study point, and 1 MHz/cm2 as an extreme future-experiment extrapolation/stress test. The corresponding prepared scan catalog is `../../configs/canonical_irradiation_scans.json`.

- [PUBLICATION_POSITIONING_VALIDATION_AND_MULTIPHYSICS_ROADMAP.md](PUBLICATION_POSITIONING_VALIDATION_AND_MULTIPHYSICS_ROADMAP.md)  
  **Publication-level map of the complete project.** Consolidates the scientific thesis developed in the discussion: numerical heterogeneous EQS as the generalization of the classical planar layered limit; the species-resolved deposition-response operator K; the single-gap → multigap → spacer → high-rate application hierarchy; the Lippmann–Riegler validation hierarchy; the remaining validation ladder; and the final electromechanical loop in which the irradiated EQS state drives structural displacements, the geometry is updated, and the electrical/microscopic problem is iterated. The current Fig. 3b treatment explicitly separates exact EQS/DC agreement for a specified source from the residual uncertainty in reconstructing the historical field-dependent avalanche-charge prescription.

## Detailed technical documents

- [HIGH_RATE_AVALANCHE_MODELING_CONVERSATION_TRANSCRIPT.md](HIGH_RATE_AVALANCHE_MODELING_CONVERSATION_TRANSCRIPT.md)  
  Earlier verbatim discussion tracing the high-rate RPC/MRPC literature, avalanche modelling, the original Q(E) closure problem, the comparison with the present EQS model, and the critique of Lippmann and Liu/Wang. Later refinements are consolidated in the summary, formalism note, and publication roadmap rather than continuously appended to this transcript.

- [HIGH_RATE_AVALANCHE_MODELING_SUMMARY.md](HIGH_RATE_AVALANCHE_MODELING_SUMMARY.md)  
  Publication-oriented synthesis and principal conclusions from the high-rate/avalanche discussion, updated to use the species-resolved deposition matrix K as the preferred microscopic closure.

- [EQS_AND_DEPOSITION_MATRIX_FORMALISM.md](EQS_AND_DEPOSITION_MATRIX_FORMALISM.md)  
  **Canonical formalism note.** Derives charge conservation from the full Maxwell equations, states the electroquasistatic approximation carefully, derives the strong and weak forms and the nodal system, explains deposition as an impressed internal-interface current rather than bulk conductivity, and defines the mesh-robust K normalization and its direct assembly into the EQS right-hand side.

- [MICROSCOPIC_K_GENERATION_PLAN.md](MICROSCOPIC_K_GENERATION_PLAN.md)  
  Practical plan for building K from microscopic simulations: one incident particle with correlated primary clusters, species-resolved carrier endpoints, TrackHeed/Geant4/Magboltz/Garfield++/PIC roles, source/receiver mesh separation, adaptive Monte Carlo, bulk translational reuse, slow-step response reuse, offline interpolation, spacer-hit diagnostics, source-angle generalization, a finite-spread species-resolved toy K for intermediate validation, and the final validation strategy. For discharge stability, the intended extension is that the same frozen-field fast calculation may additionally provide a local reproduction/stability observable `R_fast`; this classifies whether avalanche operation is subcritical or supercritical but is not itself a new slow dynamical state.

- [STATIONARY_TOWNSEND_FEEDBACK_COMPARISON.md](STATIONARY_TOWNSEND_FEEDBACK_COMPARISON.md)  
  **Canonical scope note for discharge stability versus slow EQS dynamics.** Compares an ideal metallic PPC with a Pestov-like resistive chamber using the reduced reproduction law `R(E)=gamma_eff[q_LR(E)/e-1]`. It records the central multiscale modelling decision: detailed streamer/spark development is fast microscopic physics and remains outside the slow EQS solver, but detecting loss of avalanche stability is in scope through an effectively instantaneous fast constitutive/stability closure. The slow solver remains `C dV/dt + G V = I_dep` and determines whether resistive voltage drop and surface charging keep or return the detector to `R_fast<=1`. The note also explains why an avalanche-activity ODE is optional for transient discharge-growth studies rather than fundamental to the stationary stability criterion.

- [MULTIPHYSICS_EQS_MECHANICAL_COUPLING.md](MULTIPHYSICS_EQS_MECHANICAL_COUPLING.md)  
  **Canonical electromechanical extension note.** Appends a structural solve to the high-rate EQS loop: field-dependent mechanical/electrostatic loads produce glass/spacer displacements, the geometry is updated, and the EQS/microscopic deposition problem is iterated on the deformed configuration. It records the proposed hierarchy from one-way structural post-processing to fully two-way high-rate EQS–mechanics coupling and the literature-qualified novelty of testing the structural stability/robustness of heterogeneous multigap spacer configurations under irradiation with geometry feedback.

- [SPACER_ALIGNMENT_RATE_MECHANICS_LITERATURE_REVIEW.md](SPACER_ALIGNMENT_RATE_MECHANICS_LITERATURE_REVIEW.md)  
  Literature review connecting spacer alignment/staggering, local fields, high-rate behaviour, finite conductivity, and mechanical deformation. It establishes important precedents for spacer-layout mechanics while identifying the complete transient high-rate electromechanical MRPC coupling as the stronger open combination to test.

- [INTRODUCTION_REMARKS_TIMESCALE_SEPARATION_AND_AVALANCHE_OVERLAP.md](INTRODUCTION_REMARKS_TIMESCALE_SEPARATION_AND_AVALANCHE_OVERLAP.md)  
  **Marked specifically for the Introduction.** Contains the Maxwell-relaxation estimate and Poisson overlap toy model, extended to include the positive-ion clearing time as well as the electron-avalanche time. This is the core quantitative justification for freezing the macroscopic EQS state during a complete microscopic electron/ion event and treating successive incident particles sequentially over the relevant rate range.

- [INTRODUCTION_REMARKS_COARSE_GRAINED_SURFACE_DEPOSITION.md](INTRODUCTION_REMARKS_COARSE_GRAINED_SURFACE_DEPOSITION.md)  
  **Marked specifically for the Introduction.** Develops the slow-frame or “blink” picture: the microscopic avalanche is fully resolved only in the fast model, while the slow EQS model sees the event through the species-resolved charge deposited on glass and spacer surfaces. It also fixes the preferred deposition-matrix convention and source/receiver normalization.

## Canonical irradiation cases

The project has an explicit `zero` deposited-charge closure in `src/mrpc_sim/rate_loading.py`. This gives the source-free/no-avalanche limit directly: q(E)=0 and therefore the impressed deposition current vanishes identically.

Prepared configuration files:

- `../../configs/no_avalanche_limit.json` — explicit passive/no-avalanche closure;
- `../../configs/canonical_irradiation_scans.json` — prepared standard rate ladder at 0, 0.013, 300, 50,000 and 1,000,000 Hz/cm2.

The 1 MHz/cm2 point is intentionally an extrapolation/stress test for heterogeneous detector studies and must not be interpreted as quantitatively validated merely because the numerical EQS solver can be evaluated there.

## Status demonstration: Lippmann-like q(E) inside a staggered MRPC

The project-status documents include a deliberately illustrative three-gap demonstration that takes an archived pressure-mapped 0.3 mm Lippmann–Riegler `q(E)` reconstruction out of the planar benchmark geometry and places it inside a staggered heterogeneous MRPC.

Reproducibility files:

- `../../configs/lippmann_like_staggered_mrpc_demo.json` — three-gap 0.3 mm demonstration geometry and numerical settings;
- `../../scripts/validation/run_lippmann_like_staggered_mrpc_demo.py` — runs the archived demonstration and writes numerical outputs;
- [`status_data/lippmann_like_staggered_mrpc_equilibrium_metrics.csv`](status_data/lippmann_like_staggered_mrpc_equilibrium_metrics.csv) — archived per-gap equilibrium metrics;
- [`status_data/README.md`](status_data/README.md) — assumptions and interpretation limits;
- [`status_figures/mrpc_staggered_effective_field_map_300.svg`](status_figures/mrpc_staggered_effective_field_map_300.svg) and [`status_figures/mrpc_staggered_effective_field_map_10000.svg`](status_figures/mrpc_staggered_effective_field_map_10000.svg) — compact equilibrium field maps;
- [`status_figures/mrpc_staggered_gap_profiles_300.svg`](status_figures/mrpc_staggered_gap_profiles_300.svg) and [`status_figures/mrpc_staggered_gap_profiles_10000.svg`](status_figures/mrpc_staggered_gap_profiles_10000.svg) — lateral effective-field profiles;
- [`status_figures/mrpc_staggered_rate_summary.svg`](status_figures/mrpc_staggered_rate_summary.svg) — gap-by-gap comparison of the two archived demonstration rates.

The 10 kHz/cm2 result is retained as an existing historical demonstration. The new canonical high-rate project point for future scans is 50 kHz/cm2, as documented in `CANONICAL_IRRADIATION_RATE_CASES.md`.

This demonstration is explicitly not a calibrated prediction for one specific built chamber. It is a bridge between a literature-based microscopic source reconstruction and the heterogeneous multigap application domain.

## Reference data and validation

The [`reference_data/`](reference_data/) directory contains digitized literature data and publication-oriented validation material that should be kept under version control.

In particular:

- [`reference_data/exact_and_expanded_riegler.md`](reference_data/exact_and_expanded_riegler.md) defines the two-case geometry benchmark hierarchy. **Exact-Riegler geometry** uses the actual stationary historical stack: one 3 mm resistive plate, 0.3 mm gas gap and ideal opposite electrode. **Expanded-Riegler geometry** embeds that same stack in a 100 mm finite detector with side closures, two internal spacers and an inset HV coating. Both now use the canonical production `lippmann_riegler_qEg_lut`; the expanded chamber center recovers the planar bulk field to better than about 0.0001% at 3 kV across the canonical rate cases. This is a geometry/EQS transfer test, not an independent microscopic-source validation.
- [`reference_data/lippmann_riegler_fig11a_reference.md`](reference_data/lippmann_riegler_fig11a_reference.md) archives the 0.1, 0.2 and 0.3 mm timing-RPC average-charge curves from Lippmann & Riegler (2004), including the pressure/reduced-field convention used in the repository reconstruction.
- [`reference_data/lippmann_riegler_fig3b_validation.md`](reference_data/lippmann_riegler_fig3b_validation.md) is the canonical transparent Fig. 3b validation note. Its primary field-dependent reconstruction is the production `lippmann_riegler_qEg_lut`, using monotone PCHIP interpolation in `log10(q)` and recovering every native Fig. 11a point exactly. The note separates (i) the stationary EQS/DC solver check, (ii) the effective mean avalanche charge implied by the digitized published Fig. 3b means through Eq. 6, and (iii) the independently reconstructed microscopic source. The older direct piecewise-linear interpolation remains only as an audit diagnostic.
- [`reference_data/lippmann_riegler_validation_conclusion.md`](reference_data/lippmann_riegler_validation_conclusion.md) records the final accepted validation scope and manuscript-ready claim: the heterogeneous EQS formulation is validated against the stationary planar Lippmann–Riegler mean-field limit for an identical avalanche-charge closure, while reproduction of the unpublished historical microscopic source prescription and event-by-event Monte Carlo fluctuations is explicitly outside that claim.
- [`reference_data/lippmann_riegler_fig3b_validation.svg`](reference_data/lippmann_riegler_fig3b_validation.svg) is the two-panel validation figure. The upper panel compares field reduction; the lower panel compares the effective mean charge implied by the literature points with the effective charge generated by the canonical LUT. Present EQS points lie on the corresponding LUT-based DC fixed point to numerical precision.
- [`reference_data/expanded_center_on_lippmann_riegler_validation.md`](reference_data/expanded_center_on_lippmann_riegler_validation.md) documents the finite-detector center comparison explicitly as a geometry-transfer test using the same canonical LUT in the planar and finite calculations.
- [`reference_data/lippmann_riegler_rate_asymptotics.md`](reference_data/lippmann_riegler_rate_asymptotics.md) studies the strong quasi-asymptotic field floor produced by the Lippmann–Riegler source reconstruction over many decades of irradiation rate and marks the lower-field boundary of the microscopic input.
- [`reference_data/lippmann_riegler_hv_reaction_currents.md`](reference_data/lippmann_riegler_hv_reaction_currents.md) derives and validates the external top/bottom HV-source currents strictly as Dirichlet reaction currents of the same EQS equations, including backward-Euler displacement current, sign verification, current conservation, an independent boundary-flux check, transient diagnostics, and the current-vs-rate quasi-plateau.
- [`reference_data/lippmann_riegler_HV_rate_scan.md`](reference_data/lippmann_riegler_HV_rate_scan.md) extends that result to a two-dimensional scan in applied gap voltage and irradiation rate, using `I_mean = (|I_plus| + |I_minus|)/2` as the compact plotted observable while preserving the signed reactions in the numerical output.
- [`reference_data/lippmann_riegler_Imean_vs_HV_by_rate.svg`](reference_data/lippmann_riegler_Imean_vs_HV_by_rate.svg) is the presentation-ready joint HV/rate current figure now used in the Mariana Petris slides.
- [`reference_data/lippmann_riegler_HV_rate_scan_key_points.csv`](reference_data/lippmann_riegler_HV_rate_scan_key_points.csv) archives representative numerical points from the joint scan.
- `../../scripts/validation/scan_lippmann_riegler_hv_current.py` reproduces the dense current-vs-rate loop and retains accepted-step current history.
- `../../scripts/validation/scan_lippmann_riegler_hv_rate_grid.py` reproduces the joint HV/rate stationary scan using the production EQS matrices and the full Dirichlet-reaction diagnostic.
- `../../tests/test_hv_reaction_currents.py` verifies the reaction-current sign convention and agreement with a directly reconstructed finite-volume boundary flux.
- `../../tests/test_lippmann_riegler_fig3b_validation.py` makes the field benchmark a permanent regression test while explicitly separating solver validation from source-reconstruction diagnostics. It verifies the canonical LUT against the native Fig. 11a points, checks LUT-based EQS against an independent Eq. 6 fixed point, retains the old linear interpolation as an auditable comparison, and verifies compatibility point by point by feeding the literature-implied effective mean charge into the stationary EQS solver.

## Organization convention

Documents whose title begins with **INTRODUCTION_REMARKS_** are intended to preserve arguments, toy calculations, caveats, or physical motivations that are likely to appear in the Introduction or early modelling section of a future paper.

The publication roadmap is the single high-level scientific map. The Mariana Petris status documents are the current communication package. Detailed derivations and implementation notes remain in the specialized documents linked above.
