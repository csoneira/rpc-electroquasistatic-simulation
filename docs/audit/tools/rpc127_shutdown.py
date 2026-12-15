"""RPC-127: diagnose storage loss on retained RPC-126 arrays; no solve."""
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace
import hashlib
import json
import math
import sys

import numpy as np
from scipy import sparse
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import (
    SplitVoltageState, _equipotential_reference_coordinates, rebase_split_reference,
)
from mrpc_sim.stage1_run.step_2_eqs_evolution.capacitive_jump import _jump_edge_balance
from mrpc_sim.storage.timing_log import simulation_code_digest

root, out = map(Path, sys.argv[1:3])
prior = Path.home() / "rpc-eqs-audit-artifacts"
p126 = prior / "rpc126-2026-12-15_13-38-28"
p125 = prior / "rpc125-2026-12-15_13-32-28"
p116 = prior / "rpc116-2026-12-15_09-02-44"
inputs = {
    "before": (p126 / "event_003_before.npz", "390830d3958648f18cf08f5c206ce381addbab555ccf2dbebd3779661a8bcf05"),
    "ideal": (p126 / "event_003_ideal_increment.npz", "62a7a01b5531f95e98e8fd7ea14965da3fa8c555f458507658dd315a2c46c0bb"),
    "combined": (p126 / "event_003_combined.npz", "45bc8dfd0f9f53bb3957b581326eb83d4d2ade48ad260f8cd564146e95246af6"),
    "seed": (p125 / "seed.npz", "cd06d57ccde182b3f448374133ebbd6c92a3cac3212298da052aa843b4cde1c8"),
    "C": (p116 / "frame2_self_C.npz", "2db3cea87ae739a39f1319192d314bc546a659d768a7f8e21cc78099088bdfbe"),
    "G": (p116 / "frame2_self_G.npz", "4cf12a9f24cf54c0d6191d98d16e34caceb14d8dfa20ffbec7a2f95d78af68d2"),
}
for path, digest in inputs.values():
    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest, str(path)
assert simulation_code_digest() == "9fc66764c7566db6b559e08c92ff4d246ed22e0727f59ec17ddeab972a1fb57a"
print("RPC127_INPUTS " + json.dumps({k: {"path": str(v[0]), "sha256": v[1]}
                                      for k, v in inputs.items()}), flush=True)
def load_pair(key):
    with np.load(inputs[key][0], allow_pickle=False) as data:
        assert data["reference_V"].dtype == data["correction_V"].dtype == np.float64
        return SplitVoltageState(data["reference_V"], data["correction_V"])
old, ideal, combined = (load_pair(k) for k in ("before", "ideal", "combined"))
with np.load(inputs["before"][0], allow_pickle=False) as data:
    fixed_V, next_fixed = data["fixed_V"].copy(), data["next_fixed_V"].copy()
with np.load(inputs["seed"][0], allow_pickle=False) as data:
    fixed, free = data["fixed_idx"].copy(), data["free_idx"].copy()
C = sparse.load_npz(inputs["C"][0])
G = sparse.load_npz(inputs["G"][0])
n = 4680
assert C.shape == G.shape == (n, n)
assert (C != C.T).nnz == (G != G.T).nnz == 0
assert len(fixed) == 2 and len(free) == n - 2
assert np.array_equal(np.sort(np.r_[fixed, free]), np.arange(n))
assert old.reference_V.shape == ideal.reference_V.shape == combined.reference_V.shape == (n,)
assert np.array_equal(fixed_V, [0., 1997.632])
assert np.allclose(next_fixed, [0., 1994.708], rtol=0., atol=1e-12)
assert np.array_equal(old.reference_V[fixed], fixed_V)
assert np.all(old.correction_V[fixed] == 0.)
assert np.array_equal(combined.reference_V[fixed], next_fixed)
assert np.all(combined.correction_V[fixed] == 0.)
model = SimpleNamespace(N=n, C=C, G=G, free_idx=free, fixed_idx=fixed, fixed_V=fixed_V)
gedges = sparse.triu(G, k=1, format="coo")
gkeep = -gedges.data >= 1.
gu, gv = gedges.row[gkeep], gedges.col[gkeep]
assert len(gu) == 277 and len(np.unique(np.r_[gu, gv])) == 184
assert np.all(old.reference_V[gu] == old.reference_V[gv])
edges = sparse.triu(C, k=1, format="coo")
assert np.all(edges.data <= 0.) and np.all(np.isfinite(edges.data))
keep = edges.data < 0.
u, v, weights = edges.row[keep], edges.col[keep], -edges.data[keep]

def Q(x):
    return Fraction.from_float(float(x))

def values(pair):
    return [Q(r)+Q(c) for r, c in zip(pair.reference_V, pair.correction_V)]

old_v, delta_v, combined_v = map(values, (old, ideal, combined))
target = [a+b for a,b in zip(old_v, delta_v)]
assert all(target[i] == Q(x) for i,x in zip(fixed,next_fixed))
rounded = np.asarray([float(x) for x in target])
flat, nodes = _equipotential_reference_coordinates(model, rounded, 1., next_fixed)
assert len(nodes) == 184
grouped_ref = rounded.copy()
grouped_ref[nodes] = flat[nodes]
atol, rtol = Q(1e-30), Q(1e-6)

def charge(vector):
    balance = [Fraction(0) for _ in range(n)]
    scale = [Fraction(0) for _ in range(n)]
    for i,j,w in zip(u,v,weights):
        q = Q(w)*(vector[i]-vector[j])
        balance[i] += q
        balance[j] -= q
        scale[i] += abs(q)
        scale[j] += abs(q)
    assert sum(balance) == 0
    limit = [atol+rtol*x for x in scale]
    return balance, limit

ideal_balance, ideal_limit = charge(delta_v)
results = []
def evaluate(label, pair, *, increment=False):
    val = values(pair)
    if increment:
        dv = val
        err = [a-b for a,b in zip(val,delta_v)]
        dr = pair.reference_V.astype(np.longdouble)
        dc = pair.correction_V.astype(np.longdouble)
    else:
        dv = [a-b for a,b in zip(val,old_v)]
        err = [a-b for a,b in zip(val,target)]
        dr = pair.reference_V.astype(np.longdouble)-old.reference_V
        dc = pair.correction_V.astype(np.longdouble)-old.correction_V
    balance, limit = charge(dv)
    ratios = [abs(balance[i])/limit[i] for i in free]
    worst = int(free[max(range(len(free)),key=lambda k:ratios[k])])
    ld, ls = _jump_edge_balance(model, dr, dc)
    ld_ratio = np.abs(ld[free])/(np.longdouble(1e-30)+np.longdouble(1e-6)*ls[free])
    def at(i):
        return {"node": int(i), "balance_C": float(balance[i]), "limit_C": float(limit[i]),
                "ratio": float(abs(balance[i])/limit[i]),
                "storage_error_V": float(err[i]), "grouped": bool(i in nodes),
                "reference_V": float(pair.reference_V[i]),
                "correction_V": float(pair.correction_V[i])}
    incident = []
    for i,j,w in zip(u,v,weights):
        if i == 103 or j == 103:
            other = int(j if i == 103 else i)
            incident.append({"neighbor": other, "capacitance_F": float(w),
                             "neighbor_storage_error_V": float(err[other]),
                             "charge_error_C": float(Q(w)*(err[103]-err[other]))})
    assert sum(Q(w)*(err[103]-err[int(j if i == 103 else i)])
               for i,j,w in zip(u,v,weights) if i == 103 or j == 103) == balance[103]-ideal_balance[103]
    result = {"variant":label, "exact_pass":all(x<=1 for x in ratios),
              "longdouble_pass":bool(np.all(ld_ratio<=1)),
              "failed_free_rows":sum(x>1 for x in ratios),
              "worst":at(worst), "node_103":at(103),
              "node_103_incident":incident,
              "longdouble_max_ratio":float(np.max(ld_ratio)),
              "max_storage_error_V":float(max(map(abs,err))),
              "max_storage_error_node":max(range(n),key=lambda i:abs(err[i])),
              "flat_group_reference":bool(np.all(pair.reference_V[gu]==pair.reference_V[gv])),
              "fixed_match":bool(np.array_equal(pair.reference_V[fixed],next_fixed)
                                 and np.all(pair.correction_V[fixed]==0.)),
              "rounded_target_match":bool(np.array_equal(pair.rounded_potential_V(),rounded)),
              "terminal_charge_C":[float(balance[i]) for i in fixed]}
    np.savez_compressed(out / f"{label}.npz", reference_V=pair.reference_V,
                        correction_V=pair.correction_V,
                        storage_error_V=np.asarray([float(x) for x in err]),
                        exact_balance_C=np.asarray([float(x) for x in balance]),
                        exact_limit_C=np.asarray([float(x) for x in limit]),
                        longdouble_balance_C=ld)
    results.append(result)
    print("RPC127_VARIANT " + json.dumps(result,allow_nan=False),flush=True)
    return result

baseline_ideal = evaluate("ideal_increment",ideal,increment=True)
baseline = evaluate("existing_combined",combined)
assert baseline_ideal["exact_pass"] and baseline_ideal["longdouble_pass"]
assert not baseline["exact_pass"] and not baseline["longdouble_pass"]
assert baseline["worst"]["node"] == 103
assert abs(baseline["worst"]["ratio"]-5.839688144304876)<1e-9

def nearest_residual(ref):
    return SplitVoltageState(ref,np.asarray([float(x-Q(r)) for x,r in zip(target,ref)]))

# 1. Isolate rounding in the correction accumulation at the existing reference.
evaluate("same_reference_exact_residual",nearest_residual(combined.reference_V))
# 2. Best local normalization without grouping; not an admissible grouped state.
evaluate("normalized_exact_residual",nearest_residual(rounded))
# 3. Direct transfer from all four original components, avoiding intermediate
# storage, with exactly the existing conductive grouping convention.
direct = nearest_residual(grouped_ref)
evaluate("direct_grouped_exact_residual",direct)
# 4. Practical compensated summation candidate for the same coordinates.
corr = np.asarray([math.fsum((float(r0),float(c0),float(rj),float(cj),-float(r)))
                   for r0,c0,rj,cj,r in zip(old.reference_V,old.correction_V,
                                           ideal.reference_V,ideal.correction_V,grouped_ref)])
fsum_pair = SplitVoltageState(grouped_ref,corr)
evaluate("direct_grouped_fsum",fsum_pair)
# 5. Existing rebase of the failed intermediate pair, offline only.
rebase_error = None
try:
    rebased = rebase_split_reference(model,combined,1.,fixed_V=next_fixed)
except (RuntimeError, ValueError) as error:
    rebase_error = str(error)
else:
    evaluate("existing_rebase",rebased)
summary = {"solver_calls":0,"event_executed":False,
           "fsum_matches_exact_residual":bool(np.array_equal(corr,direct.correction_V)),
           "existing_rebase_error":rebase_error,"results":results}
(out/"shutdown_summary.json").write_text(json.dumps(summary,indent=2,allow_nan=False)+"\n")
print("RPC127_SUMMARY "+json.dumps(summary,allow_nan=False),flush=True)
