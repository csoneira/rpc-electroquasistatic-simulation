# Lippmann–Riegler high-rate validation

## Scope

This note documents a reproducible validation of the planar high-rate EQS model against the classical timing-RPC calculation of C. Lippmann, W. Riegler and A. Kalweit, *Rate effects in resistive plate chambers*, Nucl. Phys. B Proc. Suppl. 158 (2006) 127–130.

The benchmark reproduces the two cases shown together in their Fig. 3b:

1. a constant mean avalanche charge, \(q_{\rm av}=\mathrm{const}\);
2. a field-dependent mean avalanche charge, \(q_{\rm av}=q_{\rm av}(E)\).

The second closure is taken from the 0.3 mm timing-RPC avalanche simulations of C. Lippmann and W. Riegler, *Space charge effects in Resistive Plate Chambers*, Nucl. Instrum. Meth. A 517 (2004) 54–76, Fig. 11a. The digitized 0.1, 0.2 and 0.3 mm curves are archived separately in this directory.

The purpose is not to reproduce the event-by-event stochastic fluctuations of the original Monte Carlo. It is to verify that the present distributed EQS model reproduces the same **mean high-rate field reduction** in the homogeneous planar limit.

## What is compared in the original Fig. 3b

The distinction between the plotted objects is important. In the published figure:

- the **symbols** are the mean field reductions obtained from the discrete-charge Monte Carlo histograms;
- the **DC model is a line**, calculated with Eq. 6 of the paper;
- the open symbols and broken line correspond to the field-dependent avalanche-charge case;
- the filled symbols and straight line correspond to the constant-avalanche-charge case.

The authors state explicitly that the average Monte Carlo field reduction is the same as the DC-model prediction.

There is therefore no separate published set of “DC markers” to digitize. In this repository the DC line is additionally **sampled at the nominal flux values** and stored numerically alongside the Monte Carlo and EQS values. This makes the three-way comparison explicit:

\[
\boxed{
\text{Lippmann--Riegler Monte Carlo}
\quad\text{vs}\quad
\text{DC Eq. 6}
\quad\text{vs}\quad
\text{present EQS}
}
\]

For the constant-\(q\) branch, the DC values are exact consequences of Eq. 6. For the field-dependent branch, the DC values stored here use the same recovered, pressure-mapped \(q_{\rm av}(E)\) closure as the EQS validation. They are therefore a reconstruction of the published DC calculation rather than an independent digitization of the broken line.

## Archived source data

The raw digitized literature inputs are stored as:

- `lippmann_riegler_fig3b_reference_points.csv`: digitized Fig. 3b Monte Carlo mean-field reductions for both the constant-\(q\) and field-dependent-\(q\) series;
- `lippmann_riegler_2004_fig11a_digitized.csv`: digitized Fig. 11a mean total signal charge versus electric field for 0.1, 0.2 and 0.3 mm gaps;
- `lippmann_riegler_fig11a_reconstructed.svg`: reconstruction of the original charge-vs-field curves;
- `lippmann_riegler_fig11a_reference.md`: source and interpretation notes for those microscopic curves;
- `lippmann_riegler_fig3b_validation.csv`: combined Monte Carlo, DC-model and EQS comparison table.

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

## Governing DC relation

For uniform particle flux \(\Phi\) and mean deposited charge \(q_{\rm av}\),

\[
j=\Phi q_{\rm av}.
\]

Equation 6 of Lippmann, Riegler and Kalweit gives, in the stationary planar limit,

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

This is the DC reference used throughout the validation.

## Test 1: constant avalanche charge

For

\[
q_{\rm av}=3\ \mathrm{pC},
\]

the DC prediction is

\[
\boxed{
\delta_E[\%]=-0.03\,\Phi[\mathrm{Hz/cm^2}].
}
\]

The present EQS solver reproduces this relation to floating-point precision.

| Flux [Hz/cm²] | Lippmann–Riegler MC [%] | DC Eq. 6 [%] | Present EQS [%] | MC − DC [pp] | EQS − DC [pp] |
|---:|---:|---:|---:|---:|---:|
| 20 | -0.5638 | -0.6000 | -0.6000 | +0.0362 | 0.0000 |
| 100 | -2.9131 | -3.0000 | -3.0000 | +0.0869 | 0.0000 |
| 200 | -5.9264 | -6.0000 | -6.0000 | +0.0736 | 0.0000 |
| 300 | -8.8207 | -9.0000 | -9.0000 | +0.1793 | 0.0000 |

The small offset of the digitized Monte Carlo symbols from the exact DC line is compatible with finite Monte Carlo statistics and plot digitization uncertainty. The important solver check is

\[
\boxed{
\delta_E^{\rm EQS}=\delta_E^{\rm DC}
}
\]

to numerical precision.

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

Thus the closure used in both the reconstructed DC calculation and the EQS calculation is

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

consistent with the approximately 3 pC charge scale used in the constant-charge benchmark.

For each flux, the DC equation is solved self-consistently because the field modifies the avalanche charge and the avalanche charge modifies the resistive field reduction:

\[
E
\longrightarrow
q_{\rm av}(E)
\longrightarrow
j=\Phi q_{\rm av}(E)
\longrightarrow
E.
\]

The full three-way comparison is:

| Flux [Hz/cm²] | Lippmann–Riegler MC [%] | DC Eq. 6 with mapped \(q(E)\) [%] | Present EQS [%] | MC − DC [pp] | EQS − DC [pp] |
|---:|---:|---:|---:|---:|---:|
| 100 | -2.3681 | -2.4492 | -2.4492 | +0.0811 | 0.0000 |
| 200 | -4.1159 | -4.0695 | -4.0695 | -0.0463 | 0.0000 |
| 300 | -5.4691 | -5.2219 | -5.2219 | -0.2472 | 0.0000 |
| 400 | -6.4965 | -6.1032 | -6.1032 | -0.3933 | 0.0000 |
| 500 | -7.4487 | -6.9860 | -6.9860 | -0.4627 | 0.0000 |
| 600 | -8.1754 | -7.7315 | -7.7315 | -0.4440 | 0.0000 |

The RMS difference between the reconstructed DC/EQS curve and the digitized published Monte Carlo means is

\[
\boxed{0.326\ \text{percentage points}.}
\]

The EQS and reconstructed DC values coincide to numerical precision, as they must in this homogeneous stationary limit.

The remaining difference to the published Monte Carlo should not be overinterpreted. The published material does not expose the exact interpolation, pressure convention, gas-density convention or numerical preprocessing used between the 2004 microscopic curve and the 2006 rate calculation. The reference Monte Carlo points were also digitized from a figure rather than obtained from an author-supplied numerical table.

## Combined validation figure

The validation figure follows the logic of the original Fig. 3b while adding the present EQS solution:

![Lippmann–Riegler Fig. 3b validation](lippmann_riegler_fig3b_validation.svg)

- **solid line:** DC Eq. 6 for \(q_{\rm av}=3\) pC;
- **broken line:** DC Eq. 6 using the pressure-mapped \(q_{\rm av}(E)\) closure;
- **filled circles:** digitized Lippmann–Riegler Monte Carlo means for constant \(q_{\rm av}\);
- **open circles:** digitized Lippmann–Riegler Monte Carlo means for field-dependent \(q_{\rm av}(E)\);
- **open squares:** present EQS results for constant \(q_{\rm av}=3\) pC;
- **open diamonds:** present EQS results for the pressure-mapped \(q_{\rm av}(E)\) closure.

The corresponding machine-readable values are stored in `lippmann_riegler_fig3b_validation.csv`.

## Validation status

The benchmark establishes three complementary facts:

1. **Constant-charge planar DC limit:** passed exactly. The current EQS solver reproduces Eq. 6, \(\delta_E=-0.03\Phi\%\), for \(q_{\rm av}=3\) pC.
2. **Field-dependent stationary DC limit:** passed exactly for the recovered pressure-mapped \(q_{\rm av}(E)\) closure. The distributed EQS solution collapses to the same nonlinear DC fixed point.
3. **Comparison with the published discrete-charge Monte Carlo:** close agreement. The field-dependent case differs from the digitized Fig. 3b means by 0.326 percentage points RMS.

This makes Fig. 3b a useful baseline validation for the homogeneous one-gap limit before applying the same EQS machinery to multigap systems, spacer geometries, heterogeneous materials and eventually the nonlocal deposition-response matrix \(K\).

## Reproducibility

A regression test is stored at

`tests/test_lippmann_riegler_fig3b_validation.py`.

It checks that:

- the constant-3 pC planar case reproduces the exact DC field reduction;
- the pressure-rescaled field-dependent EQS solution reproduces the corresponding DC-model samples to numerical precision;
- the same field-dependent solution remains within the documented agreement envelope with the digitized published Monte Carlo means.

The digitized data files in this directory remain the source of truth for the literature reference values.
