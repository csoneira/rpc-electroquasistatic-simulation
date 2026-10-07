#!/usr/bin/env python3
from __future__ import annotations

"""Relative rate-capability validations with the canonical EQS machinery.

The two studies are intentionally controlled electrical tests:

* Liu et al. 2019: normal six-gap float glass, inner-low-resistivity six-gap,
  and all-low-resistivity six-gap chambers.
* Zhu et al. 2013/2014: 0.70, 0.50 and 0.35 mm float-glass electrodes.

Every variant uses the same transferred Lippmann-Riegler q(E,gap) LUT. This is
therefore a test of the EQS resistance/thickness mechanism, not a claim that the
Riegler microscopic gas-response model is quantitatively valid for the gases in
either external experiment. No efficiency model is fitted.

The compact comparison statistics are Phi_E95, Phi_E90 and Phi_E80: the fluxes
at which the stationary median effective gas field reaches 0.95, 0.90 and 0.80
of its zero-rate value. Full field, voltage-drop, deposited-charge and terminal-
current curves are retained as first-class outputs so no conclusion depends on
one threshold alone.
"""

from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))

from mrpc_sim.hv_reaction import backward_euler_reaction, direct_boundary_flux_reaction
from mrpc_sim.lippmann_riegler_lut import DEFAULT_LOW_FIELD_TURNOFF_WIDTH_KV_CM
from mrpc_sim.rate_loading import deposited_charge_per_event_C
from mrpc_sim.validation_layered_stack import (
    LayeredGlassRPC2DNodalTemporal,
    layered_stack_z_nodes_m,
    stack_resistance_area_ohm_cm2,
)

OUT = REPO / "results" / "validation" / "more_rate_capability"
LUT_PRESSURE_MBAR = 1013.0

# These tests isolate event-driven rate loading. Passive gas leakage is
# deliberately disabled; it is a separate constitutive effect and would obscure
# the resistance-area scaling being tested here.
SIGMA_GAS_S_M = 0.0


def base_config(
    *,
    n_gaps: int,
    gap_mm: float,
    voltage_per_gap_V: float,
    area_cm2: float,
    representative_glass_mm: float,
) -> dict:
    # The production 2D extrusion has unit out-of-plane depth. Choosing x length
    # equal to the physical area in m^2 makes terminal currents area-equivalent.
    area_m2 = float(area_cm2) * 1e-4
    domain_mm = area_m2 * 1e3
    return {
        "geometry": {
            "n_gaps": int(n_gaps),
            "gap_mm": float(gap_mm),
            "glass_thickness_mm": float(representative_glass_mm),
            "domain_mm": float(domain_mm),
            "spacer_width_mm": 0.01,
            "aligned_offset_mm": 1000.0,
            "stagger_offsets_mm": [1000.0] * int(n_gaps),
        },
        "electrical": {
            "epsilon_r_glass": 7.0,
            "epsilon_r_gas": 1.0,
            "epsilon_r_spacer": 3.0,
            "sigma_gas_S_m": SIGMA_GAS_S_M,
            "sigma_spacer_S_m": 0.0,
            "voltage_per_gap_V": float(voltage_per_gap_V),
        },
        "temporal2d": {"fishing_line_diameter_mm": float(gap_mm)},
        "rate_loading": {
            "deposited_charge_model": "lippmann_riegler_qEg_lut",
            "lippmann_riegler_qEg_lut": {
                "pressure_mbar": LUT_PRESSURE_MBAR,
                "low_field_turnoff_width_kV_cm": DEFAULT_LOW_FIELD_TURNOFF_WIDTH_KV_CM,
                "derivative_step_kV_cm": 1e-3,
            },
        },
        "avalanche": {},
    }


def build_model(spec: dict, flux_Hz_cm2: float) -> LayeredGlassRPC2DNodalTemporal:
    cfg = base_config(
        n_gaps=spec["n_gaps"],
        gap_mm=spec["gap_mm"],
        voltage_per_gap_V=spec["voltage_per_gap_V"],
        area_cm2=spec["area_cm2"],
        representative_glass_mm=spec["plate_thicknesses_mm"][0],
    )
    x = np.array([0.0, cfg["geometry"]["domain_mm"] * 1e-3], dtype=float)
    z = layered_stack_z_nodes_m(spec["plate_thicknesses_mm"], spec["gap_mm"])
    return LayeredGlassRPC2DNodalTemporal(
        x,
        z,
        layout="aligned",
        spacer_shape="disk",
        plate_thicknesses_mm=spec["plate_thicknesses_mm"],
        plate_rho_ohm_cm=spec["plate_rho_ohm_cm"],
        flux_Hz_cm2=float(flux_Hz_cm2),
        cfg=cfg,
    )


def exact_zero_rate_state(model: LayeredGlassRPC2DNodalTemporal) -> np.ndarray:
    """Planar zero-rate equilibrium for insulating gas and conducting glass.

    With no impressed event current, every glass plate is equipotential and the
    full applied voltage is shared equally by the gas gaps. The validation mesh
    has one element per homogeneous z layer, so each plate potential appears on
    its two bounding z nodes.
    """

    voltage_per_gap = model.V_HV / model.n_gaps
    z_values = np.repeat(
        np.arange(model.n_gaps + 1, dtype=float) * voltage_per_gap,
        2,
    )
    if len(z_values) != model.nz:
        raise RuntimeError("layered validation mesh does not match planar zero-rate state")
    return np.repeat(z_values[:, None], model.nx, axis=1).ravel()


def observables(model: LayeredGlassRPC2DNodalTemporal, V: np.ndarray) -> dict:
    reaction = backward_euler_reaction(model, V, V, 1.0)
    direct = direct_boundary_flux_reaction(model, V, V, 1.0)
    E_abs = np.abs(model.gap_effective_fields(V))
    ratio = E_abs / model.E0
    active = ~model.blocked_columns
    q = deposited_charge_per_event_C(ratio, model.cfg)
    _, j_A_cm2 = model.source_vector(V)

    gap_ratio = np.array(
        [np.mean(ratio[g, ~model.blocked_columns[g]]) for g in range(model.n_gaps)],
        dtype=float,
    )
    actual_gas_voltage_V = float(np.sum(gap_ratio * model.E0 * model.gap))
    area_m2 = float((model.x[-1] - model.x[0]) * model.depth)
    I_plus_A = float(reaction["I_plus_A"])

    row = {
        "mean_E_over_E0": float(np.mean(ratio[active])),
        "median_E_over_E0": float(np.median(ratio[active])),
        "p05_E_over_E0": float(np.quantile(ratio[active], 0.05)),
        "p95_E_over_E0": float(np.quantile(ratio[active], 0.95)),
        "min_E_over_E0": float(np.min(ratio[active])),
        "max_E_over_E0": float(np.max(ratio[active])),
        "std_E_over_E0": float(np.std(ratio[active])),
        "mean_E_kV_cm": float(np.mean(E_abs[active]) / 1e5),
        "mean_q_dep_pC": float(np.mean(q[active]) * 1e12),
        "mean_abs_source_j_nA_cm2": float(np.mean(np.abs(j_A_cm2[active])) * 1e9),
        "stack_glass_voltage_drop_V": float(model.V_HV - actual_gas_voltage_V),
        "I_plus_A": I_plus_A,
        "I_minus_A": float(reaction["I_minus_A"]),
        "reaction_current_density_nA_cm2": float(I_plus_A / area_m2 * 1e5),
        "I_plus_direct_A": float(direct["I_plus_A"]),
        "free_residual_max_A": float(reaction["free_residual_max_A"]),
        "global_residual_sum_A": float(reaction["global_residual_sum_A"]),
    }
    for i, value in enumerate(gap_ratio, start=1):
        row[f"gap{i}_E_over_E0"] = float(value)
    return row


def stationary(
    model: LayeredGlassRPC2DNodalTemporal,
    start: np.ndarray | None = None,
) -> tuple[np.ndarray, dict]:
    """Stationary fixed point through the production implicit Newton path."""

    if start is None:
        start = exact_zero_rate_state(model)

    if model.flux_Hz_cm2 == 0.0:
        V = np.asarray(start, dtype=float).copy()
    else:
        V = model.implicit_step(start, 1e30, tol=1e-9, max_iter=240)
    return V, observables(model, V)


def scan_spec(spec: dict, rates) -> pd.DataFrame:
    rates = np.asarray(sorted(set(float(r) for r in rates)), dtype=float)
    model = build_model(spec, rates[0])
    V = exact_zero_rate_state(model)
    rows = []
    for flux in rates:
        model.flux_Hz_cm2 = float(flux)
        V, row = stationary(model, V)
        rows.append(
            {
                "variant": spec["name"],
                "flux_Hz_cm2": float(flux),
                "E0_kV_cm": float(model.E0 / 1e5),
                "V_HV_V": float(model.V_HV),
                "resistance_area_ohm_cm2": stack_resistance_area_ohm_cm2(
                    spec["plate_thicknesses_mm"], spec["plate_rho_ohm_cm"]
                ),
                **row,
            }
        )
    return pd.DataFrame(rows)


def threshold_flux(df: pd.DataFrame, target: float) -> float:
    d = df[df.flux_Hz_cm2 > 0.0].sort_values("flux_Hz_cm2")
    x = d.flux_Hz_cm2.to_numpy(float)
    y = d.median_E_over_E0.to_numpy(float)
    hit = np.flatnonzero(y <= float(target))
    if not len(hit):
        return float("nan")
    i = int(hit[0])
    if i == 0:
        return float(x[0])
    x0, x1 = np.log10(x[i - 1]), np.log10(x[i])
    y0, y1 = y[i - 1], y[i]
    if np.isclose(y1, y0):
        return float(x[i])
    w = (float(target) - y0) / (y1 - y0)
    return float(10.0 ** (x0 + w * (x1 - x0)))


def metrics_table(scans: pd.DataFrame, specs: list[dict]) -> pd.DataFrame:
    rows = []
    by_name = {s["name"]: s for s in specs}
    for name, df in scans.groupby("variant", sort=False):
        spec = by_name[name]
        rows.append(
            {
                "variant": name,
                "resistance_area_ohm_cm2": stack_resistance_area_ohm_cm2(
                    spec["plate_thicknesses_mm"], spec["plate_rho_ohm_cm"]
                ),
                "Phi_E95_Hz_cm2": threshold_flux(df, 0.95),
                "Phi_E90_Hz_cm2": threshold_flux(df, 0.90),
                "Phi_E80_Hz_cm2": threshold_flux(df, 0.80),
            }
        )
    return pd.DataFrame(rows)


def validate_numerics(scans: pd.DataFrame, label: str) -> None:
    plus = scans.I_plus_A.to_numpy(float)
    minus = scans.I_minus_A.to_numpy(float)
    direct = scans.I_plus_direct_A.to_numpy(float)
    scale = np.maximum.reduce(
        [np.abs(plus), np.abs(minus), np.full_like(plus, 1e-12)]
    )
    if np.any(np.abs(plus + minus) > 1e-12 + 1e-7 * scale):
        raise RuntimeError(f"{label}: terminal-current conservation failed")
    if np.any(np.abs(plus - direct) > 1e-12 + 1e-7 * scale):
        raise RuntimeError(f"{label}: reaction/direct boundary current mismatch")
    if float(scans.free_residual_max_A.max()) > 1e-9:
        raise RuntimeError(f"{label}: free-node stationary residual is too large")


def validate_order(metrics: pd.DataFrame, expected_order: list[str], label: str) -> None:
    values = (
        metrics.set_index("variant")
        .loc[expected_order, "Phi_E95_Hz_cm2"]
        .to_numpy(float)
    )
    if not np.isfinite(values).all():
        raise RuntimeError(f"{label}: Phi_E95 was not crossed inside the scan range")
    if not np.all(np.diff(values) > 0.0):
        raise RuntimeError(f"{label}: expected Phi_E95 ordering was not reproduced: {values}")


def plot_family(scans: pd.DataFrame, prefix: str, title: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(8.2, 5.6))
    for name, d in scans.groupby("variant", sort=False):
        d = d[d.flux_Hz_cm2 > 0]
        line, = ax.plot(d.flux_Hz_cm2, d.median_E_over_E0, label=name)
        ax.fill_between(
            d.flux_Hz_cm2,
            d.min_E_over_E0,
            d.max_E_over_E0,
            alpha=0.12,
            color=line.get_color(),
        )
    for level in (0.95, 0.90, 0.80):
        ax.axhline(level, linestyle=":", linewidth=1.0)
    ax.set_xscale("log")
    ax.set_xlabel("Incident flux [Hz/cm²]")
    ax.set_ylabel("Effective gap field / E0")
    ax.set_title(title)
    ax.grid(True, which="both", alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUT / f"{prefix}_field_vs_flux.png", dpi=180)
    fig.savefig(OUT / f"{prefix}_field_vs_flux.svg")
    plt.close(fig)

    plots = [
        ("stack_glass_voltage_drop_V", "Total voltage drop across glass stack [V]", "voltage_drop"),
        ("mean_q_dep_pC", "Mean q_dep [pC / incident particle / gap]", "qdep"),
        ("reaction_current_density_nA_cm2", "|HV reaction current density| [nA/cm²]", "current"),
    ]
    for column, ylabel, suffix in plots:
        fig, ax = plt.subplots(figsize=(8.2, 5.6))
        for name, d in scans.groupby("variant", sort=False):
            d = d[d.flux_Hz_cm2 > 0]
            values = np.abs(d[column]) if column == "reaction_current_density_nA_cm2" else d[column]
            ax.plot(d.flux_Hz_cm2, values, label=name)
        ax.set_xscale("log")
        if column == "reaction_current_density_nA_cm2":
            ax.set_yscale("log")
        ax.set_xlabel("Incident flux [Hz/cm²]")
        ax.set_ylabel(ylabel)
        ax.set_title(title + " — " + suffix.replace("_", " "))
        ax.grid(True, which="both", alpha=0.3)
        ax.legend()
        fig.tight_layout()
        fig.savefig(OUT / f"{prefix}_{suffix}_vs_flux.png", dpi=180)
        fig.savefig(OUT / f"{prefix}_{suffix}_vs_flux.svg")
        plt.close(fig)


def run_liu() -> tuple[pd.DataFrame, pd.DataFrame]:
    high_rho = 1.9e12
    low_rho = 3.8e10
    specs = [
        {
            "name": "normal_6gap_float",
            "n_gaps": 6,
            "gap_mm": 0.22,
            "voltage_per_gap_V": 2600.0,
            "area_cm2": 18.0 * 18.0,
            "plate_thicknesses_mm": [0.28] * 7,
            "plate_rho_ohm_cm": [high_rho] * 7,
        },
        {
            "name": "inner_lowR_6gap",
            "n_gaps": 6,
            "gap_mm": 0.22,
            "voltage_per_gap_V": 2600.0,
            "area_cm2": 18.0 * 18.0,
            "plate_thicknesses_mm": [0.28] + [0.40] * 5 + [0.28],
            "plate_rho_ohm_cm": [high_rho] + [low_rho] * 5 + [high_rho],
        },
        {
            "name": "all_lowR_6gap",
            "n_gaps": 6,
            "gap_mm": 0.22,
            "voltage_per_gap_V": 2600.0,
            "area_cm2": 5.0 * 6.0,
            "plate_thicknesses_mm": [0.40] * 7,
            "plate_rho_ohm_cm": [low_rho] * 7,
        },
    ]
    rates = np.unique(np.r_[0.0, np.geomspace(10.0, 1.0e6, 111)])
    scans = pd.concat([scan_spec(s, rates) for s in specs], ignore_index=True)
    validate_numerics(scans, "Liu 2019")
    metrics = metrics_table(scans, specs)
    validate_order(
        metrics,
        ["normal_6gap_float", "inner_lowR_6gap", "all_lowR_6gap"],
        "Liu 2019",
    )

    m = metrics.set_index("variant")
    normal_ra = float(m.loc["normal_6gap_float", "resistance_area_ohm_cm2"])
    mixed_ra = float(m.loc["inner_lowR_6gap", "resistance_area_ohm_cm2"])
    normal_phi = float(m.loc["normal_6gap_float", "Phi_E95_Hz_cm2"])
    all_low_phi = float(m.loc["all_lowR_6gap", "Phi_E95_Hz_cm2"])
    metrics["relative_to_normal_Phi_E95"] = metrics.Phi_E95_Hz_cm2 / normal_phi
    metrics["inverse_RA_prediction_relative_to_normal"] = (
        normal_ra / metrics.resistance_area_ohm_cm2
    )
    metrics["author_simplified_prediction_inner_lowR"] = np.nan
    metrics.loc[
        metrics.variant == "inner_lowR_6gap",
        "author_simplified_prediction_inner_lowR",
    ] = 3.5
    metrics["source_efficiency_based_relative_rate"] = np.nan
    metrics.loc[
        metrics.variant == "inner_lowR_6gap",
        "source_efficiency_based_relative_rate",
    ] = 30.0 / 11.0
    metrics["notes"] = ""
    metrics.loc[metrics.variant == "inner_lowR_6gap", "notes"] = (
        "Liu gives 7/2=3.5 after neglecting finite inner-low-R resistance; "
        f"reported 21 C rho and actual thicknesses give RA ratio {normal_ra/mixed_ra:.6g}."
    )
    metrics.loc[metrics.variant == "all_lowR_6gap", "notes"] = (
        f"EQS Phi_E95 ratio to normal is {all_low_phi/normal_phi:.6g}; "
        "Liu reports at least one order of magnitude experimentally."
    )

    OUT.mkdir(parents=True, exist_ok=True)
    scans.to_csv(OUT / "liu_2019_flux_scan.csv", index=False)
    metrics.to_csv(OUT / "liu_2019_metrics.csv", index=False)
    plot_family(scans, "liu_2019", "Liu 2019 six-gap resistance scaling")
    return scans, metrics


def run_zhu() -> tuple[pd.DataFrame, pd.DataFrame]:
    # One electrically representative five-gap stack is solved. The common
    # 100 kV/cm operating point is a controlled comparison convention, not a
    # claim about the source beam-test HV.
    specs = [
        {
            "name": "float_0p70mm",
            "n_gaps": 5,
            "gap_mm": 0.25,
            "voltage_per_gap_V": 2500.0,
            "area_cm2": 20.0 * 12.5,
            "plate_thicknesses_mm": [0.70] * 6,
            "plate_rho_ohm_cm": [4.2e12] * 6,
            "reported_conference_rate": 500.0,
            "reported_progress90_rate": 500.0,
        },
        {
            "name": "float_0p50mm",
            "n_gaps": 5,
            "gap_mm": 0.25,
            "voltage_per_gap_V": 2500.0,
            "area_cm2": 20.0 * 12.5,
            "plate_thicknesses_mm": [0.50] * 6,
            "plate_rho_ohm_cm": [4.3e12] * 6,
            "reported_conference_rate": 750.0,
            "reported_progress90_rate": 1000.0,
        },
        {
            "name": "float_0p35mm",
            "n_gaps": 5,
            "gap_mm": 0.25,
            "voltage_per_gap_V": 2500.0,
            "area_cm2": 20.0 * 12.5,
            "plate_thicknesses_mm": [0.35] * 6,
            "plate_rho_ohm_cm": [4.3e12] * 6,
            "reported_conference_rate": 3200.0,
            "reported_progress90_rate": 3000.0,
        },
    ]
    rates = np.unique(np.r_[0.0, np.geomspace(1.0, 2.0e4, 121)])
    scans = pd.concat([scan_spec(s, rates) for s in specs], ignore_index=True)
    validate_numerics(scans, "Zhu 2013/2014")
    metrics = metrics_table(scans, specs)
    validate_order(
        metrics,
        ["float_0p70mm", "float_0p50mm", "float_0p35mm"],
        "Zhu 2013/2014",
    )

    source = pd.DataFrame(
        {
            "variant": [s["name"] for s in specs],
            "reported_conference_rate_Hz_cm2": [
                s["reported_conference_rate"] for s in specs
            ],
            "reported_progress90_rate_Hz_cm2": [
                s["reported_progress90_rate"] for s in specs
            ],
        }
    )
    metrics = metrics.merge(source, on="variant", how="left")
    ref = metrics.set_index("variant").loc["float_0p70mm"]
    metrics["relative_to_0p70_Phi_E95"] = (
        metrics.Phi_E95_Hz_cm2 / float(ref.Phi_E95_Hz_cm2)
    )
    metrics["inverse_RA_prediction_relative_to_0p70"] = (
        float(ref.resistance_area_ohm_cm2) / metrics.resistance_area_ohm_cm2
    )
    metrics["reported_conference_relative_to_0p70"] = (
        metrics.reported_conference_rate_Hz_cm2
        / float(ref.reported_conference_rate_Hz_cm2)
    )
    metrics["reported_progress90_relative_to_0p70"] = (
        metrics.reported_progress90_rate_Hz_cm2
        / float(ref.reported_progress90_rate_Hz_cm2)
    )

    OUT.mkdir(parents=True, exist_ok=True)
    scans.to_csv(OUT / "zhu_2013_2014_flux_scan.csv", index=False)
    metrics.to_csv(OUT / "zhu_2013_2014_metrics.csv", index=False)
    plot_family(scans, "zhu_2013_2014", "Zhu thin-float-glass thickness scaling")
    return scans, metrics


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    _, liu_metrics = run_liu()
    _, zhu_metrics = run_zhu()

    summary = pd.concat(
        [
            liu_metrics.assign(study="Liu 2019"),
            zhu_metrics.assign(study="Zhu 2013/2014"),
        ],
        ignore_index=True,
        sort=False,
    )
    summary.to_csv(OUT / "rate_capability_summary.csv", index=False)

    print("Liu 2019 metrics")
    print(liu_metrics.to_string(index=False))
    print("\nZhu 2013/2014 metrics")
    print(zhu_metrics.to_string(index=False))
    print(f"\nWrote validation artifacts to {OUT}")


if __name__ == "__main__":
    main()
