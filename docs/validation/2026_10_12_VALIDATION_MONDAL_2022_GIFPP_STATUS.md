# Mondal 2022 GIF++ validation status

## Current status

Branch: `validation-mondal-2022-gifpp`

The first electrical validation stage has been implemented and executed successfully. The Mariana presentation branch is untouched.

The canonical nodal EQS solver is configured as the planar single-gap RPC reported by Mondal et al.:

- one 2.0 mm gas gap;
- two 2.0 mm HPL/bakelite resistive electrodes;
- electrode bulk resistivity `4.0e10 ohm cm`;
- applied voltage 9.5 kV for the primary rate scan;
- no spacer geometry;
- zero passive gas/spacer conductivity in the initial stationary validation, so the avalanche/rate-induced resistive voltage loss is isolated from the separately measured dark-current mechanism.

The measured strip-hit rate is used as the initial proxy for the event-rate variable entering `j = Phi*q_dep`. This is an explicit approximation, not a claim of one physical avalanche event per strip hit.

## Numerical regression against Mondal Eq. (1)

Mondal et al. use the planar rate-capability relation

`Delta V = Phi * rho * t * <Q>`

with `t` the total resistive-electrode thickness.

The validation script scans:

- strip-hit-rate proxy: 0 to 15 kHz/cm2 in 0.25 kHz/cm2 increments;
- constant deposited-charge hypotheses: 0.5, 1, 2, 4, 6 and 10 pC per proxy event.

Across the complete scan, the maximum absolute difference between the canonical EQS result and Mondal Eq. (1) is

`9.094947e-13 V`.

Thus the implemented planar chamber reproduces the expected stationary Ohmic voltage-loss limit to numerical precision. This is a regression/consistency result, not yet an experimental efficiency validation.

For the reported material parameters, the voltage loss simplifies to

`Delta V [V] = 0.016 * rate[Hz/cm2] * q[pC]`.

Selected values at 9.5 kV applied HV are:

| strip-hit-rate proxy | q | Delta V | EQS effective gap voltage | E_eff/E0 |
|---:|---:|---:|---:|---:|
| 6 kHz/cm2 | 0.5 pC | 48 V | 9.452 kV | 0.9949 |
| 6 kHz/cm2 | 1 pC | 96 V | 9.404 kV | 0.9899 |
| 6 kHz/cm2 | 2 pC | 192 V | 9.308 kV | 0.9798 |
| 6 kHz/cm2 | 4 pC | 384 V | 9.116 kV | 0.9596 |
| 6 kHz/cm2 | 6 pC | 576 V | 8.924 kV | 0.9394 |
| 6 kHz/cm2 | 10 pC | 960 V | 8.540 kV | 0.8989 |
| 10 kHz/cm2 | 0.5 pC | 80 V | 9.420 kV | 0.9916 |
| 10 kHz/cm2 | 1 pC | 160 V | 9.340 kV | 0.9832 |
| 10 kHz/cm2 | 2 pC | 320 V | 9.180 kV | 0.9663 |
| 10 kHz/cm2 | 4 pC | 640 V | 8.860 kV | 0.9326 |
| 10 kHz/cm2 | 6 pC | 960 V | 8.540 kV | 0.8989 |
| 10 kHz/cm2 | 10 pC | 1600 V | 7.900 kV | 0.8316 |

These values must not be interpreted as charge measurements. They show the electrical response conditional on an assumed constant `q_dep`.

## Automated outputs

The workflow produces:

- `constant_q_voltage_rate_scan.csv`;
- `Vgap_vs_hit_rate_q_sensitivity.png`;
- `EoverE0_vs_hit_rate_q_sensitivity.png`;
- `electrical_scan_summary.txt`;
- `DIGITIZATION_NEEDED.txt` until the experimental curves are supplied.

The focused charge-closure and HV-reaction tests passed before the scan.

## Experimental data still required

The next stage requires numerical digitization of two published curves. No visually guessed data have been inserted.

### Mondal Fig. 8

Low-rate muon efficiency versus applied HV.

Target file:

`data/experimental/mondal_2022/efficiency_vs_hv.csv`

Columns:

`hv_V,efficiency_percent,efficiency_uncertainty_percent`

This defines the independent empirical detector response `epsilon_exp(V)`.

### Mondal Fig. 11

Muon efficiency versus strip-hit rate at 9.5 kV.

Target file:

`data/experimental/mondal_2022/efficiency_vs_hit_rate.csv`

Columns:

`hit_rate_Hz_cm2,efficiency_percent,efficiency_uncertainty_percent`

This is the primary experimental rate-capability curve.

## Validation that will run automatically once the CSVs exist

The script already implements:

1. a smooth three-parameter logistic fit to the digitized low-rate `epsilon(V)` curve;
2. forward mapping `V_gap_EQS(rate) -> epsilon_exp(V_gap_EQS)` for every explicit constant-q hypothesis;
3. overlay against the digitized measured efficiency-versus-hit-rate data;
4. inverse mapping from measured efficiency back to an inferred effective voltage where the low-rate curve is safely invertible;
5. rejection of inverse points within 2% of the fitted efficiency plateau, where the inverse becomes ill-conditioned;
6. CSV export of predicted efficiencies and efficiency-inferred effective voltages.

No `q_dep` value is fitted to the efficiency-versus-rate curve in this first implementation. If a later charge/current observable constrains `q_dep` independently, that constraint should be introduced before calling the efficiency comparison a predictive experimental validation.

## Interpretation

The present result establishes that the repository can represent the Mondal chamber's stationary resistive voltage-loss mechanism exactly in the planar limit. The scientifically interesting test has not yet occurred: whether an independently specified `q_dep` together with the calculated voltage loss reproduces the measured efficiency degradation.
