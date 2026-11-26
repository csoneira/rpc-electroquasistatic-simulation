# Two-gap nominal-field scan

This proposal extends the two-gap aligned-versus-staggered spacer calculation
to a nominal-field scan. It uses two 0.30 mm gaps, 0.8 mm glass plates, 2 mm disk
spacers, and the native 0.30 mm Lippmann–Riegler q(E,P,g) closure. The 2D
calculation is the y=0 cut through each corresponding finite 3D geometry.

The five nominal fields are 80, 90, 100, 110, and 120 kV/cm, corresponding to
2400, 2700, 3000, 3300, and 3600 V per gap. Each is simulated at 0.013 Hz/cm²
(the repository's nominal cosmic-ray rate), 10 kHz/cm², and 50 kHz/cm², for
both aligned and staggered layouts. The 0.013 Hz/cm² reference value is the
cosmic-rate assumption in `dfh_aligned_staggered/setups/physical/dfh_base.json`;
it is used here as a representative low-rate reference, not a measured flux
for this two-gap detector. HV turns on at 10 s, irradiation at 100 s,
irradiation ends at 1100 s, HV turns off at 1200 s, and each run ends at
1300 s. This leaves 1000 s of irradiation for the high-rate cases to approach
their plateau while limiting unnecessary post-HV-off simulation time.

The analysis reports the width-weighted mean effective field in each gap just
before flux-off, with P10/P90 and the lateral spread retained in CSV. It plots
effective field against nominal field in separate panels for the two gaps,
with one curve per rate and separate line styles for aligned and staggered
layouts. The field is computed as the interface-potential difference divided
by the physical gap width, averaged over unblocked detector columns.

The glass plates are each 0.8 mm thick, giving a total stack thickness of
3.0 mm (three glass plates and two gas gaps). The world spans z = −1 to 4 mm,
leaving 1 mm above the detector stack. The mesh uses 0.125/0.4/1.5 mm x spacing
and 0.025 mm gas / 0.25 mm glass z spacing. This is a resolution sensitivity
improvement over the earlier mesh, not a formal convergence proof. The model
is a two-gap 2D slice with direct electrode bias; it is not a chamber-specific
prediction or a substitute for the final DFH multigap study.

Run all 30 fixed experiments with:

```sh
make proposal-run PROPOSAL=lippmann_riegler_two_gap_hv_scan DIMENSION=2D
```

The proposal-specific analysis runs after the simulation and writes the
effective-field curves and tabular point values under
`results/lippmann_riegler_two_gap_hv_scan/<run>/analysis/`. The analysis writes
both effective field in kV/cm and effective field as a percentage of nominal.

The existing run directory predates this geometry update and therefore
contains results for 3.0 mm glass plates. It must not be treated as output for
the current 0.8 mm configuration.
