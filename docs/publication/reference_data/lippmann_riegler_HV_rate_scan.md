# Lippmann-Riegler planar RPC: joint HV and irradiation-rate scan

## Purpose

This study extends the planar reaction-current benchmark from a one-dimensional rate scan to a two-dimensional operating scan in applied gap voltage and incident particle rate.

The observable shown is

```text
I_mean = (|I_plus| + |I_minus|) / 2
```

where `I_plus` and `I_minus` are the Dirichlet reaction currents of the imposed top and bottom electrodes. They are not new current sources. The detector physics remains the same EQS problem with avalanche/deposition loading already defined in the project.

## Scan domain

The canonical rate curves are:

- 0 Hz/cm2;
- cosmic 0.013 Hz/cm2;
- 300 Hz/cm2;
- 50 kHz/cm2;
- 1 MHz/cm2.

The applied voltage is scanned from 1.8 to 3.3 kV across the 0.3 mm gap in 25 V increments.

This interval was chosen deliberately. For every canonical rate and every voltage in the displayed scan, the self-consistent local field remains inside the pressure-mapped digitized Lippmann-Riegler 0.3 mm `q(E)` domain, approximately 59.20 to 114.94 kV/cm. Therefore the displayed curves do not require endpoint extrapolation of the microscopic charge table.

## Important treatment of q(E) during an HV scan

The Lippmann-Riegler input is a function of absolute local electric field. Changing the applied HV changes the nominal `E0`, but it must not shift the physical microscopic `q(E)` curve.

The production rate-loading API stores tabulated charge against `E/E0`. Therefore, for each HV point, the scan rebuilds the tabulated abscissa as

```text
E_over_E0_table = absolute_pressure_mapped_field_table / current_E0
```

while keeping the charge values unchanged. This preserves one absolute `q(E)` relation over the full HV scan.

## Current definition

For every HV/rate operating point:

1. the stationary EQS state is solved with the standard production nodal matrices;
2. the external-source current is reconstructed from the original full Dirichlet residual;
3. at steady state the backward-Euler displacement term vanishes, but the same reaction-current helper is used with identical old/new states;
4. the 1 m production extrusion is scaled to 3 cm depth so that the reported current corresponds to the historical 3 cm x 3 cm = 9 cm2 RPC area.

Because this is the closed two-terminal planar benchmark, conservation gives equal and opposite steady electrode reactions to numerical precision. `I_mean` is used only to make the presentation compact and sign-independent.

## Representative values

| Rate | I_mean at 2.0 kV | I_mean at 2.5 kV | I_mean at 3.0 kV | I_mean at 3.3 kV |
|---|---:|---:|---:|---:|
| 0 Hz/cm2 | 0 | 0 | 0 | 0 |
| cosmic 0.013 Hz/cm2 | 2.57e-8 nA | 3.23e-5 nA | 3.62e-4 nA | 8.37e-4 nA |
| 300 Hz/cm2 | 5.94e-4 nA | 0.653 nA | 4.700 nA | 8.638 nA |
| 50 kHz/cm2 | 0.0871 nA | 8.189 nA | 20.835 nA | 29.130 nA |
| 1 MHz/cm2 | 0.618 nA | 12.154 nA | 26.433 nA | 35.000 nA |

The strong voltage dependence is the direct consequence of the field dependence of the mean deposited avalanche charge. At low HV the self-consistent field enters the region where `q(E)` is extremely small, strongly suppressing the supply current even at very high incident rate.

## Main figure

`lippmann_riegler_Imean_vs_HV_by_rate.svg`

The figure is intended to be presentation-ready and is now included in the Mariana Petris project-status slides.

## Reproducibility

Run:

```bash
python scripts/validation/scan_lippmann_riegler_hv_rate_grid.py
```

The script writes the dense scan table and regenerates the SVG figure. A compact set of representative numerical points is permanently archived in:

`lippmann_riegler_HV_rate_scan_key_points.csv`
