# Publication-related discussions

This directory collects literature analysis, modelling arguments, transcript material, validation references, status material, and manuscript-oriented remarks that are directly relevant to the MRPC spacer/high-rate field project.

## Current project-status material

- [PROJECT_STATUS_FOR_MARIANA_PETRIS.md](PROJECT_STATUS_FOR_MARIANA_PETRIS.md)  
  **Complete project-status document prepared for discussion with Mariana Petris at IFIN.** Follows the development from the original no-avalanche staggered-disk EQS calculation, through fishing-line geometry and deposited-current loading, to the fast/slow multiscale interpretation, the deposition-response operator K, and the planned electromechanical geometry-feedback loop. It includes a three-gap staggered-spacer high-rate demonstration using the validated Lippmann–Riegler q(E) closure and deliberately ends with the planar validation benchmark.

- [PROJECT_STATUS_PRESENTATION_FOR_MARIANA_PETRIS.md](PROJECT_STATUS_PRESENTATION_FOR_MARIANA_PETRIS.md)  
  **Short figure-led presentation version.** Organized as slide-like Markdown sections separated by `---`. It deliberately avoids Mermaid and LaTeX/rich-display syntax so GitHub rendering is robust. The presentation now includes the joint HV/rate source-current operating map and the Exact-Riegler → Expanded-Riegler bulk-limit demonstration before the final classical validation figure.

- [CANONICAL_IRRADIATION_RATE_CASES.md](CANONICAL_IRRADIATION_RATE_CASES.md)  
  **Canonical rate ladder for future studies.** Defines the explicit no-avalanche limit, the repo cosmic reference, 300 Hz/cm2 as the Riegler–Lippmann bridge point, 50 kHz/cm2 as the CBM Inner ToF project design-study point, and 1 MHz/cm2 as an extreme future-experiment extrapolation/stress test. The corresponding prepared scan catalog is `../../configs/canonical_irradiation_scans.json`.

- [PUBLICATION_POSITIONING_VALIDATION_AND_MULTIPHYSICS_ROADMAP.md](PUBLICATION_POSITIONING_VALIDATION_AND_MULTIPHYSICS_ROADMAP.md)  
  **Publication-level map of the complete project.** Consolidates the scientific thesis developed in the discussion: numerical heterogeneous EQS as the generalization of the classical planar layered limit; the species-resolved deposition-response operator K; the single-gap → multigap → spacer → high-rate application hierarchy; the completed Lippmann–Riegler Fig. 3b validation; the remaining validation ladder; and the final electromechanical loop in which the irradiated EQS state drives structural displacements, the geometry is updated, and the electrical/microscopic problem is iterated. It records irradiation-dependent structural stability of heterogeneous MRPC configurations as an explicit research target and novelty axis.

## Detailed technical documents

- [HIGH_RATE_AVALANCHE_MODELING_CONVERSATION_TRANSCRIPT.md](HIGH_RATE_AVALANCHE_MODELING_CONVERSATION_TRANSCRIPT.md)  
  Earlier verbatim discussion tracing the high-rate RPC/MRPC literature, avalanche modelling, the original Q(E) closure problem, the comparison with the present EQS model, and the critique of Lippmann and Liu/Wang. Later refinements are consolidated in the summary, formalism note, and publication roadmap rather than continuously appended to this transcript.

- [HIGH_RATE_AVALANCHE_MODELING_SUMMARY.md](HIGH_RATE_AVALANCHE_MODELING_SUMMARY.md)  
  Publication-oriented synthesis and principal conclusions from the high-rate/avalanche discussion, updated to use the species-resolved deposition matrix K as the preferred microscopic closure.

- [EQS_AND_DEPOSITION_MATRIX_FORMALISM.md](EQS_AND_DEPOSITION_MATRIX_FORMALISM.md)  
  **Canonical formalism note.** Derives charge conservation from the full Maxwell equations, states the electroquasistatic approximation carefully, derives the strong and weak forms and the nodal system, explains deposition as an impressed internal-interface current rather than bulk conductivity, and defines the mesh-robust K normalization and its direct assembly into the EQS right-hand side.

- [MICROSCOPIC_K_GENERATION_PLAN.md](MICROSCOPIC_K_GENERATION_PLAN.md)  
  Practical plan for building K from microscopic simulations: one incident particle with correlated primary clusters, species-resolved carrier endpoints, TrackHeed/Geant4/Magboltz/Garfield++/PIC roles, source/receiver mesh separation, adaptive Monte Carlo, bulk translational reuse, slow-step response reuse, offline interpolation, spacer-hit diagnostics, source-angle generalization, a finite-spread species-resolved toy K for intermediate validation, and the final validation strategy.

- [MULTIPHYSICS_EQS_MECHANICAL_COUPLING.md](MULTIPHYSICS_EQS_MECHANICAL_COUPLING.md)  
  **Canonical electromechanical extension note.** Appends a structural solve to the high-rate EQS loop: field-dependent mechanical/electrostatic loads produce glass/spacer displacements, the geometry is updated, and the EQS/microscopic deposition problem is iterated on the deformed configuration. It records the proposed hierarchy from one-way structural post-processing to fully two-way high-rate EQS–mechanics coupling and the literature-qualified novelty of testing the structural stability/robustness of heterogeneous multigap spacer configurations under irradiation with geometry feedback.

- [SPACER_ALIGNMENT_RATE_MECHANICS_LITERATURE_REVIEW.md](SPACER_ALIGNMENT_RATE_MECHANICS_LITERATURE_REVIEW.md)  
  Literature review connecting spacer alignment/staggering, local fields, high-rate behaviour, finite conductivity, and mechanical deformation. It establishes important precedents for spacer-layout mechanics while identifying the complete transient high-rate electromechanical MRPC coupling as the stronger open combination to test.

- [INTRODUCTION_REMARKS_TIMESCALE_SEPARATION_AND_AVALANCHE_OVERLAP.md](INTRODUCTION_REMARKS_TIMESCALE_SEPARATION_AND_AVALANCHE_OVERLAP.md)  
  **Marked specifically for the Introduction.** Contains the Maxwell-relaxation estimate and Poisson overlap toy model, extended to include the positive-ion clearing time as well as the electron-avalanche time. This is the core quantitative justification for freezing the macroscopic EQS state during a complete microscopic electron/ion event and treating successive incident particles sequentially over the relevant rate range.

- [INTRODUCTION_REMARKS_COARSE_GRAINED_SURFACE_DEPOSITION.md](INTRODUCTION_REMARKS_COARSE_GRAINED_SURFACE_DEPOSITION.md)  
  **Marked specifically for the Introduction.** Develops the slow-frame or “blink” picture: the microscopic avalanche is fully resolved only in the fast model, while the slow EQS model sees the event through the species-resolved charge deposited on glass and spacer surfaces. It also fixes the preferred deposition-matrix convention and source/receiver normalization.

## Canonical irradiation cases

The project now has an explicit `zero` deposited-charge closure in `src/mrpc_sim/rate_loading.py`. This gives the source-free/no-avalanche limit directly: q(E)=0 and therefore the impressed deposition current vanishes identically.

Prepared configuration files:

- `../../configs/no_avalanche_limit.json` — explicit passive/no-avalanche closure;
- `../../configs/canonical_irradiation_scans.json` — prepared standard rate ladder at 0, 0.013, 300, 50,000 and 1,000,000 Hz/cm2.

The 1 MHz/cm2 point is intentionally an extrapolation/stress test for heterogeneous detector studies and must not be interpreted as quantitatively validated merely because the numerical EQS solver can be evaluated there.

## Status demonstration: Lippmann-like q(E) inside a staggered MRPC

The project-status documents include a deliberately illustrative three-gap demonstration that takes the validated 0.3 mm Lippmann–Riegler q(E) closure out of its planar validation geometry and places it inside a staggered heterogeneous MRPC.

Reproducibility files:

- `../../configs/lippmann_like_staggered_mrpc_demo.json` — three-gap 0.3 mm demonstration geometry and numerical settings;
- `../../scripts/validation/run_lippmann_like_staggered_mrpc_demo.py` — injects the archived pressure-mapped Lippmann–Riegler q(E), runs the archived 300 Hz/cm2 and 10 kHz/cm2 demonstration points, and writes numerical outputs;
- [`status_data/lippmann_like_staggered_mrpc_equilibrium_metrics.csv`](status_data/lippmann_like_staggered_mrpc_equilibrium_metrics.csv) — archived per-gap equilibrium metrics;
- [`status_data/README.md`](status_data/README.md) — assumptions and interpretation limits;
- [`status_figures/mrpc_staggered_effective_field_map_300.svg`](status_figures/mrpc_staggered_effective_field_map_300.svg) and [`status_figures/mrpc_staggered_effective_field_map_10000.svg`](status_figures/mrpc_staggered_effective_field_map_10000.svg) — compact equilibrium field maps;
- [`status_figures/mrpc_staggered_gap_profiles_300.svg`](status_figures/mrpc_staggered_gap_profiles_300.svg) and [`status_figures/mrpc_staggered_gap_profiles_10000.svg`](status_figures/mrpc_staggered_gap_profiles_10000.svg) — lateral effective-field profiles;
- [`status_figures/mrpc_staggered_rate_summary.svg`](status_figures/mrpc_staggered_rate_summary.svg) — gap-by-gap comparison of the two archived demonstration rates.

The 10 kHz/cm2 result is retained as an existing historical demonstration. The new canonical high-rate project point for future scans is 50 kHz/cm2, as documented in `CANONICAL_IRRADIATION_RATE_CASES.md`.

This demonstration is explicitly not a calibrated prediction for one specific built chamber. It is a bridge between the validated planar microscopic closure and the heterogeneous multigap application domain.

## Reference data and validation

The [`reference_data/`](reference_data/) directory contains digitized literature data and publication-oriented validation material that should be kept under version control.

In particular:

- [`reference_data/exact_and_expanded_riegler.md`](reference_data/exact_and_expanded_riegler.md) defines the new two-case benchmark hierarchy. **Exact Riegler** uses the actual stationary historical stack — one 3 mm resistive plate, 0.3 mm gas gap and ideal opposite electrode. **Expanded Riegler** embeds that same stack in a 100 mm finite detector with side closures, two internal spacers and an inset HV coating. The expanded chamber center recovers the Exact-Riegler bulk field to better than about 0.0001% at 3 kV across the canonical rate cases. The geometry figures and center reduced-field comparison are stored beside the note, and `../../scripts/validation/run_exact_and_expanded_riegler.py` regenerates the center-field scan.
- [`reference_data/lippmann_riegler_fig11a_reference.md`](reference_data/lippmann_riegler_fig11a_reference.md) archives the 0.1, 0.2 and 0.3 mm timing-RPC average-charge curves from Lippmann & Riegler (2004), including the pressure/reduced-field convention used for the 0.3 mm high-rate benchmark.
- [`reference_data/lippmann_riegler_fig3b_validation.md`](reference_data/lippmann_riegler_fig3b_validation.md) is the canonical validation of the present EQS model against the constant-q and field-dependent-q cases of Lippmann, Riegler & Kalweit (2006), Fig. 3b. It records the full three-way comparison between the published Monte Carlo means, the DC Eq. 6 reference, and the present EQS solution.
- [`reference_data/lippmann_riegler_fig3b_validation.svg`](reference_data/lippmann_riegler_fig3b_validation.svg) places both validation cases on the same axes, with the original DC reference lines, the digitized Monte Carlo symbols, and the present EQS markers.
- [`reference_data/lippmann_riegler_rate_asymptotics.md`](reference_data/lippmann_riegler_rate_asymptotics.md) studies the strong quasi-asymptotic field floor produced by the pressure-mapped Lippmann–Riegler q(E) closure over many decades of irradiation rate and marks the lower-field boundary of the digitized microscopic input.
- [`reference_data/lippmann_riegler_hv_reaction_currents.md`](reference_data/lippmann_riegler_hv_reaction_currents.md) derives and validates the external top/bottom HV-source currents strictly as Dirichlet reaction currents of the same EQS equations, including backward-Euler displacement current, sign verification, current conservation, an independent boundary-flux check, transient diagnostics, and the current-vs-rate quasi-plateau.
- [`reference_data/lippmann_riegler_HV_rate_scan.md`](reference_data/lippmann_riegler_HV_rate_scan.md) extends that result to a two-dimensional scan in applied gap voltage and irradiation rate, using `I_mean = (|I_plus| + |I_minus|)/2` as the compact plotted observable while preserving the signed reactions in the numerical output.
- [`reference_data/lippmann_riegler_Imean_vs_HV_by_rate.svg`](reference_data/lippmann_riegler_Imean_vs_HV_by_rate.svg) is the presentation-ready joint HV/rate current figure now used in the Mariana Petris slides.
- [`reference_data/lippmann_riegler_HV_rate_scan_key_points.csv`](reference_data/lippmann_riegler_HV_rate_scan_key_points.csv) archives representative numerical points from the joint scan.
- `../../scripts/validation/scan_lippmann_riegler_hv_current.py` reproduces the dense 700-point current-vs-rate loop and retains accepted-step current history.
- `../../scripts/validation/scan_lippmann_riegler_hv_rate_grid.py` reproduces the joint HV/rate stationary scan using the production EQS matrices and the full Dirichlet-reaction diagnostic.
- `../../tests/test_hv_reaction_currents.py` verifies the reaction-current sign convention and agreement with a directly reconstructed finite-volume boundary flux.
- `../../tests/test_lippmann_riegler_fig3b_validation.py` makes the field benchmark a permanent numerical regression test, including the requirement that the planar stationary EQS solution collapse to the corresponding DC model.

## Organization convention

Documents whose title begins with **INTRODUCTION_REMARKS_** are intended to preserve arguments, toy calculations, caveats, or physical motivations that are likely to appear in the Introduction or early modelling section of a future paper.

The publication roadmap is the single high-level scientific map. The Mariana Petris status documents are the current communication package. Detailed derivations and implementation notes remain in the specialized documents linked above.
