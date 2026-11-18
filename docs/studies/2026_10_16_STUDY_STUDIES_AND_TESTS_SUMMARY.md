# Summary of simulation studies, validations, and sensitivity tests

This document is a compact inventory of the scientific and numerical studies carried out in this repository up to the spacer-geometry work of October 2026. It is compiled from tracked scripts, validation notes, publication material, and stored study artifacts.

It is **not** a list of every individual `pytest` unit test. Instead, it records the distinct physical questions, validation campaigns, geometry comparisons, and numerical-sensitivity studies that were actually investigated.

## 1. Core detector-model and numerical tests

| # | Study / test | What was tested | Main conclusion / status |
|---|---|---|---|
| 1 | Reduced distributed-RC MRPC model | Three-gap detector, floating internal plates, field-dependent deposited charge, aligned vs staggered spacers | Established the first self-consistent `E -> q(E) -> j -> E` rate-loading model. High-rate float-glass cases showed the strongest field degradation. |
| 2 | Four operating corners | Low-R / high-R glass crossed with cosmic / 10 kHz cm^-2 irradiation | Cosmic cases relax close to nominal field; low-R/high-rate gives moderate sag; high-R/high-rate gives strong sag. |
| 3 | Long-time cosmic equilibrium | Extended slow cosmic cases to 10,000-50,000 s | High-rate cases are effectively stationary by a few hundred seconds, but high-R cosmic staggered cases require much longer relaxation. |
| 4 | Uniform vs nonuniform lateral mesh | Uniform fine mesh compared with static locally refined meshes | Nonuniform meshing greatly reduced cost while preserving large-scale solutions. Spacer-edge mesh artifacts were identified and corrected. |
| 5 | Finer / thinner mesh convergence | Additional edge refinement down to the dedicated thin-border tier | Large-scale conclusions were stable; idealized pointwise fields exactly at spacer/contact singularities remain mesh-sensitive. |
| 6 | Local static 2D electrostatics | `V(x,z)`, `Ex`, `Ez`, and `|E|` around disk spacers and fishing lines | Confirmed that spacer perturbations are strongly local and that curved/tangent contacts can generate sharp local enhancements. |
| 7 | Full temporal 2D x-z model | One nodal EQS model for the full gas/glass/spacer stack and the full transient | Replaced the earlier reduced-order field picture as the main comparative solver. |
| 8 | Full 16-case temporal matrix | 2 spacer shapes x 4 rate/resistivity corners x 2 layouts | Checked late-time stationarity, conservation, timestep behavior, and representative mesh convergence across the main parameter matrix. |
| 9 | PHYSICAL FAST regression | Small one-gap 300 s canonical campaign plus invariants | Used as a fast end-to-end regression of geometry, deposition, solver, conservation, and persisted outputs. |
| 10 | Finite passive leakage | Nonzero gas/spacer conductivity versus historical zero-leakage assumptions, including long-time probes | Finite leakage is now represented explicitly in the EQS conductance matrix. Long-time sensitivity is treated separately from avalanche loading. |
| 11 | Physical K receiver formulation | Explicit physical receiver surfaces, charge conservation, spacer interception, Gaussian spread, lightweight MC | Established charge-conserving deposition accounting. Spacer-intercepted charge is not silently reassigned to glass. |
| 12 | Finite-width K vs diagonal K | Local finite-width deposition kernel compared with the diagonal/zero-width approximation | Global behavior is fairly robust, but finite-width K can produce noticeable local changes near spacers; it should not be discarded for local-field studies. |
| 13 | Asymmetric ion-collection factor | Trial `f_ion < 1` source model | **Rejected** as a production model because removing positive-ion charge without an explicit outlet violates global charge conservation. |

## 2. External validation and literature benchmark studies

| # | Study / test | What was tested | Main conclusion / status |
|---|---|---|---|
| 14 | Lippmann-Riegler planar stationary limit | Production EQS versus Riegler DC Eq. 6 for constant charge and field-dependent `q(E)` | **Validated.** With the same deposited-charge closure, the EQS solver reproduces the stationary planar DC mean-field solution to numerical precision. |
| 15 | Lippmann-Riegler finite-geometry transfer | Exact planar benchmark versus finite/expanded detector geometry | The center of the finite detector recovers the planar bulk solution extremely accurately while borders/spacers remain locally resolved. |
| 16 | Lippmann-Riegler Fig. 11a `q(E,gap)` reconstruction | Digitized 0.1, 0.2, 0.3 mm source curves and production LUT | Adopted as the canonical production deposited-charge closure. Extrapolation to much larger gaps remains provisional. |
| 17 | Carboni 2003 high-rate geometry | 2 mm gas gap, two 2 mm bakelite plates, high-rate source scans | **Qualitative validation:** the model reproduces current saturation with increasing irradiation and approximate high-rate linearization of the I-V curve. No quantitative Carboni flux calibration is claimed. |
| 18 | Abbrescia 2024 ALICE STD | Independent gamma-cluster rate + measured current at two irradiation conditions | **Strong quantitative cross-validation:** a charge scale inferred at one condition predicts the other condition to about 4% in current and within about 13 V in corrected gas voltage. |
| 19 | Mondal 2022 GIF++ baseline | Digitized low-rate efficiency-vs-HV and high-rate efficiency-vs-rate | The canonical EQS reproduces the planar Ohmic voltage-drop law, but one constant deposited charge cannot reproduce the full measured efficiency-rate curve. |
| 20 | Mondal inferred effective charge | Efficiency curve inverted to an effective voltage and equivalent deposited charge | The equivalent charge decreases with decreasing field, qualitatively supporting a field-dependent `q_dep(E)` rather than constant `q`. |
| 21 | Mondal current-anchored forward prediction | Source normalized using independent measured current instead of the efficiency-rate curve | The measured current and nominal resistance are insufficient to explain the full observed efficiency loss through a simple global Ohmic field drop. Electronics/local/microscopic effects may contribute. |
| 22 | Mondal electronics-throughput diagnostic | MuCh-XYTER bandwidth / threshold / timing-window interpretation | Reinforced that the published efficiency is an electronics-level observable and should not automatically be identified with detector field alone. |

## 3. Spacer layout and detector-geometry studies

| # | Study / test | What was tested | Main conclusion / status |
|---|---|---|---|
| 23 | Generic aligned vs staggered disk spacers | Same three-gap chamber with vertically aligned or laterally staggered disks | Staggering removes the fully correlated geometrical spacer shadow, but redistributes electrical perturbations across the stack. At high rate/high resistivity it can produce substantially worse local nonuniformity than the aligned case. |
| 24 | Source-free staggered electrostatics | Passive staggered detector before irradiation | No global electrostatic instability was found; perturbations remain localized around spacers. |
| 25 | Passive HV-step relaxation | Time evolution from the instantaneous capacitive state toward the passive stationary state | The heterogeneous staggered stack relaxes consistently toward a stationary EQS solution. |
| 26 | Disk vs fishing-line spacer geometry | Rectangular profile of a disk spacer versus circular fishing-line profile | Fishing-line geometry produces sharper local fringe/contact fields. Raw tangent-contact maxima are mesh/contact-model sensitive, so percentiles/profile observables are preferred. |
| 27 | Fishing-line microgap defect | Residual ~25 um gas layer at a line/contact defect | The demonstrated microgap produced a very strong local enhancement: mean field in the microgap was about 2.48 times nominal. |
| 28 | Micron-scale fishing-line border refinement | Local post-processing reconstruction around the tangent border | Improves local spatial resolution without rerunning the whole 80 mm detector; confirms that ideal tangent-point maxima are not robust physical observables. |
| 29 | DFH/CBM representative five-gap half-stack | 170 um gaps, 0.7 mm Low-R glass, 2 mm disk spacers; aligned vs staggered; cosmic and 50 kHz cm^-2 | At cosmic rate both layouts are electrically near nominal. At 50 kHz cm^-2, the aligned constant-q anchor remains comparatively uniform, while the staggered case develops very large spatial redistribution. |
| 30 | DFH high-rate constant-charge anchor | 0.46 pC per modeled gap at 50 kHz cm^-2 | In the staggered case, 26.3% of active gap columns fall below 0.95 E0 and the active-column P5 is about 0.563 E0. This is a strong warning that geometrical staggering can carry a high-rate electrical penalty. |
| 31 | DFH source-closure sensitivity | Constant-q electrical baseline versus provisional Lippmann-Riegler `q(E,gap)` | Used to separate spacer/layout conclusions from uncertainty in the source closure. The DFH gas mixture is not claimed to be calibrated by the LR LUT. |
| 32 | Glass-resistivity rate scan | Same planar detector with several bulk resistivities | Rate-induced field loss increases strongly with resistivity. At 50 kHz cm^-2 the representative reductions ranged from about -4% for Low-R glass to about -17% at float-glass scale. |

## 4. High-rate and multiphysics exploratory studies

| # | Study / test | What was tested | Main conclusion / status |
|---|---|---|---|
| 33 | Timing-RPC flux-saturation scan (historical closure) | 250 um one-gap geometry, 100-1e9 Hz cm^-2 | With the since-removed normalized-logistic `q(E)` closure, the local far-from-spacer field **did not reach a plateau**; it continued falling up to the highest simulated decade. |
| 34 | Two-line electromechanical post-processing | Maxwell traction from the solved electric field followed by Euler-Bernoulli / Timoshenko beam models | Demonstrated a one-way electrical-to-mechanical analysis chain. Mechanical deformation is **not** fed back into the electrical geometry. |
| 35 | 250 um support-distance mechanics scan | Twelve two-line support separations from 1 to 18 mm | Quantified sensitivity of predicted glass deflection to support spacing using both beam formulations; remains an exploratory one-way mechanics model. |

## 5. Recent spacer-engineering studies

| # | Study / test | What was tested | Main conclusion / status |
|---|---|---|---|
| 36 | Trapezoidal insulating disk spacer | Standard rectangular-profile disk versus 2->1 mm and 1->2 mm tapered profiles, aligned/staggered and Low-R/high-R high-rate cases | **Essentially no effect.** The largest final local difference from the rectangular disk is of order 1e-4 percentage points, far below the rate/layout effects. Passive tapering is not promising in the current model. |
| 37 | Embedded floating conductive core | Insulating disk containing an electrically isolated conductive core; sigma = 1e-5, 1e-4, 1e-3 S/m | The core becomes essentially equipotential, but **does not improve the 300 s steady high-rate field**. Final differences from the insulating spacer are only of order 1e-4-1e-3 percentage points. |
| 38 | Conductive-core transient behavior | Same core study evaluated at intermediate times | The core can temporarily reshape/smooth the field, especially in the high-R staggered case, but the effect disappears as the detector approaches the same steady state. |
| 39 | Conductive-core conductivity convergence | Three conductivities spanning two decades | 1e-5-1e-3 S/m converge to effectively the same final physics. Increasing to 1e-3 S/m mainly adds severe numerical stiffness/cost. |

## 6. Validation/regression checkpoints

| # | Study / test | What was tested | Main conclusion / status |
|---|---|---|---|
| 40 | Post-architecture-refactor validation regression | Local rerun of architecture-boundary tests plus Riegler, Carboni, and Abbrescia validation anchors after the simulation/analysis architecture refactor | **Refactor validated.** Architecture tests passed 10/10; Riegler passed 16/16 with Eq. 6 and same-LUT DC agreement within `1e-8`; Carboni preserved saturation and high-rate linear I-V with residual/KCL/boundary-flux consistency near machine precision; Abbrescia reproduced the accepted cross-predictions (`-4.205%`, `+4.390%` current errors and `+13.261 V`, `-3.553 V` gas-voltage errors). No physics parameters were retuned. |

## 7. Main conclusions so far

1. **The EQS electrodynamics itself is well validated in the planar stationary limit.** The Lippmann-Riegler benchmark is reproduced when the same `q(E)` source closure is supplied.
2. **The macroscopic high-rate chain `flux -> deposited charge -> current -> resistive voltage loss` is experimentally credible.** Abbrescia 2024 provides the strongest independent quantitative check currently in the repository.
3. **Not every observed efficiency loss can be interpreted as pure mean-field sag.** The Mondal study is the clearest warning that electronics, local effects, microscopic physics, or in-situ material properties can matter.
4. **Spacer layout matters much more than simple passive tapering.** Staggering can reduce correlated geometrical dead area but may create severe high-rate field redistribution in multigap systems.
5. **A floating conductor inside a spacer is not enough.** It redistributes potential transiently but provides no DC charge-removal path, so it reaches essentially the same steady state as the insulating spacer.
6. **The most promising original spacer-engineering direction now is controlled electrical relaxation**, e.g. a buried core connected through a deliberately large resistance rather than a purely floating conductor. This has been proposed but is not part of the completed-study list above.
7. **Pointwise fields at idealized spacer contacts are not trustworthy design observables by themselves.** Profiles, percentiles, active-column fractions, and finite-contact models are more robust.
8. **The architecture refactor has a validated physics checkpoint.** Riegler, Carboni, and Abbrescia preserve their established conclusions after the refactor without retuning physics inputs.

## 8. Explicitly not yet completed / future studies

These should not be confused with completed results:

- external HV-source / cable-fed electrode geometry, with Dirichlet conditions moved away from the detector electrodes;
- resistively drained or symmetrically biased buried spacer core;
- dedicated surface-charge evolution on dielectric spacer surfaces;
- full 3D disk-spacer current/field transport;
- Garfield++-derived microscopic deposition/transport backend;
- configured `disk_diameter_high_rate` sensitivity scan (documented but intentionally unrun in the tracked reference state);
- fast-gas-flow positive-ion clearing idea (research concept/literature note, not yet simulated).

## 9. Useful source documents and scripts

- `README.md`
- `docs/archive/2026_10_07_HISTORY_DEVELOPMENT_NOTES.md`
- `docs/publication/2026_10_09_PUBLICATION_PRESENTATION_FOR_MARIANA_PETRIS.md`
- `docs/publication/2026_10_09_PUBLICATION_MARIANA_PRESENTATION_CAMPAIGN.md`
- `docs/publication/reference_data/2026_10_12_VALIDATION_lippmann_riegler_validation_conclusion.md`
- `docs/publication/reference_data/2026_10_12_VALIDATION_CARBONI_MECHANISM_WITH_QEG_LUT.md`
- `docs/validation/2026_10_12_VALIDATION_ABBRESCIA_2024_ALICE_STD_INDEPENDENT_RATE_VALIDATION.md`
- `docs/validation/2026_10_09_VALIDATION_MONDAL_2022_GIFPP_DIGITIZED_RESULT.md`
- `docs/validation/2026_10_09_VALIDATION_MONDAL_2022_CURRENT_ANCHORED_RESULT.md`
- `docs/model_reference/2026_10_08_MODEL_K_GAUSSIAN_SPECIES_SPREAD.md`
- `docs/research_notes/2026_10_08_RESEARCH_ION_COLLECTION_DEVELOPMENT_NOTE.md`
- `scripts/validation/run_regression_suite.py`
- `scripts/studies/compare_spacer_k_width_vs_diagonal.py`
- `scripts/studies/compare_trapezoid_vs_disk.py`
- `scripts/studies/compare_embedded_conductor.py`
- `legacy/PAST_ARTIFACTS/trapezoid_spacer_study/`
- `legacy/PAST_ARTIFACTS/embedded_conductor_spacer_study/`
