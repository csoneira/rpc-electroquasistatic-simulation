# Provisional Lippmann-Riegler q(E, gap) LUT and qualitative Carboni-mechanism study

## Purpose

This study generalizes the digitized Lippmann-Riegler Fig. 11a charge curves into a provisional two-dimensional lookup surface `q(E, gap)` and uses that surface in stationary high-rate current calculations.

The original microscopic source data remain the archived 0.1, 0.2 and 0.3 mm curves in `data/physics_inputs/lippmann_riegler_qE/source_curves.csv`. The historical Fig. 3b validation is not overwritten: it continues to use the historical 0.3 mm source information so the quantitative literature benchmark remains reproducible.

Carboni et al. are used here only as a **qualitative mechanism cross-check**. No conversion of their GIF `1/Abs` variable into absolute particle flux is fitted or assumed.

## Scientific-data boundary

This study currently has no machine-readable Carboni experimental dataset.
The rate and voltage arrays in the registry and validation scripts are chosen
simulation scan coordinates; the CSV files written under
`results/validation/carboni_eqs/` are generated model results. Neither kind is
external validation evidence, so neither belongs under `data/experimental` or
`data/reference`.

The archived Fig. 5 and Fig. 6 PNG crops under
`docs/publication/mariana_presentation_results/` reproduce composite published
figures containing both experimental points and the authors' model curves.
They remain presentation/reference assets rather than being classified as a
numerical experimental or theoretical dataset. The extraction script records
their open-author-preprint source. A future numerical digitization should
separate measured and model series and store them under the corresponding
`data/experimental/carboni_2003/` and `data/reference/carboni_2003/`
namespaces, with provenance metadata.

The Carboni detector/material registry entries are explicit simulation
configuration values. They are not loaded as validation evidence, and the
Carboni validation remains qualitative as described below.

## LUT construction

Each native 0.1, 0.2 and 0.3 mm curve is interpolated with a monotone PCHIP in `log10(q)` versus electric field. Every digitized source point is therefore recovered exactly.

The three curves are treated as one ordered family. Their ungated low-field tails use one common positive `d(log10 q)/dE` slope, anchored separately at each curve's first source point; their high-field tails likewise use one common positive slope. This prevents the source-family extrapolations from crossing.

Between 0.1, 0.2 and 0.3 mm, `log10(q)` is interpolated linearly in gap thickness.

For gap sizes outside the microscopic 0.1--0.3 mm source interval, the nearest boundary curve is evaluated at

`E_equiv = E * (gap/gap_boundary)^alpha`.

The exponent `alpha` is fitted from common-charge contours of the three digitized curves and is approximately 0.336 at 1013 mbar. This gap extrapolation is deliberately simple and provisional. In particular, the 2 mm Carboni application is far outside the microscopic source range and is **not** a quantitative Lippmann-Riegler prediction.

## Smooth low-field avalanche turn-off

A indefinitely positive extrapolated tail does not reproduce the physical fact that avalanche multiplication turns off at sufficiently low field. A hard `q=0` threshold, however, creates a discontinuity that is both visually and numerically undesirable.

The generalized LUT therefore uses a finite-width `C-infinity` turn-off below the lowest-field support edge. Define

`E_edge(g)` = the first digitized field for a native gap, or a provisional power-law continuation of that first-field locus for other gaps.

For the default transition width

`DeltaE = 10 kV/cm`,

define

`t = (E - (E_edge - DeltaE))/DeltaE`.

The gate is

- `G=0` for `t<=0`;
- `G=1` for `t>=1`;
- for `0<t<1`, `G = exp(-1/t) / [exp(-1/t) + exp(-1/(1-t))]`.

The effective charge is

`q_eff(E,g) = q_LUT(E,g) * G(E,g)`.

This is **not a hard cut**: the transition is infinitely differentiable and all derivatives approach zero at both ends. It nevertheless provides a genuine avalanche-off region below `E_edge-DeltaE`, so the stationary current can approach a finite high-rate asymptote.

The transition width is provisional and is not fitted to Carboni data. The native Lippmann-Riegler points lie at or above `E_edge`, so they are unchanged exactly.

The evaluator is implemented in `src/mrpc_sim/lippmann_riegler_lut.py`; `build_lut()` exports a dense regular table over 0.05--2.0 mm and 0--200 kV/cm by default.

## Plotting convention

Model/interpolation guides are dashed and semi-transparent. Explicit markers identify the actual digitized source points or the stored stationary solve points. Simulated or measured markers are never connected by a spline or decorative continuous line.

## Carboni mechanism in the Riegler-Lippmann geometry

The exact Riegler stationary geometry is used with the native 0.3 mm LUT branch. The external current follows the same self-consistent stationary relation already reproduced by the EQS planar limit:

`I = Phi * S * q(E)`

and

`Vgap = V0 - R*I`.

With the smooth avalanche turn-off, increasing rate drives the gap field into the turn-off interval. The mean avalanche charge then collapses continuously and the current approaches a finite asymptote. This is the qualitative Carboni mechanism, obtained without adding a separate detector-current law.

For the default 10 kV/cm transition, the 0.3 mm source edge at 1013 mbar is about 59.20 kV/cm and the corresponding avalanche-off field is about 49.20 kV/cm. In the 3 kV, 9 cm2 Riegler benchmark the resulting asymptotic current is approximately 45.7 nA. These numbers characterize the provisional low-field continuation; they are not additional literature measurements.

## Carboni 2003 geometry: qualitative comparison only

The registry detector `carboni_rpc_2003_effective` represents the reported 50 x 50 cm2 RPC with a 2 mm gas gap and two 2 mm bakelite plates. The gas composition metadata are 95% C2H2F4, 4% i-C4H10 and 1% SF6, as reported in the paper.

Using `rho=6e11 ohm cm` gives a total electrode resistance of about 96 Mohm, which is within the resistance scale reported around Carboni Fig. 6. The resistivity choice was checked separately and is not the origin of the previously weak saturation.

The main missing ingredient in the earlier provisional calculation was the low-field turn-off. Carboni's model contains a finite avalanche threshold `VT`; their RPC B low-flux fit gives `VT=9233 V`, corresponding to about 46.2 kV/cm for a 2 mm gap. The previous smooth-but-strictly-positive 2 mm LUT still gave a substantial charge at that field and therefore allowed the current to keep rising.

With the new finite-width smooth turn-off, the extrapolated 2 mm support edge is about 55.0 kV/cm and the default avalanche-off field is about 45.0 kV/cm. The numerical proximity to Carboni's quoted threshold field is encouraging but **must not be interpreted as a fit or quantitative validation**: the 10 kV/cm transition width is provisional and the 2 mm branch itself is an extrapolation far outside the 0.1--0.3 mm microscopic source range.

The revised calculation now shows the two qualitative signatures Carboni emphasized:

1. the HV-source current approaches a plateau as effective irradiation is increased;
2. at high irradiation, the `I-V0` characteristic becomes approximately linear.

## Why Carboni is not used quantitatively here

Carboni's experimental irradiation variable is `1/Abs`, not an absolute avalanche-trigger flux. The paper also notes that neutral-particle detection efficiency must be included for photon irradiation. Converting `1/Abs` into the source term `Phi` used by the EQS model therefore requires an additional normalization and detector-response calibration.

That extra fit would make the apparent agreement harder to interpret. The project therefore uses Carboni only as a qualitative external cross-check of the saturation mechanism and high-rate I-V linearization.

The quantitative stationary high-rate validation remains the Lippmann-Riegler comparison, for which the microscopic `q(E)` information and rate variable are directly usable.

## Reproduction

Run:

```bash
python scripts/validation/run_carboni_lut_validation.py
```

Outputs are written to `results/validation/carboni_lut/`. The Carboni-geometry rate axis is explicitly labelled **effective avalanche-trigger flux density**, and the generated I-V plot uses two arbitrary effective irradiation levels rather than claiming correspondence to specific GIF absorption settings.
