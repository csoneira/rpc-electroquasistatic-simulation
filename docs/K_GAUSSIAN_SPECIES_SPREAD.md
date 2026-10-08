# Physical K receivers and lightweight transport backends

## Scope

Step 1 maps an incident-source phase-space bin to deposited charge on physical
receiver surfaces. The EQS solver downstream consumes only the part of that
deposition that currently maps to EQS nodes.

The implemented local-gap K backends are:

```text
local_gap_column_qE_zero_spread
local_gap_column_qE_gaussian_species_spread
local_gap_column_qE_lightweight_monte_carlo
```

All three use the same q(E) closure for the total endpoint-charge magnitude per
incident event and modeled gas gap. They differ only in the transport map from a
source bin to physical receiving surfaces.

The nonzero-spread backends remain transport surrogates. They are not
Garfield++ and the default widths are not claimed to be measured transport
constants.

## First-class physical receiver surfaces

The K rows no longer need to be interpreted as anonymous EQS nodes.

Each receiver row carries:

- a physical `receiver_surface_id`;
- a receiver kind;
- physical receiver area;
- optional metadata;
- an EQS node index, or `-1` when that physical surface is not yet represented
  by a dedicated EQS state/DOF.

For the current local-gap implementation the physical surface IDs include, for
example,

```text
rpc_detector_0:gap0:lower_resistive_surface
rpc_detector_0:gap0:upper_resistive_surface
rpc_detector_0:gap0:spacer0:left_side
rpc_detector_0:gap0:spacer0:right_side
```

The resistive-plate gas faces map to EQS nodes.

The spacer sides currently have `receiver_node = -1`. This is deliberate.
Charge intercepted by a dielectric spacer is physically recorded in K, but the
present EQS state does not yet contain a dedicated spacer-surface-charge DOF.
The implementation therefore does **not** inject spacer-intercepted current into
an arbitrary neighbouring glass node.

This produces two distinct accounting quantities:

```text
assembled EQS current
physical receiver current
```

For a closed K column, physical receiver charge still satisfies

\[
\sum_r A_r K_{rs} \simeq 0.
\]

The assembled EQS current need not sum to zero when part of the event charge is
stored on a physical receiver that has no EQS state yet.

That distinction is intentional and prevents hidden charge reassignment.

## Species resolution

The built-in q(E) transport generators retain

```text
positive_ion
electron
```

components, with

\[
K = K_{\rm ion} + K_e.
\]

Each species component can be integrated separately by source column or by
physical receiver surface.

For every active event/source column,

\[
Q_{\rm ion}=+q(E),
\qquad
Q_e=-q(E),
\]

up to floating-point precision.

## Corrected spacer-interception semantics

The previous Gaussian surrogate restricted spreading to the connected
unblocked glass segment and then renormalized the remaining Gaussian weight.
That effectively reassigned charge that would have encountered the spacer onto
nearby glass.

That behavior is no longer used.

For a source at x_s, the unconstrained deterministic transport weight is still

\[
w_a(x|x_s)
\propto
\exp\left[-\frac{(x-x_s)^2}{2\sigma_a^2}\right].
\]

The distribution is normalized over the modeled detector span before spacer
interception is applied.

A candidate trajectory that enters or crosses a spacer is assigned to the first
spacer side encountered.

Thus, schematically,

\[
q_a
=
q_{a,\mathrm{plate}}
+
q_{a,\mathrm{spacer}},
\]

rather than

\[
q_{a,\mathrm{plate}}
\rightarrow
q_a
\]

by post-interception renormalization.

The plate density on the accessible side of a spacer therefore does not receive
an artificial compensating enhancement.

The corresponding regression test explicitly compares the open-surface and
spacer cases and requires the near-side plate K density to remain unchanged.

### Spacer receiver area

Finite spreading near a spacer requires the geometry to provide

```text
spacer_side_area_m2
```

for one represented gas-facing spacer side.

This makes the spacer K rows true charge-density rows with units
C/m2/event rather than dimensionless bookkeeping buckets.

For a rectangular spacer extruded through an out-of-plane depth b, a natural
choice is

\[
A_{\rm side}=d_{\rm gap} b.
\]

For a circular fishing line, the appropriate gas-facing surface area should be
chosen consistently with the 2D extrusion convention, for example using the
represented half-cylinder surface when one side is treated as one receiver.

The generator refuses finite spacer interception if this physical area is not
provided.

## Deterministic Gaussian backend

Backend:

```text
local_gap_column_qE_gaussian_species_spread
```

Configuration:

```yaml
deposition:
  backend: local_gap_column_qE_gaussian_species_spread

  gaussian_species_spread:
    electron_sigma_mm: 0.20
    ion_sigma_mm: 0.05
    truncate_sigma: 4.0
    respect_blocked_segments: true
```

The defaults remain

\[
\sigma_e=0.20\ {\rm mm},
\qquad
\sigma_i=0.05\ {\rm mm}.
\]

They are model defaults only.

`respect_blocked_segments: true` now means first-hit spacer interception:
transport to a target patch beyond a spacer does not pass through the spacer.
It is assigned to the side of the first spacer encountered.

It does **not** mean "truncate the Gaussian and renormalize the glass side".

With `respect_blocked_segments: false`, targets physically inside the spacer
footprint are still intercepted, but an endpoint target beyond a spacer is not
treated as a first-hit obstruction. This switch exists mainly for controlled
transport comparisons.

Numerical `truncate_sigma` still limits the Gaussian support. Truncation and the
current detector-edge conditioning are numerical/domain policies; neither is
used to redistribute spacer-intercepted charge onto the plate.

Setting both species widths to zero exactly recovers the historical zero-spread
operator.

## Extremely lightweight Monte Carlo backend

Backend:

```text
local_gap_column_qE_lightweight_monte_carlo
```

Example:

```yaml
deposition:
  backend: local_gap_column_qE_lightweight_monte_carlo

  lightweight_monte_carlo:
    electron_sigma_mm: 0.20
    ion_sigma_mm: 0.05
    truncate_sigma: 4.0
    samples_per_species: 256
    seed: 1729
    respect_blocked_segments: true
```

The MC is intentionally minimal.

For each active `(gap, x)` source bin and each carrier species it:

1. samples a lateral endpoint displacement from a truncated normal distribution;
2. maps the endpoint to the structured receiver patches;
3. checks whether the source-to-endpoint path first encounters a spacer;
4. assigns a first-hit sample to the corresponding physical spacer side;
5. otherwise deposits it on the appropriate resistive-plate gas face;
6. converts sample fractions into K surface charge density.

The total event charge magnitude is still q(E). The MC only supplies the
receiver fractions.

The default sample count is only

```text
256 samples per species per source bin
```

so this is intended as an inexpensive bridge between the deterministic Gaussian
surrogate and a future microscopic transport provider.

### Deterministic seed policy

The MC K must remain stable inside the implicit Newton solve.

Therefore each source/species stream is generated from a deterministic seed
constructed from

```text
base seed
gap index
source x index
species code
```

Repeated evaluations at the same geometry/configuration generate exactly the
same transport fractions.

This means q(E) can change continuously during Newton iteration without
resampling noise entering the source Jacobian.

A regression test requires bitwise-identical K matrices for repeated calls with
the same seed.

### Monte Carlo conservation

Every accepted sample is assigned to exactly one physical receiver.

Consequently each species still integrates exactly to its endpoint charge:

\[
\sum_r A_r K^{\rm ion}_{rs}=+q_s,
\]

\[
\sum_r A_r K^e_{rs}=-q_s.
\]

The combined K column therefore remains charge balanced to floating-point
precision.

### Current edge policy

For this lightweight implementation, samples outside the modeled detector span
are resampled. This intentionally matches the current deterministic backend's
conditioned finite-domain behavior.

This is separate from spacer interception.

No sample intercepted by a spacer is resampled or reassigned to glass.

A future WORLD-level transport provider may instead introduce explicit outer
surfaces and allow charge to leave the detector object into other WORLD
receivers.

## Newton coupling

For both Gaussian and lightweight-MC transport, the spatial transport pattern is
independent of q(E) magnitude for a fixed geometry/configuration.

Step 1 therefore constructs

\[
\frac{\partial \mathbf I_{\rm dep}}{\partial \mathbf r}
\]

with

\[
r_s=\frac{|E_s|}{E_0},
\]

and applies the same nonlocal chain rule used by the existing implicit solver.

For the Monte Carlo backend the fixed seed guarantees that the physical K and
the derivative K use the same sampled transport map.

Finite-difference tests cover both deterministic Gaussian and lightweight-MC
Jacobians.

## What is not yet modeled

The following limitations are explicit:

- source bins are still local `(gap, x)` columns rather than general track
  phase-space states;
- the q(E) closure still determines total event charge;
- the transport surrogate is one-dimensional in x;
- no explicit drift time, diffusion coefficient, attachment, space charge or
  microscopic collision process is simulated;
- spacer-side charge is physically accounted in K but is not yet evolved as a
  dedicated EQS surface-charge state;
- no current is fabricated on the glass to compensate spacer interception;
- default sigma values remain unvalidated engineering/model values;
- the canonical production nodal model still uses the historical zero-spread
  entry point unless a nonlocal backend is explicitly invoked through the K
  generation API.

The lightweight MC is therefore a deliberately small K generator, not a
microscopic detector simulator.

## Regression invariants

The Step-1 tests require that:

1. zero-spread behavior remains exactly backward compatible;
2. receiver surfaces have stable physical IDs and kinds;
3. each physical K column is charge conserving over all receiver surfaces;
4. species components integrate to equal-and-opposite endpoint charges;
5. introducing a spacer does not boost the surviving glass-side Gaussian
   density;
6. intercepted charge is assigned to a spacer-side receiver;
7. finite spacer spreading requires a physical spacer-side area;
8. repeated lightweight-MC calls with the same seed produce identical K;
9. the MC dispatcher selects the requested backend;
10. Gaussian and MC nonlocal source Jacobians agree with finite differences.
