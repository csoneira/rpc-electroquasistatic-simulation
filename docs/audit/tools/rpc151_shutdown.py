"""RPC-151: pre-promotion resolved-input and reference provenance preflight; no solve."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from collections import Counter
from mrpc_sim.storage.timing_log import simulation_code_digest

root,out=map(Path,sys.argv[1:3])
candidate="d88c9e9c645af9d15ae3e07012d362341ce58014"
baseline="79befcbd3c07bfe4e1918757073c3cc0e98ecf7c"
producer="07e4e9077ed8804b90c6e8bf7e16039c65da8120"
digest="e581e43b6fa3a5d68cc15f93b914a0bff2f506f4ce623f4c23f20cfd804e8620"
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def git(*args):
    return subprocess.check_output(["git","-C",str(root),*args],text=True).strip()
assert git("rev-parse","HEAD")==candidate
assert git("rev-parse",candidate+"^")==producer
assert simulation_code_digest()==digest
assert 'version = "0.4.0"' in (root/"pyproject.toml").read_text().splitlines()
reference=root/"results/example_01_rpc_irradiation/reference"
expected={
  "region_manifest.json": "c8dbf2d8b6ee185ad858e975734583021b04ddda0fed215d6cde1a2bf69fc08e",
  "points/planar_rpc_2d__p0001/manifest.json": "95b09312abe6cbd18cd20f1a77995fee9fed653752070102f99eeb3d3f0cac83",
  "points/planar_rpc_2d__p0001/diagnostics.npz": "e39f44667bcb4a099470959a12fe0f0ba810ad972523b72c8e256b940d048eda",
  "points/planar_rpc_2d__p0001/final_state.npz": "fabd77adbaf81e1dacfd449cb47a84081eb7345b6076480ec02b642ca5b97cbb",
  "points/planar_rpc_2d__p0001/history.npz": "3b9f7a5346689e7f9b79d62b6bdc2689ac5d7519e5d5a3683ccb63d075a1613d",
  "points/planar_rpc_2d__p0001/snapshots.npz": "c85138fbc7102981b244bdd571019b172d39f13e3981597e502e037f1b181149"
}
assert len(expected)==6
assert all(sha(reference/name)==h for name,h in expected.items())
assert {p.relative_to(reference).as_posix() for p in reference.rglob("*") if p.is_file()}==set(expected)
m=json.loads((reference/"points/planar_rpc_2d__p0001/manifest.json").read_text())
assert m["simulation_input_digest"]==digest and m["execution_environment"]["git_revision"]==producer
assert m["execution"]["completed"] and m["execution"]["end_time_s"]==200.
assert m["execution"]["supersteps"]==511
assert all(expected["points/planar_rpc_2d__p0001/"+name]==h for name,h in m["payload_sha256"].items())
prior=Path.home()/"rpc-eqs-audit-artifacts"/"rpc150-2026-12-16_07-53-28"/"shutdown_summary.json"
assert sha(prior)=="6a00811ce5e6d4cf989f9faa8702116e0c6ed308aceeca0ec9f4996a8c4b2b9c"
p=json.loads(prior.read_text())
assert p["publication_approved"] and p["exact_primitive_reproduction"] and p["strict_relocated_test_pass"]
assert p["new_hashes"]==expected and p["digest"]==digest and p["candidate"]==producer
# Snapshot code and configuration inputs must be identical across the two
# revisions. Use each revision's own source in isolated subprocesses.
assert git("diff","--name-only",baseline,candidate,"--","configs","software/tests/plan_input_snapshot.py")==""
old=out/"baseline"
assert old.is_dir()
assert 'version = "0.3.0"' in (old/"pyproject.toml").read_text().splitlines()
def snapshot(directory,label):
    env={**os.environ,"PYTHONPATH":str(directory/"software/src"),"PYTHONDONTWRITEBYTECODE":"1"}
    code="import mrpc_sim,pathlib; assert pathlib.Path(mrpc_sim.__file__).resolve().is_relative_to(pathlib.Path.cwd()/'software/src')"
    subprocess.run([sys.executable,"-c",code],cwd=directory,env=env,check=True,timeout=10)
    path=out/(label+".json")
    with path.open("wb") as stream:
        subprocess.run([sys.executable,str(directory/"software/tests/plan_input_snapshot.py"),str(directory)],cwd=directory,env=env,stdout=stream,check=True,timeout=45)
    return path,json.loads(path.read_text())
a,old_plan=snapshot(old,"baseline-plan")
b,new_plan=snapshot(root,"candidate-plan")
different=[name for name in sorted(set(old_plan)|set(new_plan)) if old_plan.get(name)!=new_plan.get(name)]
counts=lambda plan:{"proposals":len(plan),"points":sum(len(x["points"]) for x in plan.values())}
summary={"candidate":candidate,"baseline":baseline,"producer":producer,"digest":digest,
         "old_counts":counts(old_plan),"new_counts":counts(new_plan),"baseline_plan_sha256":sha(a),
         "candidate_plan_sha256":sha(b),"different_proposals":different,
         "exact_plan_reproduction":a.read_bytes()==b.read_bytes(),"reference_hashes":expected,
         "reference_verified":True,"prior_strict_regression_verified":True,"electrical_solver_calls":0}
summary["preflight_pass"]=bool(summary["exact_plan_reproduction"] and not different and summary["new_counts"]["points"]>0)
(out/"shutdown_summary.json").write_text(json.dumps(summary,indent=2,allow_nan=False)+"\n")
print("RPC151_SUMMARY "+json.dumps(summary,allow_nan=False),flush=True)
if not summary["preflight_pass"]:
    raise SystemExit(1)
