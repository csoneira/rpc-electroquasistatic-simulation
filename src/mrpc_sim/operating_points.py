from __future__ import annotations

"""Named operating-point metadata shared by simulation frontends.

This module contains no solver or model construction. It is intentionally
neutral so the canonical 2D simulator and the retained 1D reference runner can
share case names, end times, and default snapshot times without depending on
one another's execution code.
"""


def case_definitions(cfg: dict) -> dict[str, tuple[str, float, float]]:
    """Return named ``(label, rho_ohm_cm, rate_hz_cm2)`` operating points."""

    electrical = cfg["electrical"]
    avalanche = cfg["avalanche"]
    return {
        "lowR_cos": (
            "Low-R + cosmic",
            float(electrical["rho_low_ohm_cm"]),
            float(avalanche["rate_cosmic_Hz_cm2"]),
        ),
        "lowR_hi": (
            "Low-R + 10 kHz/cm²",
            float(electrical["rho_low_ohm_cm"]),
            float(avalanche["rate_high_Hz_cm2"]),
        ),
        "highR_cos": (
            "Float glass + cosmic",
            float(electrical["rho_high_ohm_cm"]),
            float(avalanche["rate_cosmic_Hz_cm2"]),
        ),
        "highR_hi": (
            "Float glass + 10 kHz/cm²",
            float(electrical["rho_high_ohm_cm"]),
            float(avalanche["rate_high_Hz_cm2"]),
        ),
    }


def default_snapshot_times(end_time_s: float) -> list[float]:
    """Standard solved checkpoints used by explicit time-evolution analyses."""

    candidates = [
        0.0,
        0.01,
        0.1,
        1.0,
        10.0,
        100.0,
        300.0,
        1000.0,
        3000.0,
        10000.0,
        20000.0,
        30000.0,
        50000.0,
    ]
    return sorted({t for t in candidates if t <= end_time_s} | {float(end_time_s)})


def case_end_time(cfg: dict, case: str) -> float:
    """Return the configured physical end time for one named operating point."""

    simulation = cfg["simulation"]
    overrides = simulation.get("case_end_times_s", {})
    if case in overrides:
        return float(overrides[case])
    key = "cosmic_end_s" if case.endswith("cos") else "high_rate_end_s"
    return float(simulation[key])
