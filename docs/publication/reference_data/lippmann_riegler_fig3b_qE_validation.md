# Validation of the field-dependent avalanche-charge closure against Lippmann–Riegler Fig. 3b

## Goal

Use the digitized 0.3 mm avalanche-charge curve from Lippmann & Riegler (NIM A 517, 2004, Fig. 11a) as the microscopic closure

\[
q_{\rm av}=q_{\rm av}(E)
\]

and predict the nonlinear high-rate mean-field reduction shown in Lippmann, Riegler & Kalweit (2006), Fig. 3b.

The macroscopic benchmark parameters are

\[
a=3\ \mathrm{mm},\qquad
b=0.3\ \mathrm{mm},\qquad
\rho=10^{12}\ \Omega\,\mathrm{cm},
\]

\[
V_0=3\ \mathrm{kV},\qquad
E_0=100\ \mathrm{kV/cm}=10\ \mathrm{kV/mm}.
\]

For the uniform planar stationary case the current EQS formulation reduces exactly to

\[
\delta_E[\%]
=
-0.01\,\Phi[\mathrm{Hz/cm^2}]\,q_{\rm av}(E)[\mathrm{pC}],
\]

with

\[
E=E_0\left(1+\frac{\delta_E}{100}\right).
\]

This nonlinear equation is solved self-consistently for every flux.

## Reference Fig. 3b points

The digitized field-dependent-charge points are:

| Flux [Hz/cm²] | Fig. 3b field reduction [%] |
|---:|---:|
| 100 | -2.368050 |
| 200 | -4.115897 |
| 300 | -5.469068 |
| 400 | -6.496476 |
| 500 | -7.448708 |
| 600 | -8.175411 |

## Test A: raw Fig. 11a curve used directly

Linear interpolation of the digitized 0.3 mm curve is used with no rescaling.

| Flux [Hz/cm²] | Prediction [%] | Fig. 3b [%] | Residual [pp] |
|---:|---:|---:|---:|
| 100 | -3.341687 | -2.368050 | -0.973637 |
| 200 | -5.498303 | -4.115897 | -1.382406 |
| 300 | -7.009649 | -5.469068 | -1.540581 |
| 400 | -8.140398 | -6.496476 | -1.643922 |
| 500 | -9.012721 | -7.448708 | -1.564013 |
| 600 | -9.706124 | -8.175411 | -1.530713 |

RMS discrepancy:

\[
\boxed{1.456\ \text{percentage points}}
\]

The raw Fig. 11a closure therefore does **not** reproduce Fig. 3b quantitatively when its electric-field axis is identified directly with the rate-model field.

A useful diagnostic is

\[
q_{\rm Fig11a}(10\ \mathrm{kV/mm})\approx4.77\ \mathrm{pC},
\]

whereas the constant-charge Fig. 3b benchmark is consistent with approximately 3 pC.

## Test B: reduced-field pressure mapping, 970 mbar -> 1013 mbar

The underlying Timing-RPC avalanche calculations are documented at approximately 970 mbar. As a physically motivated diagnostic, match the reduced field \(E/p\) to a nominal 1013 mbar rate calculation:

\[
E_{970}
=
E_{1013}\frac{970}{1013}.
\]

The microscopic lookup is therefore evaluated at

\[
q(E)=q_{\rm Fig11a}\left(E\frac{970}{1013}\right).
\]

At nominal \(E_0=10\) kV/mm this gives

\[
q(E_0)\approx3.09\ \mathrm{pC},
\]

which is close to the 3 pC scale independently visible in the rate-study material.

Results:

| Flux [Hz/cm²] | Prediction [%] | Fig. 3b [%] | Residual [pp] |
|---:|---:|---:|---:|
| 100 | -2.449192 | -2.368050 | -0.081142 |
| 200 | -4.069547 | -4.115897 | +0.046349 |
| 300 | -5.221851 | -5.469068 | +0.247217 |
| 400 | -6.103220 | -6.496476 | +0.393256 |
| 500 | -6.985959 | -7.448708 | +0.462749 |
| 600 | -7.731451 | -8.175411 | +0.443960 |

RMS discrepancy:

\[
\boxed{0.326\ \text{percentage points}}
\]

This is a much closer reproduction. However, the 2006 rate paper/slides do not explicitly document this 970-to-1013 mbar conversion, so it must remain labelled as a **physically motivated interpretation**, not as a proven reconstruction of the authors' exact preprocessing.

## Test C: preserve Fig. 11a shape but normalize q(10 kV/mm)=3 pC

A second diagnostic preserves the field dependence of the digitized 0.3 mm curve while multiplying all charges by

\[
S=\frac{3\ \mathrm{pC}}{q_{\rm Fig11a}(10\ \mathrm{kV/mm})}
\approx0.6286.
\]

Results:

| Flux [Hz/cm²] | Prediction [%] | Fig. 3b [%] | Residual [pp] |
|---:|---:|---:|---:|
| 100 | -2.360744 | -2.368050 | +0.007306 |
| 200 | -3.980486 | -4.115897 | +0.135411 |
| 300 | -5.291474 | -5.469068 | +0.177595 |
| 400 | -6.334643 | -6.496476 | +0.161833 |
| 500 | -7.191417 | -7.448708 | +0.257291 |
| 600 | -7.908595 | -8.175411 | +0.266816 |

RMS discrepancy:

\[
\boxed{0.189\ \text{percentage points}}
\]

This is numerically excellent, but it is not an independent validation because the 3 pC normalization is taken from the same rate-study benchmark family. It should therefore be used only as a diagnostic of whether the **shape** of the 2004 microscopic charge curve is consistent with the 2006 nonlinear rate response.

## Interpretation

The most important conclusion is that the **shape** of the 0.3 mm Lippmann–Riegler microscopic charge-vs-field curve is strongly consistent with the nonlinear Fig. 3b rate response.

The remaining ambiguity is the absolute charge/field convention connecting the 2004 microscopic curve to the 2006 rate calculation. Possible contributors include pressure normalization / reduced-field convention, different charge definitions or normalizations, and digitization uncertainty. The available rate-study presentation states only that simulated average total signal charge as a function of HV is used; it does not expose the exact numerical preprocessing.

Therefore:

- constant-Q validation: **passed exactly** for the planar EQS/DC limit;
- field-dependent q(E) validation using the raw 2004 data: **qualitatively correct but not quantitatively identical**;
- field-dependent q(E) with the physically motivated 970/1013 E/p mapping: **close agreement, RMS 0.326 percentage points**;
- field-dependent q(E) after a single 3 pC normalization: **very close shape agreement, RMS 0.189 percentage points**, but not an independent validation.

The machine-readable comparison is stored in `lippmann_riegler_fig3b_qE_validation.csv`.
