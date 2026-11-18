from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.optimize import brentq

from .rate_loading import deposited_charge_per_event_C

ELEMENTARY_CHARGE_C = 1.602176634e-19
ELEMENTARY_CHARGE_PC = ELEMENTARY_CHARGE_C * 1.0e12
_M2_TO_CM2 = 1.0e4


@dataclass(frozen=True)
class StationaryTownsendFeedbackParameters:
    """Reduced stationary Townsend-feedback comparison.

    ``gamma_eff`` is an effective secondary-feedback coefficient.  The
    Lippmann-Riegler q(E,P,g) table is an event-level avalanche charge
    closure, not a microscopic one-primary-electron gain M=e^(alpha d), so
    gamma_eff must not be identified automatically with a measured microscopic
    second Townsend coefficient.
    """

    gap_m: float = 0.1e-3
    patch_area_m2: float = 1.0e-6
    voltage_V: float = 1200.0
    resistive_rho_ohm_cm: float = 1.0e9
    resistive_plate_thickness_m: float = 1.0e-3
    gamma_eff: float = 1.0e-5
    pressure_mbar: float = 1013.0
    root_field_min_kV_cm: float = 0.0
    root_field_max_kV_cm: float = 200.0

    @property
    def gap_mm(self) -> float:
        return self.gap_m * 1.0e3

    @property
    def patch_area_cm2(self) -> float:
        return self.patch_area_m2 * _M2_TO_CM2

    @property
    def nominal_field_kV_cm(self) -> float:
        return self.voltage_V / self.gap_m / 1.0e5

    @property
    def resistive_rho_ohm_m(self) -> float:
        return self.resistive_rho_ohm_cm / 100.0

    @property
    def local_plate_resistance_ohm(self) -> float:
        return (
            self.resistive_rho_ohm_m
            * self.resistive_plate_thickness_m
            / self.patch_area_m2
        )


def _validate(p: StationaryTownsendFeedbackParameters) -> None:
    if p.gap_m <= 0.0 or p.patch_area_m2 <= 0.0:
        raise ValueError("gap_m and patch_area_m2 must be positive")
    if p.resistive_rho_ohm_cm <= 0.0 or p.resistive_plate_thickness_m <= 0.0:
        raise ValueError("resistive plate parameters must be positive")
    if p.gamma_eff <= 0.0:
        raise ValueError("gamma_eff must be positive")
    if p.root_field_max_kV_cm <= p.root_field_min_kV_cm:
        raise ValueError("invalid critical-field root bracket")


def avalanche_charge_pC(E_kV_cm, p: StationaryTownsendFeedbackParameters):
    cfg = {
        "geometry": {"gap_mm": p.gap_mm},
        "electrical": {"voltage_per_gap_V": p.voltage_V},
        "environment": {"internal_pressure_mbar": p.pressure_mbar},
        "rate_loading": {
            "deposited_charge_model": "lippmann_riegler_qEg_lut",
        },
    }
    ratio = np.asarray(E_kV_cm, dtype=float) / p.nominal_field_kV_cm
    charge_C = deposited_charge_per_event_C(ratio, cfg)
    return charge_C * 1.0e12


def reproduction_number(E_kV_cm, p: StationaryTownsendFeedbackParameters):
    """Effective offspring number R(E)=gamma_eff*(q(E)/e - 1)."""
    q = np.asarray(avalanche_charge_pC(E_kV_cm, p), dtype=float)
    return p.gamma_eff * (q / ELEMENTARY_CHARGE_PC - 1.0)


def critical_charge_pC(p: StationaryTownsendFeedbackParameters) -> float:
    """Charge for which R=1 at fixed gamma_eff."""
    _validate(p)
    return ELEMENTARY_CHARGE_PC * (1.0 + 1.0 / p.gamma_eff)


def critical_field_kV_cm(p: StationaryTownsendFeedbackParameters) -> float:
    """Solve R(E)=1 from the shared Lippmann-Riegler q(E,P,g) table."""
    _validate(p)
    target = critical_charge_pC(p)

    def f(E: float) -> float:
        return float(avalanche_charge_pC(E, p)) - target

    grid = np.linspace(p.root_field_min_kV_cm, p.root_field_max_kV_cm, 2001)
    values = np.asarray([f(float(E)) for E in grid])
    exact = np.where(np.isclose(values, 0.0, rtol=0.0, atol=1.0e-16))[0]
    if exact.size:
        return float(grid[int(exact[0])])
    crossings = np.where(values[:-1] * values[1:] < 0.0)[0]
    if not crossings.size:
        raise ValueError(
            "No R(E)=1 crossing found inside the configured field bracket; "
            "change gamma_eff or the root bracket."
        )
    i = int(crossings[0])
    return float(brentq(f, float(grid[i]), float(grid[i + 1]), xtol=1.0e-12))


def gamma_for_criticality_at_field(
    E_kV_cm: float,
    p: StationaryTownsendFeedbackParameters,
) -> float:
    """Return gamma_eff for which the requested field has R=1."""
    q = float(avalanche_charge_pC(E_kV_cm, p))
    denominator = q / ELEMENTARY_CHARGE_PC - 1.0
    if denominator <= 0.0:
        raise ValueError("q(E) must exceed one elementary charge")
    return 1.0 / denominator


def compare_stationary_metal_and_pestov(
    p: StationaryTownsendFeedbackParameters | None = None,
) -> dict[str, float | str | bool | None]:
    """Compare stationary branches for ideal-metal and Pestov-like electrodes.

    The avalanche activity A is not evolved dynamically.  A non-zero stationary
    branch must satisfy R(E)=1, while the electrical branch must satisfy the
    stationary current balance.

    For the ideal-metal chamber E is pinned at E0.  If R(E0)>1, A=0 is unstable
    and no finite non-zero stationary avalanche branch exists within this
    reduced model.

    For the Pestov branch a finite current can lower the gap field.  If the
    nominal field is supercritical and an R=1 crossing exists below it, the
    positive stationary branch is

        E = Ecrit,
        I = (V_HV - Ecrit*d)/R_plate,
        A = I / (A_patch*q(Ecrit)).
    """
    p = StationaryTownsendFeedbackParameters() if p is None else p
    _validate(p)

    E0 = p.nominal_field_kV_cm
    q0_pC = float(avalanche_charge_pC(E0, p))
    R0 = float(reproduction_number(E0, p))
    Ecrit = critical_field_kV_cm(p)
    qcrit_pC = float(avalanche_charge_pC(Ecrit, p))

    if R0 < 1.0:
        metal_state = "subcritical_zero_activity_stable"
        pestov_state = "subcritical_zero_activity_stable"
        current_A = 0.0
        current_density_A_cm2 = 0.0
        activity_Hz_cm2 = 0.0
        pestov_field = E0
        pestov_positive_branch = False
    elif np.isclose(R0, 1.0, rtol=1.0e-10, atol=1.0e-12):
        metal_state = "critical_activity_amplitude_undetermined"
        pestov_state = "critical_zero_voltage_drop_limit"
        current_A = 0.0
        current_density_A_cm2 = 0.0
        activity_Hz_cm2 = 0.0
        pestov_field = E0
        pestov_positive_branch = False
    elif Ecrit < E0:
        metal_state = "supercritical_no_finite_nonzero_stationary_branch"
        pestov_state = "finite_self_regulated_R_equals_1_branch"
        Vcrit = Ecrit * 1.0e5 * p.gap_m
        current_A = (p.voltage_V - Vcrit) / p.local_plate_resistance_ohm
        qcrit_C = qcrit_pC * 1.0e-12
        current_density_A_cm2 = current_A / p.patch_area_cm2
        activity_Hz_cm2 = current_A / (p.patch_area_cm2 * qcrit_C)
        pestov_field = Ecrit
        pestov_positive_branch = True
    else:
        metal_state = "supercritical_root_inconsistent_with_pinned_field"
        pestov_state = "no_accessible_positive_branch"
        current_A = 0.0
        current_density_A_cm2 = 0.0
        activity_Hz_cm2 = 0.0
        pestov_field = E0
        pestov_positive_branch = False

    return {
        "gamma_eff": p.gamma_eff,
        "nominal_field_kV_cm": E0,
        "nominal_q_pC": q0_pC,
        "nominal_reproduction_number": R0,
        "gamma_eff_for_nominal_criticality": gamma_for_criticality_at_field(E0, p),
        "critical_charge_pC": critical_charge_pC(p),
        "predicted_critical_field_kV_cm": Ecrit,
        "metal_state": metal_state,
        "metal_zero_activity_stable": bool(R0 < 1.0),
        "metal_finite_nonzero_stationary_branch": False,
        "pestov_state": pestov_state,
        "pestov_positive_branch": pestov_positive_branch,
        "pestov_stationary_field_kV_cm": pestov_field,
        "pestov_local_plate_resistance_ohm": p.local_plate_resistance_ohm,
        "pestov_stationary_gap_current_A": current_A,
        "pestov_stationary_current_density_A_cm2": current_density_A_cm2,
        "pestov_stationary_activity_Hz_cm2": activity_Hz_cm2,
    }
