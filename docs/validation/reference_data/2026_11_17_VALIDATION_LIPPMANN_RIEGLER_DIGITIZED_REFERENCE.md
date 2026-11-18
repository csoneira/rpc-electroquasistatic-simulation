# Lippmann–Riegler digitized reference data

## Purpose

This directory preserves digitized numerical reference data from the classical Lippmann–Riegler RPC avalanche and rate-effect calculations so that they can be used as permanent regression and validation inputs.

The CSV values are digitized coordinates supplied for this project. They are not author-supplied numerical tables.

## Primary references

1. C. Lippmann and W. Riegler, **Space charge effects in Resistive Plate Chambers**, *Nucl. Instrum. Meth. A* **517** (2004) 54–76. DOI: `10.1016/j.nima.2003.08.174`.
   - The 2006 rate-effects paper identifies Fig. 11a of this reference as the source of simulated average total signal charge values used to initialize the field-dependent avalanche-charge iteration.
   - The equivalent charge-versus-field plot appears as Fig. 6.15 in C. Lippmann's dissertation.

2. C. Lippmann, W. Riegler and A. Kalweit, **Rate effects in resistive plate chambers**, *Nucl. Phys. B Proc. Suppl.* **158** (2006) 127–130. DOI: `10.1016/j.nuclphysbps.2006.07.037`.
   - Fig. 3b is the rate benchmark used below.

## Fig. 11a: average total signal charge versus field

![Reconstructed digitized Fig. 11a](lippmann_riegler_2004_fig11a_total_signal_charge.svg)

Production source data: [`data/physics_inputs/lippmann_riegler_qE/source_curves.csv`](../../../data/physics_inputs/lippmann_riegler_qE/source_curves.csv)

Axes:

- x: applied gas field, kV/mm
- y: average total signal charge, pC, logarithmic scale
- curves: 0.1 mm, 0.2 mm, and 0.3 mm gas gaps

The 0.3 mm curve is the one used for the Fig. 3b rate validation.

The timing-RPC avalanche simulations use the `C2F4H2 / i-C4H10 / SF6 = 85 / 5 / 10` gas mixture. The surrounding simulation material documents `T = 296.15 K` and `p = 970 mbar` for the timing-RPC charge-spectrum calculations. The short 2006 rate paper imports Fig. 11a but does not restate the pressure convention, so pressure handling is kept explicit below.

## Fig. 3b: digitized rate-effect data

Canonical reference data: [`data/reference/riegler/fig3b_reference_points.csv`](../../../data/reference/riegler/fig3b_reference_points.csv)

An earlier, slightly different digitization is retained as
[`data/reference/riegler/fig3b_legacy_digitization.csv`](../../../data/reference/riegler/fig3b_legacy_digitization.csv)
for provenance and is not consumed by the canonical validation.

Benchmark geometry:

- single gas gap
- gas gap `b = 0.3 mm`
- one resistive layer `a = 3 mm`
- `epsilon_r = 8`
- `rho = 10^12 ohm cm`
- `V_gap = 3 kV`
- `E0 = 100 kV/cm = 10 kV/mm`
- simulated area `3 cm x 3 cm`

For the mean field, the exact DC relation is

```math
\frac{\Delta E}{E_0} = -\frac{\rho a}{b E_0}\Phi Q.
```

With these parameters, using `Q` in pC and `Phi` in Hz/cm^2,

```math
\Delta E/E_0 [\%] = -0.01\,\Phi\,Q_{\rm pC}.
```

## Field-dependent-Q validation

The 2006 paper states that `Q_av` depends on rate and must be obtained iteratively, with starting values at different applied voltages taken from Fig. 11a of the 2004 paper.

For a deterministic mean-field reproduction, the fixed-point equation is

```math
E = E_0\left[1-10^{-4}\Phi\,q(E)_{\rm pC}\right].
```

Piecewise-linear interpolation is used, matching the repository's tabulated deposited-charge closure.

### Test A: Fig. 11a used directly

- RMS residual against digitized Fig. 3b: **1.456 percentage points**
- mean absolute residual: **1.439 percentage points**

The raw curve predicts systematically larger field losses than the digitized Fig. 3b field-dependent-charge series.

### Test B: reduced-field pressure-normalization diagnostic

If the Fig. 11a curve is interpreted as a 970 mbar response and the rate calculation is evaluated at 1013 mbar, equal reduced field requires

```math
E_{970} = E_{1013}\frac{970}{1013}.
```

The closure then becomes

```math
q_{1013}(E)=q_{970}\!\left(E\frac{970}{1013}\right).
```

Results:

- field scaling factor: **0.957551826**
- RMS residual against Fig. 3b: **0.326 percentage points**
- mean absolute residual: **0.279 percentage points**

As a diagnostic only, fitting one field-scale parameter gives **0.964854**, equivalent to about **1005.3 mbar** if the source curve is fixed at 970 mbar; the fitted RMS residual is **0.155 percentage points**. This fitted number is not treated as a historical input.

![Field-dependent-Q validation](lippmann_riegler_field_dependent_validation.svg)

Full comparison: [`lippmann_riegler_field_dependent_validation.csv`](lippmann_riegler_field_dependent_validation.csv)

## Interpretation

1. The constant-`Q = 3 pC` benchmark validates the macroscopic EQS/DC rate-loading limit.
2. The field-dependent case tests the additional microscopic closure `q(E)`.
3. The raw Fig. 11a curve does not reproduce Fig. 3b quantitatively if its field axis is transferred without reconciling gas-pressure conventions.
4. An `E/p` normalization consistent with the documented timing-RPC simulation pressure gives substantially better agreement.
5. Remaining differences can include digitization uncertainty, interpolation, details of the historical iteration, and an unstated pressure convention in the short 2006 proceedings article.
6. The raw digitized coordinates are preserved unchanged, so future work can revisit these assumptions.

## Files

- `../../data/physics_inputs/lippmann_riegler_qE/source_curves.csv`
- `lippmann_riegler_2004_fig11a_total_signal_charge.svg`
- `../../data/reference/riegler/fig3b_reference_points.csv`
- `../../data/reference/riegler/fig3b_legacy_digitization.csv`
- `lippmann_riegler_field_dependent_validation.csv`
- `lippmann_riegler_field_dependent_validation.svg`
