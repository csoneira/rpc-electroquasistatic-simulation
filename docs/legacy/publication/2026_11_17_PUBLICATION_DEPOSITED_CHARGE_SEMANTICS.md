# Deposited-charge semantics and extension boundary

## Purpose

This note preserves the scientifically important semantics established during the former `refactor/deposited-charge-closure` branch and reconciles them with the current production architecture.

The current code location is `src/mrpc_sim/rate_loading.py`; older notes that referred to a `deposited_charge` configuration block or to registration in `physics.py` describe an earlier implementation and should not be copied literally into new configurations.

## Unconditional mean charge per incident particle

The rate-loading identity is

\[
j=\Phi\,q_{\rm dep}(E_{\rm eff}).
\]

For this identity to be interpreted correctly, `q_dep` is the **unconditional mean transferred/deposited charge per incident particle and per modeled gap**, not the conditional mean charge of only triggered or detected avalanches:

\[
q_{\rm dep}(E)
=\mathbb E\!\left[
Q_{\rm transferred}
\mid
\text{one incident particle}
\right].
\]

Events that produce negligible or zero avalanche charge therefore belong in the expectation. If an experimental source reports a charge spectrum only for selected, triggered, or detected events, its conditional mean cannot be inserted directly into `j=Phi*q_dep` unless the corresponding occurrence probability is included consistently.

This distinction is particularly important when comparing detector-current data, efficiency-selected charge measurements, and microscopic avalanche simulations.

## Current phenomenology boundary

For fixed gas, geometry, pressure, temperature and other configured state variables, the present mean-loading closure assumes

\[
q_{\rm dep}=q_{\rm dep}(E_{\rm eff}).
\]

Consequently all modeled rate feedback enters indirectly through the field evolution:

\[
\Phi\uparrow
\rightarrow
j\uparrow
\rightarrow
\text{resistive/EQS field redistribution}
\rightarrow
E_{\rm eff}\downarrow
\rightarrow
q_{\rm dep}(E_{\rm eff})\text{ changes}.
\]

There is no additional explicit dependence on irradiation history or flux at fixed field in the current scalar closure. If measurements or microscopic calculations establish such dependence, the closure should be generalized explicitly, for example to

\[
q_{\rm dep}(E,\Phi,T,\text{history},\ldots),
\]

rather than hiding the effect in the passive EQS equations.

## Dynamic registration of custom charge models

The consolidated implementation retains the useful extension principle from the refactor branch: a new charge model can be registered without modifying the EQS solver.

`register_deposited_charge_model(name, function, derivative=None)` accepts a function of `(E_over_E0, cfg)` returning charge in coulombs per event. If an analytic derivative with respect to `E/E0` is not supplied, the rate-loading layer constructs a centered numerical derivative for the Newton Jacobian.

This is intended for empirical fits, externally generated tables, microscopic-surrogate models, or experimental closures that do not merit hard-coding into the solver.

The built-in closures remain separately registered and include the passive zero-source limit, constant charge, ordinary tabulated data, the ALICE 250 µm empirical absolute-field closure, and the Lippmann-Riegler `q(E,gap)` LUT. The former normalized-logistic deposited-charge closure was removed.

## Source representation versus microscopic avalanche development

Once the mean current density is known, the production nodal model deposits equal and opposite interface currents on the two gas-facing boundaries of each active gas column. This is a conservative macroscopic representation of net transferred charge. It does not attempt to reproduce microscopic avalanche trajectories, ion drift, Ramo-induced readout charge, or event-level field fluctuations.

Those effects belong in a future microscopic deposition operator or stochastic source layer, not in the passive EQS material matrices.

## Recommended publication wording

A concise statement that remains valid across the present built-in closures is:

> Given incident flux, detector geometry and material properties, and a specified mean deposited-charge closure `q_dep(E_eff)`, the distributed electroquasistatic solver predicts the resulting time-dependent potential, electric field, material currents and rate-induced field redistribution. The relation `j = Phi q_dep` is charge-flow bookkeeping; the detector-response phenomenology resides in the deposited-charge closure.
