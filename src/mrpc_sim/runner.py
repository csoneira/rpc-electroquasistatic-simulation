from __future__ import annotations

from dataclasses import dataclass
import numpy as np
import pandas as pd

from .mesh import build_nonuniform_mesh, build_uniform_mesh
from .model import RPC1DVariableMesh
from .physics import EPS0, reference_deposited_charge_C


@dataclass
class RunResult:
    case: str
    label: str
    layout: str
    model: RPC1DVariableMesh
    V: np.ndarray
    history: pd.DataFrame
    snapshots: dict[float, np.ndarray]
    end_time_s: float


def case_definitions(cfg: dict):
    """Return historical named corners.

    The third tuple value is retained for backward compatibility with older
    plotting/analysis code: it is the nominal current density
    flux * q_reference. Canonical solvers do not use it as an independent
    physical input; they receive flux directly and evaluate
    j = flux * q_dep(E) during the solve.
    """
    e = cfg["electrical"]
    a = cfg["avalanche"]
    q_reference = reference_deposited_charge_C(cfg)
    return {
        "lowR_cos": (
            "Low-R + cosmic",
            float(e["rho_low_ohm_cm"]),
            float(a["rate_cosmic_Hz_cm2"]) * q_reference,
        ),
        "lowR_hi": (
            "Low-R + 10 kHz/cm²",
            float(e["rho_low_ohm_cm"]),
            float(a["rate_high_Hz_cm2"]) * q_reference,
        ),
        "highR_cos": (
            "Float glass + cosmic",
            float(e["rho_high_ohm_cm"]),
            float(a["rate_cosmic_Hz_cm2"]) * q_reference,
        ),
        "highR_hi": (
            "Float glass + 10 kHz/cm²",
            float(e["rho_high_ohm_cm"]),
            float(a["rate_high_Hz_cm2"]) * q_reference,
        ),
    }


def case_rate_hz_cm2(cfg: dict, case: str) -> float:
    """Return the externally imposed uniform incident flux for a named corner.

    The canonical temporal-2D model treats flux as an input. Current density is
    derived later from j = flux * q_dep(E).
    """
    a = cfg["avalanche"]
    if case.endswith("_cos"):
        return float(a["rate_cosmic_Hz_cm2"])
    if case.endswith("_hi"):
        return float(a["rate_high_Hz_cm2"])
    raise KeyError(f"Unknown standard operating corner: {case}")


def choose_dt(t, rho_ohm_m, epsr_glass):
    tau = rho_ohm_m * EPS0 * epsr_glass
    if tau < 0.05:
        if t < 0.05: return 0.002
        if t < 0.2: return 0.005
        if t < 1.0: return 0.02
        if t < 5.0: return 0.05
        if t < 20.0: return 0.2
        if t < 100.0: return 1.0
        return 5.0
    else:
        if t < 0.1: return 0.005
        if t < 1.0: return 0.02
        if t < 5.0: return 0.05
        if t < 20.0: return 0.2
        if t < 100.0: return 0.5
        if t < 300.0: return 2.0
        if t < 1000.0: return 25.0
        if t < 3000.0: return 100.0
        return 250.0


def default_snapshot_times(end_time_s: float) -> list[float]:
    """Solved spatial checkpoints used by explicit time-evolution figures."""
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
    simulation = cfg["simulation"]
    overrides = simulation.get("case_end_times_s", {})
    if case in overrides:
        return float(overrides[case])
    key = "cosmic_end_s" if case.endswith("cos") else "high_rate_end_s"
    return float(simulation[key])


def _build_model(cfg, case, layout, mesh_kind="nonuniform"):
    label, rho_ohm_cm, _ = case_definitions(cfg)[case]
    rate_hz_cm2 = case_rate_hz_cm2(cfg, case)
    rho_ohm_m = rho_ohm_cm / 100.0
    g = cfg["geometry"]
    domain_mm = float(g["domain_mm"])
    center_mm = domain_mm / 2.0
    if layout == "aligned":
        spacer_centers = [center_mm + float(g["aligned_offset_mm"])]
    else:
        spacer_centers = [center_mm + float(v) for v in g["stagger_offsets_mm"]]

    if mesh_kind == "uniform":
        x_edges, _, _ = build_uniform_mesh(domain_mm, float(cfg["mesh"]["fine_dx_mm"]))
    else:
        x_edges, _, _ = build_nonuniform_mesh(domain_mm, np.unique(spacer_centers), cfg["mesh"], float(g["spacer_width_mm"]))

    return label, RPC1DVariableMesh(
        x_edges, layout, rho_ohm_m, rate_hz_cm2, cfg
    )


def run_case(
    cfg: dict,
    case: str,
    layout: str,
    end_time_s: float | None = None,
    mesh_kind="nonuniform",
    checkpoints=None,
    progress=None,
):
    if progress is not None:
        progress(0.0)
    label, model = _build_model(cfg, case, layout, mesh_kind)
    if end_time_s is None:
        end_time_s = case_end_time(cfg, case)
    checkpoints = sorted(
        set(
            [0.0, end_time_s]
            + list(
                default_snapshot_times(end_time_s)
                if checkpoints is None
                else checkpoints
            )
        )
    )
    V = model.initial_state()
    rows = []
    snapshots = {0.0: V.copy()}
    t = 0.0
    next_cp = 0

    def record(time_s):
        E = np.abs(model.all_gap_fields(V)) / 1e5
        active = ~model.spacer_mask
        _, J = model.source_vector(V)
        rows.append({
            "time_s": time_s,
            "mean_active_E_kVcm": float(np.mean(E[active])),
            "median_active_E_kVcm": float(np.median(E[active])),
            "std_active_E_kVcm": float(np.std(E[active])),
            "min_active_E_kVcm": float(np.min(E[active])),
            "max_active_E_kVcm": float(np.max(E[active])),
            "mean_abs_j_nAcm2": float(np.mean(np.abs(J[active])) / 1e-9),
        })

    record(0.0)
    next_cp = 1
    while t < end_time_s - 1e-12:
        target = checkpoints[next_cp] if next_cp < len(checkpoints) else end_time_s
        dt = min(choose_dt(t, model.rho, model.epsr_glass), target - t)
        V = model.implicit_step(V, dt)
        t += dt
        record(t)
        if progress is not None:
            progress(t / end_time_s if end_time_s else 1.0)
        if next_cp < len(checkpoints) and t >= checkpoints[next_cp] - 1e-12:
            snapshots[checkpoints[next_cp]] = V.copy()
            next_cp += 1
    return RunResult(
        case,
        label,
        layout,
        model,
        V,
        pd.DataFrame(rows),
        snapshots,
        end_time_s,
    )


def run_four_corners(cfg: dict, mesh_kind="nonuniform", progress=None):
    out = {}
    total_runs = len(case_definitions(cfg)) * 2
    completed = 0
    for case in case_definitions(cfg):
        out[case] = {}
        for layout in ("staggered", "aligned"):
            label = f"{case}/{layout}"

            def report(fraction, base=completed, current_label=label):
                if progress is not None:
                    progress((base + fraction) / total_runs, current_label)

            out[case][layout] = run_case(
                cfg, case, layout, mesh_kind=mesh_kind, progress=report
            )
            completed += 1
    return out
