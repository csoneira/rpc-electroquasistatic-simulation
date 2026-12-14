#!/usr/bin/env python3
"""Proposal-first Tk GUI for MRPC physical and computational setups."""
from __future__ import annotations

import json
import math
import os
import csv
from dataclasses import replace
from pathlib import Path
import queue
import random
import re
import secrets
import subprocess
import sys
import tempfile
import threading
import tkinter as tk
import warnings
import zipfile
from tkinter import filedialog, messagebox, ttk

# The interactive 3D view is rendered on a Tk canvas; Matplotlib's optional
# Axes3D toolkit is not used by this GUI. Suppress only its import warning,
# which can appear when both system and user Matplotlib installs are present.
warnings.filterwarnings(
    "ignore",
    message=r"Unable to import Axes3D.*",
    category=UserWarning,
    module=r"matplotlib\.projections",
)

ROOT = Path(__file__).resolve().parents[2]
SOURCE_ROOT = ROOT / "software" / "src"
CONFIG_ROOT = ROOT / "configs"
PROPOSAL_ROOT = CONFIG_ROOT / "specific" / "proposals"
RESULTS_ROOT = ROOT / "results"
RUNNER = ROOT / "software" / "orchestration" / "run_proposal.py"
ANALYZER = ROOT / "software" / "orchestration" / "analyze_proposal.py"
GUI_FIGURES = ROOT / "software" / "gui" / "figures"
DOMAIN_PARAMETER_ALIASES = (
    "domain_x0_mm", "domain_y0_mm", "domain_z0_mm",
    "domain_delta_x_mm", "domain_delta_y_mm", "domain_delta_z_mm",
)


FRIENDLY_NAMES = {
    "gap_mm": "Gas gap width (mm)",
    "glass_thickness_mm": "Glass thickness (mm)",
    "domain_mm": "Detector width (mm)",
    "n_gaps": "Number of gas gaps",
    "voltage_per_gap_V": "Applied voltage per gap (V)",
    "rho_ohm_cm": "Glass resistivity (ohm cm)",
    "rate_Hz_cm2": "Incident rate (Hz/cm²)",
    "epsilon_r_glass": "Glass relative permittivity",
    "epsilon_r_spacer": "Spacer relative permittivity",
    "epsilon_r_gas": "Gas relative permittivity",
    "sigma_gas_S_m": "Gas conductivity (S/m)",
    "sigma_spacer_S_m": "Spacer conductivity (S/m)",
    "layout": "Spacer layout",
    "spacer_shape": "Spacer shape",
    "spacer_width_mm": "Spacer width (mm)",
    "fishing_line_diameter_mm": "Fishing-line diameter (mm)",
    "deposited_charge_model": "Deposited-charge closure",
    "irradiation_profile": "Irradiation profile",
    "irradiation_normalization": "Profile normalization",
    "initial_hv_scale": "Initial HV scale",
    "initial_flux_scale": "Initial flux scale",
    "events": "Scheduled HV and flux changes",
    "dt_initial_s": "Initial timestep (s)",
    "dt_min_s": "Minimum timestep (s)",
    "dt_max_s": "Maximum timestep (s)",
    "x_fine_dx_mm": "Fine x spacing (mm)",
    "x_medium_dx_mm": "Medium x spacing (mm)",
    "x_coarse_dx_mm": "Coarse x spacing (mm)",
    "z_gap_dz_mm": "Gas-gap z spacing (mm)",
    "z_glass_dz_mm": "Glass z spacing (mm)",
    "fine_dx_mm": "Fine spacing (mm)",
    "medium_dx_mm": "Medium spacing (mm)",
    "coarse_dx_mm": "Coarse spacing (mm)",
    "fine_halfwidth_mm": "Fine-refinement half-width (mm)",
    "medium_halfwidth_mm": "Medium-refinement half-width (mm)",
    "residual_inf_A": "Equilibrium residual tolerance (A)",
    "min_time_s": "Minimum simulated time (s)",
    "max_time_s": "Maximum simulated time (s)",
    "consecutive_steps": "Required consecutive equilibrium steps",
    "domain_x0_mm": "DOMAIN center x₀ (mm)",
    "domain_y0_mm": "DOMAIN center y₀ (mm)",
    "domain_z0_mm": "DOMAIN center z₀ (mm)",
    "domain_delta_x_mm": "DOMAIN width ΔX (mm)",
    "domain_delta_y_mm": "DOMAIN depth ΔY (mm)",
    "domain_delta_z_mm": "DOMAIN height ΔZ (mm)",
    "dimension": "Simulation dimension",
    "slice_theta_deg": "2D slice angle θ (degrees)",
    "slice_b_mm": "2D slice offset b (mm)",
}

CHOICES = {
    "dimension": ("2D", "3D"),
    "layout": ("aligned", "staggered"),
    "spacer_shape": ("disk", "fishing_line"),
    "disk_profile": ("flat", "trapezoid"),
    "irradiation_profile": ("uniform", "gaussian", "box", "square", "delta"),
    "irradiation_normalization": ("mean", "peak"),
}


# Keep path traversal hidden from the normal user-facing forms.
def _walk_leaves(node, prefix=""):
    if isinstance(node, dict):
        for key, value in node.items():
            if key.startswith("_"):
                continue
            yield from _walk_leaves(value, f"{prefix}.{key}" if prefix else key)
    else:
        # Keep arrays (notably 3D spacer coordinates) as one editable JSON
        # value. Expanding every element into a widget makes proposal changes
        # create hundreds of controls and can freeze the Tk event loop.
        yield prefix, node


def _get_path(node, dotted):
    current = node
    for part in dotted.split("."):
        current = current[int(part)] if isinstance(current, list) else current[part]
    return current


def _set_path(node, dotted, value):
    parts = dotted.split(".")
    current = node
    for i, part in enumerate(parts[:-1]):
        nxt = parts[i + 1]
        if isinstance(current, list):
            slot = int(part)
            while len(current) <= slot:
                current.append(None)
            if current[slot] is None:
                current[slot] = [] if nxt.isdigit() else {}
            current = current[slot]
        else:
            if part not in current or current[part] is None:
                current[part] = [] if nxt.isdigit() else {}
            current = current[part]
    final = parts[-1]
    if isinstance(current, list):
        slot = int(final)
        while len(current) <= slot:
            current.append(None)
        current[slot] = value
    else:
        current[final] = value


def _read_json(path: Path) -> dict:
    """Read one JSON setup file for the form editor."""
    with path.open(encoding="utf-8") as stream:
        value = json.load(stream)
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object in {path}")
    return value


def _write_json(path: Path, value: dict) -> None:
    path = path.resolve()
    if not path.is_relative_to(CONFIG_ROOT.resolve()):
        raise ValueError("Configuration writes are restricted to configs/.")
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as stream:
        json.dump(value, stream, indent=2, ensure_ascii=False)
        stream.write("\n")
        temp = Path(stream.name)
    temp.replace(path)


def _human_label(path: str, alias: str) -> str:
    if alias in FRIENDLY_NAMES:
        return FRIENDLY_NAMES[alias]
    leaf = path.split(".")[-1] if not path.startswith("@point.") else alias
    if leaf in FRIENDLY_NAMES:
        return FRIENDLY_NAMES[leaf]
    words = re.sub(r"([a-z])([A-Z])", r"\1 \2", leaf).replace("_", " ").strip()
    label = words[:1].upper() + words[1:]
    if path.startswith("geometry3d."):
        return "3D " + label
    if path.startswith("world3d."):
        return "3D WORLD " + label
    return label


def _parameter_group(domain: str, path: str, alias: str) -> str:
    if domain == "physical":
        if path == "physical_program.events":
            return "HV and Flux Program"
        if path.startswith("physical_program.") or path.startswith("operations."):
            return "HV and Flux Program"
        if alias in {"rate_Hz_cm2", "baseline_rate_Hz_cm2", "noise_rate_Hz_cm2", "irradiation_profile", "irradiation_normalization"} or path.startswith("irradiation."):
            return "Irradiation"
        if path.startswith(("geometry.", "geometry3d.", "world.", "world3d.", "hv_feed.")):
            return "Geometry"
        if alias == "voltage_per_gap_V" or path.endswith("voltage_per_gap_V"):
            return "HV and Flux Program"
        if path.startswith(("electrical.", "materials.", "environment.")) or path.endswith(("epsilon_r", "sigma_S_m", "resistivity_ohm_cm")):
            return "Materials"
        if path.startswith(("rate_loading.", "avalanche.", "deposition.")) or alias == "deposited_charge_model":
            return "Charge Closure"
        return "Other Physical Settings"
    if path.startswith(("mesh.", "temporal2d.mesh.", "temporal3d.mesh.")):
        return "Mesh"
    if path.startswith(("stopping.", "simulation.stopping.")) or path.endswith(("end_time_s", "max_time_s")):
        return "Stopping"
    if path.startswith(("outputs.", "recording.", "plotting.")):
        return "Outputs and Recording"
    if path.startswith(("temporal2d.", "temporal3d.", "simulation.", "solver.")):
        return "Solver and Time Integration"
    if path.startswith("domain.") or alias.startswith("domain_"):
        return "Simulation DOMAIN"
    if alias == "dimension":
        return "Simulation Dimension"
    return "Other Computational Settings"


def _full_world_domain_defaults(cfg: dict) -> dict[str, float]:
    """Return center/extent controls matching the complete configured WORLD."""
    from mrpc_sim.stage0_setup.rpc_world import _world_bounds_and_origin

    bounds, _, _, _ = _world_bounds_and_origin(cfg)
    world3d = cfg.get("world3d", {}) or {}
    if "y_min_mm" in world3d and "y_max_mm" in world3d:
        y_min_mm, y_max_mm = float(world3d["y_min_mm"]), float(world3d["y_max_mm"])
    else:
        y_width = float(cfg["geometry"].get(
            "domain_y_mm", cfg["geometry"]["domain_mm"]
        ))
        y_min_mm, y_max_mm = -0.5 * y_width, 0.5 * y_width
    return {
        "domain_x0_mm": 0.5 * (bounds.x_min_m + bounds.x_max_m) * 1e3,
        "domain_y0_mm": 0.5 * (y_min_mm + y_max_mm),
        "domain_z0_mm": 0.5 * (bounds.z_min_m + bounds.z_max_m) * 1e3,
        "domain_delta_x_mm": bounds.width_m * 1e3,
        "domain_delta_y_mm": y_max_mm - y_min_mm,
        "domain_delta_z_mm": bounds.height_m * 1e3,
    }


def _effective_settings(proposal: dict, experiment: dict) -> tuple[dict, dict, dict]:
    fixed = dict(proposal.get("fixed", {}))
    axes = {key: list(values) for key, values in proposal.get("axes", {}).items()}
    coupled = {key: list(values) for key, values in proposal.get("coupled_axes", {}).items()}
    for key, value in experiment.get("fixed", {}).items():
        fixed[key] = value
        axes.pop(key, None)
        coupled.pop(key, None)
    for key, values in experiment.get("axes", {}).items():
        fixed.pop(key, None)
        coupled.pop(key, None)
        axes[key] = list(values)
    for key, values in experiment.get("coupled_axes", {}).items():
        fixed.pop(key, None)
        axes.pop(key, None)
        coupled[key] = list(values)
    return fixed, axes, coupled


class ScrollFrame(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.canvas = tk.Canvas(self, highlightthickness=0)
        self.scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.body = ttk.Frame(self.canvas)
        self.window = self.canvas.create_window((0, 0), window=self.body, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self._scrollregion_job = None
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.scrollbar.grid(row=0, column=1, sticky="ns")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self.body.bind("<Configure>", self._schedule_scrollregion_update)
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self.window, width=e.width))
        self.canvas.bind_all("<MouseWheel>", self._wheel)

    def _schedule_scrollregion_update(self, _event=None):
        if self._scrollregion_job is None:
            self._scrollregion_job = self.after_idle(self._update_scrollregion)

    def _update_scrollregion(self):
        self._scrollregion_job = None
        if self.winfo_exists():
            self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _wheel(self, event):
        if self.winfo_ismapped():
            self.canvas.yview_scroll(int(-event.delta / 120), "units")


class ParameterField:
    """Friendly value editor and optional scan-axis controls for one setup value."""

    def __init__(self, parent, pane: "ParameterPane", alias: str, candidate: dict, state: dict):
        self.pane = pane
        self.alias = alias
        self.candidate = candidate
        self.original_value = candidate.get("default")
        self.group = candidate["group"]
        self.frame = ttk.Frame(parent, padding=(6, 4))
        self.frame.columnconfigure(1, weight=1)
        self.title = ttk.Label(self.frame, text=candidate["label"], width=34, anchor="w")
        self.title.grid(row=0, column=0, sticky="w", padx=(0, 6))
        self.value_kind = type(state.get("value"))
        self.value_var = tk.StringVar(value=self._format(state.get("value")))
        self.value_var.trace_add("write", lambda *_: self.pane.app._mark_proposal_dirty())
        choices = self._choices()
        if isinstance(state.get("value"), bool):
            self.bool_var = tk.BooleanVar(value=bool(state.get("value")))
            self.bool_var.trace_add("write", lambda *_: self.pane.app._mark_proposal_dirty())
            self.value_widget = ttk.Checkbutton(self.frame, text="Enabled", variable=self.bool_var)
        elif choices:
            self.bool_var = None
            self.value_widget = ttk.Combobox(self.frame, textvariable=self.value_var, values=choices, width=26)
        else:
            self.bool_var = None
            self.value_widget = ttk.Entry(self.frame, textvariable=self.value_var, width=34)
        self.value_widget.grid(row=0, column=1, sticky="ew", padx=(0, 8))
        self.scan_var = tk.BooleanVar(value=state.get("mode") == "variable")
        self.scan_check = ttk.Checkbutton(self.frame, text="Scan this parameter", variable=self.scan_var, command=self._toggle_scan)
        self.scan_check.grid(row=0, column=2, sticky="w")

        self.axis_frame = ttk.Frame(self.frame)
        self.axis_controls_built = False
        self.initial_axis = list(state.get("axis", []))
        self.initial_value = state.get("value")
        if self.scan_var.get():
            self._build_axis_controls()
            self.axis_frame.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(5, 1))

    def _build_axis_controls(self):
        if self.axis_controls_built:
            return
        ttk.Label(self.axis_frame, text="From").grid(row=0, column=0, sticky="w")
        ttk.Label(self.axis_frame, text="To").grid(row=0, column=2, sticky="w", padx=(8, 0))
        ttk.Label(self.axis_frame, text="Points").grid(row=0, column=4, sticky="w", padx=(8, 0))
        axis = self.initial_axis
        numeric_axis = bool(axis) and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in axis)
        fixed_value = self.initial_value
        default_min = min(axis) if numeric_axis else fixed_value if isinstance(fixed_value, (int, float)) and not isinstance(fixed_value, bool) else ""
        default_max = max(axis) if numeric_axis else default_min
        self.minimum = tk.StringVar(value=str(default_min) if default_min != "" else "")
        self.maximum = tk.StringVar(value=str(default_max) if default_max != "" else "")
        self.count = tk.StringVar(value=str(len(axis) if axis else 3))
        default_choices = ", ".join(str(value) for value in axis) if axis and not numeric_axis else ""
        if self.alias == "dimension" and not axis:
            default_choices = "2D, 3D"
        self.choices_var = tk.StringVar(value=default_choices)
        for variable in (self.minimum, self.maximum, self.count, self.choices_var):
            variable.trace_add("write", lambda *_: self.pane.app._mark_proposal_dirty())
        ttk.Entry(self.axis_frame, textvariable=self.minimum, width=11).grid(row=0, column=1, sticky="w")
        ttk.Entry(self.axis_frame, textvariable=self.maximum, width=11).grid(row=0, column=3, sticky="w")
        ttk.Entry(self.axis_frame, textvariable=self.count, width=5).grid(row=0, column=5, sticky="w")
        ttk.Label(self.axis_frame, text="Choices (optional; comma-separated, e.g. aligned, staggered)").grid(row=1, column=0, columnspan=6, sticky="w", pady=(4, 0))
        ttk.Entry(self.axis_frame, textvariable=self.choices_var).grid(row=2, column=0, columnspan=6, sticky="ew", pady=(2, 1))
        self.axis_frame.columnconfigure(5, weight=1)
        self.axis_controls_built = True

    @staticmethod
    def _format(value):
        if value is None:
            return ""
        if isinstance(value, (list, dict)):
            return json.dumps(value, ensure_ascii=False)
        if isinstance(value, bool):
            return "true" if value else "false"
        return str(value)

    def _choices(self):
        for known, values in CHOICES.items():
            if self.alias == known or self.candidate["path"].endswith("." + known):
                return values
        return ()

    def _toggle_scan(self):
        if self.scan_var.get():
            self._build_axis_controls()
            self.axis_frame.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(5, 1))
        else:
            self.axis_frame.grid_remove()
        self.pane.app._mark_proposal_dirty()

    def _value(self):
        if self.bool_var is not None:
            return bool(self.bool_var.get())
        raw = self.value_var.get().strip()
        original = self.candidate.get("default")
        if raw == "":
            return None
        if isinstance(original, bool):
            return raw.lower() in {"1", "true", "yes", "on"}
        if isinstance(original, int) and not isinstance(original, bool):
            return int(raw)
        if isinstance(original, float):
            return float(raw)
        if isinstance(original, (list, dict)) or (raw[:1] in "[{" and raw[-1:] in "]}"):
            return json.loads(raw)
        return raw

    def _axis_values(self):
        explicit = self.choices_var.get().strip()
        if explicit:
            try:
                parsed = json.loads(explicit)
                values = parsed if isinstance(parsed, list) else [parsed]
            except json.JSONDecodeError:
                values = []
                for item in next(csv.reader([explicit], skipinitialspace=True)):
                    item = item.strip()
                    if not item:
                        continue
                    try:
                        values.append(json.loads(item))
                    except json.JSONDecodeError:
                        values.append(item)
            if not values:
                raise ValueError("Enter at least one scan choice.")
            return values
        if not isinstance(self.candidate.get("default"), (int, float)) or isinstance(self.candidate.get("default"), bool):
            raise ValueError("This parameter needs scan choices, for example disk, fishing_line.")
        low, high, count = float(self.minimum.get()), float(self.maximum.get()), int(self.count.get())
        if count < 1 or high < low:
            raise ValueError("Use a positive point count and a maximum no smaller than the minimum.")
        if count == 1:
            return [low]
        return [low + (high - low) * i / (count - 1) for i in range(count)]

    def value_and_axis(self):
        value = self._value()
        axis = self._axis_values() if self.scan_var.get() else None
        return value, axis


class EventScheduleEditor(ttk.LabelFrame):
    """Structured editor for scheduled HV/flux events."""

    def __init__(self, parent, on_change):
        super().__init__(parent, text="HV and flux event schedule", padding=6)
        self.on_change = on_change
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        self.events: list[dict] = []
        self.tree = ttk.Treeview(self, columns=("time", "hv", "flux"), show="headings", height=5)
        for col, title, width in (("time", "Time (s)", 110), ("hv", "HV scale", 100), ("flux", "Flux scale", 100)):
            self.tree.heading(col, text=title)
            self.tree.column(col, width=width, stretch=True)
        self.tree.grid(row=0, column=0, columnspan=2, sticky="ew")
        self.tree.bind("<<TreeviewSelect>>", self._select)
        controls = ttk.Frame(self)
        controls.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(5, 0))
        for col, title in enumerate(("Time", "HV scale", "Flux scale")):
            ttk.Label(controls, text=title).grid(row=0, column=col, sticky="w", padx=(0, 8))
        self.time = tk.StringVar()
        self.hv = tk.StringVar()
        self.flux = tk.StringVar()
        ttk.Entry(controls, textvariable=self.time, width=12).grid(row=1, column=0, sticky="w", padx=(0, 8))
        ttk.Entry(controls, textvariable=self.hv, width=12).grid(row=1, column=1, sticky="w", padx=(0, 8))
        ttk.Entry(controls, textvariable=self.flux, width=12).grid(row=1, column=2, sticky="w")
        for variable in (self.time, self.hv, self.flux):
            variable.trace_add("write", lambda *_: self.on_change())
        buttons = ttk.Frame(self)
        buttons.grid(row=2, column=0, columnspan=2, sticky="w", pady=(5, 0))
        ttk.Button(buttons, text="Add event", command=self._add).pack(side="left")
        ttk.Button(buttons, text="Update selected", command=self._update).pack(side="left", padx=4)
        ttk.Button(buttons, text="Remove selected", command=self._remove).pack(side="left")

    def load(self, events) -> None:
        self.events = [dict(row) for row in events] if isinstance(events, list) else []
        self._refresh()

    def _refresh(self):
        self.tree.delete(*self.tree.get_children())
        for i, event in enumerate(self.events):
            self.tree.insert("", "end", iid=str(i), values=(event.get("time_s", ""), event.get("hv_scale", ""), event.get("flux_scale", "")))

    def _selection_index(self):
        sel = self.tree.selection()
        return int(sel[0]) if sel else None

    def _select(self, _event=None):
        index = self._selection_index()
        if index is None:
            return
        event = self.events[index]
        self.time.set(str(event.get("time_s", "")))
        self.hv.set(str(event.get("hv_scale", "")))
        self.flux.set(str(event.get("flux_scale", "")))

    def _current_event(self, existing=None):
        time = float(self.time.get())
        event = dict(existing or {})
        event["time_s"] = time
        for key, var in (("hv_scale", self.hv), ("flux_scale", self.flux)):
            value = var.get().strip()
            if value:
                event[key] = float(value)
            else:
                event.pop(key, None)
        if "hv_scale" not in event and "flux_scale" not in event:
            raise ValueError("An event needs an HV-scale or flux-scale change.")
        return event

    def _add(self):
        try:
            event = self._current_event()
        except ValueError as exc:
            messagebox.showerror("Invalid event", str(exc))
            return
        self.events.append(event)
        self.events.sort(key=lambda row: float(row["time_s"]))
        self._refresh()
        self.on_change()

    def _update(self):
        index = self._selection_index()
        if index is None:
            return
        try:
            self.events[index] = self._current_event(self.events[index])
        except ValueError as exc:
            messagebox.showerror("Invalid event", str(exc))
            return
        self.events.sort(key=lambda row: float(row["time_s"]))
        self._refresh()
        self.on_change()

    def _remove(self):
        index = self._selection_index()
        if index is not None:
            del self.events[index]
            self._refresh()
            self.on_change()


class ParameterPane(ttk.Frame):
    """Category-based physical or computational setup form."""

    def __init__(self, parent, domain: str, app: "MRPCGui"):
        super().__init__(parent, padding=4)
        self.domain, self.app = domain, app
        self.setup_path: Path | None = None
        self.setup_raw: dict = {}
        self.resolved: dict = {}
        self.candidates: dict[str, dict] = {}
        self.fields: dict[str, ParameterField] = {}
        self.sections: dict[str, ttk.LabelFrame] = {}
        self.section_rows: dict[str, int] = {}
        self.pending_fields: list[tuple] = []
        self.field_build_job = None
        self.container = ScrollFrame(self)
        self.loaded_setup_key = None
        self.loaded_form_key = None
        self.container.grid(row=0, column=0, sticky="nsew")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)

    def clear(self, message: str) -> None:
        self._cancel_field_build()
        self.pending_fields.clear()
        for child in self.container.body.winfo_children():
            child.destroy()
        self.fields.clear()
        self.candidates.clear()
        self.setup_path = None
        self.loaded_form_key = None
        ttk.Label(self.container.body, text=message, wraplength=650).grid(row=0, column=0, sticky="w", padx=10, pady=10)

    def load_setup(self, proposal: dict, proposal_dir: Path, experiment: dict) -> None:
        ref = experiment.get(f"{self.domain}_setup")
        if not isinstance(ref, str) or not ref:
            self.clear(f"No {self.domain} setup is assigned to this abstract experiment.")
            return
        path = (proposal_dir / ref).resolve()
        if not path.is_relative_to(CONFIG_ROOT.resolve()) or not path.is_file():
            self.clear(f"Setup file is missing or outside configs/: {path}")
            return
        try:
            from mrpc_sim.shared.config import load_config
            self.setup_raw = _read_json(path)
            self.resolved = load_config(path)
            self.setup_path = path
            self._build_fields(proposal, experiment)
        except Exception as exc:
            self.clear(f"Could not load setup values: {exc}")
            messagebox.showerror("Could not load setup", str(exc))

    def _build_fields(self, proposal: dict, experiment: dict) -> None:
        self._cancel_field_build()
        for child in self.container.body.winfo_children():
            child.destroy()
        self.fields.clear()
        self.candidates.clear()
        self.sections.clear()
        self.section_rows.clear()
        variables = self.setup_raw.get("_variables", {})
        if not isinstance(variables, dict):
            variables = {}
        from mrpc_sim.proposal.expansion import (
            CONFIG_PARAMETER_PATHS,
            COMPUTATIONAL_DOMAIN_PARAMETERS,
        )
        config_alias_by_path = {}
        for alias, parts in CONFIG_PARAMETER_PATHS.items():
            config_alias_by_path.setdefault(".".join(parts), alias)

        used_paths = set()
        for alias, target in variables.items():
            if isinstance(target, str):
                self.candidates[str(alias)] = self._candidate(str(alias), target, True)
                if not target.startswith("@point."):
                    used_paths.add(target)
        for path, value in _walk_leaves(self.resolved):
            if path == "physical_program.events" or path.startswith("physical_program.events.") or path == "operations.events" or path.startswith("operations.events."):
                continue
            if value is None or path in used_paths:
                continue
            alias = config_alias_by_path.get(path, f"{self.domain}__{path.replace('.', '__')}")
            self.candidates.setdefault(alias, self._candidate(alias, path, alias in CONFIG_PARAMETER_PATHS))
        if self.domain == "computational":
            try:
                proposal_dir = self.setup_path.parents[2]
                physical_path = (proposal_dir / experiment["physical_setup"]).resolve()
                from mrpc_sim.shared.config import load_config
                physical_cfg = load_config(physical_path)
                from mrpc_sim.proposal.expansion import config_for_point
                from mrpc_sim.shared.config import load_setup_variables

                physical_fixed, physical_axes, physical_coupled = _effective_settings(
                    proposal, experiment
                )
                physical_parameters = dict(physical_fixed)
                for alias, values in physical_axes.items():
                    if values:
                        physical_parameters[alias] = values[(len(values) - 1) // 2]
                if physical_coupled:
                    coupled_values = list(physical_coupled.values())
                    if coupled_values and coupled_values[0]:
                        index = (len(coupled_values[0]) - 1) // 2
                        for alias, values in physical_coupled.items():
                            if values:
                                physical_parameters[alias] = values[index]
                physical_cfg = config_for_point(
                    physical_cfg,
                    physical_parameters,
                    variable_paths=load_setup_variables(physical_path),
                )
                domain_defaults = _full_world_domain_defaults(physical_cfg)
                for alias, default in domain_defaults.items():
                    candidate = self._candidate(
                        alias, ".".join(CONFIG_PARAMETER_PATHS[alias]), False
                    )
                    candidate["default"] = default
                    candidate["simulation_domain"] = True
                    self.candidates.setdefault(alias, candidate)
            except Exception as exc:
                raise ValueError(f"Could not determine default simulation DOMAIN: {exc}") from exc
            for alias in COMPUTATIONAL_DOMAIN_PARAMETERS:
                candidate = self.candidates.get(alias)
                if candidate is not None:
                    candidate["simulation_domain"] = True
                    if alias not in variables:
                        candidate["declared"] = False
            dimension_candidate = self._candidate("dimension", "@point.dimension", False)
            dimension_candidate.update({
                "default": str(experiment.get("computational_dimension", "2D")).upper(),
                "simulation_dimension": True,
                "label": FRIENDLY_NAMES["dimension"],
                "group": "Simulation Dimension",
            })
            self.candidates.setdefault("dimension", dimension_candidate)
            physical_world3d = physical_cfg.get("world3d", {}) or {}
            slice_cfg = self.resolved.get("geometry_slice_2d")
            if physical_world3d:
                if isinstance(slice_cfg, dict) and (
                    "theta_deg" in slice_cfg or "b_mm" in slice_cfg
                ):
                    theta_default = float(slice_cfg.get("theta_deg", 0.0))
                    b_default = float(slice_cfg.get("b_mm", 0.0))
                elif isinstance(slice_cfg, dict) and slice_cfg:
                    legacy_plane = str(slice_cfg.get("plane", "xz")).lower().replace("-", "")
                    theta_default = 90.0 if legacy_plane == "yz" else 0.0
                    b_default = float(slice_cfg.get("coordinate_mm", 0.0))
                else:
                    theta_default, b_default = 0.0, 0.0
                slice_defaults = {
                    "slice_theta_deg": theta_default,
                    "slice_b_mm": b_default,
                }
                for alias, default in slice_defaults.items():
                    candidate = self._candidate(
                        alias, ".".join(CONFIG_PARAMETER_PATHS[alias]), False
                    )
                    candidate.update({
                        "default": default,
                        "simulation_slice": True,
                        "declared": False,
                    })
                    self.candidates.setdefault(alias, candidate)
        fixed, axes, _ = _effective_settings(proposal, experiment)
        for alias in fixed.keys() | axes.keys():
            if alias in self.candidates:
                continue
            target = variables.get(alias)
            if not target:
                parts = CONFIG_PARAMETER_PATHS.get(alias)
                target = ".".join(parts) if parts else f"@point.{alias}"
            if target.startswith("@point.") and alias not in variables:
                continue
            self.candidates[alias] = self._candidate(alias, target, alias in variables or alias in CONFIG_PARAMETER_PATHS)

        self.pending_fields = []
        for alias, candidate in sorted(self.candidates.items(), key=lambda row: (row[1]["group"], row[1]["label"].lower())):
            axis_values = axes.get(alias)
            if axis_values is not None:
                selected_value = axis_values[(len(axis_values) - 1) // 2] if axis_values else None
            elif alias in fixed:
                selected_value = fixed[alias]
            else:
                selected_value = candidate.get("default")
            candidate["default"] = selected_value if alias in fixed or axis_values is not None else candidate.get("default")
            self.pending_fields.append((alias, candidate, selected_value, axis_values is not None, axis_values or []))

        self._build_field_batch()

    def _build_field_batch(self, schedule_next: bool = True) -> None:
        self.field_build_job = None
        for _ in range(12):
            if not self.pending_fields:
                break
            self._add_field(*self.pending_fields.pop(0))
        if self.pending_fields:
            if schedule_next:
                # A large setup creates many geometry/configure events; an
                # idle callback can be starved indefinitely by Tk's redraw
                # queue. A short timer yields between batches while ensuring
                # the rest of the form is eventually built.
                self.field_build_job = self.after(1, self._build_field_batch)
            return
        if self.domain == "physical":
            self._add_operation_schedule()
        if not self.fields and self.domain != "physical":
            ttk.Label(self.container.body, text="No scalar setup values were found.").grid(row=0, column=0, sticky="w", padx=8, pady=8)

    def _cancel_field_build(self) -> None:
        if self.field_build_job is not None:
            try:
                self.after_cancel(self.field_build_job)
            except tk.TclError:
                pass
            self.field_build_job = None

    def finish_pending_build(self) -> None:
        self._cancel_field_build()
        while self.pending_fields:
            self._build_field_batch(schedule_next=False)

    def _candidate(self, alias: str, path: str, declared: bool) -> dict:
        default = None
        if not path.startswith("@point."):
            try:
                default = _get_path(self.resolved, path)
            except (KeyError, IndexError, ValueError, TypeError):
                pass
        return {"alias": alias, "path": path, "declared": declared, "default": default,
                "label": _human_label(path, alias), "group": _parameter_group(self.domain, path, alias)}

    def _section(self, name: str):
        if name not in self.sections:
            frame = ttk.LabelFrame(self.container.body, text=name, padding=6)
            frame.grid(row=len(self.sections), column=0, sticky="ew", padx=5, pady=5)
            frame.columnconfigure(0, weight=1)
            self.sections[name] = frame
            self.section_rows[name] = 0
        return self.sections[name]

    def _add_field(self, alias: str, candidate: dict, value, is_variable: bool, axis_values: list):
        section = self._section(candidate["group"])
        field = ParameterField(section, self, alias, candidate, {"value": value, "axis": axis_values, "mode": "variable" if is_variable else "fixed"})
        field.frame.grid(row=self.section_rows[candidate["group"]], column=0, sticky="ew")
        self.section_rows[candidate["group"]] += 1
        self.fields[alias] = field

    def _add_operation_schedule(self):
        physical = self.resolved
        program = physical.get("physical_program", physical.get("operations", {}))
        if not isinstance(program, dict):
            program = {}
        section = self._section("HV and Flux Program")
        row = self.section_rows["HV and Flux Program"]
        self.event_editor = EventScheduleEditor(section, self.app._mark_proposal_dirty)
        self.event_editor.grid(row=row, column=0, sticky="ew", padx=5, pady=5)
        self.event_editor.load(program.get("events", []))
        self.section_rows["HV and Flux Program"] += 1

    def _current_setup_values(self) -> dict:
        output = {}
        for alias, field in self.fields.items():
            candidate = field.candidate
            value, axis = field.value_and_axis()
            output[alias] = {"candidate": candidate, "value": value, "axis": axis}
        return output

    def current_values(self) -> dict[str, str]:
        """Map visible scanned fields to their config paths for preview resolution."""
        return {
            alias: field.candidate["path"]
            for alias, field in self.fields.items()
            if field.scan_var.get() and not field.candidate["path"].startswith("@point.")
        }

    def _operation_program(self) -> dict:
        base = self.resolved.get("physical_program", self.resolved.get("operations", {}))
        program = dict(base) if isinstance(base, dict) else {}
        program["events"] = sorted(self.event_editor.events, key=lambda row: float(row["time_s"]))
        return program

    def updated_setup_raw(self, proposal: dict, experiment: dict, experiment_id: str) -> tuple[dict, dict, dict]:
        from mrpc_sim.proposal.expansion import CONFIG_PARAMETER_PATHS

        data = json.loads(json.dumps(self.setup_raw))
        variables = data.setdefault("_variables", {})
        fixed, axes = experiment.setdefault("fixed", {}), experiment.setdefault("axes", {})
        for alias, field in self.fields.items():
            candidate = field.candidate
            value, variable_values = field.value_and_axis()
            path = candidate["path"]
            is_phase_coord = (
                candidate["declared"]
                or candidate.get("simulation_dimension")
                or alias in proposal.get("fixed", {})
                or alias in proposal.get("axes", {})
                or alias in CONFIG_PARAMETER_PATHS
            )
            if variable_values is not None:
                if path.startswith("@point."):
                    if alias != "dimension":
                        variables.setdefault(alias, path)
                else:
                    variables[alias] = path
                    _set_path(data, path, None)
                if not path.startswith("@point.") and not candidate["declared"]:
                    self.app._preserve_sibling_default(proposal, experiment_id, self.domain, self.setup_path, alias, value)
                axes[alias] = variable_values
                fixed.pop(alias, None)
            elif is_phase_coord:
                if candidate["declared"] and not path.startswith("@point."):
                    _set_path(data, path, None)
                fixed[alias] = value
                axes.pop(alias, None)
            elif not path.startswith("@point."):
                _set_path(data, path, value)
        if (
            self.domain == "computational"
            and {"slice_theta_deg", "slice_b_mm"} <= set(self.fields)
        ):
            section = data.get("geometry_slice_2d")
            section = dict(section) if isinstance(section, dict) else {}
            section.pop("plane", None)
            section.pop("coordinate_mm", None)
            for alias, key in (
                ("slice_theta_deg", "theta_deg"),
                ("slice_b_mm", "b_mm"),
            ):
                section[key] = None if alias in axes else fixed[alias]
            data["geometry_slice_2d"] = section
        if self.domain == "physical":
            program = self._operation_program()
            if isinstance(data.get("physical_program"), dict):
                program.update(data["physical_program"])
            # Fields in the form may have changed the initial scales.
            for field in self.fields.values():
                path = field.candidate["path"]
                if path in {"physical_program.initial_hv_scale", "physical_program.initial_flux_scale"}:
                    value = None if field.candidate["declared"] or field.scan_var.get() else field._value()
                    _set_path(program, path.removeprefix("physical_program."), value)
            program["events"] = sorted(self.event_editor.events, key=lambda row: float(row["time_s"]))
            # Keep the selected operation program with the physical abstract experiment.
            experiment["physical_program"] = program
            # If the setup has this block, update its form representation as well.
            _set_path(data, "physical_program", program)
        return data, fixed, axes


class MRPCGui(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("MRPC Scientific Proposals")
        self.geometry("1360x940")
        self.minsize(1050, 740)
        self.events: queue.Queue = queue.Queue()
        self.worker_active = False
        self.simulation_progress_active = False
        self.proposal_paths: dict[str, Path] = {}
        self.proposals: dict[str, dict] = {}
        self.proposal_label_to_id: dict[str, str] = {}
        self.experiment_label_to_id: dict[str, str] = {}
        self.proposal_dirty = False
        self.current_setup_key = None
        self._last_realized_parameters = None
        self._last_realized_experiment_id = None
        self.current_realization_dimension = None
        self._last_preview_key = None
        self._last_preview_result = None
        self.analysis_point_paths: dict[str, Path] = {}
        self.analysis_proposal_label_to_id: dict[str, str] = {}
        self.analysis_result_paths: dict[str, Path] = {}
        self.analysis_result_proposals: dict[str, str] = {}
        self.analysis_result_manifests: dict[str, dict] = {}
        self.analysis_abstract_label_to_id: dict[str, str] = {}
        self.analysis_points_by_abstract: dict[str, list[tuple[str, Path]]] = {}
        self.analysis_fixed_summaries: dict[str, str] = {}
        self.analysis_timeline = None
        self.analysis_playing = False
        self.analysis_play_job = None
        self.analysis_mpl_canvas = None
        self.analysis_figure = None
        self.analysis_axes = None
        self.analysis_mesh = None
        self.analysis_colorbar = None
        self.analysis_title = None
        self.analysis_time_var = None
        self._setting_analysis_time = False
        self._discover_proposals()
        self._build_ui()
        self._refresh_results()
        self.after(100, self._poll_events)
        self.protocol("WM_DELETE_WINDOW", self._close)

    def _discover_proposals(self):
        self.proposal_paths.clear()
        self.proposals.clear()
        for path in sorted(PROPOSAL_ROOT.glob("*/proposal.json")):
            try:
                proposal = json.loads(path.read_text(encoding="utf-8"))
                proposal_id = str(proposal.get("proposal_id", path.parent.name))
                self.proposal_paths[proposal_id] = path
                self.proposals[proposal_id] = proposal
            except Exception:
                continue

    def _build_ui(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        self.rowconfigure(1, weight=0)
        self.tabs = ttk.Notebook(self)
        self.tabs.grid(row=0, column=0, sticky="nsew", padx=9, pady=(9, 5))
        self.proposal_tab = ttk.Frame(self.tabs, padding=8)
        self.simulation_tab = ttk.Frame(self.tabs, padding=8)
        self.analysis_tab = ttk.Frame(self.tabs, padding=8)
        self.tabs.add(self.proposal_tab, text="PROPOSAL / SETUP")
        self.tabs.add(self.simulation_tab, text="SIMULATE")
        self.tabs.add(self.analysis_tab, text="ANALYZE")
        self._build_proposal_tab()
        self._build_simulation_tab()
        self._build_analysis_tab()
        self._build_console()
        self._refresh_proposal_choices()

    def _build_proposal_tab(self):
        tab = self.proposal_tab
        tab.columnconfigure(0, weight=1)
        tab.rowconfigure(0, weight=1)
        self.proposal_work_tabs = ttk.Notebook(tab)
        self.proposal_work_tabs.grid(row=0, column=0, sticky="nsew")
        setup_tab = ttk.Frame(self.proposal_work_tabs, padding=7)
        realization_tab = ttk.Frame(self.proposal_work_tabs, padding=7)
        self.proposal_work_tabs.add(setup_tab, text="SETUP")
        self.proposal_work_tabs.add(realization_tab, text="REALIZATION / VISUALIZATION")

        setup_tab.columnconfigure(0, weight=1)
        setup_tab.rowconfigure(2, weight=1)
        selector = ttk.LabelFrame(setup_tab, text="Open proposal", padding=7)
        selector.grid(row=0, column=0, sticky="ew", pady=(0, 7))
        selector.columnconfigure(1, weight=1)
        ttk.Label(selector, text="Proposal").grid(row=0, column=0, sticky="w", padx=(0, 7))
        self.proposal_var = tk.StringVar()
        self.proposal_box = ttk.Combobox(selector, textvariable=self.proposal_var, state="readonly")
        self.proposal_box.grid(row=0, column=1, sticky="ew")
        self.proposal_box.bind("<<ComboboxSelected>>", self._proposal_selected)
        ttk.Button(selector, text="Open proposal…", command=self._open_proposal).grid(row=0, column=2, padx=(6, 0))
        ttk.Button(selector, text="Refresh", command=self._refresh_proposal_choices).grid(row=0, column=3, padx=(5, 0))
        self.proposal_description = ttk.Label(selector, text="Select a proposal.", wraplength=1150, justify="left")
        self.proposal_description.grid(row=1, column=0, columnspan=4, sticky="w", pady=(5, 0))

        experiment_frame = ttk.LabelFrame(setup_tab, text="Abstract experiment setup", padding=7)
        experiment_frame.grid(row=1, column=0, sticky="ew", pady=(0, 7))
        experiment_frame.columnconfigure(1, weight=1)
        ttk.Label(experiment_frame, text="Select").grid(row=0, column=0, sticky="w", padx=(0, 6))
        self.experiment_var = tk.StringVar()
        self.experiment_box = ttk.Combobox(experiment_frame, textvariable=self.experiment_var, state="readonly")
        self.experiment_box.grid(row=0, column=1, sticky="ew")
        self.experiment_box.bind("<<ComboboxSelected>>", self._experiment_selected)
        ttk.Button(experiment_frame, text="Save setup", command=self._save_proposal).grid(row=0, column=2, padx=(8, 0))
        self.experiment_info = ttk.Label(experiment_frame, text="", wraplength=1150)
        self.experiment_info.grid(row=1, column=0, columnspan=3, sticky="w", pady=(5, 0))

        editor_panel = ttk.Frame(setup_tab)
        editor_panel.grid(row=2, column=0, sticky="nsew")
        editor_panel.columnconfigure(0, weight=1)
        editor_panel.rowconfigure(0, weight=1)
        self.setup_tabs = ttk.Notebook(editor_panel)
        self.setup_tabs.grid(row=0, column=0, sticky="nsew")
        self.physical_pane = ParameterPane(self.setup_tabs, "physical", self)
        self.computational_pane = ParameterPane(self.setup_tabs, "computational", self)
        self.setup_tabs.add(self.physical_pane, text="PHYSICAL SETUP")
        self.setup_tabs.add(self.computational_pane, text="COMPUTATIONAL SETUP")
        self.setup_tabs.bind("<<NotebookTabChanged>>", self._setup_tab_changed)

        realization_tab.columnconfigure(0, weight=1)
        realization_tab.rowconfigure(1, weight=1)
        realization_controls = ttk.LabelFrame(realization_tab, text="Choose a fixed experiment realization", padding=7)
        realization_controls.grid(row=0, column=0, sticky="ew", pady=(0, 7))
        realization_controls.columnconfigure(1, weight=1)
        ttk.Label(realization_controls, text="Abstract experiment").grid(row=0, column=0, sticky="w", padx=(0, 7))
        self.realization_experiment_box = ttk.Combobox(
            realization_controls, textvariable=self.experiment_var, state="readonly"
        )
        self.realization_experiment_box.grid(row=0, column=1, sticky="ew")
        self.realization_experiment_box.bind("<<ComboboxSelected>>", self._experiment_selected)
        ttk.Label(realization_controls, text="Realization").grid(row=0, column=2, sticky="w", padx=(12, 5))
        self.realization_mode = tk.StringVar(value="middle")
        self.realization_mode_box = ttk.Combobox(
            realization_controls, textvariable=self.realization_mode,
            values=("middle", "random"), state="readonly", width=10,
        )
        self.realization_mode_box.grid(row=0, column=3, sticky="w")
        self.realization_mode_box.bind("<<ComboboxSelected>>", self._realization_mode_changed)
        ttk.Button(realization_controls, text="Generate realization", command=self._preview).grid(
            row=0, column=4, padx=(8, 0)
        )
        self.seed_display_var = tk.StringVar(value="Middle realization: no random seed used.")
        ttk.Label(realization_controls, textvariable=self.seed_display_var).grid(
            row=1, column=0, columnspan=5, sticky="w", pady=(5, 0)
        )

        preview = ttk.LabelFrame(realization_tab, text="Geometry visualization", padding=7)
        preview.grid(row=1, column=0, sticky="nsew")
        preview.columnconfigure(0, weight=1)
        preview.rowconfigure(0, weight=1)
        self.interactive_view = ttk.Frame(preview)
        self.interactive_view.grid(row=0, column=0, sticky="nsew")
        self.interactive_view.rowconfigure(0, weight=0)
        self.interactive_view.columnconfigure(0, weight=1)
        self.show_mesh_var = tk.BooleanVar(value=False)
        self.show_global_view_var = tk.BooleanVar(value=True)
        self.show_domain_view_var = tk.BooleanVar(value=True)
        self.show_world_box_var = tk.BooleanVar(value=False)
        self.show_domain_box_var = tk.BooleanVar(value=True)
        self.z_visual_scale_var = tk.DoubleVar(value=1.0)
        self.z_visual_scale_text = tk.StringVar(value="1×")
        self.x_visual_scale_var = tk.DoubleVar(value=1.0)
        self.x_visual_scale_text = tk.StringVar(value="1×")
        self.y_visual_scale_var = tk.DoubleVar(value=1.0)
        self.y_visual_scale_text = tk.StringVar(value="1×")
        self.domain_zoom_var = tk.DoubleVar(value=1.0)
        self.domain_center_vars = {
            axis: tk.DoubleVar(value=0.0) for axis in ("x", "y", "z")
        }
        self.domain_extent_vars = {
            axis: tk.DoubleVar(value=1.0) for axis in ("x", "y", "z")
        }
        self.domain_control_scales = {}
        self.domain_control_text = {}
        self._updating_domain_controls = False
        self.inspection_plane_var = tk.BooleanVar(value=False)
        self.inspection_theta_var = tk.DoubleVar(value=0.0)
        self.inspection_b_var = tk.DoubleVar(value=0.0)
        self.inspection_theta_text = tk.StringVar(value="0.0°")
        self.inspection_b_text = tk.StringVar(value="0.0 mm")
        self.inspection_b_entry_var = tk.StringVar(value="0.0")
        toolbar_area = ttk.Frame(self.interactive_view)
        toolbar_area.grid(row=0, column=0, sticky="w", padx=7, pady=4)
        interactive_toolbar = ttk.Frame(toolbar_area)
        interactive_toolbar.grid(row=0, column=0, sticky="w")
        ttk.Checkbutton(interactive_toolbar, text="Show mesh overlay", variable=self.show_mesh_var,
                        command=self._draw_interactive_preview).pack(side="left")
        self.make_2d_var = tk.BooleanVar(value=False)
        self.make_2d_check = ttk.Checkbutton(
            interactive_toolbar, text="Save realization as 2D experiment",
            variable=self.make_2d_var, command=self._save_as_2d_experiment,
            state="disabled",
        )
        self.make_2d_check.pack(side="left", padx=(12, 0))
        self.add_domain_button = ttk.Button(
            interactive_toolbar, text="Add DOMAIN to scan",
            command=self._save_domain_to_scan, state="disabled",
        )
        self.add_domain_button.pack(side="left", padx=(8, 0))
        ttk.Checkbutton(
            interactive_toolbar, text="Global view", variable=self.show_global_view_var,
            command=self._update_visualization_layout,
        ).pack(side="left", padx=(12, 0))
        ttk.Checkbutton(
            interactive_toolbar, text="DOMAIN zoom", variable=self.show_domain_view_var,
            command=self._update_visualization_layout,
        ).pack(side="left", padx=(8, 0))
        ttk.Checkbutton(
            interactive_toolbar, text="WORLD box", variable=self.show_world_box_var,
            command=self._draw_interactive_preview,
        ).pack(side="left", padx=(8, 0))
        self.inspection_plane_check = ttk.Checkbutton(
            interactive_toolbar, text="Show 2D cross-section", variable=self.inspection_plane_var,
            command=self._toggle_inspection_section,
        )
        self.inspection_plane_check.pack(side="left", padx=(8, 0))
        scale_row = ttk.Frame(toolbar_area)
        scale_row.grid(row=1, column=0, sticky="w", pady=(5, 0))
        ttk.Label(scale_row, text="Visual scale").pack(side="left", padx=(0, 8))
        for axis, value, readout in (
            ("X", self.x_visual_scale_var, self.x_visual_scale_text),
            ("Y", self.y_visual_scale_var, self.y_visual_scale_text),
            ("Z", self.z_visual_scale_var, self.z_visual_scale_text),
        ):
            ttk.Label(scale_row, text=axis).pack(side="left", padx=(8, 3))
            tk.Scale(
                scale_row, variable=value, from_=1, to=50, resolution=1,
                orient="horizontal", showvalue=False, length=130,
                command=self._visual_scale_changed, highlightthickness=0,
            ).pack(side="left")
            ttk.Label(scale_row, textvariable=readout, width=4).pack(
                side="left", padx=(2, 0)
            )

        self.domain_controls = ttk.LabelFrame(
            self.interactive_view, text="Simulation DOMAIN controls", padding=(6, 2)
        )
        self.domain_controls.grid(row=1, column=0, sticky="ew", padx=7, pady=(0, 4))
        for column in range(3):
            self.domain_controls.columnconfigure(column, weight=1)
        ttk.Checkbutton(
            self.domain_controls, text="Show DOMAIN box in global view",
            variable=self.show_domain_box_var, command=self._draw_interactive_preview,
        ).grid(row=0, column=0, columnspan=3, sticky="w", padx=3, pady=(0, 2))
        domain_control_specs = (
            ("x0", "Center x₀", self.domain_center_vars["x"], -1000.0, 1000.0),
            ("y0", "Center y₀", self.domain_center_vars["y"], -1000.0, 1000.0),
            ("z0", "Center z₀", self.domain_center_vars["z"], -1000.0, 1000.0),
            ("dx", "Size ΔX", self.domain_extent_vars["x"], 0.1, 1000.0),
            ("dy", "Size ΔY", self.domain_extent_vars["y"], 0.1, 1000.0),
            ("dz", "Size ΔZ", self.domain_extent_vars["z"], 0.1, 1000.0),
        )
        self.domain_center_scales = {}
        self.domain_extent_scales = {}
        for index, (key, label, variable, lower, upper) in enumerate(domain_control_specs):
            row, column = 1 + index // 3, index % 3
            cell = ttk.Frame(self.domain_controls)
            cell.grid(row=row, column=column, sticky="ew", padx=3, pady=1)
            cell.columnconfigure(1, weight=1)
            ttk.Label(cell, text=label, width=10).grid(row=0, column=0, sticky="w")
            scale = tk.Scale(
                cell, variable=variable, from_=lower, to=upper, resolution=0.005,
                orient="horizontal", showvalue=False, length=170,
                command=self._domain_controls_changed, highlightthickness=0,
            )
            scale.grid(row=0, column=1, sticky="ew")
            value_text = tk.StringVar(value="0.0 mm")
            ttk.Label(cell, textvariable=value_text, width=10, anchor="e").grid(
                row=0, column=2, sticky="e", padx=(2, 0)
            )
            self.domain_control_scales[key] = scale
            self.domain_control_text[key] = value_text
            if key.endswith("0"):
                self.domain_center_scales[key[0]] = scale
            else:
                self.domain_extent_scales[key[1]] = scale

        self.inspection_controls = ttk.Frame(self.interactive_view)
        self.inspection_controls.grid(row=2, column=0, sticky="ew", padx=7, pady=(0, 4))
        ttk.Label(
            self.inspection_controls,
            text="Plane: sin(θ)x + cos(θ)y = b (mm)",
        ).grid(row=0, column=0, rowspan=2, sticky="w", padx=(0, 10))
        ttk.Label(self.inspection_controls, text="θ").grid(row=0, column=1, sticky="e", padx=(0, 3))
        self.inspection_theta_scale = tk.Scale(
            self.inspection_controls, variable=self.inspection_theta_var,
            from_=0.0, to=180.0, resolution=0.1, orient="horizontal",
            showvalue=False, length=130, command=self._inspection_plane_changed,
            highlightthickness=0,
        )
        self.inspection_theta_scale.grid(row=0, column=2, sticky="ew")
        ttk.Label(self.inspection_controls, textvariable=self.inspection_theta_text, width=6).grid(
            row=0, column=3, sticky="w", padx=(2, 8)
        )
        ttk.Label(self.inspection_controls, text="b").grid(row=1, column=1, sticky="e", padx=(0, 3))
        self.inspection_b_scale = tk.Scale(
            self.inspection_controls, variable=self.inspection_b_var,
            from_=-100.0, to=100.0, resolution=0.1, orient="horizontal",
            showvalue=False, length=130, command=self._inspection_plane_changed,
            highlightthickness=0,
        )
        self.inspection_b_scale.grid(row=1, column=2, sticky="ew")
        self.inspection_b_entry = ttk.Entry(
            self.inspection_controls, textvariable=self.inspection_b_entry_var, width=12
        )
        self.inspection_b_entry.grid(row=1, column=3, sticky="w", padx=(2, 6))
        self.inspection_b_entry.bind("<Return>", self._commit_inspection_b_entry)
        self.inspection_b_entry.bind("<FocusOut>", self._commit_inspection_b_entry)
        self.inspection_controls.columnconfigure(2, weight=1)
        for widget in (self.inspection_plane_check, self.inspection_theta_scale,
                       self.inspection_b_scale, self.inspection_b_entry):
            widget.configure(state="disabled")

        self.inspection_controls.grid_remove()
        self.interactive_view.rowconfigure(3, weight=1)
        self.interactive_content = ttk.Frame(self.interactive_view)
        self.interactive_content.grid(row=3, column=0, sticky="nsew")
        self.interactive_content.rowconfigure(0, weight=1)
        self.interactive_content.columnconfigure(0, weight=2)
        self.interactive_content.columnconfigure(1, weight=2)
        self.interactive_content.columnconfigure(2, weight=0)
        self.world_view_frame = ttk.LabelFrame(self.interactive_content, text="WORLD")
        self.world_view_frame.grid(row=0, column=0, sticky="nsew")
        self.world_view_frame.rowconfigure(0, weight=1)
        self.world_view_frame.columnconfigure(0, weight=1)
        self.interactive_canvas = tk.Canvas(self.world_view_frame, background="white", highlightthickness=0)
        self.interactive_canvas.grid(row=0, column=0, sticky="nsew")
        ttk.Button(
            self.world_view_frame, text="Save WORLD screenshot",
            command=self._save_3d_screenshot,
        ).grid(row=1, column=0, sticky="w", padx=6, pady=4)
        self.domain_view_frame = ttk.LabelFrame(self.interactive_content, text="DOMAIN zoom")
        self.domain_view_frame.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        self.domain_view_frame.rowconfigure(0, weight=1)
        self.domain_view_frame.columnconfigure(0, weight=1)
        self.domain_canvas = tk.Canvas(self.domain_view_frame, background="white", highlightthickness=0)
        self.domain_canvas.grid(row=0, column=0, sticky="nsew")
        ttk.Button(
            self.domain_view_frame, text="Save DOMAIN screenshot",
            command=self._save_domain_screenshot,
        ).grid(row=1, column=0, sticky="w", padx=6, pady=4)
        self.inspection_cut_frame = ttk.LabelFrame(
            self.interactive_content, text="2D cross-section within DOMAIN"
        )
        self.inspection_cut_frame.rowconfigure(0, weight=1)
        self.inspection_cut_frame.columnconfigure(0, weight=1)
        self.inspection_cut_canvas = tk.Canvas(
            self.inspection_cut_frame, background="white", highlightthickness=0
        )
        self.inspection_cut_canvas.grid(row=0, column=0, sticky="nsew")
        ttk.Button(
            self.inspection_cut_frame, text="Save 2D screenshot",
            command=self._save_inspection_screenshot,
        ).grid(row=1, column=0, sticky="w", padx=6, pady=4)
        self.inspection_cut_frame.grid(row=0, column=2, sticky="nsew", padx=(6, 0))
        self.inspection_cut_frame.grid_remove()
        self.inspection_cut_canvas.bind(
            "<Configure>", lambda _event: self._draw_inspection_cut()
        )
        self.inspection_cut_polygons = None
        self.interactive_canvas.bind("<Configure>", lambda _event: self._draw_interactive_preview())
        self.domain_canvas.bind("<Configure>", lambda _event: self._draw_domain_preview())
        self.domain_canvas.bind("<ButtonPress-1>", self._rotation_start)
        self.domain_canvas.bind("<B1-Motion>", self._rotation_drag)
        self.domain_canvas.bind("<MouseWheel>", self._zoom_domain_preview)
        self.domain_canvas.bind("<Button-4>", self._zoom_domain_preview)
        self.domain_canvas.bind("<Button-5>", self._zoom_domain_preview)
        self.interactive_canvas.bind("<ButtonPress-1>", self._rotation_start)
        self.interactive_canvas.bind("<B1-Motion>", self._rotation_drag)
        self.interactive_canvas.bind("<MouseWheel>", self._zoom_interactive_preview)
        self.interactive_canvas.bind("<Button-4>", self._zoom_interactive_preview)
        self.interactive_canvas.bind("<Button-5>", self._zoom_interactive_preview)
        self.interactive_scene = None
        self.interactive_azimuth = -48.0
        self.interactive_elevation = 52.0
        self.interactive_zoom = 1.0
        self.domain_zoom_var.set(1.0)
        self._domain_values_initialized = False
        self._interactive_redraw_job = None
        self._inspection_cut_redraw_job = None

    def _build_simulation_tab(self):
        tab = self.simulation_tab
        tab.columnconfigure(1, weight=1)
        ttk.Label(tab, text="Proposal").grid(row=0, column=0, sticky="w", padx=(0, 8), pady=5)
        self.sim_proposal_var = tk.StringVar()
        self.sim_proposal_box = ttk.Combobox(tab, textvariable=self.sim_proposal_var, state="readonly")
        self.sim_proposal_box.grid(row=0, column=1, sticky="ew", pady=5)
        ttk.Label(tab, text="Result directory ID (optional)").grid(row=1, column=0, sticky="w", padx=(0, 8), pady=5)
        self.result_id_var = tk.StringVar()
        ttk.Entry(tab, textvariable=self.result_id_var).grid(row=1, column=1, sticky="ew", pady=5)
        ttk.Label(tab, text="Stop after accepted steps (blank = proposal stop policy)").grid(row=2, column=0, sticky="w", padx=(0, 8), pady=5)
        self.step_limit_var = tk.StringVar()
        ttk.Entry(tab, textvariable=self.step_limit_var, width=15).grid(row=2, column=1, sticky="w", pady=5)
        buttons = ttk.Frame(tab)
        buttons.grid(row=3, column=1, sticky="w", pady=12)
        ttk.Button(buttons, text="Resolve fixed experiments", command=self._plan_proposal).pack(side="left", padx=(0, 7))
        ttk.Button(buttons, text="Simulate proposal", command=self._simulate_proposal).pack(side="left")
        ttk.Button(buttons, text="Open results in ANALYZE", command=self._open_analysis_results).pack(side="left", padx=7)
        self.simulation_progress = ttk.Progressbar(tab, orient="horizontal", mode="determinate", maximum=100)
        self.simulation_progress.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(12, 2))
        self.simulation_progress_status = ttk.Label(tab, text="Simulation progress appears here.")
        self.simulation_progress_status.grid(row=5, column=0, columnspan=2, sticky="w", pady=(0, 6))
        ttk.Label(tab, text=("Progress is estimated from simulated time across the proposal's fixed experiments. "
                             "Geometry previews in the REALIZATION / VISUALIZATION subtab do not run the solver."),
                  wraplength=900, justify="left").grid(row=6, column=1, sticky="w", pady=10)

    def _build_analysis_tab(self):
        tab = self.analysis_tab
        tab.columnconfigure(1, weight=1)
        tab.rowconfigure(8, weight=1)
        ttk.Label(tab, text="Proposal").grid(row=0, column=0, sticky="w", padx=(0, 8), pady=5)
        self.analysis_proposal_var = tk.StringVar()
        self.analysis_proposal_box = ttk.Combobox(
            tab, textvariable=self.analysis_proposal_var, state="readonly"
        )
        self.analysis_proposal_box.grid(row=0, column=1, sticky="ew", pady=5)
        self.analysis_proposal_box.bind(
            "<<ComboboxSelected>>", self._analysis_proposal_selected
        )

        ttk.Label(tab, text="Results run").grid(row=1, column=0, sticky="w", padx=(0, 8), pady=5)
        self.result_dir_var = tk.StringVar()
        self.result_box = ttk.Combobox(
            tab, textvariable=self.result_dir_var, state="readonly"
        )
        self.result_box.grid(row=1, column=1, sticky="ew", pady=5)
        self.result_box.bind("<<ComboboxSelected>>", self._analysis_result_selected)
        ttk.Button(tab, text="Browse…", command=self._browse_result).grid(row=1, column=2, padx=(6, 0))

        ttk.Label(tab, text="Abstract experiment").grid(row=2, column=0, sticky="w", padx=(0, 8), pady=5)
        self.analysis_abstract_var = tk.StringVar()
        self.analysis_abstract_box = ttk.Combobox(
            tab, textvariable=self.analysis_abstract_var, state="readonly"
        )
        self.analysis_abstract_box.grid(row=2, column=1, sticky="ew", pady=5)
        self.analysis_abstract_box.bind(
            "<<ComboboxSelected>>", self._analysis_abstract_selected
        )

        ttk.Label(tab, text="Fixed experiment").grid(row=3, column=0, sticky="w", padx=(0, 8), pady=5)
        self.analysis_point_var = tk.StringVar()
        self.analysis_point_box = ttk.Combobox(
            tab, textvariable=self.analysis_point_var, state="readonly"
        )
        self.analysis_point_box.grid(row=3, column=1, sticky="ew", pady=5)
        self.analysis_point_box.bind(
            "<<ComboboxSelected>>", lambda _event: self._load_analysis_points()
        )

        self.analysis_fixed_summary_var = tk.StringVar(
            value="Select a fixed experiment to see its physical parameters."
        )
        ttk.Label(
            tab, textvariable=self.analysis_fixed_summary_var,
            anchor="w", justify="left", wraplength=1100,
        ).grid(row=4, column=0, columnspan=3, sticky="ew", pady=(0, 4))

        actions = ttk.Frame(tab)
        actions.grid(row=5, column=1, sticky="w", pady=5)
        ttk.Button(actions, text="Refresh results", command=self._refresh_results).pack(side="left", padx=(0, 6))
        ttk.Button(actions, text="Run full analysis", command=self._analyze_result).pack(side="left")

        controls = ttk.LabelFrame(tab, text="Common result viewer", padding=6)
        controls.grid(row=6, column=0, columnspan=3, sticky="ew", pady=(4, 6))
        ttk.Label(controls, text="Quantity").grid(row=0, column=0, sticky="w", padx=(0, 5))
        self.analysis_quantity_var = tk.StringVar(value="Potential V")
        self.analysis_quantity_box = ttk.Combobox(
            controls, textvariable=self.analysis_quantity_var,
            values=("Potential V", "In-plane field |E|"), state="readonly", width=21,
        )
        self.analysis_quantity_box.grid(row=0, column=1, sticky="w", padx=(0, 9))
        self.analysis_quantity_box.bind("<<ComboboxSelected>>", lambda _event: self._draw_analysis_quantity())
        ttk.Label(controls, text="Timeline").grid(row=0, column=2, sticky="w", padx=(0, 5))
        self.analysis_timeline_source_var = tk.StringVar(value="Saved snapshots")
        self.analysis_timeline_source_box = ttk.Combobox(
            controls, textvariable=self.analysis_timeline_source_var,
            values=("Saved snapshots", "Every accepted step (larger)"), state="readonly", width=27,
        )
        self.analysis_timeline_source_box.grid(row=0, column=3, sticky="w")
        self.analysis_timeline_source_box.bind("<<ComboboxSelected>>", lambda _event: self._load_analysis_timeline())

        timeline = ttk.Frame(tab)
        timeline.grid(row=7, column=0, columnspan=3, sticky="ew", pady=(0, 5))
        timeline.columnconfigure(2, weight=1)
        self.analysis_play_button = ttk.Button(timeline, text="Play", command=self._toggle_analysis_playback, state="disabled")
        self.analysis_play_button.grid(row=0, column=0, padx=(0, 6))
        self.analysis_time_var = tk.DoubleVar(value=0.0)
        self.analysis_time_scale = tk.Scale(
            timeline, variable=self.analysis_time_var, from_=0, to=0, resolution=-1,
            orient="horizontal", showvalue=False, command=self._analysis_time_changed,
            state="disabled", highlightthickness=0,
        )
        self.analysis_time_scale.grid(row=0, column=1, columnspan=2, sticky="ew")
        self.analysis_time_label = ttk.Label(timeline, text="No timeline loaded", width=28, anchor="e")
        self.analysis_time_label.grid(row=0, column=3, sticky="e", padx=(8, 0))

        self.analysis_status = ttk.Label(tab, text="Load a saved result to browse its recorded fields and time points.", anchor="w")
        self.analysis_status.grid(row=9, column=0, columnspan=3, sticky="ew", pady=(2, 0))
        self.analysis_plot_frame = ttk.Frame(tab)
        self.analysis_plot_frame.grid(row=8, column=0, columnspan=3, sticky="nsew")
        self.analysis_plot_frame.columnconfigure(0, weight=1)
        self.analysis_plot_frame.rowconfigure(0, weight=1)
        ttk.Label(
            self.analysis_plot_frame,
            text="Potential and in-plane electric field are available for recorded 2D cases and central x–z cuts of 3D cases.",
            anchor="center", justify="center", wraplength=900,
        ).grid(row=0, column=0, sticky="nsew")

    def _build_console(self):
        box = ttk.LabelFrame(self, text="Activity", padding=6)
        box.grid(row=1, column=0, sticky="ew", padx=9, pady=(0, 9))
        box.columnconfigure(0, weight=1)
        self.console = tk.Text(box, height=6, wrap="word", state="disabled", font=("TkFixedFont", 9))
        self.console.grid(row=0, column=0, sticky="ew")
        scroll = ttk.Scrollbar(box, orient="vertical", command=self.console.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        self.console.configure(yscrollcommand=scroll.set)

    def _log(self, text):
        self._log_lines([str(text).rstrip()])

    def _log_lines(self, lines):
        if not lines:
            return
        self.console.configure(state="normal")
        self.console.insert("end", "\n".join(lines) + "\n")
        self.console.see("end")
        self.console.configure(state="disabled")

    def _refresh_proposal_choices(self):
        selected = self._selected_proposal_id() if hasattr(self, "proposal_var") else None
        self._discover_proposals()
        labels = [f"{p.get('display_name', key)} [{key}]" for key, p in self.proposals.items()]
        self.proposal_label_to_id = {label: key for label, key in zip(labels, self.proposals)}
        self.proposal_box.configure(values=labels)
        self.sim_proposal_box.configure(values=labels)
        label = next((name for name, key in self.proposal_label_to_id.items() if key == selected), None)
        if label:
            self.proposal_var.set(label)
        elif labels:
            self.proposal_box.current(0)
        self.sim_proposal_var.set(self.proposal_var.get())
        if labels and not label:
            self._load_selected_proposal()

    def _selected_proposal_id(self):
        return self.proposal_label_to_id.get(self.proposal_var.get())

    def _selected_proposal(self):
        key = self._selected_proposal_id()
        return (key, self.proposals[key], self.proposal_paths[key]) if key else None

    def _proposal_selected(self, _event=None):
        if self.proposal_dirty and not messagebox.askyesno("Discard unsaved form values?", "Discard the current form changes?"):
            self._refresh_proposal_choices()
            return
        self.proposal_dirty = False
        self._load_selected_proposal()
        self.sim_proposal_var.set(self.proposal_var.get())

    def _load_selected_proposal(self):
        selected = self._selected_proposal()
        if not selected:
            return
        proposal_id, proposal, path = selected
        self.proposal_description.configure(text=f"{proposal.get('description', '')}\nProposal file: {path.relative_to(ROOT)}")
        exps = proposal.get("abstract_experiments", {})
        labels = [f"{exp.get('display_name', exp_id)} [{exp_id}]" for exp_id, exp in exps.items()]
        self.experiment_label_to_id = {label: exp_id for label, exp_id in zip(labels, exps)}
        self.experiment_box.configure(values=labels)
        self.realization_experiment_box.configure(values=labels)
        if labels:
            self.experiment_box.current(0)
            self._load_selected_experiment()
        else:
            self.experiment_var.set("")
            self.current_setup_key = None
            self.experiment_info.configure(text="")
            self.physical_pane.clear("This proposal has no abstract experiments.")
            self.computational_pane.clear("This proposal has no abstract experiments.")
            self.physical_pane.loaded_setup_key = None
            self.computational_pane.loaded_setup_key = None

    def _selected_experiment(self):
        selected = self._selected_proposal()
        exp_id = self.experiment_label_to_id.get(self.experiment_var.get())
        if not selected or not exp_id:
            return None
        key, proposal, path = selected
        return key, proposal, path, exp_id, proposal.get("abstract_experiments", {}).get(exp_id, {})

    def _realization_mode_changed(self, _event=None):
        self._last_realized_parameters = None
        self._last_realized_experiment_id = None
        self.make_2d_var.set(False)
        self.make_2d_check.configure(state="disabled")
        self.add_domain_button.configure(state="disabled")

    def _experiment_selected(self, _event=None):
        if self.proposal_dirty and not messagebox.askyesno("Discard unsaved form values?", "Discard the current form changes?"):
            return
        self.proposal_dirty = False
        self._load_selected_experiment()

    def _load_selected_experiment(self):
        selected = self._selected_experiment()
        if not selected:
            return
        key, proposal, proposal_path, exp_id, experiment = selected
        self._last_realized_parameters = None
        self._last_realized_experiment_id = None
        self.make_2d_var.set(False)
        self.make_2d_check.configure(state="disabled")
        self.add_domain_button.configure(state="disabled")
        fixed, axes, coupled = _effective_settings(proposal, experiment)
        count = 1
        for values in axes.values():
            count *= max(1, len(values))
        if coupled:
            count *= len(next(iter(coupled.values())))
        dimension_values = axes.get("dimension")
        if dimension_values:
            dimension_label = "dimension variable (" + " / ".join(
                str(value).upper() for value in dimension_values
            ) + ")"
        else:
            dimension_label = str(
                experiment.get("computational_dimension", "dimension unspecified")
            )
        self.experiment_info.configure(text=(f"{exp_id} · {dimension_label} · "
                                              f"{count} fixed experiment(s) from the current scan choices"))
        self.current_setup_key = (key, exp_id, experiment.get("physical_setup"), experiment.get("computational_setup"))
        active_pane = self.physical_pane if self.setup_tabs.index("current") == 0 else self.computational_pane
        inactive_pane = self.computational_pane if active_pane is self.physical_pane else self.physical_pane
        active_pane.loaded_setup_key = None
        inactive_pane.clear("Select this tab to load its setup fields.")
        inactive_pane.loaded_setup_key = None
        self._load_active_setup_pane()
        self.proposal_dirty = False

    def _setup_tab_changed(self, _event=None):
        self._load_active_setup_pane()

    def _load_setup_pane(self, pane):
        selected = self._selected_experiment()
        if not selected or self.current_setup_key is None:
            return
        if pane.loaded_setup_key == self.current_setup_key:
            return
        _, proposal, proposal_path, _, experiment = selected
        render_key = self._setup_form_key(pane, proposal, proposal_path.parent, experiment)
        if render_key is not None and pane.loaded_form_key == render_key:
            pane.loaded_setup_key = self.current_setup_key
            return
        pane.load_setup(proposal, proposal_path.parent, experiment)
        pane.loaded_setup_key = self.current_setup_key
        pane.loaded_form_key = render_key if pane.setup_path is not None else None

    def _setup_form_key(self, pane, proposal, proposal_dir, experiment):
        ref = experiment.get(f"{pane.domain}_setup")
        if not isinstance(ref, str) or not ref:
            return None
        path = (proposal_dir / ref).resolve()
        try:
            stat = path.stat()
        except OSError:
            return None
        fixed, axes, coupled = _effective_settings(proposal, experiment)
        settings = {
            "fixed": fixed,
            "axes": axes,
            "coupled_axes": coupled,
            "physical_program": experiment.get("physical_program", {}),
        }
        return (str(path), stat.st_mtime_ns, stat.st_size,
                json.dumps(settings, sort_keys=True, separators=(",", ":"), default=str))

    def _load_active_setup_pane(self):
        pane = self.physical_pane if self.setup_tabs.index("current") == 0 else self.computational_pane
        self._load_setup_pane(pane)

    def _open_proposal(self):
        path = filedialog.askopenfilename(initialdir=str(PROPOSAL_ROOT), filetypes=(("Proposal files", "proposal.json"),))
        if not path:
            return
        candidate = Path(path).resolve()
        if not candidate.is_relative_to(PROPOSAL_ROOT.resolve()):
            messagebox.showerror("Invalid location", "Choose a proposal under configs/specific/proposals/.")
            return
        try:
            proposal = json.loads(candidate.read_text(encoding="utf-8"))
            proposal_id = str(proposal.get("proposal_id", candidate.parent.name))
            if not isinstance(proposal.get("abstract_experiments"), dict):
                raise ValueError("The proposal needs an abstract_experiments section.")
        except Exception as exc:
            messagebox.showerror("Could not open proposal", str(exc))
            return
        self.proposals[proposal_id] = proposal
        self.proposal_paths[proposal_id] = candidate
        self._refresh_proposal_choices()
        label = next((name for name, key in self.proposal_label_to_id.items() if key == proposal_id), None)
        if label:
            self.proposal_var.set(label)
            self._load_selected_proposal()

    def _mark_proposal_dirty(self):
        self.proposal_dirty = True
        self._last_realized_parameters = None
        self._last_realized_experiment_id = None
        if hasattr(self, "make_2d_check"):
            self.make_2d_check.configure(state="disabled")
        if hasattr(self, "add_domain_button"):
            self.add_domain_button.configure(state="disabled")

    def _preserve_sibling_default(self, proposal, selected_experiment_id, domain, setup_path, alias, value):
        if setup_path is None:
            return
        proposal_dir = self.proposal_paths[self._selected_proposal_id()].parent
        ref_key = f"{domain}_setup"
        for exp_id, other in proposal.get("abstract_experiments", {}).items():
            if exp_id == selected_experiment_id:
                continue
            ref = other.get(ref_key)
            if not isinstance(ref, str) or (proposal_dir / ref).resolve() != setup_path.resolve():
                continue
            if alias in other.get("fixed", {}) or alias in other.get("axes", {}) or alias in proposal.get("fixed", {}) or alias in proposal.get("axes", {}):
                continue
            other.setdefault("fixed", {})[alias] = value

    def _save_proposal(self):
        selected = self._selected_experiment()
        if not selected:
            messagebox.showwarning("No abstract experiment", "Select an abstract experiment first.")
            return
        proposal_id, proposal, proposal_path, exp_id, _ = selected
        if not messagebox.askyesno("Save proposal setup", "Save the form values to this abstract experiment and its physical/computational setup files?\n\nThis will update JSON configuration files under configs/."):
            return
        updated = json.loads(json.dumps(proposal))
        experiment = updated["abstract_experiments"][exp_id]
        try:
            self._load_setup_pane(self.physical_pane)
            self._load_setup_pane(self.computational_pane)
            self.physical_pane.finish_pending_build()
            self.computational_pane.finish_pending_build()
            physical_raw = self.physical_pane.updated_setup_raw(updated, experiment, exp_id)[0]
            computational_raw = self.computational_pane.updated_setup_raw(updated, experiment, exp_id)[0]
            _write_json(self.physical_pane.setup_path, physical_raw)
            _write_json(self.computational_pane.setup_path, computational_raw)
            _write_json(proposal_path, updated)
        except Exception as exc:
            messagebox.showerror("Could not save setup", str(exc))
            return
        self.proposals[proposal_id] = updated
        self.proposal_dirty = False
        self._log(f"Saved proposal setup: {proposal_id}/{exp_id}")
        self._load_selected_proposal()

    def _realization_values(self, proposal, experiment, mode, seed):
        fixed, axes, coupled = _effective_settings(proposal, experiment)
        # Collect edits from the visible forms without requiring a save first.
        for pane in (self.physical_pane, self.computational_pane):
            for alias, field in pane.fields.items():
                if not (field.candidate["declared"] or field.candidate.get("simulation_domain")
                        or field.candidate.get("simulation_dimension")
                        or field.candidate.get("simulation_slice")
                        or field.scan_var.get() or alias in fixed or alias in axes):
                    continue
                value, axis = field.value_and_axis()
                if axis is None:
                    fixed[alias] = value
                    axes.pop(alias, None)
                else:
                    fixed.pop(alias, None)
                    axes[alias] = axis
                    coupled.pop(alias, None)
        rng = random.Random(seed)
        selected = dict(fixed)
        def choose(values, alias=None):
            if mode != "middle":
                return rng.choice(values)
            # For an even two-value dimension axis [2D, 3D], choose the upper
            # midpoint (3D), matching the user's intended 2.5 -> 3 convention.
            index = len(values) // 2 if alias == "dimension" else (len(values) - 1) // 2
            return values[index]

        for alias, values in axes.items():
            if not values:
                raise ValueError(f"Parameter {alias} has an empty variable axis.")
            selected[alias] = choose(values, alias)
        for alias, values in coupled.items():
            if values:
                selected[alias] = choose(values)
        # Coupled axes share the same index; preserve their relationship.
        if coupled:
            n = len(next(iter(coupled.values())))
            if any(len(v) != n for v in coupled.values()):
                raise ValueError("Coupled axes need equal numbers of values.")
            index = (n - 1) // 2 if mode == "middle" else rng.randrange(n)
            for alias, values in coupled.items():
                selected[alias] = values[index]
        return selected

    def _add_preview_domain_defaults(self, selected, parameters):
        """Supply full-WORLD DOMAIN defaults without forcing setup-form loading."""
        from mrpc_sim.proposal.expansion import (
            COMPUTATIONAL_DOMAIN_PARAMETERS,
            config_for_point,
        )
        from mrpc_sim.shared.config import load_config_pair, load_setup_variables

        _, _proposal, proposal_path, _experiment_id, experiment = selected
        physical_path = (proposal_path.parent / experiment["physical_setup"]).resolve()
        computational_path = (proposal_path.parent / experiment["computational_setup"]).resolve()
        cfg = load_config_pair(physical_path, computational_path)
        variable_paths = {
            **load_setup_variables(physical_path),
            **load_setup_variables(computational_path),
        }
        geometry_parameters = {
            key: value for key, value in parameters.items()
            if key not in COMPUTATIONAL_DOMAIN_PARAMETERS
        }
        cfg = config_for_point(cfg, geometry_parameters, variable_paths=variable_paths)

        domain = cfg.get("domain")
        if isinstance(domain, dict) and all(
            key in domain and domain[key] is not None
            for key in ("x0_mm", "y0_mm", "z0_mm", "delta_x_mm", "delta_y_mm", "delta_z_mm")
        ):
            defaults = {
                "domain_x0_mm": domain["x0_mm"],
                "domain_y0_mm": domain["y0_mm"],
                "domain_z0_mm": domain["z0_mm"],
                "domain_delta_x_mm": domain["delta_x_mm"],
                "domain_delta_y_mm": domain["delta_y_mm"],
                "domain_delta_z_mm": domain["delta_z_mm"],
            }
        else:
            defaults = _full_world_domain_defaults(cfg)
        for alias, value in defaults.items():
            parameters.setdefault(alias, value)

    def _preview(self):
        selected = self._selected_experiment()
        if not selected:
            messagebox.showwarning("No abstract experiment", "Select an abstract experiment first.")
            return
        mode = self.realization_mode.get()
        seed = secrets.randbits(64) if mode == "random" else 0
        if mode == "random":
            self.seed_display_var.set(f"Random seed used: {seed}")
        else:
            self.seed_display_var.set("Middle realization: no random seed used.")
        try:
            parameters = self._realization_values(selected[1], selected[4], mode, seed)
            self._add_preview_domain_defaults(selected, parameters)
            physical_values = self.physical_pane.current_values()
            computational_values = self.computational_pane.current_values()
        except Exception as exc:
            messagebox.showerror("Cannot resolve realization", str(exc))
            return
        self._last_realized_parameters = dict(parameters)
        self._last_realized_experiment_id = selected[3]
        key, proposal, proposal_path, exp_id, experiment = selected
        try:
            physical_path = (proposal_path.parent / experiment["physical_setup"]).resolve()
            computational_path = (proposal_path.parent / experiment["computational_setup"]).resolve()
        except (KeyError, TypeError) as exc:
            messagebox.showerror("Incomplete abstract experiment", str(exc))
            return
        info = {"proposal_id": key, "experiment_id": exp_id, "experiment": experiment,
                "physical_path": physical_path, "computational_path": computational_path,
                "parameters": parameters,
                "dimension": str(parameters.get("dimension", experiment.get("computational_dimension", "2D"))).upper(),
                "variables": {**physical_values, **computational_values}}
        cache_key = self._preview_cache_key(info)
        if cache_key is not None and cache_key == self._last_preview_key:
            self._show_preview(self._last_preview_result)
            self._log("Reused the most recent geometry preview.")
            return
        # Keep only one scene in memory; the old entry cannot help with this
        # different realization and could otherwise double peak 3D memory.
        self._last_preview_key = None
        self._last_preview_result = None
        info["cache_key"] = cache_key
        self.interactive_scene = None
        self.current_realization_dimension = None
        self.make_2d_check.configure(state="disabled")
        self.add_domain_button.configure(state="disabled")
        self._configure_inspection_plane(None)
        self._draw_interactive_preview()
        self._start_task("Geometry preview", lambda: self._render_preview(info), self._show_preview)

    def _two_d_mesh_template(self, proposal, selected_experiment, proposal_dir):
        current_mesh = self.computational_pane.resolved.get("temporal2d")
        if isinstance(current_mesh, dict) and isinstance(current_mesh.get("mesh"), dict):
            return json.loads(json.dumps(current_mesh))

        source_physical = selected_experiment.get("physical_setup")
        for candidate in proposal.get("abstract_experiments", {}).values():
            if str(candidate.get("computational_dimension", "")).upper() != "2D":
                continue
            if candidate.get("physical_setup") != source_physical:
                continue
            reference = candidate.get("computational_setup")
            if not isinstance(reference, str):
                continue
            try:
                from mrpc_sim.shared.config import load_config
                candidate_cfg = load_config((proposal_dir / reference).resolve())
            except Exception:
                continue
            temporal = candidate_cfg.get("temporal2d")
            if isinstance(temporal, dict) and isinstance(temporal.get("mesh"), dict):
                return json.loads(json.dumps(temporal))

        from mrpc_sim.shared.config import load_config
        default_path = CONFIG_ROOT / "shared" / "computational" / "defaults" / "default.json"
        default_temporal = load_config(default_path).get("temporal2d")
        if not isinstance(default_temporal, dict) or not isinstance(default_temporal.get("mesh"), dict):
            raise ValueError("Could not find a usable temporal2d mesh configuration.")
        return json.loads(json.dumps(default_temporal))

    def _save_as_2d_experiment(self):
        if not self.make_2d_var.get():
            # This checkbox creates a durable experiment entry. Selecting the
            # original 3D experiment again is how the user returns to 3D mode.
            self.make_2d_var.set(True)
            return
        selected = self._selected_experiment()
        if not selected:
            self.make_2d_var.set(False)
            return
        proposal_id, proposal, proposal_path, experiment_id, experiment = selected
        if (
            self.current_realization_dimension != "3D"
            or self._last_realized_parameters is None
            or self._last_realized_experiment_id != experiment_id
        ):
            self.make_2d_var.set(False)
            messagebox.showwarning(
                "Generate a 3D realization first",
                "Generate the selected realization before saving its plane as a 2D experiment.",
            )
            return

        theta = float(self.inspection_theta_var.get())
        offset = float(self.inspection_b_var.get())
        try:
            detector_points = [
                point
                for surface in (self.interactive_scene or {}).get("surfaces", [])
                if surface.get("role") == "gas_gap"
                for face in surface["faces"]
                for point in face
            ]
            if not detector_points:
                raise ValueError("Could not locate the RPC gas gaps in the 3D realization.")
            sin_theta = math.sin(math.radians(theta))
            cos_theta = math.cos(math.radians(theta))
            detector_offsets = [
                (sin_theta * point[0] + cos_theta * point[1]) * 1e3
                for point in detector_points
            ]
            if not min(detector_offsets) < offset < max(detector_offsets):
                raise ValueError("The selected plane must pass through the RPC detector.")

            self._load_setup_pane(self.physical_pane)
            self.physical_pane.finish_pending_build()
            physical_cfg = self.physical_pane.resolved or {}
            feed_cfg = physical_cfg.get("hv_feed")
            if isinstance(feed_cfg, dict):
                terminal_x_mm = float(feed_cfg["source_route_x_mm"]) + 0.5 * float(feed_cfg["width_mm"])
                terminal_y_mm = float(feed_cfg.get("detector_tap_y_mm", 0.0))
                terminal_offset_mm = (
                    math.sin(math.radians(theta)) * terminal_x_mm
                    + math.cos(math.radians(theta)) * terminal_y_mm
                )
                if abs(offset - terminal_offset_mm) > 1e-7:
                    raise ValueError(
                        "This setup has finite HV-feed terminals, so the 2D plane must "
                        "contain them. For the selected θ, set b to "
                        f"{terminal_offset_mm:.9f} mm in the b field, then save again."
                    )

            self._load_setup_pane(self.computational_pane)
            self.computational_pane.finish_pending_build()
            source_comp_path = self.computational_pane.setup_path
            if source_comp_path is None:
                raise ValueError("The selected experiment has no computational setup file.")

            proposal_copy = json.loads(json.dumps(proposal))
            source_experiment_copy = json.loads(json.dumps(experiment))
            computational_raw = self.computational_pane.updated_setup_raw(
                proposal_copy, source_experiment_copy, experiment_id
            )[0]
            temporal2d = self._two_d_mesh_template(
                proposal, experiment, proposal_path.parent
            )
            computational_raw["temporal2d"] = temporal2d
            computational_raw["geometry_slice_2d"] = {
                "theta_deg": theta,
                "b_mm": offset,
            }

            slug = re.sub(r"[^A-Za-z0-9]+", "_", f"theta_{theta:.1f}_b_{offset:.1f}").strip("_")
            base_id = f"{experiment_id}_2d_{slug}"
            new_id = base_id
            suffix = 2
            while new_id in proposal_copy["abstract_experiments"]:
                new_id = f"{base_id}_{suffix}"
                suffix += 1
            comp_name = f"{source_comp_path.stem}_{slug}.json"
            new_comp_path = source_comp_path.with_name(comp_name)
            suffix = 2
            while new_comp_path.exists():
                new_comp_path = source_comp_path.with_name(f"{source_comp_path.stem}_{slug}_{suffix}.json")
                suffix += 1

            new_experiment = json.loads(json.dumps(experiment))
            new_experiment["display_name"] = (
                f"{experiment.get('display_name', experiment_id)} · 2D θ={theta:.1f}°, b={offset:.1f} mm"
            )
            new_experiment["computational_setup"] = new_comp_path.relative_to(proposal_path.parent).as_posix()
            new_experiment["computational_dimension"] = "2D"
            new_experiment["fixed"] = json.loads(json.dumps(self._last_realized_parameters))
            new_experiment["axes"] = {}
            new_experiment.pop("coupled_axes", None)
            new_experiment["setup_label"] = new_id
            proposal_copy["abstract_experiments"][new_id] = new_experiment

            _write_json(new_comp_path, computational_raw)
            _write_json(proposal_path, proposal_copy)
        except Exception as exc:
            self.make_2d_var.set(False)
            self.make_2d_check.configure(state="normal")
            messagebox.showerror("Could not save 2D experiment", str(exc))
            return

        self.proposals[proposal_id] = proposal_copy
        labels = [
            f"{item.get('display_name', item_id)} [{item_id}]"
            for item_id, item in proposal_copy["abstract_experiments"].items()
        ]
        self.experiment_label_to_id = {
            label: item_id for label, item_id in zip(labels, proposal_copy["abstract_experiments"])
        }
        self.experiment_box.configure(values=labels)
        self.realization_experiment_box.configure(values=labels)
        new_label = next(label for label, item_id in self.experiment_label_to_id.items() if item_id == new_id)
        self.experiment_var.set(new_label)
        self.experiment_box.set(new_label)
        self.realization_experiment_box.set(new_label)
        self.proposal_dirty = False
        self._load_selected_experiment()
        self.realization_mode.set("middle")
        self.make_2d_var.set(True)
        self._log(f"Saved 2D realization config: {new_id}")
        self._preview()

    def _save_domain_to_scan(self):
        """Add the displayed DOMAIN as one correlated option for this experiment."""
        selected = self._selected_experiment()
        if (
            not selected
            or self._last_realized_parameters is None
            or self._last_realized_experiment_id != selected[3]
            or self.interactive_scene is None
        ):
            messagebox.showwarning(
                "Generate a realization first",
                "Generate a realization and adjust its DOMAIN before adding it to the scan.",
            )
            return
        if self.proposal_dirty:
            messagebox.showwarning(
                "Save setup changes first",
                "The setup has unsaved edits. Save those changes before adding this DOMAIN to the proposal scan.",
            )
            return

        proposal_id, proposal, proposal_path, experiment_id, experiment = selected
        try:
            domain_values = {
                alias: float(self._last_realized_parameters[alias])
                for alias in DOMAIN_PARAMETER_ALIASES
            }
            if not messagebox.askyesno(
                "Add DOMAIN to scan?",
                "Add the currently displayed DOMAIN as one scan choice for this abstract experiment?\n\n"
                + "\n".join(
                    f"{alias.removeprefix('domain_')}: {value:.6g} mm"
                    for alias, value in domain_values.items()
                ),
            ):
                return

            proposal_copy = json.loads(json.dumps(proposal))
            selected_experiment = proposal_copy["abstract_experiments"][experiment_id]
            fixed, axes, coupled = _effective_settings(proposal_copy, selected_experiment)
            domain_aliases = set(DOMAIN_PARAMETER_ALIASES)

            # Keep prior DOMAIN scan combinations intact while converting them
            # into zipped tuples, so adding a domain never creates unintended
            # cross-combinations between its center and extents.
            defaults = {
                alias: float(fixed.get(alias, domain_values[alias]))
                for alias in DOMAIN_PARAMETER_ALIASES
            }
            domain_axis_names = [name for name in axes if name in domain_aliases]
            from itertools import product
            domain_axis_rows = (
                [dict(zip(domain_axis_names, values)) for values in
                 product(*(axes[name] for name in domain_axis_names))]
                if domain_axis_names else [{}]
            )
            coupled_names = list(coupled)
            coupled_rows = (
                [dict(zip(coupled_names, values)) for values in zip(
                    *(coupled[name] for name in coupled_names)
                )]
                if coupled_names else [{}]
            )
            existing_rows = []
            unrelated_coupled_rows = {}
            for row in coupled_rows:
                base_domain = {
                    alias: row.get(alias, defaults[alias])
                    for alias in DOMAIN_PARAMETER_ALIASES
                }
                other_row = {
                    key: value for key, value in row.items()
                    if key not in domain_aliases
                }
                unrelated_coupled_rows[json.dumps(other_row, sort_keys=True, default=str)] = other_row
                for axis_row in domain_axis_rows:
                    existing_rows.append({**other_row, **base_domain, **axis_row})
            if any(
                all(math.isclose(float(row[alias]), domain_values[alias], rel_tol=0.0, abs_tol=1e-9)
                    for alias in DOMAIN_PARAMETER_ALIASES)
                for row in existing_rows
            ):
                messagebox.showinfo(
                    "DOMAIN already in scan",
                    "This DOMAIN is already one of the selected experiment's scan choices.",
                )
                return

            # Preserve any other correlated choices by pairing this DOMAIN with
            # each existing non-DOMAIN coupled row.
            new_rows = list(existing_rows)
            for other_row in unrelated_coupled_rows.values():
                new_rows.append({**other_row, **domain_values})
            coupled_names_out = list(dict.fromkeys(
                [*coupled_names, *DOMAIN_PARAMETER_ALIASES]
            ))
            selected_experiment["coupled_axes"] = {
                alias: [row[alias] for row in new_rows]
                for alias in coupled_names_out
            }
            # The experiment-level coupled definition takes precedence over
            # proposal defaults; remove local duplicate declarations for clarity.
            for section in ("fixed", "axes", "coupled_axes"):
                values = selected_experiment.get(section)
                if isinstance(values, dict) and section != "coupled_axes":
                    for alias in DOMAIN_PARAMETER_ALIASES:
                        values.pop(alias, None)

            _write_json(proposal_path, proposal_copy)
        except Exception as exc:
            messagebox.showerror("Could not add DOMAIN to scan", str(exc))
            return

        self.proposals[proposal_id] = proposal_copy
        self.proposal_dirty = False
        fixed, axes, coupled = _effective_settings(
            proposal_copy, proposal_copy["abstract_experiments"][experiment_id]
        )
        count = 1
        for values in axes.values():
            count *= max(1, len(values))
        if coupled:
            count *= len(next(iter(coupled.values())))
        current_text = self.experiment_info.cget("text")
        label = current_text.split(" · ", 1)[1] if " · " in current_text else ""
        self.experiment_info.configure(
            text=f"{experiment_id} · {label.split(' · ', 1)[0]} · {count} fixed experiment(s) from the current scan choices"
        )
        self._log(
            f"Added displayed DOMAIN to {experiment_id} scan "
            f"(now {count} fixed experiment(s))."
        )
        messagebox.showinfo(
            "DOMAIN added",
            f"Added the displayed DOMAIN as a correlated scan choice for {experiment_id}.",
        )

    @staticmethod
    def _render_preview(info):
        sys.path.insert(0, str(SOURCE_ROOT))
        from mrpc_sim.shared.config import load_config_pair
        from mrpc_sim.shared.phase_space import WorldRPCSpec
        from mrpc_sim.proposal.expansion import config_for_point
        from mrpc_sim.stage0_setup.simulation_domain import domain_bounds_m
        from mrpc_analysis.shared import geometry_mesh as gm
        from mrpc_sim.shared.config import load_setup_variables

        physical_path = info["physical_path"]
        computational_path = info["computational_path"]
        cfg = load_config_pair(physical_path, computational_path)
        variable_paths = {**load_setup_variables(physical_path), **load_setup_variables(computational_path), **info["variables"]}
        cfg = config_for_point(cfg, info["parameters"], variable_paths=variable_paths)
        dimension = str(info.get(
            "dimension", info["experiment"].get("computational_dimension", "2D")
        )).upper()
        rho_ohm_cm = info["parameters"].get("rho_ohm_cm")
        if rho_ohm_cm is None:
            configured_rho = cfg.get("electrical", {}).get("plate_resistivity_ohm_cm")
            if isinstance(configured_rho, (list, tuple)):
                rho_ohm_cm = configured_rho[-1] if configured_rho else 1e12
            else:
                rho_ohm_cm = configured_rho if configured_rho is not None else 1e12
        spec = WorldRPCSpec(
            cfg=cfg,
            point_id=f"{info['experiment_id']}_preview",
            label=f"{info['proposal_id']} / {info['experiment_id']}",
            rho_ohm_cm=float(rho_ohm_cm),
            rate_hz_cm2=float(info["parameters"].get("rate_Hz_cm2", 0.0)),
            layout=str(info["parameters"].get("layout", "aligned")),
            spacer_shape=str(info["parameters"].get("spacer_shape", "disk")),
            dimension=dimension,
        )
        setup, resolved_cfg = gm._setup(spec)
        axes = gm._mesh(spec, setup, resolved_cfg)
        slice_section = cfg.get("geometry_slice_2d")
        is_3d_slice = (
            dimension == "2D"
            and isinstance(slice_section, dict)
            and bool(slice_section)
            and isinstance(cfg.get("world3d"), dict)
        )
        if is_3d_slice:
            spec_3d = replace(spec, dimension="3D")
            setup_3d, cfg_3d = gm._setup(spec_3d)
            axes_3d = gm._mesh(spec_3d, setup_3d, cfg_3d)
            interactive_scene = MRPCGui._interactive_scene(gm, spec_3d, setup_3d, axes_3d)
            plane_points = MRPCGui._slice_plane_points(spec_3d, setup_3d, slice_section)
            interactive_scene["slice_plane"] = [[float(v) for v in point] for point in plane_points]
            if "theta_deg" in slice_section or "b_mm" in slice_section:
                theta = float(slice_section["theta_deg"])
                offset = float(slice_section["b_mm"])
                label = f"θ={theta:g}°, b={offset:g} mm"
            else:
                plane = str(slice_section.get("plane", "xz")).lower().replace("-", "")
                offset = float(slice_section.get("coordinate_mm", 0.0))
                theta = 90.0 if plane == "yz" else 0.0
                label = f"{plane} plane at {offset:g} mm"
            interactive_scene["slice_plane_label"] = label
            interactive_scene["inspection_plane_defaults"] = {
                "theta_deg": theta,
                "b_mm": offset,
            }
        elif dimension == "2D":
            interactive_scene = None
        elif dimension == "3D":
            interactive_scene = MRPCGui._interactive_scene(gm, spec, setup, axes)
        else:
            raise ValueError(f"Unsupported computational dimension: {dimension}")
        if interactive_scene is not None:
            domain_bounds = domain_bounds_m(cfg)
            if domain_bounds is not None:
                interactive_scene["domain_bounds"] = list(domain_bounds)
        return {"parameters": info["parameters"], "dimension": dimension,
                "nodes": tuple(len(axis) if axis is not None else None for axis in axes),
                "interactive_scene": interactive_scene, "is_3d_slice": is_3d_slice,
                "cache_key": info.get("cache_key")}

    @staticmethod
    def _preview_cache_key(info):
        setup_signatures = []
        for path in (info["physical_path"], info["computational_path"]):
            current = path.resolve()
            visited = set()
            while current not in visited:
                visited.add(current)
                try:
                    stat = current.stat()
                    with current.open(encoding="utf-8") as stream:
                        raw = json.load(stream)
                except (OSError, json.JSONDecodeError):
                    return None
                setup_signatures.append((str(current), stat.st_mtime_ns, stat.st_size))
                parent = raw.get("_extends") if isinstance(raw, dict) else None
                if not isinstance(parent, str) or not parent:
                    break
                current = (current.parent / parent).resolve()
        payload = {
            "proposal_id": info["proposal_id"],
            "experiment_id": info["experiment_id"],
            "dimension": info.get(
                "dimension", info["experiment"].get("computational_dimension", "2D")
            ),
            "setups": setup_signatures,
            "parameters": info["parameters"],
            "variables": info["variables"],
        }
        return json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)

    @staticmethod
    def _slice_plane_points(spec, setup, section):
        world_bounds = setup.world.bounds
        y_min = float(spec.cfg["world3d"]["y_min_mm"]) * 1e-3
        y_max = float(spec.cfg["world3d"]["y_max_mm"]) * 1e-3
        if "theta_deg" in section or "b_mm" in section:
            theta = math.radians(float(section["theta_deg"]))
            offset = float(section["b_mm"]) * 1e-3
        else:
            plane = str(section.get("plane", "xz")).lower().replace("-", "")
            coordinate = float(section.get("coordinate_mm", 0.0)) * 1e-3
            if plane == "xz":
                theta, offset = 0.0, coordinate
            elif plane == "yz":
                theta, offset = math.pi / 2.0, coordinate
            else:
                raise ValueError(f"Unsupported 2D slice plane: {plane}")

        sin_theta, cos_theta = math.sin(theta), math.cos(theta)
        corners = (
            (world_bounds.x_min_m, y_min), (world_bounds.x_max_m, y_min),
            (world_bounds.x_max_m, y_max), (world_bounds.x_min_m, y_max),
        )
        intersections = []
        tolerance = 1e-12
        for first, second in zip(corners, corners[1:] + corners[:1]):
            f_first = sin_theta * first[0] + cos_theta * first[1] - offset
            f_second = sin_theta * second[0] + cos_theta * second[1] - offset
            if abs(f_first) <= tolerance:
                intersections.append(first)
            if abs(f_second) <= tolerance:
                intersections.append(second)
            elif (f_first < -tolerance and f_second > tolerance) or (
                f_first > tolerance and f_second < -tolerance
            ):
                fraction = f_first / (f_first - f_second)
                intersections.append((
                    first[0] + fraction * (second[0] - first[0]),
                    first[1] + fraction * (second[1] - first[1]),
                ))
        unique = []
        for point in intersections:
            if not any(math.dist(point, other) <= tolerance for other in unique):
                unique.append(point)
        if len(unique) < 2:
            raise ValueError("The selected 2D slice plane does not cross the 3D WORLD.")
        unique.sort(key=lambda point: cos_theta * point[0] - sin_theta * point[1])
        start, end = unique[0], unique[-1]
        u_start = cos_theta * start[0] - sin_theta * start[1]
        u_end = cos_theta * end[0] - sin_theta * end[1]
        xy = (
            (u_start * cos_theta + offset * sin_theta,
             offset * cos_theta - u_start * sin_theta),
            (u_end * cos_theta + offset * sin_theta,
             offset * cos_theta - u_end * sin_theta),
        )
        return [
            (xy[0][0], xy[0][1], world_bounds.z_min_m),
            (xy[1][0], xy[1][1], world_bounds.z_min_m),
            (xy[1][0], xy[1][1], world_bounds.z_max_m),
            (xy[0][0], xy[0][1], world_bounds.z_max_m),
        ]

    @staticmethod
    def _interactive_scene(gm, spec, setup, axes):
        """Prepare lightweight 3D faces and mesh lines for the Tk canvas renderer."""
        world = setup.world
        cfg = spec.cfg
        y_bounds = (
            float(cfg["world3d"]["y_min_mm"]) * 1e-3,
            float(cfg["world3d"]["y_max_mm"]) * 1e-3,
        )
        disk_mode = cfg.get("geometry3d", {}).get("spacer_geometry") == "disk"
        material_ids = {world.fill_material_id, *(region.material_id for region in world.regions)}
        if disk_mode:
            material_ids.add(gm.RUNTIME_SPACER_ID)
        electrode_cfg = cfg.get("geometry3d", {}).get("electrode_model")
        if electrode_cfg:
            base_material = "copper electrode" if electrode_cfg["base_material"] == "copper" else "resistive-paint electrode"
            material_ids.add(base_material)
            if electrode_cfg.get("silver_pattern", "none") != "none":
                material_ids.add("silver electrode")
        colors = gm._material_colors(sorted(material_ids))
        surfaces = []
        for region in world.regions:
            if disk_mode and region.role == "spacer":
                continue
            faces = gm._solid_faces(region, cfg, y_bounds)
            if faces:
                surfaces.append((faces, colors[region.material_id], 0.55, str(region.role)))
        if disk_mode:
            gap_bounds = setup.detector.metadata["gap_bounds_z_m"]
            x_origin = float(cfg.get("world", {}).get("detector_origin_x_mm", 0.0)) * 1e-3
            disk_faces = gm._disk_faces(cfg, gap_bounds, y_bounds, x_origin)
            if disk_faces:
                surfaces.append((disk_faces, colors[gm.RUNTIME_SPACER_ID], 0.92, "spacer"))
        electrode_colors = {
            "copper electrode": "#b87333",
            "resistive-paint electrode": "#218c83",
            "silver electrode": "#d5d9df",
        }
        for box, material, opacity, z_min, z_max in gm._electrode_solids(spec):
            vertices, face_indices = gm._box_faces((*box, z_min, z_max))
            faces = [[vertices[index] for index in face] for face in face_indices]
            color = electrode_colors[material]
            material_ids.add(material)
            surfaces.append((faces, color, opacity, "electrode"))

        x_axis, y_axis, z_axis = axes
        selections = {
            "x": gm._mesh_index_selection(x_axis, gm._mesh_features(setup, spec, "x")),
            "y": gm._mesh_index_selection(y_axis, gm._mesh_features(setup, spec, "y")),
            "z": gm._mesh_index_selection(z_axis, gm._mesh_features(setup, spec, "z")),
        }
        bounds = world.bounds
        terminal_points = [
            point for point in world.points
            if getattr(point, "boundary_condition", {}).get("type") == "dirichlet"
        ]
        terminal_x = [float(point.x_m) for point in terminal_points]
        detector_bounds = setup.detector.metadata.get("bounds")
        if detector_bounds is not None:
            required_z_min = float(detector_bounds.z_min_m)
            required_z_max = float(detector_bounds.z_max_m)
        else:
            required_z_min, required_z_max = bounds.z_min_m, bounds.z_max_m
        if terminal_points:
            required_z_min = min(required_z_min, *(float(point.z_m) for point in terminal_points))
            required_z_max = max(required_z_max, *(float(point.z_m) for point in terminal_points))
            required_x_min, required_x_max = min(terminal_x), max(terminal_x)
        else:
            required_x_min = required_x_max = 0.5 * (bounds.x_min_m + bounds.x_max_m)
        feed = cfg.get("hv_feed", {})
        if isinstance(feed, dict) and "detector_tap_y_mm" in feed:
            required_y_min = required_y_max = float(feed["detector_tap_y_mm"]) * 1e-3
        else:
            required_y_min = required_y_max = 0.5 * (y_bounds[0] + y_bounds[1])
        return {
            "surfaces": [
                {"faces": [[[float(v) for v in point] for point in face] for face in faces],
                 "color": color if isinstance(color, str) else "#%02x%02x%02x" % tuple(round(255 * c) for c in color[:3]),
                 "alpha": float(alpha), "role": role}
                for faces, color, alpha, role in surfaces
            ],
            "mesh_axes": {
                "x": [float(value) for value in selections["x"]],
                "y": [float(value) for value in selections["y"]],
                "z": [float(value) for value in selections["z"]],
            },
            "mesh_limits": [float(x_axis[0]), float(x_axis[-1]),
                            float(y_axis[0]), float(y_axis[-1]),
                            float(z_axis[0]), float(z_axis[-1])],
            "bounds": [bounds.x_min_m, bounds.x_max_m, y_axis[0], y_axis[-1], bounds.z_min_m, bounds.z_max_m],
            "world_bounds": [
                bounds.x_min_m, bounds.x_max_m,
                y_bounds[0], y_bounds[1],
                bounds.z_min_m, bounds.z_max_m,
            ],
            "domain_required_bounds": [
                required_x_min, required_x_max,
                required_y_min, required_y_max,
                required_z_min, required_z_max,
            ],
            "cells": [len(x_axis) - 1, len(y_axis) - 1, len(z_axis) - 1],
        }

    def _rotation_start(self, event):
        self._rotation_anchor = (event.x, event.y)

    def _configure_inspection_plane(self, scene):
        self._cancel_inspection_cut_redraw()
        self.inspection_cut_polygons = None
        self.inspection_cut_canvas.delete("all")
        if self.inspection_cut_frame.winfo_manager() == "grid":
            self.inspection_cut_frame.grid_remove()
        if scene is None:
            self.inspection_plane_var.set(False)
            self.inspection_plane_check.configure(state="disabled")
            self.inspection_theta_scale.configure(state="disabled")
            self.inspection_b_scale.configure(state="disabled")
            self.inspection_b_entry.configure(state="disabled")
            self.inspection_controls.grid_remove()
            self._update_visualization_layout()
            return

        has_model_slice = bool(scene.get("slice_plane"))
        self.inspection_plane_var.set(has_model_slice)
        self.inspection_plane_check.configure(state="normal")
        for widget in (self.inspection_theta_scale, self.inspection_b_scale,
                       self.inspection_b_entry):
            widget.configure(state="normal")
        defaults = scene.get("inspection_plane_defaults", {})
        theta = float(defaults.get("theta_deg", 0.0))
        self.inspection_theta_var.set(theta)
        self._update_inspection_b_range()
        low, high = self._inspection_b_limits_mm(theta)
        requested_b = float(defaults.get("b_mm", 0.5 * (low + high)))
        self.inspection_b_var.set(min(high, max(low, requested_b)))
        self._inspection_plane_changed()
        if has_model_slice:
            self.inspection_theta_scale.configure(state="disabled")
            self.inspection_b_scale.configure(state="disabled")
            self.inspection_b_entry.configure(state="disabled")
        self._toggle_inspection_section()

    def _configure_domain_controls(self, scene):
        if scene is None:
            self._domain_values_initialized = False
            for scale in self.domain_control_scales.values():
                scale.configure(state="disabled")
            return
        world = scene.get("world_bounds", scene["bounds"])
        required = scene.get("domain_required_bounds", world)
        current = scene.get("domain_bounds") or world
        self._updating_domain_controls = True
        try:
            for axis, center_index, extent_index in (
                ("x", 0, 1), ("y", 2, 3), ("z", 4, 5)
            ):
                lower, upper = float(world[center_index]), float(world[extent_index])
                span = max((upper - lower) * 1e3, 0.1)
                required_min = float(required[center_index]) * 1e3
                required_max = float(required[extent_index]) * 1e3
                min_extent = min(span, max(0.1, required_max - required_min))
                center = 0.5 * (float(current[center_index]) + float(current[extent_index])) * 1e3
                extent = (float(current[extent_index]) - float(current[center_index])) * 1e3
                extent = min(span, max(min_extent, extent))
                center_min = max(lower * 1e3 + extent / 2.0, required_max - extent / 2.0)
                center_max = min(upper * 1e3 - extent / 2.0, required_min + extent / 2.0)
                center = min(center_max, max(center_min, center))
                self.domain_extent_scales[axis].configure(from_=min_extent, to=span)
                self.domain_extent_vars[axis].set(extent)
                self.domain_center_scales[axis].configure(
                    from_=center_min, to=center_max
                )
                self.domain_center_vars[axis].set(center)
                self.domain_control_text[f"d{axis}"].set(f"{extent:.3f} mm")
                self.domain_control_text[f"{axis}0"].set(f"{center:.3f} mm")
                self.domain_control_scales[f"d{axis}"].configure(state="normal")
                self.domain_control_scales[f"{axis}0"].configure(state="normal")
            scene["domain_bounds"] = [float(value) for value in current]
            self._domain_values_initialized = True
        finally:
            self._updating_domain_controls = False
        self._sync_domain_parameters()

    def _sync_domain_parameters(self):
        if self._last_realized_parameters is None:
            return
        self._last_realized_parameters.update({
            "domain_x0_mm": float(self.domain_center_vars["x"].get()),
            "domain_y0_mm": float(self.domain_center_vars["y"].get()),
            "domain_z0_mm": float(self.domain_center_vars["z"].get()),
            "domain_delta_x_mm": float(self.domain_extent_vars["x"].get()),
            "domain_delta_y_mm": float(self.domain_extent_vars["y"].get()),
            "domain_delta_z_mm": float(self.domain_extent_vars["z"].get()),
        })

    def _domain_controls_changed(self, _value=None):
        scene = self.interactive_scene
        if scene is None or self._updating_domain_controls or not self._domain_values_initialized:
            return
        world = scene.get("world_bounds", scene["bounds"])
        required = scene.get("domain_required_bounds", world)
        bounds = []
        self._updating_domain_controls = True
        try:
            for axis, index in (("x", 0), ("y", 2), ("z", 4)):
                world_min = float(world[index]) * 1e3
                world_max = float(world[index + 1]) * 1e3
                required_min = float(required[index]) * 1e3
                required_max = float(required[index + 1]) * 1e3
                minimum_extent = max(0.1, required_max - required_min)
                extent = min(
                    world_max - world_min,
                    max(minimum_extent, float(self.domain_extent_vars[axis].get())),
                )
                center_min = max(
                    world_min + 0.5 * extent,
                    required_max - 0.5 * extent,
                )
                center_max = min(
                    world_max - 0.5 * extent,
                    required_min + 0.5 * extent,
                )
                center = min(
                    center_max,
                    max(center_min, float(self.domain_center_vars[axis].get())),
                )
                self.domain_extent_vars[axis].set(extent)
                self.domain_center_vars[axis].set(center)
                self.domain_extent_scales[axis].configure(
                    from_=minimum_extent, to=world_max - world_min
                )
                self.domain_center_scales[axis].configure(from_=center_min, to=center_max)
                self.domain_control_text[f"d{axis}"].set(f"{extent:.3f} mm")
                self.domain_control_text[f"{axis}0"].set(f"{center:.3f} mm")
                bounds.extend(((center - 0.5 * extent) * 1e-3,
                               (center + 0.5 * extent) * 1e-3))
        finally:
            self._updating_domain_controls = False
        scene["domain_bounds"] = bounds
        self._sync_domain_parameters()
        self._update_inspection_b_range()
        self.inspection_b_text.set(f"{self.inspection_b_var.get():.1f} mm")
        if self.focus_get() is not self.inspection_b_entry:
            self.inspection_b_entry_var.set(f"{self.inspection_b_var.get():.9f}")
        self._draw_interactive_preview()
        if self.inspection_plane_var.get():
            self._schedule_inspection_cut_redraw()

    def _zoom_domain_preview(self, event):
        if self.interactive_scene is None:
            return "break"
        direction = 1 if getattr(event, "num", None) == 4 or getattr(event, "delta", 0) > 0 else -1
        factor = 1.12 if direction > 0 else 1 / 1.12
        self.domain_zoom_var.set(max(0.45, min(6.0, self.domain_zoom_var.get() * factor)))
        self._draw_domain_preview()
        return "break"

    def _update_visualization_layout(self):
        if not hasattr(self, "interactive_content"):
            return
        if self.show_domain_view_var.get():
            self.domain_controls.grid()
        else:
            self.domain_controls.grid_remove()
        if self.inspection_plane_var.get() and self.interactive_scene is not None:
            self.inspection_controls.grid()
        else:
            self.inspection_controls.grid_remove()
        for widget in (
            self.world_view_frame, self.domain_view_frame, self.inspection_cut_frame
        ):
            widget.grid_remove()
        visible = []
        if self.show_global_view_var.get():
            visible.append(self.world_view_frame)
        if self.show_domain_view_var.get():
            visible.append(self.domain_view_frame)
        if self.inspection_plane_var.get() and self.interactive_scene is not None:
            visible.append(self.inspection_cut_frame)
        for column in range(3):
            self.interactive_content.columnconfigure(column, weight=0)
        for column, widget in enumerate(visible):
            self.interactive_content.columnconfigure(column, weight=1)
            padx = (6, 0) if column else 0
            widget.grid(row=0, column=column, sticky="nsew", padx=padx)
        self._draw_interactive_preview()
        self._draw_domain_preview()
        if self.inspection_plane_var.get() and self.inspection_cut_polygons is not None:
            self._draw_inspection_cut()

    def _inspection_b_limits_mm(self, theta_deg):
        if self.interactive_scene is None:
            return -100.0, 100.0
        x0, x1, y0, y1, _, _ = (
            self.interactive_scene.get("domain_bounds")
            or self.interactive_scene["bounds"]
        )
        theta = math.radians(float(theta_deg))
        sin_theta, cos_theta = math.sin(theta), math.cos(theta)
        projected = [
            (sin_theta * x + cos_theta * y) * 1e3
            for x in (x0, x1) for y in (y0, y1)
        ]
        return min(projected), max(projected)

    def _update_inspection_b_range(self):
        if self.interactive_scene is None:
            return
        low, high = self._inspection_b_limits_mm(self.inspection_theta_var.get())
        current = min(high, max(low, self.inspection_b_var.get()))
        self.inspection_b_scale.configure(from_=low, to=high)
        self.inspection_b_var.set(current)

    def _inspection_plane_changed(self, _value=None):
        if self.interactive_scene is None:
            return
        self._update_inspection_b_range()
        self.inspection_theta_text.set(f"{self.inspection_theta_var.get():.1f}°")
        self.inspection_b_text.set(f"{self.inspection_b_var.get():.1f} mm")
        if self.focus_get() is not self.inspection_b_entry:
            self.inspection_b_entry_var.set(f"{self.inspection_b_var.get():.9f}")
        self._draw_interactive_preview()
        if self.inspection_plane_var.get():
            self._schedule_inspection_cut_redraw()

    def _commit_inspection_b_entry(self, _event=None):
        try:
            value = float(self.inspection_b_entry_var.get())
        except ValueError:
            self.inspection_b_entry_var.set(f"{self.inspection_b_var.get():.9f}")
            return "break"
        low, high = self._inspection_b_limits_mm(self.inspection_theta_var.get())
        if not low <= value <= high:
            messagebox.showwarning(
                "Plane offset outside the world",
                f"For the current θ, b must be between {low:.6f} and {high:.6f} mm.",
            )
            self.inspection_b_entry_var.set(f"{self.inspection_b_var.get():.9f}")
            return "break"
        self.inspection_b_var.set(value)
        self._inspection_plane_changed()
        return "break"

    def _schedule_inspection_cut_redraw(self):
        # Coalesce rapid Scale callbacks while keeping the cut live during drag.
        if self._inspection_cut_redraw_job is None:
            self._inspection_cut_redraw_job = self.after(
                30, self._draw_scheduled_inspection_cut
            )

    def _draw_scheduled_inspection_cut(self):
        self._inspection_cut_redraw_job = None
        if self.inspection_plane_var.get() and self.interactive_scene is not None:
            self._render_inspection_cut()

    def _cancel_inspection_cut_redraw(self):
        if self._inspection_cut_redraw_job is not None:
            try:
                self.after_cancel(self._inspection_cut_redraw_job)
            except tk.TclError:
                pass
            self._inspection_cut_redraw_job = None

    def _toggle_inspection_section(self):
        if self.interactive_scene is None:
            self.inspection_plane_var.set(False)
            self.inspection_controls.grid_remove()
            self._update_visualization_layout()
            return
        if self.inspection_plane_var.get():
            self.inspection_controls.grid()
            self._render_inspection_cut()
        else:
            self._cancel_inspection_cut_redraw()
            self.inspection_cut_polygons = None
            self.inspection_cut_canvas.delete("all")
            self.inspection_cut_frame.grid_remove()
            self.inspection_controls.grid_remove()
            self.interactive_scene["domain_cut_bounds"] = None
        self._update_visualization_layout()
        self._draw_interactive_preview()

    @staticmethod
    def _inspection_plane_corners(scene, theta_deg, b_mm):
        x0, x1, y0, y1, z0, z1 = scene["bounds"]
        theta = math.radians(float(theta_deg))
        sin_theta, cos_theta = math.sin(theta), math.cos(theta)
        offset_m = float(b_mm) * 1e-3
        rectangle = ((x0, y0), (x1, y0), (x1, y1), (x0, y1))
        intersections = []
        tolerance = 1e-10
        for first, second in zip(rectangle, rectangle[1:] + rectangle[:1]):
            f_first = sin_theta * first[0] + cos_theta * first[1] - offset_m
            f_second = sin_theta * second[0] + cos_theta * second[1] - offset_m
            if abs(f_first) <= tolerance:
                intersections.append(first)
            if (f_first < -tolerance and f_second > tolerance) or (
                f_first > tolerance and f_second < -tolerance
            ):
                fraction = f_first / (f_first - f_second)
                intersections.append((
                    first[0] + fraction * (second[0] - first[0]),
                    first[1] + fraction * (second[1] - first[1]),
                ))

        unique = []
        for point in intersections:
            if not any(
                (point[0] - other[0]) ** 2 + (point[1] - other[1]) ** 2 <= tolerance ** 2
                for other in unique
            ):
                unique.append(point)
        if len(unique) < 2:
            return []
        unique.sort(key=lambda point: cos_theta * point[0] - sin_theta * point[1])
        start, end = unique[0], unique[-1]
        return [
            (start[0], start[1], z0),
            (end[0], end[1], z0),
            (end[0], end[1], z1),
            (start[0], start[1], z1),
        ]

    @staticmethod
    def _inspection_cross_section_polygons(scene, theta_deg, b_mm):
        """Intersect scene solids with a vertical plane, keeping disjoint cuts separate."""
        theta = math.radians(float(theta_deg))
        sin_theta, cos_theta = math.sin(theta), math.cos(theta)
        offset_m = float(b_mm) * 1e-3
        tolerance = 1e-10
        polygons = []
        domain_rect = None
        domain_bounds = scene.get("domain_bounds")
        if domain_bounds is not None:
            domain_scene = dict(scene, bounds=domain_bounds)
            domain_plane = MRPCGui._inspection_plane_corners(
                domain_scene, theta_deg, b_mm
            )
            if not domain_plane:
                return []
            u_values = [cos_theta * point[0] - sin_theta * point[1]
                        for point in domain_plane]
            domain_rect = (
                min(u_values), max(u_values), domain_bounds[4], domain_bounds[5]
            )

        def clip_polygon(points, rect):
            if rect is None:
                return points
            result = list(points)
            for axis, limit, keep_greater in (
                (0, rect[0], True), (0, rect[1], False),
                (1, rect[2], True), (1, rect[3], False),
            ):
                if not result:
                    break
                clipped = []
                previous = result[-1]
                previous_inside = previous[axis] >= limit - tolerance if keep_greater else previous[axis] <= limit + tolerance
                for current in result:
                    current_inside = current[axis] >= limit - tolerance if keep_greater else current[axis] <= limit + tolerance
                    if current_inside != previous_inside:
                        delta = current[axis] - previous[axis]
                        if abs(delta) > 1e-15:
                            fraction = (limit - previous[axis]) / delta
                            clipped.append((
                                previous[0] + fraction * (current[0] - previous[0]),
                                previous[1] + fraction * (current[1] - previous[1]),
                            ))
                    if current_inside:
                        clipped.append(current)
                    previous, previous_inside = current, current_inside
                result = clipped
            return result

        for surface in scene["surfaces"]:
            segments = []
            for face in surface["faces"]:
                if len(face) < 2:
                    continue
                intersections = []
                for first, second in zip(face, face[1:] + face[:1]):
                    f_first = sin_theta * first[0] + cos_theta * first[1] - offset_m
                    f_second = sin_theta * second[0] + cos_theta * second[1] - offset_m
                    if abs(f_first) <= tolerance:
                        intersections.append(first)
                    if abs(f_second) <= tolerance:
                        intersections.append(second)
                    elif (f_first < -tolerance and f_second > tolerance) or (
                        f_first > tolerance and f_second < -tolerance
                    ):
                        fraction = f_first / (f_first - f_second)
                        intersections.append(tuple(
                            float(a + fraction * (b - a))
                            for a, b in zip(first, second)
                        ))
                unique = {}
                for point in intersections:
                    unique[tuple(round(float(value), 10) for value in point)] = point
                points = list(unique.values())
                if len(points) == 2:
                    segments.append((points[0], points[1]))
                elif len(points) > 2 and all(
                    abs(sin_theta * point[0] + cos_theta * point[1] - offset_m) <= tolerance
                    for point in points
                ):
                    # Preserve a face that lies exactly in the cut plane.
                    for first, second in zip(face, face[1:] + face[:1]):
                        if (
                            abs(sin_theta * first[0] + cos_theta * first[1] - offset_m) <= tolerance
                            and abs(sin_theta * second[0] + cos_theta * second[1] - offset_m) <= tolerance
                        ):
                            segments.append((first, second))

            # A scene surface may contain multiple disconnected solids, such
            # as all of the disk spacers. Reconstruct each cut loop separately.
            point_by_key = {}
            adjacency = {}
            for first, second in segments:
                first_key = tuple(round(float(value), 10) for value in first)
                second_key = tuple(round(float(value), 10) for value in second)
                if first_key == second_key:
                    continue
                point_by_key.setdefault(first_key, first)
                point_by_key.setdefault(second_key, second)
                adjacency.setdefault(first_key, set()).add(second_key)
                adjacency.setdefault(second_key, set()).add(first_key)

            remaining = set(adjacency)
            while remaining:
                start = remaining.pop()
                component = {start}
                pending = [start]
                while pending:
                    current = pending.pop()
                    for neighbor in adjacency[current]:
                        if neighbor in remaining:
                            remaining.remove(neighbor)
                            component.add(neighbor)
                            pending.append(neighbor)
                if len(component) < 3:
                    continue
                section_points = [
                    (cos_theta * point_by_key[key][0] - sin_theta * point_by_key[key][1],
                     point_by_key[key][2])
                    for key in component
                ]
                center_u = sum(point[0] for point in section_points) / len(section_points)
                center_z = sum(point[1] for point in section_points) / len(section_points)
                section_points.sort(
                    key=lambda point: math.atan2(point[1] - center_z, point[0] - center_u)
                )
                section_points = clip_polygon(section_points, domain_rect)
                if len(section_points) < 3:
                    continue
                polygons.append({
                    "points": section_points,
                    "color": surface["color"],
                    "alpha": surface["alpha"],
                    "z_center": center_z,
                    "is_spacer": surface.get("role") == "spacer",
                })
        return sorted(polygons, key=lambda polygon: (polygon["is_spacer"], polygon["z_center"]))

    def _render_inspection_cut(self):
        if self.interactive_scene is None:
            return
        theta = float(self.inspection_theta_var.get())
        offset = float(self.inspection_b_var.get())
        self.inspection_cut_polygons = self._inspection_cross_section_polygons(
            self.interactive_scene, theta, offset
        )
        domain_bounds = self.interactive_scene.get("domain_bounds")
        self.interactive_scene["domain_cut_bounds"] = None
        if domain_bounds is not None:
            domain_plane = self._inspection_plane_corners(
                dict(self.interactive_scene, bounds=domain_bounds), theta, offset
            )
            if domain_plane:
                sin_theta, cos_theta = math.sin(math.radians(theta)), math.cos(math.radians(theta))
                u_values = [cos_theta * point[0] - sin_theta * point[1]
                            for point in domain_plane]
                self.interactive_scene["domain_cut_bounds"] = (
                    min(u_values), max(u_values), domain_bounds[4], domain_bounds[5]
                )
        self.inspection_cut_title = f"θ={theta:.1f}° · b={offset:.1f} mm · DOMAIN section"
        for column in range(3):
            self.interactive_content.columnconfigure(column, weight=2)
        self.inspection_cut_frame.grid(row=0, column=2, sticky="nsew", padx=(6, 0))
        self._draw_inspection_cut()

    def _draw_inspection_cut(self):
        canvas = getattr(self, "inspection_cut_canvas", None)
        polygons = self.inspection_cut_polygons
        if canvas is None or polygons is None or not canvas.winfo_exists():
            return
        canvas.delete("all")
        width = max(canvas.winfo_width(), 2)
        height = max(canvas.winfo_height(), 2)
        canvas.create_text(
            width / 2, 12,
            text=f"{self.inspection_cut_title} (Z × {self.z_visual_scale_var.get():g} visual stretch)",
            fill="#374151", anchor="center",
        )
        if not polygons:
            canvas.create_text(
                width / 2, height / 2,
                text="The selected plane does not intersect the displayed geometry.",
                fill="#4b5563", justify="center", width=max(120, width - 24),
            )
            return

        all_points = [point for polygon in polygons for point in polygon["points"]]
        domain_rect = (self.interactive_scene or {}).get("domain_cut_bounds")
        if domain_rect is None:
            min_u = min(point[0] for point in all_points)
            max_u = max(point[0] for point in all_points)
            min_z = min(point[1] for point in all_points)
            max_z = max(point[1] for point in all_points)
        else:
            min_u, max_u, min_z, max_z = domain_rect
        x_visual_scale = float(self.x_visual_scale_var.get())
        theta = math.radians(self.inspection_theta_var.get())
        u_visual_scale = math.hypot(
            x_visual_scale * math.cos(theta),
            self.y_visual_scale_var.get() * math.sin(theta),
        )
        span_u = max((max_u - min_u) * u_visual_scale, 1e-12)
        z_reference = 0.5 * (min_z + max_z)
        z_visual_scale = float(self.z_visual_scale_var.get())
        display_min_z = z_reference + z_visual_scale * (min_z - z_reference)
        display_max_z = z_reference + z_visual_scale * (max_z - z_reference)
        span_z = max(display_max_z - display_min_z, 1e-12)
        plot_left, plot_right = 24.0, width - 24.0
        plot_top, plot_bottom = 30.0, height - 32.0
        plot_width = max(plot_right - plot_left, 1.0)
        plot_height = max(plot_bottom - plot_top, 1.0)
        scale = min(plot_width / span_u, plot_height / span_z)
        drawn_width = span_u * scale
        drawn_height = span_z * scale
        left = plot_left + (plot_width - drawn_width) / 2
        bottom = plot_top + (plot_height + drawn_height) / 2

        def screen(point):
            u, z = point
            display_z = z_reference + z_visual_scale * (z - z_reference)
            return (
                left + (u - min_u) * u_visual_scale * scale,
                bottom - (display_z - display_min_z) * scale,
            )

        for polygon in polygons:
            coords = [screen(point) for point in polygon["points"]]
            stipple = "" if polygon["alpha"] >= 0.8 else "gray50"
            canvas.create_polygon(
                *[value for point in coords for value in point],
                fill=polygon["color"], outline="#526174", width=1,
                stipple=stipple,
            )
        canvas.create_text(
            width / 2, height - 10,
            text=f"u = cos(θ)x − sin(θ)y [mm] (×{u_visual_scale:g})     z [mm] (×{z_visual_scale:g})",
            fill="#374151", anchor="center",
        )

    def _save_3d_screenshot(self):
        if self.interactive_scene is None:
            messagebox.showwarning("No 3D view", "Build a 3D realization before saving a screenshot.")
            return
        self._draw_interactive_preview()
        self._save_canvas_screenshot(
            self.interactive_canvas, "3D",
            self._screenshot_camera_suffix(self.interactive_zoom),
        )

    def _save_domain_screenshot(self):
        if not self.interactive_scene or self.interactive_scene.get("domain_bounds") is None:
            messagebox.showwarning("No DOMAIN view", "Generate a realization before saving the DOMAIN view.")
            return
        self._draw_domain_preview()
        self._save_canvas_screenshot(
            self.domain_canvas, "DOMAIN",
            "__DOMAIN" + self._screenshot_camera_suffix(self.domain_zoom_var.get()),
        )

    def _save_inspection_screenshot(self):
        self._cancel_inspection_cut_redraw()
        self._render_inspection_cut()
        if not self.inspection_cut_polygons:
            messagebox.showwarning("No 2D cross-section", "Choose a plane that intersects the geometry before saving.")
            return
        suffix = (
            f"__2D__theta-{self.inspection_theta_var.get():.1f}deg"
            f"__offset-{self.inspection_b_var.get():.1f}mm"
            f"__x-stretch-{self.x_visual_scale_var.get():g}x"
            f"__y-stretch-{self.y_visual_scale_var.get():g}x"
            f"__z-stretch-{self.z_visual_scale_var.get():g}x"
        )
        self._save_canvas_screenshot(self.inspection_cut_canvas, "2D cross-section", suffix)

    def _screenshot_camera_suffix(self, zoom):
        return (
            f"__zoom-{zoom:.2f}x__x-stretch-{self.x_visual_scale_var.get():g}x"
            f"__y-stretch-{self.y_visual_scale_var.get():g}x"
            f"__z-stretch-{self.z_visual_scale_var.get():g}x"
            f"__azimuth-{self.interactive_azimuth:.1f}deg"
            f"__elevation-{self.interactive_elevation:.1f}deg"
        )

    def _save_canvas_screenshot(self, canvas, view_label, view_suffix):
        selected = self._selected_experiment()
        if not selected:
            messagebox.showwarning("No abstract experiment", "Select an abstract experiment first.")
            return
        _, proposal, _, exp_id, experiment = selected
        proposal_label = str(proposal.get("display_name", selected[0]))
        experiment_label = str(experiment.get("display_name", exp_id))

        def filename_part(value):
            return re.sub(r"[^A-Za-z0-9._-]+", "_", value).strip("._-") or "unnamed"

        filename = (
            f"{filename_part(proposal_label)}__{filename_part(experiment_label)}"
            f"{view_suffix}.eps"
        )
        output = GUI_FIGURES / filename
        suffix = 2
        while output.exists():
            output = GUI_FIGURES / f"{Path(filename).stem}__{suffix}.eps"
            suffix += 1
        try:
            GUI_FIGURES.mkdir(parents=True, exist_ok=True)
            canvas.postscript(file=str(output), colormode="color")
        except (OSError, tk.TclError) as exc:
            messagebox.showerror("Could not save screenshot", str(exc))
            return
        self._log(f"Saved {view_label} screenshot: {output.relative_to(ROOT)}")
        messagebox.showinfo(f"{view_label} screenshot saved", f"Saved current view to:\n{output.relative_to(ROOT)}")

    def _rotation_drag(self, event):
        if self.interactive_scene is None:
            return
        old_x, old_y = getattr(self, "_rotation_anchor", (event.x, event.y))
        self.interactive_azimuth += (event.x - old_x) * 0.7
        self.interactive_elevation = max(-85.0, min(85.0, self.interactive_elevation - (event.y - old_y) * 0.55))
        self._rotation_anchor = (event.x, event.y)
        if self._interactive_redraw_job is None:
            self._interactive_redraw_job = self.after(16, self._draw_scheduled_interactive_preview)

    def _draw_scheduled_interactive_preview(self):
        self._interactive_redraw_job = None
        self._draw_interactive_preview()

    def _visual_scale_changed(self, _value=None):
        self.x_visual_scale_text.set(f"{self.x_visual_scale_var.get():g}×")
        self.y_visual_scale_text.set(f"{self.y_visual_scale_var.get():g}×")
        self.z_visual_scale_text.set(f"{self.z_visual_scale_var.get():g}×")
        self._draw_interactive_preview()
        self._draw_inspection_cut()

    def _zoom_interactive_preview(self, event):
        if self.interactive_scene is None:
            return "break"
        direction = 1 if getattr(event, "num", None) == 4 or getattr(event, "delta", 0) > 0 else -1
        factor = 1.12 if direction > 0 else 1 / 1.12
        self.interactive_zoom = max(0.45, min(5.0, self.interactive_zoom * factor))
        self._draw_interactive_preview()
        return "break"

    @staticmethod
    def _clip_face_to_bounds(face, bounds):
        """Clip a 3D face polygon to an axis-aligned DOMAIN box."""
        polygon = [tuple(point) for point in face]
        tolerance = 1e-12
        for axis, limit, keep_greater in (
            (0, bounds[0], True), (0, bounds[1], False),
            (1, bounds[2], True), (1, bounds[3], False),
            (2, bounds[4], True), (2, bounds[5], False),
        ):
            if not polygon:
                break
            clipped = []
            previous = polygon[-1]
            previous_inside = (
                previous[axis] >= limit - tolerance if keep_greater
                else previous[axis] <= limit + tolerance
            )
            for current in polygon:
                current_inside = (
                    current[axis] >= limit - tolerance if keep_greater
                    else current[axis] <= limit + tolerance
                )
                if current_inside != previous_inside:
                    delta = current[axis] - previous[axis]
                    if abs(delta) > 1e-15:
                        fraction = (limit - previous[axis]) / delta
                        clipped.append(tuple(
                            previous[index] + fraction * (current[index] - previous[index])
                            for index in range(3)
                        ))
                if current_inside:
                    clipped.append(current)
                previous, previous_inside = current, current_inside
            polygon = clipped
        return polygon

    def _draw_interactive_preview(self, target_canvas=None, scene_override=None, zoom_override=None):
        is_global_view = target_canvas is None
        if is_global_view and self._interactive_redraw_job is not None:
            try:
                self.after_cancel(self._interactive_redraw_job)
            except tk.TclError:
                pass
            self._interactive_redraw_job = None
        canvas = target_canvas or getattr(self, "interactive_canvas", None)
        if canvas is None or not canvas.winfo_exists():
            return
        canvas.delete("all")
        scene = scene_override if scene_override is not None else self.interactive_scene
        view_zoom = self.interactive_zoom if zoom_override is None else float(zoom_override)
        width, height = max(canvas.winfo_width(), 2), max(canvas.winfo_height(), 2)
        if not scene:
            canvas.create_text(width / 2, height / 2,
                               text="This setup has no 3D geometry to display.\nChoose a 3D setup or a 2D slice of 3D geometry.",
                               fill="#4b5563", justify="center")
            if is_global_view:
                self._draw_domain_preview()
            return

        azimuth = self.interactive_azimuth * 3.141592653589793 / 180.0
        elevation = self.interactive_elevation * 3.141592653589793 / 180.0
        cos_az, sin_az = math.cos(azimuth), math.sin(azimuth)
        cos_el, sin_el = math.cos(elevation), math.sin(elevation)
        z_visual_scale = float(self.z_visual_scale_var.get())
        x_visual_scale = float(self.x_visual_scale_var.get())
        y_visual_scale = float(self.y_visual_scale_var.get())
        x_reference = 0.5 * (scene["bounds"][0] + scene["bounds"][1])
        y_reference = 0.5 * (scene["bounds"][2] + scene["bounds"][3])
        z_reference = 0.5 * (scene["bounds"][4] + scene["bounds"][5])

        def project(point):
            x, y, z = point
            x = x_reference + x_visual_scale * (x - x_reference)
            y = y_reference + y_visual_scale * (y - y_reference)
            z = z_reference + z_visual_scale * (z - z_reference)
            horizontal = cos_az * x - sin_az * y
            depth_axis = sin_az * x + cos_az * y
            vertical = -sin_el * depth_axis + cos_el * z
            depth = cos_el * depth_axis + sin_el * z
            return horizontal, vertical, depth

        x0, x1, y0, y1, z0, z1 = scene["bounds"]
        projected_bounds = [project((x, y, z)) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
        min_x = min(point[0] for point in projected_bounds)
        max_x = max(point[0] for point in projected_bounds)
        min_y = min(point[1] for point in projected_bounds)
        max_y = max(point[1] for point in projected_bounds)
        padding = 32
        scale = min((width - 2 * padding) / max(max_x - min_x, 1e-12),
                    (height - 2 * padding - 20) / max(max_y - min_y, 1e-12))
        scale *= view_zoom
        offset_x = (width - scale * (max_x - min_x)) / 2 - scale * min_x
        offset_y = (height + scale * (max_y - min_y)) / 2 + scale * min_y

        projected_points = {}

        def screen(point):
            key = tuple(point)
            cached = projected_points.get(key)
            if cached is not None:
                return cached
            horizontal, vertical, depth = project(point)
            projected = (offset_x + scale * horizontal, offset_y - scale * vertical, depth)
            projected_points[key] = projected
            return projected

        polygons = []
        domain_bounds = scene.get("domain_bounds")
        for surface in scene["surfaces"]:
            for face in surface["faces"]:
                visible_face = (
                    self._clip_face_to_bounds(face, domain_bounds)
                    if scene.get("domain_focus") and domain_bounds is not None
                    else face
                )
                if len(visible_face) < 3:
                    continue
                points = [screen(point) for point in visible_face]
                alpha = surface["alpha"]
                if domain_bounds is not None:
                    center = tuple(sum(point[axis] for point in face) / len(face) for axis in range(3))
                    if not all(domain_bounds[2 * axis] <= center[axis] <= domain_bounds[2 * axis + 1]
                               for axis in range(3)):
                        alpha *= 0.22
                polygons.append((sum(p[2] for p in points) / len(points), points,
                                 surface["color"], alpha))
        for _depth, points, color, alpha in sorted(polygons, key=lambda row: row[0]):
            stipple = "" if alpha >= 0.8 else ("gray50" if alpha >= 0.4 else "gray25")
            canvas.create_polygon(*[coord for point in points for coord in point[:2]],
                                  fill=color, outline="#485465", width=1, stipple=stipple)
        if not scene.get("domain_focus"):
            if self.show_world_box_var.get() and scene.get("world_bounds") is not None:
                self._draw_wire_box(
                    canvas, screen, scene["world_bounds"],
                    color="#8492a6", width=1, dash=(3, 3),
                )
            if (
                self.show_domain_box_var.get()
                and scene.get("domain_bounds") is not None
            ):
                self._draw_wire_box(
                    canvas, screen, scene["domain_bounds"],
                    color="#4b5563", width=2, dash=(5, 3),
                )
        if self.show_mesh_var.get():
            mesh_lines = scene.get("mesh_lines")
            if mesh_lines is None:
                x_values = scene["mesh_axes"]["x"]
                y_values = scene["mesh_axes"]["y"]
                z_values = scene["mesh_axes"]["z"]
                x_min, x_max, y_min, y_max, z_min, z_max = scene["mesh_limits"]
                mesh_lines = []
                for yy in y_values:
                    for zz in z_values:
                        mesh_lines.append(((x_min, yy, zz), (x_max, yy, zz)))
                for xx in x_values:
                    for zz in z_values:
                        mesh_lines.append(((xx, y_min, zz), (xx, y_max, zz)))
                for xx in x_values:
                    for yy in y_values:
                        mesh_lines.append(((xx, yy, z_min), (xx, yy, z_max)))
                scene["mesh_lines"] = mesh_lines
            for line in mesh_lines:
                points = [screen(point) for point in line]
                canvas.create_line(points[0][0], points[0][1], points[1][0], points[1][1],
                                   fill="#53657b", width=1)
        inspection_label = ""
        if self.inspection_plane_var.get():
            plane = scene.get("slice_plane")
            if not plane:
                plane = self._inspection_plane_corners(
                    scene, self.inspection_theta_var.get(), self.inspection_b_var.get()
                )
            if plane:
                inside = (
                    self._clip_face_to_bounds(plane, domain_bounds)
                    if domain_bounds is not None else []
                )
                for polygon, fill, outline in (
                    (plane if not scene.get("domain_focus") else (), "#9ca3af", "#4b5563"),
                    (inside, "#ef4444", "#b91c1c"),
                ):
                    if len(polygon) < 3:
                        continue
                    plane_points = [screen(point) for point in polygon]
                    canvas.create_polygon(
                        *[coord for point in plane_points for coord in point[:2]],
                        fill=fill, outline=outline, width=2, stipple="gray50",
                    )
            inspection_label = (
                f" · inspection θ={self.inspection_theta_var.get():.1f}°"
                f", b={self.inspection_b_var.get():.1f} mm"
            )
        nx, ny, nz = scene["cells"]
        plane_label = scene.get("slice_plane_label")
        view_action = f" · {plane_label}" if plane_label else ""
        title_prefix = "DOMAIN zoom · " if scene.get("domain_focus") else ""
        interaction_hint = "Drag to rotate · wheel to zoom"
        canvas.create_text(width / 2, 13,
                           text=f"{title_prefix}{interaction_hint} ({view_zoom:.1f}×) · X/Y/Z ×{x_visual_scale:g}/{y_visual_scale:g}/{z_visual_scale:g} · azimuth {self.interactive_azimuth:.0f}° · elevation {self.interactive_elevation:.0f}° · {nx} × {ny} × {nz} cells{view_action}{inspection_label}",
                           fill="#263445", anchor="center")
        if is_global_view:
            self._draw_domain_preview()

    @staticmethod
    def _draw_wire_box(canvas, screen, bounds, *, color, width, dash):
        x0, x1, y0, y1, z0, z1 = bounds
        corners = [
            (x0, y0, z0), (x1, y0, z0),
            (x1, y1, z0), (x0, y1, z0),
            (x0, y0, z1), (x1, y0, z1),
            (x1, y1, z1), (x0, y1, z1),
        ]
        edges = (
            (0, 1), (1, 2), (2, 3), (3, 0),
            (4, 5), (5, 6), (6, 7), (7, 4),
            (0, 4), (1, 5), (2, 6), (3, 7),
        )
        for start, end in edges:
            first, second = screen(corners[start]), screen(corners[end])
            canvas.create_line(
                first[0], first[1], second[0], second[1],
                fill=color, width=width, dash=dash,
            )

    def _draw_domain_preview(self):
        canvas = getattr(self, "domain_canvas", None)
        scene = self.interactive_scene
        if (
            canvas is None or not canvas.winfo_exists()
            or not self.show_domain_view_var.get()
        ):
            return
        if not scene or scene.get("domain_bounds") is None:
            canvas.delete("all")
            canvas.create_text(
                max(canvas.winfo_width(), 2) / 2,
                max(canvas.winfo_height(), 2) / 2,
                text="Generate a realization to view its simulation DOMAIN.",
                fill="#4b5563", justify="center",
            )
            return
        domain_scene = dict(scene)
        domain_scene["bounds"] = list(scene["domain_bounds"])
        domain_scene["domain_focus"] = True
        domain_scene.pop("mesh_lines", None)
        self._draw_interactive_preview(
            target_canvas=canvas, scene_override=domain_scene,
            zoom_override=self.domain_zoom_var.get(),
        )

    def _show_preview(self, result):
        if result.get("cache_key") is not None:
            self._last_preview_key = result["cache_key"]
            self._last_preview_result = result
        self.interactive_scene = result.get("interactive_scene")
        self.current_realization_dimension = str(result.get("dimension", "")).upper()
        self.interactive_azimuth, self.interactive_elevation = -48.0, 52.0
        self.interactive_zoom = 1.0
        self._configure_domain_controls(self.interactive_scene)
        self._configure_inspection_plane(self.interactive_scene)
        selected = self._selected_experiment()
        if (
            selected
            and self._last_realized_experiment_id == selected[3]
            and self._last_realized_parameters is not None
            and self.interactive_scene is not None
        ):
            self.add_domain_button.configure(state="normal")
        else:
            self.add_domain_button.configure(state="disabled")
        if (
            self.current_realization_dimension == "3D"
            and selected
            and self._last_realized_experiment_id == selected[3]
            and self._last_realized_parameters is not None
        ):
            self.make_2d_var.set(False)
            self.make_2d_check.configure(state="normal")
        elif self.interactive_scene and self.interactive_scene.get("slice_plane"):
            self.make_2d_var.set(True)
            self.make_2d_check.configure(state="disabled")
        else:
            self.make_2d_var.set(False)
            self.make_2d_check.configure(state="disabled")
        self._draw_interactive_preview()
        self._update_visualization_layout()
        dimensions = " × ".join(
            str(value) for value in result.get("nodes", ()) if value is not None
        )
        detail = f" ({dimensions} mesh nodes)" if dimensions else ""
        self._log(f"Built interactive {result.get('dimension', 'geometry')} preview{detail}.")

    def _plan_proposal(self):
        proposal_id = self.proposal_label_to_id.get(self.sim_proposal_var.get())
        if not proposal_id:
            return
        cmd = [sys.executable, "-u", str(RUNNER), "--proposal", proposal_id,
               "--proposal-root", str(PROPOSAL_ROOT), "--dimension", "all", "--plan-only"]
        self._start_command("Resolve proposal", cmd)

    def _simulate_proposal(self):
        if self.worker_active:
            messagebox.showwarning("Task in progress", "Wait for the current task to finish.")
            return
        proposal_id = self.proposal_label_to_id.get(self.sim_proposal_var.get())
        if not proposal_id:
            return
        cmd = [sys.executable, "-u", str(RUNNER), "--proposal", proposal_id,
               "--proposal-root", str(PROPOSAL_ROOT), "--dimension", "all"]
        result_id = self.result_id_var.get().strip()
        if result_id:
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", result_id):
                messagebox.showerror("Invalid result ID", "Use letters, numbers, dots, underscores, and hyphens.")
                return
            cmd.extend(("--run-id", result_id))
        steps = self.step_limit_var.get().strip()
        if steps:
            try:
                n = int(steps)
                if n < 0:
                    raise ValueError
            except ValueError:
                messagebox.showerror("Invalid step limit", "Enter a nonnegative integer or leave blank.")
                return
            cmd.extend(("--stop-after-steps", str(n)))
        if messagebox.askyesno("Simulate proposal", f"Simulate all fixed experiments in {proposal_id}? This can take a long time and writes under results/."):
            # The GUI confirmation is the authorization; the child has no
            # interactive input dialog. Do not ask for a second CLI confirmation.
            cmd.append("--yes")
            self.simulation_progress_active = True
            self.simulation_progress.configure(value=0)
            self.simulation_progress_status.configure(text="Starting proposal simulation…")
            self._start_command("Proposal simulation", cmd, self._simulation_finished)

    def _refresh_results(self):
        if not hasattr(self, "result_box"):
            return
        selected_proposal = self.analysis_proposal_label_to_id.get(
            self.analysis_proposal_var.get()
        )
        selected_path = self.analysis_result_paths.get(self.result_dir_var.get())
        runs_by_proposal = {}
        self.analysis_result_paths = {}
        self.analysis_result_proposals = {}
        self.analysis_result_manifests = {}
        for manifest_path in RESULTS_ROOT.glob("*/*/region_manifest.json"):
            try:
                proposal_id = manifest_path.parent.parent.name
                modified = manifest_path.stat().st_mtime
            except OSError:
                continue
            runs_by_proposal.setdefault(proposal_id, []).append(
                (modified, manifest_path.parent)
            )

        proposal_ids = sorted(
            runs_by_proposal,
            key=lambda proposal_id: max(
                modified for modified, _ in runs_by_proposal[proposal_id]
            ),
            reverse=True,
        )
        self.analysis_proposal_label_to_id = {}
        proposal_labels = []
        for proposal_id in proposal_ids:
            proposal = self.proposals.get(proposal_id, {})
            display_name = proposal.get("display_name", proposal_id)
            label = f"{display_name} [{proposal_id}]"
            self.analysis_proposal_label_to_id[label] = proposal_id
            proposal_labels.append(label)
            runs = sorted(
                runs_by_proposal[proposal_id], key=lambda item: item[0], reverse=True
            )
            for _, run_path in runs:
                run_label = run_path.name
                if run_label in self.analysis_result_paths:
                    run_label = f"{run_label} [{proposal_id}]"
                self.analysis_result_paths[run_label] = run_path
                self.analysis_result_proposals[run_label] = proposal_id

        self.analysis_proposal_box.configure(values=proposal_labels)
        if selected_proposal not in proposal_ids:
            selected_proposal = proposal_ids[0] if proposal_ids else None
        selected_label = next(
            (label for label, proposal_id in self.analysis_proposal_label_to_id.items()
             if proposal_id == selected_proposal),
            "",
        )
        self.analysis_proposal_var.set(selected_label)
        self._populate_analysis_run_choices(selected_proposal, selected_path)

    def _populate_analysis_run_choices(self, proposal_id, selected_path=None):
        labels = [
            label for label, result_proposal_id in self.analysis_result_proposals.items()
            if result_proposal_id == proposal_id
        ] if proposal_id else []
        self.result_box.configure(values=labels, state="readonly" if labels else "disabled")
        selected_label = next(
            (label for label in labels if self.analysis_result_paths[label] == selected_path),
            labels[0] if labels else "",
        )
        self.result_dir_var.set(selected_label)
        if selected_label:
            self._load_analysis_run()
        else:
            self.analysis_abstract_label_to_id = {}
            self.analysis_points_by_abstract = {}
            self.analysis_abstract_var.set("")
            self.analysis_abstract_box.configure(values=(), state="disabled")
            self._clear_analysis_selection("No saved result runs are available for this proposal.")

    def _analysis_proposal_selected(self, _event=None):
        proposal_id = self.analysis_proposal_label_to_id.get(self.analysis_proposal_var.get())
        self._populate_analysis_run_choices(proposal_id)

    def _analysis_result_selected(self, _event=None):
        self._load_analysis_run()

    def _load_analysis_run(self):
        label = self.result_dir_var.get()
        result_path = self.analysis_result_paths.get(label)
        manifest = self.analysis_result_manifests.get(label)
        if result_path is None:
            self._clear_analysis_selection("Choose a proposal and a saved result run.")
            return
        if manifest is None:
            try:
                manifest = json.loads(
                    (result_path / "region_manifest.json").read_text(encoding="utf-8")
                )
            except (OSError, json.JSONDecodeError, TypeError):
                self._clear_analysis_selection(
                    "Could not read this run's region manifest. Refresh the results list and try again."
                )
                return
            self.analysis_result_manifests[label] = manifest

        proposal_id = str(manifest.get("proposal_id") or result_path.parent.parent.name)
        abstract_metadata = manifest.get("abstract_experiments") or {}
        fixed_metadata = manifest.get("fixed_experiments") or {}
        parameter_metadata = manifest.get("fixed_experiment_parameters") or {}
        legacy_parameter_metadata = manifest.get("physical_coordinates_by_point") or {}
        point_order = manifest.get("point_order") or []
        point_directories = {
            point_path.parent.name: point_path.parent
            for point_path in result_path.glob("points/*/manifest.json")
        }
        ordered_ids = [point_id for point_id in point_order if point_id in point_directories]
        ordered_ids.extend(sorted(set(point_directories) - set(ordered_ids)))

        abstract_names = {}
        points_by_abstract = {}
        self.analysis_fixed_summaries = {}
        for point_id in ordered_ids:
            point_dir = point_directories[point_id]
            fixed_info = fixed_metadata.get(point_id, {})
            abstract_id = fixed_info.get("abstract_experiment_id")
            if not abstract_id:
                abstract_id = point_id.split("__p", 1)[0]
            abstract_id = str(abstract_id)
            abstract_info = abstract_metadata.get(abstract_id, {})
            if not abstract_info:
                abstract_info = self.proposals.get(proposal_id, {}).get(
                    "abstract_experiments", {}
                ).get(abstract_id, {})
            abstract_names[abstract_id] = abstract_info.get("display_name", abstract_id)

            values = (
                parameter_metadata.get(point_id)
                or legacy_parameter_metadata.get(point_id)
                or fixed_info.get("physical_variables")
                or {}
            )
            summaries = []
            summary_fields = (
                ("dimension", "dimension", ""),
                ("rate_Hz_cm2", "rate", "Hz/cm²"),
                ("voltage_per_gap_V", "voltage", "V/gap"),
                ("gap_mm", "gap", "mm"),
                ("glass_thickness_mm", "glass", "mm"),
                ("rho_ohm_cm", "resistivity", "Ω·cm"),
                ("domain_mm", "x width", "mm"),
                ("domain_y_mm", "y width", "mm"),
                ("domain_x0_mm", "DOMAIN x₀", "mm"),
                ("domain_y0_mm", "DOMAIN y₀", "mm"),
                ("domain_z0_mm", "DOMAIN z₀", "mm"),
                ("domain_delta_x_mm", "ΔX", "mm"),
                ("domain_delta_y_mm", "ΔY", "mm"),
                ("domain_delta_z_mm", "ΔZ", "mm"),
                ("deposited_charge_model", "charge closure", ""),
                ("spacer_shape", "spacers", ""),
                ("layout", "layout", ""),
            )
            for key, title, unit in summary_fields:
                if key in values:
                    try:
                        value = f"{float(values[key]):g}"
                    except (TypeError, ValueError):
                        value = str(values[key])
                    suffix = f" {unit}" if unit else ""
                    summaries.append(f"{title}: {value}{suffix}")
            self.analysis_fixed_summaries[point_id] = " · ".join(summaries)
            summary = f" ({', '.join(summaries[:2])})" if summaries else ""
            fixed_label = f"{point_id}{summary}"
            points_by_abstract.setdefault(abstract_id, []).append((fixed_label, point_dir))

        self.analysis_abstract_label_to_id = {
            f"{name} [{abstract_id}]": abstract_id
            for abstract_id, name in abstract_names.items()
        }
        abstract_labels = list(self.analysis_abstract_label_to_id)
        self.analysis_abstract_box.configure(
            values=abstract_labels, state="readonly" if abstract_labels else "disabled"
        )
        self.analysis_points_by_abstract = points_by_abstract
        if abstract_labels:
            self.analysis_abstract_var.set(abstract_labels[0])
            self._populate_analysis_fixed_experiments()
        else:
            self.analysis_abstract_var.set("")
            self.analysis_point_paths = {}
            self.analysis_point_box.configure(values=(), state="disabled")
            self.analysis_point_var.set("")
            self._clear_analysis_selection("No fixed experiments with saved point manifests were found in this run.")

    def _analysis_abstract_selected(self, _event=None):
        self._populate_analysis_fixed_experiments()

    def _populate_analysis_fixed_experiments(self):
        abstract_id = self.analysis_abstract_label_to_id.get(self.analysis_abstract_var.get())
        fixed_experiments = self.analysis_points_by_abstract.get(abstract_id, [])
        self.analysis_point_paths = dict(fixed_experiments)
        labels = list(self.analysis_point_paths)
        self.analysis_point_box.configure(values=labels, state="readonly" if labels else "disabled")
        if labels:
            self.analysis_point_var.set(labels[0])
            self._load_analysis_points()
        else:
            self.analysis_point_var.set("")
            self._clear_analysis_selection("No saved fixed experiments are available for this abstract experiment.")

    def _clear_analysis_selection(self, message):
        self.analysis_point_paths = {}
        self.analysis_point_var.set("")
        self.analysis_fixed_summary_var.set(
            "Select a fixed experiment to see its physical parameters."
        )
        self.analysis_point_box.configure(values=(), state="disabled")
        self._stop_analysis_playback()
        self.analysis_timeline = None
        self.analysis_mesh = None
        self.analysis_colorbar = None
        self.analysis_mpl_canvas = None
        self.analysis_figure = None
        self.analysis_axes = None
        self._clear_analysis_plot(message)
        self.analysis_time_scale.configure(state="disabled", from_=0, to=0)
        self.analysis_play_button.configure(state="disabled", text="Play")
        self.analysis_time_label.configure(text="No timeline loaded")
        self.analysis_status.configure(text=message)

    def _load_analysis_points(self):
        fixed_label = self.analysis_point_var.get()
        point_dir = self.analysis_point_paths.get(fixed_label)
        if point_dir is None:
            self._clear_analysis_selection("Choose a saved fixed experiment to load its recorded fields.")
            return
        point_id = point_dir.name
        summary = self.analysis_fixed_summaries.get(point_id, "")
        self.analysis_fixed_summary_var.set(
            f"Parameters: {summary}" if summary else "No physical parameter summary is recorded for this fixed experiment."
        )
        self._stop_analysis_playback()
        self.analysis_timeline = None
        self.analysis_mesh = None
        self.analysis_colorbar = None
        self.analysis_mpl_canvas = None
        self.analysis_figure = None
        self.analysis_axes = None
        self._clear_analysis_plot("Loading fixed experiment…")
        self.analysis_time_scale.configure(state="disabled", from_=0, to=0)
        self.analysis_play_button.configure(state="disabled", text="Play")
        self.analysis_time_label.configure(text="No timeline loaded")
        self.analysis_status.configure(text=f"Loading {fixed_label}…")
        self._load_analysis_timeline()

    def _load_analysis_timeline(self):
        label = self.analysis_point_var.get()
        point_dir = self.analysis_point_paths.get(label)
        if point_dir is None:
            return
        if self.worker_active:
            self.analysis_status.configure(text="Wait for the current simulation or analysis task to finish before loading result data.")
            return
        self._stop_analysis_playback()
        source = self.analysis_timeline_source_var.get()
        history_path = point_dir / "history.npz"
        snapshot_path = point_dir / "snapshots.npz"
        will_load_history = history_path.is_file() and (
            source == "Every accepted step (larger)" or not snapshot_path.is_file()
        )
        if will_load_history:
            compressed_mb = history_path.stat().st_size / (1024 * 1024)
            try:
                with zipfile.ZipFile(history_path) as archive:
                    expanded_mb = sum(item.file_size for item in archive.infolist()) / (1024 * 1024)
            except (OSError, zipfile.BadZipFile):
                expanded_mb = compressed_mb
            if (compressed_mb >= 100 or expanded_mb >= 512) and not messagebox.askyesno(
                "Load full time history?",
                f"This history is {compressed_mb:.0f} MB compressed and about {expanded_mb:.0f} MB when expanded in memory. Continue?",
            ):
                if snapshot_path.is_file():
                    self.analysis_timeline_source_var.set("Saved snapshots")
                    self.analysis_status.configure(text="Full history load canceled; saved snapshots are available.")
                else:
                    self.analysis_status.configure(text="Full history load canceled; no saved snapshots are available.")
                return
        self.analysis_timeline = None
        self.analysis_time_scale.configure(state="disabled", from_=0, to=0)
        self.analysis_play_button.configure(state="disabled")
        self._clear_analysis_plot(f"Loading {source.lower()} for {label}…")
        self.analysis_status.configure(text=f"Loading {source.lower()} for {label}…")
        task = lambda: self._read_analysis_timeline(point_dir, source)
        self._start_task("Load analysis timeline", task, self._show_analysis_timeline)

    @staticmethod
    def _read_analysis_timeline(point_dir: Path, requested_source: str):
        import numpy as np

        manifest = json.loads((point_dir / "manifest.json").read_text(encoding="utf-8"))
        point = manifest.get("point", {})
        dimension = str(point.get("dimension", "2D")).upper()
        with np.load(point_dir / "final_state.npz") as state:
            x_nodes = np.asarray(state["x_nodes_m"], dtype=float)
            z_nodes = np.asarray(state["z_nodes_m"], dtype=float)
            y_nodes = np.asarray(state["y_nodes_m"], dtype=float) if "y_nodes_m" in state.files else None

        if requested_source == "Every accepted step (larger)":
            timeline_path = point_dir / "history.npz"
            actual_source = "Every accepted step"
            if not timeline_path.is_file():
                timeline_path = point_dir / "snapshots.npz"
                actual_source = "Saved snapshots (history not recorded)"
        else:
            timeline_path = point_dir / "snapshots.npz"
            actual_source = "Saved snapshots"
            if not timeline_path.is_file():
                timeline_path = point_dir / "history.npz"
                actual_source = "Every accepted step (snapshots not recorded)"

        if timeline_path.is_file():
            with np.load(timeline_path) as archive:
                times = np.asarray(archive["time_s"], dtype=float)
                potentials = np.asarray(archive["potential_V"], dtype=float)
        else:
            times = np.asarray([float(manifest.get("execution", {}).get("end_time_s", 0.0))])
            with np.load(point_dir / "final_state.npz") as state:
                potentials = np.asarray(state["potential_V"], dtype=float).reshape(1, -1)
            actual_source = "Final state only"
        if potentials.ndim == 1:
            potentials = potentials.reshape(1, -1)
        if len(times) == 0 or len(times) != potentials.shape[0]:
            raise ValueError("The stored time and potential arrays do not contain matching frames.")
        if len(times) > 1 and np.any(np.diff(times) < 0):
            raise ValueError("Stored frame times must be in increasing order.")
        expected_nodes = len(x_nodes) * len(z_nodes)
        if dimension == "3D":
            if y_nodes is None:
                raise ValueError("The 3D result has no y coordinates for an x–z slice.")
            expected_nodes *= len(y_nodes)
        if potentials.shape[1] != expected_nodes:
            raise ValueError(
                f"Stored potential has {potentials.shape[1]} nodes, but the mesh coordinates require {expected_nodes}."
            )
        central_slice_y_m = None
        if dimension == "3D":
            iy = int(np.argmin(np.abs(y_nodes)))
            volume_history = potentials.reshape(
                len(times), len(z_nodes), len(y_nodes), len(x_nodes)
            )
            potentials = np.ascontiguousarray(volume_history[:, :, iy, :])
            central_slice_y_m = float(y_nodes[iy])
            y_nodes = None
        potential_limits = (
            float(np.nanmin(potentials)),
            float(np.nanmax(potentials)),
        )
        return {
            "times_s": times,
            "potential_V": potentials,
            "potential_limits": potential_limits,
            "x_nodes_m": x_nodes,
            "y_nodes_m": y_nodes,
            "central_slice_y_m": central_slice_y_m,
            "z_nodes_m": z_nodes,
            "dimension": dimension,
            "point_id": str(point.get("point_id", point_dir.name)),
            "label": str(point.get("label", point.get("point_id", point_dir.name))),
            "source": actual_source,
        }

    def _show_analysis_timeline(self, data):
        self.analysis_timeline = data
        self.analysis_mesh = None
        frame_count = len(data["times_s"])
        self.analysis_time_scale.configure(
            from_=float(data["times_s"][0]), to=float(data["times_s"][-1]),
            state="normal" if frame_count > 1 else "disabled",
        )
        self.analysis_time_scale.set(float(data["times_s"][0]))
        self.analysis_play_button.configure(state="normal" if frame_count > 1 else "disabled", text="Play")
        view = "central x–z slice" if data["dimension"] == "3D" else "x–z map"
        self.analysis_status.configure(
            text=f"{data['label']} · {data['dimension']} {view} · {frame_count} frame(s) · {data['source']}"
        )
        self._draw_analysis_quantity()

    def _analysis_values_for_frame(self, frame_index):
        import numpy as np

        data = self.analysis_timeline
        potential = data["potential_V"][frame_index]
        nx, nz = len(data["x_nodes_m"]), len(data["z_nodes_m"])
        if data["dimension"] == "3D":
            values = potential.reshape(nz, nx)
            slice_text = f" · y={data['central_slice_y_m'] * 1e3:.3g} mm"
        else:
            values = potential.reshape(nz, nx)
            slice_text = ""
        if self.analysis_quantity_var.get() == "In-plane field |E|":
            grad_z, grad_x = np.gradient(values, data["z_nodes_m"], data["x_nodes_m"], edge_order=1)
            values = np.hypot(grad_x, grad_z)
            quantity_label = "In-plane |E| [V/m]"
        else:
            quantity_label = "Potential [V]"
        return values, quantity_label, slice_text

    def _clear_analysis_plot(self, message):
        for child in self.analysis_plot_frame.winfo_children():
            child.destroy()
        ttk.Label(self.analysis_plot_frame, text=message, anchor="center", justify="center").grid(
            row=0, column=0, sticky="nsew"
        )
        self.analysis_mpl_canvas = None
        self.analysis_figure = None
        self.analysis_axes = None
        self.analysis_mesh = None
        self.analysis_colorbar = None

    def _draw_analysis_quantity(self):
        if self.analysis_timeline is None:
            return
        import numpy as np
        from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
        from matplotlib.figure import Figure

        index = self._analysis_index_at_time(self.analysis_time_var.get())
        values, quantity_label, slice_text = self._analysis_values_for_frame(index)
        for child in self.analysis_plot_frame.winfo_children():
            child.destroy()
        self.analysis_figure = Figure(figsize=(8, 5), dpi=90, constrained_layout=True)
        self.analysis_axes = self.analysis_figure.add_subplot(111)
        x_mm = self.analysis_timeline["x_nodes_m"] * 1e3
        z_mm = self.analysis_timeline["z_nodes_m"] * 1e3
        if quantity_label == "Potential [V]":
            low, high = self.analysis_timeline["potential_limits"]
            if high == low:
                high = low + 1.0
            cmap = "coolwarm"
        else:
            low, high = 0.0, float(np.nanmax(values))
            if high <= low:
                high = 1.0
            cmap = "viridis"
        self.analysis_mesh = self.analysis_axes.pcolormesh(
            x_mm, z_mm, values, shading="auto", cmap=cmap, vmin=low, vmax=high
        )
        self.analysis_axes.set_xlabel("x [mm]")
        self.analysis_axes.set_ylabel("z [mm]")
        self.analysis_axes.set_aspect("equal", adjustable="box")
        self.analysis_title = self.analysis_axes.set_title("")
        self.analysis_colorbar = self.analysis_figure.colorbar(self.analysis_mesh, ax=self.analysis_axes)
        self.analysis_colorbar.set_label(quantity_label)
        self.analysis_mpl_canvas = FigureCanvasTkAgg(self.analysis_figure, master=self.analysis_plot_frame)
        self.analysis_mpl_canvas.get_tk_widget().grid(row=0, column=0, sticky="nsew")
        self._render_analysis_frame(index)

    def _render_analysis_frame(self, index):
        if self.analysis_timeline is None or self.analysis_mesh is None:
            return
        import numpy as np

        values, quantity_label, slice_text = self._analysis_values_for_frame(index)
        self.analysis_mesh.set_array(values.ravel())
        if quantity_label != "Potential [V]":
            high = float(np.nanmax(values))
            self.analysis_mesh.set_clim(0.0, high if high > 0 else 1.0)
        time_s = float(self.analysis_timeline["times_s"][index])
        self.analysis_title.set_text(f"{quantity_label}{slice_text} · t = {time_s:g} s")
        self.analysis_time_label.configure(text=f"t = {time_s:g} s  ·  frame {index + 1}/{len(self.analysis_timeline['times_s'])}")
        self.analysis_mpl_canvas.draw_idle()

    def _analysis_time_changed(self, value):
        if self.analysis_timeline is not None and not self._setting_analysis_time:
            self._render_analysis_frame(self._analysis_index_at_time(float(value)))

    def _analysis_index_at_time(self, time_s):
        import numpy as np

        times = self.analysis_timeline["times_s"]
        right = int(np.searchsorted(times, time_s, side="left"))
        if right <= 0:
            return 0
        if right >= len(times):
            return len(times) - 1
        left = right - 1
        return left if time_s - times[left] <= times[right] - time_s else right

    def _toggle_analysis_playback(self):
        if self.analysis_timeline is None or len(self.analysis_timeline["times_s"]) < 2:
            return
        if self.analysis_playing:
            self._stop_analysis_playback()
            return
        self.analysis_playing = True
        self.analysis_play_button.configure(text="Pause")
        self.analysis_play_job = self.after(250, self._advance_analysis_frame)

    def _advance_analysis_frame(self):
        self.analysis_play_job = None
        if not self.analysis_playing or self.analysis_timeline is None:
            return
        count = len(self.analysis_timeline["times_s"])
        current_index = self._analysis_index_at_time(self.analysis_time_var.get())
        next_index = (current_index + 1) % count
        self._setting_analysis_time = True
        try:
            self.analysis_time_scale.set(float(self.analysis_timeline["times_s"][next_index]))
        finally:
            self._setting_analysis_time = False
        self._render_analysis_frame(next_index)
        self.analysis_play_job = self.after(250, self._advance_analysis_frame)

    def _stop_analysis_playback(self):
        self.analysis_playing = False
        if self.analysis_play_job is not None:
            try:
                self.after_cancel(self.analysis_play_job)
            except tk.TclError:
                pass
            self.analysis_play_job = None
        if hasattr(self, "analysis_play_button"):
            self.analysis_play_button.configure(text="Play")

    def _open_analysis_results(self):
        self.tabs.select(self.analysis_tab)
        proposal_id = self.proposal_label_to_id.get(self.sim_proposal_var.get())
        self._select_analysis_proposal(proposal_id)

    def _simulation_finished(self):
        self._refresh_results()
        proposal_id = self.proposal_label_to_id.get(self.sim_proposal_var.get())
        self._select_analysis_proposal(proposal_id)

    def _analysis_complete(self):
        self._refresh_results()

    def _browse_result(self):
        proposal_id = self.analysis_proposal_label_to_id.get(self.analysis_proposal_var.get())
        initial_dir = RESULTS_ROOT / proposal_id if proposal_id else RESULTS_ROOT
        if not initial_dir.is_dir():
            initial_dir = RESULTS_ROOT
        value = filedialog.askdirectory(
            initialdir=str(initial_dir), title="Select saved proposal results"
        )
        if not value:
            return
        result_path = Path(value).expanduser().resolve()
        manifest_path = result_path / "region_manifest.json"
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            messagebox.showerror(
                "Invalid result directory",
                "Choose a saved result directory containing region_manifest.json.",
            )
            return
        proposal_id = str(manifest.get("proposal_id") or result_path.parent.name)
        self._select_analysis_proposal(proposal_id)
        run_label = next(
            (label for label, path in self.analysis_result_paths.items() if path == result_path),
            f"{result_path.name} (selected folder)",
        )
        if run_label in self.analysis_result_paths and self.analysis_result_paths[run_label] != result_path:
            run_label = f"{run_label} [{proposal_id}]"
        if run_label not in self.analysis_result_paths:
            self.analysis_result_paths[run_label] = result_path
            self.analysis_result_proposals[run_label] = proposal_id
            current = list(self.result_box.cget("values"))
            self.result_box.configure(values=[*current, run_label], state="readonly")
        self.analysis_result_manifests[run_label] = manifest
        self.result_dir_var.set(run_label)
        self._load_analysis_run()

    def _select_analysis_proposal(self, proposal_id):
        if proposal_id is None:
            return
        label = next(
            (label for label, value in self.analysis_proposal_label_to_id.items()
             if value == proposal_id),
            None,
        )
        if label is None:
            label = str(proposal_id)
            self.analysis_proposal_label_to_id[label] = str(proposal_id)
            values = list(self.analysis_proposal_box.cget("values"))
            values.append(label)
            self.analysis_proposal_box.configure(values=values)
        self.analysis_proposal_var.set(label)
        self._populate_analysis_run_choices(str(proposal_id))

    def _analyze_result(self):
        path = self.analysis_result_paths.get(self.result_dir_var.get())
        if path is None or not path.is_dir():
            messagebox.showerror("Invalid result directory", "Select an existing saved result directory.")
            return
        self._start_command("Analyze results", [sys.executable, str(ANALYZER), str(path)], self._analysis_complete)

    def _start_command(self, title, command, callback=None):
        self._start_task(title, None, callback, command=command)

    def _start_task(self, title, task, callback=None, command=None):
        if self.worker_active:
            messagebox.showwarning("Task in progress", "Wait for the current task to finish.")
            return
        self.worker_active = True
        if command:
            self._log(f"\n[{title}] {' '.join(command)}")
        else:
            self._log(f"\n[{title}] started")

        def work():
            try:
                if command:
                    env = os.environ.copy()
                    env["PYTHONPATH"] = os.pathsep.join(filter(None, [str(SOURCE_ROOT), env.get("PYTHONPATH", "")]))
                    process = subprocess.Popen(command, cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
                    assert process.stdout is not None
                    for line in process.stdout:
                        self.events.put(("line", line.rstrip("\n")))
                    self.events.put(("done", (title, process.wait(), callback)))
                else:
                    result = task()
                    self.events.put(("task_done", (title, result, callback)))
            except Exception as exc:
                self.events.put(("error", (title, str(exc))))
        threading.Thread(target=work, daemon=True).start()

    def _poll_events(self):
        pending_lines = []
        latest_progress = None
        for _ in range(100):
            try:
                kind, payload = self.events.get_nowait()
            except queue.Empty:
                break
            if kind == "line":
                pending_lines.append(payload)
                if self.simulation_progress_active:
                    match = re.match(r"^\[\s*(\d{1,3})%\]\s+(.+)$", payload)
                    if match:
                        latest_progress = (max(0, min(100, int(match.group(1)))), match.group(2))
                continue

            self._log_lines(pending_lines)
            pending_lines.clear()
            if kind == "error":
                self.worker_active = False
                self._log(f"[{payload[0]}] {payload[1]}")
                if payload[0] == "Proposal simulation":
                    self.simulation_progress_active = False
                    self.simulation_progress_status.configure(text="Simulation failed. See Activity for details.")
                elif payload[0] == "Load analysis timeline":
                    self.analysis_status.configure(text="Could not load the selected result timeline. See Activity for details.")
                messagebox.showerror("Task failed", f"{payload[0]}: {payload[1]}")
            elif kind == "done":
                title, code, callback = payload
                self.worker_active = False
                self._log(f"[{title}] exit code {code}")
                if title == "Proposal simulation":
                    self.simulation_progress_active = False
                    if code == 0:
                        self.simulation_progress.configure(value=100)
                        self.simulation_progress_status.configure(text="100% · Simulation complete")
                    else:
                        self.simulation_progress_status.configure(text="Simulation stopped before completion. See Activity.")
                if code:
                    messagebox.showerror("Command failed", f"{title} exited with code {code}. See Activity.")
                elif callback:
                    callback()
            elif kind == "task_done":
                title, result, callback = payload
                self.worker_active = False
                self._log(f"[{title}] complete")
                if callback:
                    callback(result)

        self._log_lines(pending_lines)
        if latest_progress is not None and self.simulation_progress_active:
            percent, description = latest_progress
            self.simulation_progress.configure(value=percent)
            self.simulation_progress_status.configure(text=f"{percent}% · {description}")
        self.after(10 if not self.events.empty() else 100, self._poll_events)

    def _close(self):
        if self.proposal_dirty and not messagebox.askyesno("Unsaved values", "Close without saving the current form values?"):
            return
        self.destroy()


def main():
    if not PROPOSAL_ROOT.is_dir():
        raise SystemExit(f"Proposal directory not found: {PROPOSAL_ROOT}")
    sys.path.insert(0, str(SOURCE_ROOT))
    app = MRPCGui()
    app.mainloop()


if __name__ == "__main__":
    main()
