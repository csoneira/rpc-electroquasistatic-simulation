# Staggered disk spacers in MRPCs

### Can staggering reduce geometrical dead area without creating an unacceptable electrical penalty?

**Presentation for discussion with Mariana Petris**

Every quantitative map, profile, transient and validation curve below is generated from the repository model or its archived validation data. No numerical figure in the presentation is an illustrative placeholder.

**Rendering note:** this file deliberately contains no live LaTeX. Display equations are pre-rendered as repository-local SVGs, and inline scientific notation uses Unicode/plain text. The presentation therefore remains readable in Markdown viewers without MathJax or KaTeX.

---

# 1 — The original design question: can staggering reduce dead area?

An aligned spacer pattern places the inactive spacer region at the same lateral position in every gas gap. Staggering instead distributes the spacer-obstructed regions between gaps.

![Aligned versus staggered disk-spacer geometry](mariana_presentation_results/01_geometry_aligned_vs_staggered.svg)

**Question:** can this geometrical advantage be obtained without creating an electrical disadvantage?

At this point the argument is purely geometrical. No avalanche or rate-loading physics is needed.

---

# 2 — First test: is the staggered structure electrostatically well behaved?

Start from the passive/source-free detector:

![q dep equals zero and deposited-current source equals zero](mariana_presentation_results/equations/eq01_passive_source_free.svg)

The heterogeneous MRPC is solved as one continuous two-dimensional x-z electroquasistatic domain with fixed external HV and floating internal glass plates.

## Full detector

| Potential | Local field magnitude |
|---|---|
| ![Source-free staggered MRPC potential](mariana_presentation_results/02_static_staggered_potential_full.svg) | ![Source-free staggered MRPC local field magnitude](mariana_presentation_results/02_static_staggered_field_magnitude_full.svg) |

The material interfaces and spacer boundaries are deliberately drawn over the colour maps with thicker lines so the gas, glass and spacer regions remain visible.

## Zoom around one disk spacer

| Potential | Local field magnitude |
|---|---|
| ![Potential zoom around one disk spacer](mariana_presentation_results/02_static_staggered_potential_zoom.svg) | ![Local field magnitude zoom around one disk spacer](mariana_presentation_results/02_static_staggered_field_magnitude_zoom.svg) |

**First conclusion:** staggering does not create a global electrostatic instability. The potential remains regular across the stack, while the local field magnitude |E| shows the expected localized perturbation around the spacer.

---

# 3 — What happens dynamically after the HV is applied?

The next question is whether the resistive-capacitive stack actually evolves toward the passive stationary solution.

For the source-free case the production model solves

![Passive EQS evolution equation](mariana_presentation_results/equations/eq02_passive_evolution.svg)

The external high voltage is applied as an **ideal Dirichlet voltage step**. The first state is therefore the instantaneous capacitive state at t = 0⁺, followed by the slower electroquasistatic relaxation of the floating structure. This is not a finite-rise-time power-supply model.

For this demonstration the high-resistivity, float-glass-scale case is used so the relaxation is visually resolvable. The plotted frames are not arbitrary equally spaced times. They are selected from the actual solver snapshots according to the progress of the relaxation toward the final state.

Selected frames:

| t [s] | Relaxation progress |
|---:|---:|
| 0 | 0% |
| 0.3 | 15% |
| 1 | 30% |
| 3 | 38% |
| 10 | 63% |
| 30 | 100% |

![Passive potential evolution after the ideal HV step](mariana_presentation_results/03_passive_potential_time_frames.svg)

Because the absolute potential is dominated by the applied HV gradient, the same frames are also shown as the difference relative to the final solution. This makes the evolving redistribution directly visible:

![Potential redistribution relative to the final passive state](mariana_presentation_results/03_passive_relaxation_residual_frames.svg)

Material interfaces are overlaid on both frame sequences.

**Result:** the staggered heterogeneous stack relaxes dynamically toward its stationary potential distribution.

Numerical frame selection: [`03_passive_relaxation_frame_selection.csv`](mariana_presentation_results/03_passive_relaxation_frame_selection.csv).

Numerical history: [`03_passive_relaxation_history.csv`](mariana_presentation_results/03_passive_relaxation_history.csv).

---

# 4 — High irradiation: how is rate loading introduced?

For a planar RPC the familiar stationary intuition is a resistive voltage loss of the form

![Planar resistive voltage-drop intuition](mariana_presentation_results/equations/eq03_planar_drop.svg)

with the exact geometrical factor determined by the electrode configuration.

In the heterogeneous MRPC we do not prescribe a local voltage loss. Instead, the incident flux creates an internal interface-current source:

![Deposited current density as flux times deposited charge](mariana_presentation_results/equations/eq04_rate_source.svg)

and the production model solves

![Loaded EQS evolution equation](mariana_presentation_results/equations/eq05_loaded_evolution.svg)

The source is deposited with equal and opposite signs on the two gas-facing interfaces. Passive conduction through glass, gas and spacer remains separately encoded in the conductance matrix G.

The previous two-dimensional source image was difficult to read because the physical source lives on interfaces, not throughout the bulk. The presentation therefore shows the directly relevant one-dimensional interface profile around a spacer:

![Equal-and-opposite interface current density around a spacer](mariana_presentation_results/04_interface_current_density_around_spacer.svg)

The shaded spacer interval is source-blocked. The lower and upper gas-facing interfaces receive equal and opposite currents, so there is no net charge creation by the source term.

Numerical history: [`04_high_rate_loading_history.csv`](mariana_presentation_results/04_high_rate_loading_history.csv).

---

# 5 — The closure problem: where does q(E) come from?

A pedagogical avalanche model can use regular Townsend multiplication,

![Townsend multiplication](mariana_presentation_results/equations/eq06_townsend.svg)

and then impose an artificial space-charge cap, often of order 10⁶ electrons. That is useful for intuition but is too arbitrary for the quantitative rate-loading closure we want here.

Instead, the repository reconstructs the Lippmann-Riegler microscopic average-charge curves and uses them as a field- and gap-dependent lookup table.

![Lippmann-Riegler q(E,gap) source curves and production LUT](mariana_presentation_results/05_lippmann_riegler_qEg_lut.svg)

The 0.1, 0.2 and 0.3 mm curves are the native reconstructed source family. Intermediate gap sizes can be interpolated by the production LUT. Extrapolations outside that source domain remain explicitly provisional.

The modelling chain is

![Rate-loading modelling chain](mariana_presentation_results/equations/eq07_loading_chain.svg)

---

# 6 — Quantitative validation: recover the Lippmann-Riegler planar limit

Before applying the heterogeneous solver to spacer geometries, the model is tested in the homogeneous planar limit where the classical high-rate result is known.

![Lippmann-Riegler Fig. 3b validation](reference_data/lippmann_riegler_fig3b_validation.svg)

The **DC reference curve is calculated densely**, rather than obtained by visually joining a small number of DC points. The archived dense reference is sampled at 1 Hz/cm² increments over the benchmark range:

[`lippmann_riegler_fig3b_dc_dense.csv`](reference_data/lippmann_riegler_fig3b_dc_dense.csv)

The figure compares the published planar Monte Carlo result, the dense DC reference and the present EQS solution for the constant-charge and field-dependent-charge cases.

**Interpretation:** the planar Lippmann-Riegler RPC is a quantitative validation limit of the numerical EQS framework. The same equations can then be used when translational symmetry is broken by borders, multiple gaps and spacers.

---

# 7 — Independent qualitative check: Carboni high-rate trends

Carboni et al. provide an independent check of the **mechanism**, but not an absolute-flux calibration for this model. Their irradiation coordinate is not directly the same as the absolute avalanche-trigger flux Φ used here, so no fit between the two rate axes is made.

The dedicated production-EQS validation solves the plotted operating points with `RPC2DNodalTemporal` and reconstructs the external HV current from the Dirichlet reaction current.

| Current versus effective irradiation | High-rate I-V |
|---|---|
| ![Carboni-style current saturation](mariana_presentation_results/06_carboni_current_vs_flux_production_eqs.svg) | ![Carboni-style high-rate IV](mariana_presentation_results/06_carboni_iv_production_eqs.svg) |

Two qualitative effects emerge from the same q(E) feedback mechanism:

- at fixed HV, the current approaches a high-rate plateau as the gas field is driven toward avalanche turn-off;
- at high irradiation, the current becomes approximately linear with applied voltage above the turn-on region.

**Status:** qualitative external consistency check, not a quantitative Carboni fit. The quantitative validation remains the Lippmann-Riegler benchmark above.

---

# 8 — Once validated: one fishing-line spacer

For the local fishing-line study, use exactly the same idealized local problem as the microgap calculation but set the microgap to zero. This gives one circular line spanning one 250 µm gas gap at 3 kV.

- gas gap: 250 µm;
- microgap: 0 µm;
- fishing-line diameter: 250 µm;
- voltage: 3 kV;
- nominal field: 120 kV/cm;
- local mesh: 2.5 µm.

| Potential | Local field magnitude |
|---|---|
| ![Full-contact fishing-line potential](mariana_presentation_results/07_fishing_line_potential_map.svg) | ![Full-contact fishing-line local field](mariana_presentation_results/07_fishing_line_reduced_field_map.svg) |

The perturbation is narrow in x, but the field is locally enhanced close to the idealized tangent contact. In this solve the gas-field distribution has approximately

![Fishing-line field percentiles](mariana_presentation_results/equations/eq08_fishing_percentiles.svg)

These percentiles are more robust than quoting the raw pointwise maximum at the mathematical tangent contact.

Numerical summary: [`07_fishing_line_full_contact_summary.csv`](mariana_presentation_results/07_fishing_line_full_contact_summary.csv).

---

# 9 — Microgaps: same local problem with a residual gas layer

The same local electrostatic machinery can resolve a residual gas layer between a fishing line and the opposing surface.

For the demonstrated case:

- nominal gas gap: 250 µm;
- line diameter: 225 µm;
- residual microgap: 25 µm;
- applied voltage: 3 kV;
- nominal field: 120 kV/cm.

| Potential | Local reduced field |
|---|---|
| ![Solved microgap potential map](mariana_presentation_results/07_microgap/microgap_potential_map.png) | ![Solved microgap reduced-field map](mariana_presentation_results/07_microgap/microgap_reduced_field_map.png) |

The solved center-microgap mean field is approximately **297.4 kV/cm**, corresponding to

![Microgap mean field relative to nominal](mariana_presentation_results/equations/eq09_microgap_ratio.svg)

This is an idealized local-defect calculation. Its purpose is to show how strongly the unresolved contact geometry can affect the local field even when the nominal chamber field is moderate.

Numerical summary: [`microgap_summary.csv`](mariana_presentation_results/07_microgap/microgap_summary.csv).

---

# 10 — Rate capability as a material-property problem

A planar production-EQS scan isolates the effect of glass resistivity while holding the geometry and deposited-charge closure fixed.

![Reduced field versus rate for several glass resistivities](mariana_presentation_results/07_reduced_field_vs_rate_by_resistivity_eqs.svg)

At **50 kHz/cm²** the calculated stationary field reductions are approximately:

| Glass resistivity | Reduced field at 50 kHz/cm² |
|---:|---:|
| 2.1 × 10¹⁰ Ω·cm | -3.95% |
| 1.0 × 10¹¹ Ω·cm | -8.93% |
| 5.0 × 10¹¹ Ω·cm | -14.31% |
| 1.3 × 10¹² Ω·cm | -17.10% |

This shows the continuous material trend directly: increasing glass resistivity produces progressively larger field degradation with rate.

Numerical data: [`07_reduced_field_vs_rate_by_resistivity_eqs.csv`](mariana_presentation_results/07_reduced_field_vs_rate_by_resistivity_eqs.csv).

---

# 11 — Final application: CBM/DFH spacer study

This is the final and most important design case, but it is intentionally **not finalized in this revision**.

The requested DFH comparison will use:

- one five-gap half-stack of the symmetric 2×5 architecture;
- 0.17 mm gas gaps;
- 0.7 mm low-resistivity glass;
- ρ = 1.5 × 10¹⁰ Ω·cm;
- 1.14 kV per gap, E₀ ≈ 67.1 kV/cm;
- 2 mm disk spacers;
- cosmic reference rate 0.013 Hz/cm²;
- high-rate point 50 kHz/cm²;
- identical material and source assumptions for aligned and staggered layouts.

The staggered geometry is defined **gap by gap** with the non-monotonic zig-zag offsets

![Non-monotonic DFH spacer offsets](mariana_presentation_results/equations/eq10_dfh_offsets.svg)

The previous coarse-mesh DFH result is deliberately not used here. A moderately finer adaptive production-EQS calculation will be completed and checked separately before any aligned-versus-staggered design conclusion is restored to the presentation.

This prevents a numerically demanding final case from contaminating the already validated earlier slides.

---

# Current status of the argument

The presentation now establishes, in order:

1. why staggered spacers are geometrically attractive;
2. that the staggered detector has a regular passive electrostatic solution;
3. that the resistive-capacitive stack dynamically relaxes toward equilibrium;
4. how irradiation enters as an internal interface-current source;
5. how q(E) is supplied by a microscopic charge closure;
6. that the EQS model reproduces the planar Lippmann-Riegler validation limit;
7. that it reproduces the expected Carboni-type qualitative high-rate mechanisms;
8. that the same machinery resolves fishing-line contacts and microgaps;
9. that glass resistivity controls the rate-capability degradation.

The only intentionally deferred step is the refined **DFH aligned-versus-staggered design decision**.

---

# Reproducibility

Equation assets:

```bash
python scripts/render_mariana_equations.py
```

Core presentation refinements:

```bash
python scripts/validation/plot_lippmann_riegler_fig3b.py
python scripts/run_mariana_presentation_refinements_stable.py
python scripts/run_microgap_local.py \
  --out docs/publication/mariana_presentation_results/07_microgap
python scripts/validation/run_carboni_production_eqs.py
```

The GitHub Actions core campaign runs these inexpensive/refined presentation outputs automatically when their source files change. The expensive DFH calculation is opt-in and is not run on every presentation edit.

Focused regression tests:

```bash
pytest -q \
  tests/test_temporal2d_nodal.py \
  tests/test_lippmann_riegler_fig3b_validation.py \
  tests/test_microgap_local.py
```

The canonical detector solver remains the nodal finite-volume/distributed-network implementation in `src/mrpc_sim/model2d_nodal.py`, driven by `src/mrpc_sim/runner2d_nodal_adaptive.py`. The legacy cell-centered prototype is not used to interpret these presentation results.
