# Two-gap staggered-spacer irradiation test

This is a controlled 2D test of whether moving one spacer between successive
gaps changes the field response under irradiation. The RPC has two 0.30 mm
gaps, 3.0 kV per gap, 3.0 mm glass, and one 2 mm disk spacer per gap. The
staggered arrangement places the lower-gap spacer at x=7.5 mm and the upper-gap
spacer at x=22.5 mm. The aligned comparison puts both spacers at x=15 mm.
Each 2D setup is the y=0 plane cut through the corresponding finite 3D disk
geometry.

Both layouts use the native 0.30 mm Lippmann–Riegler LUT curve at 1013 mbar.
The active rate points are 10 and 50 kHz/cm²; each layout has one matched
zero-flux control. HV turns on at 10 s, flux at 100 s, flux off at 1000 s, and
HV off at 2000 s; each run continues to 2500 s. The x mesh is refined to
0.125/0.4/1.5 mm and z spacing to 0.025 mm in the gas and 0.25 mm in glass,
with identical computational settings for both layouts. The 10 kHz/cm² point
at this finer mesh also allows comparison against the earlier coarser run.

The proposal tests whether this **two-gap configuration** exhibits the
staggered-spacer mechanism. It cannot by itself establish a universal claim
about multigap RPCs. The Lippmann–Riegler closure is a literature closure, not
a chamber-specific measurement, and this two-gap direct-electrode model does
not represent an external feed or the full DFH stack.

Run the six 2D fixed experiments with:

```sh
make proposal-run PROPOSAL=lippmann_riegler_two_gap_staggered DIMENSION=2D
```

Analysis compares p10–p90 field spread and its irradiation-induced change for
each gap, rate, and layout, against matched dark controls. Results are written
under `results/lippmann_riegler_two_gap_staggered/<run>/`. To quantify mesh
sensitivity against the earlier 10 kHz/cm² run, rerun the specific analysis
with its optional `--coarse-reference-run` argument pointing at that run.
