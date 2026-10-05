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

See:

`lippmann_riegler_fig11a_total_signal_charge.csv`

Columns:

- `gap_mm`
- `field_kV_per_mm`
- `average_total_signal_charge_pC`

## Important interpretation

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

## Numerical note relevant to Fig. 3b

Direct linear interpolation of the digitized 0.3 mm curve gives

\[
q_{\rm av}(10\ \mathrm{kV/mm})\approx4.77\ \mathrm{pC}.
\]

This is not identical to the approximately 3 pC constant-charge reference implied by the constant-Q Fig. 3b line. Therefore the raw Fig. 11a curve and the rate-paper Fig. 3b cannot simply be assumed to share an identical absolute normalization without checking conventions.

Two diagnostics are useful and must remain clearly labelled as diagnostics rather than source facts:

1. **Reduced-field/pressure mapping.** The Timing-RPC avalanche simulations are documented at about 970 mbar, whereas a nominal standard-pressure comparison may be interpreted at 1013 mbar. Matching \(E/p\) maps
   \[
   E_{970}=E_{1013}\frac{970}{1013},
   \]
   which yields \(q_{\rm av}\approx3.09\) pC at nominal \(10\) kV/mm.

2. **Shape-only normalization.** Multiplying the complete 0.3 mm curve by a constant factor so that \(q(10\ \mathrm{kV/mm})=3\) pC preserves the field dependence while matching the constant-charge baseline. This is a useful diagnostic but is not documented by the authors as their procedure.

Neither adjustment should replace the raw digitized dataset. The raw points above are the archival reference.
