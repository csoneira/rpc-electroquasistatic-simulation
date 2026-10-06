# Provisional Lippmann-Riegler q(E, gap) LUT and Carboni-mechanism study

## Purpose

This study generalizes the digitized Lippmann-Riegler Fig. 11a charge curves into a provisional two-dimensional lookup surface q(E, gap) and uses that surface in stationary high-rate current calculations.

The original microscopic source data remain the archived 0.1, 0.2 and 0.3 mm curves in `lippmann_riegler_2004_fig11a_digitized.csv`. The historical Fig. 3b validation is not overwritten: it continues to use the exact 0.3 mm source curve so the literature benchmark remains reproducible.

## LUT construction

Each native 0.1, 0.2 and 0.3 mm curve is interpolated with a monotone PCHIP in `log10(q)` versus electric field. Every digitized source point is therefore recovered exactly.

The three curves are treated as one ordered family when extrapolating beyond the data. Their low-field tails use one common positive `d(log10 q)/dE` slope, anchored separately at each curve's first measured point. Their high-field tails likewise use one common positive slope. Thus decreasing field gives progressively smaller, non-zero charge while the native ordering is preserved: the extrapolated 0.1, 0.2 and 0.3 mm branches cannot cross.

Between 0.1, 0.2 and 0.3 mm, `log10(q)` is interpolated linearly in gap thickness.

For gap sizes outside the microscopic 0.1--0.3 mm source interval, the nearest boundary curve is evaluated at

`E_equiv = E * (gap/gap_boundary)^alpha`.

The exponent alpha is fitted from common-charge contours of the three digitized curves and is approximately 0.336 at 1013 mbar. This gap extrapolation is deliberately simple and provisional. In particular, the 2 mm Carboni application is far outside the source range and must not be interpreted as a quantitative microscopic prediction.

The evaluator is implemented in `src/mrpc_sim/lippmann_riegler_lut.py`; `build_lut()` exports a dense regular table over 0.05--2.0 mm and 0--200 kV/cm by default.

## Plotting convention

Model/interpolation guides are dashed and semi-transparent. Explicit markers identify the actual digitized source points or the stored stationary solve points. Simulated or measured markers are never connected by a spline or decorative continuous line.

## Carboni mechanism in the Riegler-Lippmann geometry

The exact Riegler stationary geometry is used with the 0.3 mm LUT branch. The external current is obtained from the same self-consistent relation already reproduced by the EQS planar limit:

`I = Phi * S * q(E)`

and

`Vgap = V0 - R*I`.

The smooth low-field extrapolation lets the rate scan continue beyond the lowest original Fig. 11a field point. It produces negative feedback and sub-linear current growth, but it does not contain a finite hard avalanche threshold.

## Why the provisional Carboni-geometry curve is not yet strongly saturated

The 50 x 50 cm2, 2 mm-gap Carboni detector has two 2 mm bakelite plates. Using rho=6e11 ohm cm gives R about 96 Mohm. This is already in the scale reported around Fig. 6: effective resistances there are about 89--115 Mohm. Repeating the stationary calculation over 89, 96, 110 and 115 Mohm changes the detailed current scale but does not create the missing sharp plateau. The resistivity choice is therefore not the main issue.

Carboni's model contains a finite threshold VT. Their RPC B low-flux fit gives VT=9233 V, corresponding to about 46.2 kV/cm for a 2 mm gap. In contrast, the provisional 2 mm Lippmann-Riegler extrapolation still gives a non-zero charge (about 0.6 pC) at that field and continues smoothly to lower fields. Consequently the self-consistent solution can keep lowering Vgap and increasing I instead of approaching the Carboni limit `(V0 - VT)/R` over the same rate range.

Carboni also reports `X(Abs=1)=49.8`, so Eq. 5 gives `I/Imax = X/(1+X) = 0.980`: the maximum-irradiation data are already approximately 98% saturated. The present effective-flux axis has not yet been calibrated to their GIF photon flux / conversion efficiency, so its horizontal scale should not be compared directly with Fig. 5.

This diagnosis is important: a true quantitative Carboni validation requires the measured Carboni current/charge data (and the GIF relative-flux normalization), not merely a 2 mm extrapolation of the timing-RPC Lippmann-Riegler microscopic curve.

## Carboni 2003 geometry

The registry detector `carboni_rpc_2003_effective` represents the reported 50 x 50 cm2 RPC with a 2 mm gas gap and two 2 mm bakelite plates. The gas composition metadata are 95% C2H2F4, 4% i-C4H10 and 1% SF6, as reported in the paper. The microscopic charge closure is nevertheless the extrapolated Lippmann-Riegler LUT, not a Carboni-gas-specific avalanche calculation.

The rate axis in this application is therefore labelled **effective avalanche-trigger flux density**. Carboni explicitly notes that neutral-particle detection efficiency must be included for photon irradiation; the raw GIF photon rate is not being equated directly to the source term here.

## Reproduction

Run:

```bash
python scripts/validation/run_carboni_lut_validation.py
```

Outputs are written to `results/validation/carboni_lut/`.
