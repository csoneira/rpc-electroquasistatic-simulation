# Spatial irradiation profiles

## Scope

The canonical production solver is a two-dimensional **x-z** electroquasistatic model. Its incident-particle loading can now be prescribed as a lateral density profile instead of being restricted to a uniform flux.

The source factorization remains

```text
local incident flux Phi(x)
        -> q_dep(E_eff(x))
        -> j(x) = Phi(x) * q_dep(E_eff(x))
        -> equal/opposite loading at the two faces of each active gas gap
        -> EQS redistribution
```

This extension changes only the prescribed incident flux. It does **not** change the deposited-charge closure `q_dep`, the passive glass/gas/spacer conductivities, or the capacitance/conductance matrices.

### Dimensionality warning

The production field solve is x-z and is translationally invariant along the omitted y direction. Therefore an irradiation profile is currently a function of **x only**.

A localized Gaussian in this model represents a Gaussian **stripe** that is uniform along the omitted y direction. It must not be described as a fully localized circular x-y beam spot. A genuine finite x-y spot requires a higher-dimensional model.

## Configuration

The default remains exactly uniform:

```json
"irradiation": {
  "profile": "uniform",
  "normalization": "mean",
  "parameters": {}
}
```

If the `irradiation` block is absent, the same uniform default is used for backward compatibility.

The scalar `rate_Hz_cm2` / `flux_Hz_cm2` used by the existing operating-point machinery remains the reference flux. The selected profile converts it into the nodal vector `model.local_flux_Hz_cm2`.

## Built-in profiles

### Uniform

```json
"irradiation": {
  "profile": "uniform",
  "normalization": "mean",
  "parameters": {}
}
```

The local flux is equal to the scalar reference flux at every x node. This reproduces the historical source exactly.

### Gaussian

```json
"irradiation": {
  "profile": "gaussian",
  "normalization": "peak",
  "parameters": {
    "center_mm": 40.0,
    "sigma_mm": 5.0
  }
}
```

The unnormalized shape is

\[
f(x)=\exp\left[-\frac{1}{2}\left(\frac{x-x_0}{\sigma}\right)^2\right].
\]

`center_mm` is measured from the left boundary of the x domain. If omitted, the domain midpoint is used. `sigma_mm` is required and must be positive.

This is the natural first approximation to the localized irradiation used in the Zhu thin-glass beam test, but a quantitative reproduction requires the experimental beam width/profile. No such width is assumed by the implementation.

### Box / square region of interest

```json
"irradiation": {
  "profile": "box",
  "normalization": "mean",
  "parameters": {
    "x_min_mm": 30.0,
    "x_max_mm": 50.0
  }
}
```

`box` is one inside the requested lateral interval and zero outside. `square` is provided as an alias for the same x-only profile. In the x-z model this is a uniform irradiated stripe, not a finite x-y square.

### Delta-like source

```json
"irradiation": {
  "profile": "delta",
  "normalization": "mean",
  "parameters": {
    "center_mm": 40.0
  }
}
```

The implementation places the source on the x node nearest `center_mm`. This is a **mesh-resolved delta-like source**, not an exact mathematical Dirac distribution.

With `mean` normalization its integrated incident rate per unit omitted depth is preserved as the mesh changes, but the local peak necessarily depends on the dual-cell width. Any local-field conclusion from this profile therefore requires a mesh-convergence check.

## Normalization conventions

Two normalization conventions are supported.

### `mean`

For nodal shape values `f_i` and x-direction dual widths `w_i`,

\[
\frac{\sum_i f_i w_i}{\sum_i w_i}=1.
\]

The scalar reference flux is therefore the **domain-average incident flux**. Changing the shape at fixed scalar flux preserves the integrated incident rate per unit omitted y depth.

This is the recommended normalization when comparing the electrical consequences of different spatial patterns at fixed total incident rate in the x-z model.

### `peak`

\[
\max_i f_i=1.
\]

The scalar reference flux is then the **peak local flux**. This is useful when an experimental beam intensity is quoted as a local peak density.

These two conventions answer different physical questions and should not be mixed in a comparison.

## Interaction with spacers

The irradiation profile describes the incident particle density before the active-gap mask is applied. The canonical source still sets deposited current to zero in spacer-blocked columns.

Consequently, with `mean` normalization the total **incident** rate is conserved across profile choices, while the total deposited active-gap current can change if a localized profile overlaps a spacer. That behavior is intentional.

The same incident profile is applied to every gas gap. Gap-dependent irradiation has not been introduced.

## Parameter scans

The normal `configs/parameter_scans.json` machinery can sweep or fix irradiation controls using the following scan-facing coordinates:

- `irradiation_profile`
- `irradiation_normalization`
- `irradiation_center_mm`
- `irradiation_sigma_mm`
- `irradiation_x_min_mm`
- `irradiation_x_max_mm`

For example, a Gaussian-position scan can contain:

```json
{
  "fixed": {
    "irradiation_profile": "gaussian",
    "irradiation_normalization": "peak",
    "irradiation_sigma_mm": 4.0
  },
  "axes": {
    "irradiation_center_mm": [20.0, 30.0, 40.0, 50.0, 60.0]
  }
}
```

These coordinates are resolved into the same `irradiation` configuration block used by the canonical solver.

## Runtime registration of other density functions

Additional non-negative profiles can be registered without changing the solver:

```python
import numpy as np
from mrpc_sim.irradiation import register_irradiation_profile


def triangular(x_m, cfg):
    p = cfg["irradiation"]["parameters"]
    center_m = float(p["center_mm"]) * 1e-3
    halfwidth_m = float(p["halfwidth_mm"]) * 1e-3
    return np.maximum(1.0 - np.abs(x_m - center_m) / halfwidth_m, 0.0)


register_irradiation_profile("triangular", triangular)
```

A registered function receives the x-node coordinates and the full configuration and returns a dimensionless density shape. The common validation layer then requires the returned array to have the correct shape, to be finite and non-negative, and to contain at least one positive value. The selected `mean` or `peak` normalization is applied afterwards.

The scan catalog validates profile names against profiles registered in the process. Custom profile-specific parameters are currently most naturally supplied through a dedicated configuration file or through Python; the generic scan-facing coordinates above cover the built-in profiles.

## Mutable operating-point flux

Existing code frequently reuses a model and changes

```python
model.flux_Hz_cm2 = new_rate
```

between stationary or transient operating points. `flux_Hz_cm2` is now a property: assigning a new scalar reference flux automatically rebuilds `model.local_flux_Hz_cm2` with the same profile and normalization. Existing uniform-flux scans therefore retain their historical behavior.

## Interpretation

The new source model is

\[
j_g(x,t)=\Phi_{\rm ref}(t) f(x)\,q_{\rm dep}\!\left(E_{\rm eff,g}(x,t)\right),
\]

where `f(x)` is the fixed normalized spatial shape selected by the configuration and `Phi_ref` is the scalar operating-point flux. The current implementation does not provide an independently time-varying beam shape `f(x,t)`.

This separation is deliberate:

- `Phi_ref f(x)` describes **where particles arrive**;
- `q_dep(E_eff)` describes **how much mean charge each incident particle deposits**;
- the EQS solver describes **how that loading redistributes the detector potential and field**.

Keeping these three roles separate is important for both validation and future extensions.
