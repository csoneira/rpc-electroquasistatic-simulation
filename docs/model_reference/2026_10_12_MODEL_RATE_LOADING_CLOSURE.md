# Rate-loading closure: flux -> deposited charge -> current -> field

## 1. Canonical factorization

For the present mean-loading model, the detector source is constructed as

\[
\boxed{j(x,t)=\Phi(x,t)\,q_{\rm dep}(E_{\rm eff}(x,t))}
\]

with

- `Phi(x,t)`: prescribed incident particle flux density [Hz/cm²];
- `q_dep(E_eff)`: mean net charge transferred/deposited on the gas-facing resistive-electrode surfaces per incident particle and per modeled gap [C/event];
- `j`: impressed mean interface current density [A/cm²].

In the current implementation the spatial shape is fixed by the irradiation configuration,

\[
\Phi(x,t)=\Phi_{\rm ref}(t)f(x),
\]

where `Phi_ref` is the scalar operating-point flux and `f(x)` is a normalized non-negative lateral density profile. The historical uniform source is the exact special case `f(x)=1`. See `docs/model_reference/2026_10_07_MODEL_IRRADIATION_PROFILES.md` for the built-in uniform, Gaussian, box/square and delta-like profiles, normalization conventions, scan coordinates and dimensionality limitations.

The current density is therefore **not** an independently fitted function `j(E)`. Once the incident-flux distribution is specified, the strong detector-response phenomenology in the rate-loading layer is the deposited-charge closure `q_dep`.

The complete feedback loop is

```text
prescribed incident flux Phi_ref * f(x)
        |
        v
q_dep(E_eff)
        |
        v
j(x) = Phi(x) * q_dep
        |
        v
conservative equal/opposite interface loading
        |
        v
C dV/dt + G V = I_dep(V)
        |
        v
V(x,z,t), E(x,z,t)
        |
        +---------- feedback ----------> q_dep(E_eff)
```

## 2. Meaning of `q_dep`: unconditional mean per incident particle

For use in `j = Phi*q_dep`, the charge must be interpreted as the **unconditional expectation per incident particle**, not merely the mean of a selected sample of triggered or detected avalanches:

\[
\boxed{
q_{\rm dep}(E)
=\mathbb E[Q_{\rm transferred}\mid \text{one incident particle}]
}
\]

Events producing negligible or zero avalanche charge are part of this mean. If an experimental paper reports a charge distribution only for triggered/detected events, its conditional mean cannot be inserted directly unless the corresponding occurrence probability is included consistently.

This distinction separates detector efficiency/selection effects from the charge-flow bookkeeping identity.

## 3. Present phenomenology boundary

For a fixed gas, pressure, temperature, detector geometry and other configured material state, the scalar production closure presently assumes

\[
q_{\rm dep}=q_{\rm dep}(E_{\rm eff}).
\]

There is no additional hidden explicit dependence on flux, irradiation position or irradiation history at fixed field. Spatial non-uniformity is carried by the independent prescribed factor `Phi(x)`, not absorbed into `q_dep`. All currently modeled rate feedback into the charge closure therefore enters through the EQS-induced field change.

If future data require an explicit dependence such as

\[
q_{\rm dep}(E,\Phi,T,\text{history},\ldots),
\]

that should be introduced as an explicit extension of the source closure rather than absorbed into the passive EQS matrices or into the irradiation profile.

## 4. Spatial incident-flux layer

The spatial irradiation layer is implemented separately in `src/mrpc_sim/irradiation.py`. The canonical nodal model evaluates a mesh-resolved `local_flux_Hz_cm2` and multiplies it by the charge returned by `q_dep(E_eff)` at each active x column.

The default configuration is

```json
"irradiation": {
  "profile": "uniform",
  "normalization": "mean",
  "parameters": {}
}
```

so existing uniform-flux studies retain their historical meaning.

Two normalization conventions are available:

- `mean`: the dual-width-weighted mean of `f(x)` is one, so the scalar reference flux is the domain-average incident flux and the integrated incident rate per unit omitted depth is preserved when profile shape changes;
- `peak`: the maximum of `f(x)` is one, so the scalar reference flux is the local peak flux.

The production solver is x-z and translationally invariant in the omitted y direction. A localized profile is therefore a localized **stripe** in the represented detector surface, not a finite x-y beam spot. This distinction must be preserved in experimental comparisons.

The same incident profile is applied to every modeled gas gap. Spacer-blocked columns still receive zero deposition current after the incident profile is evaluated.

## 5. Interface source versus passive material currents

The production nodal solver deposits equal and opposite source currents on the two gas-facing interface rows of every active gas column. The source therefore transfers charge across a gap without creating net detector charge.

This impressed source is distinct from passive conduction. Glass, gas and spacer conductivities enter through the conductance matrix `G`; they do not modify the identity `j = Phi*q_dep`.

The production field equation is

\[
\boxed{\mathbf C\dot{\mathbf V}+\mathbf G\mathbf V=\mathbf I_{\rm dep}(\mathbf V)}.
\]

At equilibrium,

\[
\mathbf G\mathbf V=\mathbf I_{\rm dep}(\mathbf V).
\]

The familiar planar estimate `Delta V ~ j rho t` is one limiting case of this same electrodynamic response.

## 6. Rejected asymmetric ion-collection sensitivity test

An exploratory development branch introduced an `ion_collection_factor` with

\[
Q_e=-q(E),\qquad Q_i=+f_{\rm ion}q(E).
\]

For `f_ion < 1`,

\[
Q_e+Q_i=-(1-f_{\rm ion})q(E)\neq0.
\]

The missing positive charge was not represented by any gas-space-charge state, outlet flux, or external boundary current. The detector-node source was therefore non-conservative. This model is **rejected for physical production use**, and its implementation, tests, configuration parameter, validation sweep and workflow were intentionally not merged into `main`.

The experiment remains useful as provenance because it identifies the physical quantity that a future charge-conserving model would need to redirect: positive ion charge that would otherwise reach the local resistive cathode. A separate research idea asks whether sufficiently fast forced gas flow and a nearby outlet could provide such an explicit charge path. See `docs/research_notes/2026_10_08_RESEARCH_ION_COLLECTION_FACTOR.md` and `docs/proposals/2026_10_08_PROPOSAL_FAST_GAS_ION_CLEARING_IDEA.md`.

Production `main` continues to use only the conservative equal-and-opposite interface source described above.

## 7. Built-in deposited-charge models

All production closures are implemented in `src/mrpc_sim/rate_loading.py` and selected through

```json
"rate_loading": {
  "deposited_charge_model": "..."
}
```

### `zero`

\[
q_{\rm dep}(E)=0.
\]

This is the explicit passive/no-avalanche limit and is useful for isolating leakage, dielectric relaxation and externally driven field behavior.

### `constant`

\[
q_{\rm dep}(E)=q_{\rm ref}.
\]

This is the cleanest baseline for testing pure resistive/electroquasistatic rate loading without avalanche-field feedback.

The reference charge can come from the historical toy avalanche estimate or from a fixed value in pC.

### `abbrescia_2024_alice_std_anchor`

This provenance-named closure uses the same field-independent implementation
as `constant`, with the fixed charge anchored at 45.0917 pC. Campaign 4 selects
it explicitly and records its numeric reference charge in the point config.
The derivation and digitized inputs are stored in
`configs/core/charge_closures/abbrescia_2024_alice_std_anchor.json`: at the ABS=10
knee, infer total current from the measured source-to-gas voltage drop and the
published total electrode resistance, then divide by the total gamma-cluster
rate over the 50 × 50 cm² active area. This is a single-point constant anchor,
not a measured field-dependent `q(E)` curve.

### Rejected historical sigmoid

The repository's former `normalized_logistic` deposited-charge model has been
removed from the implementation, configuration registry, and supported scan
choices. It was a phenomenological sigmoid without a suitable scientific basis
for the article campaigns. Historical study notes may mention it as a rejected
model, but active proposals must select an available closure such as `constant`,
`abbrescia_2024_alice_std_anchor`, `tabulated`,
`alice_250um_empirical`, or `lippmann_riegler_qEg_lut`.

### `tabulated`

A user-provided table in `E/E0` and charge can be supplied directly. Interpolation is piecewise linear. The low-field policy is explicit and can be either endpoint clamping or a zero-charge continuation; the high-field side is clamped to the final tabulated value.

### `alice_250um_empirical`

This is a measurement-anchored absolute-field closure imported during the 2026-10-06 branch consolidation. It is based on digitized total-charge measurements from A.N. Akindinov et al., *Nucl. Instrum. Meth. A* **532** (2004) 562–565, DOI `10.1016/j.nima.2004.04.249`, for a ten-gap 250 µm MRPC.

The production table and provenance are stored under
`data/physics_inputs/alice_250um_empirical/`; the validation/scan configuration
does not contain a duplicate copy of the published values.

The closure is tabulated in absolute effective field at

\[
92,96,100,104,108,112\ \mathrm{kV/cm}.
\]

The repository explicitly maps the reported ten-gap total charge to one modeled gap through

\[
q_{\rm dep,gap}=Q_{\rm total,10gap}/10.
\]

That division is a modeling assumption, not a directly reported experimental observable. Endpoint extrapolation is clamped. See `docs/publication/2026_10_12_PUBLICATION_ALICE_250UM_EMPIRICAL_CHARGE.md`.

### `lippmann_riegler_qEg_lut`

This closure uses the reconstructed Lippmann-Riegler microscopic charge family for 0.1, 0.2 and 0.3 mm timing-RPC gaps and generalizes it into a provisional `q(E,gap)` surface.

Native source curves are interpolated in log charge, intermediate gaps are interpolated between the source families, and out-of-range gap extrapolation is explicitly provisional. A smooth finite-width low-field turn-off prevents an indefinitely positive avalanche tail.

This closure underlies the current Lippmann-Riegler and qualitative Carboni high-rate studies. See `src/mrpc_sim/lippmann_riegler_lut.py` and the validation documents under `docs/publication/reference_data/`.

Its native Fig. 11a source curves live under
`data/physics_inputs/lippmann_riegler_qE/`. Published Fig. 3b benchmark points
remain separate analysis-only evidence under `data/reference/riegler/`.

## 8. Registering a custom charge model

The consolidated code preserves runtime extensibility from the earlier deposited-charge refactor:

```python
from mrpc_sim.rate_loading import register_deposited_charge_model


def my_charge(E_over_E0, cfg):
    ...
    return q_C


register_deposited_charge_model("my_charge", my_charge)
```

`register_deposited_charge_model(name, function, derivative=None)` accepts a function of `(E_over_E0, cfg)` returning charge in coulombs per incident event/gap.

If an analytic derivative `dq/d(E/E0)` is supplied, it is used by the nonlinear Newton Jacobian. If no derivative is supplied, the rate-loading layer constructs a centered numerical derivative. The EQS solver itself does not need to be changed.

Built-in names cannot be overwritten accidentally.

Spatial density functions have a separate runtime registry in `mrpc_sim.irradiation`; registering an irradiation function does not modify the charge-closure registry.

## 9. What remains outside the scalar closure

Calling `q_dep(E)` the strong detector-response phenomenology does not make the whole simulation assumption-free. The macroscopic model also assumes, as configured for a given study:

- two-dimensional translational invariance in the omitted direction;
- a prescribed spatial incident-flux shape rather than event-level particle positions;
- linear permittivities;
- specified bulk conductivities for glass, gas and spacer;
- ideal external Dirichlet HV boundaries;
- an interface representation of mean avalanche charge transfer;
- idealized spacer/contact geometry;
- deterministic mean loading rather than event-level stochastic deposition.

Microscopic electron/ion transport, gas-flow advection of charged species, signal formation, detailed surface conduction and mechanics remain outside the canonical scalar closure and must not be hidden inside the EQS core.

The separate exploratory efficiency estimator is a post-processing phenomenology and is not part of the canonical rate-loading feedback loop.

## 10. Recommended interpretation

A publication-safe statement is:

> Given an incident-flux distribution, detector geometry and material properties, and a specified mean deposited-charge closure `q_dep(E_eff)`, the distributed electroquasistatic solver predicts the resulting time-dependent potential, electric field, passive material currents and rate-induced field redistribution. The relation `j = Phi q_dep` is charge-flow bookkeeping; the spatial irradiation profile specifies where incident particles arrive, while detector-response phenomenology resides in the deposited-charge closure. The production avalanche source is applied with equal and opposite signs to the two gas-facing interfaces, preserving charge transfer across each gap.
