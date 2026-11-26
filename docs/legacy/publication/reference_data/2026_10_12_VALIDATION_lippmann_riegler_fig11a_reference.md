# Lippmann–Riegler avalanche-charge reference curves

## Source

Digitized from C. Lippmann and W. Riegler, *Space charge effects in Resistive Plate Chambers*, Nucl. Instrum. Meth. A 517 (2004) 54–76, DOI: 10.1016/j.nima.2003.08.174, Fig. 11a.

The same curves appear in C. Lippmann's dissertation, *Detector Physics of Resistive Plate Chambers*, as Fig. 6.15, captioned as the **average total signal charge of simulated avalanches in Timing RPCs with 0.1 mm to 0.3 mm gap widths versus applied electric field**.

The digitized points in this directory were supplied manually and are intentionally preserved at full numerical precision.

## Reconstructed plot

![Reconstructed Lippmann–Riegler avalanche-charge curves](./lippmann_riegler_fig11a_reconstructed.svg)

The ordinate is logarithmic. Units are:

- x: applied electric field, kV/mm;
- y: average total signal charge, pC.

The 0.3 mm Timing-RPC curve is the one relevant to the rate-effect validation discussed in Lippmann, Riegler and Kalweit (2006). The dissertation explicitly describes the broad operational space-charge region for the 0.3 mm Timing RPC as approximately 9–11 kV/mm.

## Machine-readable data

The canonical source table is:

`data/physics_inputs/lippmann_riegler_qE/source_curves.csv`

Columns:

- `gap_mm`
- `field_kV_per_mm`
- `mean_total_signal_charge_pC`

The raw digitized data are archival reference values. They remain unchanged even when a validation applies a pressure/reduced-field transformation or a separate benchmark normalization.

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

The Timing-RPC microscopic avalanche calculation is documented at approximately 970 mbar. For the nominal 1013 mbar high-rate benchmark, the validation uses equal reduced field,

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

Equivalently, the digitized field coordinates are mapped to 1013 mbar through

\[
E_{1013}=E_{970}\frac{1013}{970}.
\]

Using only that pressure mapping, the digitized 0.3 mm curve gives

\[
q_{\rm av}(E_0=10\ \mathrm{kV/mm})=3.09355\ \mathrm{pC}.
\]

### Additional Fig. 3b reference-charge anchoring

For the dedicated Fig. 3b reconstruction, the pressure-mapped charge curve is now also given one global charge-axis normalization so that the field-dependent branch shares the same zero-rate reference charge as the companion constant-charge benchmark:

\[
q_{\rm av}^{\rm anchored}(E_0)=3.000\ \mathrm{pC}.
\]

The multiplicative factor is therefore

\[
\boxed{
S_q=\frac{3.000}{3.09355}=0.96976,
}
\]

and

\[
q_{\rm av}^{\rm anchored}(E)
=S_q\,q_{\rm Fig11a}\!\left(E\frac{970}{1013}\right).
\]

This is a **repository benchmark-alignment convention**, not a claimed prescription from the 2004 or 2006 papers. The 2005 Lippmann-Riegler-Kalweit presentation states that the timing-RPC benchmark uses 3 kV across a 0.3 mm gap and obtains the field-dependent average charge from simulated HV-dependent data; the companion constant-charge examples use a 3 pC scale. The explicit multiplicative anchoring above is our reproducible way of matching those two reference branches at the zero-rate operating point.

The raw Fig. 11a CSV is never altered. The generic `lippmann_riegler_qEg_lut` production closure is also **not** globally rescaled by this factor; the extra 3 pC anchoring is confined to the Fig. 3b validation reconstruction.

The combined rate validation is documented in `lippmann_riegler_fig3b_validation.md`.
