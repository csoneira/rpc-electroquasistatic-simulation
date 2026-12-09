#!/usr/bin/env python3
"""Run the nine dedicated HADES points with archived, matched endpoint seeds."""
import argparse
import csv
from dataclasses import replace
import json
from pathlib import Path
from time import perf_counter

import numpy as np

from mrpc_analysis.shared.hv_coating_profile import top_hv_coating_profile
from mrpc_analysis.shared.metrics import _source_weights
from mrpc_sim.proposal.plan import build_proposal_plan
from mrpc_sim.shared.payload_integrity import sha256_file
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import (
    execute_point,
)
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import (
    SplitEQSSolver, SplitVoltageState, interpolate_split_states,
)
from mrpc_sim.stage1_run.step_2_eqs_evolution.terminal_reactions import TerminalReactionOperator
from mrpc_sim.storage.result_store import load_final_state_seed, save_point_result

ROOT = Path(__file__).resolve().parents[2]


def archived_seed(point, row):
    seeds = []
    for side in ("lower", "upper"):
        path = ROOT / "results" / row[f"{side}_source_manifest"].split("/results/", 1)[1]
        if sha256_file(path) != row[f"{side}_source_manifest_sha256"]:
            raise ValueError(f"source manifest checksum mismatch: {path}")
        source = json.loads(path.read_text())["point"]
        # The baseline and extension use different labels for the same WORLD.
        cfg = {**point.cfg, "world": {**point.cfg["world"],
                                     "world_id": source["cfg"]["world"]["world_id"]}}
        endpoint = replace(point, cfg=cfg, rate_hz_cm2=float(row[f"{side}_rate_Hz_cm2"]))
        seeds.append(load_final_state_seed(path.parent, endpoint))
    low, high = seeds
    axes = {key: low[key] for key in ("x_nodes_m", "z_nodes_m")}
    for key in axes:
        np.testing.assert_array_equal(low[key], high[key])
    weight = np.log(70 / 10) / np.log(100 / 10)
    if "split_state" in low or "split_state" in high:
        lower = low.get("split_state") or SplitVoltageState.from_reference(low["potential_V"])
        upper = high.get("split_state") or SplitVoltageState.from_reference(high["potential_V"])
        voltage = interpolate_split_states(lower, upper, weight)
    else:
        voltage = (1 - weight) * low["potential_V"] + weight * high["potential_V"]
    sources = [dict(seed["provenance"]["source_points"][0], weight=w)
               for seed, w in zip(seeds, (1 - weight, weight))]
    return voltage, axes, {
        "method": "log_rate_interpolation", "source_points": sources,
        "potential_representation": "split" if isinstance(voltage, SplitVoltageState) else "absolute",
    }


def summarize(result, archived, elapsed):
    m = result.model
    state = SplitVoltageState(result.potential_reference_V, result.potential_correction_V)
    # The coating average is linear. Evaluate the nominal-referenced drop
    # without subtracting a rounded absolute voltage from nominal HV.
    nominal = float(m._nominal_fixed_V.max())
    _, reference_drop = top_hv_coating_profile(
        result.spec.cfg, m.x, m.z, (nominal - state.reference_V).reshape(m.nz, m.nx),
    )
    _, correction = top_hv_coating_profile(
        result.spec.cfg, m.x, m.z, state.correction_V.reshape(m.nz, m.nx),
    )
    coating_drop = reference_drop - correction
    solver = SplitEQSSolver(m)
    fields = solver.fields(state)
    dep = m.deposition_from_gap_fields(fields)
    cond, deposited = TerminalReactionOperator(m).stationary_terms(
        state, deposition_current_A=dep.current_A,
    )
    terminal = cond - deposited
    weights = _source_weights(m, fields.shape)
    mean = float(np.average(np.abs(fields), weights=weights))
    # The primitive history is a rounded display view, not a stability
    # certificate. Preserve the solver's actual stop reason independently.
    peak = float(coating_drop.max())
    return {
        "point_id": result.spec.point_id,
        "sheet_resistance_ohm_square": archived["surface_resistivity_ohm_square"],
        "absolute_coating_drop_V": peak,
        "coating_span_V": float(np.ptp(coating_drop)),
        "interpolated_drop_V": float(archived["peak_drop_V"]),
        "difference_from_interpolation_V": peak - float(archived["peak_drop_V"]),
        "mean_effective_gap_field_V_m": mean,
        "minimum_effective_gap_field_V_m": float(np.min(np.abs(fields[weights > 0]))),
        "area_weighted_reduction_from_nominal_percent": 100 * (1 - mean / m.E0),
        "last_10s_potential_excursion_V": None,
        "last_10s_potential_excursion_status": "unavailable_rounded_split_history",
        "deposited_current_A": float(np.abs(dep.current_A).sum() / 2),
        "bottom_terminal_A": float(terminal[0]),
        "top_terminal_A": float(terminal[1]),
        "net_terminal_A": float(terminal.sum()),
        "net_deposition_A": float(dep.current_A.sum()),
        "free_current_residual_inf_A": solver.stationary_residual_inf_A(state),
        "stop_reason": result.stop_reason,
        "end_time_s": result.end_time_s,
        "supersteps": result.supersteps,
        "nodes": m.N,
        "execution_wall_s": elapsed,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    plan = build_proposal_plan(ROOT / "configs/specific/proposals",
                               "lip_monogap_rpc_2d_hades_70", dimensions={"2D"})
    with (ROOT / "results/hades_reference_70_hz_cm2/reference_rate_summary.csv").open() as stream:
        archived = {(r["setup_id"], float(r["surface_resistivity_ohm_square"])): r
                    for r in csv.DictReader(stream)}
    with (args.output / "comparison.csv").open("w", newline="") as stream:
        writer = None
        for point in plan.region.points:
            model = point.cfg["geometry3d"]["electrode_model"]
            row = archived[point.point_id.split("__p")[0], model["surface_resistivity_ohm_square"]]
            voltage, axes, provenance = archived_seed(point, row)
            started = perf_counter()
            result = execute_point(
                point, plan.stop_policy, recording_policy=plan.recording_policy,
                initial_potential_V=voltage, initial_mesh_nodes=axes,
                initial_state_source="archived_bracket_seed", initial_seed_provenance=provenance,
            )
            elapsed = perf_counter() - started
            save_point_result(result, args.output / "points" / point.point_id)
            summary = summarize(result, row, elapsed)
            if writer is None:
                writer = csv.DictWriter(stream, fieldnames=list(summary))
                writer.writeheader()
            writer.writerow(summary)
            stream.flush()
            print(point.point_id, result.stop_reason, flush=True)
            if not result.completed or result.stop_reason != "equilibrium_reached":
                raise RuntimeError(f"{point.point_id} did not reach equilibrium")


if __name__ == "__main__":
    main()
