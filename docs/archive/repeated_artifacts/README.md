# Exact repeated artifacts

Files here were byte-for-byte identical to a retained copy at the time of the
documentation audit. The original filenames are retained in this folder so
their provenance is visible without carrying a second copy beside the primary
artifact.

## Figures

- `microgap_reduced_field_map.png` is identical to
  [`../../article/figures/presentation/07_microgap_reduced_field_map.png`](../../article/figures/presentation/07_microgap_reduced_field_map.png).
- `single_gap_250um_glass300um_feedback_pullin_repeat.png` is identical to
  [`../electromechanical_pullin_study/figures/single_gap_250um_glass300um_feedback_pullin.png`](../../studies/electromechanical_pullin/figures/single_gap_250um_glass300um_feedback_pullin.png).

## Repeated derived CSVs

The following files had identical bytes and rows despite their scenario names.
The retained file remains under `publication/mariana_presentation_results/`;
the duplicate-named export is preserved here:

- `08_dfh_anchor_usable_gaps_0.013_aligned.csv` →
  `publication/mariana_presentation_results/08_dfh_anchor_usable_gaps_50000_aligned.csv`
- `08_dfh_usable_gaps_lippmann_riegler_qEg_lut_0.013_aligned.csv` and
  `08_dfh_usable_gaps_lippmann_riegler_qEg_lut_50000_aligned.csv` →
  `publication/mariana_presentation_results/08_dfh_usable_gaps_constant_50000_aligned.csv`
- `08_dfh_usable_gaps_constant_50000_staggered.csv` and
  `08_dfh_usable_gaps_lippmann_riegler_qEg_lut_0.013_staggered.csv` →
  `publication/mariana_presentation_results/08_dfh_usable_gaps_lippmann_riegler_qEg_lut_50000_staggered.csv`

Byte identity establishes that the exported files duplicate each other; it does
not establish that the differently named physical scenarios are equivalent.
Use the retained scenario metadata and rerun provenance before drawing a
physical conclusion from these files.
