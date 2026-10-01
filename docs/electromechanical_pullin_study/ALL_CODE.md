# All code used in the conversation

The canonical executable copies are in `scripts/`. This file concatenates them for quick review.

## `scripts/01_linear_deflection_original_range.py`

```python
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# Parameters
eps0 = 8.8541878128e-12  # F/m
E_glass = 72e9           # Pa
nu = 0.23
g = 250e-6               # m, gap
t = 300e-6               # m, glass thickness
C = 0.00406              # simply-supported square plate, uniform load

# Flexural rigidity
D = E_glass * t**3 / (12 * (1 - nu**2))

# Grid for contour plot
HV_kV = np.linspace(1.0, 10.0, 250)
pitch_mm = np.linspace(1.0, 10.0, 250)

HV_V = HV_kV * 1e3
pitch_m = pitch_mm * 1e-3

# Electrostatic pressure assuming nominal undeformed gap
p = 0.5 * eps0 * (HV_V / g) ** 2  # Pa

# Max central deflection of one glass sheet spanning a square cell of side = pitch
# w_max = C * p * a^4 / D
W = C * p[np.newaxis, :] * pitch_m[:, np.newaxis]**4 / D
W_um = W * 1e6

# Representative points
rep = []
for hv in [4, 6, 8]:
    for pt in [3, 5, 7]:
        pp = 0.5 * eps0 * ((hv * 1e3) / g) ** 2
        ww = C * pp * (pt * 1e-3) ** 4 / D
        rep.append(
            {
                "HV [kV]": hv,
                "pitch [mm]": pt,
                "pressure [Pa]": pp,
                "deflection per glass [um]": ww * 1e6,
                "total closure 2w [um]": 2 * ww * 1e6,
                "would touch?": "yes" if ww * 1e6 >= 125 else "no",
            }
        )
rep_df = pd.DataFrame(rep)

plt.figure(figsize=(8.5, 6.5))
cf = plt.contourf(HV_kV, pitch_mm, W_um, levels=30)
cbar = plt.colorbar(cf)
cbar.set_label("Maximum deflection of one glass [µm]")

# This contour lies outside the chosen 1-10 mm pitch window; it is kept here
# because this script reproduces the first calculation made in the conversation.
c_touch = plt.contour(HV_kV, pitch_mm, W_um, levels=[125])
if c_touch.allsegs[0]:
    plt.clabel(c_touch, fmt={125: "125 µm: touching limit"}, inline=True, fontsize=9)

plt.xlabel("HV across the single gap [kV]")
plt.ylabel("Spacer pitch [mm]")
plt.title("Quick estimate: single 250 µm gap, 300 µm glass\nSimply-supported square cell, electrostatic pressure at nominal gap")
plt.tight_layout()
plt.savefig("figures/single_gap_250um_glass300um_deflection_contour.png", dpi=200)

rep_df.to_csv("data/linear_original_range_representative_values.csv", index=False)
print(f"Flexural rigidity D = {D:.3e} N·m")
print(rep_df.to_string(index=False))
```

## `scripts/02_linear_deflection_expanded.py`

```python
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

eps0 = 8.8541878128e-12  # F/m
E_glass = 72e9           # Pa
nu = 0.23
g = 250e-6               # m
t = 300e-6               # m
C = 0.00406

D = E_glass * t**3 / (12 * (1 - nu**2))

HV_kV = np.linspace(1.0, 10.0, 300)
pitch_mm = np.linspace(1.0, 40.0, 320)
HV_V = HV_kV * 1e3
pitch_m = pitch_mm * 1e-3

p = 0.5 * eps0 * (HV_V / g) ** 2
W = C * p[np.newaxis, :] * pitch_m[:, np.newaxis]**4 / D
W_um = W * 1e6

rep = []
for hv in [4, 6, 8, 10]:
    for pt in [10, 20, 30]:
        pp = 0.5 * eps0 * ((hv * 1e3) / g) ** 2
        ww = C * pp * (pt * 1e-3) ** 4 / D
        rep.append(
            {
                "HV [kV]": hv,
                "pitch [mm]": pt,
                "pressure [Pa]": pp,
                "deflection per glass [um]": ww * 1e6,
                "total closure 2w [um]": 2 * ww * 1e6,
                "would touch?": "yes" if ww * 1e6 >= 125 else "no",
            }
        )
rep_df = pd.DataFrame(rep)

plt.figure(figsize=(8.5, 6.5))
cf = plt.contourf(HV_kV, pitch_mm, W_um, levels=35)
cbar = plt.colorbar(cf)
cbar.set_label("Maximum deflection of one glass [µm]")

c_touch = plt.contour(HV_kV, pitch_mm, W_um, levels=[125])
plt.clabel(c_touch, fmt={125: "125 µm: touching limit"}, inline=True, fontsize=9)

plt.xlabel("HV across the single gap [kV]")
plt.ylabel("Spacer pitch [mm]")
plt.title("Quick estimate: single 250 µm gap, 300 µm glass\nSimply-supported square cell, electrostatic pressure at nominal gap")
plt.tight_layout()
plt.savefig("figures/single_gap_250um_glass300um_deflection_contour_expanded.png", dpi=200)

rep_df.to_csv("data/linear_expanded_representative_values.csv", index=False)
print(f"Flexural rigidity D = {D:.3e} N·m")
print(rep_df.to_string(index=False))
```

## `scripts/03_feedback_pullin_250um_300um.py`

```python
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# Physical / mechanical inputs
eps0 = 8.8541878128e-12  # F/m
E_glass = 72e9           # Pa
nu = 0.23
g = 250e-6               # m, initial gas gap
t = 300e-6               # m, thickness of each glass sheet
C = 0.00406              # simply-supported square plate coefficient

D = E_glass * t**3 / (12 * (1 - nu**2))

# Grid
HV_kV = np.linspace(1.0, 10.0, 361)
pitch_mm = np.linspace(1.0, 40.0, 391)
V = HV_kV * 1e3
a = pitch_mm * 1e-3

# Symmetric two-glass closure:
# gap_actual = g - 2w
# p = 0.5 eps0 [V/(g-2w)]^2
# w = A p, A = C a^4 / D
# x = 2w/g -> beta = x(1-x)^2
A = C * a[:, None]**4 / D
beta = A * eps0 * V[None, :]**2 / g**3
beta_crit = 4 / 27
stable = beta <= beta_crit

# Stable equilibrium branch x in [0, 1/3]
x = np.full_like(beta, np.nan, dtype=float)
lo = np.zeros_like(beta)
hi = np.full_like(beta, 1 / 3)
for _ in range(80):
    mid = 0.5 * (lo + hi)
    fmid = mid * (1 - mid)**2 - beta
    choose_lo = fmid < 0
    lo = np.where(choose_lo, mid, lo)
    hi = np.where(~choose_lo, mid, hi)
x[stable] = 0.5 * (lo[stable] + hi[stable])

w_um = (x * g / 2) * 1e6

# Critical pitch as function of voltage
acrit_m = (beta_crit * D * g**3 / (C * eps0 * V**2))**0.25
acrit_mm = acrit_m * 1e3

# Representative values
rows = []
for hv in [4, 6, 8, 10]:
    for pt in [10, 20, 25, 30, 35]:
        A_pt = C * (pt * 1e-3)**4 / D
        b = A_pt * eps0 * (hv * 1e3)**2 / g**3
        if b <= beta_crit:
            l, h = 0.0, 1 / 3
            for _ in range(100):
                m = 0.5 * (l + h)
                if m * (1 - m)**2 < b:
                    l = m
                else:
                    h = m
            xx = 0.5 * (l + h)
            ww = xx * g / 2
            gg = g * (1 - xx)
            rows.append([hv, pt, ww * 1e6, gg * 1e6, xx * 100, "stable"])
        else:
            rows.append([hv, pt, np.nan, np.nan, np.nan, "pull-in"])

df = pd.DataFrame(rows, columns=[
    "HV [kV]", "pitch [mm]", "w per glass [um]",
    "remaining gap [um]", "gap closure [%]", "status"
])
df.to_csv("data/nonlinear_feedback_250um_300um_representative_values.csv", index=False)

fig, ax = plt.subplots(figsize=(9.0, 6.8))
levels = np.linspace(0, g * 1e6 / 6, 22)
cf = ax.contourf(HV_kV, pitch_mm, w_um, levels=levels)
cbar = fig.colorbar(cf, ax=ax)
cbar.set_label("Self-consistent deflection of one glass [µm]")
ax.plot(HV_kV, acrit_mm, linewidth=2.2, label="Electrostatic pull-in boundary")
ax.fill_between(HV_kV, acrit_mm, pitch_mm.max(), alpha=0.22, label="No stable static equilibrium")
ax.set_xlim(HV_kV.min(), HV_kV.max())
ax.set_ylim(pitch_mm.min(), pitch_mm.max())
ax.set_xlabel("HV across the single gap [kV]")
ax.set_ylabel("Spacer pitch [mm]")
ax.set_title(
    "Single 250 µm gap, 300 µm glass: electro-mechanical feedback\n"
    "Symmetric deflection of two simply-supported square glass plates"
)
ax.legend(loc="lower left")
fig.tight_layout()
fig.savefig("figures/single_gap_250um_glass300um_feedback_pullin.png", dpi=220)

print(f"Flexural rigidity D = {D:.4e} N·m")
print(f"Maximum stable deflection before pull-in = g/6 = {g*1e6/6:.2f} µm per glass")
print(f"At pull-in, total closure = g/3 = {g*1e6/3:.2f} µm")
print(f"At pull-in, remaining gap = 2g/3 = {2*g*1e6/3:.2f} µm")
print(df.to_string(index=False))
```

## `scripts/04_compare_two_geometries.py`

```python
import numpy as np
import matplotlib.pyplot as plt

eps0 = 8.8541878128e-12  # F/m
E_glass = 72e9           # Pa
nu = 0.23
C = 0.00406


def compute_feedback_plot(g_um, t_mm, hv_range_kv, pitch_range_mm, title, out_path):
    g = g_um * 1e-6
    t = t_mm * 1e-3
    D = E_glass * t**3 / (12 * (1 - nu**2))

    HV_kV = np.linspace(hv_range_kv[0], hv_range_kv[1], 361)
    pitch_mm = np.linspace(pitch_range_mm[0], pitch_range_mm[1], 391)
    V = HV_kV * 1e3
    a = pitch_mm * 1e-3

    A = C * a[:, None]**4 / D
    beta = A * eps0 * V[None, :]**2 / g**3
    beta_crit = 4 / 27
    stable = beta <= beta_crit

    x = np.full_like(beta, np.nan, dtype=float)
    lo = np.zeros_like(beta)
    hi = np.full_like(beta, 1 / 3)
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        fmid = mid * (1 - mid)**2 - beta
        choose_lo = fmid < 0
        lo = np.where(choose_lo, mid, lo)
        hi = np.where(~choose_lo, mid, hi)
    x[stable] = 0.5 * (lo[stable] + hi[stable])

    w_um = (x * g / 2) * 1e6
    acrit_mm = (beta_crit * D * g**3 / (C * eps0 * V**2))**0.25 * 1e3

    plt.figure(figsize=(9.0, 6.8))
    levels = np.linspace(0, g * 1e6 / 6, 22)
    cf = plt.contourf(HV_kV, pitch_mm, w_um, levels=levels)
    cbar = plt.colorbar(cf)
    cbar.set_label("Self-consistent deflection of one glass [µm]")
    plt.plot(HV_kV, acrit_mm, linewidth=2.2, label="Electrostatic pull-in boundary")
    plt.fill_between(HV_kV, acrit_mm, pitch_mm.max(), alpha=0.22, label="No stable static equilibrium")
    plt.xlim(HV_kV.min(), HV_kV.max())
    plt.ylim(pitch_mm.min(), pitch_mm.max())
    plt.xlabel("HV across the single gap [kV]")
    plt.ylabel("Spacer pitch [mm]")
    plt.title(title)
    plt.legend(loc="lower left")
    plt.tight_layout()
    plt.savefig(out_path, dpi=220)

    return D, g * 1e6 / 6


D1, wcrit1 = compute_feedback_plot(
    g_um=250,
    t_mm=0.3,
    hv_range_kv=(1, 10),
    pitch_range_mm=(1, 40),
    title=(
        "Single 250 µm gap, 300 µm glass: electro-mechanical feedback\n"
        "Symmetric deflection of two simply-supported square glass plates"
    ),
    out_path="figures/single_gap_250um_glass300um_feedback_pullin_repeat.png",
)

D2, wcrit2 = compute_feedback_plot(
    g_um=1000,
    t_mm=2.0,
    hv_range_kv=(1, 10),
    pitch_range_mm=(1, 400),
    title=(
        "Single 1 mm gap, 2 mm glass: electro-mechanical feedback\n"
        "Symmetric deflection of two simply-supported square glass plates"
    ),
    out_path="figures/single_gap_1mm_glass2mm_feedback_pullin.png",
)

print(f"Case 1: D = {D1:.4e} N·m, pull-in deflection = {wcrit1:.2f} µm per glass")
print(f"Case 2: D = {D2:.4e} N·m, pull-in deflection = {wcrit2:.2f} µm per glass")
```

## `scripts/05_combine_figures_vertical.py`

```python
from PIL import Image
import matplotlib.pyplot as plt

p1 = "figures/single_gap_250um_glass300um_feedback_pullin_repeat.png"
p2 = "figures/single_gap_1mm_glass2mm_feedback_pullin.png"

im1 = Image.open(p1).convert("RGB")
im2 = Image.open(p2).convert("RGB")
W = max(im1.width, im2.width)


def pad_to_width(im, width):
    if im.width == width:
        return im
    canvas = Image.new("RGB", (width, im.height), "white")
    x = (width - im.width) // 2
    canvas.paste(im, (x, 0))
    return canvas


im1 = pad_to_width(im1, W)
im2 = pad_to_width(im2, W)
gap = 40
combined = Image.new("RGB", (W, im1.height + gap + im2.height), "white")
combined.paste(im1, (0, 0))
combined.paste(im2, (0, im1.height + gap))

out = "figures/pullin_comparison_vertical.png"
combined.save(out, quality=95)

plt.figure(figsize=(10, 15))
plt.imshow(combined)
plt.axis("off")
plt.tight_layout()
plt.show()
```

## `scripts/run_all.py`

```python
"""Run every calculation/figure in the order used in the conversation.

Run from the repository package root:
    python scripts/run_all.py
"""

import runpy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"

scripts = [
    "01_linear_deflection_original_range.py",
    "02_linear_deflection_expanded.py",
    "03_feedback_pullin_250um_300um.py",
    "04_compare_two_geometries.py",
    "05_combine_figures_vertical.py",
]

# Scripts use paths relative to the package root.
import os
os.chdir(ROOT)

for script in scripts:
    print(f"\n=== Running {script} ===")
    runpy.run_path(str(SCRIPTS / script), run_name="__main__")
```

