#!/usr/bin/env python3
"""Actual Example 01 GUI preview, plan, one run, analysis and comparison."""
import faulthandler
import hashlib
import json
from pathlib import Path
import sys
import time
import traceback

ROOT = Path(sys.argv[1]).resolve()
RUN_ID = sys.argv[2]
ART = Path(sys.argv[3]).resolve()
PROPOSAL = "example_01_rpc_irradiation"
POINT = "planar_rpc_2d__p0001"
GROUP = ROOT / "results" / PROPOSAL
RUN = GROUP / RUN_ID
REFERENCE = GROUP / "reference"
sys.path[:0] = [str(ROOT / "software/src"), str(ROOT / "software/gui")]
sys.dont_write_bytecode = True
import numpy as np
import mrpc_gui as gui
from mrpc_sim.storage.timing_log import simulation_code_digest

START = time.monotonic()
OUTCOME = {"code": 2, "reason": "not completed"}
NAMES = ["diagnostics.npz", "final_state.npz", "history.npz", "snapshots.npz"]
REL = ["region_manifest.json", f"points/{POINT}/manifest.json"] + [
    f"points/{POINT}/{name}" for name in NAMES
]
def log(*args):
    print(f"{time.monotonic()-START:.3f}s", *args, flush=True)

def hashes(run):
    return {p: hashlib.sha256((run/p).read_bytes()).hexdigest() for p in REL}

def read_manifest(run):
    return json.loads((run/f"points/{POINT}/manifest.json").read_text())

def verify(run):
    region = json.loads((run/"region_manifest.json").read_text())
    manifest = read_manifest(run)
    actual = hashes(run)
    assert region["proposal_id"] == PROPOSAL
    assert region["point_order"] == [POINT]
    assert region["execution"]["status"] == "completed"
    assert manifest["execution"]["completed"] is True
    assert manifest["execution"]["stop_reason"] == "fixed_time_reached"
    assert manifest["execution"]["end_time_s"] == 200
    assert manifest["execution"]["initial_seed_provenance"] is None
    assert manifest["execution"]["resume_checkpoint"] is None
    for name in NAMES:
        assert actual[f"points/{POINT}/{name}"] == manifest["payload_sha256"][name]
    assert set(manifest["payload_sha256"]) == set(NAMES)
    return region, manifest, actual

def compare():
    old_r, old_m, old_h = verify(REFERENCE)
    new_r, new_m, new_h = verify(RUN)
    digest = simulation_code_digest()
    assert digest != old_m["simulation_input_digest"]
    assert new_r["simulation_input_digest"] == new_m["simulation_input_digest"] == digest
    assert new_r["implementation_revision"] == sys.argv[4]
    assert old_m["point"]["physical_fingerprint"] == new_m["point"]["physical_fingerprint"]
    assert old_m["point"]["cfg"] == new_m["point"]["cfg"]
    for key in ("applied_operation_events", "operation_schedule", "recording_policy",
                "effective_solver_settings", "supersteps"):
        assert old_m["execution"][key] == new_m["execution"][key], key
    assert old_h == original_hashes
    assert new_h == raw_before_analysis
    output = {"simulation_input_digest": digest, "reference_hashes": old_h,
              "reproduction_hashes": new_h, "comparisons": {}}
    exact = True
    for name, keys in (
        ("final_state.npz", ("potential_V", "x_nodes_m", "z_nodes_m")),
        ("history.npz", ("time_s", "potential_V")),
        ("snapshots.npz", ("time_s", "potential_V")),
        ("diagnostics.npz", ("time_s", "accepted_dt_s", "max_gap_field_change_fraction")),
    ):
        with np.load(REFERENCE/f"points/{POINT}/{name}", allow_pickle=False) as a, np.load(RUN/f"points/{POINT}/{name}", allow_pickle=False) as b:
            for key in keys:
                x,y = a[key],b[key]
                assert np.all(np.isfinite(x)) and np.all(np.isfinite(y)), key
                equal = np.array_equal(x,y)
                exact &= equal
                info = {"old_shape": list(x.shape), "new_shape": list(y.shape), "equal": equal}
                if x.shape == y.shape and x.size:
                    info["max_abs_difference"] = float(np.max(np.abs(x-y)))
                output["comparisons"][f"{name}:{key}"] = info
    with np.load(RUN/f"points/{POINT}/final_state.npz") as final, np.load(RUN/f"points/{POINT}/snapshots.npz") as snap:
        x,z = final["x_nodes_m"],final["z_nodes_m"]
        assert (len(x),len(z)) == (29,28)
        times = snap["time_s"]
        np.testing.assert_array_equal(times,[0,19,20,21,30,119,120,121,140,200])
        ix,iz0,iz1 = [int(np.argmin(np.abs(a-v))) for a,v in ((x,.015),(z,.003),(z,.0033))]
        np.testing.assert_allclose([x[ix],z[iz0],z[iz1]],[.015,.003,.0033],rtol=0,atol=1e-12)
        values = snap["potential_V"].reshape(-1,len(z),len(x))
        output["centre_gas_voltage_V"] = [[float(t),float(abs(v[iz1,ix]-v[iz0,ix]))] for t,v in zip(times,values)]
    closure = json.loads((RUN/"analysis/common/points"/POINT/"charge_closure.json").read_text())
    assert closure["accepted_state_coverage_source"] == "accepted_potential_history"
    assert not closure["extrapolation_observed"]
    assert (RUN/"analysis/final-state/summary.csv").is_file()
    output["exact_numerical_reproduction"] = bool(exact)
    (ART/"comparison.json").write_text(json.dumps(output,indent=2))
    log("COMPARISON", json.dumps(output["comparisons"]))
    log("CENTRE GAS VOLTAGE V", output["centre_gas_voltage_V"])
    assert exact, "numerical arrays differ; retain evidence, do not replace reference"

assert not RUN.exists()
original_hashes = hashes(REFERENCE)
raw_before_analysis = None
app = None
faulthandler.enable()
faulthandler.dump_traceback_later(20,repeat=True)

def stop(code, reason):
    if OUTCOME["reason"] != "not completed":
        return
    OUTCOME.update(code=code,reason=reason)
    log("STOP", reason)
    if app is not None:
        app.quit()

def bad_dialog(title,message,*args,**kwargs):
    stop(2,f"DIALOG {title}: {message}")
    return False

def confirm(title,message,*args,**kwargs):
    if title == "Simulate proposal" and PROPOSAL in message and phase == "simulation":
        log("authorized single GUI confirmation",title,message)
        return True
    return bad_dialog(title,message,*args,**kwargs)

def activity():
    return app.console.get("1.0","end")

def idle_then(callback,deadline):
    if OUTCOME["reason"] != "not completed":
        return
    if time.monotonic()-START > deadline:
        stop(2,f"deadline in {phase}")
    elif app.worker_active:
        app.after(50,lambda:idle_then(callback,deadline))
    else:
        callback()

def fail_callback(t,v,tb):
    traceback.print_exception(t,v,tb)
    stop(2,"Tk callback exception")

phase = "startup"
try:
    for name in ("showerror","showwarning","showinfo","askokcancel","askretrycancel","askyesnocancel"):
        setattr(gui.messagebox,name,bad_dialog)
    gui.messagebox.askyesno = confirm
    app = gui.MRPCGui()
    app.report_callback_exception = fail_callback
    original_show = app._show_preview
    original_render = app._render_preview
    original_command = app._start_command

    def render(info):
        log("render enter",info["dimension"],info["experiment_id"])
        try:
            result = original_render(info)
            log("render return",result["nodes"])
            return result
        except Exception:
            traceback.print_exc()
            raise

    def show(result):
        original_show(result)
        assert tuple(result["nodes"]) == (29,None,28),result["nodes"]
        log("PREVIEW PASS",result["nodes"])
        app.after(0,plan)

    def start_command(title, command, callback=None):
        log("GUI CHILD",title,command)
        if title == "Proposal simulation":
            assert "--yes" in command
            assert command[command.index("--run-id")+1] == RUN_ID
            assert "--stop-after-steps" not in command
        return original_command(title,command,callback)

    app._render_preview = render
    app._show_preview = show
    app._start_command = start_command

    def preview():
        global phase
        phase = "preview"
        label = next(k for k,v in app.proposal_label_to_id.items() if v == PROPOSAL)
        app.proposal_var.set(label)
        app._proposal_selected()
        assert app._selected_proposal_id() == PROPOSAL
        assert app._selected_experiment()[3] == "planar_rpc_2d"
        log("preview enter")
        app._preview()

    def plan():
        global phase
        phase = "plan"
        app.tabs.select(app.simulation_tab)
        app.sim_proposal_var.set(next(k for k,v in app.proposal_label_to_id.items() if v == PROPOSAL))
        app.result_id_var.set(RUN_ID)
        app.step_limit_var.set("")
        app._plan_proposal()
        idle_then(simulate,35)

    def simulate():
        global phase
        text = activity()
        assert "[Resolve proposal] exit code 0" in text
        assert POINT in text and "200 s" in text and "plan-only: no simulation executed" in text
        assert not RUN.exists()
        log("PLAN PASS")
        phase = "simulation"
        app._simulate_proposal()
        idle_then(load_run,85)

    def load_run():
        global phase,raw_before_analysis
        assert "[Proposal simulation] exit code 0" in activity()
        _,_,raw_before_analysis = verify(RUN)
        log("SIMULATION PASS")
        phase = "load result"
        app.tabs.select(app.analysis_tab)
        label = next(k for k,v in app.analysis_result_paths.items() if v.resolve()==RUN.resolve())
        app.result_dir_var.set(label)
        app._analysis_result_selected()
        idle_then(analyze,95)

    def analyze():
        global phase
        assert app.analysis_timeline is not None
        log("TIMELINE PASS")
        phase = "analysis"
        app._analyze_result()
        idle_then(finish,110)

    def finish():
        assert "[Analyze results] exit code 0" in activity()
        log("ANALYSIS PASS")
        compare()
        stop(0,"GUI preview/plan/run/analysis and exact numerical comparison passed")

    app.after(0,lambda:idle_then(preview,10))
    app.mainloop()
finally:
    faulthandler.cancel_dump_traceback_later()
    if app is not None:
        (ART/"gui-activity.txt").write_text(activity())
        app.destroy()
log("OUTCOME",OUTCOME)
sys.exit(OUTCOME["code"])
