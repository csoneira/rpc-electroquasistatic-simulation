# Model definition

## Scope

This repository contains a numerical proof of concept developed to study whether staggered polymer disk spacers in a multigap resistive plate chamber (MRPC) can redistribute the electric field differently from vertically aligned spacers.

The model is deliberately intermediate in complexity. It goes beyond treating each gas gap independently, because all glass plates participate in a coupled distributed RC network. It does **not** resolve the true 2D/3D field around the circumference of a disk spacer. Values immediately at spacer edges therefore should not be interpreted as quantitative electrostatic singularities.

## Electrical network

Each glass plate is represented by two lateral node chains, one for each face. At lateral cell `i`:

- through-glass conductance: `G_perp = sigma * A_i / t_g`
- through-glass capacitance: `C_perp = eps0 * epsr_glass * A_i / t_g`
- neighboring lateral cells are linked by glass conductance/capacitance using the center-to-center distance.

Each gas gap provides a local capacitive link between the facing glass surfaces. In spacer cells the dielectric constant is changed from gas to the spacer value and avalanche current is disabled.

At equilibrium, the current diagnostic evaluates the conductive branches
already present in this network. On each lower and upper glass-face chain,
`Jx = -sigma * dV/dx`; through each plate, `Jz = -sigma * dV/dz`. The plotted
interior is a linear interpolation between the two face-chain values. It is a
visualization of the reduced-order x-z circuit currents, not a reconstruction
of radial current around a finite disk spacer.

The outermost glass surfaces are held at 0 V and `n_gaps * V_per_gap`. Inner plates are floating and acquire their potentials dynamically from conduction and capacitive charge redistribution.

## Rate loading and deposited-charge closure

The nominal field is

`E0 = V_per_gap / gap`.

The canonical source is written as

`j = flux * q_dep(E_eff)`.

The incident flux is an externally specified uniform operating condition. Once
`q_dep` is defined as the mean charge transferred to the resistive electrode
surfaces per incident event and gap, `j = flux * q_dep` is simply charge-flow
bookkeeping.

The only strong detector-response phenomenology in this rate-feedback chain is
therefore the closure `q_dep(E_eff)`, including the choice to parameterize it
by the effective gap field

`E_eff = (V_upper - V_lower) / gap`.

The historical normalized logistic is retained only as one possible closure,

`q_dep(E) = q0 * f(E/E0)`.

The code also supports constant q, empirical q(E) tables, and arbitrary
registered q(E) functions. The reference scale q0 can be supplied directly from
data or obtained from the historical toy avalanche estimate based on a fixed
effective Townsend coefficient and a saturation electron count.

See `RATE_LOADING_AND_PHENOMENOLOGY.md` for the assumption map and extension
API.

## Time integration

The passive RC network uses backward Euler. If q_dep depends on field, the
source is nonlinear and is solved implicitly with Newton iterations and
backtracking. This was adopted after exploratory explicit/Picard schemes
produced numerical oscillations in the most nonlinear high-rate case.

## Efficiency model

The exploratory efficiency estimator is phenomenological. For each gap it computes an effective Townsend coefficient by scaling the nominal alpha with the historical dimensionless response curve. It estimates the distance needed for a primary cluster to reach a configurable electron threshold, converts the remaining active length into a Poisson mean number of detectable clusters, and combines all gaps:

`eff = 1 - exp(-sum(mu_gap))`.

This is useful for qualitative comparisons but should not be treated as a detector-performance prediction until calibrated against data or microscopic transport simulations.

## Parameter scans

Named scans use the same nodal temporal 2D equations at every point. They may
vary incident rate, glass resistivity, spacer layout/shape, gas-gap and glass
thickness, per-gap voltage, spacer size, and material permittivities. The scan
layer changes configuration and operating-point inputs; it does not substitute
a different solver. Alternative deposited-charge closures q_dep(E) can be
selected explicitly through configuration without changing the EQS solver.
See `PHASE_SPACE.md` and `RATE_LOADING_AND_PHENOMENOLOGY.md`.
