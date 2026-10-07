# Lippmann–Riegler high-rate validation

## Scope

This note documents a reproducible validation of the planar high-rate EQS model against the classical timing-RPC calculation of C. Lippmann, W. Riegler and A. Kalweit, *Rate effects in resistive plate chambers*, Nucl. Phys. B Proc. Suppl. 158 (2006) 127–130.

The benchmark reproduces the two cases shown together in their Fig. 3b:

1. a constant mean avalanche charge, \(q_{\rm av}=\mathrm{const}\);
2. a field-dependent mean avalanche charge, \(q_{\rm av}=q_{\rm av}(E)\).

The second closure is taken from the 0.3 mm timing-RPC avalanche simulations of C. Lippmann and W. Riegler, *Space charge effects in Resistive Plate Chambers*, Nucl. Instrum. Meth. A 517 (2004) 54–76, Fig. 11a. The digitized 0.1, 0.2 and 0.3 mm curves are archived separately in this directory.

The purpose is not to reproduce the event-by-event stochastic fluctuations of the original Monte Carlo. It is to verify that the present distributed EQS model reproduces the same **mean high-rate field-reduction mechanism** in the homogeneous planar limit.

## What is compared in the original Fig. 3b

The distinction between the plotted objects is important. In the published figure:

- the **symbols** are the mean field reductions obtained from the discrete-charge Monte Carlo histograms;
- the **DC model is a line**, calculated with Eq. 6 of the paper;
- one branch uses a constant average avalanche charge;
- the other branch lets the total avalanche charge change with the electric field.

The accompanying 2005 Lippmann-Riegler-Kalweit presentation states that the timing-RPC benchmark uses a 0.3 mm gas gap at 3 kV, hence \(E_0=100\) kV/cm, and obtains the field-dependent average total signal charge from simulated HV-dependent data. The presentation also uses 3 pC as the representative constant-charge scale.

There is no separate published numerical table for the DC line. In this repository the DC curve is reconstructed and sampled at the same nominal flux values as the digitized Monte Carlo points.

## Archived source data

The raw digitized literature inputs are stored as:

- `lippmann_riegler_fig3b_reference_points.csv`: digitized Fig. 3b Monte Carlo mean-field reductions for both series;
- `lippmann_riegler_2004_fig11a_digitized.csv`: digitized Fig. 11a mean total signal charge versus electric field for 0.1, 0.2 and 0.3 mm gaps;
- `lippmann_riegler_fig11a_reconstructed.svg`: reconstruction of the original charge-vs-field curves;
- `lippmann_riegler_fig11a_reference.md`: source and transformation notes;
- `lippmann_riegler_fig3b_validation.csv`: combined Monte Carlo, reconstructed DC-model and EQS comparison table.

The digitized source values are preserved at full precision and are never overwritten by interpolated, pressure-mapped or normalized values.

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

and total resistive thickness

\[
a=3\ \mathrm{mm}.
\]

The original geometry contains one 3 mm resistive plate and one ideal electrode. The current `RPC2DNodalTemporal` one-gap model constructs two resistive plates. For this **stationary planar validation only**, the same total resistance-area product is represented by two 1.5 mm plates with the same resistivity:

\[
2\times1.5\ \mathrm{mm}=3\ \mathrm{mm}.
\]

This preserves the stationary voltage drop \(\Delta V=\rho a j\). It is not claimed to reproduce the detailed one-plate transient relaxation spectrum.

No spacer is present in the benchmark.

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

| Flux [Hz/cm²] | Lippmann–Riegler MC [%] | DC Eq. 6 [%] | Present EQS [%] | MC − DC [pp] |
|---:|---:|---:|---:|---:|
| 20 | -0.5638 | -0.6000 | -0.6000 | +0.0362 |
| 100 | -2.9131 | -3.0000 | -3.0000 | +0.0869 |
| 200 | -5.9264 | -6.0000 | -6.0000 | +0.0736 |
| 300 | -8.8207 | -9.0000 | -9.0000 | +0.1793 |

## Test 2: field-dependent avalanche charge

### Step A: reduced-field pressure mapping

The microscopic 0.3 mm charge curve is documented at approximately 970 mbar. The high-rate benchmark is treated at nominal 1013 mbar, so equal reduced field gives

\[
\frac{E_{970}}{970}
=
\frac{E_{1013}}{1013},
\]

or

\[
\boxed{
E_{970}=E_{1013}\frac{970}{1013}.
}
\]

The pressure-only closure is therefore

\[
q_{\rm pressure}(E)
=q_{\rm Fig11a}\!\left(E\frac{970}{1013}\right).
\]

At the reference field \(E_0=10\) kV/mm this digitized/interpolated curve gives

\[
q_{\rm pressure}(E_0)=3.09355\ \mathrm{pC}.
\]

### Step B: common 3 pC reference-charge anchor

The revised validation additionally aligns the field-dependent branch with the companion constant-charge benchmark at the zero-rate operating point. A single global multiplicative factor is applied to the pressure-mapped charge curve:

\[
S_q
=\frac{3.000\ \mathrm{pC}}{3.09355\ \mathrm{pC}}
=0.96976.
\]

The validation closure becomes

\[
\boxed{
q_{\rm anchored}(E)
=S_q\,q_{\rm Fig11a}\!\left(E\frac{970}{1013}\right),
}
\]

with

\[
\boxed{q_{\rm anchored}(E_0)=3.000\ \mathrm{pC}.}
\]

This extra factor is a **repository benchmark-alignment convention**. It is motivated by comparing the field-dependent reconstruction with the 3 pC reference branch at the same 3 kV / 0.3 mm operating point; it is not asserted to be a normalization formula stated by Lippmann, Riegler or Kalweit.

It is also intentionally local to this Fig. 3b validation. The raw Fig. 11a data and the generic production `lippmann_riegler_qEg_lut` are not globally multiplied by \(S_q\).

### Self-consistent stationary solution

For each flux, the field-dependent DC equation is solved self-consistently:

\[
E
\longrightarrow
q_{\rm anchored}(E)
\longrightarrow
j=\Phi q_{\rm anchored}(E)
\longrightarrow
E.
\]

The revised comparison is:

| Flux [Hz/cm²] | Lippmann–Riegler MC [%] | DC Eq. 6, pressure + 3 pC anchor [%] | Present EQS [%] | MC − DC [pp] |
|---:|---:|---:|---:|---:|
| 100 | -2.3681 | -2.3902 | -2.3902 | +0.0221 |
| 200 | -4.1159 | -3.9872 | -3.9872 | -0.1287 |
| 300 | -5.4691 | -5.1312 | -5.1312 | -0.3378 |
| 400 | -6.4965 | -5.9906 | -5.9906 | -0.5058 |
| 500 | -7.4487 | -6.8622 | -6.8622 | -0.5865 |
| 600 | -8.1754 | -7.6049 | -7.6049 | -0.5705 |

The EQS and reconstructed DC values coincide to numerical precision, as they must in this homogeneous stationary limit.

## Does the 3 pC normalization improve agreement?

For the **current digitization**, the answer depends on what is meant by “improve”.

The pressure-only reconstruction had an RMS difference from the six digitized field-dependent Monte Carlo means of

\[
0.326\ \text{percentage points}.
\]

After enforcing the common 3 pC zero-rate reference charge, the RMS difference is

\[
\boxed{0.420\ \text{percentage points}.}
\]

Thus the explicit 3 pC anchor improves the lowest-rate 100 Hz/cm² point substantially, from about 0.081 pp to about 0.022 pp, and makes the normalization of the two Fig. 3b branches conceptually cleaner. It does **not**, with the current digitized Fig. 11a shape, improve the global six-point RMS.

This distinction is worth preserving. A single multiplicative charge normalization can align the zero-rate reference scale, but it cannot correct differences in the **shape** of the recovered \(q(E)\) curve. At the larger rates the self-consistent solution samples lower fields, where the present digitization/pressure mapping falls below what would be needed to reproduce the published MC means exactly.

Both the former pressure-only columns and the new pressure-plus-3-pC-anchor columns remain in `lippmann_riegler_fig3b_validation.csv` so this effect is auditable rather than hidden.

## Combined validation figure

The main validation figure now uses the pressure-mapped, 3 pC-anchored field-dependent reconstruction:

![Lippmann–Riegler Fig. 3b validation](lippmann_riegler_fig3b_validation.svg)

- blue branch: constant \(q_{\rm av}=3\) pC;
- orange branch: field-dependent \(q_{\rm av}(E)\), pressure mapped and normalized to \(q(E_0)=3\) pC;
- filled circles: digitized Lippmann–Riegler Monte Carlo means;
- solid lines: reconstructed DC Eq. 6;
- open diamonds: present EQS results.

## Validation status

The benchmark establishes four separate facts:

1. **Constant-charge planar DC limit:** passed exactly.
2. **Field-dependent stationary DC limit:** passed exactly for the selected transformed \(q(E)\) closure.
3. **Reference operating-point normalization:** the revised field-dependent closure satisfies \(q(E_0)=3.000\) pC by construction after the pressure mapping.
4. **Comparison with the published discrete-charge Monte Carlo:** agreement remains close but is not exact; the current 3 pC-anchored reconstruction has 0.420 pp RMS over the six digitized field-dependent points.

The first two items validate the EQS solver in the planar stationary limit. The third is a benchmark convention. The fourth tests how well the recovered microscopic charge closure reproduces the literature rate curve and should not be conflated with solver verification.

## Reproducibility

The regression test is stored at

`tests/test_lippmann_riegler_fig3b_validation.py`.

It checks that:

- the constant-3 pC planar case reproduces the exact DC field reduction;
- the pressure-mapped field-dependent table is globally scaled so that \(q(E_0)=3\) pC;
- the EQS solution reproduces the corresponding nonlinear DC samples to numerical precision;
- the result remains inside a documented tolerance envelope relative to the digitized literature MC means.

The raw digitized data files remain the source of truth for the literature reference values.
