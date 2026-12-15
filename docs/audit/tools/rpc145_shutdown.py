"""RPC-145: genuine Example 01 reference regeneration and strict comparison."""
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
candidate="b793cf902ee1912b6d97802aad8a3cd83a859eca"
digest="bf0cd3e0eedbfadd71a67c5f5f93f80a39a234f6b72237e80445cee9c6fe3f58"
assert simulation_code_digest()==digest
point="planar_rpc_2d__p0001"
old_root=root/"results/example_01_rpc_irradiation/reference"
old_point=old_root/"points"/point
generated=out/"generated"
staged=out/"reference"
expected_payloads={
  "diagnostics.npz": "4eca384840858503ffa7c22eced422a38762b163ddfcebb50e6b566874902350",
  "final_state.npz": "0f881df6c792905b8f8e036a7af0fcd80e71caf6e94473507a7cce9948c73aba",
  "history.npz": "0b93721a8aecfc83d9c9725c09206be8d450d313adc5d32afcfcb081494f78d5",
  "snapshots.npz": "c22b46d8a024f4de01958a0944fe5274b774367c2943e194ef07b1deacb15249"
}
relative_files=["region_manifest.json",f"points/{point}/manifest.json"]+[f"points/{point}/{n}" for n in sorted(expected_payloads)]
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def hashes(directory):
    return {name:sha(directory/name) for name in relative_files}
old_manifest=json.loads((old_point/"manifest.json").read_text())
assert old_manifest["simulation_input_digest"]=="cfe25b93480f754e4d74b5552a5f0d109edb19a4893a0a7543b5af46f0b09849"
assert old_manifest["payload_sha256"]==expected_payloads
assert all(sha(old_point/n)==h for n,h in expected_payloads.items())
old_hashes=hashes(old_root)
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
    print("RPC145_SIMULATION_EXIT",proc.returncode,flush=True)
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
    # Reproduction gate is deliberately conservative. If any primitive array
    # differs, retain the genuine run for scientific/manual/figure review.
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
    if summary["exact_primitive_reproduction"]:
        assert summary["history_states"]==514 and summary["snapshots"]==10
        manual=(out/"manual-before.md").read_text()
        anchor="The automated tests cover proposal planning,"
        assert manual.count(anchor)==1
        paragraph=("The reference was subsequently regenerated using scientific revision "
                   "`"+candidate+"` after the numerical reliability corrections. "
                   "The four primitive NPZ files reproduce all prior arrays exactly in the "
                   "verification environment, including the 514-state history and ten snapshots. "
                   "The unchanged read-only relocated-reference regression passed with genuine "
                   "new provenance. The figure and tabulated physical values remain valid.\n\n")
        (out/"manual-after.md").write_text(manual.replace(anchor,paragraph+anchor))
        summary["publication_approved"]=True
except Exception as error:
    traceback.print_exc()
    summary["failure"]={"type":type(error).__name__,"message":str(error)}
finally:
    (out/"shutdown_summary.json").write_text(json.dumps(summary,indent=2,allow_nan=False)+"\n")
    print("RPC145_SUMMARY "+json.dumps(summary,allow_nan=False),flush=True)
if summary["publication_approved"]:
    (out/"reference-approved").write_text("exact primitive reproduction and unchanged strict relocated regression passed\n")
if not summary["completed"] or not summary["strict_relocated_test_pass"]:
    raise SystemExit(1)
