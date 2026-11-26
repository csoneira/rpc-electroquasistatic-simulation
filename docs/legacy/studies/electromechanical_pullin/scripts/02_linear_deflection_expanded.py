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
