# Numerical-result provenance audit

**Prepared:** 23 November 2026  
**Scope:** Read-only audit of numerical claims currently appearing in `paper_scheme.tex`. No simulation was run and no simulation code or configuration was changed.

## Summary

The archived three-gap result is traceable to a documented case definition and analysis driver, but the stored summary statistics are not suitable as physical spatial averages: the x mesh is locally refined and the driver takes ordinary, unweighted arithmetic means over active mesh columns. The historical run also uses a fixed 120 s stop, not an equilibrium stop. The result can support an illustrative field-dependent multigap calculation, but its quoted per-gap “means” and endpoint should not be called area-averaged equilibrium values.

The five-gap fixed-source aligned/staggered calculations are stationary linear solves and their source anchor is traceable. However, the layout-statistics script likewise computes unweighted point statistics on a nonuniform x mesh. The article should not present those fractions or percentiles as physical area fractions or spatial percentiles until they are recomputed with dual-width weighting from retained field data.

For the planar Lippmann--Riegler reconstruction, the detailed canonical-LUT validation document and its CSV report 0.346 percentage points RMS. An earlier project-status report gives 0.326 percentage points for what it describes as the same comparison. The present article should use the detailed validation's canonical-LUT result, rounded to 0.35 percentage points, and the older discrepancy should remain visible in the historical record until its exact source version is identified.

## Three-gap, field-dependent demonstration

### Provenance found

- Configuration: [`lippmann_like_staggered_mrpc_demo.json`](../../legacy/configs/studies/lippmann_riegler_demo/lippmann_like_staggered_mrpc_demo.json).
- Driver: [`run_lippmann_like_staggered_mrpc_demo.py`](../../legacy/validation/run_lippmann_like_staggered_mrpc_demo.py).
- Stored summary: [`lippmann_like_staggered_mrpc_equilibrium_metrics.csv`](../publication/status_data/lippmann_like_staggered_mrpc_equilibrium_metrics.csv).
- Narrative record: [`2026_10_05_PUBLICATION_PROJECT_STATUS_FOR_MARIANA_PETRIS.md`](../publication/2026_10_05_PUBLICATION_PROJECT_STATUS_FOR_MARIANA_PETRIS.md).

The driver selects the 0.3 mm Lippmann--Riegler charge curve, maps its field coordinate from 970 mbar to 1013 mbar using equal reduced field E/p, and injects it as a tabulated closure. It creates a three-gap, 0.3 mm-gap stack with 3 kV per gap, 0.35 mm glass, relative permittivity 8, glass resistivity 10¹² Ω·cm, 2 mm disk spacers and the two stated fluxes (300 Hz/cm² and 10 kHz/cm²). The summary CSV's per-gap extrema and arithmetic means match the status note.

### Limitations found

1. **Fixed-time endpoint:** the driver calls `FixedTimeStop(120.0)`. It does not stop on an equilibrium criterion. The reported last-step changes (5.0 × 10⁻⁶ E₀ and 2.6 × 10⁻⁷ E₀) describe one accepted final timestep only. They do not establish temporal convergence, asymptotic stationarity or a mesh-converged equilibrium.
2. **Unweighted spatial statistics:** the driver calculates `np.mean(values)` for effective field and deposited charge, after excluding blocked columns. The configured x mesh uses 0.075, 0.3 and 2.0 mm spacings around spacers and away from them. Thus the saved means weight each mesh column equally instead of weighting its represented width. They are mesh-sample means, not physical width/area means; local refinement can over-weight the spacer vicinity.
3. **Insufficient saved state for correction:** the status CSV contains only per-gap summary rows, not the endpoint potential, field profile or dual widths. The exact spatially weighted means cannot be recovered from this CSV. The archived driver also has a stale `CONFIG` path after its input config was moved under `legacy/configs/studies/...`; it is not a reproducible current-pipeline command without repair.

### Manuscript disposition

The draft retains the case as an illustrative demonstration of the local field-dependent closure operating in a heterogeneous multigap stack, but removes its unweighted mean-field and mean-charge values as quantitative spatial observables. It does not call the 120 s endpoint an equilibrium. Numerical area-averaged field and charge claims require a future run or archived field data with cell-width-weighted analysis, plus a stated convergence test.

## Planar Lippmann--Riegler Fig. 3b comparison

The detailed record [`2026_10_12_VALIDATION_lippmann_riegler_fig3b_validation.md`](../publication/reference_data/2026_10_12_VALIDATION_lippmann_riegler_fig3b_validation.md) specifies a canonical production-LUT curve and reports 0.346 percentage points RMS against the seven digitized field-dependent means. Its CSV [`lippmann_riegler_fig3b_validation.csv`](../publication/reference_data/lippmann_riegler_fig3b_validation.csv) separates the published points, canonical-LUT fixed point and alternative reconstruction variants. The EQS and DC columns for the same canonical LUT coincide, so this residual is a source-reconstruction difference, not an EQS-versus-DC discrepancy.

The earlier status report dated 5 October gives 0.326 percentage points without identifying a distinct source version in the current records. The article now reports the canonical result as approximately 0.35 percentage points. A future archival cleanup should identify which LUT/reconstruction produced 0.326 and annotate that older status report; the draft no longer treats 0.326 and 0.346 as interchangeable estimates.

## Five-gap aligned/staggered fixed-source sensitivity

The fixed-source branch is documented by [`08_dfh_anchor_provenance.json`](../publication/mariana_presentation_results/08_dfh_anchor_provenance.json): it uses a 0.46 pC per modeled gap anchor obtained by dividing a quoted 4.6 pC ten-gap detector charge by ten. It is explicitly a sensitivity anchor, not a gas- and operating-point-calibrated q(E) closure. The numerical method is a direct stationary solve, so there is no transient endpoint to interpret.

The table [`08_dfh_anchor_layout_metrics.csv`](../publication/mariana_presentation_results/08_dfh_anchor_layout_metrics.csv) is generated by [`run_mariana_presentation_campaign.py`](../../legacy/run_mariana_presentation_campaign.py). Its means, medians, percentiles and below-threshold fractions use unweighted `numpy` operations on all unblocked mesh columns. The DFH x mesh is explicitly nonuniform (0.035/0.15/0.75 mm in its presentation configuration). Consequently the reported 26.3% below the 95% field cut and the quoted percentiles are mesh-point statistics, not width-weighted spatial fractions or area percentiles. The spatial maps remain useful qualitative illustrations of this particular fixed-source calculation, but these unweighted statistics should not carry quantitative physical interpretation.

The present manuscript removes the point-statistic figures of merit and retains the case only as a fixed-source 2D sensitivity illustration. Any quantitative spacer-layout claim needs width-weighted field distributions and gap-availability metrics, matched convergence studies, a field-dependent closure and (for finite spacers) a converged 3D calculation.

## Required follow-up

- Re-run or otherwise recover the three-gap endpoint fields and calculate width-weighted per-gap means, percentiles, integrated current and field maps. Report a time-convergence criterion in addition to the current final-step change.
- Recompute the five-gap aligned/staggered distributions using the physical dual widths. Save enough raw field data and mesh metadata to reproduce the weighted metrics independently.
- Repair or replace the historical analysis drivers only as part of a later, explicitly authorized analysis/pipeline pass; this audit did not edit them.
- Identify the historical source version behind 0.326 percentage points, or label the 5 October report as superseded by the 12 October canonical-LUT validation record.

