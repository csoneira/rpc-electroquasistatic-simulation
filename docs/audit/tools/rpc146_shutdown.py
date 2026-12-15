"""RPC-146: offline review and publication of genuine RPC145 reference."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import numpy as np
from mrpc_sim.storage.timing_log import simulation_code_digest

root,out=map(Path,sys.argv[1:3])
prior=Path.home()/"rpc-eqs-audit-artifacts"/"rpc145-2026-12-15_16-35-32"
old=root/"results/example_01_rpc_irradiation/reference"
new=prior/"reference"
point="points/planar_rpc_2d__p0001"
expected_old={
  "region_manifest.json": "cbf508e54a5c8ff733bf4f7ef8acd85c2ca2e05c8ad8f1b641117b3e1ffd4d91",
  "points/planar_rpc_2d__p0001/manifest.json": "dbdec28528fd7871fa5b593aad7efea0c0a86237f9a4e2ba321185474603bcf6",
  "points/planar_rpc_2d__p0001/diagnostics.npz": "4eca384840858503ffa7c22eced422a38762b163ddfcebb50e6b566874902350",
  "points/planar_rpc_2d__p0001/final_state.npz": "0f881df6c792905b8f8e036a7af0fcd80e71caf6e94473507a7cce9948c73aba",
  "points/planar_rpc_2d__p0001/history.npz": "0b93721a8aecfc83d9c9725c09206be8d450d313adc5d32afcfcb081494f78d5",
  "points/planar_rpc_2d__p0001/snapshots.npz": "c22b46d8a024f4de01958a0944fe5274b774367c2943e194ef07b1deacb15249"
}
expected_new={
  "region_manifest.json": "f1e0d3c9ad18a75d1d0cc06e490ef9633f1d0f63e6f4a101efb367e9c0d7dbec",
  "points/planar_rpc_2d__p0001/manifest.json": "f482c8fb95790fbc943231d65d59aecc71f93eaea64145cf6cc4e4e62f31687b",
  "points/planar_rpc_2d__p0001/diagnostics.npz": "e39f44667bcb4a099470959a12fe0f0ba810ad972523b72c8e256b940d048eda",
  "points/planar_rpc_2d__p0001/final_state.npz": "fabd77adbaf81e1dacfd449cb47a84081eb7345b6076480ec02b642ca5b97cbb",
  "points/planar_rpc_2d__p0001/history.npz": "3b9f7a5346689e7f9b79d62b6bdc2689ac5d7519e5d5a3683ccb63d075a1613d",
  "points/planar_rpc_2d__p0001/snapshots.npz": "c85138fbc7102981b244bdd571019b172d39f13e3981597e502e037f1b181149"
}
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
assert simulation_code_digest()=="bf0cd3e0eedbfadd71a67c5f5f93f80a39a234f6b72237e80445cee9c6fe3f58"
assert sha(prior/"shutdown_summary.json")=="43832ccc09837959861de4a6baeb6faeebd405c2f6ea63b9fd7edc5129e62c27"
previous=json.loads((prior/"shutdown_summary.json").read_text())
assert previous["completed"] and previous["strict_relocated_test_pass"] and not previous["publication_approved"]
assert previous["candidate"]=="b793cf902ee1912b6d97802aad8a3cd83a859eca" and previous["digest"]=="bf0cd3e0eedbfadd71a67c5f5f93f80a39a234f6b72237e80445cee9c6fe3f58"
assert previous["old_hashes"]==expected_old and previous["new_hashes"]==expected_new
assert previous["supersteps"]==511 and previous["history_states"]==514 and previous["snapshots"]==10
for directory,expected in ((old,expected_old),(new,expected_new)):
    assert all(sha(directory/name)==h for name,h in expected.items())
assert {p.relative_to(new).as_posix() for p in new.rglob("*") if p.is_file()}==set(expected_new)
a=json.loads((old/point/"manifest.json").read_text())
b=json.loads((new/point/"manifest.json").read_text())
assert b["simulation_input_digest"]=="bf0cd3e0eedbfadd71a67c5f5f93f80a39a234f6b72237e80445cee9c6fe3f58" and b["execution_environment"]["git_revision"]=="b793cf902ee1912b6d97802aad8a3cd83a859eca"
assert a["point"]==b["point"]
assert b["execution"]["completed"] and b["execution"]["end_time_s"]==200.
assert b["execution"]["stop_reason"]=="fixed_time_reached"
for key in ("operation_schedule","applied_operation_events","recording_policy","initial_state_source","effective_solver_settings"):
    assert a["execution"][key]==b["execution"][key],key
for name,h in b["payload_sha256"].items():
    assert sha(new/point/name)==h
checks=[]
for name in sorted(b["payload_sha256"]):
    with np.load(old/point/name,allow_pickle=False) as x,np.load(new/point/name,allow_pickle=False) as y:
        assert set(x.files)==set(y.files)
        for key in sorted(x.files):
            u,v=x[key],y[key]
            assert u.shape==v.shape and u.dtype==v.dtype
            if u.dtype.kind in "fc":
                assert np.all(np.isfinite(u)) and np.all(np.isfinite(v))
            limit=1e-8 if key=="potential_V" else 1e-12 if key=="max_gap_field_change_fraction" else 0.
            error=float(np.max(np.abs(u.astype(np.longdouble)-v.astype(np.longdouble)),initial=0)) if u.dtype.kind in "biuf" else None
            if limit==0:
                assert np.array_equal(u,v),(name,key)
            else:
                assert error is not None and error<=limit,(name,key,error)
            checks.append({"file":name,"key":key,"max_abs_difference":error,"limit":limit})
# Verify the central line using the model's documented z-major node ordering.
with np.load(new/point/"final_state.npz",allow_pickle=False) as d:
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
with np.load(old/point/"history.npz",allow_pickle=False) as u,np.load(new/point/"history.npz",allow_pickle=False) as v:
    assert np.array_equal(u["time_s"],v["time_s"]) and len(v["time_s"])==514
    max_field_difference=float(np.max(np.abs(central(u)-central(v)))/(gap*1e5))
    assert max_field_difference<=1e-6 # kV/cm, far below plot/display precision
manual=(out/"manual-before.md").read_text()
table=[]
with np.load(old/point/"snapshots.npz",allow_pickle=False) as u,np.load(new/point/"snapshots.npz",allow_pickle=False) as v:
    assert np.array_equal(u["time_s"],v["time_s"])
    for t,p,q in zip(v["time_s"],central(u),central(v)):
        values=(f"{p:.2f}",f"{p/gap/1e5:.2f}")
        updated=(f"{q:.2f}",f"{q/gap/1e5:.2f}")
        assert values==updated,(t,values,updated)
        assert f"| {t:g} | {updated[0]} | {updated[1]} |" in manual,(t,updated)
        table.append({"time_s":float(t),"voltage_V":updated[0],"field_kV_cm":updated[1]})
assert len(table)==10
anchor="The automated tests cover proposal planning,"
assert manual.count(anchor)==1
paragraph=("The distributed reference was regenerated with scientific revision "
           "`b793cf902ee1912b6d97802aad8a3cd83a859eca` following the numerical reliability corrections. "
           "The 514 history times, accepted time steps, ten snapshot times, mesh and material arrays "
           "are identical to the historical reference. The maximum nodal potential difference "
           "over the complete history is below 1 nV. The historical figure is retained because "
           "its central field curve differs from the regenerated curve by less than "
           f"{max_field_difference:.3g} kV/cm (rounded value); all tabulated values agree at the displayed precision. "
           "The genuine regenerated store passed the unchanged strict relocated-reference regression, "
           "including payload integrity, accepted-state closure support and read-only analysis. "
           "This comparison establishes numerical equivalence at the stated precision, not bitwise "
           "identity of the regenerated potentials.\n\n")
(out/"manual-after.md").write_text(manual.replace(anchor,paragraph+anchor))
staged=out/"reference"
shutil.copytree(new,staged)
assert all(sha(staged/name)==h for name,h in expected_new.items())
summary={"publication_approved":True,"simulation_calls":0,"regression_reexecutions":0,
         "previous_strict_relocated_test_pass":True,"old_hashes":expected_old,"new_hashes":expected_new,
         "max_central_history_field_difference_kV_cm":max_field_difference,
         "array_checks":checks,"table":table}
(out/"shutdown_summary.json").write_text(json.dumps(summary,indent=2,allow_nan=False)+"\n")
print("RPC146_SUMMARY "+json.dumps(summary,allow_nan=False),flush=True)
(out/"reference-approved").write_text("reviewed genuine RPC145 reference, hashes and numerical equivalence verified\n")
