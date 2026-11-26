# J-PARC MARQ adhesive-dot spacer-array study

## Purpose

This is the spacer-resolved companion to
`MARQ_TOF_TRACKER_2026_RATE_STUDY.md`.

The first MARQ campaign intentionally omitted internal spacers and answered the
bulk resistive-loading question. This second case asks a different question:
**how do the discrete adhesive/Mylar gap spacers perturb the local electric
field, and how does that perturbation combine with rate loading?**

The simulation uses the same five-gap MARQ stack and the same
`lippmann_riegler_qEg_lut` avalanche-charge closure as the planar campaign.

## What the sources actually establish

### RPC2026

N. Tomida's RPC2026 contribution, *Development of MRPCs for J-PARC and
muography*, states that the collaboration has developed **gas spacers made from
double-sided adhesive tape**. The public contribution page currently says that
there are no presentation materials, while the conference timetable indexes a
file named `RPC_2026_tomida_upload.pdf`.

Conference contribution:

`https://indico.global/event/15349/contributions/162173/`

The exact RPC2026 slide deck could therefore not be inspected directly when
this case was prepared.

### Source geometry from the same MARQ development line

The collaboration's RPC2024 presentation *Development of Carbonless MRPC for
MARQ Experiment in Japan* gives the construction drawing for the
Mylar spacer/sticker used in the MARQ R&D:

- factory-produced spacer/sticker sheet;
- sheet drawing: **200 x 200 mm**;
- each spacer: **2 mm diameter dot**;
- spacer thickness: **0.26 mm**, matching the gas gap;
- the dimension drawing shows a regular dot grid with **16 mm** and **4 mm**
  placement callouts.

Source:

`https://indico.global/event/6191/contributions/51154/attachments/25751/44434/20240910_RPC2024.pdf`

The same presentation shows the detector assembled as alternating glass and
Mylar-sticker layers.

A second RPC2024 MARQ presentation describes the 20 x 20 cm prototype as using
a **2 mm-diameter sticky-pad spacer**.

## Explicit transfer/geometry interpretation

The 200 mm drawing is internally consistent with a 16 mm square lattice whose
first and last dot centres lie 4 mm from the sheet boundaries:

```text
4 + 12 * 16 + 4 = 200 mm
```

Thus one row contains 13 dot centres at

```text
x = 4, 20, 36, 52, 68, 84, 100, 116, 132, 148, 164, 180, 196 mm.
```

This interpretation is encoded explicitly rather than hidden.

**Evidence boundary:** RPC2026 confirms the move to double-sided-adhesive-tape
gas spacers, but the currently public RPC2026 contribution page does not expose
the detailed slide deck. The 16 mm / 4 mm pattern is therefore transferred from
the documented RPC2024 MARQ spacer/sticker drawing. If the RPC2026 production
layout differs, this configuration must be updated.

The relative registration of the five spacer sheets is also not specified in
the available public sources. The present case uses identical x-row
registration in all five gaps. This is an explicit alignment assumption.

## Canonical 2D representation and its limitation

The repository solves an x-z cross-section with implicit out-of-plane depth.
For a row passing through the centres of the physical circular spacer dots, a
2 mm diameter, 0.26 mm thick dot has a 2 mm x 0.26 mm rectangular x-z
cross-section. The canonical flat `disk` profile therefore represents the
correct central cross-section of each dot.

However, in the 2D solver that cross-section is implicitly extruded along y.
The physical detector instead contains isolated circular dots on a 2D sheet.

Consequently:

- local field distortion around a dot is the primary observable;
- gap-to-gap interaction in an aligned spacer row can be studied;
- the 2D-row calculation is a conservative line-slice surrogate;
- **the mean field of this row must not be interpreted as the full-detector
  3D area average.**

For scale, a 2 mm dot on a 16 mm square lattice occupies only

```text
pi * (1 mm)^2 / (16 mm)^2 ~= 1.23 %
```

of the physical x-y unit-cell area, whereas a central x-z row through the dots
contains 2/16 = 12.5% spacer width. This difference is why detector-wide means
from this study are labelled `row_surrogate`.

A future true 3D solution would be required for quantitatively exact
detector-area averaging of the isolated-dot pattern.

## Configuration

Files:

```text
legacy/configs/studies/marq_tof_tracker_2026/marq_tof_tracker_2026_spacer_array.json
legacy/configs/marq_tof_tracker_2026_spacer_array_scans.json
scripts/studies/analyze_marq_tof_tracker_2026_spacer_array.py
```

The physical stack remains:

```text
5 x 0.26 mm gas gaps
6 x 0.40 mm soda-lime glass
2600 V/gap = 13 kV total study voltage
R134a/isobutane/SF6 = 90/5/5 context
lippmann_riegler_qEg_lut
```

Spacer-row model:

```text
sheet width       = 200 mm
dot diameter      = 2 mm
dot thickness     = 0.26 mm
interpreted pitch = 16 mm
edge offset       = 4 mm
dots per row      = 13
same x positions in all 5 gaps (assumption)
epsilon_r spacer  = 3.2 (model assumption)
sigma spacer      = 1e-16 S/m (model assumption)
```

The 200 mm sheet geometry is modeled directly instead of silently repeating the
pattern over the full 500 x 1000 mm TOF-tracker prototype.

## Compact campaign

This is deliberately smaller than the planar 32-point campaign. The planar
study already established the bulk-rate trend.

Rates:

```text
0.013, 300, 1000, 3000 Hz/cm²
```

Resistivities:

```text
1.3e12, 3e12 ohm cm
```

Total: **8 points**.

The first resistivity is the literature-like reference used in the planar MARQ
interpretation; the second is the pessimistic high-resistivity sensitivity
case.

## Run

Structural test:

```bash
PYTHONPATH=src python -m pytest -q \
  tests/test_marq_tof_tracker_spacer_array_study.py
```

Plan:

```bash
python scripts/01_phase_space/run_phase_space_region.py \
  --catalog legacy/configs/marq_tof_tracker_2026_spacer_array_scans.json \
  --scan marq_tof_tracker_2026_spacer_array_rate \
  --plan-only
```

Run:

```bash
python scripts/01_phase_space/run_phase_space_region.py \
  --catalog legacy/configs/marq_tof_tracker_2026_spacer_array_scans.json \
  --scan marq_tof_tracker_2026_spacer_array_rate
```

Resume if interrupted:

```bash
python scripts/01_phase_space/run_phase_space_region.py \
  --catalog legacy/configs/marq_tof_tracker_2026_spacer_array_scans.json \
  --scan marq_tof_tracker_2026_spacer_array_rate \
  --resume
```

Analyze:

```bash
python scripts/studies/analyze_marq_tof_tracker_2026_spacer_array.py
```

## Analysis outputs

Expected output directory:

```text
results/analysis/marq_tof_tracker_2026_spacer_array/
```

Expected files:

```text
geometry_map.png
final_potential_1000Hz_rho_1.3e12.png
local_reduced_field_by_gap.png
local_reduced_field_rate_comparison.png
rate_metrics.png
spacer_row_metrics.csv
```

The two local reduced-field figures are the key products. They show the
spacer-induced field structure directly rather than hiding it inside a global
mean.

`spacer_row_metrics.csv` also records area-weighted gas-field quantiles and the
fraction of the gas elements below 95% and 90% of the nominal field, but those
integrated quantities are explicitly 2D-row surrogate metrics.

## Comparison with the planar campaign

The previously completed planar MARQ campaign found, for
`rho = 1.3e12 ohm cm`:

```text
300 Hz/cm²   -> ~0.86% mean bulk field loss
1000 Hz/cm²  -> ~2.42%
3000 Hz/cm²  -> ~5.04%
```

The spacer-array case should not be judged only by whether those mean numbers
move. The main question is whether the discrete spacer row creates substantial
local low-field/high-field zones at rates where the planar bulk model remains
healthy.

Do not convert local field distortion directly into detector efficiency without
an appropriate signal/threshold model.

## Completed campaign and preserved evidence

All 8 planned points completed at implementation revision
`c4142b34bc2abf9f73ae5878a0e49111af43d3be`. Compact committed evidence is
promoted under `legacy/PAST_ARTIFACTS/marq_tof_tracker_2026_spacer_array_study/`; the exact
raw campaign commit remains reachable through the annotated tag
`archive/marq-tof-tracker-2026-spacer-array-results-2026-10-14`.

The stored row-surrogate metrics show that, for `rho = 1.3e12 ohm cm`, the
mean field changes by about `-0.86%`, `-2.42%`, and `-5.04%` at 300, 1000, and
3000 Hz/cm2. At 3000 Hz/cm2, approximately 93.1% of the represented gas-row
area lies below 95% of nominal, while none lies below 90%. For the pessimistic
`3e12 ohm cm` case, the corresponding mean losses are about `-1.79%`,
`-4.31%`, and `-7.82%`; approximately 98.7% of the row lies below 95% of
nominal at 3000 Hz/cm2. These remain 2D aligned-row surrogate quantities, not
full-detector 3D area fractions.
