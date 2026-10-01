# Rate loading and the deposited-charge closure

## Purpose

The canonical temporal model separates the detector problem into a robust
electroquasistatic response and one explicit detector-response closure.

The central relation is

```math
j(x,t)=\Phi\,q_{\rm dep}\!\left(E_{\rm eff}(x,t)\right),
```

where:

- \(\Phi\) is the externally imposed, spatially uniform and time-independent
  incident particle flux for one operating point;
- \(q_{\rm dep}(E)\) is the mean charge transferred to the gas-facing
  resistive-electrode surfaces per incident particle and per gap;
- \(j\) is the mean interface current density that loads the resistive
  detector.

The code should therefore be read as **flux times deposited charge**, not as an
independent phenomenological current law \(j(E)\).

## The arrow diagram and robustness of each step

```text
uniform incident flux Phi
        |
        | externally specified operating condition
        v
q_dep(E_eff)  <-----------------------------------------------+
        |                                                     |
        | ONLY strong detector-response phenomenological      |
        | closure in the canonical rate-loading chain         |
        v                                                     |
j = Phi * q_dep                                               |
        |                                                     |
        | arithmetic conversion from events/s/area × C/event  |
        v                                                     |
equal-and-opposite interface current deposition               |
        |                                                     |
        | macroscopic source representation                   |
        v                                                     |
C dV/dt + G V = I                                             |
        |                                                     |
        | electroquasistatic Maxwell + material laws + FVM    |
        v                                                     |
V(x,z,t) -> E(x,z,t) -> E_eff(x,t) ---------------------------+
```

The distinctions are important.

### 1. Flux \(\Phi\): input, not phenomenology

For the present simulations, flux is a constant scalar for an operating point,
for example \(10\,\mathrm{kHz/cm^2}\). It does not depend on x or time.

A future beam-profile or spill model could generalize this to \(\Phi(x,t)\),
but that is not part of the current model.

### 2. \(q_{\rm dep}(E_{\rm eff})\): the deliberate phenomenology boundary

All strong detector-response phenomenology is placed here.

The closure answers one question:

> For one incident particle crossing one gas gap, what mean net charge is
> transferred to the resistive electrode surfaces when the gap operates at the
> effective field \(E_{\rm eff}\)?

Here "mean per incident particle" is essential. The average must include events
that deposit little or no avalanche charge. If an experimental paper reports a
charge distribution only for triggered/detected avalanches, its conditional
mean cannot be inserted directly unless the corresponding avalanche/detection
probability is folded in. For DC rate loading the required quantity is the
unconditional expectation

```math
q_{\rm dep}(E)
=
\mathbb E[
Q_{\rm transferred}
\mid
\text{one incident particle}
].
```

With that definition, any probability that an incident particle produces no
avalanche is already absorbed into \(q_{\rm dep}\); no separate efficiency
factor is required in the core relation \(j=\Phi q_{\rm dep}\).

The choice of the scalar field variable used to evaluate the closure is also
part of this closure. The canonical solver currently uses

```math
E_{\rm eff}(x,t)=
\frac{
V_{\rm upper}(x,t)-V_{\rm lower}(x,t)
}{
d_{\rm gap}
}.
```

The present factorization also assumes that, for fixed gas, geometry and other
configuration parameters, the mean deposited charge has **no additional
explicit dependence on flux or irradiation history**:

```math
q_{\rm dep}=q_{\rm dep}(E_{\rm eff}).
```

Thus all modeled rate feedback enters through the EQS-induced change of
\(E_{\rm eff}\). If measurements or microscopic simulations show a residual
rate dependence at fixed field, charging-up memory, temperature coupling, or
another state variable, the closure should be generalized explicitly, for
example to \(q_{\rm dep}(E,\Phi,\ldots)\). That would be a deliberate extension
of the phenomenology boundary, not a change to the passive EQS equations.

A more microscopic model could replace this closure with one derived from
Garfield++/Magboltz, measurements, or another validated avalanche calculation.

### 3. \(j=\Phi q\): robust bookkeeping

Once \(q_{\rm dep}\) is defined as the mean transferred charge per event,
the mean current density is simply

```math
j=\Phi q_{\rm dep}.
```

This is not an additional detector phenomenology. It is the definition of mean
charge flow per unit time and area.

### 4. Interface deposition: macroscopic source representation

The resulting current is deposited with equal and opposite signs on the two
gas-facing interface rows. This conserves charge and represents the net
electrical loading of the resistive electrodes.

It does not attempt to reproduce the microscopic space-time development of an
avalanche in the gas.

### 5. Current loading -> field response: EQS solver

After the source current is known, the response is governed by the full-stack
electroquasistatic model,

```math
\mathbf C\dot{\mathbf V}
+
\mathbf G\mathbf V
=
\mathbf I.
```

The matrices are determined by geometry, permittivity, glass conductivity and
the nonuniform finite-volume mesh. The field sag is therefore not imposed by an
extra empirical rate law. It emerges from the resistive/dielectric response to
the deposited current.

## Built-in q(E) choices

The configuration block is `deposited_charge`.

### Constant charge

```json
{
  "deposited_charge": {
    "model": "constant",
    "reference_q_source": "fixed_pC",
    "reference_q_pC": 3.7
  }
}
```

This gives

```math
q_{\rm dep}(E)=q_0.
```

It is the cleanest baseline for isolating the purely electrical rate response.

### Normalized logistic

The historical sigmoid is retained, but its meaning is now explicit:

```math
q_{\rm dep}(E)=q_0 f(E/E_0),
```

not \(j(E)=j_0f(E/E_0)\).

The default configuration uses this option so historical runs can be reproduced.
The logistic is only one possible encoding of the deposited-charge closure.

### Empirical table

Measured or externally simulated points can be supplied directly:

```json
{
  "deposited_charge": {
    "model": "empirical_table",
    "empirical_table": {
      "E_over_E0": [0.70, 0.80, 0.90, 1.00, 1.10],
      "q_pC":       [0.20, 0.80, 2.10, 3.60, 4.10]
    }
  }
}
```

The implementation linearly interpolates the table and clamps to the endpoint
values outside its range. If another extrapolation rule is required, use a
custom model.

## Reference charge scale

The normalized-logistic and constant models need a reference scale \(q_0\).

Two sources are implemented:

- `toy_avalanche`: the historical exponential-avalanche plus saturation
  estimate;
- `fixed_pC`: a directly specified value, appropriate for an empirical
  calibration.

The historical toy estimate is therefore no longer hidden inside the current
law. It is explicitly one optional way of specifying the q(E) closure.

## Adding an arbitrary q(E) function

The canonical extension point is
`register_deposited_charge_model()` in `src/mrpc_sim/physics.py`.

For example:

```python
import numpy as np

from mrpc_sim.physics import register_deposited_charge_model


def my_empirical_q(abs_E_V_m, E0_V_m, cfg):
    ratio = np.asarray(abs_E_V_m) / E0_V_m
    return 3.4e-12 * np.maximum(ratio - 0.65, 0.0) ** 1.7


register_deposited_charge_model("my_empirical_q", my_empirical_q)
```

Then select `"model": "my_empirical_q"`.

An analytic derivative is optional. If none is registered, the Newton Jacobian
uses a numerical derivative of q(E), so the EQS solver does not have to be
rewritten for a new empirical closure.

## What is still an approximation outside q(E)?

Calling q(E) the only **strong detector-response phenomenology** does not mean
the complete simulation is assumption-free. The model also contains controlled
macroscopic idealizations:

- two-dimensional translational invariance in the omitted direction;
- linear, field-independent permittivities;
- constant bulk glass resistivity for each operating point;
- zero bulk conductivity in gas and spacer;
- fixed ideal outer-electrode potentials;
- zero avalanche source in spacer-blocked columns;
- an idealized spacer geometry and contact.

These assumptions define the macroscopic EQS model. They are conceptually
different from the uncertain avalanche/gain response: they do not add another
empirical field-to-current law.

The exploratory efficiency estimator is also phenomenological, but it is a
derived post-processing quantity and is not part of the canonical rate-loading
feedback loop.

## Recommended interpretation

For rate-capability studies, report the result as conditional on a specified
deposited-charge closure:

> Given incident flux \(\Phi\), material properties, geometry and an assumed
> or measured \(q_{\rm dep}(E_{\rm eff})\), the 2D EQS solver predicts the
> resulting time-dependent potential and electric-field redistribution.

That wording makes the physics boundary explicit and makes it straightforward
to compare alternative empirical, simplified, or microscopic q(E) models.
