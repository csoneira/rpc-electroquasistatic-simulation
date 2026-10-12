# Lippmann-Riegler planar RPC: high-rate asymptotics study

## Question

Does the self-consistent average gas field approach a finite value when the irradiation rate becomes very large, once the Lippmann-Riegler field-dependent average deposited charge is included?

This note records the first dedicated scan of that question. The study uses the same pressure-mapped 0.3 mm Lippmann-Riegler `q(E)` curve used in the Fig. 3b validation.

## Why the stationary scalar solve is sufficient here

For the homogeneous planar validation geometry, the stationary EQS solver was already shown to collapse exactly to the corresponding DC model. Therefore the equilibrium rate scan can be performed with the scalar self-consistency equation without losing any stationary planar physics:

```text
E = E0 - 0.01 * Phi * q_pC(E)
```

for the validated 0.3 mm, 3 kV, rho = 1e12 ohm cm benchmark, with `E` in kV/cm and `Phi` in Hz/cm2.

The coefficient is the same one recovered by the constant-3-pC Fig. 3b validation.

## Microscopic input

The 0.3 mm average-charge curve is taken from the archived digitization in:

`data/physics_inputs/lippmann_riegler_qE/source_curves.csv`

and mapped from the 970 mbar microscopic simulation condition to the 1013 mbar rate-study condition by equal reduced field `E/p`, exactly as in the existing validation.

The lowest pressure-mapped field represented by the digitized curve is approximately:

```text
59.198 kV/cm
```

At that point the mean charge is already extremely small:

```text
1.089e-6 pC/event
```

## First result

The self-consistent field shows very strong flattening with rate:

| Operating point | Rate [Hz/cm2] | Equilibrium field [kV/cm] | q(E) [pC/event] |
|---|---:|---:|---:|
| cosmic reference | 0.013 | 99.9996 | 3.09344 |
| Riegler-Lippmann point | 300 | 94.7781 | 1.74062 |
| CBM Inner ToF study point | 50,000 | 76.8499 | 0.046300 |
| extreme future-experiment point | 1,000,000 | 70.6301 | 0.002937 |
| exploratory | 10,000,000 | 67.0675 | 3.293e-4 |
| exploratory | 100,000,000 | 64.2157 | 3.578e-5 |
| exploratory | 1,000,000,000 | 60.9139 | 3.909e-6 |

Thus the nonlinear avalanche feedback changes the qualitative high-rate behaviour completely relative to a constant-charge model. As the field falls, `q(E)` collapses by many orders of magnitude, which in turn suppresses the deposited current and strongly slows the additional field loss.

## Is this a true asymptote?

Not yet, based on the published table alone.

A finite limiting field `E_inf` at infinite irradiation rate requires the mean deposited charge to approach zero at that field. Otherwise the product `Phi*q(E_inf)` would diverge and the resistive drop could not remain finite.

The published/digitized curve approaches a practically negligible charge near its lower end, but it does not provide an exact finite field at which `q(E)=0`.

Therefore the robust conclusion is:

> The Lippmann-Riegler `q(E)` closure produces a pronounced quasi-asymptotic high-rate field floor, approaching the 60-70 kV/cm region over many decades of irradiation rate, but the available microscopic input is insufficient to prove a strict mathematical asymptote.

If the real avalanche/deposition response has a finite threshold field below which deposited avalanche charge vanishes, then that threshold would become the true infinite-rate field limit of this simplified stationary model.

## Important extrapolation warning

The repository's generic `tabulated` closure holds the nearest endpoint value outside the tabulated field range. This is useful numerically but must not be interpreted as microscopic physics.

With that endpoint-clamped rule the stationary curve eventually leaves the digitized field domain at approximately:

```text
3.75e9 Hz/cm2
```

Beyond that point the result is an extrapolation artifact. In particular, the endpoint-clamped model does **not** possess a true positive-field asymptote; at still larger rates it eventually drives the formal stationary field through zero. Those points are intentionally separated from the physically supported portion of the scan.

## Additional physical interpretation

Inside the supported region, the product `Phi*q(E)` tends toward a few thousand pC/s/cm2, i.e. a few nA/cm2. For example, at 1 MHz/cm2 the model gives approximately 2.94 nA/cm2, while near the lowest tabulated field the corresponding stationary current scale is about 4 nA/cm2.

This is the same self-regulation viewed in current rather than field: increasing flux is compensated primarily by a collapse of charge per event instead of a proportional increase in deposited current.

That current interpretation has now been calculated directly from the full EQS Dirichlet reactions, including the backward-Euler displacement current during transients. See:

`lippmann_riegler_hv_reaction_currents.md`

The important distinction is that the HV-source current is not introduced as a new source law. It is reconstructed from the prescribed-node residual of the same EQS equations.

## Reproducibility

Run:

```bash
python scripts/validation/scan_lippmann_riegler_rate_asymptotics.py
python scripts/validation/scan_lippmann_riegler_hv_current.py
```

The first script writes the stationary field/charge scan. The second retains the backward-Euler HV reaction-current histories and writes the current-vs-rate and representative transient diagnostics.

## Presentation status

The quasi-asymptotic field and HV-current results are promising enough to consider for the Mariana Petris presentation, but they should only be added after the distinction between the strong quasi-plateau and a mathematically proven asymptote is made explicit.
