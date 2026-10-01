# Rate-loading closure: flux -> deposited charge -> current -> field

This document states the rate-loading assumptions of the MRPC simulation as
explicitly as possible.

## Central factorization

For the present operating-point studies, the incident particle flux is spatially
uniform and constant in time:

```math
\Phi = \text{constant}.
```

The average loading current density is **not** treated as an independent
phenomenological function of electric field. It is always constructed as

```math
\boxed{
j(x,t)=\Phi\,\bar q_{\rm dep}\!\left(E_{\rm eff}(x,t)\right)
}
```

where

- `Phi` is the incident rate per unit area [Hz/cm2];
- `q_dep(E_eff)` is the mean charge transferred/deposited on the gas-facing
  resistive-electrode surfaces by one incident particle [C/event];
- `j` is the resulting mean current density [A/cm2].

The relation

```math
j=\Phi q
```

is bookkeeping/averaging, not a separately fitted current law. Once the incident
flux is specified, the **only strong detector-response closure in the rate
loading is the choice of**

```math
\boxed{\bar q_{\rm dep}(E_{\rm eff}).}
```

The previous expression

```text
j(E) = j0 * f(E/E0)
```

must therefore be interpreted only as an algebraically compressed form of

```math
j(E)=\Phi\,[q_0 f(E/E_0)].
```

The sigmoid/logistic function is one optional model for **deposited charge per
event**, not a fundamental or independent current-versus-field law.

## Robustness of each arrow

The simulation chain is

```text
constant incident flux Phi
        |
        v
mean deposited charge q_dep(E_eff)
        |
        v
j = Phi * q_dep
        |
        v
equal/opposite interface current loading
        |
        v
2D electroquasistatic RC/FV evolution
        |
        v
V(x,z,t), E(x,z,t)
        |
        +------ feedback through E_eff ------> q_dep(E_eff)
```

The status of the arrows is intentionally different.

### 1. Incident flux -> event rate

**Status: operating-point input.**

The present four-corner studies prescribe a uniform constant flux, for example
10 kHz/cm2 or the configured cosmic rate. No beam-profile or spill-time
phenomenology is being inferred.

### 2. Field -> deposited charge per event

**Status: strong detector-response phenomenology / closure.**

This is the uncertain part that may be replaced by better information:

```math
\bar q_{\rm dep}=\bar q_{\rm dep}(E_{\rm eff}).
```

It may come from:

- a constant-charge approximation;
- an empirical fit to measured mean deposited charge versus field/HV;
- a simplified analytic avalanche model;
- a Garfield++/Magboltz-informed calculation;
- a directly tabulated experimental or microscopic-simulation curve.

Changing this function changes the detector-response phenomenology while leaving
the electroquasistatic solver unchanged.

### 3. Deposited charge and flux -> current density

**Status: robust averaging identity.**

```math
j=\Phi\bar q_{\rm dep}.
```

For independent events, rate per area times mean charge per event is the mean
charge flow per area per time. This step introduces no additional fitted
field-response function.

### 4. Current density -> interface loading

**Status: macroscopic source representation.**

The canonical nodal model deposits equal and opposite currents on the two
gas-facing interface rows of each active gas column. This represents net charge
transfer across a gap at the macroscopic timescale of the RC calculation.
Spacer-blocked columns receive no avalanche source.

This is a modeling idealization of where the average transferred charge enters
the electroquasistatic problem, but it is not an independent rate-response
phenomenology.

### 5. Interface loading -> voltage and field redistribution

**Status: electroquasistatic field model.**

The downstream evolution is governed by

```math
\mathbf C\dot{\mathbf V}
+
\mathbf G\mathbf V
=
\mathbf I_{\rm load},
```

with geometry, permittivity, glass conductivity/resistivity, boundary
conditions, and the finite-volume discretization specified explicitly.

The field sag is therefore **computed**, not imposed through an empirical
rate-to-field formula.

At equilibrium,

```math
\mathbf G\mathbf V
=
\mathbf I_{\rm load}(\mathbf V).
```

The familiar slab estimate

```math
\Delta V \sim j\rho t
```

is the simplest limit of the same physical mechanism.

## Built-in q(E) models

All rate-loading closures live in

```text
src/mrpc_sim/rate_loading.py
```

and are selected by

```json
"rate_loading": {
  "deposited_charge_model": "normalized_logistic"
}
```

The current built-in options are:

### `constant`

```math
q_{\rm dep}(E)=q_{\rm ref}.
```

This is the cleanest baseline for studying pure electrical rate capability. The
field still sags self-consistently with flux because the resistive glass must
carry the imposed current. What is omitted is the feedback of the reduced field
onto avalanche charge.

### `normalized_logistic`

This reproduces the historical simulation response, but with the correct
interpretation:

```math
q_{\rm dep}(E)
=
q_{\rm ref}\,
f_{\rm sigmoid}(E/E_0).
```

It is therefore one optional phenomenological model for `q_dep(E)`.

The default parameters remain

```text
E50/E0 = 0.85
width   = 0.045
```

so existing results can be reproduced while the physical meaning is made
explicit.

The older `avalanche.current_response_*` configuration keys are retained for
backward compatibility and for the separate exploratory efficiency model.
Canonical rate loading reads the explicit `rate_loading.normalized_logistic`
parameters when present.

### `tabulated`

An empirical or externally calculated charge curve can be supplied directly:

```json
"rate_loading": {
  "deposited_charge_model": "tabulated",
  "tabulated": {
    "E_over_E0": [0.60, 0.80, 1.00, 1.20],
    "q_pC":      [0.20, 1.50, 3.70, 4.10]
  }
}
```

The implementation uses piecewise-linear interpolation and holds the endpoint
values outside the tabulated range. This makes the extrapolation rule explicit.

### `alice_250um_empirical`

The first measurement-anchored closure is tabulated against **absolute effective
field**, not against `E/E0`:

```math
q_{\rm dep}=q_{\rm ALICE}(|E_{\rm eff}|).
```

Its source is A.N. Akindinov et al., *Operation of the Multigap Resistive Plate
Chamber using a gas mixture free of flammable components*, Nucl. Instrum. Meth.
A 532 (2004) 562-565, DOI `10.1016/j.nima.2004.04.249`. The digitized
standard-mixture curve corresponds to a 10-gap MRPC with 250 um gas gaps and
the mixture 90% C2F4H2 + 5% SF6 + 5% iso-C4H10.

The digitized total-charge points and the repository mapping are:

| five-gap HV [kV] | intended E per gap [kV/cm] | measured total 10-gap charge [pC] | modeled q_dep per gap [pC] |
|---:|---:|---:|---:|
| 11.5 | 92 | 1.731894 | 0.173189 |
| 12.0 | 96 | 1.981941 | 0.198194 |
| 12.5 | 100 | 2.147570 | 0.214757 |
| 13.0 | 104 | 2.855422 | 0.285542 |
| 13.5 | 108 | 3.828307 | 0.382831 |
| 14.0 | 112 | 5.030107 | 0.503011 |

The final column is **not directly reported by the experiment**. It is the
repository's explicit macroscopic mapping assumption

```math
q_{\rm dep, gap}=Q_{\rm total, 10gap}/10.
```

The raw digitized x coordinates are retained in
`configs/test_physics_charge_models.json`; the closure itself uses the
intended experimental half-kV setpoints, giving exact absolute-field points
92, 96, 100, 104, 108 and 112 kV/cm.

Interpolation is piecewise linear in absolute kV/cm. Values outside the measured
92-112 kV/cm interval are held at the nearest endpoint rather than extrapolated.
Internally the solver still supplies `E/E0`; the closure reconstructs the
absolute field using the point's configured gap width and per-gap voltage and
returns the Jacobian derivative with respect to `E/E0`.

## Reference charge

For the `constant` and `normalized_logistic` closures, a reference charge is
needed.

The historical analytic avalanche estimate remains available as

```json
"reference_charge": {
  "source": "toy_avalanche"
}
```

This is where the existing primary-cluster, effective-Townsend and hard
space-charge-saturation assumptions enter.

A measured or otherwise chosen reference charge can instead be supplied without
touching the solver:

```json
"reference_charge": {
  "source": "fixed_pC",
  "value_pC": 3.7
}
```

## Adding a new q(E) model

A new phenomenological or microscopic closure should not modify the field
solver. Add one function in `src/mrpc_sim/rate_loading.py` returning the charge
and its derivative with respect to the solver coordinate:

```text
q_dep, dq_dep/d(E/E0)
```

and register it in `CHARGE_MODELS`. The closure itself may be parameterized by
`E/E0` or by absolute field. Absolute-field models must reconstruct
`|E_eff|` from the supplied ratio and the configured nominal field, as the
ALICE 250 um closure does.

The derivative is required only for the Newton Jacobian. It does not represent a
new piece of physics.

The canonical 2D source code then remains conceptually

```python
q_dep = deposited_charge_per_event_C(E_eff / E0, cfg)
j = flux_Hz_cm2 * q_dep
```

with no additional field-dependent current law.

## What this statement does not mean

Saying that `q_dep(E)` is the only strong phenomenology in the **rate-loading
closure** does not mean the entire detector model is assumption-free.

The calculation still makes explicit macroscopic idealizations, including:

- two-dimensional translational invariance;
- linear, field-independent permittivities;
- constant bulk glass resistivity;
- zero bulk conductivity in gas and spacer;
- ideal imposed external-electrode voltages;
- a macroscopic interface representation of avalanche charge transfer;
- idealized spacer geometry and contact.

Those assumptions define the electroquasistatic model and its material/geometry
scope. They are conceptually separate from the detector-response closure
`q_dep(E)`.

The intended separation is therefore:

```text
detector-response phenomenology:
    q_dep(E_eff)

robust rate bookkeeping:
    j = Phi * q_dep

macroscopic field response:
    2D electroquasistatic RC/FV solver
```

This separation should be preserved in future code, documentation, plots and
publications.
