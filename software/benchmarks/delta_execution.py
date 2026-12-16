"""Same-state three-mode Dirac benchmark plus historical native baseline.

Bounded synthetic native planar 3D only. Compare the actual RPC-196
implementations before introducing a lazy structured K. No solver advance,
production data, timing threshold or RSS claim.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import time
from pathlib import Path

import numpy as np
from mrpc_sim.stage1_run.step_1_deposition.delta_execution import DeltaExecution, MODES
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitEQSSolver
from mrpc_sim.storage.timing_log import simulation_code_digest
from .local_deposition_action import _check, _model, _trial, _measure, metadata


def benchmark_case(model, binding, *, split, flux_scale, repeats, calls):
    hv_scale = .5 if flux_scale else .75
    model.apply_operations(hv_scale=hv_scale, flux_scale=flux_scale)
    voltage = _trial(model, split)
    if split:
        solver = SplitEQSSolver(model)
        def native_current():
            return model.deposition_from_gap_fields(solver.fields(voltage)).current_A
        def native_pair():
            result = model.deposition_from_gap_fields(solver.fields(voltage))
            return result.current_A, model.deposition_residual_jacobian(result)
        baseline = "split_reference_kernel"
        fields = solver.fields(voltage)
    else:
        def native_current():
            return model.deposition_current_A(voltage)
        def native_pair():
            terms = model._local_deposition_terms(voltage)
            return model._local_deposition_current(terms), model._local_source_jacobian(terms[2])
        baseline = "ordinary_3d_optimized_local"
        fields = model.gap_effective_fields(voltage)

    def evaluate(mode, jac):
        return binding.evaluate(voltage, mode=mode, time_s=0.,
            state_id="benchmark-fixed-trial", state_kind="trial", with_jacobian=jac)

    def current(mode):
        def run():
            result = evaluate(mode, False)
            if result.residual_jacobian_S is not None:
                raise AssertionError("current-only evaluation assembled a Jacobian")
            return result.current_A
        return run

    def pair(mode):
        def run():
            result = evaluate(mode, True)
            return result.current_A, result.residual_jacobian_S
        return run

    callbacks = {"native_current":native_current, "native_pair":native_pair}
    for mode in MODES:
        callbacks[mode+"_current"] = current(mode)
        callbacks[mode+"_pair"] = pair(mode)
    ref_i, ref_j = native_pair()
    errors = {"native_current":_check(native_current(), ref_i)}
    for mode in MODES:
        errors[mode+"_current"] = _check(callbacks[mode+"_current"](), ref_i)
        i,j = callbacks[mode+"_pair"]()
        errors[mode+"_pair"] = {"current_A":_check(i,ref_i),
                                "jacobian_S":_check(j,ref_j,sparse=True)}
    full, structured = (evaluate(mode,True) for mode in ("full","delta_structured"))
    kernel_errors = {}
    for component in ("positive_ion","electron"):
        a = full.physical_output.kernel.component_matrix(component)
        b = structured.physical_output.kernel.component_matrix(component)
        # K has different units from current; use a relative scale with
        # exact zero requirement when the reference is zero.
        error = float(np.max(np.abs((a-b).data),initial=0.))
        scale = float(np.max(np.abs(a.data),initial=0.))
        if not np.isfinite(error) or error>1e-12*scale:
            raise AssertionError("species kernel mismatch")
        kernel_errors[component] = {"max_abs_error_C_m2_per_event":error,
                                     "reference_max_abs_C_m2_per_event":scale}
    if flux_scale:
        if not np.any(ref_i) or not np.any(ref_j.data):
            raise AssertionError("active trial unexpectedly zero")
    elif np.any(ref_i) or np.any(ref_j.data):
        raise AssertionError("zero flux produced nonzero coupling")
    del full, structured
    measurements = _measure(callbacks,repeats,calls)
    for result in measurements.values():
        samples = result["batch_mean_ns_per_call"]
        if (len(samples)!=repeats or not all(np.isfinite(s) and s>0 for s in samples)
                or result["incremental_traced_peak_bytes"]<0):
            raise AssertionError("invalid timing/allocation evidence")
    def ratio(a,b):
        return measurements[a]["median_ns_per_call"]/measurements[b]["median_ns_per_call"]
    g = model.deposition_geometry
    return {"dimension":"3D","state":"split" if split else "ordinary",
            "baseline":baseline,"hv_scale":hv_scale,"flux_scale":flux_scale,
            "nodes":int(model.N),"free_nodes":len(model.free_idx),
            "source_slots":int(g.lower_nodes.size),
            "physical_sources":int(np.count_nonzero(~g.blocked_columns&(g.patch_area_m2>0))),
            "positive_fields":int(np.count_nonzero(fields>0)),
            "negative_fields":int(np.count_nonzero(fields<0)),
            "zero_fields":int(np.count_nonzero(fields==0)),
            "equivalence":errors,"kernel_equivalence":kernel_errors,
            "measurements":measurements,
            "ratios":{kind:{
                "full_over_structured":ratio("full_"+kind,"delta_structured_"+kind),
                "structured_over_direct":ratio("delta_structured_"+kind,"delta_direct_"+kind),
                "full_over_direct":ratio("full_"+kind,"delta_direct_"+kind),
                "native_over_direct":ratio("native_"+kind,"delta_direct_"+kind),
            } for kind in ("current","pair")}}


def run_benchmark(*, repeats=5, calls=2):
    if repeats<2 or calls<1:
        raise ValueError("require at least two batches and one call per batch")
    report = {"metadata":metadata(repeats,calls),"cases":[]}
    report["metadata"].update(schema="rpc-delta-three-path-benchmark-v1",
        simulation_code_digest=simulation_code_digest(),
        scope="matched unobstructed single-gap native 3D; synthetic fixed trials; no advance",
        output_contract="same requested numerical current/pair; full and structured retain extra diagnostic objects",
        structured_representation="explicit sparse diagonal K and general planar overlap")
    for spacing in (2.,1.):
        model = _model("3D",spacing)
        start = time.perf_counter_ns()
        binding = DeltaExecution(model)
        setup = time.perf_counter_ns()-start
        digest = hashlib.sha256(json.dumps(model.cfg,sort_keys=True,
            separators=(",",":"),allow_nan=False).encode()).hexdigest()
        for split in (False,True):
            for flux in (.25,0.):
                case = benchmark_case(model,binding,split=split,flux_scale=flux,
                                      repeats=repeats,calls=calls)
                case.update(spacing_mm=spacing,binding_setup_ns=setup,config_sha256=digest)
                report["cases"].append(case)
                print(json.dumps({"spacing_mm":spacing,"state":case["state"],
                    "flux_scale":flux,"ratios":case["ratios"]},allow_nan=False),flush=True)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats",type=int,default=5)
    parser.add_argument("--calls",type=int,default=2)
    parser.add_argument("--output",type=Path,required=True)
    args = parser.parse_args()
    report = run_benchmark(repeats=args.repeats,calls=args.calls)
    with args.output.open("x",encoding="utf-8") as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write("\n")


if __name__=="__main__":
    main()
