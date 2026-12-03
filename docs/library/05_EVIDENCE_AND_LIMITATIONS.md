# 5. Verification, validation, and evidence

## 5.1 How to read this record

This volume separates numerical verification from physical validation and labels the maturity of results. A recorded result is not automatically reproducible, converged, or suitable for a scientific claim. The historical source material is archived; this chapter retains the findings and caveats needed to interpret it.

| Label | Meaning |
|---|---|
| Verification | Tests that the implementation solves the specified equations correctly, e.g. analytic limits, residuals, conservation, and discretization convergence. |
| Validation | Tests whether the specified physical model and inputs reproduce independent experimental evidence. |
| Demonstration | Shows that a workflow or model path ran; may not have convergence or independent validation. |
| Sensitivity study | Shows how a defined output changes with a setup choice; not automatically a detector prediction. |

## 5.2 Evidence presently documented

### Passive HV energization and relaxation

Source-free calculations (\(\Phi=0\) and \(q=0\)) exercise the passive conductance-capacitance system under an applied voltage history. They demonstrate transient charging and relaxation for selected 2D configurations, including direct electrode bias and source-feed geometry variants. Their interpretation depends on whether the HV is imposed directly on electrodes or at remote source terminals connected through modeled conductors. These cases test different boundary/circuit problems and must not be conflated.

The passive case is a useful validation family for initial/final steady states, charge conservation, transient convergence, and geometry construction. Existing maps and histories are not, by themselves, a systematic mesh/time-converged validation campaign. Source-feed results require verified continuous wire/contact representation; the source's internal impedance and switch electronics are omitted unless explicitly represented.

### Final-state voltage seeding for endpoint calculations (2026-11-26)

An 8-case comparison on the 2 m RPC demonstrated that a saved final electrode-potential field can serve as an effective initial seed for repeated endpoint calculations. The cases covered four electrode layouts at cosmic and high irradiation rates. The seeded runs retained the same prescribed HV source and target physics as the cold-start runs; only the initial potential field changed. All runs advanced to the same 20 s endpoint. Across the sampled electrode profiles, the largest pointwise difference between seeded and cold-start endpoints was about 0.11 V, while the median wall time per case fell from about 150 s to 19 s in this campaign. These timings are specific to the tested setup and machine.

This is an acceleration method for finding a final state, not a physically faithful turn-on simulation. The pre-seed charging and relaxation history is omitted, so seeded runs cannot establish the time required to reach that state or support claims about the transient trajectory. The endpoint must still be checked for convergence, and a cold-start comparison is useful when validating a new geometry or parameter range. The seed is an initial condition only; it does not hold the detector electrode at fixed voltage away from the modeled source.

### Planar Lippmann–Riegler comparisons

The planar stationary limit provides a controlled verification of the coupled field/deposition calculation. With the same charge closure, the numerical EQS fixed point agrees with its DC counterpart to the solver's numerical precision. This verifies the electrical solver in that limit; it does not independently validate the closure's digitization or physical applicability.

The canonical reconstructed Lippmann–Riegler field-dependent curve is documented at approximately 0.346 percentage points RMS deviation from the digitized mean-charge points (often rounded to 0.35 percentage points). An earlier project status note gave 0.326 percentage points for an incompletely identified table/reconstruction version. The values are not interchangeable; the detailed canonical-table record is authoritative until the older value is traced. This residual concerns source-curve reconstruction, not the EQS-versus-DC solve.

### Irradiated three-gap calculation

An archived three-gap 2D run used a field-dependent tabulated Lippmann–Riegler closure. This is evidence that the local mean-source feedback path can operate in a heterogeneous multigap calculation. However:

- the driver stopped at a fixed simulated time of 120 s, not by a demonstrated equilibrium criterion;
- its reported final-step change does not establish temporal convergence or equilibrium;
- its mesh was nonuniform, while the saved gap means were ordinary unweighted node/column means;
- the summary does not preserve the field arrays and dual widths needed to reconstruct physical width-weighted means.

Therefore, describe it as an illustrative calculation, not a quantitatively converged equilibrium prediction. **The project has not yet demonstrated a scientifically complete, well-converged multigap irradiation simulation.** The historical three-gap calculation exercised a local field-dependent closure, but its stopping rule, unweighted statistics, and incomplete saved observables prevent it from establishing a reliable multigap prediction or validation. This gap in evidence is central to the research programme.

### Five-gap aligned/staggered sensitivity

An archived five-gap DFH-like comparison uses a fixed source anchor of 0.46 pC per modeled gap, inferred by dividing a quoted ten-gap 4.6 pC value by ten. It is not a calibrated field-dependent closure. The comparison is a two-dimensional stationary sensitivity study. Its reported layout means, percentiles, and below-threshold fractions were calculated without weighting for nonuniform mesh widths, so they are mesh-point statistics rather than physical area fractions or area percentiles.

The field maps can illustrate the modeled configuration. They do not establish the headline conclusion that staggered spacers are universally unsuitable at high rate. That claim requires consistent charge assumptions (including field-dependent closure), physically weighted metrics, numerical convergence, geometry and material sensitivity, and preferably a finite 3D calculation or independent experiment. The user’s target hypothesis—that staggered spacer placement can perturb electrode charge relaxation and produce strongly nonuniform fields—is a research question, not yet a general result established by these outputs.

### Experimental comparisons

Historical project calculations include qualitative Carboni comparisons and measurement-anchored Abbrescia/ALICE calculations. Their scientific strength depends on parameter provenance and on which data were used to set the charge scale.

- Carboni figure crops combine measured data and model curves, and the flux coordinate has not been independently calibrated for an absolute model-flux fit. The current comparison supports qualitative mechanism checking, not a clean quantitative validation.
- The Abbrescia ALICE STD constant charge anchor was inferred from a selected voltage-drop/current operating point and an assumed total cluster rate. A second operating point can be a prediction conditional on that anchor and the adopted detector/material assumptions; it is not wholly parameter-free validation.
- The ALICE 250-\(\mu\)m charge closure maps digitized ten-gap total charge to one modeled gap by dividing by ten. This is an explicit modeling assumption.
- Mondal/GIF++ explorations identify missing or uncertain inputs, including event-charge interpretation, material properties, and pointwise rate correspondence. They should not be described as validated until those inputs and the matched observables are resolved.

### Other historical physical studies

Historical RD5/CMS-proposed double-gap studies provide relevant detector-response evidence around spacers. Moers et al. describe offsetting the two RPCs by 5 cm to prevent the spacer grids from overlapping, while Abbrescia et al. later document 8 mm cylindrical spacers on a 10 cm grid with a 5 cm offset. Their beam-test measurements report lower signal charge and reduced efficiency near supports; the 1998 study estimates that the degraded-response area can exceed the physical spacer-covered area. A separate 1999 CMS R&D study reports 12 mm spacers on a 10 cm grid that overlap when the RPCs are superimposed. These are different constructions and should not be collapsed into one universal CMS layout. The reported observables are efficiency, timing, and signal charge; they are not direct measurements of the EQS transient field or electrode charge-relaxation process, and do not decide whether staggering is better under the present model. See [Volume 7, EQS and spacer references](07_BIBLIOGRAPHY_AND_PROVENANCE.md#eqs-electrical-fields-and-spacers).

Historical studies cover glass resistivity/transients, fishing-line and disk spacers, microgaps, feed/contact geometry, detector examples, and mechanical estimates. They are useful study history, but results from different model generations or assumptions must not be merged as if they formed one controlled study. Their provenance must be checked before reuse.

## 5.3 Two-gap irradiation sensitivity calculations (November 2026)

Several two-gap calculations directly addressed the spacer hypothesis. The following numerical values are retained as historical sensitivity results, with their conditions and limitations; they are not universal detector predictions.

### Two-gap staggered-spacer test

For the 10 kHz/cm² two-gap 2D run using the 0.30 mm Lippmann–Riegler closure, the irradiation-induced width-weighted mean field reduction was about 19.5% for both layouts, relative to each layout's own dark control. The mean sag was therefore not specific to staggering. The irradiation-induced (P90-P10) spread increase was 0.720 kV/cm staggered versus 0.314 kV/cm aligned in the initial refined run (difference 0.406 kV/cm, about 0.406% of nominal field). A later refined comparison reported 0.610 versus 0.214 kV/cm at 10 kHz/cm² (difference 0.396 kV/cm), and 0.348 versus 0.121 kV/cm at 50 kHz/cm² (difference 0.227 kV/cm). The largest active min-to-max spans were several kV/cm and are more sensitive to localized peaks.

These results support a modest increase in lateral field spread from staggering in this particular two-gap 2D direct-bias configuration. They do not establish an engineering-significant penalty or a general multigap conclusion. The refined/coarse comparison changed the mean field by only about 0.0036 kV/cm but changed the irradiation-induced spread by up to 0.1097 kV/cm; this is a two-resolution sensitivity check, not a formal convergence study. Stabilization times were approximately 411 s (aligned) and 472 s (staggered) in the 10 kHz/cm² case under the report's rolling field-change criterion. Both used HV on at 10 s, flux on at 100 s, flux off at 1000 s, HV off at 2000 s, and a 2500 s endpoint.

### Two-gap nominal-field scan

The 30-point scan covered nominal fields 80–120 kV/cm, rates 0.013 Hz/cm², 10 kHz/cm² and 50 kHz/cm², and aligned/staggered layouts. At the selected 0.013-Hz/cm² reference, the reported mean followed nominal field. At 10 kHz/cm² the reported mean effective fields at 80, 100, and 120 kV/cm were 75.79, 80.44, and 83.03 kV/cm; at 50 kHz/cm² they were 73.40, 76.10, and 77.63 kV/cm. Largest aligned–staggered mean differences were only 0.021 and 0.013 kV/cm at those two rates. These are means over gaps/layouts; per-gap output retains percentiles that better show local spread.

These values belong to the particular 3.0-mm-glass model used in that historical scan; they must not be transferred to a different glass thickness. The finer mesh was a sensitivity improvement, not a convergence proof. The nominal 0.013 Hz/cm² point was a chosen cosmic-rate reference, not a measured rate for that detector.

### Three-gap versus DFH-inspired five-gap comparison

One active-versus-dark comparison reported a mean irradiation shift of −11.9553 kV/cm (about −11.955% nominal) for a three-gap case and −0.0146 kV/cm (about −0.022%) for a five-gap DFH-inspired case, with apparent stabilization at 475.2 s and 604.1 s. This comparison cannot be attributed to gap count: geometry, nominal field, glass, spacers, and HV feed all differed. The five-gap geometry also did not represent the intended spacer pattern across all gaps. Its 0.17-mm closure was interpolated from Lippmann–Riegler gap curves and was not calibrated to the DFH gas mixture. These runs do not resolve why the two systems differed; a controlled matched study is required.

## 5.4 Other archived validation and comparison work

The following investigations remain part of the scientific record but do not all support article claims.

| Archived comparison | What it addresses | Current interpretation |
|---|---|---|
| Temporal 2D solver checks | Conservation, timestep/spatial convergence, and comparison to a reduced 1D model. | Earlier solver-generation evidence; repeat key checks for the method and observables used in any new claim. |
| Parallel-plate/Pestov and stationary Townsend-feedback studies | Discharge/breakdown-like avalanche feedback models. | Outside the present physical model and article scope; historical research, not validated RPC capability. |
| Lippmann–Riegler rate/HV scans and reaction-current studies | Planar field/current trends and source reaction current. | Useful reference calculations; each comparison must state its closure, boundary convention, and whether it is independent of the input table. |
| Liu 2019 relative-rate comparison | Relative rate-capability response against a published MRPC result. | Historical benchmark; not a substitute for matched geometry, closure, and provenance checks. |
| Zhu 2013/2014 thin-float-glass comparisons | Thin-glass rate response and working-voltage estimates. | Archived external comparisons; material and event-charge assumptions must be verified before quoting quantitatively. |
| Mondal et al. (2022) GIF++ | Digitized rate/efficiency curves, a current-anchored calculation, and source audit. | Significant missing/uncertain inputs remain (including event-charge meaning, material parameters, and mapping of irradiation-rate coordinates). The project notes do not support a definitive independent validation yet. |
| Abbrescia et al. (2024) ALICE STD | Current and effective-field response with a one-point charge anchor and leave-one-condition-out comparisons. | A held-out condition can test the model conditional on the anchor and assumed inputs; it is not a parameter-free prediction. |
| Das et al. (2022) spacer/current comparison | Priority proposed comparison of spacer resistivity, RPC current, and local field. | Recorded as future validation work; do not describe it as completed. |
| Glass-deflection measurements and pull-in estimates | Mechanical validation data and reduced electromechanical calculations. | Separate exploratory/mechanical work; these are not coupled EQS predictions. |

Other historical studies considered closed RPCs, source feeds, fishing-line and disk spacers, microgaps, and detector-inspired geometries. A result is not suitable for an article merely because it is visually clear; its assumptions, convergence, and independent relevance must be established.

### Prepared passive validation against Das et al. (2022)

The project prepared, but did not execute, a close comparison with the passive electrical calculations of Das et al. The validation question is whether the solver reproduces the material-dependent current paths and field distortions in a matched RPC geometry, not just a total-current number. The proposed chain is:

electrode/spacer/gas resistivities → local conductive paths and spacer current → electrode-potential loss → gas-field distortion → integrated external RPC current.

The planned checks are: (1) source-free stationary current partition through button/side spacers and gas, using signed normal flux rather than \(\sigma|\mathbf E|\); (2) separate scans of spacer and electrode resistivity, including their ratio; (3) gas-field profiles and physically weighted near-spacer percentiles/recovery distances; (4) electrode potential profiles; and (5) top/bottom terminal-current balance. The study note highlights a spacer/electrode resistivity ratio around \(10^3\) as a trend to test for the paper’s setup, not a universal design rule. For a 2D model, terminal currents are per modeled out-of-plane depth and must not be presented as the total current of the physical chamber without a justified geometry mapping. This remains a future validation; no Das comparison is claimed as completed.

### Older physical-study findings and their current status

The following results were recorded in earlier study summaries. They preserve useful lessons but should be read with the later evidence and the archived setup provenance:

| Earlier study | Recorded result | How to use it now |
|---|---|---|
| Static disk and fishing-line fields | Spacer perturbations were localized; curved/tangent line contacts produced sharper local fringe fields and mesh-sensitive maxima. | Use profiles and area-weighted percentiles; do not use ideal-contact point maxima as robust design metrics. |
| Fishing-line microgap | A modeled residual gap of about \(25\,\mu\mathrm m\) reached a mean field roughly \(2.48E_0\). | A specific historical geometry sensitivity, not a general prediction for manufacturing defects. |
| Tapered disk spacers | In the tested configurations, tapered profiles changed the final field by only order \(10^{-4}\) percentage points relative to the rectangular profile. | Suggests little benefit from that passive taper in that setup; not a universal optimization result. |
| Floating conductive spacer core | The isolated core became nearly equipotential and transiently reshaped the field, but the tested cases approached essentially the insulating-spacer steady state. Raising core conductivity mainly increased numerical stiffness. | A floating core is not a DC charge-removal path. A deliberately connected resistive drain would be a different experiment and remains untested. |
| Finite-width versus zero-width \(K\) | The global response was similar in the studied comparison, while local fields near spacers changed appreciably. | Finite-spread effects matter when local spacer fields are the observable. The Gaussian and Monte Carlo-like maps in that comparison were transport surrogates, not microscopic validation. |
| Earlier three-gap aligned/staggered comparisons | Some historical notes described much larger high-rate penalties for staggering than the more recent two-gap analysis. | Do not carry forward the strong conclusion: old source assumptions, unweighted statistics, geometry, and convergence differ. The November 2026 controlled two-gap evidence is modest and the five-gap anchor is not closure-calibrated. |
| Mesh and temporal studies | Nonuniform local refinement reduced computational cost; large-scale fields were more stable than pointwise contact peaks. | Useful numerical guidance, but convergence must be established anew for the geometry and observables supporting each claim. |

The study-summary table in the archived source is intentionally not copied as a set of current validation claims: it spans different solver generations, charge closures, geometries, and metric definitions. Its remaining topics—historical detector reproductions, feeds, mechanics, and low-resistivity materials—are retained in the archive and in the research sequence rather than treated as equally mature article results.

## 5.5 Quantities that should be reported

For transient and high-rate comparisons, prefer observables with clear spatial and temporal meaning:

- gap-wise effective field, with explicit width/area weighting and exclusion rules;
- spatial percentiles or fractions below a defined field threshold, weighted by physical measure;
- integrated deposition, passive, and terminal reaction currents with sign convention;
- current-balance and equation residuals;
- potential/field histories at named physical locations;
- relaxation modes or a stated equilibrium criterion;
- mesh and timestep refinement differences;
- sensitivity to charge closure, material properties, geometry/contact assumptions, and source program.

Report raw maxima cautiously near sharp idealized corners. Do not compute a physical spatial mean by averaging node values on a strongly nonuniform mesh.

## 5.6 Minimum standard for a publication result

1. Preserve a provenance record sufficient to recover the fully resolved physical and computational conditions, input data, and numerical settings.
2. Show that the intended geometry and materials are represented by mesh/material maps; confirm the mesh resolves relevant features.
3. Establish that the time history or stationary solution satisfies a stated stop/convergence condition.
4. Demonstrate solver convergence and current/charge balance.
5. Quantify spatial and temporal numerical uncertainty for reported observables.
6. Separate calibration data from independent comparison data.
7. State model-form limitations, especially dimensionality, local avalanche closure, omitted spacer charging, and source-circuit idealizations.

For each publishable result, identify the fully resolved physical and computational conditions, source data, software version, and run record. These provide reproducibility provenance; they are not part of the scientific interpretation itself.

## Physical fit for the 2 m RPC paint scan

For the 63 voltage profiles that passed the stability cut, retain the steady sheet current balance as a physical baseline. With $D=V_{\rm nom}-V_{\rm HV}$, the model is $-D''=\rho_\square\Phi_{\rm SI}q_0 e^{-D/U}$, with a fitted contact drop $D_c e^{D_c/U}=C\Phi$ at each contact. Use $\Phi_{\rm SI}$ in Hz/m² in the sheet equation and the numerical rate $\Phi$ in Hz/cm² in the contact law.

The fitted sheet loading ratios for bare paint, end pillars, and end plus center pillars were $1:0.253:0.062$, close to the squared feed distances $2^2:1^2:0.5^2$. The fitted charge scale was 6.05–6.19 pC, versus 3.064 pC from the simulation closure at 100 kV/cm, 0.3 mm, and 1013 mbar. The charge scale and $U$ are effective fit parameters. The full simulation evaluates charge from the gas gap field. Profile RMSE was 18.2, 15.2, and 8.3 V, respectively.

Bare resistive paint is the closest scan case for the HV coating described by [Lopes et al. for LIP's autonomous cosmic ray RPC](https://iopscience.iop.org/article/10.1088/1748-0221/8/03/T03004). The published chamber has two 0.3 mm gaps and 1 m × 0.5 m glass plates. The 2 m single gap and raised silver contacts are simulation design choices.

### 2026-12-02 — 2 m × 2 m RPC voltage sag report

The [historical collaborator report](../debrief/2026-12-02-rpc-voltage-sag-summary.pdf) records the three electrode layouts, 63 profiles reported to pass the voltage stability cut, and the physical fit. **Correction (2026-12-03): the HADES comparison rate is approximately 70 Hz/cm², as supplied by the project owner, not 700 Hz/cm².** The previously quoted 10%, 6% and 4% peak drops at 100 MΩ/□ referred to the old 700 Hz/cm² interpolation and must not be used as HADES estimates. In particular, nonlinear voltage feedback prevents simply dividing those values by ten. The existing scan brackets 70 Hz/cm² with 10 and 100 Hz/cm² cases. The extension analysis also previously omitted the gas-gap thickness in locating the top coating; re-extract from raw potentials before interpreting the profiles. The original PDF and simulation rates are retained as historical evidence, not revised results. See [the corrected reference-rate procedure](../debrief/2026-12-03-hades-reference-rate.md) to calculate updated absolute coating sag and distinguish it from spatial nonuniformity and gas-gap field sag. The historical fit parameters and RMSE above have not been independently revalidated after the extraction correction.

## EQS-01 — 3D material interfaces

The 3D network now defaults to cell-based edge assembly. Each edge spans one mesh interval, and adjacent cells contribute capacitance and conductance in proportion to their transverse dual-face areas. This preserves a material jump normal to a mesh face. The previous default used volume-weighted nodal material averages in the current checkout. Even these weighted averages mix materials across a normal interface and can create artificial capacitance and conductance in a thin gas gap.

The regression checks cover homogeneous edge coefficients, nonuniform transverse areas, glass–gas series coefficients, insulating gaps with one, two, and five cells, and equality of the 2D and extruded 3D operators for a potential invariant along the extrusion direction. The 2D solver uses its existing cell-based assembly.

For historical reproduction, `temporal3d.mesh.preserve_material_interfaces: false` selects nodal averaging explicitly. Before using historical 3D results for quantitative claims, identify the assembly used and rerun affected cases with the corrected scheme. Detector-level transient, external feed, and spacer mesh convergence checks remain necessary for publication.

### Archived 70 Hz/cm² HADES interpolation

The corrected 2 m × 2 m RPC analysis gives the following peak absolute
coating drops relative to the prescribed 3000 V nominal HV.

| Sheet resistance (MΩ/□) | Bare paint (V) | Silver rail, end contacts (V) | Silver rail, end and center contacts (V) |
|---:|---:|---:|---:|
| 1 | 3.66526 | 0.91557 | 0.228674 |
| 5 | 16.7923 | 4.47832 | 1.1371 |
| 100 | 133.506 | 58.5133 | 20.0306 |

These values come from pointwise linear interpolation between saved 10
and 100 Hz/cm² states. The endpoints were stored at 300 s with
final-state seeds. The table estimates coating voltage drop and carries
no independent stationary or gas-gap field certificate at 70 Hz/cm².
The original 700 Hz/cm² report remains a historical record.
[Archived analysis and provenance](../../results/hades_reference_70_hz_cm2/)

### Dedicated 70 Hz/cm² runs

All nine configurations passed the same scaled current and 10 s voltage
stability criterion, with the same method for preparing initial
conditions from the archived 10 and 100 Hz/cm² states. The feeds retain
their prescribed voltages while the free nodes evolve at 70 Hz/cm².
The direct peak absolute coating drops are:

| Sheet resistance (MΩ/□) | Bare paint (V) | Silver rail, end contacts (V) | Silver rail, end and center contacts (V) |
|---:|---:|---:|---:|
| 1 | 3.79373 | 0.94382 | 0.23550 |
| 5 | 17.75509 | 4.64087 | 1.17255 |
| 100 | 152.23089 | 65.12109 | 21.30677 |

The largest difference from linear interpolation is +18.72530 V for
100 MΩ/□ bare paint. The comparison CSV reports the area-weighted
effective gas-gap field relative to the nominal 100 kV/cm, the distinct
coating span, deposited and terminal currents, and residuals. Currents
refer to the model's 2D extrusion depth. The stability criterion defines
operational equilibrium within its observation window.
[Direct numerical evidence](../../results/hades_reference_70_hz_cm2/direct/)
