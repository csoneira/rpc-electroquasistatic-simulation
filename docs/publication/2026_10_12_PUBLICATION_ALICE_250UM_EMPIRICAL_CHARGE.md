# ALICE 250 µm empirical deposited-charge closure

## Purpose

This note records the measurement-anchored deposited-charge closure imported from the former `feature/alice-250um-charge-model` development branch during the branch consolidation of 2026-10-06.

The closure is an optional constitutive input to the existing rate-loading chain

\[
\Phi \rightarrow q_{\rm dep}(E) \rightarrow j=\Phi q_{\rm dep}(E) \rightarrow \text{distributed EQS solve}.
\]

It does not alter the electroquasistatic solver, the finite gas/spacer conductivity model, or the Lippmann-Riegler closure. All coexist as selectable models.

## Experimental source

A.N. Akindinov et al., “Operation of the Multigap Resistive Plate Chamber using a gas mixture free of flammable components,” *Nuclear Instruments and Methods in Physics Research Section A* **532** (2004) 562–565, DOI `10.1016/j.nima.2004.04.249`.

The digitized curve used here is the standard-mixture total-charge curve for a ten-gap MRPC with 250 µm gas gaps and nominal gas mixture

- 90% C2F4H2,
- 5% SF6,
- 5% iso-C4H10.

The intended five-gap voltage setpoints and the corresponding per-gap fields are mapped as

\[
E_{\rm gap}[\mathrm{kV/cm}] = 8\,V_{5\,\mathrm{gaps}}[\mathrm{kV}],
\]

which gives the six field points 92, 96, 100, 104, 108 and 112 kV/cm.

## Digitized values and repository mapping

| Effective field [kV/cm] | Digitized total 10-gap charge [pC] | Repository per-gap `q_dep` [pC] |
|---:|---:|---:|
| 92 | 1.731894 | 0.173189 |
| 96 | 1.981941 | 0.198194 |
| 100 | 2.147570 | 0.214757 |
| 104 | 2.855422 | 0.285542 |
| 108 | 3.828307 | 0.382831 |
| 112 | 5.030107 | 0.503011 |

The final column is **not a directly reported experimental observable**. It is the repository's explicit macroscopic mapping assumption

\[
q_{\rm dep, gap}=Q_{\rm total,10gap}/10.
\]

This assumption must remain visible whenever the closure is used in publication-level interpretation.

## Numerical implementation

The model name is

```text
alice_250um_empirical
```

and it is implemented in `src/mrpc_sim/rate_loading.py` through a generic absolute-field table evaluator.

The unchanged numerical table and its provenance metadata live at
`data/physics_inputs/alice_250um_empirical/`. The scan configuration refers to
that dataset by path instead of duplicating published values in JSON.

Unlike the ordinary `tabulated` closure, the independent coordinate is absolute effective field in kV/cm rather than `E/E0`. The production solver still supplies `E/E0`; the closure reconstructs the absolute field from the configured gap width and voltage per gap.

Interpolation is piecewise linear. Outside the measured 92–112 kV/cm interval, the nearest endpoint value is held fixed, so the extrapolated derivative is zero. No unconstrained high-field or low-field extrapolation is implied.

## Regression scan

`configs/validation/physics/test_physics_charge_models.json` defines the dedicated 250 µm one-gap configuration. The corresponding `test_physics_charge_models` scan crosses

- six per-gap voltages: 2.3, 2.4, 2.5, 2.6, 2.7 and 2.8 kV;
- two supported charge closures: `constant` and `alice_250um_empirical` (the former repository sigmoid was removed);
- fixed 0.25 mm gap, 0.35 mm Low-R glass, 0.25 mm fishing line, aligned layout, and 10 kHz/cm² loading.

This produces 18 operating points. Aggregate plots compare the selected charge closures versus absolute field and evaluate `q_dep(E0)` versus nominal per-gap HV.

## Interpretation boundary

This closure is measurement-anchored but not a universal avalanche model. Its direct experimental support is restricted to the cited chamber, gas mixture, 250 µm gap geometry, and measured field interval. Using it outside that domain is an explicit modeling extrapolation, even though the numerical endpoint policy is bounded.
