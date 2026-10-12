# Final validation conclusion: Lippmann–Riegler planar limit

## Status

**Accepted validation statement:** the present electroquasistatic (EQS) model is validated against the **stationary homogeneous planar Lippmann–Riegler RPC limit**, provided the same mean avalanche/deposited-charge closure is supplied to both calculations.

The validation claim is intentionally scoped to the stationary mean-field electrodynamics. It does not claim reproduction of the original event-by-event Monte Carlo fluctuations or of unpublished intermediate microscopic charge data.

## What is validated

For the Lippmann–Riegler timing-RPC benchmark,

- gas gap: 0.3 mm;
- nominal field: 100 kV/cm at 3 kV;
- glass resistivity: 1e12 ohm cm;
- total resistive thickness: 3 mm;

Riegler Eq. 6 reduces to

\[
\delta_E[\%] = -0.01\,\Phi[\mathrm{Hz/cm^2}]\,q_{\rm av}[\mathrm{pC}].
\]

The present EQS solver reproduces this stationary relation to numerical precision.

This has been checked in two independent source cases:

1. **Constant charge:** with \(q_{\rm av}=3\) pC, the solver reproduces \(\delta_E=-0.03\Phi\) exactly within numerical tolerance.
2. **Field-dependent charge:** with the canonical production `lippmann_riegler_qEg_lut`, the EQS stationary solution coincides with an independent nonlinear Eq. 6 fixed-point solve using the same LUT.

Therefore,

\[
\boxed{
\text{same }q_{\rm av}(E)\text{ closure}
\Longrightarrow
E_{\rm EQS}=E_{\rm Riegler\,DC}
}
\]

for the stationary planar benchmark.

## Canonical avalanche-charge source used in the validation

The primary field-dependent validation uses the project-wide production closure

`lippmann_riegler_qEg_lut`

implemented in `src/mrpc_sim/lippmann_riegler_lut.py`.

The LUT is derived from the digitized Lippmann–Riegler Fig. 11a charge curves and, for each native gap, uses monotone PCHIP interpolation in \(\log_{10}q\). The source field axis is mapped from approximately 970 mbar to 1013 mbar by equal reduced field. Native digitized source points are recovered exactly.

For the 0.3 mm benchmark,

\[
q_{\rm LUT}(100\ \mathrm{kV/cm}) \approx 3.06421\ \mathrm{pC}.
\]

The previous direct piecewise-linear interpolation remains archived only as an interpolation-sensitivity diagnostic. It is not the canonical validation source.

## Relationship to the published Fig. 3b Monte Carlo means

The 2006 paper states that the **mean** Monte Carlo field reduction follows the stationary DC result. Consequently, each published field-dependent Fig. 3b point can be inverted through Eq. 6 to obtain the effective mean charge required by that published mean:

\[
q_{\rm av}^{\rm Fig3b}(\Phi)
=-\frac{\delta_E^{\rm Fig3b}}{0.01\Phi}.
\]

When these literature-implied mean charges are supplied to the present EQS solver, the published mean field reductions are recovered to numerical precision. This is a compatibility diagnostic demonstrating that no additional stationary field-loss mechanism is required in the EQS formulation.

It is **not** an independent microscopic validation, because the effective charges are inferred from the same published Fig. 3b points.

## Remaining discrepancy and its interpretation

The independently reconstructed canonical LUT does not reproduce the field-dependent Fig. 3b symbols exactly. Across the seven archived field-dependent points, the RMS field difference is approximately

\[
0.346\ \text{percentage points}.
\]

At 600 Hz/cm2,

- published Fig. 3b mean implies \(q_{\rm av}\approx1.364\) pC;
- canonical LUT fixed point gives \(q_{\rm av}\approx1.278\) pC.

The approximately 6.7% charge difference accounts for the complete stationary field difference at that rate through Eq. 6.

The residual must therefore be described as an **uncertainty in reconstructing the historical effective avalanche-charge prescription**, not as a failure of the stationary EQS electrodynamics.

Possible contributors include the unavailable original numerical avalanche data, interpolation/preprocessing details, pressure/gas-density convention, and the precise iterative procedure used to obtain the effective rate-dependent mean avalanche charge in the historical calculation.

## Finite-geometry transfer

The same canonical LUT is also used in the Exact-Riegler and Expanded-Riegler geometry-transfer benchmark. Holding the source definition fixed, the center of the finite 100 mm chamber recovers the corresponding planar stationary solution to approximately 1e-4% or better at 3 kV, while spacer and boundary perturbations remain spatially resolved away from the center.

This is a separate validation layer:

\[
\boxed{
\text{specified source}
\rightarrow
\text{planar Riegler stationary limit}
\rightarrow
\text{finite-detector bulk recovery}
}
\]

## Scope of the validation claim

The repository may state:

> **The heterogeneous EQS formulation is validated against the stationary planar Lippmann–Riegler RPC rate model. For an identical avalanche-charge closure, the numerical EQS solution reproduces the corresponding DC mean-field reduction to numerical precision.**

The repository should not state that it independently reproduces the complete historical Monte Carlo calculation from microscopic first principles. In particular, the current deterministic continuous-source model does not reproduce the event-by-event field distribution, stochastic fluctuations, or transient point-charge histories of the original Monte Carlo.

## Reproducibility files

The validation is documented and regression-tested through:

- `lippmann_riegler_fig3b_validation.md` — complete audit and interpretation;
- `lippmann_riegler_fig3b_validation.csv` — numerical comparison table;
- `data/reference/riegler/fig3b_reference_points.csv` — archived digitized literature coordinates;
- `lippmann_riegler_fig3b_validation.svg` — two-panel field/charge comparison;
- `../../../tests/test_lippmann_riegler_fig3b_validation.py` — constant-charge, LUT-integrity, DC/EQS-equivalence and compatibility regression tests;
- `../../../scripts/validation/plot_lippmann_riegler_fig3b.py` — validation figure generator;
- `exact_and_expanded_riegler.md` and associated outputs — finite-geometry bulk-limit transfer.

## Final conclusion

**Yes: the model can be considered validated in the Lippmann–Riegler case for the stationary planar mean-field electrodynamics.**

The outstanding historical-source reconstruction uncertainty is explicitly separated from that validation claim and does not indicate an incompatibility in the EQS formulation.
