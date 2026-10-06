# Exact Riegler and Expanded Riegler benchmark cases

## Purpose

These two cases separate two different scientific roles.

**Exact Riegler** reproduces the stationary geometry used in the classical Lippmann–Riegler high-rate calculation itself: one 3 mm resistive plate, a 0.3 mm gas gap, and an ideal opposite electrode. It is the clean validation geometry.

**Expanded Riegler** keeps the same one-plate stack and microscopic `q(E)` closure but embeds it in a much wider finite chamber with spacers, side closures and an inset HV coating. It is designed so that the center of the chamber recovers the Exact-Riegler bulk solution while the same calculation also contains finite-border and spacer regions.

## Shared physical input

- gas gap: 0.3 mm
- resistive plate: 3.0 mm
- glass resistivity: 1e12 ohm cm = 1e10 ohm m
- glass relative permittivity in the historical model: 8
- microscopic source: pressure-mapped Lippmann–Riegler 0.3 mm `q(E)` curve
- low-field continuation: `q(E)=0` below the lowest pressure-mapped microscopic datum
- irradiation points shown: 0, 300 Hz/cm2, 50 kHz/cm2, 1 MHz/cm2

The stationary Exact-Riegler relation is the same DC relation validated previously against Fig. 3b.

## Case A — Exact Riegler

Geometry:

- lateral reference width: 30 mm
- full-area ideal electrode at the gas side opposite the resistive plate
- 0.3 mm gas gap
- one 3 mm resistive plate
- full-area HV coating on the outside of that plate
- no spacers
- no side closure
- zero passive gas conductivity for the historical benchmark

This is no longer the two-1.5-mm stationary surrogate used by the production one-gap solver. It is the actual one-resistive-plate stationary geometry.

## Case B — Expanded Riegler

Geometry:

- total width: 100 mm
- same 0.3 mm gas gap and 3 mm resistive plate
- ideal counterelectrode along the full bottom boundary
- HV coating from x = 5 mm to x = 95 mm
- side closures from x = 0–2 mm and 98–100 mm
- two 1 mm spacer bars centered at x = 25 mm and x = 75 mm
- gas conductivity: 1e-17 S/m
- spacer / side-closure conductivity: 1e-16 S/m

The center at x = 50 mm is 25 mm from either internal spacer and 45 mm from either HV-coating edge.

## Center-field recovery

At 3.0 kV:

| Rate | Exact Riegler center E [kV/cm] | Expanded center E [kV/cm] | Relative difference |
|---:|---:|---:|---:|
| 0 Hz/cm2 | 100.000000 | 99.999900 | -0.00010 % |
| 300 Hz/cm2 | 94.778149 | 94.778095 | -0.000057 % |
| 50 kHz/cm2 | 76.849925 | 76.849919 | -0.0000078 % |
| 1 MHz/cm2 | 70.630099 | 70.630096 | -0.0000048 % |

Thus the expanded finite detector has a central region that numerically recovers the Exact-Riegler bulk solution, while the same calculation resolves local spacer and boundary perturbations away from the center.

## Reduced center field versus HV

The primary comparison observable is

`E_center / E_nominal`, with `E_nominal = HV / gap`.

The exact and expanded-center curves overlap to plotting accuracy for all three irradiated cases. Below avalanche onset, the reduced field tends to one because the microscopic deposition charge tends to zero.

The important interpretation is therefore:

`Exact Riegler planar theory -> recovered at the center of Expanded Riegler -> local deviations appear only when moving toward spacers and finite boundaries.`

## Expanded-chamber lateral structure

At 3 kV, the central plateau follows the Exact-Riegler field. The spacer positions and the finite borders produce local perturbations superimposed on that bulk value. This is the regime that the classical planar treatment cannot describe but the heterogeneous EQS framework is designed to resolve.

## Reproducibility outputs

- `exact_riegler_components.svg`
- `expanded_riegler_components.svg`
- `exact_vs_expanded_center_reduced_field_vs_HV.svg`
- `exact_and_expanded_center_field_vs_HV.csv`
- `exact_and_expanded_3kV_summary.csv`
- `../../../scripts/validation/run_exact_and_expanded_riegler.py`

The Exact-Riegler center solution is obtained from the historical stationary DC equation. The Expanded-Riegler solution uses a finite-volume solve of the resistive plate with the same deposited-current closure applied as an interface source. Passive gas/spacer leakage is retained only in the expanded finite geometry.
