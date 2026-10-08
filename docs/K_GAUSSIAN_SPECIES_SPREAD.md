# Nonlocal K backend: Gaussian species spreading

## Purpose

This backend is the first nonlocal implementation of the Step-1 deposition operator `K`.

It is deliberately modest in physical scope. The configured charge closure `q(E)` still determines the mean deposited endpoint-charge magnitude per incident event and modeled gas gap. The new backend changes only the spatial distribution of the two signed endpoint contributions over the gas-facing detector surfaces.

It is therefore an approximate transport surrogate, **not** a microscopic avalanche/transport calculation and **not** a replacement for Garfield++.

The backend identifier is

```text
local_gap_column_qE_gaussian_species_spread
```

The historical

```text
local_gap_column_qE_zero_spread
```

backend remains the default and remains the canonical compatibility path for the existing production validations.

## Generalized K representation

For source bin `s` and receiver surface element `r`,

\[
K_{rs}
\]

has units

\[
\mathrm{C\,m^{-2}\,event^{-1}}.
\]

The K container is not intrinsically local. A source column may populate multiple receiver rows. Locality or nonlocality is a property of the selected K generator.

The kernel can also retain named sparse components. The built-in q(E) generators currently expose

```text
positive_ion
electron
```

with

\[
K = K_{\mathrm{ion}} + K_e.
\]

The implementation verifies that the component sum reproduces the total sparse K operator.

For every source/event column the integrated signed charge is available through the K conservation diagnostic

\[
Q_s = \sum_r A_r K_{rs}.
\]

For this closed two-surface model,

\[
Q_s \simeq 0
\]

up to floating-point precision. The individual species components integrate to equal-and-opposite endpoint charges.

## Gaussian species-spread model

For a source position `x_s`, the endpoint charge density assigned to receiver position `x_r` is proportional to

\[
w_a(x_r|x_s) = \exp\left[-\frac{(x_r-x_s)^2}{2\sigma_a^2}\right],
\]

where `a` is either the electron or positive-ion component.

The electron and ion widths are independent model parameters:

```text
electron_sigma_mm
ion_sigma_mm
```

The discrete weights are normalized using the physical receiving patch areas, not merely by summing node weights. Consequently the integrated charge of each species is preserved when the Gaussian is truncated or clipped by a detector edge.

The support is truncated at

```text
truncate_sigma * sigma
```

for numerical sparsity.

A zero width is handled exactly as a local delta-like deposition on the source receiver patch. Setting both species widths to zero recovers the historical zero-spread K operator exactly.

## Field direction and species endpoints

The sign of the local effective gap field determines which gas-facing interface receives each species.

For one field orientation, positive ions are deposited on the lower interface and electrons on the upper interface. Reversing the field swaps those endpoint surfaces.

The total event charge remains balanced in either orientation.

## Spacer-blocked surface segments

By default,

```text
respect_blocked_segments = true
```

restricts spreading to the connected active surface segment containing the source bin.

Thus a spacer-blocked column acts as a break in the simple lateral transport surrogate: Gaussian charge from one side is not allowed to jump numerically to the other side merely because the Gaussian tail extends across the spacer.

This is a conservative geometrical rule for the present surrogate. It should not be interpreted as a microscopic statement that real carrier transport has exactly zero probability around a three-dimensional spacer. A future microscopic K provider may model such transport explicitly.

## Configuration

The Step-1 API accepts a configuration of the form

```yaml
deposition:
  backend: local_gap_column_qE_gaussian_species_spread
  gaussian_species_spread:
    electron_sigma_mm: 0.20
    ion_sigma_mm: 0.05
    truncate_sigma: 4.0
    respect_blocked_segments: true
```

The numerical defaults currently used by the backend are the values shown above.

**These default widths are engineering/model defaults only. They are not claimed to be literature-derived or experimentally validated electron/ion transport widths.** A scientific production case using nonzero widths should state the provenance or calibration of those parameters.

The total charge magnitude continues to come from the separately selected charge closure, for example a Lippmann-Riegler LUT, an empirical table, or another registered `q(E)` model.

## Newton coupling

Nonlocal deposition means one source field coordinate can change current deposited onto several receiver nodes. The previous local Jacobian assumption is therefore insufficient.

`DepositionResult` now carries a sparse operator

\[
\frac{\partial \mathbf I_{dep}}{\partial \mathbf r},
\]

where `r` is the vector of source-bin field ratios `|E|/E0`.

The Step-1 Jacobian then applies the chain rule through the local source-coordinate definition

\[
r_s = \frac{|V_{u,s}-V_{l,s}|}{E_0 d},
\]

while allowing the current response itself to be nonlocal.

A finite-difference regression test verifies this generalized Jacobian for the Gaussian species-spread backend.

## Current limitations

The backend remains a local-gap source model even though its receiver response is nonlocal. In particular:

- source bins are still `(gap, x)` columns rather than arbitrary particle-track phase-space bins;
- total event charge is supplied by a macroscopic q(E) closure;
- spreading is one-dimensional along `x` on the two gas-facing surfaces;
- there is no explicit diffusion/drift-time calculation;
- there is no particle-angle or energy dependence;
- there is no transport around three-dimensional spacer geometry;
- the Gaussian widths are not inferred automatically from gas, pressure, temperature or field;
- the production nodal model continues to use the zero-spread backend unless the new backend is explicitly integrated into that runtime path in a later validated change.

These limitations are intentional. This backend establishes and tests the nonlocal, species-resolved K machinery before importing a more microscopic provider.

## Validation invariants

The dedicated Step-1 tests require that:

1. every physical K column is signed-charge conserving;
2. positive-ion and electron components integrate to equal-and-opposite event charges;
3. a wider configured electron Gaussian has a larger charge-weighted lateral variance than the ion distribution;
4. zero species widths reproduce the historical zero-spread K exactly;
5. blocked surface segments are not crossed when the corresponding policy is enabled;
6. the generalized nonlocal Newton Jacobian agrees with finite differences.
