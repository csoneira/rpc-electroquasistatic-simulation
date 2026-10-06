# Provisional Lippmann-Riegler q(E, gap) LUT and Carboni-mechanism study

## Purpose

This study generalizes the digitized Lippmann-Riegler Fig. 11a charge curves into a provisional two-dimensional lookup surface q(E, gap) and uses that surface in stationary high-rate current calculations.

The original microscopic source data remain the archived 0.1, 0.2 and 0.3 mm curves in `lippmann_riegler_2004_fig11a_digitized.csv`. The historical Fig. 3b validation is not overwritten: it continues to use the exact 0.3 mm source curve so the literature benchmark remains reproducible.

## LUT construction

For each native gap, interpolation is linear in log10(q) versus electric field. Below and above the measured field range, the first or last log10(q)-versus-E slope is continued. Therefore the low-field side no longer has an artificial hard zero: decreasing E gives progressively smaller positive charge.

Between 0.1, 0.2 and 0.3 mm, log10(q) is interpolated linearly in gap thickness.

For gap sizes outside the microscopic 0.1--0.3 mm source interval, the nearest boundary curve is evaluated at

`E_equiv = E * (gap/gap_boundary)^alpha`.

The exponent alpha is fitted from common-charge contours of the three digitized curves and is approximately 0.336 at 1013 mbar. This extrapolation is deliberately simple and provisional. In particular, the 2 mm Carboni application is far outside the source range and must not be interpreted as a quantitative microscopic prediction.

The evaluator is implemented in `src/mrpc_sim/lippmann_riegler_lut.py`; `build_lut()` exports a dense regular table over 0.05--2.0 mm and 20--200 kV/cm by default.

## Plotting convention

Model/interpolation guides are dashed and semi-transparent. Explicit markers identify the actual digitized source points or the stored stationary solve points. This convention should be used for the Carboni validation/application figures so calculated points cannot be mistaken for a continuous measurement.

## Carboni mechanism in the Riegler-Lippmann geometry

The exact Riegler stationary geometry is used with the 0.3 mm LUT branch. The external current is obtained from the same self-consistent relation already reproduced by the EQS planar limit:

`I = Phi * S * q(E)`

and

`Vgap = V0 - R*I`.

The new low-field extrapolation lets the rate scan continue smoothly beyond the lowest original Fig. 11a field point. The current grows sub-linearly and approaches a saturation-like regime because increasing current lowers Vgap, which lowers q(E).

## Carboni 2003 geometry

A separate registry detector `carboni_rpc_2003_effective` represents the reported 50 x 50 cm2 RPC with a 2 mm gas gap and two 2 mm bakelite plates. For the stationary demonstration a representative rho=6e11 ohm cm is used, giving R approximately 96 Mohm for the full 2500 cm2 area.

The gas composition metadata are 95% C2H2F4, 4% i-C4H10 and 1% SF6, as reported in the paper. The microscopic charge closure is nevertheless the extrapolated Lippmann-Riegler LUT, not a Carboni-gas-specific avalanche calculation.

The rate axis in this application is therefore labelled **effective avalanche-trigger flux density**. Carboni explicitly notes that neutral-particle detection efficiency must be included for photon irradiation; the raw GIF photon rate is not being equated directly to the source term here.

The same resistive feedback produces the Carboni behavior: I rises with effective rate but progressively saturates, while high-rate I-V curves become close to linear.

## Reproduction

Run:

```bash
python scripts/validation/run_carboni_lut_validation.py
```

Outputs are written to `results/validation/carboni_lut/`.
