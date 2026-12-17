"""RPC-228: genuine v0.5.0 reference; adapted from accepted RPC-150 comparator."""
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import traceback
import numpy as np
from mrpc_sim.storage.timing_log import simulation_code_digest

root,out=map(Path,sys.argv[1:3])
candidate=(out/"versioned-commit.txt").read_text().strip()
digest=(out/"versioned-digest.txt").read_text().strip()
assert len(candidate)==40 and len(digest)==64 and digest!="bb810e7d12106cb820fce56621fcdc17036794ac82982d01a9031bc50b29622a"
assert subprocess.check_output(["git","rev-parse","HEAD"],cwd=root,text=True).strip()==candidate
assert 'version = "0.5.0"' in (root/"pyproject.toml").read_text().splitlines()
assert simulation_code_digest()==simulation_code_digest(root)==digest
# Independent Git-object calculation and comparison with the frozen source.
audit=runpy.run_path(str(root/"docs/audit/tools/rpc227_preflight.py"))
entries=audit["inventory"](root,candidate)
parent_entries=audit["inventory"](root,"2f45d37c4828bfec7abe41b5ba08bcb4c242db2a")
assert set(entries)==set(parent_entries) and len(entries)==109
assert [p for p in entries if entries[p]!=parent_entries[p]]==["pyproject.toml"]
independent, input_manifest, mismatches=audit["digest_from_git"](root,entries)
assert independent==digest and not mismatches
(out/"versioned-input-manifest.json").write_text(json.dumps(input_manifest,indent=2)+"\n")
point="planar_rpc_2d__p0001"
old_root=root/"results/example_01_rpc_irradiation/reference"
old_point=old_root/"points"/point
generated=out/"generated"
staged=out/"reference"
expected_payloads={
  "diagnostics.npz": "e39f44667bcb4a099470959a12fe0f0ba810ad972523b72c8e256b940d048eda",
  "final_state.npz": "fabd77adbaf81e1dacfd449cb47a84081eb7345b6076480ec02b642ca5b97cbb",
  "history.npz": "3b9f7a5346689e7f9b79d62b6bdc2689ac5d7519e5d5a3683ccb63d075a1613d",
  "snapshots.npz": "c85138fbc7102981b244bdd571019b172d39f13e3981597e502e037f1b181149"
}
relative_files=["region_manifest.json",f"points/{point}/manifest.json"]+[f"points/{point}/{n}" for n in sorted(expected_payloads)]
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def hashes(directory):
    return {name:sha(directory/name) for name in relative_files}
# Read the six immutable stable baseline bytes from Git, not a copied digest list.
baseline="590f34362e1714c8fc4c6d3914689ab5237ec5ae"
assert subprocess.check_output(["git","rev-parse","v0.4.0^{commit}"],cwd=root,text=True).strip()==baseline
expected_old_hashes={name:hashlib.sha256(subprocess.check_output(
    ["git","show",baseline+":results/example_01_rpc_irradiation/reference/"+name],cwd=root)).hexdigest()
    for name in relative_files}
old_manifest=json.loads((old_point/"manifest.json").read_text())
assert old_manifest["simulation_input_digest"]=="e581e43b6fa3a5d68cc15f93b914a0bff2f506f4ce623f4c23f20cfd804e8620"
assert old_manifest["execution_environment"]["git_revision"]=="07e4e9077ed8804b90c6e8bf7e16039c65da8120"
assert old_manifest["payload_sha256"]==expected_payloads
assert all(sha(old_point/n)==h for n,h in expected_payloads.items())
old_hashes=hashes(old_root)
assert old_hashes==expected_old_hashes
# Run the real CLI with unchanged physical and computational proposal.
# The historical reference is never an execution destination.
command=[sys.executable,str(root/"software/orchestration/run_proposal.py"),
         "--proposal","example_01_rpc_irradiation","--dimension","2D",
         "--output",str(generated),"--yes"]
env={**os.environ,"MPLBACKEND":"Agg","PYTHONDONTWRITEBYTECODE":"1",
     "MPLCONFIGDIR":str(out/"mplconfig")}
summary={"candidate":candidate,"digest":digest,"completed":False,"exact_primitive_reproduction":False,
         "strict_relocated_test_pass":False,"publication_approved":False,"old_hashes":old_hashes,
         "command":command}
try:
    with (out/"simulation.log").open("w") as log:
        proc=subprocess.run(command,cwd=root,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=90)
    print("RPC228_SIMULATION_EXIT",proc.returncode,flush=True)
    assert proc.returncode==0
    # Retain exactly the six managed reference artifacts; runtime telemetry
    # and generated analysis stay in external evidence, never in the store.
    for name in relative_files:
        dest=staged/name
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(generated/name,dest)
    assert len([p for p in staged.rglob("*") if p.is_file()])==6
    new_point=staged/"points"/point
    manifest=json.loads((new_point/"manifest.json").read_text())
    region=json.loads((staged/"region_manifest.json").read_text())
    assert manifest["simulation_input_digest"]==digest
    assert manifest["execution_environment"]["git_revision"]==candidate
    assert manifest["point"]==old_manifest["point"]
    assert manifest["execution"]["completed"] is True
    assert manifest["execution"]["stop_reason"]=="fixed_time_reached"
    assert manifest["execution"]["end_time_s"]==200.
    for key in ("operation_schedule","applied_operation_events","recording_policy","initial_state_source","effective_solver_settings"):
        assert manifest["execution"][key]==old_manifest["execution"][key],key
    assert region["proposal_id"]=="example_01_rpc_irradiation"
    assert region["point_order"]==[point] and region["execution"]["status"]=="completed"
    assert set(manifest["payload_sha256"])==set(expected_payloads)
    assert all(sha(new_point/n)==h for n,h in manifest["payload_sha256"].items())
    assert hashes(old_root)==old_hashes
    summary["completed"]=True
    summary["new_manifest_digest"]=manifest["simulation_input_digest"]
    summary["new_hashes"]=hashes(staged)
    summary["supersteps"]=manifest["execution"]["supersteps"]
    # Exact equality is reported; predeclared reviewed absolute bounds
    # also permit negligible floating-point differences.
    checks=[]
    for name in sorted(expected_payloads):
        with np.load(old_point/name,allow_pickle=False) as a,np.load(new_point/name,allow_pickle=False) as b:
            same_keys=set(a.files)==set(b.files)
            entry={"file":name,"keys_equal":same_keys,"arrays":[]}
            for key in sorted(set(a.files)|set(b.files)):
                item={"key":key,"exact":False}
                if key in a.files and key in b.files:
                    x,y=a[key],b[key]
                    item.update(old_shape=list(x.shape),new_shape=list(y.shape),old_dtype=str(x.dtype),new_dtype=str(y.dtype))
                    if y.dtype.kind in "fc":
                        assert np.all(np.isfinite(y)),(name,key)
                    item["exact"]=bool(x.dtype==y.dtype and np.array_equal(x,y))
                    if x.shape==y.shape and x.dtype.kind in "biuf" and y.dtype.kind in "biuf":
                        item["max_abs_difference"]=float(np.max(np.abs(x.astype(np.longdouble)-y.astype(np.longdouble)),initial=0))
                entry["arrays"].append(item)
            entry["exact"]=same_keys and all(i["exact"] for i in entry["arrays"])
            checks.append(entry)
    summary["primitive_comparisons"]=checks
    summary["exact_primitive_reproduction"]=all(i["exact"] for i in checks)
    for entry in checks:
        assert entry["keys_equal"],entry["file"]
        for item in entry["arrays"]:
            assert item["old_shape"]==item["new_shape"] and item["old_dtype"]==item["new_dtype"]
            limit=1e-8 if item["key"]=="potential_V" else 1e-12 if item["key"]=="max_gap_field_change_fraction" else 0.
            item["review_limit"]=limit
            assert item["exact"] or (limit>0 and item.get("max_abs_difference",float("inf"))<=limit),item
    summary["numerical_equivalence_pass"]=True
    with np.load(new_point/"history.npz",allow_pickle=False) as d:
        assert d["time_s"][0]==0. and d["time_s"][-1]==200.
        summary["history_states"]=int(len(d["time_s"]))
    with np.load(new_point/"snapshots.npz",allow_pickle=False) as d:
        assert np.array_equal(d["time_s"],[0.,19.,20.,21.,30.,119.,120.,121.,140.,200.])
        summary["snapshots"]=len(d["time_s"])
    # Execute the existing regression function without editing its assertions
    # or the checkout. Redirect only its fixture root to the genuine new store.
    test=runpy.run_path(str(root/"software/tests/test_example_reference.py"))["test_example_reference_analysis_is_portable_and_read_only"]
    test.__globals__["REFERENCE"]=staged
    os.environ.update({"MPLBACKEND":"Agg","MPLCONFIGDIR":str(out/"mplconfig")})
    tmp=out/"regression-tmp"
    tmp.mkdir()
    test(tmp)
    summary["strict_relocated_test_pass"]=True
    assert hashes(staged)==summary["new_hashes"] and hashes(old_root)==old_hashes
    assert summary["history_states"]==514 and summary["snapshots"]==10
    # Verify the central line using the model's documented z-major node ordering.
    with np.load(new_point/"final_state.npz",allow_pickle=False) as d:
        x,z=d["x_nodes_m"],d["z_nodes_m"]
        assert (len(x),len(z))==(29,28)
        def node(axis,value):
            k=int(np.argmin(np.abs(axis-value)))
            assert abs(axis[k]-value)<=1e-12,(axis,value)
            return k
        ix=node(x,.015)
        lower=node(z,.003)*len(x)+ix
        upper=node(z,.0033)*len(x)+ix
    gap=.0003
    def central(data):
        return np.abs(data["potential_V"][:,upper]-data["potential_V"][:,lower])
    with np.load(old_point/"history.npz",allow_pickle=False) as u,np.load(new_point/"history.npz",allow_pickle=False) as v:
        assert np.array_equal(u["time_s"],v["time_s"]) and len(v["time_s"])==514
        max_field_difference=float(np.max(np.abs(central(u)-central(v)))/(gap*1e5))
        assert max_field_difference<=1e-6 # kV/cm, far below plot/display precision
    manual=(out/"manual-before.md").read_text()
    table=[]
    with np.load(old_point/"snapshots.npz",allow_pickle=False) as u,np.load(new_point/"snapshots.npz",allow_pickle=False) as v:
        assert np.array_equal(u["time_s"],v["time_s"])
        for t,p,q in zip(v["time_s"],central(u),central(v)):
            values=(f"{p:.2f}",f"{p/gap/1e5:.2f}")
            updated=(f"{q:.2f}",f"{q/gap/1e5:.2f}")
            assert values==updated,(t,values,updated)
            assert f"| {t:g} | {updated[0]} | {updated[1]} |" in manual,(t,updated)
            table.append({"time_s":float(t),"voltage_V":updated[0],"field_kV_cm":updated[1]})
    assert len(table)==10
    summary["max_central_history_field_difference_kV_cm"]=max_field_difference
    summary["table"]=table
    anchor="The automated tests cover proposal planning,"
    assert manual.count(anchor)==1
    paragraph=("For the proposed 0.5.0 package, the reference was genuinely regenerated "
               "at versioned producing revision `"+candidate+"`, with simulation-input digest `"+digest+"`. "
               "All 514 history times and ten snapshot times are unchanged; the approved numerical "
               "equivalence bounds and all displayed table entries passed. "
               f"The maximum central field difference from the preceding reference is {max_field_difference:.6g} kV/cm. "
               "The unchanged strict relocated read-only regression passed. The historical figure "
               "is retained on the basis of these quantified comparisons. No new experimental "
               "validation is implied.\n\n")
    (out/"manual-after.md").write_text(manual.replace(anchor,paragraph+anchor))
    summary["publication_approved"]=True
except Exception as error:
    traceback.print_exc()
    summary["failure"]={"type":type(error).__name__,"message":str(error)}
finally:
    (out/"shutdown_summary.json").write_text(json.dumps(summary,indent=2,allow_nan=False)+"\n")
    print("RPC228_SUMMARY "+json.dumps(summary,allow_nan=False),flush=True)
if summary["publication_approved"]:
    (out/"reference-approved").write_text("reviewed numerical equivalence, display agreement and unchanged strict relocated regression passed\n")
if not summary["publication_approved"]:
    raise SystemExit(1)
