"""Bounded before/after scientific equivalence harness (RPC-077).

Run the same external copy against each pinned checkout. No production output
paths, source edits, numerical tuning or provenance bypass. Compare values,
not compressed archive bytes or runtime metadata.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import sys

import numpy as np


def write_json(path, value):
    path.write_text(json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n",
                    encoding="utf-8")


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


# Match the existing integration-loop endpoint resolution, not the looser
# FixedTimeStop completion flag tolerance. Cross-version times remain exact.
ENDPOINT_ATOL_S = 1e-12


def require_endpoint(completed, stop_reason, actual, requested):
    if (not completed or stop_reason != "fixed_time_reached"
            or not math.isfinite(actual)
            or abs(actual - requested) > ENDPOINT_ATOL_S):
        raise AssertionError(
            f"fixed-time endpoint not reached: completed={completed}, "
            f"stop_reason={stop_reason!r}, actual={actual!r}, "
            f"requested={requested!r}, difference={actual-requested!r}"
        )


def capture(root, output, expected_digest):
    import mrpc_sim
    import mrpc_analysis
    from mrpc_sim.shared.resources import project_configs_root
    from mrpc_sim.storage.timing_log import simulation_code_digest
    from mrpc_sim.backends.serialization import jsonable
    from mrpc_sim.shared.operations import OperationEvent, OperationSchedule
    from mrpc_sim.shared.recording import RecordingPolicy
    from mrpc_sim.shared.run_contracts import FixedTimeStop
    from mrpc_sim.shared.payload_integrity import verify_point_payloads
    from mrpc_sim.proposal.plan import build_proposal_plan
    from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import execute_point
    from mrpc_sim.storage.result_store import save_point_result
    from mrpc_analysis.shared.derived_point import derive_point_outputs

    assert all(Path(m.__file__).resolve().is_relative_to(root / "software/src")
               for m in (mrpc_sim, mrpc_analysis))
    assert Path(project_configs_root()).resolve() == root / "configs"
    assert simulation_code_digest() == expected_digest
    sys.path.insert(0, str(root / "software/tests"))
    from test_planar_eqs_verification import planar_spec

    cases = []
    end = 4e-4
    schedule = OperationSchedule((
        OperationEvent(1e-4, hv_scale=0.9),
        OperationEvent(3e-4, flux_scale=0.5),
    ))
    for dimension in ("2D", "3D"):
        for representation in ("absolute", "split"):
            for active in (False, True):
                point = planar_spec(dimension, 2, active=active)
                temporal = point.cfg[f"temporal{dimension.lower()}"]
                temporal["newton"] = {"potential_representation": representation}
                temporal["adaptive_time"] = dict(dt_initial_s=1e-4, dt_min_s=1e-4, dt_max_s=1e-4)
                cases.append((f"planar-{dimension}-{representation}-{'active' if active else 'passive'}",
                              point, end, schedule))
        point = planar_spec(dimension, 2, active=True)
        temporal = point.cfg[f"temporal{dimension.lower()}"]
        temporal["newton"] = {
            "linear_solver": "gmres" if dimension == "2D" else "base_preconditioned_gmres",
            "capacitance_solver": "jacobi_cg",
        }
        temporal["adaptive_time"] = dict(dt_initial_s=1e-4, dt_min_s=1e-4, dt_max_s=1e-4)
        cases.append((f"planar-{dimension}-iterative-active", point, end, schedule))

    proposals = root / "configs/specific/proposals"
    direct = build_proposal_plan(proposals, "abbrescia_alice_direct_electrode")
    assert len(direct.region.points) == 2
    # Short constant-HV nominal-flux diagnostic, not the native full switching program.
    cases.append(("native-2D-direct-anchor", direct.region.points[0], 0.004, None))
    passive = build_proposal_plan(proposals, "microgap_potential_mesh_benchmark_3d",
                                 abstract_experiment_ids={"middle_3d"}, dimensions={"3D"})
    assert len(passive.region.points) == 1
    assert passive.region.points[0].point_id == "middle_3d__p0001"
    cases.append(("native-3D-central-line", passive.region.points[0], 0.004, None))
    assert len(cases) == 12

    output.mkdir()
    write_json(output / "environment.json", {
        "python": sys.version, "interpreter": sys.executable, "numpy": np.__version__,
        "simulation_input_digest": expected_digest,
        "sim": mrpc_sim.__file__, "analysis": mrpc_analysis.__file__,
        "fixture_sha256": sha256(root / "software/tests/test_planar_eqs_verification.py"),
    })
    for name, point, horizon, operations in cases:
        print("START", name, flush=True)
        case = output / name
        case.mkdir()
        events = []
        policy = RecordingPolicy(
            record_potential_history=True, record_terminal_reaction_history=True,
            snapshot_times_s=(0., horizon),
        )
        try:
            result = execute_point(point, FixedTimeStop(horizon), recording_policy=policy,
                                   operation_schedule=operations, timing_callback=events.append)
        finally:
            # Preserve the trajectory diagnostics even when execution raises.
            (case / "timing_events.json").write_text(
                json.dumps(jsonable(events), sort_keys=True, indent=2, default=str) + "\n",
                encoding="utf-8")
        completion = {
            "completed": bool(result.completed), "stop_reason": result.stop_reason,
            "requested_end_time_s": horizon, "actual_end_time_s": result.end_time_s,
            "endpoint_difference_s": result.end_time_s - horizon,
            "supersteps": result.supersteps, "nodes": result.model.N,
            "applied_operation_events": list(result.applied_operation_events),
            "attempts": sum(e["event"] == "solver_attempt" for e in events),
        }
        write_json(case / "completion.json", jsonable(completion))
        print("COMPLETION", name, json.dumps(jsonable(completion), sort_keys=True), flush=True)
        require_endpoint(result.completed, result.stop_reason, result.end_time_s, horizon)
        assert result.supersteps > 0 and result.potential_history_V is not None
        assert np.all(np.isfinite(result.V))
        assert np.array_equal(result.V[result.model.fixed_idx], result.model.fixed_V)
        raw = case / "run" / "points" / point.point_id
        save_point_result(result, raw)
        manifest = json.loads((raw / "manifest.json").read_text())
        assert manifest["simulation_input_digest"] == expected_digest
        assert manifest["schema_version"] == 3
        verify_point_payloads(raw, manifest)
        before = {p.name: sha256(p) for p in raw.iterdir() if p.is_file()}

        operators = {"fixed_idx": np.asarray(result.model.fixed_idx),
                     "free_idx": np.asarray(result.model.free_idx),
                     "fixed_V": np.asarray(result.model.fixed_V)}
        for label in ("C", "G"):
            matrix = getattr(result.model, label).tocsr(copy=True)
            matrix.sum_duplicates()
            matrix.sort_indices()
            operators.update({f"{label}_shape": np.array(matrix.shape),
                              f"{label}_indptr": matrix.indptr,
                              f"{label}_indices": matrix.indices,
                              f"{label}_data": matrix.data})
        np.savez_compressed(case / "operators.npz", **operators)

        # Select physical metrics shared by the two versions. Do not compare
        # stale last-solve telemetry on flux-only events or execution timings.
        certificates, attempts = [], []
        for event in events:
            kind = event["event"]
            if kind == "solver_attempt":
                attempts.append({k: event[k] for k in (
                    "step_index", "attempt_index", "simulated_time_s", "dt_s", "status")})
            if kind == "initialize_state" or (
                    kind == "operation_update" and event.get("status") == "scheduled"
                    and event.get("simulated_time_s") == 1e-4):
                details = {k: v for k, v in event.get("details", {}).items()
                           if k.startswith(("initial_free_charge_", "hv_jump_",
                                            "realized_hv_jump_"))
                           or k == "initial_refinements"}
                certificates.append({"event": kind, "time_s": event.get("simulated_time_s"),
                                     "details": details})
        assert any(c["event"] == "initialize_state" and
                   "initial_free_charge_certified" in c["details"] for c in certificates)
        if operations is not None:
            assert len(result.applied_operation_events) == 2
            assert any("realized_hv_jump_free_charge_residual_inf_C" in c["details"]
                       for c in certificates)
        assert sum(a["status"] == "accepted" for a in attempts) == result.supersteps
        derived = derive_point_outputs(raw)
        assert before == {p.name: sha256(p) for p in raw.iterdir() if p.is_file()}
        verify_point_payloads(raw, manifest)
        derived_manifest = json.loads((derived / "manifest.json").read_text())
        for file, digest in derived_manifest["derived_payload_sha256"].items():
            assert sha256(derived / file) == digest
        files = [str((raw / f).relative_to(case)) for f in manifest["payload_sha256"]
                 if f.endswith(".npz")]
        files += [str((derived / f).relative_to(case))
                  for f in derived_manifest["derived_payload_sha256"] if f.endswith(".npz")]
        files += ["operators.npz"]
        execution = manifest["execution"]
        write_json(case / "comparison.json", jsonable({
            "point": manifest["point"],
            "completion": completion,
            "execution": {k: execution[k] for k in (
                "completed", "stop_reason", "end_time_s", "supersteps", "recording_policy",
                "operation_schedule", "applied_operation_events", "initial_state_source")},
            "attempts": attempts, "physical_certificates": certificates,
            "analysis_method": derived_manifest["electrical_diagnostic_method"],
            "history_precision": derived_manifest["history_potential_precision"],
            "omitted_split_history_diagnostics": derived_manifest["omitted_split_history_diagnostics"],
            "array_files": sorted(files),
        }))
        print("DONE", name, "nodes", result.model.N, "steps", result.supersteps,
              "attempts", len(attempts), flush=True)
    assert simulation_code_digest() == expected_digest


def compare(before, after, report):
    aenv = json.loads((before / "environment.json").read_text())
    benv = json.loads((after / "environment.json").read_text())
    assert aenv["simulation_input_digest"] != benv["simulation_input_digest"]
    assert {k: v for k, v in aenv.items() if k != "simulation_input_digest"} == {
        k: v for k, v in benv.items() if k != "simulation_input_digest"}
    names = sorted(p.name for p in before.iterdir() if p.is_dir())
    assert len(names) == 12 and names == sorted(p.name for p in after.iterdir() if p.is_dir())
    summaries = {}
    mismatches = []
    for name in names:
        a = json.loads((before / name / "comparison.json").read_text())
        b = json.loads((after / name / "comparison.json").read_text())
        for key in a.keys() | b.keys():
            if a.get(key) != b.get(key):
                mismatches.append({"case": name, "metadata": key})
        arrays = 0
        for file in sorted(set(a["array_files"]) & set(b["array_files"])):
            with np.load(before / name / file, allow_pickle=False) as x, np.load(
                    after / name / file, allow_pickle=False) as y:
                if set(x.files) != set(y.files):
                    mismatches.append({"case": name, "file": file, "keys": [x.files, y.files]})
                for key in sorted(set(x.files) & set(y.files)):
                    u, v = x[key], y[key]
                    same = (u.shape == v.shape and u.dtype == v.dtype and
                            np.array_equal(u, v, equal_nan=np.issubdtype(u.dtype, np.inexact)))
                    arrays += 1
                    if not same:
                        entry = {"case": name, "file": file, "array": key,
                                 "shapes": [u.shape, v.shape], "dtypes": [str(u.dtype), str(v.dtype)]}
                        if (u.shape == v.shape and np.issubdtype(u.dtype, np.number)
                                and np.issubdtype(v.dtype, np.number)
                                and np.all(np.isfinite(u)) and np.all(np.isfinite(v))):
                            entry["max_abs_difference"] = float(np.max(
                                np.abs(u.astype(np.longdouble) - v.astype(np.longdouble)), initial=0))
                        mismatches.append(entry)
        summaries[name] = {"compared_arrays": arrays, "supersteps": a["execution"]["supersteps"],
                           "attempts": len(a["attempts"])}
    result = {"cases": summaries, "mismatches": mismatches}
    write_json(report, result)
    print(json.dumps(result, indent=2), flush=True)
    assert not mismatches, "integrated equivalence mismatch; retain evidence and stop"


if __name__ == "__main__":
    if sys.argv[1] == "capture":
        capture(Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve(), sys.argv[4])
    elif sys.argv[1] == "compare":
        compare(Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]))
    else:
        raise ValueError("use capture or compare")
