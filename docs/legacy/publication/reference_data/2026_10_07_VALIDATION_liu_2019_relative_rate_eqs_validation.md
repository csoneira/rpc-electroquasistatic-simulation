# Liu 2019 relative rate-capability EQS validation

## Purpose

This validation asks a deliberately narrow question: if the avalanche/deposition closure is held fixed, does the canonical electroquasistatic machinery recover the relative rate-capability scaling expected from the resistance of the glass stack?

The external reference is:

- Z. Liu, M.C.S. Williams, A. Zichichi and R. Zuyeuski, **“A Multigap Resistive Plate Chamber built with thin low-resistive glass: High rate capability with excellent time resolution,”** *Nuclear Instruments and Methods in Physics Research A* **928** (2019) 7–12, DOI `10.1016/j.nima.2019.03.016`.

This is a mechanism validation of the EQS model. It is **not** a full prediction of the Liu efficiency curves.

## Reproduced detector variants

The source paper compares single-stack six-gap chambers with 0.22 mm gaps:

| variant | glass stack | active area |
|---|---|---:|
| normal 6-gap | seven 0.28 mm soda-lime float-glass plates | 18 x 18 cm2 |
| inner-low-R 6-gap | two external 0.28 mm soda-lime plates + five inner 0.40 mm low-R plates | 18 x 18 cm2 |
| all-low-R 6-gap | seven 0.40 mm low-R plates | 5 x 6 cm2 |

The test room was reported at 21 C, so the validation uses the resistivities reported at that same temperature:

- soda-lime float glass: `rho = 1.9e12 ohm cm` at 21 C;
- low-resistivity glass: `rho = 3.8e10 ohm cm` at 21 C.

The paper used a 95% C2H2F4 + 5% SF6 gas mixture. The three six-gap chambers are compared at an applied field of approximately 118.2 kV/cm, corresponding to 15.6 kV across six 0.22 mm gaps.

## Controlled source closure

All three variants use exactly the same repository closure:

`lippmann_riegler_qEg_lut`

This is intentional. The Riegler/Lippmann microscopic charge data were generated for a different gas mixture (85/5/10 C2F4H2/i-C4H10/SF6), so using that LUT here is **not** a claim of gas-transport validity for the Liu mixture. The closure is transferred unchanged so that changes in the stationary solution are driven by the glass stack rather than by retuning `q_dep(E)`.

The LUT target pressure is set to the repository comparison convention 1013 mbar. The Liu paper does not provide an experimental pressure value that would justify treating 1013 mbar as measured metadata.

Passive gas leakage is set to zero for this test. The object under study is the event-driven chain

`Phi -> q_dep(E) -> j = Phi*q_dep -> resistive glass voltage drop -> E feedback`.

Adding the optional finite gas conductivity would introduce a distinct long-time constitutive effect into a test intended to isolate resistance-area scaling.

## Layered-glass implementation

The production `RPC2DNodalTemporal` assumes one glass thickness and one bulk resistivity for all plates. Liu's mixed chamber requires plate-specific values. `src/mrpc_sim/validation_layered_stack.py` therefore subclasses the canonical nodal finite-volume/distributed-network EQS model and changes only the z-layer material map. It retains the production sparse C/G assembly, nonlinear source, implicit Newton solution, Dirichlet boundaries, and reaction-current diagnostics.

This extension is validation-only and is not a second field solver.

## Zero-rate reference state

For this planar insulating-gas validation, the stationary zero-rate state is constructed exactly: every glass plate is equipotential and the full applied voltage is divided equally over the six gas gaps. This gives `E/E0 = 1` identically at `Phi = 0`.

The generic repository `initial_state()` is a capacitive `t=0` divider and is therefore not used as the stationary zero-rate benchmark here.

## Rate-capability statistics

No detector-efficiency model is fitted. Instead, the following electrical thresholds are defined from the stationary median effective gas field:

- `Phi_E95`: flux where `E_eff/E0 = 0.95`;
- `Phi_E90`: flux where `E_eff/E0 = 0.90`;
- `Phi_E80`: flux where `E_eff/E0 = 0.80`.

The scan additionally stores all per-gap fields, field spread, total glass-stack voltage drop, `q_dep`, source current density, HV reaction current, direct boundary-flux current, and residual/conservation diagnostics.

## Resistance-area prediction

For a planar stack the relevant DC resistance-area product is

`RA = sum_i rho_i d_i`.

Using the reported 21 C values and actual plate thicknesses:

- normal: `RA = 3.724e11 ohm cm2`;
- inner-low-R: `RA = 1.140e11 ohm cm2`;
- all-low-R: `RA = 1.064e10 ohm cm2`.

Therefore the exact inverse-RA predictions relative to the normal chamber are

- inner-low-R: `3.2666667`;
- all-low-R: `35.0`.

Liu et al. give the simpler argument `7/2 = 3.5` for the inner-low-R chamber by neglecting the finite resistance of the five inner low-R sheets. Experimentally, the paper notes that the inner-low-R chamber has about the same 89% efficiency at 30 kHz/cm2 as the normal chamber at about 11 kHz/cm2, i.e. an observed relative rate scale of about 3.

## EQS result

The successful CI run on commit `d6855952b7b868bfdd45848c1593d9f6d51d52b1` produced:

| variant | Phi_E95 [Hz/cm2] | Phi_E90 [Hz/cm2] | Phi_E80 [Hz/cm2] | Phi_E95 / normal | inverse-RA prediction |
|---|---:|---:|---:|---:|---:|
| normal 6-gap | 1199.151 | 3896.774 | 30571.113 | 1.000000 | 1.000000 |
| inner-low-R 6-gap | 3918.711 | 12727.280 | 99855.715 | 3.267905 | 3.266667 |
| all-low-R 6-gap | 41968.843 | 136383.328 | not crossed below 1e6 | 34.998801 | 35.000000 |

The inner-low-R `Phi_E95` ratio differs from the exact inverse-RA prediction by only about `3.8e-4` in relative terms. The all-low-R ratio is likewise essentially exactly 35.

This is the intended “beautiful test of the EQS machinery”: with the nonlinear Riegler `q(E)` closure held common to all chambers, the canonical EQS solution reproduces the relative resistance-area scaling without fitting the ratio.

## What this validates, and what it does not

It validates:

- layered resistive-electrode handling;
- stationary nonlinear `j = Phi*q_dep(E)` feedback;
- the relative dependence of field sag on the total glass resistance-area product;
- current conservation and agreement between reaction-current and direct boundary-flux diagnostics.

It does not validate:

- the Riegler LUT for the Liu 95/5 gas;
- absolute efficiency or timing;
- pulsed-beam versus continuous full-area illumination effects;
- local recovery statistics, electronics thresholds, or microscopic avalanche distributions.

The source paper itself emphasizes that its comparison used a pulsed beam with a small spot and that full continuous illumination remained to be studied. The present planar calculation should therefore be read as a controlled electrical mechanism benchmark, not as a reproduction of the full beam test.

## Reproduction

Run:

```bash
python scripts/validation/run_more_rate_capability_validations.py
```

The summary metrics committed with this note are in `liu_2019_relative_rate_eqs_metrics.csv`. The workflow also generates full CSV scans and field, voltage-drop, charge and current figures under `results/validation/more_rate_capability/`.
