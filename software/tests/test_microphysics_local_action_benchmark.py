"""Bounded online benchmark evidence; timings are never acceptance thresholds."""
import json

from software.benchmarks.local_deposition_action import run_benchmark


def test_local_action_benchmark_equivalence_and_evidence(capsys):
    report=run_benchmark(repeats=3,calls=2)
    assert len(report["cases"])==16
    assert {c["dimension"] for c in report["cases"]}=={"2D","3D"}
    assert {c["state"] for c in report["cases"]}=={"ordinary","split"}
    assert {c["flux_scale"] for c in report["cases"]}=={0.,.25}
    for case in report["cases"]:
        assert len(case["measurements"])==5
        assert case["physical_sources"]>0
        assert case["positive_fields"]>0 and case["negative_fields"]>0
        for data in case["measurements"].values():
            assert len(data["batch_mean_ns_per_call"])==3
            assert data["incremental_traced_peak_bytes"]>=0
    # Successful pytest output is normally captured. Emit bounded, machine
    # readable evidence in the existing push CI, without a new workflow.
    with capsys.disabled():
        print("\nRPC_LOCAL_ACTION_BENCHMARK_METADATA "+json.dumps(
            report["metadata"],allow_nan=False),flush=True)
        for case in report["cases"]:
            print("RPC_LOCAL_ACTION_BENCHMARK_CASE "+json.dumps(
                case,allow_nan=False),flush=True)
