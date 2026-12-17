"""Compare RPC-198's verified lazy implementation to the retained RPC-197 JSON.

No scientific simulation, no timing threshold. Require exact old evidence
hash, matching case identities/environment and valid numerical checks.
Run before/after the standalone benchmark as specified by RPC-199.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import statistics
from pathlib import Path

BASELINE_SHA = "ed8253c0357c1c006f70961a4c109c51293900d7a5e003ab28c78c36ea33c848"
BASELINE_COMMIT = "8a4b38909be101e50d468dcd2db92b637c612362"
BASELINE_DIGEST = "1d8d9fdb0a2a5d643533c872a961371b6c35bcee441e4de132af1d136c0cf033"
LAZY_DIGEST = "bd970ad126c207bafd3cfb0a68e8bfb4af4951354eb34e7ec3a481419af8d6fe"
OLD_REP = "explicit sparse diagonal K and general planar overlap"
NEW_REP = "lazy matched delta K and certified identity overlap"
METHODS = tuple(f"{mode}_{kind}" for mode in
    ("native","full","delta_structured","delta_direct") for kind in ("current","pair"))
CASE_FIELDS = ("dimension","state","baseline","hv_scale","flux_scale","spacing_mm",
               "nodes","free_nodes","source_slots","physical_sources","positive_fields",
               "negative_fields","zero_fields","config_sha256")
ENV_FIELDS = ("schema","python","numpy","scipy","platform","processor","cpu_count",
              "thread_environment","repeats","calls_per_batch","allocation_metric",
              "scope","output_contract")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    raw = path.read_bytes()
    obj = json.loads(raw)
    def finite(value):
        if isinstance(value,float):
            require(math.isfinite(value),"nonfinite JSON value")
        elif isinstance(value,dict):
            for v in value.values():
                finite(v)
        elif isinstance(value,list):
            for v in value:
                finite(v)
    finite(obj)
    return obj,hashlib.sha256(raw).hexdigest()


def validate(report, *, baseline):
    m = report["metadata"]
    require(m["schema"]=="rpc-delta-three-path-benchmark-v1","unexpected schema")
    require(m["structured_representation"]==(OLD_REP if baseline else NEW_REP),
            "unexpected representation")
    require(m["simulation_code_digest"]==(BASELINE_DIGEST if baseline else LAZY_DIGEST),
            "unexpected numerical digest")
    if baseline:
        require(m["git_commit"]==BASELINE_COMMIT,"unexpected baseline revision")
    require(m["repeats"]==5 and m["calls_per_batch"]==2,"wrong workload")
    require(all(m["thread_environment"][k]=="1" for k in
                ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS")),
            "thread settings differ")
    indexed = {}
    for c in report["cases"]:
        key = tuple(c[k] for k in CASE_FIELDS)
        require(key not in indexed,"duplicate case")
        indexed[key] = c
        require(set(c["measurements"])==set(METHODS),"method mismatch")
        require(set(c["equivalence"])==set(METHODS)-{"native_pair"},
                "missing numerical checks")
        checks = []
        for v in c["equivalence"].values():
            checks.extend([v] if "max_abs_error" in v else
                          [v["current_A"],v["jacobian_S"]])
        require(len(checks)==10,"wrong numerical check count")
        for e in checks:
            require(0<=e["max_abs_error"]<=e["limit"],"numerical check failed")
            require(e["limit"]==1e-24+1e-12*e["reference_max_abs"],
                    "numerical limit differs")
        require(set(c["kernel_equivalence"])=={"positive_ion","electron"},
                "missing species checks")
        for e in c["kernel_equivalence"].values():
            require(0<=e["max_abs_error_C_m2_per_event"]<=
                    1e-12*e["reference_max_abs_C_m2_per_event"],"kernel check failed")
        for v in c["measurements"].values():
            s=v["batch_mean_ns_per_call"]
            require(len(s)==5 and all(x>0 for x in s),"invalid batches")
            require(v["median_ns_per_call"]==statistics.median(s)
                    and v["min_ns_per_call"]==min(s)
                    and v["max_ns_per_call"]==max(s),"invalid summary")
            require(v["incremental_traced_peak_bytes"]>=0,"invalid memory trace")
        require(c["binding_setup_ns"]>0,"invalid setup")
    require(len(indexed)==8,"wrong case count")
    require({(c["dimension"],c["spacing_mm"],c["state"],c["flux_scale"])
             for c in indexed.values()}==
            {("3D",h,s,f) for h in (1.,2.) for s in ("ordinary","split")
             for f in (0.,.25)},"unexpected case set")
    return indexed


def baseline_evidence(path):
    old,sha = read(path)
    require(sha==BASELINE_SHA,"RPC-197 evidence hash mismatch")
    indexed=validate(old,baseline=True)
    return old,indexed


def compare(old_path,new_path):
    old,oi=baseline_evidence(old_path)
    new,new_sha=read(new_path)
    ni=validate(new,baseline=False)
    require(oi.keys()==ni.keys(),"case identities differ")
    for field in ENV_FIELDS:
        require(old["metadata"][field]==new["metadata"][field],
                "environment/workload mismatch: "+field)
    rows=[]
    for key,a in oi.items():
        b=ni[key]
        row={k:a[k] for k in CASE_FIELDS}
        row["setup_old_ns"]=a["binding_setup_ns"]
        row["setup_new_ns"]=b["binding_setup_ns"]
        row["methods"]={}
        for name in METHODS:
            x,y=a["measurements"][name],b["measurements"][name]
            t0,t1=x["median_ns_per_call"],y["median_ns_per_call"]
            row["methods"][name]={"old_ms":t0/1e6,"new_ms":t1/1e6,
                "old_over_new":t0/t1,
                "old_batch_range_ms":[x["min_ns_per_call"]/1e6,x["max_ns_per_call"]/1e6],
                "new_batch_range_ms":[y["min_ns_per_call"]/1e6,y["max_ns_per_call"]/1e6],
                "old_peak_bytes":x["incremental_traced_peak_bytes"],
                "new_peak_bytes":y["incremental_traced_peak_bytes"]}
        row["ratios"]={}
        for kind in ("current","pair"):
            t=lambda mode:b["measurements"][mode+"_"+kind]["median_ns_per_call"]
            row["ratios"][kind]={"full_over_structured":t("full")/t("delta_structured"),
                "structured_over_direct":t("delta_structured")/t("delta_direct"),
                "full_over_direct":t("full")/t("delta_direct"),
                "native_over_direct":t("native")/t("delta_direct")}
        rows.append(row)
    summary={}
    for name in METHODS:
        v=[row["methods"][name] for row in rows]
        summary[name]={metric:{"min":min(x[metric] for x in v),
                               "median":statistics.median(x[metric] for x in v),
                               "max":max(x[metric] for x in v)}
            for metric in ("old_ms","new_ms","old_over_new","old_peak_bytes","new_peak_bytes")}
    return {"schema":"rpc-delta-comparison-v1","baseline_sha256":BASELINE_SHA,
            "new_sha256":new_sha,"baseline_commit":BASELINE_COMMIT,
            "new_commit":new["metadata"]["git_commit"],
            "matched_environment_fields":list(ENV_FIELDS),
            "scope":"synthetic matched planar 3D only; traced allocation, not RSS",
            "cases":rows,"summary":summary}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline",required=True,type=Path)
    parser.add_argument("--new",type=Path)
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    require((args.new is None)==(args.output is None),"supply both --new and --output")
    if args.new is None:
        baseline_evidence(args.baseline)
        print("Verified RPC-197 baseline hash, workload and numerical checks.")
        return
    report=compare(args.baseline,args.new)
    with args.output.open("x",encoding="utf-8") as handle:
        json.dump(report,handle,indent=2,allow_nan=False)
        handle.write("\n")
    print(json.dumps(report["summary"],indent=2,allow_nan=False))


if __name__=="__main__":
    main()
