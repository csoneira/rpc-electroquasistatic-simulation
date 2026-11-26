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
