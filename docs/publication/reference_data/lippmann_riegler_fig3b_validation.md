# Lippmann–Riegler high-rate validation

## Scope

This note documents a reproducible validation of the planar high-rate EQS model against the classical timing-RPC calculation of C. Lippmann, W. Riegler and A. Kalweit, *Rate effects in resistive plate chambers*, Nucl. Phys. B Proc. Suppl. 158 (2006) 127–130.

The benchmark reproduces the two cases shown together in their Fig. 3b:

1. a constant mean avalanche charge, \(q_{\rm av}=\mathrm{const}\);
2. a field-dependent mean avalanche charge, \(q_{\rm av}=q_{\rm av}(E)\).

The second closure is taken from the 0.3 mm timing-RPC avalanche simulations of C. Lippmann and W. Riegler, *Space charge effects in Resistive Plate Chambers*, Nucl. Instrum. Meth. A 517 (2004) 54–76, Fig. 11a. The digitized 0.1, 0.2 and 0.3 mm curves are archived separately in this directory.

The purpose is not to reproduce the event-by-event stochastic fluctuations of the original Monte Carlo. It is to verify that the present distributed EQS model reproduces the same **mean high-rate field reduction** in the homogeneous planar limit.

## Archived source data

The raw digitized literature inputs are stored as:

- `lippmann_riegler_fig3b_reference_points.csv`: digitized Fig. 3b mean-field reductions for both the constant-\(q\) and field-dependent-\(q\) series;
- `lippmann_riegler_fig11a_total_signal_charge.csv`: digitized Fig. 11a mean total signal charge versus electric field for 0.1, 0.2 and 0.3 mm gaps;
- `lippmann_riegler_fig11a_reconstructed.svg`: reconstruction of the original charge-vs-field curves;
- `lippmann_riegler_fig11a_reference.md`: source and interpretation notes for those microscopic curves.

The digitized source values are preserved at full precision and are never overwritten by interpolated or rescaled versions.

## RPC configuration used for the benchmark

The rate-effect calculation corresponds to a planar single-gap timing RPC with

\[
b=0.3\ \mathrm{mm},
\qquad
E_0=100\ \mathrm{kV/cm}=10\ \mathrm{kV/mm},
\]

\[
V_{\rm gap}=3\ \mathrm{kV},
\qquad
\rho=10^{12}\ \Omega\,\mathrm{cm},
\]

and a total resistive thickness

\[
a=3\ \mathrm{mm}.
\]

The original Riegler–Lippmann geometry contains one 3 mm resistive plate and one ideal electrode. The current `RPC2DNodalTemporal` implementation constructs two resistive plates for a one-gap model. For this **stationary planar validation only**, the same total resistance-area product is represented by two 1.5 mm plates with the same resistivity:

\[
2\times1.5\ \mathrm{mm}=3\ \mathrm{mm}.
\]

This gives exactly the same stationary resistive voltage drop

\[
\Delta V=\rho a j
\]

and therefore exactly the same Fig. 3b DC limit. This equivalent representation is not claimed to reproduce the detailed one-plate transient relaxation spectrum.

No spacer is present in the benchmark. In the numerical setup the spacer is placed outside the active domain so that the geometry remains strictly planar and homogeneous.

## Governing stationary relation

For uniform particle flux \(\Phi\) and mean deposited charge \(q_{\rm av}\),

\[
j=\Phi q_{\rm av}.
\]

In the planar stationary limit,

\[
\Delta E_{\rm gap}
=-\frac{\rho a}{b}\,\Phi q_{\rm av}.
\]

With the benchmark parameters this becomes

\[
\boxed{
\delta_E[\%]
=-0.01\,\Phi[\mathrm{Hz/cm^2}]\,q_{\rm av}[\mathrm{pC}]
}
\]

where

\[
\delta_E
=100\frac{\langle E\rangle-E_0}{E_0}.
\]

## Test 1: constant avalanche charge

For

\[
q_{\rm av}=3\ \mathrm{pC},
\]

the exact DC prediction is

\[
\boxed{
\delta_E[\%]=-0.03\,\Phi[\mathrm{Hz/cm^2}]
}
\]

and the current EQS solver reproduces this relation to floating-point precision.

| Flux [Hz/cm²] | EQS [%] | Exact DC [%] | Digitized Lippmann–Riegler [%] |
|---:|---:|---:|---:|
| 20 | -0.6000 | -0.6000 | -0.5638 |
| 100 | -3.0000 | -3.0000 | -2.9131 |
| 200 | -6.0000 | -6.0000 | -5.9264 |
| 300 | -9.0000 | -9.0000 | -8.8207 |

The small difference between the exact DC line and the digitized Monte Carlo markers is consistent with finite Monte Carlo statistics and plot digitization uncertainty, and agrees with the authors' statement that the mean discrete-charge Monte Carlo follows the DC prediction.

## Test 2: field-dependent avalanche charge

The nonlinear closure is based on the digitized 0.3 mm timing-RPC curve from Fig. 11a of Lippmann & Riegler (2004):

\[
q_{\rm av}=q_{\rm av}(E).
\]

The timing-RPC microscopic calculations are documented at approximately 970 mbar. The high-rate comparison is therefore performed using the reduced-field mapping

\[
\frac{E_{970}}{970}
=
\frac{E_{1013}}{1013},
\]

or

\[
\boxed{
E_{970}=E_{1013}\frac{970}{1013}
}
\]

before interpolating the digitized 0.3 mm charge curve.

Thus the closure used by the EQS calculation is

\[
\boxed{
q_{\rm av}(E)
=
q_{\rm Fig11a}
\left(E\frac{970}{1013}\right).
}
\]

At the nominal field \(E_0=10\ \mathrm{kV/mm}\), this mapping gives approximately

\[
q_{\rm av}(E_0)\simeq3.09\ \mathrm{pC},
\]

which is consistent with the approximately 3 pC charge scale used in the constant-charge benchmark.

For each flux, the EQS problem is solved self-consistently because the field modifies the avalanche charge and the avalanche charge modifies the resistive field reduction:

\[
E
\longrightarrow
q_{\rm av}(E)
\longrightarrow
j=\Phi q_{\rm av}(E)
\longrightarrow
E.
\]

The comparison is:

| Flux [Hz/cm²] | EQS with pressure-rescaled \(q(E)\) [%] | Digitized Fig. 3b [%] | Residual [percentage points] |
|---:|---:|---:|---:|
| 100 | -2.4492 | -2.3681 | -0.0811 |
| 200 | -4.0695 | -4.1159 | +0.0463 |
| 300 | -5.2219 | -5.4691 | +0.2472 |
| 400 | -6.1032 | -6.4965 | +0.3933 |
| 500 | -6.9860 | -7.4487 | +0.4627 |
| 600 | -7.7315 | -8.1754 | +0.4440 |

The RMS discrepancy is

\[
\boxed{0.326\ \text{percentage points}.}
\]

The validation deliberately does **not** use the unscaled Fig. 11a field axis directly. The microscopic charge curve is interpreted through the reduced-field pressure mapping before it is used in the rate calculation.

The remaining residual should not be overinterpreted. The published material does not expose the exact interpolation, pressure convention, gas-density convention, or numerical preprocessing used between the 2004 microscopic curve and the 2006 rate calculation. The reference points themselves were also digitized from figures rather than obtained from an author-supplied numerical table.

## Combined validation figure

The two benchmark cases are shown together, matching the content structure of the original Lippmann–Riegler Fig. 3b:

![Lippmann–Riegler Fig. 3b validation](lippmann_riegler_fig3b_validation.svg)

- filled circles: digitized Lippmann–Riegler constant-\(q\) points;
- open circles: digitized Lippmann–Riegler field-dependent-\(q\) points;
- solid line/squares: present EQS result for \(q_{\rm av}=3\) pC;
- dashed line/diamonds: present EQS result using the pressure-rescaled 0.3 mm \(q_{\rm av}(E)\) curve.

The corresponding machine-readable values are stored in `lippmann_riegler_fig3b_validation.csv`.

## Validation status

The benchmark establishes two complementary results:

1. **Constant-charge planar DC limit:** passed exactly. The current EQS solver reproduces the analytic relation \(\delta_E=-0.03\Phi\%\) for \(q_{\rm av}=3\) pC.
2. **Field-dependent avalanche feedback:** reproduced closely and independently from the digitized microscopic \(q_{\rm av}(E)\) curve after the required reduced-field pressure mapping, with an RMS difference of 0.326 percentage points relative to the digitized Fig. 3b data.

This makes Fig. 3b a useful baseline validation for the homogeneous one-gap limit before applying the same EQS machinery to multigap systems, spacer geometries, heterogeneous materials and eventually the nonlocal deposition-response matrix \(K\).

## Reproducibility

A regression test is stored at

`tests/test_lippmann_riegler_fig3b_validation.py`.

It checks that:

- the constant-3 pC planar case reproduces the exact DC field reduction;
- the pressure-rescaled 0.3 mm \(q(E)\) closure remains within the documented Fig. 3b agreement envelope.

The digitized data files in this directory are the source of truth for the literature reference values.
