# Model definition

## Scope

This repository studies electric-field redistribution in multigap resistive plate
chambers, especially aligned versus staggered spacer layouts.

The **canonical comparative model** is the validated full-stack temporal 2D x-z
nodal electroquasistatic solver described in `docs/model_reference/2026_10_13_MODEL_TRANSIENT_2D.md`. The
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
`j = Phi(x) * q_dep(E_eff)`, which remains an equal/opposite interface source.

## Rate loading, irradiation density, and deposited charge

The nominal field is

`E0 = V_per_gap / gap`.

The rate-loading law is factored as

`j(x,t) = Phi(x,t) * q_dep(E_eff(x,t))`.

The canonical implementation writes the incident flux as

`Phi(x,t) = Phi_ref(t) * f(x)`,

where `Phi_ref` is the scalar operating-point rate used by the existing case and
scan machinery and `f(x)` is a prescribed non-negative lateral irradiation
density. The historical uniform source is exactly `f(x)=1`.

Built-in profiles are `uniform`, `gaussian`, `box`/`square`, and a
mesh-resolved `delta` profile. Additional density functions can be registered at
runtime without modifying the EQS solver. Two normalization conventions are
available: `mean`, which keeps the dual-width-weighted domain-average flux equal
to `Phi_ref`, and `peak`, which interprets `Phi_ref` as the maximum local flux.

Because the production model is x-z and translationally invariant in the
omitted y direction, these profiles are functions of x only. A localized
Gaussian therefore represents a Gaussian **stripe**, not a finite circular x-y
beam spot; a box/square profile likewise represents an x-localized stripe.
This distinction is part of the model definition and must be retained in
experimental comparisons.

The irradiation layer changes only where incident particles arrive. It does not
change the passive conductance/capacitance matrices and it does not redefine the
deposited-charge closure. Spacer-blocked columns still receive zero deposition
current after the incident profile has been evaluated.

`q_dep(E_eff)` is the mean charge transferred/deposited on the gas-facing
resistive surfaces by one incident particle. Within the rate-loading chain,
`q_dep(E_eff)` is the strong detector-response closure. The conversion
`j = Phi*q_dep` is charge-flow bookkeeping, while the resulting field sag and
redistribution are computed by the RC/EQS solver.

The former normalized logistic `q_dep(E)/q_ref` closure has been removed. The
separate sigmoid used by the legacy efficiency helper does not enter rate
loading. The code supports a constant-charge baseline and tabulated empirical
charge curves through `src/mrpc_sim/rate_loading.py`.

The default reference charge is still obtained from the existing simplified
avalanche estimate using a fixed effective Townsend coefficient, primary-cluster
assumptions and a hard space-charge saturation electron count. That reference
charge can instead be supplied directly from measurement or another model.

See `docs/model_reference/2026_10_12_MODEL_RATE_LOADING_CLOSURE.md` for the robustness/assumption hierarchy and
`docs/model_reference/2026_10_07_MODEL_IRRADIATION_PROFILES.md` for the spatial-profile API, normalization,
parameter-scan coordinates, and limitations.

## Rejected asymmetric ion-collection experiment

A discarded development branch explored a scalar `ion_collection_factor` that
left the electron-side avalanche source at full magnitude while reducing only
the positive-ion-side source. For one event the assignment was effectively

\[
Q_e=-q(E),\qquad Q_i=+f_{\rm ion}q(E),
\]

so

\[
Q_e+Q_i=-(1-f_{\rm ion})q(E)\neq0
\]

for every `f_ion < 1`.

Because the missing positive charge was not represented by another state,
boundary flux, or external current, that source violates charge conservation in
the modeled detector domain. The implementation, sweep script, tests,
configuration parameter and workflow were therefore **not merged into `main`**.
The production solver continues to use equal-and-opposite avalanche interface
currents.

The experiment remains useful as scientific provenance because it motivated a
charge-conserving open-system question: whether sufficiently fast forced gas
flow could export some positive avalanche ions through a nearby outlet before
local cathode collection. Such a model would have to represent the ionic outlet
flux explicitly and is not part of the present solver.

See `docs/research_notes/2026_10_08_RESEARCH_ION_COLLECTION_FACTOR.md` for the discarded-model analysis and
`docs/proposals/2026_10_08_PROPOSAL_FAST_GAS_ION_CLEARING_IDEA.md` for the follow-up research idea.

## Time integration

The passive RC network uses backward Euler. The field-dependent avalanche source is solved implicitly with Newton iterations and backtracking. This was adopted after exploratory explicit/Picard schemes produced numerical oscillations in the most nonlinear high-rate case.

## Legacy reference efficiency observable

The retained reduced-order 1D workflow can derive a phenomenological efficiency
observable during analysis. For each gap it scales a nominal effective Townsend
coefficient with the historical normalized response curve, estimates the active
length available for a primary cluster to reach a configurable threshold, turns
that length into a Poisson mean number of detectable clusters, and combines the
gaps as

`eff = 1 - exp(-sum(mu_gap))`.

This reduction lives in `mrpc_analysis.legacy_efficiency`; it is **not part of
the canonical EQS state evolution, Step-1 deposition model, or validated
high-rate field solver**. It is retained for reproduction of historical
reference figures and should not be treated as a detector-performance prediction
without calibration against data or microscopic transport/electronics models.

## Parameter scans

Named scans use the same nodal temporal 2D equations at every point. They may
vary incident rate, glass resistivity, spacer layout/shape, gas-gap and glass
thickness, per-gap voltage, spacer size, material permittivities, and the
spatial irradiation profile and its built-in parameters. The scan layer changes
configuration and operating-point inputs; it does not substitute a different
solver. Rate-loading studies may deliberately select a different `q_dep(E)`
closure while leaving the field solver unchanged. See `PHASE_SPACE.md` and
`IRRADIATION_PROFILES.md`.

The rejected asymmetric ion-collection factor is not a production phase-space
coordinate.

## Optional one-way mechanics layer

An explicitly separate equilibrium post-processor evaluates gas Maxwell stress
from the final saved 2D field, extracts gas-side surface traction, and solves
simply supported Euler–Bernoulli and Timoshenko beam models for glass between
two fishing-line supports. It neither changes the canonical electrical
equations nor feeds deformation back into them. See
`ELECTROMECHANICAL_POSTPROCESS.md` for its equations, configuration, outputs,
and limitations.
