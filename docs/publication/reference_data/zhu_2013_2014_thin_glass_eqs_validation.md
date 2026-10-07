# Zhu 2013/2014 thin-float-glass rate-capability EQS validation

## Purpose

This study asks how much of the experimentally observed improvement with thinner float-glass electrodes is explained by the passive electrical factor `rho*d` when all variants use the same nonlinear deposited-charge closure.

External references:

- W. Zhu et al., **“Study on the rate capability of MRPCs assembled with thin glass,”** 2013 IEEE Nuclear Science Symposium and Medical Imaging Conference, DOI `10.1109/NSSMIC.2013.6829460`.
- W. Zhu et al., **“A thin float glass MRPC for the outer region of CBM-TOF wall,”** *Nuclear Instruments and Methods in Physics Research A* **735** (2014) 277–282, DOI `10.1016/j.nima.2013.09.044`.
- CBM Progress Report 2013, contribution “A thin glass MRPC developed for the outer region of CBM-TOF wall.”

This is an EQS mechanism validation, not a fitted reproduction of the efficiency curves.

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

## Experimental rate-capability references

Two related source summaries are deliberately retained rather than silently choosing one:

1. The 2013 IEEE conference abstract reports approximately `500`, `750`, and `3200 Hz/cm2` for 0.70, 0.50, and 0.35 mm glass.
2. The CBM Progress Report contribution uses a 90% efficiency criterion and gives approximately `500`, `1000`, and `3000 Hz/cm2` for the same three thicknesses.

The small difference between these summaries is external-source provenance, not a repository uncertainty to be averaged away.

## Controlled source closure

All thickness variants use the same `lippmann_riegler_qEg_lut`. The nominal comparison field is set to 100 kV/cm, or 2500 V per 250 um gap, so that all three electrical variants start from an identical gas-field operating point in the field range represented by the Riegler timing-RPC source data.

This operating point is a repository comparison convention; it is not claimed to be the exact beam-test high voltage.

The gas mixture of the Zhu source detector is not asserted here because the presently verified source material used for this validation does not establish it strongly enough for a quantitative microscopic transfer. Consequently, the Riegler LUT is again a common controlled closure rather than a validated gas model for the Zhu chamber.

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

## EQS result

The successful workflow on commit `d6855952b7b868bfdd45848c1593d9f6d51d52b1` produced:

| thickness | Phi_E95 [Hz/cm2] | Phi_E90 [Hz/cm2] | Phi_E95 relative to 0.70 mm | inverse-RA prediction | conference relative rate | progress-report relative rate |
|---:|---:|---:|---:|---:|---:|---:|
| 0.70 mm | 615.686 | 2677.321 | 1.000000 | 1.000000 | 1.0 | 1.0 |
| 0.50 mm | 841.831 | 3661.093 | 1.367306 | 1.367442 | 1.5 | 2.0 |
| 0.35 mm | 1202.849 | 5230.069 | 1.953673 | 1.953488 | 6.4 | 6.0 |

The electrical `Phi_E95` ratios follow inverse `rho*d` essentially exactly. This is the expected behavior of the controlled EQS mechanism.

The experimentally inferred rate-capability improvement, especially for the 0.35 mm chamber, is substantially stronger than the passive `rho*d` prediction. That discrepancy is scientifically useful. It means the observed efficiency threshold cannot be identified one-to-one with a fixed fractional field-sag threshold under the present common `q(E)` closure.

Possible contributions include the efficiency/threshold observable, avalanche and gas-response differences, operating-voltage choices, irradiation/time structure, recovery statistics, and other detector details. Those are hypotheses for subsequent tests, not conclusions established by this calculation.

## Interpretation

This validation cleanly separates two statements:

1. **Electrical mechanism:** the EQS solver reproduces the expected `1/(rho*d)` scaling of a fixed field-sag criterion.
2. **Full detector performance:** the experimental 0.35 mm improvement is much larger, so additional response physics and/or the mapping from field to measured efficiency matters.

That makes the thin-glass study complementary to the Liu benchmark. Liu provides a nearly ideal confirmation of the resistance-area relative prediction; Zhu provides a controlled case where the same electrical scaling is present but is not sufficient to reproduce the full experimental rate-capability ratio.

## Reproduction

Run:

```bash
python scripts/validation/run_more_rate_capability_validations.py
```

The committed summary is `zhu_2013_2014_thin_glass_eqs_metrics.csv`. Full CSV scans and field, voltage-drop, charge and current figures are generated under `results/validation/more_rate_capability/` by the dedicated CI workflow.
