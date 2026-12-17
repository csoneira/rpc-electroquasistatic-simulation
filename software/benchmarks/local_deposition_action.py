#!/usr/bin/env python3
"""Bounded local-deposition microbenchmark, not a time-evolution benchmark.

Run from repository root with the installed development environment:
    python -m software.benchmarks.local_deposition_action --repeats 5 --calls 5

Uses the existing planar verification fixture, not production campaign data.
Reports raw timing batches and separate incremental tracemalloc peaks
(including only allocations tracked by Python/registered allocators, not RSS).
No timing assertions, no changes to solver selection, no simulation advance.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import subprocess
import time
import tracemalloc
from pathlib import Path

import numpy as np
import scipy

import mrpc_sim
from mrpc_sim.stage1_run.step_1_deposition.step_05_mandatory_local_eqs_output import (
    LocalEQSOutputBinding,
)
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import build_model
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import (
    SplitEQSSolver, SplitVoltageState,
)
from software.tests.test_planar_eqs_verification import planar_spec


ROOT = Path(__file__).resolve().parents[2]


def _inf(a):
    return float(np.max(np.abs(a),initial=0.))


def _check(actual, expected, *, sparse=False):
    """Check all entries with absolute + reference-scale relative tolerance."""
    if sparse:
        if actual.shape!=expected.shape:
            raise AssertionError("Jacobian shape differs")
        a,b = actual.tocsc(),expected.tocsc()
        error,scale = _inf((a-b).data),_inf(b.data)
        if not (np.all(np.isfinite(a.data)) and np.all(np.isfinite(b.data))):
            raise AssertionError("nonfinite Jacobian")
    else:
        a,b = np.asarray(actual),np.asarray(expected)
        if a.shape!=b.shape:
            raise AssertionError("current shape differs")
        if not (np.all(np.isfinite(a)) and np.all(np.isfinite(b))):
            raise AssertionError("nonfinite current")
        error,scale = _inf(a-b),_inf(b)
    limit = 1e-24+1e-12*scale
    if not np.isfinite(error) or error>limit:
        raise AssertionError(f"equivalence failure: error={error}, limit={limit}")
    return {"max_abs_error":error,"reference_max_abs":scale,"limit":limit}


def _model(dimension, spacing_mm):
    spec = planar_spec(dimension,2,active=True)
    if dimension=="2D":
        mesh=spec.cfg["temporal2d"]["mesh"]
        for key in ("x_fine_dx_mm","x_medium_dx_mm","x_coarse_dx_mm"):
            mesh[key]=spacing_mm
    else:
        spec.cfg["temporal3d"]["mesh"].update(dx_mm=spacing_mm,dy_mm=spacing_mm)
    return build_model(spec)


def _trial(model, split):
    """Boundary-compatible, synthetic mixed signed field and zero-field trial."""
    g=model.deposition_geometry
    v=np.full(model.N,1000.,dtype=float)
    lower,upper=g.lower_nodes.ravel(),g.upper_nodes.ravel()
    offsets=np.resize(np.array([-200.,0.,200.]),len(lower))
    v[lower]=1000.
    v[upper]=1000.+offsets
    v[model.fixed_idx]=model.fixed_V
    if not split:
        return v
    corr=np.zeros_like(v)
    corr[upper[offsets==0.]]=1e-14
    corr[model.fixed_idx]=0.
    return SplitVoltageState(v,corr)


def _callbacks(model,binding,voltage,split):
    """Measure equivalent outputs, retaining actual native solver paths."""
    if split:
        solver=SplitEQSSolver(model)
        def native_result():
            return model.deposition_from_gap_fields(solver.fields(voltage))
        def native_current():
            return native_result().current_A
        def native_pair():
            result=native_result()
            return result.current_A,model.deposition_residual_jacobian(result)
        baseline="split_reference_kernel"
    elif model.dimension=="3D":
        def native_current():
            return model.deposition_current_A(voltage)
        def native_pair():
            terms=model._local_deposition_terms(voltage)
            return model._local_deposition_current(terms),model._local_source_jacobian(terms[2])
        baseline="ordinary_3d_optimized_local"
    else:
        def native_current():
            return model.deposition_current_A(voltage)
        def native_pair():
            result=model.deposition_result(voltage)
            return result.current_A,model.deposition_residual_jacobian(result)
        baseline="ordinary_2d_kernel"

    def action_current():
        return binding.evaluate_action(voltage,with_jacobian=False).current_A
    def action_pair():
        a=binding.evaluate_action(voltage)
        return a.current_A,a.residual_jacobian_S
    def diagnostic_pair():
        a=binding.evaluate(voltage,time_s=0.,state_id="benchmark",state_kind="trial")
        return a.current_A,a.residual_jacobian_S
    return baseline,dict(native_current=native_current,native_pair=native_pair,
        action_current=action_current,action_pair=action_pair,
        diagnostic_pair=diagnostic_pair)


def _measure(callbacks,repeats,calls):
    """Warm-up, interleaved timing batches, then separate allocation traces."""
    names=list(callbacks)
    samples={name:[] for name in names}
    for fn in callbacks.values():
        fn()
    for rep in range(repeats):
        order=names[rep%len(names):]+names[:rep%len(names)]
        for name in order:
            fn=callbacks[name]
            start=time.perf_counter_ns()
            for _ in range(calls):
                fn()
            samples[name].append((time.perf_counter_ns()-start)/calls)
    results={}
    for name in names:
        if tracemalloc.is_tracing():
            raise RuntimeError("benchmark requires no preexisting tracemalloc trace")
        tracemalloc.start()
        try:
            before=tracemalloc.get_traced_memory()[0]
            tracemalloc.reset_peak()
            result=callbacks[name]()
            _,peak=tracemalloc.get_traced_memory()
            del result
        finally:
            tracemalloc.stop()
        s=samples[name]
        results[name]={"batch_mean_ns_per_call":s,
                       "median_ns_per_call":float(np.median(s)),
                       "min_ns_per_call":min(s),
                       "max_ns_per_call":max(s),
                       "incremental_traced_peak_bytes":max(0,peak-before)}
    return results


def benchmark_case(model,binding,*,split,flux_scale,repeats,calls):
    hv_scale=.5 if flux_scale else .75
    model.apply_operations(hv_scale=hv_scale,flux_scale=flux_scale)
    v=_trial(model,split)
    baseline,callbacks=_callbacks(model,binding,v,split)
    ref_i,ref_j=callbacks["native_pair"]()
    errors={"native_current":_check(callbacks["native_current"](),ref_i),
            "action_current":_check(callbacks["action_current"](),ref_i)}
    for name in ("action_pair","diagnostic_pair"):
        i,j=callbacks[name]()
        errors[name]={"current_A":_check(i,ref_i),"jacobian_S":_check(j,ref_j,sparse=True)}
    if flux_scale:
        if not np.any(ref_i) or ref_j.nnz==0:
            raise AssertionError("active trial unexpectedly has zero source action")
    elif np.any(ref_i) or np.any(ref_j.data):
        raise AssertionError("zero flux produced nonzero coupling")
    measurements=_measure(callbacks,repeats,calls)
    def ratio(a,b):
        return measurements[a]["median_ns_per_call"]/measurements[b]["median_ns_per_call"]
    g=model.deposition_geometry
    fields=(SplitEQSSolver(model).fields(v) if split else model.gap_effective_fields(v)).ravel()
    return {"dimension":model.dimension,"state":"split" if split else "ordinary",
            "baseline":baseline,"hv_scale":hv_scale,"flux_scale":flux_scale,
            "nodes":int(model.N),"free_nodes":len(model.free_idx),
            "source_slots":int(g.lower_nodes.size),
            "physical_sources":int(np.count_nonzero(~g.blocked_columns&(g.patch_area_m2>0))),
            "positive_fields":int(np.count_nonzero(fields>0)),
            "negative_fields":int(np.count_nonzero(fields<0)),
            "zero_fields":int(np.count_nonzero(fields==0)),
            "equivalence":errors,"measurements":measurements,
            "native_over_action_current":ratio("native_current","action_current"),
            "native_over_action_pair":ratio("native_pair","action_pair"),
            "diagnostic_over_action_pair":ratio("diagnostic_pair","action_pair")}


def metadata(repeats,calls):
    origin=Path(mrpc_sim.__file__).resolve()
    expected=ROOT/"software"/"src"
    if not origin.is_relative_to(expected):
        raise RuntimeError(f"mrpc_sim import is outside checkout: {origin}")
    sha=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()
    return {"schema":"rpc-local-action-benchmark-v1","git_commit":sha,
            "import_origin":str(origin),"python":platform.python_version(),
            "numpy":np.__version__,"scipy":scipy.__version__,
            "platform":platform.platform(),"processor":platform.processor(),
            "cpu_count":os.cpu_count(),
            "thread_environment":{k:os.environ.get(k) for k in
                ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS")},
            "repeats":repeats,"calls_per_batch":calls,
            "allocation_metric":"incremental tracemalloc peak; not RSS",
            "scope":"planar native models, synthetic trials, no time advancement"}


def run_benchmark(*,repeats=5,calls=5,spacings=(2.,1.)):
    if repeats<2 or calls<1:
        raise ValueError("require at least two batches and one call per batch")
    report={"metadata":metadata(repeats,calls),"cases":[]}
    for dimension in ("2D","3D"):
        for spacing in spacings:
            model=_model(dimension,spacing)
            started=time.perf_counter_ns()
            binding=LocalEQSOutputBinding(model)
            setup_ns=time.perf_counter_ns()-started
            config_sha=hashlib.sha256(json.dumps(model.cfg,sort_keys=True,
                separators=(",",":"),allow_nan=False).encode()).hexdigest()
            for split in (False,True):
                for flux_scale in (.25,0.):
                    case=benchmark_case(model,binding,split=split,flux_scale=flux_scale,
                                        repeats=repeats,calls=calls)
                    case.update(spacing_mm=spacing,binding_setup_ns=setup_ns,
                                config_sha256=config_sha)
                    report["cases"].append(case)
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats",type=int,default=5)
    parser.add_argument("--calls",type=int,default=5)
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    report=run_benchmark(repeats=args.repeats,calls=args.calls)
    payload=json.dumps(report,indent=2,allow_nan=False)+"\n"
    if args.output is None:
        print(payload,end="")
    else:
        # Exclusive creation preserves any existing benchmark evidence.
        with args.output.open("x",encoding="utf-8") as handle:
            handle.write(payload)


if __name__=="__main__":
    main()
