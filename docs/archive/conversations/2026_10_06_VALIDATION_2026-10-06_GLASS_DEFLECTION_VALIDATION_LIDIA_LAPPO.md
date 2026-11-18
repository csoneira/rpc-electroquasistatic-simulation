# Glass deflection validation data from Lidia Lappo — 2026-10-06

> Registered in the repository on 2026-11-02 from the 6 October 2026 email exchange and the three supplied attachments. The attachment files are not present in this checkout; their expected names are recorded below.

## Highlights

- Lidia Lappo provided an initial **mechanical validation dataset for 350 × 350 mm glass plates** with thicknesses of **1 mm and 2 mm**.
- The plates were loaded with known rectangular weights near the centre and deflection was measured independently with two instruments: `imadlo` (micrometer screw gauge) and `tykacz` (micrometer clock indicator).
- The accompanying calculations use **Kirchhoff thin-plate theory** and a **Navier series solution for a simply supported plate**, with additional point-reaction terms for pillar-supported cases.
- These data are directly relevant to the planned RPC pressure/bending extension of the simulator: pressure difference → glass deformation → local gas-gap change → local electric-field change → efficiency/rate-capability impact.
- The supplied 2 mm measurement plot follows the plate-theory trend reasonably at several loads, while the 1 mm plot shows a substantially larger spread between the two measurement methods and the theoretical curve. This should be treated as a validation issue to investigate rather than silently absorbed into the model.
- **Boundary-condition caution:** the email describes the experimental glass as "supported on two sides", while the attached analytical notes explicitly present a Navier solution for a "simply supported plate". The exact experimental support geometry and the boundary conditions used to generate the green theory curves should be confirmed before using the measurements as a strict quantitative benchmark.
- The attached pressure calculations also explore free plates and plates with 1, 5, 6 and 9 pillars. These are useful starting points for the mechanical geometry relevant to RPC spacers, but they should not yet be treated as a validated detector model.

## Supplied files

The attachments were intended to be stored with this note under:

`docs/archive/conversations/assets/2026-10-06_glass_deflection/`

- Measured deflection, 350 × 350 mm × 2 mm glass — `measured_2mm.png` (not present in this checkout).
- Measured deflection, 350 × 350 mm × 1 mm glass — `measured_1mm.png` (not present in this checkout).
- Glass deflection calculations: Kirchhoff/Navier plate model and pillar cases — `glass_deflection_calculations.pdf` (not present in this checkout).

### 2 mm measurement plot

Attachment not present in this checkout: `measured_2mm.png`.

### 1 mm measurement plot

Attachment not present in this checkout: `measured_1mm.png`.

---

## 1. Context and intended use

On 6 October 2026, Cayetano contacted Lidia about combining her mechanical glass-bending work with the slow-process RPC simulator. The intended long-term chain is:

\[
\Delta p
\rightarrow
w(x,y)
\rightarrow
\Delta d_{\rm gap}(x,y)
\rightarrow
E_{\rm gas}(x,y)
\rightarrow
\text{RPC performance}.
\]

The motivating detector case is the sealed RPC sent to CERN, where a pressure difference may have deformed the chamber and changed the effective gas gap and therefore the local electric field and efficiency.

The requested inputs were:

1. an empirical **efficiency vs effective electric field** curve for the sealed RPC;
2. **glass bending data** under known loading/pressure;
3. geometry and material properties of the sealed RPC.

Lidia supplied the first mechanical validation dataset and analytical notes, and indicated that measurements with an actual gas-pressure difference were planned.

---

## 2. Experimental setup reported by Lidia

- Glass plate size: **350 × 350 mm**.
- Glass thicknesses: **1 mm and 2 mm**.
- Support condition described in the email: **supported on two sides**.
- Loading: rectangular weights placed in the middle of the glass.
- For each measurement, the applied load is characterized by:
  - total mass `m`;
  - rectangular load dimensions `a × b`.
- Two deflection measurements:
  - `imadlo`: micrometer screw gauge;
  - `tykacz`: micrometer clock indicator.

Individual weight labels supplied by Lidia:

| Label | Mass [g] |
|---|---:|
| H | 360 |
| A | 318 |
| I | 290 |
| C | 257 |
| B | 213 |
| F | 70 |
| G | 108 |
| D | 173 |

---

## 3. Raw data supplied for the 2 mm plate

The original arrays from the email are preserved here.

```python
m = np.array([
    0,
    H,
    H+A,
    H+A+I,
    H+A+I+C,
    H+A+I+C+B,
    H+I+C+B,
    H+C,
    H+B,
    A,
    B,
    F,
])

a = np.array([0, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 20])  # mm
b = np.array([0, 350, 350, 350, 350, 350, 350, 350, 350, 350, 280, 130])  # mm

h_imadlo = np.array([
    7.71, 7.65, 7.60, 7.55, 7.49, 7.44,
    7.48, 7.57, 7.57, 7.60, 7.62, 7.65,
])

h_tykacz = np.array([
    0, 4.2, 9.4, 14.3, 19.1, 24.1,
    17.3, 8.4, 9.3, 9.0, 5.0, 2.0,
])
```

The corresponding numerical mass array is:

```python
m_g = np.array([0, 360, 678, 968, 1225, 1438, 1120, 617, 573, 318, 213, 70])
```

Lidia's email notes that the `imadlo` readings are relative deflection measurements from a micrometer screw gauge, with conversion to micrometres by a factor of 1000, and the `tykacz` readings use a factor of 10 for conversion to micrometres. The precise zero/reference convention used to produce the plotted signed deflections should be retained from her original analysis or code when reproducing the figure.

---

## 4. Raw data supplied for the 1 mm plate

```python
m = np.array([0, H, H+B, H+C, H+I, A, B, C, F, G, D])

a = np.array([0, 30, 30, 30, 30, 30, 30, 25, 30, 25, 25])  # mm
b = np.array([0, 350, 350, 350, 350, 350, 280, 350, 130, 190, 260])  # mm

h_imadlo = np.array([7.57, 6.80, 6.24, 6.14, 6.17, 6.53, 6.73, 6.80, 7.09, 6.90, 6.71])
h_tykacz = np.array([0, 31.4, 70, 68.9, 71, 45, 33, 29, 16.5, 23.2, 29.5])
```

The corresponding numerical mass array is:

```python
m_g = np.array([0, 360, 573, 617, 650, 318, 213, 257, 70, 108, 173])
```

Again, the original instrument-to-deflection conversion and sign convention should be taken from Lidia's code before using these arrays programmatically.

---

## 5. Analytical model in the attached calculations

The supplied notes use Kirchhoff thin-plate theory. The governing plate equation is written as

\[
D\nabla^4 w=q(x,y),
\]

where `D` is the bending stiffness and `q` is the transverse load/pressure.

For a uniformly loaded plate, the notes give the maximum-deflection scaling

\[
w_{\max}=\alpha_w\frac{qL^4}{D},
\]

with a geometry/loading coefficient quoted as `alpha_w = 0.00406` for the rectangular-plate case used in the notes.

The maximum bending moment is written as

\[
M_{\max}=\beta_m qL^2,
\]

with `beta_m = 0.0479` quoted for a square plate, and the corresponding maximum bending stress as

\[
\sigma_{\max}=\frac{6M_{\max}}{t^2}.
\]

For the simply supported plate, a Navier sine-series solution is used. The notes state that odd modes are included from 1 to 39, with coefficients of the form

\[
W_{mn}=\frac{16q}{\pi^6 Dmn\left[(m/a)^2+(n/b)^2\right]^2}.
\]

The same framework is extended to pillar-supported cases by adding concentrated reaction forces represented with Dirac-delta loads.

---

## 6. Pressure and pillar cases contained in the PDF

The attached calculation document includes examples for a **350 × 350 × 2 mm glass plate** under pressure loading.

### Free plate

The contour plots report approximately:

| Pressure | Maximum deflection |
|---:|---:|
| 500 Pa | 0.622 mm |
| 1000 Pa | 1.243 mm |
| 2000 Pa | 2.486 mm |
| 101325 Pa | 125.955 mm |

### One central pillar

Reported maxima are approximately:

| Pressure | Maximum absolute deflection |
|---:|---:|
| 500 Pa | 0.074 mm |
| 1000 Pa | 0.147 mm |
| 2000 Pa | 0.295 mm |
| 101325 Pa | 14.93 mm |

### Five pillars

| Pressure | Maximum absolute deflection |
|---:|---:|
| 500 Pa | 0.019 mm |
| 1000 Pa | 0.039 mm |
| 2000 Pa | 0.077 mm |
| ~101300 Pa | 3.911 mm |

### Six pillars

| Pressure | Maximum absolute deflection |
|---:|---:|
| 500 Pa | 0.045 mm |
| 1000 Pa | 0.090 mm |
| 2000 Pa | 0.179 mm |
| ~101300 Pa | 9.077 mm |

### Nine pillars

| Pressure | Maximum absolute deflection |
|---:|---:|
| 500 Pa | 0.005 mm |
| 1000 Pa | 0.010 mm |
| 2000 Pa | 0.020 mm |
| ~101300 Pa | 1.005 mm |

These values are recorded as **results from Lidia's supplied calculation document**, not as independent verification by this repository.

The full-atmosphere-difference examples produce very large deformations relative to a typical RPC gap, so the small-deflection Kirchhoff assumptions and the physical boundary/support model should be checked before extrapolating those particular cases quantitatively.

---

## 7. Immediate interpretation of the supplied measurement figures

### 2 mm plate

The `measured_2mm.png` figure compares both measurement methods with the plate-theory prediction over roughly 0–1.44 kg applied mass. The theoretical curve reaches about `-235 µm` at the largest mass. The two measurement series broadly reproduce the increasing magnitude of deflection with load, although there is instrument-to-instrument scatter and the `imadlo` series becomes more negative than the theoretical curve at the highest loads.

### 1 mm plate

The `measured_1mm.png` figure shows a substantially larger deflection, as expected for the thinner plate. The theoretical curve reaches roughly `-850 µm` near 650 g. The `tykacz` measurements are of order `-700 µm` at high load, whereas the `imadlo` measurements reach approximately `-1.4 mm`. The discrepancy between the two measurement methods is therefore significant and should be understood before treating this dataset as a precision validation of the plate model.

These observations are qualitative readings of the supplied plots. Numerical validation should use the original code/data transformation that generated the signed deflections and theoretical curves.

---

## 8. How this should connect to the RPC simulator

The mechanical calculation should remain a distinct physical layer from the present EQS charge-redistribution solver.

A sensible coupling architecture is:

```text
pressure difference Δp
        ↓
mechanical plate solver
        ↓
w(x,y) for each glass plate
        ↓
local gas-gap geometry d_gap(x,y)
        ↓
EQS geometry / capacitance / conductance update
        ↓
V(x,y,z,t), E_gas(x,y,t)
        ↓
q_dep(E), efficiency(E), rate capability
```

Important: the current repository's EQS model should not be modified to emulate mechanical bending indirectly through an arbitrary electric-field correction. The mechanical deformation should modify the detector geometry, and the electric problem should then be solved on that deformed/effective geometry.

For a first reduced model, one could use the calculated central deflection or a 2D deflection map to modify the local gas-gap thickness. A later model can include the actual spacer/pillar positions and coupled deformation of multiple plates.

---

## 9. Validation questions that remain open

Before this dataset becomes a formal regression/validation benchmark, obtain or confirm:

1. **Exact experimental support geometry.** "Supported on two sides" must be translated into precise mechanical boundary conditions.
2. **Exact boundary conditions used for the green theoretical curves** in the two supplied plots.
3. **Glass mechanical properties** used in the calculation, especially Young's modulus and Poisson ratio, with the cited source and whether they correspond to the actual glass specimens.
4. **Full code from Lidia** that converts raw instrument readings to signed deflection and evaluates the rectangular-load plate solution.
5. **Measurement uncertainties and repeatability** for both `imadlo` and `tykacz` methods.
6. **Load placement/contact geometry**, including whether the rectangular weights are treated as uniformly distributed pressure over `a × b`.
7. **Gas-pressure-difference measurements** when available.
8. **Sealed RPC geometry/material specification** for the CERN case.
9. **Efficiency vs effective-field curve** for that RPC, required for the final deformation → field → efficiency comparison.
10. Whether the expected deformation regime remains within the assumptions of **linear small-deflection Kirchhoff plate theory**, particularly for large pressure differences or very thin plates.

---

## 10. Status

This material is now recorded as an **external mechanical-model input and validation dataset** for the pressure-induced RPC deformation work.

No claim is made here that the current EQS solver already includes glass mechanics. The next defensible step is to reproduce Lidia's weight-loading curves from her equations/code, resolve the support-condition and instrument discrepancies, and only then couple a validated mechanical deformation map to the electric-field model.
