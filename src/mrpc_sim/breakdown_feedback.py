from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.integrate import solve_ivp

from .physics import EPS0


@dataclass(frozen=True)
class BreakdownFeedbackParameters:
    """Parameters for the local PPC/Pestov discharge-feedback validation.

    This is deliberately a reduced mechanism test. It adds one dynamical gas-
    discharge state on top of the local EQS/RC feedback so that the metallic
    limit can enter a self-sustaining discharge state while a resistive plate
    can quench it by reducing the local gap field.
    """

    gap_m: float = 0.1e-3
    patch_area_m2: float = 1.0e-6
    voltage_V: float = 1200.0
    resistive_rho_ohm_cm: float = 1.0e9
    resistive_plate_thickness_m: float = 1.0e-3
    feedback_threshold_kV_cm: float = 100.0
    feedback_scale_kV_cm: float = 10.0
    feedback_time_s: float = 5.0e-9
    discharge_current_ceiling_A: float = 20.0e-3
    seed_current_A: float = 1.0e-9
    end_time_s: float = 200.0e-9
    samples: int = 2001

    @property
    def gap_capacitance_F(self) -> float:
        return EPS0 * self.patch_area_m2 / self.gap_m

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

    @property
    def recharge_time_constant_s(self) -> float:
        return self.local_plate_resistance_ohm * self.gap_capacitance_F

    @property
    def nominal_field_kV_cm(self) -> float:
        return self.voltage_V / self.gap_m / 1e5


def _growth_rate_s_inv(E_kV_cm: float, p: BreakdownFeedbackParameters) -> float:
    return (
        (E_kV_cm - p.feedback_threshold_kV_cm)
        / p.feedback_scale_kV_cm
        / p.feedback_time_s
    )


def _discharge_current_derivative_A_s(
    current_A: float,
    E_kV_cm: float,
    p: BreakdownFeedbackParameters,
) -> float:
    rate = _growth_rate_s_inv(E_kV_cm, p)
    if rate >= 0.0:
        return rate * current_A * (1.0 - current_A / p.discharge_current_ceiling_A)
    return rate * current_A


def simulate_breakdown_feedback(
    p: BreakdownFeedbackParameters | None = None,
) -> pd.DataFrame:
    """Simulate metallic PPC and Pestov-like resistive limits side by side.

    Metallic PPC
    ------------
    Ideal conducting electrodes pin the gap voltage. Above the selected
    feedback threshold, the discharge-current state therefore grows until it
    reaches the explicit discharge-regime ceiling.

    Pestov-like resistive counter
    -----------------------------
    A local resistive plate couples the gap current back onto the local field:

        C_gap dV_gap/dt = (V_HV - V_gap)/R_plate - I_gap.

    When the discharge removes charge faster than the HV source can replenish
    it through R_plate, the gap field drops. Once the field falls below the
    feedback threshold, the discharge current decays.

    The current ceiling is a numerical/phenomenological marker of entry into a
    discharge state. It is not intended as a quantitative spark-current model.
    """

    p = BreakdownFeedbackParameters() if p is None else p
    if p.gap_m <= 0.0 or p.patch_area_m2 <= 0.0:
        raise ValueError("gap_m and patch_area_m2 must be positive")
    if p.feedback_scale_kV_cm <= 0.0 or p.feedback_time_s <= 0.0:
        raise ValueError("feedback scale and time must be positive")
    if p.discharge_current_ceiling_A <= 0.0 or p.seed_current_A <= 0.0:
        raise ValueError("current ceiling and seed current must be positive")
    if p.samples < 2 or p.end_time_s <= 0.0:
        raise ValueError("samples must be >=2 and end_time_s must be positive")

    t_eval = np.linspace(0.0, p.end_time_s, p.samples)

    def rhs_metal(_t, y):
        current = float(y[0])
        return [
            _discharge_current_derivative_A_s(
                current,
                p.nominal_field_kV_cm,
                p,
            )
        ]

    C = p.gap_capacitance_F
    R = p.local_plate_resistance_ohm

    def rhs_resistive(_t, y):
        V_gap = float(y[0])
        current = float(y[1])
        E = max(V_gap, 0.0) / p.gap_m / 1e5
        dV_dt = (p.voltage_V - V_gap) / (R * C) - current / C
        dI_dt = _discharge_current_derivative_A_s(current, E, p)
        return [dV_dt, dI_dt]

    metal = solve_ivp(
        rhs_metal,
        (0.0, p.end_time_s),
        [p.seed_current_A],
        method="Radau",
        t_eval=t_eval,
        rtol=1e-9,
        atol=1e-15,
        max_step=min(0.2e-9, p.end_time_s / 100.0),
    )
    resistive = solve_ivp(
        rhs_resistive,
        (0.0, p.end_time_s),
        [p.voltage_V, p.seed_current_A],
        method="Radau",
        t_eval=t_eval,
        rtol=1e-9,
        atol=[1e-8, 1e-15],
        max_step=min(0.2e-9, p.end_time_s / 100.0),
    )
    if not metal.success:
        raise RuntimeError(f"metallic feedback integration failed: {metal.message}")
    if not resistive.success:
        raise RuntimeError(f"resistive feedback integration failed: {resistive.message}")

    metal_I = metal.y[0]
    resistive_V = resistive.y[0]
    resistive_I = resistive.y[1]
    resistive_E = resistive_V / p.gap_m / 1e5
    resistive_supply_I = (p.voltage_V - resistive_V) / R

    return pd.DataFrame(
        {
            "time_s": t_eval,
            "time_ns": t_eval * 1e9,
            "metal_gap_current_A": metal_I,
            "pestov_gap_current_A": resistive_I,
            "pestov_HV_supply_current_A": resistive_supply_I,
            "metal_gap_field_kV_cm": np.full_like(t_eval, p.nominal_field_kV_cm),
            "pestov_gap_field_kV_cm": resistive_E,
        }
    )


def summarize_breakdown_feedback(
    data: pd.DataFrame,
    p: BreakdownFeedbackParameters | None = None,
) -> dict[str, float]:
    p = BreakdownFeedbackParameters() if p is None else p
    peak_index = int(data["pestov_gap_current_A"].to_numpy().argmax())
    peak = data.iloc[peak_index]
    return {
        "gap_mm": p.gap_m * 1e3,
        "local_patch_mm2": p.patch_area_m2 * 1e6,
        "V_HV_V": p.voltage_V,
        "nominal_E_kV_cm": p.nominal_field_kV_cm,
        "pestov_rho_ohm_cm": p.resistive_rho_ohm_cm,
        "pestov_R_local_ohm": p.local_plate_resistance_ohm,
        "gap_C_local_F": p.gap_capacitance_F,
        "recharge_tau_s": p.recharge_time_constant_s,
        "feedback_threshold_kV_cm": p.feedback_threshold_kV_cm,
        "pestov_peak_gap_current_A": float(peak["pestov_gap_current_A"]),
        "pestov_peak_time_ns": float(peak["time_ns"]),
        "pestov_min_E_kV_cm": float(data["pestov_gap_field_kV_cm"].min()),
        "pestov_I_at_end_A": float(data["pestov_gap_current_A"].iloc[-1]),
        "metal_I_at_end_A": float(data["metal_gap_current_A"].iloc[-1]),
        "pestov_max_supply_current_A": float(data["pestov_HV_supply_current_A"].max()),
    }
