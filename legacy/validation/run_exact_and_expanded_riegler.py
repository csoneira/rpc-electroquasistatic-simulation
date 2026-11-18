from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import sparse

from mrpc_sim.step_1_deposition.lippmann_riegler_lut import charge_pC

ROOT = Path(__file__).resolve().parents[2]
REF = ROOT / "docs" / "publication" / "reference_data"

GLASS_T = 3.0e-3
GAP_T = 0.3e-3
GAP_MM = 0.3
SIGMA_GLASS = 1.0e-10
PRESSURE_RATE_MBAR = 1013.0
LUT_TURNOFF_WIDTH_KV_CM = 10.0
LUT_DERIVATIVE_STEP_KV_CM = 1.0e-3

RATES = [("0 Hz/cm2", 0.0), ("300 Hz/cm2", 300.0), ("50 kHz/cm2", 50_000.0), ("1 MHz/cm2", 1_000_000.0)]
HVS_KV = np.arange(1.5, 3.301, 0.15)


def q_and_dq(E):
    """Canonical production Lippmann-Riegler q(E,gap) LUT and derivative.

    The previous version of this validation script independently pressure-mapped
    the 0.3 mm Fig. 11a points and used piecewise-linear interpolation in q.
    That silently differed from the project-wide production LUT. This helper now
    uses the same log-q PCHIP source reconstruction as the production EQS model.
    """
    E = np.asarray(E, dtype=float)
    q = charge_pC(
        E,
        GAP_MM,
        pressure_mbar=PRESSURE_RATE_MBAR,
        low_field_turnoff_width_kV_cm=LUT_TURNOFF_WIDTH_KV_CM,
    )

    h = LUT_DERIVATIVE_STEP_KV_CM
    E_minus = np.maximum(E - h, 0.0)
    E_plus = E + h
    q_minus = charge_pC(
        E_minus,
        GAP_MM,
        pressure_mbar=PRESSURE_RATE_MBAR,
        low_field_turnoff_width_kV_cm=LUT_TURNOFF_WIDTH_KV_CM,
    )
    q_plus = charge_pC(
        E_plus,
        GAP_MM,
        pressure_mbar=PRESSURE_RATE_MBAR,
        low_field_turnoff_width_kV_cm=LUT_TURNOFF_WIDTH_KV_CM,
    )
    dq = (q_plus - q_minus) / (E_plus - E_minus)
    return q, dq


def exact_riegler_field(hv_kV, flux):
    E0 = hv_kV / 0.03
    if flux <= 0.0:
        return E0

    def f(E):
        q, _ = q_and_dq(np.array([E]))
        return E - E0 + 0.01 * flux * float(q[0])

    lo, hi = 0.0, E0
    for _ in range(160):
        mid = 0.5 * (lo + hi)
        if f(mid) > 0.0:
            hi = mid
        else:
            lo = mid
    return 0.5 * (lo + hi)


class ExpandedRiegler:
    def __init__(self):
        self.width = 0.100
        self.nx = 181
        self.nz = 25
        self.x = np.linspace(0.0, self.width, self.nx)
        self.z = np.linspace(0.0, GLASS_T, self.nz)
        self.dx = self.x[1] - self.x[0]
        self.dz = self.z[1] - self.z[0]
        self.coated = (self.x >= 0.005) & (self.x <= 0.095)
        self.spacer = (
            (self.x <= 0.002)
            | (self.x >= 0.098)
            | (np.abs(self.x - 0.025) <= 0.0005)
            | (np.abs(self.x - 0.075) <= 0.0005)
        )
        self.active = ~self.spacer
        sigma_gap = np.where(self.spacer, 1.0e-16, 1.0e-17)
        self.gpass = sigma_gap / GAP_T
        self.N = self.nx * self.nz
        self._assemble()

    def idx(self, k, i):
        return k * self.nx + i

    def _assemble(self):
        rows, cols, vals = [], [], []
        gx = SIGMA_GLASS * self.dz / self.dx
        gz = SIGMA_GLASS * self.dx / self.dz
        for k in range(self.nz):
            for i in range(self.nx):
                p = self.idx(k, i)
                if k == self.nz - 1 and self.coated[i]:
                    rows.append(p)
                    cols.append(p)
                    vals.append(1.0)
                    continue
                diag = 0.0
                if i > 0:
                    rows.append(p)
                    cols.append(self.idx(k, i - 1))
                    vals.append(-gx)
                    diag += gx
                if i < self.nx - 1:
                    rows.append(p)
                    cols.append(self.idx(k, i + 1))
                    vals.append(-gx)
                    diag += gx
                if k > 0:
                    rows.append(p)
                    cols.append(self.idx(k - 1, i))
                    vals.append(-gz)
                    diag += gz
                if k < self.nz - 1:
                    rows.append(p)
                    cols.append(self.idx(k + 1, i))
                    vals.append(-gz)
                    diag += gz
                if k == 0:
                    diag += self.gpass[i] * self.dx
                rows.append(p)
                cols.append(p)
                vals.append(diag)
        matrix = sparse.csc_matrix((vals, (rows, cols)), shape=(self.N, self.N))
        self.lu = sparse.linalg.splu(matrix)
        B = np.zeros((self.N, self.nx))
        B[np.arange(self.nx), np.arange(self.nx)] = 1.0
        self.H = self.lu.solve(B)[: self.nx, :]

    def passive(self, hv_kV):
        rhs = np.zeros(self.N)
        rhs[(self.nz - 1) * self.nx + np.where(self.coated)[0]] = hv_kV * 1000.0
        return self.lu.solve(rhs).reshape((self.nz, self.nx)), rhs

    def solve(self, hv_kV, flux, init=None):
        V0, rhs0 = self.passive(hv_kV)
        v0 = V0[0].copy()
        v = v0.copy() if init is None else init.copy()
        for _ in range(60):
            E = np.maximum(v, 0.0) / (GAP_T * 1.0e5)
            q, dq = q_and_dq(E)
            j = np.zeros(self.nx)
            dj = np.zeros(self.nx)
            j[self.active] = flux * q[self.active] * 1.0e-8
            dj[self.active] = flux * dq[self.active] * 1.0e-8 / (GAP_T * 1.0e5)
            F = v - v0 + self.H @ (j * self.dx)
            norm = np.max(np.abs(F))
            if norm < 1.0e-8:
                break
            J = np.eye(self.nx) + self.H * (dj * self.dx)[None, :]
            delta = np.linalg.solve(J, -F)
            lam = 1.0
            for _ in range(16):
                vt = v + lam * delta
                qt, _ = q_and_dq(np.maximum(vt, 0.0) / (GAP_T * 1.0e5))
                jt = np.zeros(self.nx)
                jt[self.active] = flux * qt[self.active] * 1.0e-8
                if np.max(np.abs(vt - v0 + self.H @ (jt * self.dx))) < norm:
                    break
                lam *= 0.5
            v = vt
        q, _ = q_and_dq(np.maximum(v, 0.0) / (GAP_T * 1.0e5))
        j = np.zeros(self.nx)
        j[self.active] = flux * q[self.active] * 1.0e-8
        rhs = rhs0.copy()
        rhs[: self.nx] -= j * self.dx
        V = self.lu.solve(rhs).reshape((self.nz, self.nx))
        return V, V[0] / (GAP_T * 1.0e5)


def main():
    expanded = ExpandedRiegler()
    rows = []
    for label, flux in RATES:
        for hv in HVS_KV:
            E = exact_riegler_field(hv, flux)
            E0 = hv / 0.03
            rows.append(["Exact Riegler", label, flux, hv, E0, E, E / E0, E])
    for label, flux in RATES:
        prev = None
        prev_hv = None
        for hv in HVS_KV:
            init = None if prev is None else prev[0] * (hv / prev_hv)
            V, Egap = expanded.solve(hv, flux, init)
            prev, prev_hv = V, hv
            E0 = hv / 0.03
            Ec = Egap[expanded.nx // 2]
            rows.append(["Expanded Riegler", label, flux, hv, E0, Ec, Ec / E0, np.mean(Egap[expanded.active])])

    cols = [
        "case",
        "rate_label",
        "flux_Hz_cm2",
        "HV_kV",
        "E_nominal_kV_cm",
        "E_center_kV_cm",
        "E_center_over_E_nominal",
        "E_active_mean_kV_cm",
    ]
    df = pd.DataFrame(rows, columns=cols)
    df.to_csv(REF / "exact_and_expanded_center_field_vs_HV.csv", index=False)
    df[np.isclose(df.HV_kV, 3.0)].to_csv(
        REF / "exact_and_expanded_3kV_summary.csv", index=False
    )

    plt.rcParams["svg.fonttype"] = "none"
    fig, ax = plt.subplots(figsize=(8.4, 5.2))
    for label, flux in RATES[1:]:
        a = df[(df.case == "Exact Riegler") & np.isclose(df.flux_Hz_cm2, flux)]
        b = df[(df.case == "Expanded Riegler") & np.isclose(df.flux_Hz_cm2, flux)]
        ax.plot(a.HV_kV, a.E_center_over_E_nominal, lw=1.8, label=f"Exact — {label}")
        ax.plot(
            b.HV_kV,
            b.E_center_over_E_nominal,
            "--o",
            ms=3.3,
            lw=1.0,
            label=f"Expanded center — {label}",
        )
    ax.set_xlabel("Applied HV [kV]")
    ax.set_ylabel("Center reduced field E_center / E_nominal")
    ax.set_title("Expanded center versus Exact-Riegler bulk solution")
    ax.grid(alpha=0.22)
    ax.legend(frameon=False, fontsize=8.2)
    fig.tight_layout()
    fig.savefig(REF / "exact_vs_expanded_center_reduced_field_vs_HV.svg")
    plt.close(fig)


if __name__ == "__main__":
    main()
