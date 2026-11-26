# Electro-mechanical deformation and pull-in estimate for glass gas-gap detectors

This directory collects the calculations and figures produced during the technical discussion on electrostatic deformation of thin glass plates separated by gas gaps and spacers.

## 1. Physical question

The original question was how to estimate whether electrostatic forces in a detector can bend the glass plates sufficiently to modify the gas gap or ultimately cause contact, and how the answer depends on:

- high voltage across the gas gap;
- glass thickness;
- gas-gap thickness;
- spacer pitch;
- electro-mechanical feedback as the gap closes.

The calculations here are deliberately **quick analytical estimates**, not a full finite-element model of the detector.

## 2. Electrostatic pressure

For a locally parallel gas gap with voltage `V` and instantaneous separation `g_eff`, the Maxwell pressure is approximated by

\[
p = \frac{1}{2}\epsilon_0 E^2
  = \frac{1}{2}\epsilon_0\left(\frac{V}{g_{\rm eff}}\right)^2.
\]

Without feedback, `g_eff = g` is kept fixed.

For two identical glass plates deforming symmetrically by `w` toward each other,

\[
g_{\rm eff}=g-2w.
\]

Therefore, with electro-mechanical feedback,

\[
p(w)=\frac{1}{2}\epsilon_0
\left(\frac{V}{g-2w}\right)^2.
\]

## 3. Mechanical approximation

Each region between spacers is approximated as a **simply-supported square plate** of side equal to the spacer pitch `a`, under uniform transverse pressure.

For a thin isotropic plate,

\[
D=\frac{E t^3}{12(1-\nu^2)},
\]

where:

- `E = 72 GPa` is the Young modulus used for float glass;
- `nu = 0.23` is Poisson's ratio;
- `t` is the glass thickness.

The central deflection is approximated as

\[
w_{\max}=C\frac{p a^4}{D},
\]

with

\[
C=0.00406
\]

for the simply-supported square-plate approximation used throughout this calculation.

A key consequence is

\[
w\propto a^4.
\]

Therefore spacer pitch has an extremely strong effect on the predicted deformation.

## 4. Initial linear calculation: 250 µm gap, 300 µm glass

Parameters:

- gas gap: `250 µm`;
- glass thickness: `300 µm`;
- two identical glass plates;
- HV scanned from `1` to `10 kV`.

The first estimate kept the electrostatic pressure fixed at its value for the undeformed gap:

\[
p=\frac{1}{2}\epsilon_0\left(\frac{V}{g}\right)^2.
\]

For two plates deforming symmetrically, geometric contact would correspond to

\[
2w=g,
\]

so for `g = 250 µm`, the nominal contact line is

\[
w=125\ \mu{\rm m}
\]

per glass plate.

The first plot used a pitch range of only `1-10 mm`, over which the 125 µm contact contour is outside the plotted region. The second plot expands the pitch range to `1-40 mm` so that this geometric contact contour becomes visible.

### Figures

![Initial linear estimate](./figures/single_gap_250um_glass300um_deflection_contour.png)

![Expanded linear estimate with 125 µm contact contour](./figures/single_gap_250um_glass300um_deflection_contour_expanded.png)

## 5. Electro-mechanical feedback and pull-in

The next step included the fact that deformation reduces the gap, which increases the electric field and hence the electrostatic pressure.

The self-consistent equilibrium equation is

\[
w=A\frac{\epsilon_0}{2}
\left(\frac{V}{g-2w}\right)^2,
\qquad
A=\frac{C a^4}{D}.
\]

Define the dimensionless total gap closure

\[
x=\frac{2w}{g}.
\]

Then the equilibrium equation can be written as

\[
\beta=x(1-x)^2,
\]

with

\[
\beta=\frac{A\epsilon_0 V^2}{g^3}.
\]

The function `x(1-x)^2` has its maximum at

\[
x=\frac{1}{3},
\]

where

\[
\beta_{\rm crit}=\frac{4}{27}.
\]

This defines the idealized **electrostatic pull-in boundary**.

For two identical plates,

\[
x=\frac{2w}{g}=\frac13
\]

at pull-in, therefore

\[
w_{\rm PI}=\frac{g}{6}.
\]

This is substantially before geometrical contact. In the symmetric convention used in the scripts, the two plates each move inward by `w`, so the total gap closure is `2w`. Physical contact therefore occurs when `2w = g`, i.e. at `w = g/2` per plate, whereas pull-in occurs at only `w = g/6` per plate.

For a 250 µm initial gap, contact would require `w = 125 µm` per plate, while idealized pull-in occurs much earlier at `w = 41.7 µm` per plate.

For the 250 µm-gap case:

- pull-in deflection per glass: `41.7 µm`;
- total closure at pull-in: `83.3 µm`;
- remaining gap at pull-in: `166.7 µm`.

Past the pull-in boundary, this ideal constant-voltage model has no nearby stable static equilibrium. The resulting positive feedback is

\[
g_{\rm eff}\downarrow
\Rightarrow E\uparrow
\Rightarrow p\uparrow
\Rightarrow w\uparrow
\Rightarrow g_{\rm eff}\downarrow.
\]

Thus the idealized model predicts snap-down toward contact. A real detector can deviate from this behavior because of geometric nonlinearity, contact with other structures, finite source impedance, resistive electrodes, charge redistribution, discharges, nonuniform fields, or other mechanical constraints.

![Nonlinear feedback and pull-in, 250 µm gap / 300 µm glass](./figures/single_gap_250um_glass300um_feedback_pullin.png)

## 6. Second geometry: 1 mm gap, 2 mm glass

The same nonlinear feedback model was repeated for:

- gas gap: `1 mm`;
- glass thickness: `2 mm`;
- HV: `1-10 kV`;
- spacer pitch: `1-400 mm`.

The flexural rigidity rises from approximately

\[
D\approx 0.171\ {\rm N\,m}
\]

for 300 µm glass to

\[
D\approx 50.7\ {\rm N\,m}
\]

for 2 mm glass.

The pull-in displacement is now

\[
w_{\rm PI}=\frac{1\ {
m mm}}{6}\approx166.7\ \mu{\rm m}
\]

per glass.

Approximate pull-in spacer pitches from the calculation are:

| HV | Pull-in pitch, 250 µm gap / 300 µm glass | Pull-in pitch, 1 mm gap / 2 mm glass |
|---:|---:|---:|
| 5 kV | about 25.7 mm | about 302 mm |
| 10 kV | about 18.2 mm | about 214 mm |

The thicker-glass / larger-gap geometry is therefore far more resistant to electrostatic pull-in within this simplified model.

![Nonlinear feedback and pull-in, 1 mm gap / 2 mm glass](./figures/single_gap_1mm_glass2mm_feedback_pullin.png)

## 7. Vertical comparison

![Both nonlinear cases](./figures/pullin_comparison_vertical.png)

## 8. Meaning of pull-in

In this model, pull-in does **not** mean that the plates are already touching. It means that the stable equilibrium branch disappears.

Immediately below the critical point, an increase in deflection can still be balanced by the mechanical restoring force. At the critical point, the electrostatic force-gradient matches the effective mechanical stiffness. Beyond it, a small additional closure produces an electrostatic-force increase that the linear plate stiffness can no longer balance.

For the ideal constant-voltage, parallel-field model, the system therefore snaps dynamically toward smaller gaps and, absent another stabilizing mechanism, eventually toward contact.

The `g/3` total-closure criterion is not universal. It follows from the idealized assumptions used here. A full detector calculation should solve the actual mechanical deformation field and recompute the electric field on the deformed geometry.

## 9. Main limitations

These calculations should be treated as screening estimates because they assume:

1. a square simply-supported region between spacers;
2. uniform electrostatic pressure over that region;
3. linear-elastic thin-plate behavior;
4. identical symmetric deformation of the two glass plates;
5. constant voltage across the gas gap during deformation;
6. no finite spacer width or spacer compliance;
7. no frame stiffness, assembly preload, gravity, pressure differential, or residual stress;
8. no geometrical membrane stiffening at large deflection;
9. no field enhancement around spacers or plate curvature;
10. no resistive-electrode charging dynamics or discharge physics.

The large-deflection regime is especially important here because 300 µm glass can reach deflections that are no longer negligible compared with its own thickness. A more rigorous next step would therefore use nonlinear plate/shell mechanics or a coupled electrostatic-mechanical FEM.

## 10. Relation to the wider detector discussion

The broader detector model discussed previously includes spacer geometry and local electric-field distortions. In particular, a circular fishing-line spacer with diameter equal to the gap was considered as an alternative to a rectangular/disk-profile spacer. That electrostatic work showed that a fishing line can produce a narrower spatial perturbation but stronger local field concentration near the line.

For a coupled electro-mechanical study, the natural sequence is:

\[
V(\mathbf r)
\rightarrow \mathbf E(\mathbf r)
\rightarrow \mathbf T_M
\rightarrow \mathbf t_M
\rightarrow w(\mathbf r)
\rightarrow \text{updated geometry}
\rightarrow \mathbf E'(\mathbf r),
\]

where `T_M` is the Maxwell stress tensor. This should ultimately replace the uniform parallel-plate pressure approximation used in this quick study.

## 11. Repository contents

```text
electromechanical_pullin_study/
├── README.md
├── requirements.txt
├── scripts/
│   ├── 01_linear_deflection_original_range.py
│   ├── 02_linear_deflection_expanded.py
│   ├── 03_feedback_pullin_250um_300um.py
│   ├── 04_compare_two_geometries.py
│   ├── 05_combine_figures_vertical.py
│   └── run_all.py
├── figures/
│   ├── single_gap_250um_glass300um_deflection_contour.png
│   ├── single_gap_250um_glass300um_deflection_contour_expanded.png
│   ├── single_gap_250um_glass300um_feedback_pullin.png
│   ├── single_gap_250um_glass300um_feedback_pullin_repeat.png
│   ├── single_gap_1mm_glass2mm_feedback_pullin.png
│   └── pullin_comparison_vertical.png
└── data/
    ├── linear_original_range_representative_values.csv
    ├── linear_expanded_representative_values.csv
    └── nonlinear_feedback_250um_300um_representative_values.csv
```

## 12. Reproducing the figures

From this directory:

```bash
python -m pip install -r requirements.txt
python scripts/run_all.py
```

The scripts write their outputs into `figures/` and `data/`.

## 13. References mentioned during the discussion

- Pilkington technical data for soda-lime-silica float glass, including nominal Young modulus and Poisson ratio: https://www.pilkington.com/-/media/pilkington/site-content/usa/window-manufacturers/technical-bulletins/ats129propertiesofglass20130114.pdf
- MIT OpenCourseWare material on the Maxwell stress tensor and electromagnetic force calculation: https://ocw.mit.edu/courses/6-642-continuum-electromechanics-fall-2008/resources/lec06_f08-1/
- ASTM E1300 was mentioned only as contextual background for probabilistic glass strength; it is **not** directly adopted as the design criterion for this detector geometry: https://store.astm.org/standards/e1300

These references concern material properties and general methodology. The numerical pull-in maps in this folder are generated entirely by the simplified model documented above.
