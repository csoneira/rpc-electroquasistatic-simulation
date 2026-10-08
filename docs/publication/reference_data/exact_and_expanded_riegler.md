# Exact Riegler and Expanded Riegler benchmark cases

## Purpose

These two cases separate two different scientific roles.

**Exact Riegler** reproduces the stationary geometry used in the classical Lippmann–Riegler high-rate calculation itself: one 3 mm resistive plate, a 0.3 mm gas gap, and an ideal opposite electrode. It is the clean planar geometry benchmark.

**Expanded Riegler** keeps the same one-plate stack and the same microscopic source closure but embeds it in a much wider finite chamber with spacers, side closures and an inset HV coating. It is designed so that the center of the chamber recovers the Exact-Riegler bulk solution while the same calculation also contains finite-border and spacer regions.

This benchmark is a **geometry-transfer validation**. It tests whether the finite heterogeneous formulation recovers the planar bulk solution when both calculations are supplied with the same source. It is deliberately separate from the question of whether the reconstructed source is numerically identical to the unpublished effective source used in the 2006 paper.

## Shared physical input

- gas gap: 0.3 mm;
- resistive plate: 3.0 mm;
- glass resistivity: 1e12 ohm cm = 1e10 ohm m;
- glass relative permittivity in the historical model: 8;
- microscopic source: canonical production `lippmann_riegler_qEg_lut` at 0.3 mm;
- LUT pressure: 1013 mbar, using the archived 970 mbar source-axis mapping;
- LUT interpolation on the native 0.3 mm curve: monotone PCHIP in `log10(q)`;
- low-field continuation: the same 10 kV/cm smooth turn-off used by the production LUT;
- irradiation points shown: 0, 300 Hz/cm2, 50 kHz/cm2, 1 MHz/cm2.

Earlier versions of this script independently pressure-mapped the Fig. 11a points and used piecewise-linear interpolation in `q`. That duplicate interpolation path has been removed. The Exact and Expanded calculations now call the same canonical LUT definition used by the production EQS source.

The stationary Exact-Riegler relation is the same DC relation used in the Fig. 3b validation.

## Case A — Exact Riegler

Geometry:

- lateral reference width: 30 mm;
- full-area ideal electrode at the gas side opposite the resistive plate;
- 0.3 mm gas gap;
- one 3 mm resistive plate;
- full-area HV coating on the outside of that plate;
- no spacers;
- no side closure;
- zero passive gas conductivity for the historical planar benchmark.

This is the actual one-resistive-plate stationary geometry rather than the two-1.5-mm stationary surrogate used by the generic one-gap production mesh.

## Case B — Expanded Riegler

Geometry:

- total width: 100 mm;
- same 0.3 mm gas gap and 3 mm resistive plate;
- ideal counterelectrode along the full bottom boundary;
- HV coating from x = 5 mm to x = 95 mm;
- side closures from x = 0–2 mm and 98–100 mm;
- two 1 mm spacer bars centered at x = 25 mm and x = 75 mm;
- gas conductivity: 1e-17 S/m;
- spacer / side-closure conductivity: 1e-16 S/m.

The center at x = 50 mm is 25 mm from either internal spacer and 45 mm from either HV-coating edge.

## Center-field recovery

At 3.0 kV, after switching both calculations to the canonical LUT:

| Rate | Exact Riegler center E [kV/cm] | Expanded center E [kV/cm] | Relative difference |
|---:|---:|---:|---:|
| 0 Hz/cm2 | 100.000000 | 99.999900 | -0.000100 % |
| 300 Hz/cm2 | 94.840421 | 94.840365 | -0.0000585 % |
| 50 kHz/cm2 | 76.955665 | 76.955656 | -0.0000106 % |
| 1 MHz/cm2 | 71.304226 | 71.304222 | -0.0000056 % |

Thus the expanded finite detector has a central region that numerically recovers the Exact-Riegler bulk solution while the same calculation resolves local spacer and boundary perturbations away from the center.

The absolute center fields differ from older archived values because the source interpolation has changed from the old piecewise-linear reconstruction to the canonical log-q PCHIP LUT. The **geometry-transfer conclusion is unchanged**.

## Reduced center field versus HV

The primary comparison observable is

`E_center / E_nominal`, with `E_nominal = HV / gap`.

The exact and expanded-center curves overlap to plotting accuracy for all three irradiated cases. At low field the canonical LUT smoothly turns the avalanche-deposition source off over its configured 10 kV/cm transition interval below the lowest native support point.

The interpretation is therefore:

`same canonical LUT -> Exact planar stationary solution -> recovered at the center of Expanded Riegler -> local deviations only near spacers and finite boundaries`.

## Expanded-chamber lateral structure

At 3 kV, the central plateau follows the Exact-Riegler field. The spacer positions and finite borders produce local perturbations superimposed on that bulk value. This is the regime that the classical planar treatment cannot describe but the heterogeneous EQS framework is designed to resolve.

## Reproducibility outputs

- `exact_riegler_components.svg`;
- `expanded_riegler_components.svg`;
- `exact_vs_expanded_center_reduced_field_vs_HV.svg`;
- `exact_and_expanded_center_field_vs_HV.csv`;
- `exact_and_expanded_3kV_summary.csv`;
- `../../../scripts/validation/run_exact_and_expanded_riegler.py`.

The Exact-Riegler center solution is obtained from the stationary DC equation with the canonical LUT. The Expanded-Riegler solution uses a finite-volume solve of the resistive plate with the same canonical LUT deposited-current closure applied at the gas-facing interface. Passive gas/spacer leakage is retained only in the expanded finite geometry.
