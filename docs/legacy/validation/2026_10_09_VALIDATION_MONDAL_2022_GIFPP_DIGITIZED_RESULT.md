# Mondal 2022 GIF++ — digitized experimental rate-response result

## Status

This note records the first quantitative comparison using digitized data from Mondal et al., NIM A 1025 (2022) 166042.

The data were supplied manually from:

- Fig. 8: low-rate muon efficiency versus applied HV;
- Fig. 11: muon efficiency versus measured strip-hit rate at 9.5 kV.

No experimental uncertainty bars are available in the source plots used here, so the fit uncertainties below are regression uncertainties only and must not be interpreted as full experimental uncertainties.

## 1. Low-rate detector response

The digitized Fig. 8 points are fit with

\[
\epsilon(V)=\frac{\epsilon_{\rm plateau}}{1+\exp[-(V-V_{50})/w]}.
\]

The fitted parameters are:

- plateau = 96.5949 %;
- V50 = 8600.00 V;
- width = 110.650 V.

The raw digitized plateau points are preserved. In particular, the final point near 10.0 kV is not removed even though it lies below the preceding plateau values. The fitted response remains monotonic because it is used as an invertible detector-response map, not as an interpolation through every fluctuation.

## 2. Efficiency-inferred effective gap voltage

Using the inverse of the fitted low-rate response, every digitized Fig. 11 point lies far enough below the plateau to give a stable inferred effective voltage.

| strip-hit rate [kHz/cm2] | measured efficiency [%] | inferred V_eff [kV] |
|---:|---:|---:|
| 5.6361 | 91.0305 | 8.9092 |
| 6.6534 | 89.0367 | 8.8729 |
| 7.5806 | 87.0206 | 8.8442 |
| 8.4521 | 86.0125 | 8.8318 |
| 9.9673 | 82.9884 | 8.8001 |
| 11.0184 | 78.0376 | 8.7589 |
| 12.7947 | 69.9955 | 8.7071 |
| 14.0992 | 65.0224 | 8.6799 |

Thus the experimentally inferred effective gap voltage decreases from about 8.91 kV to 8.68 kV over the measured rate interval, while the externally applied voltage remains 9.5 kV.

## 3. Canonical EQS electrical baseline

For the Mondal planar geometry, the canonical EQS model reproduces the stationary Ohmic voltage-drop law

\[
\Delta V = \Phi\,\rho\,t\,q
\]

with a maximum numerical difference of 9.1e-13 V over the constant-q sensitivity scan.

The geometry used is:

- one 2 mm gas gap;
- two 2 mm HPL electrodes;
- bulk resistivity 4e10 ohm cm;
- applied HV 9.5 kV;
- strip-hit rate used as a proxy for the event-rate coordinate;
- no spacer geometry in this planar validation.

## 4. Constant-q forward comparison

The predeclared constant-q sensitivity scan uses 0.5, 1, 2, 4, 6 and 10 pC per strip-hit-rate proxy event.

No single constant-q value reproduces the full measured efficiency-versus-rate curve.

Among the predefined grid, q = 4 pC is the closest overall scale, but it still gives an efficiency RMSE of about 8.15 percentage points across the eight digitized Fig. 11 points. A continuous constant-q fit to the same efficiency data gives q approximately 3.79 pC with RMSE approximately 6.74 percentage points. This fitted value is a diagnostic only: because the same Fig. 11 data determine q, it is not an independent validation.

## 5. Efficiency-implied equivalent deposited charge

For each measured point, one may combine the efficiency-inferred voltage loss with Mondal's planar Ohmic relation and ask what constant charge would be required at that operating point:

\[
q_{\rm equiv}=\frac{V_{\rm applied}-V_{\rm eff}^{\rm inferred}}{\Phi\,\rho\,t}.
\]

Here `Phi` is the measured strip-hit rate used as a proxy for the event rate, so `q_equiv` must not be called a directly measured avalanche charge.

| strip-hit rate [kHz/cm2] | inferred V_eff [kV] | q_equiv [pC/proxy event] |
|---:|---:|---:|
| 5.6361 | 8.9092 | 6.551 |
| 6.6534 | 8.8729 | 5.891 |
| 7.5806 | 8.8442 | 5.407 |
| 8.4521 | 8.8318 | 4.941 |
| 9.9673 | 8.8001 | 4.389 |
| 11.0184 | 8.7589 | 4.204 |
| 12.7947 | 8.7071 | 3.873 |
| 14.0992 | 8.6799 | 3.635 |

The inferred equivalent charge decreases systematically as the detector moves to lower effective field. This is qualitatively consistent with the need for a field-dependent deposited-charge closure q_dep(E), rather than a rate-independent constant-q source.

## 6. Interpretation

What is validated at this stage:

- the canonical EQS solver reproduces the expected planar resistive voltage-drop law for the Mondal geometry;
- the digitized low-rate efficiency curve provides a usable empirical map between gap voltage and detection efficiency;
- the measured efficiency-rate curve can be transformed into an experimentally inferred effective-voltage-rate curve.

What is not yet independently validated:

- the absolute q_dep(E) closure;
- the identification of one strip hit with one physical avalanche event;
- the inferred q_equiv values as direct avalanche-charge measurements.

The strongest next step would be to constrain q_dep independently from measured detector current/charge data, or from an experimentally appropriate charge-vs-field measurement, and then predict Fig. 11 without using Fig. 11 to tune the source closure.
