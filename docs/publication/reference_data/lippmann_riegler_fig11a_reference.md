# Lippmann–Riegler avalanche-charge reference curves

## Source

Digitized from C. Lippmann and W. Riegler, *Space charge effects in Resistive Plate Chambers*, Nucl. Instrum. Meth. A 517 (2004) 54–76, DOI: 10.1016/j.nima.2003.08.174, Fig. 11a.

The same curves appear in C. Lippmann's dissertation, *Detector Physics of Resistive Plate Chambers*, as Fig. 6.15, captioned as the **average total signal charge of simulated avalanches in Timing RPCs with 0.1 mm to 0.3 mm gap widths versus applied electric field**.

The digitized points in this directory were supplied manually and are intentionally preserved at full numerical precision.

## Reconstructed plot

![Reconstructed Lippmann–Riegler avalanche-charge curves](lippmann_riegler_fig11a_reconstructed.svg)

The ordinate is logarithmic. Units are:

- x: applied electric field, kV/mm;
- y: average total signal charge, pC.

The 0.3 mm Timing-RPC curve is the one relevant to the rate-effect validation discussed in Lippmann, Riegler and Kalweit (2006). The dissertation explicitly describes the broad operational space-charge region for the 0.3 mm Timing RPC as approximately 9–11 kV/mm.

## Machine-readable data

The canonical source table is:

`lippmann_riegler_2004_fig11a_digitized.csv`

Columns:

- `gap_mm`
- `field_kV_per_mm`
- `mean_total_signal_charge_pC`

The raw digitized data are archival reference values. They should remain unchanged even when a later validation requires a pressure or reduced-field transformation.

## Physical role of the data

This dataset is an **avalanche/total-signal-charge closure**, not a macroscopic rate curve. The intended high-rate calculation is self-consistent:

\[
q=q_{\rm av}(E),
\qquad
j=\Phi q_{\rm av}(E),
\]

with the field then determined by the resistive/EQS response.

For the planar one-gap DC limit used in the rate paper,

\[
\frac{\Delta E}{E_0}
=-\frac{\rho a}{bE_0}\Phi q_{\rm av}(E).
\]

For the benchmark parameters \(a=3\) mm, \(b=0.3\) mm, \(\rho=10^{12}\ \Omega\,\mathrm{cm}\), and \(E_0=100\ \mathrm{kV/cm}=10\ \mathrm{kV/mm}\), this becomes

\[
\delta_E[\%]=-0.01\,\Phi[\mathrm{Hz/cm^2}]\,q_{\rm av}[\mathrm{pC}].
\]

## Pressure / reduced-field mapping used for the Fig. 3b validation

The Timing-RPC microscopic avalanche calculation is documented at approximately 970 mbar. For the nominal 1013 mbar high-rate benchmark, the archived validation uses equal reduced field,

\[
\frac{E_{970}}{970}
=
\frac{E_{1013}}{1013},
\]

so that

\[
\boxed{
E_{970}=E_{1013}\frac{970}{1013}.
}
\]

The 0.3 mm microscopic lookup used in the rate calculation is therefore

\[
\boxed{
q_{\rm av}(E_{1013})
=
q_{\rm Fig11a}
\left(E_{1013}\frac{970}{1013}\right).
}
\]

At the nominal operating field \(E_{1013}=10\ \mathrm{kV/mm}\), this gives approximately

\[
q_{\rm av}\simeq3.09\ \mathrm{pC},
\]

consistent with the approximately 3 pC scale used in the constant-charge rate benchmark.

The raw untransformed Fig. 11a field axis is **not** used directly as the production validation closure. The source data remain raw in the CSV; the pressure transformation is applied only when constructing the high-rate benchmark.

The combined rate validation is documented in `lippmann_riegler_fig3b_validation.md`.
