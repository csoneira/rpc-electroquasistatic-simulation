# Zhu 2013/2014 thin-float-glass rate-capability EQS validation

## Purpose

This study asks how much of the experimentally observed improvement with thinner float-glass electrodes is explained by the passive electrical factor `rho*d` when all variants use the same nonlinear deposited-charge closure. A second comparison then repeats the calculation at the three reported working-voltage settings instead of forcing a common nominal field.

External references:

- W. Zhu et al., **“Study on the rate capability of MRPCs assembled with thin glass,”** 2013 IEEE Nuclear Science Symposium and Medical Imaging Conference, DOI `10.1109/NSSMIC.2013.6829460`.
- W. Zhu et al., **“A thin float glass MRPC for the outer region of CBM-TOF wall,”** *Nuclear Instruments and Methods in Physics Research A* **735** (2014) 277–282, DOI `10.1016/j.nima.2013.09.044`.
- CBM TOF technical-design documentation describing the same March 2013 Dubna beam-test series.

These are EQS mechanism/sensitivity validations, not fitted reproductions of the efficiency curves.

## Source geometry and material data

The source detector is a symmetric double-stack chamber with two five-gap stacks, 250 um gas gaps, eight readout strips, and an active area of approximately 20 x 12.5 cm2. One electrically representative five-gap stack is modeled here because the quantity under test is the relative electrode-thickness dependence within a stack.

Three float-glass thicknesses are compared:

| glass thickness | reported bulk resistivity |
|---:|---:|
| 0.70 mm | `4.2e12 ohm cm` |
| 0.50 mm | `4.3e12 ohm cm` |
| 0.35 mm | `4.3e12 ohm cm` |

The 0.35 mm plates were produced by polishing the 0.50 mm glass, and the source paper reports that the measured bulk resistivity remained unchanged.

The source paper explicitly writes the high-rate DC voltage-drop relation in the form

`V_drop = q_bar * phi * rho * d`,

which makes this thickness series an especially clean test of the repository's macroscopic EQS machinery.

## Experimental rate-capability and irradiation provenance

Two related source summaries are deliberately retained rather than silently choosing one:

1. The 2013 IEEE conference abstract reports approximately `500`, `750`, and `3200 Hz/cm2` for 0.70, 0.50, and 0.35 mm glass and describes the deuteron irradiation as uniform.
2. The CBM TOF technical-design documentation uses a 90% efficiency criterion and gives approximately `500`, `1000`, and `3000 Hz/cm2` for the same three thicknesses. It also explicitly states that the counter was exposed only on a spot rather than over the full surface and that this leads to an overestimate of the rate capability.

The apparent difference in irradiation wording is retained as source provenance. It is not silently resolved by the repository.

The controlled validation scans below remain spatially uniform so that the electrical thickness and working-voltage effects are isolated. The production solver now supports `uniform`, `gaussian`, `box`/`square`, and mesh-resolved `delta` irradiation profiles plus runtime-registered custom density functions. This makes a localized-irradiation sensitivity study possible without modifying the EQS law. However, no Gaussian width, box size, or other beam shape is invented for Zhu because the verified source material used here does not specify a quantitative beam-density profile. See `docs/model_reference/2026_10_07_MODEL_IRRADIATION_PROFILES.md`.

Because the canonical field model is x-z and translationally invariant in y, its localized profiles represent x-localized stripes, not finite circular x-y spots. A true two-dimensional surface beam spot would require extending the field model dimensionality.

## Controlled common-field source closure

All thickness variants use the same `lippmann_riegler_qEg_lut`. The first comparison sets the nominal field to 100 kV/cm, or 2500 V per 250 um gap, so that all three electrical variants start from an identical gas-field operating point in the field range represented by the Riegler timing-RPC source data.

This operating point is a repository comparison convention; it is not claimed to be the exact beam-test high voltage.

The gas mixture of the Zhu source detector is not asserted here because the presently verified source material used for this validation does not establish it strongly enough for a quantitative microscopic transfer. Consequently, the Riegler LUT is a common controlled closure rather than a validated gas model for the Zhu chamber.

Passive gas leakage is set to zero so the test isolates event-driven deposition plus resistive-electrode voltage sag.

## Statistics and retained observables

The compact electrical thresholds are:

- `Phi_E95`: stationary median effective gas field reaches 0.95 E0;
- `Phi_E90`: reaches 0.90 E0;
- `Phi_E80`: reaches 0.80 E0 if crossed within the configured scan range.

The scan additionally stores the complete field-versus-flux curve, per-gap fields, field spread, glass voltage drop, deposited charge, source current density, terminal reaction current, direct boundary-flux current, and residual/conservation diagnostics.

Thus the interpretation is not reduced to the 0.95 statistic.

## Passive resistance-area expectation

For six plates in one five-gap stack, `RA = sum rho_i d_i`. Relative to the 0.70 mm chamber:

- 0.50 mm inverse-RA prediction: `1.367442`;
- 0.35 mm inverse-RA prediction: `1.953488`.

## Common-field EQS result

The common-100-kV/cm calculation gives:

| thickness | Phi_E95 [Hz/cm2] | Phi_E90 [Hz/cm2] | Phi_E95 relative to 0.70 mm | inverse-RA prediction | conference relative rate | TDR relative rate |
|---:|---:|---:|---:|---:|---:|---:|
| 0.70 mm | 615.686 | 2677.321 | 1.000000 | 1.000000 | 1.0 | 1.0 |
| 0.50 mm | 841.831 | 3661.093 | 1.367306 | 1.367442 | 1.5 | 2.0 |
| 0.35 mm | 1202.849 | 5230.069 | 1.953673 | 1.953488 | 6.4 | 6.0 |

The electrical `Phi_E95` ratios follow inverse `rho*d` essentially exactly. This is the expected behavior of the controlled EQS mechanism.

The experimentally inferred rate-capability improvement, especially for the 0.35 mm chamber, is substantially stronger than the passive `rho*d` prediction. Therefore the source's efficiency-defined rate threshold cannot be identified one-to-one with a fixed fractional field-sag threshold under the present common `q(E)` closure.

## Reported working-voltage comparison

The CBM TOF technical-design documentation reports working-HV magnitudes of 6.8, 6.7, and 6.6 kV for the 0.70, 0.50, and 0.35 mm chambers after a low-flux HV scan.

The chamber is a symmetric differential double stack. The repository therefore interprets those reported values as the magnitude of each opposite-polarity supply. One five-gap stack then spans `2*|HV|`. This gives:

| thickness | source working-HV magnitude | modeled five-gap stack voltage | voltage per 250 um gap | nominal E0 |
|---:|---:|---:|---:|---:|
| 0.70 mm | 6.8 kV | 13.6 kV | 2720 V | 108.8 kV/cm |
| 0.50 mm | 6.7 kV | 13.4 kV | 2680 V | 107.2 kV/cm |
| 0.35 mm | 6.6 kV | 13.2 kV | 2640 V | 105.6 kV/cm |

The source paragraph reports the three HV magnitudes but does not itself write the factor-of-two conversion algebraically. The conversion above is therefore an explicit repository interpretation of the symmetric opposite-polarity double-stack bias, not a claimed verbatim source statement.

The reported-working-voltage scan deliberately keeps all other controlled assumptions unchanged: same transferred Riegler `q(E,gap)` LUT, zero passive gas leakage, uniform irradiation, and the same stationary EQS solver.

The successful numerical scan gives:

| thickness | E0 [kV/cm] | Phi_E95 [Hz/cm2] | Phi_E90 [Hz/cm2] | Phi_E95 relative to 0.70 mm | inverse-RA prediction | TDR relative rate |
|---:|---:|---:|---:|---:|---:|---:|
| 0.70 mm | 108.8 | 254.047 | 899.444 | 1.000000 | 1.000000 | 1.0 |
| 0.50 mm | 107.2 | 401.179 | 1455.993 | 1.579154 | 1.367442 | 2.0 |
| 0.35 mm | 105.6 | 660.472 | 2525.400 | 2.599805 | 1.953488 | 6.0 |

Using the three working voltages therefore raises the predicted 0.35/0.70 `Phi_E95` ratio from `1.9537` to `2.5998`, a factor `1.3308` above the pure common-field resistance-area scaling. It is a substantial change, but it remains far below the approximately sixfold experimental 90%-efficiency ratio.

This increase is understandable within the source law and does not represent a new passive electrical mechanism. At the zero-rate working fields the transferred Riegler closure gives mean deposited charges of approximately:

| thickness | E0 [kV/cm] | q_dep(E0) [pC/event/gap] |
|---:|---:|---:|
| 0.70 mm | 108.8 | 2.409 |
| 0.50 mm | 107.2 | 2.116 |
| 0.35 mm | 105.6 | 1.862 |

At the interpolated `E/E0=0.95` crossings the corresponding values are approximately 1.517, 1.294, and 1.106 pC/event/gap, while the required glass-stack voltage drops are exactly about 680, 670, and 660 V. Thus the thinner chambers benefit not only from smaller `rho*d` but, under this transferred nonlinear closure, from lower deposited charge at their slightly lower operating fields.

Because the Riegler closure is transferred from a different microscopic source configuration, the quantitative size of this additional factor is a **controlled model sensitivity**, not a validated prediction of the Zhu gas avalanche charge. The robust conclusion is narrower: preserving the source's working-voltage ordering moves the EQS field-sag ratio in the experimentally observed direction and materially increases it, but still does not reproduce the full experimental rate-capability ratio.

## Interpretation

This validation now separates three statements:

1. **Electrical thickness mechanism:** at a common field, the EQS solver reproduces the expected `1/(rho*d)` scaling of a fixed field-sag criterion essentially exactly.
2. **Working-voltage sensitivity:** retaining the reported working voltages and the same nonlinear `q(E)` closure increases the 0.35/0.70 `Phi_E95` ratio from about 1.95 to about 2.60.
3. **Experimental observable:** the reported efficiency-defined rate-capability ratio remains much larger, so the common transferred `q(E)` plus stationary uniform EQS field-sag threshold is not sufficient to reproduce the full detector-performance ratio.

The localized-irradiation capability added to the production source layer permits the spatial-distribution assumption to be studied next without changing `q_dep` or the passive EQS equations. Such a study must use an explicitly stated profile and normalization and should not be presented as a quantitative Zhu beam reproduction unless a defensible beam-density profile is available.

This keeps the Zhu study complementary to the Liu benchmark. Liu provides a nearly ideal confirmation of the resistance-area relative prediction; Zhu provides a controlled case where the same electrical scaling is present, the actual operating-field choice adds a measurable nonlinear-source effect, and the full experimental rate-capability ratio remains larger.

## Reproduction

Common-field study:

```bash
python scripts/validation/run_more_rate_capability_validations.py
```

Reported-working-voltage study:

```bash
python scripts/validation/run_zhu_working_voltage_validation.py
```

Committed summaries:

- `docs/publication/reference_data/zhu_2013_2014_thin_glass_eqs_metrics.csv`
- `docs/publication/reference_data/zhu_2013_2014_working_voltage_eqs_metrics.csv`

Full CSV scans and field, voltage-drop, charge and current figures are generated under `results/validation/more_rate_capability/` by the dedicated CI workflow.
