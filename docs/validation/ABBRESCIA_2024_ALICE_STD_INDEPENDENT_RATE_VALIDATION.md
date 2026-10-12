# Abbrescia et al. 2024 ALICE STD — independent rate/current EQS validation

## Purpose

This study tests the macroscopic irradiation-loading chain

\[
\Phi \rightarrow q_{\rm dep} \rightarrow j=\Phi q_{\rm dep}
\rightarrow RI \rightarrow V_{\rm gas}
\]

against independent measurements from the ALICE single-gap RPC operated with the standard gas mixture in Abbrescia et al., *High-rate tests on resistive plate chambers operated with eco-friendly gas mixtures*, EPJC 84 (2024) 300.

The target is deliberately narrower than a full efficiency model: test whether the measured irradiation rate and deposited-current scale reproduce the observed resistive voltage loss in the production EQS solver. Residual changes of the efficiency plateau and sigmoid width after the published `RI` correction are not claimed to be explained by this macroscopic model.

## Experimental inputs

Digitized experimental data are stored under
`data/experimental/abbrescia_2024/` and loaded through the analysis-side
external-data API.

- Fig. 12, ALICE + STD: efficiency versus the authors' corrected `HV_gas` for ABS=0, 10 and 2.2.
- Fig. 12, same panel: current density versus `HV_gas`; the digitized raw secondary-axis coordinate is retained and converted with an independently digitized three-point axis calibration.
- Fig. 14, ALICE + STD: gamma-cluster counting rate versus absorbed dose, measured at `HV_knee`.

The Fig. 14 points used for the two Fig. 12 irradiation conditions are:

| Condition | Dose [uGy/h] | gamma cluster rate [Hz/cm2] |
|---|---:|---:|
| ABS=10 | 510.204 | 71.8059 |
| ABS=2.2 | 2069.515 | 267.972 |

The paper uses approximately `R = 1e7 ohm` for the ALICE chamber in the Fig. 12 correction. With a 50 x 50 cm2 chamber and two 2 mm resistive electrodes, this corresponds to an effective planar resistivity of `6.25e10 ohm cm`. This value is used only to reproduce the resistance represented by the authors' correction; it is not relabelled as a separate direct bulk-resistivity measurement.

## Matching rate and current at the same operating point

Fig. 14 rates are measured at `HV_knee`, so they must not be combined with current measurements at arbitrary HV.

For each irradiated condition:

1. fit the digitized Fig. 12 efficiency curve with the paper's sigmoid convention;
2. define `HV_knee` at 95% of that condition's fitted plateau;
3. interpolate the calibrated current density at that same `HV_gas`;
4. interpolate the source-off current at the same `HV_gas` and subtract it;
5. combine the irradiation-induced current with the independently measured Fig. 14 gamma-cluster rate.

Thus

\[
q_{\gamma,\rm knee}
=
\frac{J_{\rm irradiated}(HV_{\rm knee})-J_0(HV_{\rm knee})}
{\Phi_\gamma(HV_{\rm knee})}.
\]

This quantity is an effective unconditional charge per counted gamma cluster for this experimental rate definition. It should not be confused with a microscopic single-avalanche charge distribution.

## Experimental charge-scale consistency

The two independent irradiation conditions give:

| Condition | HVgas,knee [V] | Jgamma [nA/cm2] | Phi [Hz/cm2] | qgamma [pC] | gamma RI drop [V] |
|---|---:|---:|---:|---:|---:|
| ABS=10 | 9795.41 | 3.2379 | 71.8059 | 45.0917 | 80.95 |
| ABS=2.2 | 10038.28 | 12.6138 | 267.972 | 47.0711 | 315.34 |

The independently inferred charge scales differ by only **4.295%** relative to their mean.

This agreement is non-trivial because the measured gamma-cluster rate changes by a factor of about 3.73 between the two conditions.

## Leave-one-condition-out production-EQS test

The stronger test does not use each condition's own charge to reproduce itself.

The production nodal EQS solver is run for the 2 mm single-gap / 2 mm + 2 mm resistive-electrode geometry with the resistance corresponding to the authors' `R=1e7 ohm` correction.

### Anchor at ABS=10, predict ABS=2.2

Use only

\[
q_{\gamma}=45.0917\ {\rm pC}
\]

from ABS=10, then supply the independent ABS=2.2 rate `267.972 Hz/cm2`.

Result:

- measured irradiation-induced current density: `12.6138 nA/cm2`;
- EQS prediction: approximately `12.083 nA/cm2`;
- current error: **-4.205%**;
- measured irradiation-induced RI drop: `315.34 V`;
- EQS-predicted drop: `302.08 V`;
- error in predicted `HV_gas`: **+13.261 V**.

### Anchor at ABS=2.2, predict ABS=10

Use only

\[
q_{\gamma}=47.0711\ {\rm pC}
\]

from ABS=2.2, then supply the independent ABS=10 rate `71.8059 Hz/cm2`.

Result:

- measured irradiation-induced current density: `3.2379 nA/cm2`;
- EQS prediction: approximately `3.380 nA/cm2`;
- current error: **+4.390%**;
- measured irradiation-induced RI drop: `80.95 V`;
- EQS-predicted drop: `84.50 V`;
- error in predicted `HV_gas`: **-3.553 V**.

No target efficiency-vs-rate point is used to normalize the source in either cross-prediction.

## What this validates

Within the digitization precision and the experimental definition of gamma-cluster rate, these data provide a strong validation of the macroscopic chain

\[
j=\Phi q_{\rm dep}
\quad\text{followed by}\quad
\text{resistive EQS voltage redistribution}.
\]

A charge scale obtained from one irradiation condition predicts the independently measured current and resistive voltage drop at the other irradiation condition to about 4% in current and within about 13 V in gap voltage.

This is materially stronger than simply reproducing `V=V0-RI`: the source amplitude is constrained at one experimental rate and transported to a second, independent rate through the production EQS model.

## What this does not validate

The already-corrected Fig. 12 efficiency curves do not overlap perfectly. Their fitted plateau, width and knee retain a rate dependence after the `RI` correction. Therefore this result does **not** establish that all high-rate efficiency degradation is caused by the mean resistive voltage drop.

Possible residual microscopic/local detector effects remain outside this specific validation. The defensible claim is that the **charge deposition -> current -> resistive field-loss mechanism implemented in the repository is quantitatively consistent with the experimental current/rate scaling and voltage drop for these two ALICE STD irradiation conditions**.

## Reproduction

Run:

```bash
python scripts/validation/run_abbrescia_2024_fig12_digitized.py
python scripts/validation/run_abbrescia_2024_independent_rate_validation.py
```

Key generated outputs:

- `results/validation/abbrescia_2024_ecogas_alice/fig14_knee_charge_inference.csv`
- `results/validation/abbrescia_2024_ecogas_alice/independent_rate_EQS_cross_validation.csv`
- `results/validation/abbrescia_2024_ecogas_alice/experimental_q_knee_from_current_and_rate.png`
- `results/validation/abbrescia_2024_ecogas_alice/independent_rate_current_cross_validation.png`
- `results/validation/abbrescia_2024_ecogas_alice/independent_rate_validation_summary.txt`

The dedicated GitHub Actions workflow also runs focused charge-closure and HV-reaction tests before the validation scripts.
