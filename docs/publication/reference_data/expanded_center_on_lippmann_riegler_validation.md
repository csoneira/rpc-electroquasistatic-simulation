# Expanded-Riegler center on the Lippmann-Riegler validation plot

This figure adds the center of the finite 100 mm Expanded-Riegler chamber to the classical 3 kV field-reduction validation plot.

The hierarchy tested is:

`published planar Monte Carlo -> exact one-plate Riegler EQS -> finite closed RPC center`

The plotted observable is:

`100 * (E/E0 - 1)`

with `E0 = 100 kV/cm`.

## Continuous Riegler DC model

The Riegler DC reference is now rendered as the actual continuous Eq. 6 model, rather than as straight segments joining the flux values used for the Monte Carlo/EQS markers.

For constant mean charge `q_av = 3 pC`, Eq. 6 reduces exactly to

`delta_E[%] = -0.03 * Phi[Hz/cm2]`.

For the field-dependent branch,

`delta_E[%] = -0.01 * Phi * q(E)`

with

`E[kV/cm] = 100 + delta_E[%]`.

This nonlinear equation is solved self-consistently on a dense flux grid using the same pressure-mapped 0.3 mm Lippmann-Riegler `q(E)` input used in the validation and in the EQS source closure. The resulting orange broken curve is therefore a continuous DC-model curve. The literature Monte Carlo, present exact planar EQS and Expanded-Riegler center remain discrete markers.

The expanded-center points are fresh finite-geometry solves at the historical flux values 100, 200, 300, 400, 500 and 600 Hz/cm2.

The maximum difference between the Expanded-Riegler center and the exact one-plate planar EQS over the field-dependent branch is:

`7.689e-05` percentage points.

This demonstrates that the expanded finite chamber recovers the validated planar Riegler limit in its central bulk region while retaining finite borders and spacer perturbations away from the center.

Files:

- `expanded_center_on_lippmann_riegler_validation.svg`
- `expanded_center_on_lippmann_riegler_validation.csv`
