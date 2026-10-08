# Expanded-Riegler center on the Lippmann-Riegler rate plot

## Purpose

This figure tests **geometry transfer**, not the microscopic source reconstruction.

The finite 100 mm Expanded-Riegler chamber and the planar one-plate reference are solved with the **same canonical production `lippmann_riegler_qEg_lut` closure**. The question is therefore:

> If the source closure is held fixed, does the center of the finite heterogeneous chamber recover the planar stationary solution?

This is deliberately separate from the question of whether the repository reconstruction of the 2004 Fig. 11a charge curves is numerically identical to the unpublished effective `q_av(Phi)` prescription used for the field-dependent branch of the 2006 Fig. 3b calculation.

The source-reconstruction discussion is documented in `lippmann_riegler_fig3b_validation.md`.

## Source definition

The field-dependent branch now uses the same project-wide source definition as the production EQS solver:

`deposited_charge_model = "lippmann_riegler_qEg_lut"`.

For the 0.3 mm native curve, the LUT uses the digitized Fig. 11a source points, the documented 970 -> 1013 mbar field-axis mapping, and monotone PCHIP interpolation in `log10(q)`. It exactly reproduces the native digitized source points. The configured low-field smooth turn-off width is 10 kV/cm.

Earlier versions of this geometry-transfer figure used an independent piecewise-linear interpolation of the same pressure-mapped 0.3 mm points. That duplicate source path has been removed.

## Observable

The plotted quantity is

`100 * (E/E0 - 1)`

with `E0 = 100 kV/cm` at 3 kV across the 0.3 mm gap.

For the field-dependent branch the planar reference solves

`delta_E[%] = -0.01 * Phi * q_LUT(E)`

self-consistently with

`E[kV/cm] = 100 + delta_E[%]`.

The planar solution and finite-detector center therefore share exactly the same microscopic source reconstruction.

The published Lippmann-Riegler Monte Carlo means are shown only as literature context. They do **not** define the orange canonical-LUT curve. The historical paper states that its own MC mean and its own DC calculation coincide, but the exact intermediate effective charge prescription used for that historical field-dependent branch is not numerically tabulated.

## Geometry-transfer result

The expanded-center points are finite-geometry solves at 100, 200, 300, 400, 500 and 600 Hz/cm2.

| Rate [Hz/cm²] | Planar canonical-LUT reduction [%] | Expanded center [%] | Expanded − planar [pp] |
|---:|---:|---:|---:|
| 100 | -2.449007 | -2.449084 | -0.00007704 |
| 200 | -4.025428 | -4.025489 | -0.00006161 |
| 300 | -5.159579 | -5.159635 | -0.00005553 |
| 400 | -6.094606 | -6.094660 | -0.00005396 |
| 500 | -6.925270 | -6.925323 | -0.00005263 |
| 600 | -7.666794 | -7.666845 | -0.00005034 |

The maximum absolute difference is therefore approximately

`7.70e-05` percentage points.

The result established by this figure is:

`same canonical LUT -> planar stationary solution -> recovered at finite-detector center`

This demonstrates that the generalized finite chamber contains the planar solution as its central bulk limit while retaining finite borders and spacer perturbations away from the center.

It does **not** independently establish that the reconstructed microscopic source is exactly the one used by Lippmann, Riegler and Kalweit in 2006.

Files:

- `expanded_center_on_lippmann_riegler_validation.svg`
- `expanded_center_on_lippmann_riegler_validation.csv`
- `lippmann_riegler_fig3b_validation.md` for the source-vs-electrodynamics separation
