# Local fishing-line microgap defect

This application isolates the local electrostatic field enhancement created when a fishing-line spacer does not completely bridge an RPC gas gap.

## Baseline geometry

- detector codename: `microgap_fishing_line_local_25um`
- case codename: `microgap_fishing_line_defect_demo`
- gas gap: 0.250 mm
- local lateral window: 1.50 mm
- fishing-line circular cross-section: 0.225 mm diameter
- vertical placement: tangent to the lower glass/electrode surface
- residual gas clearance to the upper surface: 25 um
- gas relative permittivity: 1
- spacer relative permittivity: 3.2
- prescribed gas-facing potentials: 0 and 3 kV
- nominal undisturbed field: 120 kV/cm
- lateral boundaries: zero normal flux
- nominal mesh used for the reference local solve: 2.5 um

The primary numerical solution is the nodal potential `V(x,z)` from

`div(epsilon_r grad V) = 0`.

The electric field is derived afterward as `E = -grad(V)`.

## Physical expectation

Along the vertical line through the spacer center, a simple one-dimensional dielectric-series estimate gives

`E_micro / E0 = gap / (h + d/epsilon_r)`

for gas permittivity approximately equal to unity, where `h` is the residual gas microgap and `d` is the spacer thickness along that line.

For `gap = 250 um`, `h = 25 um`, `d = 225 um`, and `epsilon_r = 3.2`, this predicts

- `E_micro / E0 = 2.623`
- `E_micro = 314.8 kV/cm`.

## Reference numerical result

The 2.5 um local 2D solve gives approximately

- mean field in the center of the 25 um gas microgap: **297.4 kV/cm**;
- maximum sampled centerline field in that microgap: **300.5 kV/cm**;
- center microgap enhancement: about **2.5 times the nominal field**.

A still larger mesh-local field appears at the sharp lower dielectric/electrode/spacer triple junction. That value is not used as the reference physical peak because an ideal sharp triple junction is mesh- and geometry-regularization-sensitive. A rounded-contact and mesh-convergence study is required before interpreting that local maximum quantitatively.

## Interpretation

The high field is not caused by irradiation or resistive voltage sag. It appears already in the electrostatic geometry because the high-permittivity spacer and the thin residual gas layer act approximately as dielectric layers in series. The low-permittivity gas microgap therefore takes a disproportionate fraction of the local voltage drop.

This makes the configuration useful as a compact illustrative application of the field solver and as a starting point for later studies of avalanche production, surface charging, and fabrication tolerances in microscopic clearances.

## Reproduction

Run:

```bash
python scripts/run_microgap_local.py
```

The script writes the full nodal potential/field solution, a potential map, a reduced-field map, and summary data under `results/microgap_local/`.
