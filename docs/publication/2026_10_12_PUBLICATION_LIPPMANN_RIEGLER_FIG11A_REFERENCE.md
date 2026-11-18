# Lippmann–Riegler Fig. 11a digitized reference and Fig. 3b validation

## Purpose

This document preserves the digitized charge-vs-field curves from Fig. 11a of:

C. Lippmann and W. Riegler, *Space charge effects in Resistive Plate Chambers*, Nuclear Instruments and Methods A **517** (2004) 54–76.

These curves are valuable microscopic reference data for the high-rate RPC validation based on:

C. Lippmann, W. Riegler and A. Kalweit, *Rate effects in resistive plate chambers*, Nuclear Physics B Proceedings Supplements **158** (2006) 127–130.

The data below were manually digitized from the published figure and should be retained unchanged as reference input.

## Reconstructed Fig. 11a

![Reconstructed Fig. 11a](./figures/lippmann_riegler_2004_fig11a_reconstructed.svg)

The machine-readable data are stored in:

`../../data/physics_inputs/lippmann_riegler_qE/source_curves.csv`

Columns:
- `gap_mm`
- `field_kV_per_mm`
- `mean_total_signal_charge_pC`

## Important interpretation

The 2006 rate-effect calculation does not fundamentally use a direct law `q_av(flux)`. The intended closure is a microscopic mean charge depending on the instantaneous/effective gap field,

\[
q_{\rm av}=q_{\rm micro}(E),
\]

and the flux dependence emerges self-consistently through the resistive field drop.

For the planar benchmark,

\[
E = E_0 - \frac{\rho a}{b}\Phi q(E).
\]

For the specific Fig. 3b configuration with \(E_0=10\,\mathrm{kV/mm}\), this can be written conveniently as

\[
E[\mathrm{kV/mm}] = 10 - \frac{\Phi[\mathrm{Hz/cm^2}]\,q[\mathrm{pC}]}{1000}.
\]

## Direct use of the digitized 0.3 mm curve

Using direct piecewise-linear interpolation of the digitized 0.3 mm Fig. 11a curve gives:

| Flux [Hz/cm²] | Predicted reduction [%] | Digitized Fig. 3b [%] | Residual [percentage points] |
|---:|---:|---:|---:|
| 100 | -3.3417 | -2.3681 | -0.9736 |
| 200 | -5.4983 | -4.1159 | -1.3824 |
| 300 | -7.0096 | -5.4691 | -1.5406 |
| 400 | -8.1404 | -6.4965 | -1.6439 |
| 500 | -9.0127 | -7.4487 | -1.5640 |
| 600 | -9.7061 | -8.1754 | -1.5307 |

RMS discrepancy: approximately **1.46 percentage points**.

Thus the raw Fig. 11a curve, interpreted literally on the nominal field axis, does not reproduce Fig. 3b quantitatively.

## Pressure-scaling diagnostic

A potentially important consistency issue is that the 2004 timing-RPC charge simulations around the relevant section are described at approximately **970 mbar**, while transport quantities are also quoted at **1013 mbar**. As a diagnostic only, not as source data, the Fig. 11a field coordinate was evaluated at

\[
E_{\rm lookup}=E_{\rm nominal}\frac{970}{1013}.
\]

This makes the 0.3 mm charge at nominal \(10\,\mathrm{kV/mm}\) approximately 3 pC, consistent with the constant-charge reference used in the rate study.

The resulting self-consistent predictions are:

| Flux [Hz/cm²] | Predicted reduction [%] | Digitized Fig. 3b [%] | Residual [percentage points] |
|---:|---:|---:|---:|
| 100 | -2.4492 | -2.3681 | -0.0811 |
| 200 | -4.0695 | -4.1159 | +0.0463 |
| 300 | -5.2219 | -5.4691 | +0.2472 |
| 400 | -6.1032 | -6.4965 | +0.3933 |
| 500 | -6.9860 | -7.4487 | +0.4627 |
| 600 | -7.7315 | -8.1754 | +0.4440 |

RMS discrepancy: approximately **0.33 percentage points**.

This scaling substantially improves the agreement, but it must remain labeled as an inference/diagnostic until the pressure convention used to transfer Fig. 11a into the 2006 rate calculation is documented explicitly.

## Validation plot

![Fig. 3b q(E) validation](./figures/lippmann_riegler_2006_fig3b_qE_validation.svg)

Machine-readable results are stored in:

`reference_data/lippmann_riegler_2006_fig3b_qE_validation.csv`

## Current conclusion

1. The constant-\(q=3\) pC case is reproduced exactly by the EQS stationary solution.
2. The nonlinear high-rate case is correctly formulated as a self-consistent \(q(E)\) problem, not a direct \(q(\Phi)\) parametrization.
3. Literal interpolation of Fig. 11a gives too much field reduction.
4. A pressure-scaled interpretation nearly reconciles the 2004 microscopic charge curve with the 2006 high-rate Fig. 3b.
5. The raw digitized curves are preserved separately from all inferred transformations under `data/physics_inputs/lippmann_riegler_qE/` because they are evaluated by the production closure.
