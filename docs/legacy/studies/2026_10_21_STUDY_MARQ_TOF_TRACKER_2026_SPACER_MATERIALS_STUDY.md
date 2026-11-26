# J-PARC MARQ spacer material / conductivity study

## Purpose

This study keeps the MARQ adhesive-dot spacer geometry fixed and changes only
the spacer electrical material properties.

Question:

> For the same 2 mm diameter, 0.26 mm thick spacer dots, is it preferable to
> use a highly insulating polymer such as Mylar/Kapton, a spacer electrically
> matched to the soda-lime glass electrodes, or a deliberately lower-resistivity
> finite-conductivity spacer?

The study does **not** assume that "more conductive is better". A spacer bridges
the full gas gap, so finite conductivity also creates a direct ohmic path between
adjacent resistive electrodes.

The comparison is therefore intentionally two-dimensional in objective space:

1. local gas-field quality around the spacer;
2. spacer leakage / shunt-current scale.

No single arbitrary score is used.

## Geometry and detector operating point

The geometry is inherited from:

```text
legacy/configs/studies/marq_tof_tracker_2026/marq_tof_tracker_2026_spacer_array.json
```

and is unchanged:

```text
5 gas gaps
gap thickness = 0.26 mm
glass thickness = 0.40 mm
13 spacer cross-sections per modeled row
spacer diameter = 2 mm
16 mm interpreted pitch
200 mm modeled spacer-sheet width
2600 V/gap
```

The glass bulk resistivity is fixed to the reference sensitivity value

```text
rho_glass = 1.3e12 ohm cm
epsilon_r_glass = 7
```

for the entire material comparison. This is a study reference, not a claim that
the production MARQ soda-lime glass has been measured at exactly that value.

## Source-backed polymer anchors

### Mylar A

The Mylar A technical datasheet gives, at room-temperature electrical
conditions:

```text
volume resistivity ~ 1e15 ohm m = 1e17 ohm cm
permittivity at 23 C, 1 kHz ~ 3.24
```

Study parameters:

```text
epsilon_r_spacer = 3.24
sigma_spacer = 1e-15 S/m
```

Source:

```text
https://mylar.com/wp-content/uploads/2025/08/mylar_a_500_micron_made_in_uk-1.pdf
```

The source film thickness differs from the MARQ 0.26 mm spacer thickness. The
electrical constants are used as material-property anchors, not as a claim that
the production spacer is exactly that Mylar grade.

### Kapton HN

The DuPont Kapton HN datasheet gives typical room-temperature values of roughly

```text
volume resistivity ~ 1.5e17 ohm cm
dielectric constant ~ 3.4 at 1 kHz
```

for the relevant thin-film range.

Study parameters:

```text
epsilon_r_spacer = 3.4
sigma_spacer = 6.6666667e-16 S/m
```

Source:

```text
https://www.dupont.com/content/dam/dupont/amer/us/en/ei-transformation/public/documents/en/EI-10206-Kapton-HN-Data-Sheet.pdf
```

Again, this is a material anchor rather than a statement that MARQ uses Kapton.

## Same-glass and controlled-conductivity cases

For the reference glass

```text
rho = 1.3e12 ohm cm = 1.3e10 ohm m
```

so

```text
sigma_glass = 1/rho = 7.6923077e-11 S/m.
```

The synthetic comparison points keep `epsilon_r_spacer = 7` and vary only
conductivity:

```text
glass_eps_100x_more_resistive   sigma = 7.6923e-13 S/m
glass_matched                   sigma = 7.6923e-11 S/m
glass_eps_10x_more_conductive   sigma = 7.6923e-10 S/m
glass_eps_100x_more_conductive  sigma = 7.6923e-9  S/m
glass_eps_1e4x_more_conductive  sigma = 7.6923e-7  S/m
glass_eps_1e6x_more_conductive  sigma = 7.6923e-5  S/m
```

The last two are stress points, not proposed materials. They remain
finite-resistivity / non-metallic in the solver and are included to determine
where the direct bridge current becomes obviously unacceptable.

## Why leakage must be considered

For a physical cylindrical 2 mm diameter dot spanning 0.26 mm under the full
2.6 kV gap voltage, the simple ohmic current scale is

```text
I_dot = sigma * A * V / L
```

with

```text
A = pi * (1 mm)^2
L = 0.26 mm.
```

This gives approximately:

| case | full-gap single-dot current scale |
| --- | ---: |
| Kapton HN anchor | 2.1e-14 A |
| Mylar A anchor | 3.1e-14 A |
| glass-eps, 100x more resistive | 2.4e-11 A |
| glass-matched | 2.4e-9 A |
| 10x glass conductivity | 2.4e-8 A |
| 100x glass conductivity | 2.4e-7 A |
| 1e4x glass conductivity | 2.4e-5 A |
| 1e6x glass conductivity | 2.4e-3 A |

These are **not simulation results**. They are an analytical scale assuming the
full nominal gap voltage appears across the dot. The self-consistent EQS solution
will determine the actual field distribution.

They are nevertheless important because a spacer made too conductive becomes a
direct shunt across a 260 um gap before any spark model is even considered.

## Campaign

Files:

```text
legacy/configs/studies/marq_tof_tracker_2026/marq_tof_tracker_2026_spacer_materials.json
legacy/configs/marq_tof_tracker_2026_spacer_materials_scans.json
scripts/studies/analyze_marq_tof_tracker_2026_spacer_materials.py
tests/test_marq_tof_tracker_spacer_materials_study.py
```

The campaign has 8 material/conductivity cases at two rates:

```text
0.013 Hz/cm2
1000 Hz/cm2
```

Total:

```text
16 points
```

The low-rate point isolates intrinsic dielectric/conductivity field distortion.
The 1 kHz/cm2 point represents the rate scale where the previous MARQ bulk study
found a modest but measurable field sag.

A 3 kHz/cm2 follow-up should be run only for the cases that remain physically
interesting after this first comparison.

## Analysis observables

The analysis produces:

```text
material_metrics.csv
local_reduced_field_material_comparison.png
material_tradeoff_1000Hz.png
material_rate_response.png
```

`material_metrics.csv` includes:

- spacer epsilon and conductivity;
- spacer volume resistivity;
- conductivity relative to the reference glass;
- analytical full-gap single-dot current and power scales;
- row-surrogate mean gas field;
- weighted gas-field p05 / median / p95;
- minimum and maximum gas field;
- p95-p05 field spread;
- fraction of gas area below 95% and 90% of nominal field;
- mean/max field inside spacer elements;
- corresponding `sigma*|E|` spacer current-density magnitudes.

The primary comparison is the **Pareto tradeoff**:

```text
better local gas-field quality
versus
lower spacer leakage
```

A material is not considered better merely because it flattens the field if it
requires a large direct current through every spacer dot.

## Run

Focused structural test:

```bash
PYTHONPATH=src python -m pytest -q \
  tests/test_marq_tof_tracker_spacer_materials_study.py
```

Plan:

```bash
python scripts/01_phase_space/run_phase_space_region.py \
  --catalog legacy/configs/marq_tof_tracker_2026_spacer_materials_scans.json \
  --scan marq_tof_tracker_2026_spacer_materials \
  --plan-only
```

Run:

```bash
python scripts/01_phase_space/run_phase_space_region.py \
  --catalog legacy/configs/marq_tof_tracker_2026_spacer_materials_scans.json \
  --scan marq_tof_tracker_2026_spacer_materials
```

Resume if interrupted:

```bash
python scripts/01_phase_space/run_phase_space_region.py \
  --catalog legacy/configs/marq_tof_tracker_2026_spacer_materials_scans.json \
  --scan marq_tof_tracker_2026_spacer_materials \
  --resume
```

Analyze:

```bash
python scripts/studies/analyze_marq_tof_tracker_2026_spacer_materials.py
```

## Model boundaries

This study can answer, within the present canonical EQS model:

- whether matching the glass dielectric constant reduces local field distortion;
- whether highly insulating polymer spacers produce larger/smaller local field
  defects than a glass-matched spacer;
- how finite spacer conductivity changes the steady/transient EQS field;
- how rapidly direct ohmic leakage increases as the spacer is made less
  resistive;
- which cases are Pareto-favored in field quality versus leakage.

It **cannot** determine whether a given conductive spacer is safe against
sparking.

The present model does not explicitly simulate:

- avalanche-to-streamer transition;
- gas breakdown initiation at triple junctions;
- surface flashover;
- microscopic field emission;
- explicit surface-charge accumulation on the gas/spacer interface.

The last item is particularly important for Mylar/Kapton. A very insulating
polymer may charge up under irradiation. Because the current canonical model
does not evolve an independent spacer surface-charge state, the calculation may
overestimate the long-term advantage of a highly insulating spacer if charging
is important in the real detector.

Therefore:

```text
EQS field + leakage ranking != discharge-safety certification
```

If the highly insulating cases win this first study, the scientifically correct
next step is an explicit spacer-surface-charge model. If a moderately conductive
case wins on field quality, its per-dot leakage and local field enhancement must
still be checked before considering it a viable construction material.

## Completed campaign and preserved evidence

All 16 planned points completed at implementation revision
`f9871392fdf104d7ca87d6c16209a76c2489148d`. Compact committed evidence is
promoted under `legacy/PAST_ARTIFACTS/marq_tof_tracker_2026_spacer_materials_study/`; the
exact raw campaign and its stored-result analysis remain reachable through the
annotated tag
`archive/marq-tof-tracker-2026-spacer-materials-results-2026-10-14`.

At 1000 Hz/cm2, the Mylar, Kapton, and 100-times-more-resistive glass-like
cases retain a fifth-percentile gas field near 97.5% of nominal with no
represented gas-row area below 90% of nominal. Making the spacer glass-matched
or more conductive lowers that fifth percentile to about 92.7% or below while
raising the ideal single-dot leakage scale by orders of magnitude. In this
specific row-surrogate calculation, the highly insulating cases therefore
dominate the tested conductive alternatives on both reported field quality and
ohmic leakage. That conclusion does not include discharge or independently
evolving surface-charge physics.
