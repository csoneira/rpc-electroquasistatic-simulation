# Article completion checklist

This list tracks work that cannot be completed from the present manuscript and archived material alone. No simulation was run and no simulation source or configuration was changed while this list was prepared.

## Completed in the current manuscript pass

- [x] State the contribution as a globally coupled, spatially heterogeneous multigap EQS state, with charge deposition acting on shared floating electrodes.
- [x] Distinguish the implemented local mean-charge closures from the matrix source-to-receiver formulation and from an external microscopic provider that has not yet been integrated.
- [x] Correct the description of the archived three-gap result: it uses the tabulated field-dependent Lippmann--Riegler mean-charge closure. The separate five-gap aligned--staggered result remains described as a fixed-source sensitivity study.
- [x] Give the source-to-receiver assembly and units explicitly, and qualify what is and is not implemented for field-dependent external kernels.
- [x] Replace unsupported precision for the finite-chamber residual with a statement that defers interpretation to numerical-error evidence; use the detailed canonical-LUT Fig. 3b RMS (0.346 pp, rounded to 0.35 pp) in the article.
- [x] Relabel the results section to distinguish numerical verification from experimental comparisons, and add draft keywords.
- [x] Audit provenance and interpretation of the archived three-gap and five-gap results. The fixed-time endpoint, unweighted nonuniform-mesh statistics, stale historical driver paths, and RMS discrepancy are recorded in [`results_provenance_audit.md`](results_provenance_audit.md).

## Blocking scientific work

### 0. Confirm the article's main claim

- [ ] Preserve the intended detector-physics headline: staggered spacers can perturb electrode charge relaxation and produce a strongly nonuniform field at high rate. The current 2D fixed-source maps motivate this result but do not yet establish it quantitatively. The global EQS and deposition-matrix treatment is the enabling method; substantiate the headline with width-weighted metrics, field-dependent charge feedback, uncertainty/convergence studies, and a finite-geometry 3D comparison before making a design recommendation.

### 1. Reconcile the archived results before retaining quantitative claims

- [ ] Re-run/re-analyze the three-gap case only after the simulation work in progress is ready. The historical case is fixed at 120 s and its CSV per-gap means are unweighted over a locally refined x mesh; its endpoint fields are not retained in the status-data directory. Generate width-weighted means/percentiles and preserve enough raw output to reproduce them. Establish time-step and mesh convergence rather than interpreting a small final accepted-step change as equilibrium.
- [x] Select the canonical-LUT planar RMS result for the article: the detailed Fig. 3b validation record and CSV give 0.346 percentage points, reported as 0.35 percentage points. The older 5 October status report's 0.326 value is documented as a historical discrepancy, not substituted into the current result.
- [ ] Identify which earlier source/reconstruction produced the historical 0.326 percentage-point status value, then mark that dated status report as superseded or document its input version.
- [ ] Recompute and report the finite-chamber-to-planar difference with its units, mesh and solver tolerances, and a meaningful convergence estimate. Do not interpret the archived `7.70e-5` percentage-point residual as physical accuracy without this evidence.
- [x] Keep the two archived five-gap source branches distinct. [`08_dfh_anchor_provenance.json`](../publication/mariana_presentation_results/08_dfh_anchor_provenance.json) documents the 0.46 pC-per-gap sensitivity anchor; [`08_dfh_provenance.json`](../publication/mariana_presentation_results/08_dfh_provenance.json) is the separate approximately `4.01e-6 pC` constant-charge Lippmann--Riegler-matched branch. The current draft identifies the 0.46 pC branch and does not mix them.
- [ ] Recompute aligned/staggered spatial fractions, percentiles and gap-availability statistics using physical dual-width weights. The existing `08_dfh_anchor_layout_metrics.csv` uses unweighted mesh-point statistics on a nonuniform x mesh; do not quote those values as spatial percentages until corrected. Retain the stationary solve result as a qualitative map-based sensitivity illustration meanwhile.
- [ ] Treat the separate five-gap field-dependent histories as transients unless their equilibrium criterion is verified. Those histories end at 100 s with nonzero final-step changes. The fixed-source aligned/staggered comparison in this draft is instead a direct stationary solve.
- [ ] Record the source version, configuration hash, mesh, code revision, stop condition, and analysis version for every result retained in the article. The older `paper_scheme_saved_nov23.tex` is an editorial archive, not a source of verified numbers by itself.
- [ ] Define the deposited-charge convention unambiguously for every closure: mean per incident particle or per avalanche, per gap or per detector, charge assigned to each receiving surface, sign convention, and whether the measured mean is conditional on a detected event. Confirm that the flux normalization and 2D extrusion depth produce the stated current units.

### 2. Support the novelty claim with a focused literature comparison

- [x] Complete a focused comparison of the most relevant classical, numerical, rate-effect and MRPC-performance precedents. The findings and access limits are recorded in [`literature_comparison.md`](literature_comparison.md).
- [x] Add a comparison across model objective, electrical-state representation, geometry, irradiation/source treatment, charge feedback, and the boundary of the present claim.
- [x] Revise the Introduction to acknowledge Liu et al.'s multigap irradiated performance simulation explicitly and distinguish that objective from the global heterogeneous EQS state claimed here. No absolute priority claim is made.
- [ ] Obtain and inspect the full Liu et al. (2021) paper and the original Ammosov et al. (1997) article before making equation-level or detailed implementation comparisons. Publisher access was unavailable during the current audit; the precise differences remain an open check.
- [ ] Before submission, extend the search to any newly published or less-indexed work and reassess the novelty wording; this audit is focused, not systematic, and cannot establish an absolute first claim.
- [ ] Verify the current Elsevier Guide for Authors at submission time. The current publisher scope page explicitly includes new simulation codes and analysis tools and warns that simulation-only papers still need sufficient originality and validation: <https://shop.elsevier.com/journals/nuclear-instruments-and-methods-in-physics-research-section-a-accelerators-spectrometers-detectors-and-associated-equipment/0168-9002>.

### 3. Demonstrate what the deposition matrix enables

- [x] Keep the matrix formulation framed as a formal architecture and an extensibility point, not as an exercised external-microphysics capability. The current manuscript does not show an external microscopic source provider in operation.
- [ ] For a stronger software claim, implement and document an adapter for a representative microscopic source-to-receiver result after the simulation architecture work is complete. Demonstrate its units, source and receiver indexing, signed charge balance, receiver-area integration, and assembly into nodal `I_dep`.
- [ ] If the kernel depends on the evolving field, return or calculate the corresponding source Jacobian and verify the implicit solve. A static `K` example alone does not establish field-dependent microscopic coupling.
- [ ] Compare one nonlocal kernel calculation with the existing local closure under matched conditions, so the paper shows what information the matrix representation adds scientifically.

### 4. Establish numerical and physical robustness

- [ ] Perform mesh and time-step convergence studies for the passive transient, the planar field-dependent case, and the three-gap irradiated case. Report observables such as per-gap field percentiles, integrated currents, and time histories rather than relying on maps or contact maxima alone.
- [ ] Compare a matched 2D calculation with a 3D configuration invariant in the suppressed direction. Keep this as a dimensionality/implementation check; it does not validate finite-width spacer arrays.
- [ ] For the aligned--staggered question, compare both layouts with the same constant source and the same field-dependent closure. Keep all geometry and numerical settings matched, and report how the conclusion changes with source model and material-property uncertainty.
- [ ] Before making a DFH design claim, use the actual detector geometry and a charge closure justified for its gas and operating point. A converged finite 3D calculation is required for finite disk spacers; a 2D section cannot establish the full lateral current paths.
- [ ] Define and justify any field-acceptability threshold against detector performance. The present 95% nominal-field cut is a descriptive analysis choice, not an independently validated efficiency or timing threshold.
- [ ] Include global charge/current-balance residuals and verify behavior at zero or very small material conductivity, nonuniform meshes, and spacer/contact boundaries.

### 5. Improve comparisons and figures

- [ ] Present the three-gap field-dependent calculation with the geometry and mesh, shared-scale field maps at the stated rates, and gap-resolved width-weighted field and deposited-charge summaries. Identify the local mean-charge closure and pressure mapping in the caption or adjacent text.
- [ ] For passive turn-on, show commanded HV(t) and representative electrode and gap voltage histories alongside the potential snapshots. State the equilibrium criterion and distinguish the ideal prescribed terminal voltage from the detector response.
- [ ] For the planar LUT comparison, show source digitization points, stored `q(E,P,g)` data, and the production interpolation/extrapolation on the same axes. Label the 0.35 percentage-point RMS as reconstruction difference from the digitized rate-dependent means, not a solver discrepancy.
- [ ] For Carboni, label the comparison as qualitative because its irradiation coordinate is not calibrated to the model flux. For the ALICE comparison, show uncertainties, identify the fitted anchor and held-out condition, and state the voltage correction and charge-conversion convention.
- [ ] Replace or supplement the five-gap maps with a converged, reproducible aligned--staggered comparison. Use identical color scales, visible geometry and mesh, gap-resolved width-weighted distributions and integrated metrics. Include the same calibrated field-dependent closure for both layouts. Do not imply a 3D result from a middle cut.
- [ ] Add a GUI screenshot only if the public software interface remains a material part of the paper's contribution. Use the release version and make the configuration and geometry/mesh preview legible.
- [ ] Make sure every plotted quantity has units, every comparison has a stated source and uncertainty, and all figures are readable in grayscale and at journal column width.

### 6. Submission and reproducibility package

- [ ] Fill in the author list, affiliations, corresponding-author details, funding and acknowledgements, competing-interest statement, and any other declarations required by the current Guide for Authors. Do not invent missing metadata.
- [ ] Confirm whether the current journal workflow requests separate highlights, keywords, graphical abstract, or data/code statements, and prepare those files as required.
- [ ] Provide a versioned software release with a clear licence and a persistent archive/DOI, or arrange reviewer access if the repository remains private. Include the exact configurations, charge-closure tables, and analysis needed to reproduce at least the paper's main figures.
- [ ] Once the scientific content and figures are stable, compile the manuscript and inspect the final PDF for missing references, figure quality, line overflow, and layout. This was intentionally not done in the current pass.
