#!/usr/bin/env python3
"""One-shot diagnostic of actual Example 01 preview; no simulation or writes to inputs.

Run with an external timeout. Dialogs are logged instead of displayed ONLY in
this diagnostic driver; unexpected dialogs fail the diagnostic, never approve.
"""
import faulthandler
import os
from pathlib import Path
import sys
import time
import traceback

START = time.monotonic()
ROOT = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(ROOT / "software/src"), str(ROOT / "software/gui")]
sys.dont_write_bytecode = True

def log(*args):
    print(f"{time.monotonic() - START:7.3f}s", *args, flush=True)

faulthandler.enable()
faulthandler.dump_traceback_later(8, repeat=True)
app = None
outcome = {"code": 2, "reason": "no completion"}

def stop(code, reason):
    if outcome["reason"] != "no completion":
        return
    outcome.update(code=code, reason=reason)
    log("STOP", reason)
    if app is not None:
        app.quit()

try:
    log("import GUI")
    import mrpc_gui as gui

    def unexpected_dialog(title, message, *args, **kwargs):
        stop(2, f"DIALOG {title}: {message}")
        return False

    for name in ("showerror", "showwarning", "showinfo", "askyesno",
                 "askokcancel", "askretrycancel", "askyesnocancel"):
        setattr(gui.messagebox, name, unexpected_dialog)

    log("construct GUI")
    app = gui.MRPCGui()
    original_render = app._render_preview
    original_show = app._show_preview

    def render(info):
        log("render enter", info["dimension"], info["experiment_id"])
        try:
            result = original_render(info)
            log("render return", result.get("nodes"), "3D slice", result.get("is_3d_slice"))
            return result
        except Exception:
            traceback.print_exc()
            raise

    def show(result):
        log("show enter")
        original_show(result)
        log("show return")
        nodes = tuple(result.get("nodes", ()))
        if nodes != (29, None, 28):
            stop(2, f"unexpected preview mesh: {nodes}")
        else:
            stop(0, f"preview completed: {nodes}")

    def callback_exception(exc_type, exc_value, tb):
        traceback.print_exception(exc_type, exc_value, tb)
        stop(2, "Tk callback exception")

    app._render_preview = render
    app._show_preview = show
    app.report_callback_exception = callback_exception

    def begin():
        label = next(k for k, v in app.proposal_label_to_id.items()
                     if v == "example_01_rpc_irradiation")
        app.proposal_var.set(label)
        log("proposal select enter")
        app._proposal_selected()
        log("proposal select return")
        selected = app._selected_experiment()
        assert app._selected_proposal_id() == "example_01_rpc_irradiation"
        assert selected[3] == "planar_rpc_2d"
        wait_until_idle()

    def wait_until_idle():
        if outcome["reason"] != "no completion":
            return
        if app.worker_active:
            if time.monotonic() - START > 10:
                stop(2, "startup analysis worker did not become idle within 10 s")
                return
            app.after(50, wait_until_idle)
            return
        log("startup worker idle; preview enter")
        app._preview()
        log("preview callback return", app.worker_active)
        if not app.worker_active and outcome["reason"] == "no completion":
            stop(2, "preview returned without worker or completion")

    app.after(0, begin)
    app.after(18000, lambda: stop(2, "GUI deadline; external timeout still authoritative"))
    app.mainloop()
    log("outcome", outcome)
    try:
        log("activity:\n" + app.console.get("1.0", "end"))
    except Exception:
        traceback.print_exc()
finally:
    faulthandler.cancel_dump_traceback_later()
    if app is not None:
        app.destroy()
sys.exit(outcome["code"])
