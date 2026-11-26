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
