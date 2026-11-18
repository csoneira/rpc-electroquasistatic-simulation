# Lippmann-Riegler planar RPC: joint HV and irradiation-rate scan

## Purpose

This study extends the planar reaction-current benchmark into a two-dimensional operating scan in applied gap voltage and incident particle rate.

The compact observable is

```text
I_mean = (|I_plus| + |I_minus|) / 2
```

where `I_plus` and `I_minus` are the Dirichlet reaction currents of the imposed top and bottom electrodes. They are not new physical source terms. The detector still solves the same EQS balance with the already-defined avalanche/deposition source.

## Important meaning of the low-HV "no-avalanche" regime

In this study, **no avalanche at low HV does not mean that irradiation or primary ionization has been manually disabled**.

Instead, the same irradiated RPC is followed continuously to lower voltage. When the local field falls below the microscopic avalanche-supporting range, the deposited avalanche charge closure becomes zero and the avalanche/deposition contribution disappears naturally. The remaining current is then the passive EQS leakage current of the material stack.

This is different from the separate repository test closure `deposited_charge_model = zero`, which forces q(E)=0 at every field.

## Scan domain

The canonical rate curves are:

- 0 Hz/cm2;
- cosmic 0.013 Hz/cm2;
- 300 Hz/cm2;
- 50 kHz/cm2;
- 1 MHz/cm2.

The applied voltage is scanned from 0.20 to 3.30 kV across the 0.3 mm gap in 50 V increments. Every plotted marker corresponds to one explicitly solved EQS operating point; dashed lines only guide the eye between solved points.

The pressure-mapped Lippmann-Riegler 0.3 mm q(E) curve begins at approximately 59.198 kV/cm, equivalent to about 1.776 kV across 0.3 mm. The lowest published charge there is already essentially zero. For this extended I-V study the tabulated closure therefore uses:

```text
low_field_extrapolation = zero
```

so that q_dep is exactly zero below the first microscopic field datum. The default tabulated behavior elsewhere in the project remains endpoint clamping, so the established validation is unchanged.

## Passive leakage extension

The strict historical Lippmann-Riegler validation uses `sigma_gas = 0`, and therefore has zero steady leakage current below avalanche onset.

To study a physically meaningful low-HV I-V slope, this **extended project I-V study** instead uses the repository's existing passive gas conductivity:

```text
sigma_gas = 1e-17 S/m
```

No new phenomenological current source is introduced. This conductivity already belongs to the passive EQS material model.

For the 3 cm x 3 cm reference chamber, the passive series resistance is

```text
R_eq = R_glass,total + R_gas
     ≈ 3.33e16 ohm
```

and therefore

```text
1 / R_eq ≈ 3.00e-17 S.
```

The two 1.5 mm glass plates contribute only about `3.33e10 ohm`; the gas leakage resistance dominates. At 3 kV the passive current is only about `0.09 pA`.

The low-HV EQS points reproduce this linear I-V slope. Thus the low-voltage part of the curve directly exposes the equivalent DC leakage resistance of the complete stack.

## Important treatment of q(E) during an HV scan

The Lippmann-Riegler microscopic input is a function of **absolute local electric field**. Changing the applied HV changes the nominal E0, but it must not shift the physical microscopic q(E) curve.

The production rate-loading API stores tabulated charge against E/E0. Therefore, for every HV point, the scan rebuilds the tabulated abscissa as

```text
E_over_E0_table = absolute_pressure_mapped_field_table / current_E0
```

while keeping the charge values unchanged.

## Current definition

For every HV/rate operating point:

1. the stationary EQS state is solved with the production nodal matrices;
2. the external-source current is reconstructed from the original full Dirichlet residual;
3. at steady state the backward-Euler displacement contribution is zero, but the same reaction helper used by the transient solver is retained;
4. the production 1 m extrusion is scaled to 3 cm so the reported current corresponds to the historical 3 cm x 3 cm = 9 cm2 RPC area.

Because this is a closed planar two-terminal problem, the steady top and bottom reactions are equal and opposite to numerical precision. `I_mean` is used only as a compact sign-independent presentation quantity.

## What the curves show

Below roughly 1.78 kV, the local field is below the lowest microscopic q(E) datum and all irradiated curves collapse onto the same passive leakage branch. The particles may still cross the chamber, but the assumed mean deposited avalanche charge is zero.

As HV rises above avalanche onset, the curves peel away from the common leakage line. The separation becomes rate dependent because the source is

```text
j_dep = Phi * q(E_local)
```

and the local field itself is determined self-consistently by the EQS solution.

Representative currents for the 9 cm2 chamber are:

| Rate | 0.5 kV | 1.5 kV | 2.0 kV | 2.5 kV | 3.0 kV | 3.3 kV |
|---|---:|---:|---:|---:|---:|---:|
| 0 Hz/cm2 | 1.5e-5 nA | 4.5e-5 nA | 6.0e-5 nA | 7.5e-5 nA | 9.0e-5 nA | 9.9e-5 nA |
| cosmic 0.013 Hz/cm2 | 1.5e-5 nA | 4.5e-5 nA | 6.0e-5 nA | 1.07e-4 nA | 4.52e-4 nA | 9.36e-4 nA |
| 300 Hz/cm2 | 1.5e-5 nA | 4.5e-5 nA | 6.54e-4 nA | 0.654 nA | 4.700 nA | 8.638 nA |
| 50 kHz/cm2 | 1.5e-5 nA | 4.5e-5 nA | 0.0872 nA | 8.189 nA | 20.835 nA | 29.130 nA |
| 1 MHz/cm2 | 1.5e-5 nA | 4.5e-5 nA | 0.618 nA | 12.154 nA | 26.433 nA | 35.000 nA |

The combined logarithmic plot makes the many-decade transition from leakage to avalanche-dominated current visible:

`lippmann_riegler_Imean_vs_HV_by_rate.svg`

The case-by-case linear-axis figure makes the local slope and curvature easier to inspect:

`lippmann_riegler_Imean_vs_HV_case_by_case.svg`

## Reproducibility

Run:

```bash
python scripts/validation/scan_lippmann_riegler_hv_rate_grid.py
```

The script writes the dense scan table and regenerates both figures. It also fits the low-HV 0-rate branch to extract `R_eq` and compares the fitted value with the analytic series resistance of the same passive EQS stack.
