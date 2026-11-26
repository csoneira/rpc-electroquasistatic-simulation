# Closed corrected Riegler-like RPC demonstration

## Purpose

Extend the validated planar Riegler-Lippmann 0.3 mm single-gap benchmark from an interior patch to a finite closed RPC cross-section with internal spacers, side closures, and finite HV-coating extent.

This is a geometry/application demonstration, not a new historical claim about the original chamber construction.

## Corrected resistive geometry

The historical stationary benchmark uses one 3 mm resistive plate. The present symmetric one-gap numerical representation therefore uses **two 1.5 mm resistive plates**, preserving the same total `rho*a` relevant to the stationary field sag:

```text
1.5 mm glass + 0.3 mm gas + 1.5 mm glass
```

Total stack thickness: 3.3 mm.

## Finite closed cross-section

- lateral width: 30 mm;
- out-of-plane depth: 30 mm, so the reference footprint remains 3 x 3 cm2;
- side closures: 1.5 mm wide, made of the spacer material;
- two internal rectangular spacers: 0.8 mm wide, centered at x = 7.5 and 22.5 mm;
- outer HV coatings are inset by 2 mm from each lateral glass edge;
- uncoated outer glass borders are therefore part of the solved domain.

## Material parameters

- glass resistivity: `1e10 ohm m = 1e12 ohm cm`;
- gas conductivity: `1e-17 S/m`;
- spacer/side-closure conductivity: `1e-16 S/m`;
- epsilon_r glass/gas/spacer: 8 / 1 / 3.2.

The gas and spacer conductivities are the existing project finite-conductivity defaults. They provide a passive DC leakage path in the closed geometry.

## Avalanche loading

The avalanche source remains an impressed interface current, exactly in the project formalism:

```text
j_dep = Phi * q(E_gap)
```

with equal and opposite current deposited on the two gas-facing interfaces. **No avalanche conductivity is introduced.** The microscopic input is the same pressure-mapped Lippmann-Riegler 0.3 mm `q(E)` curve used by the planar validation. For the extended low-HV I-V scan, `q(E)` is set to zero below the lowest available microscopic field point.

## Dirichlet reaction current

At stationary state the reported HV currents are reconstructed from the full residual at the prescribed coating nodes:

```text
I_HV,D = [G V - I_dep]_D
```

and the plotted compact observable is

```text
I_mean = (abs(I_plus) + abs(I_minus))/2.
```

## Passive leakage

The zero-rate I-V curve is linear. The fitted equivalent DC resistance of the complete closed stack for the chosen gas/spacer conductivities is:

```text
R_eq = 1.333344e16 ohm
```

At 3.0 kV this corresponds to approximately `0.225 pA` total source current. This is the leakage resistance of this demonstration geometry, not a value inferred from the historical Riegler paper.

## Representative 3 kV results

| case | mean active gap E [kV/cm] | min [kV/cm] | max [kV/cm] | I_plus [nA] | I_minus [nA] | I_mean [nA] |
|---|---:|---:|---:|---:|---:|---:|
| 0 Hz/cm2 | 99.9998 | 99.9992 | 99.9999 | 0.000225 | -0.000225 | 0.000225 |
| 300 Hz/cm2 | 94.9177 | 94.7783 | 95.6936 | 4.03675 | -4.03675 | 4.03675 |
| 50 kHz/cm2 | 76.9466 | 76.8235 | 77.9597 | 18.3978 | -18.3978 | 18.3978 |
| 1 MHz/cm2 | 70.7064 | 70.6036 | 71.5728 | 23.3919 | -23.3919 | 23.3919 |

The aggregate reaction-current balance is at numerical roundoff level in all of these stationary solutions (of order `1e-22 A`).

## Figures

### Components and boundary conditions

![Closed corrected RPC components](./closed_rpc_corrected_components.svg)

### Representative local field at 3 kV and 50 kHz/cm2

![Closed corrected RPC field](./closed_rpc_corrected_field_3kV_50k.svg)

### Lateral gap-field profiles

![Closed corrected RPC gap profiles](./closed_rpc_corrected_gap_profiles_3kV.svg)

### Joint I-V / irradiation-rate scan

![Closed corrected RPC I-V](./closed_rpc_corrected_iv_by_rate_log.svg)

### Passive leakage branch

![Closed corrected RPC passive leakage](./closed_rpc_corrected_passive_leakage_iv.svg)

## Archived numerical outputs

- `closed_rpc_corrected_iv_scan.csv` — complete HV x rate scan.
- `closed_rpc_corrected_3kV_summary.csv` — representative 3 kV values.

## Interpretation boundary

This closed geometry is a deliberate extension of the validated planar benchmark. The 1.5 mm + 0.3 mm + 1.5 mm resistive stack preserves the validated stationary resistance-thickness, while the side closures, internal spacers and inset HV coatings are demonstration choices added to expose finite-size and leakage effects. They are not claimed to reproduce undocumented construction details of the historical chamber.
