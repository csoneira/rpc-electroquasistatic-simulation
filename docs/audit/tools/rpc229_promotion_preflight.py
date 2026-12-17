"""Read-only final-version reference and resolved-plan verification."""
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
from mrpc_sim.storage.timing_log import simulation_code_digest

root, out = (Path(v).resolve() for v in sys.argv[1:3])
producer = "e110d13dd5cb80e5c2ac69d73ce4bd1333992079"
baseline = "590f34362e1714c8fc4c6d3914689ab5237ec5ae"
expected_parent = "42e89a20f63f5b0056b86350cee82b0c1e14adad"
digest = "6ca925c1df807e7a3758d6186887079d731f81790687edd7c01265bed2839bcd"
point = "points/planar_rpc_2d__p0001/"
expected = {
    "region_manifest.json": "4249f9baa56d249ccf0275137e0dd574dcf393be6a0a50eefbcfca04c9ce137e",
    point+"manifest.json": "d582fb8b5828ab7fd2a1bb0f49255f49973fd9f537b52c36b19b7ea15077b7f0",
    point+"diagnostics.npz": "7dbacc6e5063957a2bca4b1aa8559d5faaf6c27fb49d05bcd8fb50b9f23a7ef7",
    point+"final_state.npz": "4fbf09cf7a19ed28a8f1c6b5c25c90dbc69591556c5b15b3cadfc9ee46764791",
    point+"history.npz": "9eb856cd9133bb20221a88164477848812f84fdbdd6b374d812abedb9381c789",
    point+"snapshots.npz": "3cf3ba9b7344e659f2f5f91f04e9ff0efd054573ce83716c02a336b020d75a4f",
}
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def git(*args):
    return subprocess.check_output(["git","-C",str(root),*args],text=True).strip()

head = git("rev-parse","HEAD")
assert git("rev-parse","HEAD^") == expected_parent
assert not git("status","--porcelain","--untracked-files=all","--ignored")
assert git("rev-parse","v0.4.0^{commit}") == baseline
assert git("diff","--name-only",producer,head,"--","software/src","software/tests","software/orchestration","configs","pyproject.toml") == ""
assert 'version = "0.5.0"' in (root/"pyproject.toml").read_text().splitlines()
audit = runpy.run_path(str(root/"docs/audit/tools/rpc227_preflight.py"))
entries = audit["inventory"](root,head)
assert len(entries)==109 and entries==audit["inventory"](root,producer)
independent, inputs, mismatches = audit["digest_from_git"](root,entries)
assert not mismatches and independent==simulation_code_digest(root)==simulation_code_digest()==digest
(out/"final-input-manifest.json").write_text(json.dumps(inputs,indent=2)+"\n")
ref=root/"results/example_01_rpc_irradiation/reference"
assert {p.relative_to(ref).as_posix() for p in ref.rglob("*") if p.is_file()}==set(expected)
assert all(sha(ref/name)==h for name,h in expected.items())
m=json.loads((ref/(point+"manifest.json")).read_text())
assert m["simulation_input_digest"]==digest and m["execution_environment"]["git_revision"]==producer
assert m["execution"]["completed"] and m["execution"]["end_time_s"]==200.
assert m["execution"]["supersteps"]==511
assert m["payload_sha256"]=={name[len(point):]:h for name,h in expected.items() if name.endswith(".npz")}
prior=Path.home()/"rpc-eqs-audit-artifacts/rpc228-2026-12-17_133716+0200/shutdown_summary.json"
assert sha(prior)=="f89952b6dd8f66c86c0b5c57c16b7a207343a5bf7e5bff55140b3d3d486b0074"
p=json.loads(prior.read_text())
assert p["publication_approved"] and p["numerical_equivalence_pass"] and p["strict_relocated_test_pass"]
assert p["new_hashes"]==expected and p["digest"]==digest and p["candidate"]==producer
assert git("diff","--name-only",baseline,head,"--","software/tests/plan_input_snapshot.py")==""
old=out/"baseline"
assert old.is_dir()
assert 'version = "0.4.0"' in (old/"pyproject.toml").read_text().splitlines()

def snapshot(directory,label):
    env={**os.environ,"PYTHONPATH":str(directory/"software/src"),"PYTHONDONTWRITEBYTECODE":"1"}
    code="import mrpc_sim,pathlib; assert pathlib.Path(mrpc_sim.__file__).resolve().is_relative_to(pathlib.Path.cwd()/'software/src')"
    subprocess.run([sys.executable,"-B","-c",code],cwd=directory,env=env,check=True,timeout=10)
    path=out/(label+".json")
    with path.open("wb") as stream:
        subprocess.run([sys.executable,"-B",str(directory/"software/tests/plan_input_snapshot.py"),str(directory)],cwd=directory,env=env,stdout=stream,check=True,timeout=45)
    return path,json.loads(path.read_text())
a,old_plan=snapshot(old,"baseline-plan")
b,new_plan=snapshot(root,"candidate-plan")
different=[name for name in sorted(set(old_plan)|set(new_plan)) if old_plan.get(name)!=new_plan.get(name)]
def counts(plan):
    return {"proposals":len(plan),"points":sum(len(x["points"]) for x in plan.values())}
summary={"candidate":head,"baseline":baseline,"producer":producer,"digest":digest,
         "old_counts":counts(old_plan),"new_counts":counts(new_plan),"baseline_plan_sha256":sha(a),
         "candidate_plan_sha256":sha(b),"different_proposals":different,
         "exact_plan_reproduction":a.read_bytes()==b.read_bytes(),"reference_hashes":expected,
         "reference_verified":True,"prior_strict_regression_verified":True,"electrical_solver_calls":0}
summary["preflight_pass"]=bool(summary["exact_plan_reproduction"] and not different and summary["new_counts"]["points"]>0 and not git("status","--porcelain","--untracked-files=all","--ignored"))
(out/"promotion-preflight.json").write_text(json.dumps(summary,indent=2,allow_nan=False)+"\n")
print(json.dumps(summary,allow_nan=False),flush=True)
raise SystemExit(0 if summary["preflight_pass"] else 1)
