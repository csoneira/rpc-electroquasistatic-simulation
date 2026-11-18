# Lippmann–Riegler high-rate validation

## Purpose: separate electrodynamics from the avalanche-charge closure

This benchmark compares the planar stationary limit of the present EQS solver with C. Lippmann, W. Riegler and A. Kalweit, *Rate effects in resistive plate chambers*, Nucl. Phys. B Proc. Suppl. 158 (2006) 127–130, especially their Fig. 3b.

The validation deliberately separates two questions:

1. **Macroscopic electrodynamics:** for a specified mean avalanche/deposited-charge law, does the present EQS solver reproduce the stationary Riegler DC relation?
2. **Microscopic-source reconstruction:** does the charge law reconstructed in this repository from the published Lippmann–Riegler Fig. 11a avalanche calculations reproduce the effective rate-dependent mean charge used in the 2006 Fig. 3b calculation?

The first question is a solver validation. The second is a reconstruction of literature input that is not fully tabulated in the 2006 paper.

A discrepancy with the published field-dependent Fig. 3b symbols is therefore **not automatically an EQS failure** when the EQS solution already coincides with the DC equation for the source closure actually supplied to it.

---

## 1. What the original Fig. 3b establishes

The published figure contains two branches:

- constant mean avalanche charge, approximately \(q_{\rm av}=3\) pC;
- field-dependent mean avalanche charge.

For each branch:

- the symbols are mean field reductions from the discrete-charge Monte Carlo;
- the line is the stationary DC model, Eq. 6 of the paper.

The authors state that the **average** Monte Carlo field reduction is the same as the DC-model prediction. The Monte Carlo therefore adds the local/event-by-event field distribution and fluctuations around the mean; it is not presented as a different stationary mean-field law.

For the field-dependent branch, however, the publication does not provide an author-supplied numerical table of the broken DC line or of the effective \(q_{\rm av}(\Phi)\) values used to generate it. The paper describes an iterative rate-dependent determination of the mean avalanche charge and refers to the earlier avalanche simulations as starting input.

Therefore these two objects must not be conflated:

\[
\boxed{\text{published Riegler field-dependent DC/MC mean}}
\]

and

\[
\boxed{\text{our DC/EQS result using our reconstructed Fig. 11a source}.}
\]

The second is reproducible from the archived published figures. It is not guaranteed to be numerically identical to the unpublished intermediate charge prescription used by the authors in 2006.

---

## 2. Archived Fig. 3b digitization

`data/reference/riegler/fig3b_reference_points.csv` preserves both the nominal rate and the raw x coordinate obtained during digitization.

### Constant-charge branch

| nominal rate [Hz/cm²] | digitized x [Hz/cm²] | digitized mean reduction [%] |
|---:|---:|---:|
| 20 | 19.949622 | -0.566351 |
| 100 | 99.748111 | -2.919389 |
| 200 | 199.798489 | -5.933016 |
| 300 | 299.848866 | -8.827147 |

### Field-dependent branch

| nominal rate [Hz/cm²] | digitized x [Hz/cm²] | digitized mean reduction [%] |
|---:|---:|---:|
| 20 | 19.345088 | -0.566345 |
| 100 | 99.748111 | -2.378509 |
| 200 | 199.496222 | -4.121693 |
| 300 | 299.848866 | -5.474946 |
| 400 | 399.899244 | -6.501152 |
| 500 | 500.251889 | -7.464468 |
| 600 | 600.000000 | -8.182494 |

The model calculations use the nominal rates. The raw digitized x values remain archived so digitization uncertainty is visible rather than silently rounded away.

---

## 3. Benchmark geometry and stationary DC equation

The timing-RPC benchmark uses

\[
b=0.3\ \mathrm{mm},\qquad
E_0=100\ \mathrm{kV/cm}=10\ \mathrm{kV/mm},
\]

\[
V_{\rm gap}=3\ \mathrm{kV},\qquad
\rho=10^{12}\ \Omega\,\mathrm{cm},
\]

and total resistive thickness

\[
a=3\ \mathrm{mm}.
\]

The historical geometry has one 3 mm resistive plate and one ideal counterelectrode. The generic one-gap `RPC2DNodalTemporal` model contains two resistive plates, so this stationary regression test uses two 1.5 mm plates with the same resistivity. This preserves the total resistance-area product \(\rho a\) and therefore the stationary voltage drop. It is not claimed to reproduce the one-plate transient relaxation spectrum.

For uniform particle flux \(\Phi\) and mean avalanche charge \(q_{\rm av}\), Eq. 6 gives

\[
\Delta E_{\rm gap}
=-\frac{\rho a}{b}\Phi q_{\rm av}.
\]

For this benchmark,

\[
\boxed{
\delta_E[\%]
=-0.01\,\Phi[\mathrm{Hz/cm^2}]\,q_{\rm av}[\mathrm{pC}],
}
\]

where

\[
\delta_E=100\frac{\langle E\rangle-E_0}{E_0}.
\]

This equation is the macroscopic reference law.

---

## 4. Independent electrodynamic check: constant \(q_{\rm av}=3\) pC

For \(q_{\rm av}=3\) pC,

\[
\boxed{\delta_E[\%]=-0.03\Phi[\mathrm{Hz/cm^2}].}
\]

The present EQS solver reproduces this relation to floating-point precision.

| rate [Hz/cm²] | published MC [%] | Eq. 6 [%] | present EQS [%] | MC − Eq. 6 [pp] |
|---:|---:|---:|---:|---:|
| 20 | -0.56635 | -0.60000 | -0.60000 | +0.03365 |
| 100 | -2.91939 | -3.00000 | -3.00000 | +0.08061 |
| 200 | -5.93302 | -6.00000 | -6.00000 | +0.06698 |
| 300 | -8.82715 | -9.00000 | -9.00000 | +0.17285 |

The small offsets of digitized Monte Carlo symbols from the exact straight line are compatible with the published plot/Monte Carlo representation. The solver statement is unambiguous:

\[
\boxed{\delta_E^{\rm EQS}=\delta_E^{\rm DC}}
\]

for the specified source.

---

## 5. Canonical reconstruction of the Fig. 11a source: use the production LUT

The primary field-dependent validation now uses the same production closure as the rest of the project:

`deposited_charge_model = "lippmann_riegler_qEg_lut"`.

This is important. Earlier versions of the Fig. 3b benchmark bypassed the canonical LUT and passed the pressure-mapped 0.3 mm points through the generic piecewise-linear `tabulated` interpolator. That construction is retained only as an audit diagnostic.

The canonical LUT is defined in `src/mrpc_sim/lippmann_riegler_lut.py`. Its source of truth is the digitized 0.1, 0.2 and 0.3 mm Fig. 11a data. For each native gap, including the 0.3 mm validation case, it performs a monotone PCHIP interpolation in

\[
\log_{10}q
\]

rather than linear interpolation in \(q\). Every native digitized source point is recovered exactly.

The field axis is mapped from the approximately 970 mbar microscopic source convention to 1013 mbar using equal reduced field. Internally the LUT therefore uses

\[
E_{1013}=E_{970}\frac{1013}{970}.
\]

For this benchmark the LUT configuration is frozen explicitly to

- gap: 0.3 mm;
- pressure: 1013 mbar;
- low-field smooth turn-off width: 10 kV/cm;
- Newton derivative step: \(10^{-3}\) kV/cm.

The Fig. 3b stationary fields lie well above the low-field support edge of the 0.3 mm source, so the smooth low-field turn-off does not alter the values in this validation range.

At the nominal 100 kV/cm field, the canonical LUT gives

\[
\boxed{q_{\rm LUT}(100\ \mathrm{kV/cm})=3.06421\ \mathrm{pC}.}
\]

For comparison, the legacy direct piecewise-linear interpolation gives approximately 3.09355 pC at the same field. No 3 pC normalization is applied to the canonical validation curve.

---

## 6. Canonical LUT stationary fixed point

For each rate the independent DC calculation solves

\[
\delta_E
=-0.01\Phi\,q_{\rm LUT}(100+\delta_E),
\]

where, because \(E_0=100\) kV/cm, the numerical value \(100+\delta_E\) is the self-consistent gap field in kV/cm.

The production EQS solver is then run with the same `lippmann_riegler_qEg_lut` source. The two solutions coincide to numerical precision.

| rate [Hz/cm²] | published mean [%] | canonical LUT DC [%] | present EQS with LUT [%] | LUT effective \(q_{\rm av}\) [pC] | published − LUT [pp] |
|---:|---:|---:|---:|---:|---:|
| 20 | -0.56635 | -0.58277 | -0.58277 | 2.91387 | +0.01643 |
| 100 | -2.37851 | -2.44901 | -2.44901 | 2.44901 | +0.07050 |
| 200 | -4.12169 | -4.02543 | -4.02543 | 2.01271 | -0.09626 |
| 300 | -5.47495 | -5.15958 | -5.15958 | 1.71986 | -0.31537 |
| 400 | -6.50115 | -6.09461 | -6.09461 | 1.52365 | -0.40655 |
| 500 | -7.46447 | -6.92527 | -6.92527 | 1.38505 | -0.53920 |
| 600 | -8.18249 | -7.66679 | -7.66679 | 1.27780 | -0.51570 |

The RMS field difference between the canonical LUT reconstruction and the seven digitized field-dependent published means is

\[
\boxed{0.346\ \text{percentage points}.}
\]

This residual is **not** a mismatch between EQS and Riegler Eq. 6. It is the difference between our reproducible reconstruction of the avalanche-charge source and the effective mean source implicit in the 2006 calculation.

---

## 7. What effective charge does the published Fig. 3b mean require?

Because the paper states that the Monte Carlo mean follows Eq. 6, each digitized field-dependent point can be inverted to determine the effective mean charge required by the published mean:

\[
\boxed{
q_{\rm av}^{\rm Fig3b}(\Phi)
=-\frac{\delta_E^{\rm Fig3b}}{0.01\Phi}.
}
\]

This inversion is not an independent measurement of \(q(E)\). It is a compatibility diagnostic that makes the required effective mean source explicit.

| rate [Hz/cm²] | published mean [%] | implied effective \(q_{\rm av}\) [pC] | canonical LUT effective \(q_{\rm av}\) [pC] |
|---:|---:|---:|---:|
| 20 | -0.56635 | 2.83173 | 2.91387 |
| 100 | -2.37851 | 2.37851 | 2.44901 |
| 200 | -4.12169 | 2.06085 | 2.01271 |
| 300 | -5.47495 | 1.82498 | 1.71986 |
| 400 | -6.50115 | 1.62529 | 1.52365 |
| 500 | -7.46447 | 1.49289 | 1.38505 |
| 600 | -8.18249 | 1.36375 | 1.27780 |

At 600 Hz/cm², for example, the published mean corresponds to approximately 1.364 pC, while the canonical LUT fixed point gives approximately 1.278 pC. The published effective charge is therefore about 6.7% larger at that point, which accounts for the full stationary field difference through Eq. 6.

If the literature-implied effective charges are supplied directly to the present stationary EQS solver, the solver reproduces the published means to numerical precision. A dedicated regression test performs exactly this check.

This is deliberately labeled a **compatibility diagnostic, not an independent microscopic validation**, because the charge is inferred from the same Fig. 3b points.

---

## 8. Why keep the old linear interpolation?

The old pressure-mapped piecewise-linear reconstruction is retained in `lippmann_riegler_fig3b_validation.csv` and is shown as a secondary dotted curve in the validation figure.

Its purpose is only to expose interpolation sensitivity. It is no longer the canonical source model.

For the current digitization its seven-point RMS difference from the published field-dependent means is approximately

\[
0.308\ \text{percentage points},
\]

slightly smaller than the canonical LUT value of 0.346 pp. This does **not** justify selecting the linear interpolation. The production LUT is preferred because it is the explicitly defined project-wide reconstruction, it interpolates the highly dynamic charge data in log space, preserves monotonicity, and exactly recovers every native Fig. 11a point.

The validation must not tune the interpolation method merely to reduce the residual against Fig. 3b.

The old global 3 pC normalization is also retained in the CSV only for auditability and is not used as the primary validation curve.

---

## 9. Validation figure

![Lippmann–Riegler Fig. 3b validation](./lippmann_riegler_fig3b_validation.svg)

The figure is deliberately split into two panels.

### Upper panel: field reduction

- gray line: exact Eq. 6 constant-3-pC reference;
- gray filled circles: digitized published constant-charge Monte Carlo means;
- gray open squares: present EQS constant-charge results;
- black filled circles: digitized published field-dependent Monte Carlo means;
- orange line: independent Eq. 6 fixed point using the canonical `lippmann_riegler_qEg_lut`;
- orange open diamonds: present EQS using that same LUT;
- gray dotted line: legacy direct linear interpolation diagnostic.

The orange diamonds lie on the orange line to numerical precision. This is the field-dependent stationary electrodynamic validation.

### Lower panel: effective mean charge

- black: effective \(q_{\rm av}\) implied by the published Fig. 3b means through Eq. 6;
- orange: effective \(q_{\rm av}\) produced by the canonical LUT self-consistent fixed point;
- gray dotted: legacy linear interpolation diagnostic.

This lower panel makes the remaining source-reconstruction difference explicit rather than disguising it as an electrodynamic discrepancy.

---

## 10. Validation status

The benchmark establishes the following results.

1. **Constant-charge planar DC limit:** passed exactly.
2. **Canonical field-dependent LUT integrity:** the 0.3 mm LUT recovers every native pressure-mapped Fig. 11a source point exactly.
3. **Canonical field-dependent stationary DC limit:** passed exactly; production EQS with `lippmann_riegler_qEg_lut` coincides with an independent Eq. 6 fixed-point solve using the same LUT.
4. **Compatibility with the published mean when the same effective source is supplied:** passed exactly as a diagnostic.
5. **Independent reconstruction of the unpublished 2006 effective source:** close but not exact; the canonical LUT reconstruction differs from the digitized field-dependent Fig. 3b means by about 0.346 percentage points RMS.

The first three items are genuine numerical/physics validation statements about the implemented model and source representation. Item 4 isolates macroscopic compatibility but is not independent because the source is inferred from Fig. 3b. Item 5 is a literature-source reconstruction problem and must not be described as solver failure.

The strongest justified conclusion is therefore:

\[
\boxed{
\text{No stationary electrodynamic incompatibility with the Riegler mean has been identified.}
}
\]

The remaining historical reproduction uncertainty is upstream, in the precise effective avalanche-charge prescription used in the 2006 calculation.

---

## 11. Reproducibility

The permanent regression tests are in

`tests/test_lippmann_riegler_fig3b_validation.py`.

They verify that:

- the constant-3-pC planar case reproduces exact Eq. 6;
- the canonical LUT recovers the native pressure-mapped 0.3 mm Fig. 11a data exactly;
- the LUT value at 100 kV/cm is reproducible;
- an independent Eq. 6 fixed-point solve with the canonical LUT agrees with the production EQS solver to numerical precision;
- the archived canonical-LUT validation values match the independent fixed-point calculation;
- the legacy linear reconstruction remains reproducible as an audit diagnostic;
- the literature-implied charge column is exactly the Eq. 6 inversion of the archived Fig. 3b points;
- the EQS solver reproduces the published means when supplied with those literature-implied effective charges.

The raw digitized literature values remain unchanged and are the source of truth for comparisons to the published figures.
