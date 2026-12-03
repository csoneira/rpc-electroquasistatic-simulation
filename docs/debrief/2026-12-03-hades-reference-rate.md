# Correction to the HADES comparison rate

The project owner specifies a HADES operating-rate scale of approximately
**70 Hz/cm²** (0.07 kHz/cm², or 7 × 10⁵ Hz/m²).
The December 2 summary used 700 Hz/cm². Its previous numerical estimates
at that reference rate are superseded for the HADES interpretation, not
retrospectively relabeled. Historical raw data, physical fit and PDF are
retained. The underlying scan contains 10 and 100 Hz/cm², not 70 Hz/cm².

An additional defect was found in the extension analysis: its upper glass
coordinate omitted the gas gap. For the monogap configuration, the top
glass/coating interface is at 1.5 mm relative to detector origin, not
1.2 mm. The coating is 0.1 mm thick. The two analysis paths now use the
same geometry-aware, thickness-weighted extraction.

## Recalculate from the locally stored campaigns

From the repository root:

```bash
python3 -m mrpc_analysis.specific.lip_monogap_rpc_2d_paint_resistivity_scan_2m.reference_rate
```

By default this selects the latest completed baseline and resistivity
extension with all required layout/resistance rate brackets, excluding
completed smoke runs, and prints the chosen directories.
Pass the two raw run directories as positional arguments to select
specific campaigns. The default reference is 70 Hz/cm²; `--rate` and
`--output-dir` can override it.

Outputs are written separately to the extension run's
`analysis/reference_rate_70_Hz_cm2/`:
- `reference_rate_summary.csv`: absolute peak voltage drop, spatial span,
  endpoint rates, times, initial-state sources, and raw manifest checksums.
- `reference_rate_profiles.csv`: interpolated coating voltage and absolute
  drop along the physical detector span.
- `reference_rate_report.md`: comparison table.

The absolute coating drop is nominal prescribed HV minus coating voltage,
not the difference from the highest sampled coating voltage. It is not
the effective gas-gap voltage or an efficiency prediction. Linear-rate
interpolation is a local saved-state estimate; the CSV also contains the
log-rate alternative for sensitivity. Neither is the original nonlinear
sheet-model fit or a validated uncertainty interval. A dedicated 70 Hz/cm²
run and a corrected refit of the stable profiles are needed for a
publication-quality conclusion. Completion at fixed simulation time is
not proof of equilibrium.

Bulk local profiles and original fit coefficients are not versioned in
GitHub. Consequently no revised numerical peak-drop values are asserted
in this note. Do not copy the 700 Hz/cm² percentages into a 70 Hz/cm² table.
