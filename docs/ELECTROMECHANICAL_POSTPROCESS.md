# One-way equilibrium electromechanical post-processing

## Purpose and scope

This optional layer estimates the electrostatic traction on the gas-facing
glass surfaces and the resulting deflection of a simplified glass beam between
two spacer supports. It is deliberately **one way**:

```text
temporal 2D electrical equilibrium
    -> Maxwell stress in the gas
    -> gas-side surface traction
    -> distributed beam load
    -> glass deflection w(x)
```

The displacement does not modify the gap, mesh, capacitance, electric field, or
rate-loading solution. This is a post-processor, not a coupled simulation.

## Maxwell quantities

For the saved equilibrium field `E = (Ex, Ez)` in the gas, the post-processor
evaluates

```text
T = epsilon * (E tensor E - 0.5 * |E|^2 * I)
u_E = 0.5 * epsilon * (Ex^2 + Ez^2)
Tzz = 0.5 * epsilon * (Ez^2 - Ex^2)
Txz = epsilon * Ex * Ez
```

All three scalar outputs have units of pascals. They are mapped in every glass,
gas, and spacer element using that element's configured permittivity. `u_E` is the scalar
electrostatic energy density and is retained for comparison. Signed `Tzz` is
the configured normal-load model used by the beam calculation.

The first and last gas-element rows approximate gas-side traction on the two glass
surfaces. Ideal fishing-line contact cells are not gas, so their raw gas
traction is missing. Before beam loading, the profile is Gaussian-regularized
over the configured contact length and rescaled so the force integral between
supports is preserved. This explicit assumption does not turn the mathematical
tangent contact into a calibrated physical contact model.

The beam load uses this gas-side `Tzz` alone. It is not claimed to be a rigorous
net Maxwell-stress jump through dielectric glass, nor does it include a
constitutive electrostriction model. The full element maps are diagnostics;
this gas-side choice is the deliberately simplified mechanical forcing model.

## Beam models

Each adjacent glass plate is treated independently as a simply supported beam
between the fishing-line centers. The default unit out-of-plane width means
reported forces correspond to one metre of chamber depth.

The Euler–Bernoulli model neglects transverse shear. The Timoshenko model adds
shear compliance with `G = E / (2 * (1 + nu))` and the configured shear
correction. Two-node beam elements solve both models under the varying line
load `q(x) = pressure(x) * width`.

Outputs include both `w(x)` curves, reactions, integrated load, the
Timoshenko/Euler–Bernoulli maximum-deflection ratio, and `max(|w|)/gap`. The
last ratio is only a warning indicator for the one-way small-deformation
assumption.

## Test case and command

`test_electromechanical_two_lines` inherits the FAST electrical case and uses:

- one 1 mm gas gap and two 2 mm Low-R glass plates;
- 6 kV, 10 kHz/cm², and a 20 mm lateral domain;
- two 1 mm fishing lines at x = 5 and 15 mm;
- explicitly zero gas/spacer bulk conductivity, preserving the historical
  baseline under which these exploratory results were obtained;
- glass `E = 70 GPa`, `nu = 0.22`, `kappa = 5/6`;
- a 0.25 mm surface-pressure regularization sigma.

Run the electrical solution and post-processing with:

```bash
make PYTHON=.venv/bin/python electromechanics-test
```

Post-process an already completed point with:

```bash
.venv/bin/python scripts/postprocess_electromechanics.py \
  --point-dir results/scans/test_electromechanical_two_lines/data/points/p0001
```

The point receives an `electromechanics/` directory containing element Maxwell
arrays, surface-traction and beam-profile CSV files, a JSON summary, and three
pressure/load/deflection figures.

## 250 µm support-distance scan

`electromechanical_250um_distance_scan` uses one 250 µm gas gap between two
250 µm Low-R glass plates. The fishing-line diameter is also 250 µm. The
per-gap voltage is 2.5 kV, giving the requested 100 kV/cm timing-RPC nominal
field. Keeping the original 6 kV would instead have raised it to 240 kV/cm.
It inherits the same explicit zero-leakage historical baseline. A future study
using the consolidated finite gas/spacer conductivity defaults should use a
separately labelled configuration and regenerate the electrical equilibria.

The scan calculates independent 300 s electrical equilibria at support
separations of 1, 2, 3, 4, 5, 6, 8, 10, 12, 14, 16, and 18 mm. Supports remain
symmetric about the center of the 20 mm domain. The mesh uses 12.5 µm cells in
z and a 12.5 µm finest lateral target around the 250 µm lines. The traction
regularization sigma scales down to 62.5 µm.

Run the complete electrical and mechanical sweep with:

```bash
make PYTHON=.venv/bin/python electromechanics-250um-scan
```

In addition to every point-level result, this writes:

- `data/electromechanical_deflection_vs_spacer_distance.csv`;
- `figures/max_deflection_vs_spacer_distance.png`.

The aggregate figure uses a logarithmic primary axis for `max(abs(w(x)))`
because beam deflection changes by several orders of magnitude over the scan.
Its right-hand secondary axis shows the same values normalized to the 250 µm
gas-gap thickness. Separate curves are retained for each glass surface and for
Euler–Bernoulli and Timoshenko formulations. In this symmetric one-gap model,
the two glass curves are expected to lie essentially on top of one another.

## Interpretation limits

This result supports scale estimates and model development, not glass-strength
or fracture claims:

- raw tangent-contact field/stress extrema remain mesh sensitive;
- Gaussian regularization is not measured spacer deformation;
- a unit-depth x-z beam is not a finite-width plate or 3D solid;
- supports are ideal and simply supported;
- manufacturing stress, gravity, gas pressure, clamping, creep, fracture
  statistics, and material nonlinearities are absent;
- deformation is not fed back into the electrical field.

Quantitative structural conclusions require measured contact/boundary data,
plate or solid mechanics, convergence studies, and coupled field/geometry
iteration when deflection is not negligible relative to the gap.
