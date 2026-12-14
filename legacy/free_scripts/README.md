# Standalone historical scripts

This directory groups the 28 loose Python scripts previously stored directly under `legacy/`. They include old simulation drivers, plotting and post-processing utilities, presentation generators, and local-field helpers. Run commands from the repository root where applicable:

```bash
python legacy/free_scripts/<script>.py
```

These files are retained for provenance and compatibility, not maintained as the supported production API. Some depend on superseded configuration paths, archived result formats, or historical imports; relocation does not certify their executability. Use the original producing revision for historical reproduction. The canonical workflow remains [the project README](../../README.md). The legacy Makefile remains at [legacy/Makefile](../Makefile), with its script paths updated.

## Inventory

- [analyze_disk_spacer_variants.py](analyze_disk_spacer_variants.py)
- [benchmark_mesh.py](benchmark_mesh.py)
- [compare_bulk_leakage.py](compare_bulk_leakage.py)
- [compare_bulk_leakage_long_time.py](compare_bulk_leakage_long_time.py)
- [make_2d_current_maps.py](make_2d_current_maps.py)
- [make_2d_spacer_gifs.py](make_2d_spacer_gifs.py)
- [make_final_2d_figure_suite.py](make_final_2d_figure_suite.py)
- [make_flux_saturation_figure.py](make_flux_saturation_figure.py)
- [make_plots.py](make_plots.py)
- [make_plots_2d.py](make_plots_2d.py)
- [make_potential_maps.py](make_potential_maps.py)
- [microgap_local.py](microgap_local.py)
- [postprocess_electromechanical_scan.py](postprocess_electromechanical_scan.py)
- [postprocess_electromechanics.py](postprocess_electromechanics.py)
- [refine_fishing_line_border.py](refine_fishing_line_border.py)
- [render_mariana_dfh_local_field.py](render_mariana_dfh_local_field.py)
- [render_mariana_equations.py](render_mariana_equations.py)
- [run_2d_spacer_comparison.py](run_2d_spacer_comparison.py)
- [run_corners.py](run_corners.py)
- [run_corners_2d.py](run_corners_2d.py)
- [run_mariana_dfh_charge_anchor.py](run_mariana_dfh_charge_anchor.py)
- [run_mariana_presentation_campaign.py](run_mariana_presentation_campaign.py)
- [run_mariana_presentation_extras.py](run_mariana_presentation_extras.py)
- [run_mariana_presentation_refinements.py](run_mariana_presentation_refinements.py)
- [run_mariana_presentation_refinements_stable.py](run_mariana_presentation_refinements_stable.py)
- [run_microgap_local.py](run_microgap_local.py)
- [run_parameter_scan_2d.py](run_parameter_scan_2d.py)
- [validate_equilibrium.py](validate_equilibrium.py)
