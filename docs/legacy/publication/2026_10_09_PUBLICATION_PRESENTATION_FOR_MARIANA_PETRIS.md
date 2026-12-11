# Staggered disk spacers in MRPCs

### Can staggering reduce geometrical dead area without creating an unacceptable electrical penalty?

**Presentation for discussion with Mariana Petris**

Every quantitative map, profile, transient and validation curve below is generated from the repository model or its archived validation data. No numerical model figure in the presentation is an illustrative placeholder.

**Historical image note:** Five large SVGs below link to the verified historical revision [`53a092b75b5c439c57c612283fcb604ba8fefde6`](https://github.com/csoneira/rpc-electroquasistatic-simulation/tree/53a092b75b5c439c57c612283fcb604ba8fefde6). Reproducing the complete original presentation or its LaTeX source requires that archived revision; the links preserve the figures without loading them inline from current main.

---

# 1 — The original design question: can staggering reduce dead area?

An aligned spacer pattern places the inactive spacer region at the same lateral position in every gas gap. Staggering instead distributes the spacer-obstructed regions between gaps.

![Aligned versus staggered disk-spacer geometry](./mariana_presentation_results/01_geometry_aligned_vs_staggered.svg)

**Question:** can this geometrical advantage be obtained without creating an electrical disadvantage?

At this point the argument is purely geometrical. No avalanche or rate-loading physics is needed.

---

# 2 — First test: is the staggered structure electrostatically well behaved?

Start from the passive/source-free detector:

$$
q_{\rm dep}=0, \qquad \mathbf I_{\rm dep}=0.
$$

The heterogeneous MRPC is solved as one continuous two-dimensional $x-z$ electroquasistatic domain with fixed external HV and floating internal glass plates.

## Full detector

**Potential**

![Source-free staggered MRPC potential](./mariana_presentation_results/02_static_staggered_potential_full.svg)

**Local field magnitude**

![Source-free staggered MRPC local field magnitude](./mariana_presentation_results/02_static_staggered_field_magnitude_full.svg)

The material interfaces and spacer boundaries are deliberately drawn over the colour maps with thicker lines so the gas, glass and spacer regions remain visible.

## Zoom around one disk spacer

**Potential**

![Potential zoom around one disk spacer](./mariana_presentation_results/02_static_staggered_potential_zoom.svg)

**Local field magnitude**

![Local field magnitude zoom around one disk spacer](./mariana_presentation_results/02_static_staggered_field_magnitude_zoom.svg)

**First conclusion:** staggering does not create a global electrostatic instability. The potential remains regular across the stack, while the local field magnitude $|\mathbf E|$ shows the expected localized perturbation around the spacer.

---

# 3 — What happens dynamically after the HV is applied?

The next question is whether the resistive-capacitive stack actually evolves toward the passive stationary solution.

For the source-free case the production model solves

$$
\mathbf C \frac{d\mathbf V}{dt} + \mathbf G \mathbf V = 0.
$$

The external high voltage is applied as an **ideal Dirichlet voltage step**. The first state is therefore the instantaneous capacitive state at $t=0^+$, followed by the slower electroquasistatic relaxation of the floating structure. This is not a finite-rise-time power-supply model.

For this demonstration the high-resistivity, float-glass-scale case is used so the relaxation is visually resolvable. The plotted frames are not arbitrary equally spaced times. They are selected from the actual solver snapshots according to the progress of the relaxation toward the final state.

Selected frames:

| $t$ [s] | Relaxation progress |
|---:|---:|
| 0 | 0% |
| 0.3 | 15% |
| 1 | 30% |
| 3 | 38% |
| 10 | 63% |
| 30 | 100% |

[Passive potential evolution after the ideal HV step](https://github.com/csoneira/rpc-electroquasistatic-simulation/blob/53a092b75b5c439c57c612283fcb604ba8fefde6/docs/legacy/publication/mariana_presentation_results/03_passive_potential_time_frames.svg)

Because the absolute potential is dominated by the applied HV gradient, the same frames are also shown as the difference relative to the final solution. This makes the evolving redistribution directly visible:

[Potential redistribution relative to the final passive state](https://github.com/csoneira/rpc-electroquasistatic-simulation/blob/53a092b75b5c439c57c612283fcb604ba8fefde6/docs/legacy/publication/mariana_presentation_results/03_passive_relaxation_residual_frames.svg)

Material interfaces are overlaid on both frame sequences.

**Result:** the staggered heterogeneous stack relaxes dynamically toward its stationary potential distribution.

Numerical frame selection: [`03_passive_relaxation_frame_selection.csv`](./mariana_presentation_results/03_passive_relaxation_frame_selection.csv).

Numerical history: [`03_passive_relaxation_history.csv`](./mariana_presentation_results/03_passive_relaxation_history.csv).

---

# 4 — High irradiation: how is rate loading introduced?

For a planar RPC the familiar stationary intuition is a resistive voltage loss of the form

$$
\Delta V \sim j \rho t,
$$

with the exact geometrical factor determined by the electrode configuration.

In the heterogeneous MRPC we do not prescribe a local voltage loss. Instead, the incident flux creates an internal interface-current source:

$$
j(x,t)=\Phi q_{\rm dep}(E_{\rm eff}(x,t)),
$$

and the production model solves

$$
\mathbf C \frac{d\mathbf V}{dt} + \mathbf G \mathbf V = \mathbf I_{\rm dep}(\mathbf V).
$$

The source is deposited with equal and opposite signs on the two gas-facing interfaces. Passive conduction through glass, gas and spacer remains separately encoded in $\mathbf G$.

The physical source lives on interfaces, not throughout the bulk. The presentation therefore shows the directly relevant one-dimensional interface profile around a spacer:

![Equal-and-opposite interface current density around a spacer](./mariana_presentation_results/04_interface_current_density_around_spacer.svg)

The shaded spacer interval is source-blocked. The lower and upper gas-facing interfaces receive equal and opposite currents, so there is no net charge creation by the source term.

Numerical history: [`04_high_rate_loading_history.csv`](./mariana_presentation_results/04_high_rate_loading_history.csv).

---

# 5 — The closure problem: where does $q(E)$ come from?

A pedagogical avalanche model can use regular Townsend multiplication,

$$
N \sim N_0 e^{\alpha d},
$$

and then impose an artificial space-charge cap, often of order $10^6$ electrons. That is useful for intuition but is too arbitrary for the quantitative rate-loading closure we want here.

Instead, the repository reconstructs the Lippmann-Riegler microscopic average-charge curves and uses them as a field- and gap-dependent lookup table.

![Lippmann-Riegler q(E,gap) source curves and production LUT](./mariana_presentation_results/05_lippmann_riegler_qEg_lut.svg)

The 0.1, 0.2 and 0.3 mm curves are the native reconstructed source family. Intermediate gap sizes can be interpolated by the production LUT. Extrapolations outside that source domain remain explicitly provisional.

The modelling chain is

$$
\Phi
\longrightarrow
q_{\rm dep}(E)
\longrightarrow
j=\Phi q_{\rm dep}
\longrightarrow
\text{EQS field redistribution}.
$$

---

# 6 — Quantitative validation: recover the Lippmann-Riegler planar limit

Before applying the heterogeneous solver to spacer geometries, the model is tested in the homogeneous planar limit where the classical high-rate result is known.

## Simulation WORLD

![WORLD of the Lippmann-Riegler planar validation geometry](./mariana_presentation_results/06_riegler_world.svg)

The production validation uses a 0.3 mm gas gap between two 1.5 mm resistive plates over the historical 3 × 3 cm² area. The symmetric two-plate representation preserves the 3 mm total resistive thickness and resistance-area product of the historical benchmark; it is an equivalent solver representation, not a claim that the original chamber physically had two identical 1.5 mm plates.

## Original Lippmann-Riegler-Kalweit result

| Constant avalanche charge | Field-dependent avalanche charge |
|---|---|
| ![Original Lippmann-Riegler constant-charge rate plot](./mariana_presentation_results/06_riegler_original_constant_q.png) | ![Original Lippmann-Riegler field-dependent-charge rate plot](./mariana_presentation_results/06_riegler_original_field_dependent_q.png) |

*Source: C. Lippmann, W. Riegler and A. Kalweit, “Rate Effects in Resistive Plate Chambers,” RPC 2005 author presentation, slides 15–16. These are the original source plots corresponding to the constant-charge and field-dependent high-rate comparisons later published in the Fig. 3 discussion.*

The important point in the original result is the **mean-field statement**: in the planar timing-RPC geometry, the Monte Carlo mean follows the stationary DC-model prediction. The microscopic fluctuations broaden the instantaneous field distribution, but the mean rate effect is described by the DC limit.

## Present EQS calculation of the same stationary limit

![Present EQS versus Riegler DC planar validation](./reference_data/lippmann_riegler_planar_eqs_validation.svg)

The validation figure is intentionally restricted to the quantity that validates the electrodynamic solver: the dense Riegler DC Eq. 6 curves and the present EQS samples. The EQS points fall on the DC curves to numerical precision for both the constant-charge and field-dependent closures.

The earlier combined literature-comparison figure also overlays digitized Monte Carlo points reconstructed from the literature. That comparison is useful, but it tests a **different issue**: how accurately our independently reconstructed $q(E)$ curve from Lippmann-Riegler Fig. 11a reproduces the exact microscopic charge closure used in their rate Monte Carlo. The remaining offset in that reconstruction is therefore not an EQS-solver discrepancy and is no longer mixed into the main presentation validation plot.

The underlying digitized comparison remains documented in [`reference_data/lippmann_riegler_fig3b_validation.md`](./reference_data/2026_10_12_VALIDATION_lippmann_riegler_fig3b_validation.md), together with the original combined figure.

**Interpretation:** the planar Riegler DC limit is recovered by the present EQS formulation. This is the relevant quantitative electrodynamic validation before translational symmetry is broken by borders, multiple gaps and spacers.

---

# 7 — Carboni: current saturation at high irradiation

Carboni et al. provide an independent check of the **high-rate mechanism**. Their Fig. 5 shows the RPC current at fixed applied voltage while the irradiation is increased. The current progressively approaches a plateau.

## Simulation WORLD

![WORLD of the Carboni planar validation geometry](./mariana_presentation_results/06_carboni_world.svg)

The production calculation uses the Carboni-scale single-gap geometry: a 2 mm gas gap between two 2 mm bakelite plates, representing a 50 × 50 cm² active area.

## Original Carboni et al. result

![Carboni et al. original Fig. 5](./mariana_presentation_results/06_carboni_original_fig5.png)

*G. Carboni et al., “A model for RPC detectors operating at high rate,” NIM A 498 (2003) 135–142; open author preprint LHCb-Muon 2002-069, Fig. 5.*

## Production-EQS calculation

![Production EQS current saturation](./mariana_presentation_results/06_carboni_current_vs_flux_production_eqs.svg)

The production calculation uses the same Carboni-scale planar chamber and evaluates the imposed-HV reaction current from `RPC2DNodalTemporal`. It reproduces the same qualitative saturation mechanism through the field-dependent deposited-charge feedback.

**Important:** Carboni's horizontal coordinate is the inverse nominal source absorption, whereas the simulation uses an absolute avalanche-trigger flux $\Phi$. No horizontal-axis calibration or fit is claimed here.

---

# 8 — Carboni: the high-rate $I-V_0$ curve becomes linear

Carboni's second key observation is that, once the detector is strongly irradiated, the current becomes essentially linear in the applied voltage. Their Fig. 6 shows this directly for two RPCs and two source absorption settings.

## Simulation WORLD

![WORLD of the Carboni planar validation geometry used for the high-rate I-V scan](./mariana_presentation_results/06_carboni_world.svg)

This is the same 2 mm + 2 mm + 2 mm planar Carboni world as in the preceding rate scan; only the applied voltage and irradiation condition are scanned.

## Original Carboni et al. result

![Carboni et al. original Fig. 6](./mariana_presentation_results/06_carboni_original_fig6.png)

*Carboni et al., LHCb-Muon 2002-069, Fig. 6.*

## Production-EQS calculation

![Production EQS high-rate I-V](./mariana_presentation_results/06_carboni_iv_production_eqs.svg)

The production-EQS calculation uses two high model fluxes differing by a factor of five, matching the factor-of-five irradiation contrast discussed by Carboni between the two source settings. The numerical current is again obtained from the HV-boundary reaction current, not from an imposed linear $I$–$V$ law.

**Interpretation:** this is a strong qualitative cross-check of the same physical mechanism, but not a quantitative fit to the Carboni irradiation scale.

---

# 9 — Abbrescia 2024: quantitative validation with a real irradiated ALICE RPC

The Carboni comparison tests the qualitative high-rate mechanism. Abbrescia et al. provide a stronger opportunity: for the ALICE single-gap RPC operated with the **standard gas mixture**, the same campaign reports both the current under irradiation and an independently measured gamma-cluster rate.

The relevant data are taken from Fig. 12 and Fig. 14 of M. Abbrescia et al., “High-rate tests on resistive plate chambers operated with eco-friendly gas mixtures,” *European Physical Journal C* **84** (2024) 300.

## Simulation WORLD

![WORLD of the Abbrescia 2024 ALICE STD validation geometry](./mariana_presentation_results/06_abbrescia_world.svg)

The solver uses the 2 mm single-gap / two 2 mm resistive-electrode stack over the 50 × 50 cm² chamber area. Its effective bulk resistivity is chosen to reproduce the approximately $10^7\,\Omega$ total electrode resistance used by the authors in their $RI$ correction; it is not relabelled as an independent bulk-resistivity measurement.

Fig. 14 measures the gamma-cluster rate at the operating knee. Therefore the rate must be compared only with the Fig. 12 current interpolated at that same $HV_{\rm knee}$. After subtracting the source-off current, with all quantities evaluated at the same $HV_{\rm knee}$,

$$
q_{\gamma,\rm knee}=\frac{J_{\rm irr}-J_0}{\Phi_\gamma}.
$$

The two independent irradiation conditions give:

| Condition | Measured $\Phi_\gamma$ [Hz/cm²] | Irradiation current density [nA/cm²] | Inferred $q_\gamma$ [pC] | Measured irradiation-induced $RI$ drop [V] |
|---|---:|---:|---:|---:|
| ABS = 10 | 71.81 | 3.238 | 45.09 | 80.95 |
| ABS = 2.2 | 267.97 | 12.614 | 47.07 | 315.34 |

The inferred charge scales differ by only **4.30%**, although the measured gamma-cluster rate changes by a factor of about 3.73.

![Abbrescia ALICE STD independent rate/current validation](./mariana_presentation_results/06_abbrescia_independent_rate_validation.svg)

The more stringent test is **leave-one-condition-out**. The charge inferred at one irradiation condition is used as the source closure for the production EQS calculation at the other independently measured rate:

| Charge anchor → prediction target | Current error | Error in predicted $HV_{\rm gas}$ | Measured / predicted irradiation-induced drop |
|---|---:|---:|---:|
| ABS = 10 → ABS = 2.2 | -4.21% | +13.26 V | 315.34 / 302.08 V |
| ABS = 2.2 → ABS = 10 | +4.39% | -3.55 V | 80.95 / 84.50 V |

### DC limit versus EQS

For this homogeneous stationary planar chamber, the full EQS model must reduce to the ordinary DC result:

$$
j=\Phi q, \qquad \Delta V=RI.
$$

Using the same charge anchor and measured rate, **DC and EQS give the same predicted drops to numerical precision**: 302.08 V and 84.50 V for the two cross-predictions above.

**So this experiment validates the rate-loading mechanism, not an improvement over DC.** The advantage of the EQS formulation appears when the detector is no longer reducible to one scalar resistance and current: multiple gaps, floating plates, spacers, local $q(E)$ feedback and transients.

No efficiency-vs-rate point from the target condition is used to normalize either prediction.

**Interpretation:** this is a quantitative experimental cross-validation of the macroscopic chain

$$
\Phi
\longrightarrow
q_{\rm dep}
\longrightarrow
j=\Phi q_{\rm dep}
\longrightarrow
\text{resistive EQS voltage redistribution}.
$$

A deposited-charge scale obtained from one real irradiation condition predicts the current at the other to about **4%**, and the corresponding corrected gas voltage to within **13 V**.

**Limit of the claim:** the already $RI$-corrected efficiency curves do not superimpose perfectly; their plateau and sigmoid shape retain a residual rate dependence. This result therefore validates the current-loading and resistive field-loss mechanism, not the assertion that every high-rate efficiency effect is explained by the mean voltage drop.

Numerical values: [`abbrescia_2024_alice_std_independent_rate_validation.csv`](./reference_data/abbrescia_2024_alice_std_independent_rate_validation.csv).

---

# 10 — Once validated: one fishing-line spacer

For the local fishing-line study, use exactly the same idealized local problem as the microgap calculation but set the microgap to zero. This gives one circular line spanning one 250 µm gas gap at 3 kV.

- gas gap: 250 µm;
- microgap: 0 µm;
- fishing-line diameter: 250 µm;
- voltage: 3 kV;
- nominal field: 120 kV/cm;
- local mesh: 2.5 µm.

**Potential**

[Full-contact fishing-line potential](https://github.com/csoneira/rpc-electroquasistatic-simulation/blob/53a092b75b5c439c57c612283fcb604ba8fefde6/docs/legacy/publication/mariana_presentation_results/07_fishing_line_potential_map.svg)

**Local field magnitude**

[Full-contact fishing-line local field](https://github.com/csoneira/rpc-electroquasistatic-simulation/blob/53a092b75b5c439c57c612283fcb604ba8fefde6/docs/legacy/publication/mariana_presentation_results/07_fishing_line_reduced_field_map.svg)

The perturbation is narrow in $x$, but the field is locally enhanced close to the idealized tangent contact. In this solve the gas-field distribution has approximately

$$
P_{50}\left(\frac{|E|}{E_0}\right)=1.00, \qquad
P_{95}\left(\frac{|E|}{E_0}\right)=1.12, \qquad
P_{99}\left(\frac{|E|}{E_0}\right)=1.70.
$$

These percentiles are more robust than quoting the raw pointwise maximum at the mathematical tangent contact.

Numerical summary: [`07_fishing_line_full_contact_summary.csv`](./mariana_presentation_results/07_fishing_line_full_contact_summary.csv).

---

# 11 — Microgaps: same local problem with a residual gas layer

The same local electrostatic machinery can resolve a residual gas layer between a fishing line and the opposing surface.

For the demonstrated case:

- nominal gas gap: 250 µm;
- line diameter: 225 µm;
- residual microgap: 25 µm;
- applied voltage: 3 kV;
- nominal field: 120 kV/cm.

**Potential**

![Solved microgap potential map](./mariana_presentation_results/07_microgap/microgap_potential_map.png)

**Local reduced field**

![Solved microgap reduced-field map](../article/figures/presentation/07_microgap_reduced_field_map.png)

The solved center-microgap mean field is approximately **297.4 kV/cm**, corresponding to

$$
\frac{\langle |E|\rangle_{\rm microgap}}{E_0}\approx 2.48.
$$

This is an idealized local-defect calculation. Its purpose is to show how strongly the unresolved contact geometry can affect the local field even when the nominal chamber field is moderate.

Numerical summary: [`microgap_summary.csv`](./mariana_presentation_results/07_microgap/microgap_summary.csv).

---

# 12 — Rate capability as a material-property problem

A planar production-EQS scan isolates the effect of glass resistivity while holding the geometry and deposited-charge closure fixed.

![Reduced field versus rate for several glass resistivities](./mariana_presentation_results/07_reduced_field_vs_rate_by_resistivity_eqs.svg)

At **50 kHz/cm²** the calculated stationary field reductions are approximately:

| Glass resistivity | Reduced field at 50 kHz/cm² |
|---:|---:|
| 2.1 × 10^10 Ω cm | -3.95% |
| 1.0 × 10^11 Ω cm | -8.93% |
| 5.0 × 10^11 Ω cm | -14.31% |
| 1.3 × 10^12 Ω cm | -17.10% |

This shows the continuous material trend directly: increasing glass resistivity produces progressively larger field degradation with rate.

Numerical data: [`07_reduced_field_vs_rate_by_resistivity_eqs.csv`](./mariana_presentation_results/07_reduced_field_vs_rate_by_resistivity_eqs.csv).

---

# Current status of the argument

The presentation establishes, in order:

1. why staggered spacers are geometrically attractive;
2. that the staggered detector has a regular passive electrostatic solution;
3. that the resistive-capacitive stack dynamically relaxes toward equilibrium;
4. how irradiation enters as an internal interface-current source;
5. how $q(E)$ is supplied by a microscopic charge closure;
6. that the EQS model recovers the planar Riegler stationary DC limit, while the separate microscopic-closure reconstruction uncertainty is kept distinct;
7. that the same production solver reproduces the characteristic Carboni high-rate saturation and linear $I$–$V_0$ mechanisms;
8. that independent ALICE STD measurements quantitatively cross-validate the rate-current-resistive-drop chain to about 4% in current and within 13 V in corrected gas voltage;
9. that the same machinery resolves fishing-line contacts and microgaps;
10. that glass resistivity controls the rate-capability degradation.

---

# 13 — Final multigap stress test: staggered disk spacers can drive local gap fields below the usable band

The final figure returns to the original design question in a representative **five-gap disk-spacer half-stack** under strong irradiation. The modeled geometry uses 170 µm gas gaps, 0.7 mm low-resistivity glass, 2 mm disk spacers and the staggered offsets defined for the DFH presentation study. The applied voltage is 1.14 kV per gap and the irradiation rate is 50 kHz/cm².

For this stress test the deposited charge is fixed to **0.46 pC per modeled gap**, obtained by dividing the 4.6 pC total avalanche-charge scale quoted for the ten-gap DSRPC2015 by ten. This is deliberately an **experimental sensitivity anchor**, not a calibrated $q(E)$ law for the target DFH chamber or gas mixture.

[Local reduced field in the five-gap staggered disk-spacer configuration at 50 kHz/cm²](https://github.com/csoneira/rpc-electroquasistatic-simulation/blob/53a092b75b5c439c57c612283fcb604ba8fefde6/docs/legacy/publication/mariana_presentation_results/08_dfh_anchor_reduced_field_50000_staggered.svg)

The plotted quantity is the local reduced field,

$$
100\left(\frac{|E|}{E_0}-1\right)\,[\%].
$$

For the quantitative usability criterion, take an active gap column to be acceptable when

$$
\frac{E_{\rm eff}}{E_0} \ge 0.95,
$$

i.e. no more than a 5% loss relative to the nominal gap field. In this staggered 50 kHz/cm² sensitivity case, **26.3% of active gap columns fall below $0.95E_0$**, and the 5th percentile of the active-column distribution is only

$$
P_5\left(\frac{E_{\rm eff}}{E_0}\right)\approx 0.563.
$$

Thus the high-rate response is not merely a small perturbation around the spacer. The staggered multigap topology redistributes the field strongly: some regions are enhanced while substantial active regions are driven **below the adopted permissible field band**.

Numerical metrics: [`08_dfh_anchor_layout_metrics.csv`](./mariana_presentation_results/08_dfh_anchor_layout_metrics.csv).

Provenance and charge-anchor assumptions: [`08_dfh_anchor_provenance.json`](./mariana_presentation_results/08_dfh_anchor_provenance.json).
