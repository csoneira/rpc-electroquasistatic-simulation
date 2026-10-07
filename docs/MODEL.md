# Model definition

## Scope

This repository studies electric-field redistribution in multigap resistive plate
chambers, especially aligned versus staggered spacer layouts.

The **canonical comparative model** is the validated full-stack temporal 2D x-z
nodal electroquasistatic solver described in `docs/TRANSIENT_2D.md`. The
original 1D lateral/discrete-stack distributed-RC model is retained as a fast
regression and mechanism reference; several sections below document that reduced
representation because it remains useful for understanding the circuit
formalism.

Neither model is a microscopic avalanche/transport simulation or a 3D
mechanical/contact model. Pointwise fields at the ideal tangent fishing-line
contact remain contact-model and mesh sensitive.

## Electrical network

Each glass plate is represented by two lateral node chains, one for each face. At lateral cell `i`:

- through-glass conductance: `G_perp = sigma * A_i / t_g`
- through-glass capacitance: `C_perp = eps0 * epsr_glass * A_i / t_g`
- neighboring lateral cells are linked by glass conductance/capacitance using the center-to-center distance.

In the legacy 1D reference, each gas gap provides a local capacitive link between
the facing glass surfaces. In the canonical 2D model, gas and spacer are
ordinary finite-volume material regions with their configured permittivity and
small finite bulk conductivity. Spacer-intersecting columns still disable the
separate avalanche/rate-loading source.

At equilibrium, the current diagnostic evaluates the conductive branches
already present in this network. On each lower and upper glass-face chain,
`Jx = -sigma * dV/dx`; through each plate, `Jz = -sigma * dV/dz`. The plotted
interior is a linear interpolation between the two face-chain values. It is a
visualization of the reduced-order x-z circuit currents, not a reconstruction
of radial current around a finite disk spacer.

The outermost glass surfaces are held at 0 V and `n_gaps * V_per_gap`. Inner plates are floating and acquire their potentials dynamically from conduction and capacitive charge redistribution.

The canonical passive material law is therefore piecewise
`J_bulk = sigma_material * E` in glass, gas, and spacer. The small gas/spacer
bulk currents are distinct from the event-rate loading
`j = flux * q_dep(E_eff)`, which remains an equal/opposite interface source.

## Rate loading and deposited charge

The nominal field is

`E0 = V_per_gap / gap`.

The rate-loading law is factored as

`j = flux * q_dep(E_eff)`.

Here the incident flux is a prescribed operating-point input and
`q_dep(E_eff)` is the mean charge transferred/deposited on the gas-facing
resistive surfaces by one incident particle.

Within the rate-loading chain, `q_dep(E_eff)` is the strong detector-response
closure. The conversion `j = flux * q_dep` is an averaging identity, while
the resulting field sag and redistribution are computed by the RC/EQS solver.

The historical normalized logistic function remains available only as one model
for `q_dep(E)/q_ref`; it is no longer described as a separate phenomenological
`j(E)` law. The code also supports a constant-charge baseline and tabulated
empirical charge curves through `src/mrpc_sim/rate_loading.py`.

The default reference charge is still obtained from the existing simplified
avalanche estimate using a fixed effective Townsend coefficient, primary-cluster
assumptions and a hard space-charge saturation electron count. That reference
charge can instead be supplied directly from measurement or another model.

See `docs/RATE_LOADING_CLOSURE.md` for the robustness/assumption hierarchy.

## Time integration

The passive RC network uses backward Euler. The field-dependent avalanche source is solved implicitly with Newton iterations and backtracking. This was adopted after exploratory explicit/Picard schemes produced numerical oscillations in the most nonlinear high-rate case.

## Efficiency model

The current efficiency estimator is phenomenological. For each gap it computes an effective Townsend coefficient by scaling the nominal alpha with the same field-response curve used by the current model. It estimates the distance needed for a primary cluster to reach a configurable electron threshold, converts the remaining active length into a Poisson mean number of detectable clusters, and combines all gaps:

`eff = 1 - exp(-sum(mu_gap))`.

This is useful for qualitative comparisons but should not be treated as a detector-performance prediction until calibrated against data or microscopic transport simulations.

## Parameter scans

Named scans use the same nodal temporal 2D equations at every point. They may
vary incident rate, glass resistivity, spacer layout/shape, gas-gap and glass
thickness, per-gap voltage, spacer size, and material permittivities. The scan
layer changes configuration and operating-point inputs; it does not substitute
a different solver. Rate-loading studies may deliberately select a different
`q_dep(E)` closure while leaving the field solver unchanged. See
`PHASE_SPACE.md`.

## Optional one-way mechanics layer

An explicitly separate equilibrium post-processor evaluates gas Maxwell stress
from the final saved 2D field, extracts gas-side surface traction, and solves
simply supported Euler–Bernoulli and Timoshenko beam models for glass between
two fishing-line supports. It neither changes the canonical electrical
equations nor feeds deformation back into them. See
`ELECTROMECHANICAL_POSTPROCESS.md` for its equations, configuration, outputs,
and limitations.
