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
import subprocess
import sys
import tempfile
import threading
import tkinter as tk
import warnings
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
GUI_PREVIEWS = ROOT / "software" / "gui" / "previews"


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
}

CHOICES = {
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
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from _walk_leaves(value, f"{prefix}.{index}")
    else:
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
    return "Other Computational Settings"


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
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.scrollbar.grid(row=0, column=1, sticky="ns")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)
        self.body.bind("<Configure>", lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self.window, width=e.width))
        self.canvas.bind_all("<MouseWheel>", self._wheel)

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
        ttk.Label(self.axis_frame, text="From").grid(row=0, column=0, sticky="w")
        ttk.Label(self.axis_frame, text="To").grid(row=0, column=2, sticky="w", padx=(8, 0))
        ttk.Label(self.axis_frame, text="Points").grid(row=0, column=4, sticky="w", padx=(8, 0))
        axis = list(state.get("axis", []))
        numeric_axis = bool(axis) and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in axis)
        fixed_value = state.get("value")
        default_min = min(axis) if numeric_axis else fixed_value if isinstance(fixed_value, (int, float)) and not isinstance(fixed_value, bool) else ""
        default_max = max(axis) if numeric_axis else default_min
        self.minimum = tk.StringVar(value=str(default_min) if default_min != "" else "")
        self.maximum = tk.StringVar(value=str(default_max) if default_max != "" else "")
        self.count = tk.StringVar(value=str(len(axis) if axis else 3))
        self.choices_var = tk.StringVar(value=", ".join(str(value) for value in axis) if axis and not numeric_axis else "")
        for variable in (self.minimum, self.maximum, self.count, self.choices_var):
            variable.trace_add("write", lambda *_: self.pane.app._mark_proposal_dirty())
        ttk.Entry(self.axis_frame, textvariable=self.minimum, width=11).grid(row=0, column=1, sticky="w")
        ttk.Entry(self.axis_frame, textvariable=self.maximum, width=11).grid(row=0, column=3, sticky="w")
        ttk.Entry(self.axis_frame, textvariable=self.count, width=5).grid(row=0, column=5, sticky="w")
        ttk.Label(self.axis_frame, text="Choices (optional; comma-separated, e.g. aligned, staggered)").grid(row=1, column=0, columnspan=6, sticky="w", pady=(4, 0))
        ttk.Entry(self.axis_frame, textvariable=self.choices_var).grid(row=2, column=0, columnspan=6, sticky="ew", pady=(2, 1))
        self.axis_frame.columnconfigure(5, weight=1)
        if self.scan_var.get():
            self.axis_frame.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(5, 1))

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
        self.container = ScrollFrame(self)
        self.container.grid(row=0, column=0, sticky="nsew")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)

    def clear(self, message: str) -> None:
        for child in self.container.body.winfo_children():
            child.destroy()
        self.fields.clear()
        self.candidates.clear()
        self.setup_path = None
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
        for child in self.container.body.winfo_children():
            child.destroy()
        self.fields.clear()
        self.candidates.clear()
        self.sections.clear()
        self.section_rows.clear()
        variables = self.setup_raw.get("_variables", {})
        if not isinstance(variables, dict):
            variables = {}
        from mrpc_sim.proposal.expansion import CONFIG_PARAMETER_PATHS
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

        for alias, candidate in sorted(self.candidates.items(), key=lambda row: (row[1]["group"], row[1]["label"].lower())):
            axis_values = axes.get(alias)
            if axis_values is not None:
                selected_value = axis_values[(len(axis_values) - 1) // 2] if axis_values else None
            elif alias in fixed:
                selected_value = fixed[alias]
            else:
                selected_value = candidate.get("default")
            candidate["default"] = selected_value if alias in fixed or axis_values is not None else candidate.get("default")
            self._add_field(alias, candidate, selected_value, axis_values is not None)

        if self.domain == "physical":
            self._add_operation_schedule()
        if not self.fields and self.domain != "physical":
            ttk.Label(self.container.body, text="No scalar setup values were found.").grid(row=0, column=0, sticky="w", padx=8, pady=8)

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

    def _add_field(self, alias: str, candidate: dict, value, is_variable: bool):
        section = self._section(candidate["group"])
        field = ParameterField(section, self, alias, candidate, {"value": value, "axis": self._axis_for(alias), "mode": "variable" if is_variable else "fixed"})
        field.frame.grid(row=self.section_rows[candidate["group"]], column=0, sticky="ew")
        self.section_rows[candidate["group"]] += 1
        self.fields[alias] = field

    def _axis_for(self, alias):
        selected = self.app._selected_experiment()
        if not selected:
            return []
        return _effective_settings(selected[1], selected[4])[1].get(alias, [])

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
        data = json.loads(json.dumps(self.setup_raw))
        variables = data.setdefault("_variables", {})
        fixed, axes = experiment.setdefault("fixed", {}), experiment.setdefault("axes", {})
        for alias, field in self.fields.items():
            candidate = field.candidate
            value, variable_values = field.value_and_axis()
            path = candidate["path"]
            is_phase_coord = candidate["declared"] or alias in proposal.get("fixed", {}) or alias in proposal.get("axes", {}) or alias in CONFIG_PARAMETER_PATHS
            if variable_values is not None:
                if path.startswith("@point."):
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
        self.tk_preview = None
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
        tab.columnconfigure(0, weight=3)
        tab.columnconfigure(1, weight=2)
        tab.rowconfigure(2, weight=1)
        selector = ttk.LabelFrame(tab, text="Open proposal", padding=7)
        selector.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 7))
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

        experiment_frame = ttk.LabelFrame(tab, text="Abstract experiment", padding=7)
        experiment_frame.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 7))
        experiment_frame.columnconfigure(1, weight=1)
        ttk.Label(experiment_frame, text="Select").grid(row=0, column=0, sticky="w", padx=(0, 6))
        self.experiment_var = tk.StringVar()
        self.experiment_box = ttk.Combobox(experiment_frame, textvariable=self.experiment_var, state="readonly")
        self.experiment_box.grid(row=0, column=1, sticky="ew")
        self.experiment_box.bind("<<ComboboxSelected>>", self._experiment_selected)
        ttk.Label(experiment_frame, text="Preview realization").grid(row=0, column=2, sticky="w", padx=(10, 5))
        self.realization_mode = tk.StringVar(value="middle")
        ttk.Combobox(experiment_frame, textvariable=self.realization_mode, values=("middle", "random"), state="readonly", width=10).grid(row=0, column=3, sticky="w")
        ttk.Label(experiment_frame, text="Seed").grid(row=0, column=4, sticky="w", padx=(9, 5))
        self.seed_var = tk.StringVar(value="1")
        ttk.Entry(experiment_frame, textvariable=self.seed_var, width=8).grid(row=0, column=5, sticky="w")
        self.experiment_info = ttk.Label(experiment_frame, text="", wraplength=1150)
        self.experiment_info.grid(row=1, column=0, columnspan=6, sticky="w", pady=(5, 0))

        editor_panel = ttk.Frame(tab)
        editor_panel.grid(row=2, column=0, sticky="nsew")
        editor_panel.columnconfigure(0, weight=1)
        editor_panel.rowconfigure(0, weight=1)
        self.setup_tabs = ttk.Notebook(editor_panel)
        self.setup_tabs.grid(row=0, column=0, sticky="nsew")
        self.physical_pane = ParameterPane(self.setup_tabs, "physical", self)
        self.computational_pane = ParameterPane(self.setup_tabs, "computational", self)
        self.setup_tabs.add(self.physical_pane, text="PHYSICAL SETUP")
        self.setup_tabs.add(self.computational_pane, text="COMPUTATIONAL SETUP")

        preview = ttk.LabelFrame(tab, text="Selected realization: geometry and mesh", padding=7)
        preview.grid(row=2, column=1, sticky="nsew", padx=(8, 0))
        preview.columnconfigure(0, weight=1)
        preview.rowconfigure(1, weight=1)
        toolbar = ttk.Frame(preview)
        toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 5))
        ttk.Button(toolbar, text="Save proposal setup", command=self._save_proposal).pack(side="left")
        ttk.Button(toolbar, text="Preview in GUI", command=self._preview).pack(side="left", padx=6)
        self.visualization_tabs = ttk.Notebook(preview)
        self.visualization_tabs.grid(row=1, column=0, sticky="nsew")
        self.png_view = ttk.Frame(self.visualization_tabs)
        self.interactive_view = ttk.Frame(self.visualization_tabs)
        self.visualization_tabs.add(self.png_view, text="PNG preview")
        self.visualization_tabs.add(self.interactive_view, text="Interactive 3D")
        self.slice_view = ttk.Frame(self.visualization_tabs)
        self.slice_view.rowconfigure(0, weight=1)
        self.slice_view.columnconfigure(0, weight=1)
        self.slice_cut_image = ttk.Label(self.slice_view, text="A 2D slice view is available when the selected setup is a slice of 3D geometry.", anchor="center", justify="center")
        self.slice_cut_image.grid(row=0, column=0, sticky="nsew")
        self.slice_tab_added = False
        self.slice_photo = None
        self.png_view.rowconfigure(0, weight=1)
        self.png_view.columnconfigure(0, weight=1)
        self.preview_image = ttk.Label(self.png_view, text="Choose an abstract experiment and preview its middle or a random realization.", anchor="center", justify="center", wraplength=580)
        self.preview_image.grid(row=0, column=0, sticky="nsew")
        self.interactive_view.rowconfigure(0, weight=0)
        self.interactive_view.columnconfigure(0, weight=1)
        self.show_mesh_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(self.interactive_view, text="Show mesh overlay", variable=self.show_mesh_var,
                        command=self._draw_interactive_preview).grid(row=0, column=0, sticky="w", padx=7, pady=4)
        self.interactive_view.rowconfigure(1, weight=1)
        self.interactive_canvas = tk.Canvas(self.interactive_view, background="white", highlightthickness=0)
        self.interactive_canvas.grid(row=1, column=0, sticky="nsew")
        self.interactive_canvas.bind("<Configure>", lambda _event: self._draw_interactive_preview())
        self.interactive_canvas.bind("<ButtonPress-1>", self._rotation_start)
        self.interactive_canvas.bind("<B1-Motion>", self._rotation_drag)
        self.interactive_canvas.bind("<MouseWheel>", self._zoom_interactive_preview)
        self.interactive_canvas.bind("<Button-4>", self._zoom_interactive_preview)
        self.interactive_canvas.bind("<Button-5>", self._zoom_interactive_preview)
        self.interactive_scene = None
        self.interactive_azimuth = -48.0
        self.interactive_elevation = 52.0
        self.interactive_zoom = 1.0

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
        self.simulation_progress = ttk.Progressbar(tab, orient="horizontal", mode="determinate", maximum=100)
        self.simulation_progress.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(12, 2))
        self.simulation_progress_status = ttk.Label(tab, text="Simulation progress appears here.")
        self.simulation_progress_status.grid(row=5, column=0, columnspan=2, sticky="w", pady=(0, 6))
        ttk.Label(tab, text=("Progress is estimated from simulated time across the proposal's fixed experiments. "
                             "Geometry previews in PROPOSAL / SETUP do not run the solver."),
                  wraplength=900, justify="left").grid(row=6, column=1, sticky="w", pady=10)

    def _build_analysis_tab(self):
        tab = self.analysis_tab
        tab.columnconfigure(1, weight=1)
        ttk.Label(tab, text="Saved result directory").grid(row=0, column=0, sticky="w", padx=(0, 8), pady=5)
        self.result_dir_var = tk.StringVar()
        self.result_box = ttk.Combobox(tab, textvariable=self.result_dir_var, state="normal")
        self.result_box.grid(row=0, column=1, sticky="ew", pady=5)
        ttk.Button(tab, text="Browse…", command=self._browse_result).grid(row=0, column=2, padx=(6, 0))
        ttk.Button(tab, text="Refresh results", command=self._refresh_results).grid(row=1, column=1, sticky="w", pady=5)
        ttk.Button(tab, text="Analyze saved result", command=self._analyze_result).grid(row=2, column=1, sticky="w", pady=12)
        ttk.Label(tab, text="Analysis reads persisted fixed-experiment results and does not advance the solver.", wraplength=900).grid(row=3, column=1, sticky="w", pady=8)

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
        self.console.configure(state="normal")
        self.console.insert("end", str(text).rstrip() + "\n")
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
        if labels:
            self.experiment_box.current(0)
            self._load_selected_experiment()
        else:
            self.physical_pane.clear("This proposal has no abstract experiments.")
            self.computational_pane.clear("This proposal has no abstract experiments.")

    def _selected_experiment(self):
        selected = self._selected_proposal()
        exp_id = self.experiment_label_to_id.get(self.experiment_var.get())
        if not selected or not exp_id:
            return None
        key, proposal, path = selected
        return key, proposal, path, exp_id, proposal.get("abstract_experiments", {}).get(exp_id, {})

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
        fixed, axes, _ = _effective_settings(proposal, experiment)
        count = 1
        for values in axes.values():
            count *= max(1, len(values))
        self.experiment_info.configure(text=(f"{exp_id} · {experiment.get('computational_dimension', 'dimension unspecified')} · "
                                              f"{count} fixed experiment(s) from the current independent axes"))
        self.physical_pane.load_setup(proposal, proposal_path.parent, experiment)
        self.computational_pane.load_setup(proposal, proposal_path.parent, experiment)
        self.proposal_dirty = False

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
                if not (field.candidate["declared"] or field.scan_var.get() or alias in fixed or alias in axes):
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
        choose = lambda values: values[(len(values) - 1) // 2] if mode == "middle" else rng.choice(values)
        for alias, values in axes.items():
            if not values:
                raise ValueError(f"Parameter {alias} has an empty variable axis.")
            selected[alias] = choose(values)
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

    def _preview(self):
        selected = self._selected_experiment()
        if not selected:
            messagebox.showwarning("No abstract experiment", "Select an abstract experiment first.")
            return
        try:
            seed = int(self.seed_var.get())
            parameters = self._realization_values(selected[1], selected[4], self.realization_mode.get(), seed)
            physical_values = self.physical_pane.current_values()
            computational_values = self.computational_pane.current_values()
        except Exception as exc:
            messagebox.showerror("Cannot resolve realization", str(exc))
            return
        key, proposal, proposal_path, exp_id, experiment = selected
        try:
            physical_path = (proposal_path.parent / experiment["physical_setup"]).resolve()
            computational_path = (proposal_path.parent / experiment["computational_setup"]).resolve()
        except (KeyError, TypeError) as exc:
            messagebox.showerror("Incomplete abstract experiment", str(exc))
            return
        info = {"proposal_id": key, "experiment_id": exp_id, "experiment": experiment,
                "physical_path": physical_path, "computational_path": computational_path,
                "parameters": parameters, "variables": {**physical_values, **computational_values}}
        self.preview_image.configure(text="Building this realization's geometry and mesh…", image="")
        self.interactive_scene = None
        self._draw_interactive_preview()
        self.tk_preview = None
        self._start_task("Geometry preview", lambda: self._render_preview(info), self._show_preview)

    @staticmethod
    def _render_preview(info):
        sys.path.insert(0, str(SOURCE_ROOT))
        from mrpc_sim.shared.config import load_config_pair
        from mrpc_sim.shared.phase_space import WorldRPCSpec
        from mrpc_sim.proposal.expansion import config_for_point
        from mrpc_analysis.shared import geometry_mesh as gm
        from mrpc_sim.shared.config import load_setup_variables

        physical_path = info["physical_path"]
        computational_path = info["computational_path"]
        cfg = load_config_pair(physical_path, computational_path)
        variable_paths = {**load_setup_variables(physical_path), **load_setup_variables(computational_path), **info["variables"]}
        cfg = config_for_point(cfg, info["parameters"], variable_paths=variable_paths)
        dimension = str(info["experiment"].get("computational_dimension", "2D")).upper()
        spec = WorldRPCSpec(
            cfg=cfg,
            point_id=f"{info['experiment_id']}_preview",
            label=f"{info['proposal_id']} / {info['experiment_id']}",
            rho_ohm_cm=float(info["parameters"].get("rho_ohm_cm", cfg.get("electrical", {}).get("plate_resistivity_ohm_cm", [1e12])[-1])),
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
        GUI_PREVIEWS.mkdir(parents=True, exist_ok=True)
        digest = re.sub(r"[^A-Za-z0-9]+", "_", json.dumps(info["parameters"], sort_keys=True, default=str))[:54]
        output = GUI_PREVIEWS / f"{info['proposal_id']}_{info['experiment_id']}_{digest}.png"
        slice_output = None
        if is_3d_slice:
            slice_output = output.with_name(f"{output.stem}_2d_cut.png")
            MRPCGui._plot_slice_cut_png(gm, spec, setup, axes, slice_output, slice_section)
            spec_3d = replace(spec, dimension="3D")
            setup_3d, cfg_3d = gm._setup(spec_3d)
            axes_3d = gm._mesh(spec_3d, setup_3d, cfg_3d)
            interactive_scene = MRPCGui._interactive_scene(gm, spec_3d, setup_3d, axes_3d)
            plane_points = MRPCGui._slice_plane_points(spec_3d, setup_3d, slice_section)
            interactive_scene["slice_plane"] = [[float(v) for v in point] for point in plane_points]
            plane = str(slice_section.get("plane", "xz")).lower()
            coordinate = float(slice_section.get("coordinate_mm", 0.0))
            interactive_scene["slice_plane_label"] = f"{plane} plane at {coordinate:g} mm"
            output = slice_output
        elif dimension == "2D":
            gm._plot_2d(spec, setup, axes, output)
            interactive_scene = None
        elif dimension == "3D":
            MRPCGui._plot_3d_png(gm, spec, setup, axes, output)
            interactive_scene = MRPCGui._interactive_scene(gm, spec, setup, axes)
        else:
            raise ValueError(f"Unsupported computational dimension: {dimension}")
        return {"path": output, "parameters": info["parameters"], "dimension": dimension,
                "nodes": tuple(len(axis) if axis is not None else None for axis in axes),
                "interactive_scene": interactive_scene, "is_3d_slice": is_3d_slice,
                "slice_path": slice_output}

    @staticmethod
    def _slice_plane_points(spec, setup, section):
        world_bounds = setup.world.bounds
        y_min = float(spec.cfg["world3d"]["y_min_mm"]) * 1e-3
        y_max = float(spec.cfg["world3d"]["y_max_mm"]) * 1e-3
        coordinate = float(section.get("coordinate_mm", 0.0)) * 1e-3
        plane = str(section.get("plane", "xz")).lower().replace("-", "")
        if plane == "xz":
            return [
                (world_bounds.x_min_m, coordinate, world_bounds.z_min_m),
                (world_bounds.x_max_m, coordinate, world_bounds.z_min_m),
                (world_bounds.x_max_m, coordinate, world_bounds.z_max_m),
                (world_bounds.x_min_m, coordinate, world_bounds.z_max_m),
            ]
        if plane == "yz":
            return [
                (coordinate, y_min, world_bounds.z_min_m),
                (coordinate, y_max, world_bounds.z_min_m),
                (coordinate, y_max, world_bounds.z_max_m),
                (coordinate, y_min, world_bounds.z_max_m),
            ]
        raise ValueError(f"Unsupported 2D slice plane: {plane}")

    @staticmethod
    def _plot_slice_cut_png(gm, spec, setup, axes, output, section):
        x, _, z = axes
        plane = str(section.get("plane", "xz")).lower()
        coordinate = float(section.get("coordinate_mm", 0.0))
        xlabel = "y" if plane == "yz" else "x"
        fig, ax = gm.plt.subplots(figsize=(8, 7), constrained_layout=True)
        gm._draw_xz(ax, setup.world, setup.materials, x, z,
                    title=f"2D cut: {plane}={coordinate:g} mm", xlabel=xlabel)
        # Keep the true equal x/z scale, but pin the shallow detector profile
        # near the title instead of vertically centering it in the axes box.
        ax.set_anchor("N")
        fig.suptitle(f"{spec.label} — geometry and materials in the 2D cut", fontsize=12)
        fig.savefig(output, dpi=170, bbox_inches="tight")
        gm.plt.close(fig)

    @staticmethod
    def _plot_3d_png(gm, spec, setup, axes, output, slice_section=None):
        original_renderer = gm._render_projected_solids
        spacer_material = gm.RUNTIME_SPACER_ID
        material_ids = {setup.world.fill_material_id, *(r.material_id for r in setup.world.regions)}
        if spec.cfg.get("geometry3d", {}).get("spacer_geometry") == "disk":
            material_ids.add(spacer_material)
        electrode_cfg = spec.cfg.get("geometry3d", {}).get("electrode_model")
        if electrode_cfg:
            material_ids.add("copper electrode" if electrode_cfg["base_material"] == "copper" else "resistive-paint electrode")
            if electrode_cfg.get("silver_pattern", "none") != "none":
                material_ids.add("silver electrode")
        spacer_color = gm._material_colors(sorted(material_ids)).get(spacer_material)
        plane = MRPCGui._slice_plane_points(spec, setup, slice_section) if slice_section else None

        def render_layered(ax, solids, azimuth, elevation, bounds, title):
            spacer_solids, other_solids = [], []
            for solid in solids:
                if spacer_color is not None and tuple(solid[1]) == tuple(spacer_color):
                    spacer_solids.append(solid)
                else:
                    other_solids.append(solid)
            if spacer_solids and other_solids:
                original_renderer(ax, spacer_solids, azimuth, elevation, bounds, title)
                original_renderer(ax, other_solids, azimuth, elevation, bounds, title)
            else:
                original_renderer(ax, solids, azimuth, elevation, bounds, title)
            world_solids = [solid for solid in other_solids if len(solid) == 2]
            if plane and world_solids:
                original_renderer(ax, [([plane], (1.0, 0.55, 0.0, 1.0), 0.38)],
                                  azimuth, elevation, bounds, title)

        gm._render_projected_solids = render_layered
        try:
            gm._plot_3d(spec, setup, axes, output)
        finally:
            gm._render_projected_solids = original_renderer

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
                surfaces.append((faces, colors[region.material_id], 0.55))
        if disk_mode:
            gap_bounds = setup.detector.metadata["gap_bounds_z_m"]
            x_origin = float(cfg.get("world", {}).get("detector_origin_x_mm", 0.0)) * 1e-3
            disk_faces = gm._disk_faces(cfg, gap_bounds, y_bounds, x_origin)
            if disk_faces:
                surfaces.append((disk_faces, colors[gm.RUNTIME_SPACER_ID], 0.92))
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
            surfaces.append((faces, color, opacity))

        x_axis, y_axis, z_axis = axes
        selections = {
            "x": gm._mesh_index_selection(x_axis, gm._mesh_features(setup, spec, "x")),
            "y": gm._mesh_index_selection(y_axis, gm._mesh_features(setup, spec, "y")),
            "z": gm._mesh_index_selection(z_axis, gm._mesh_features(setup, spec, "z")),
        }
        mesh_lines = []
        for yy in selections["y"]:
            for zz in selections["z"]:
                mesh_lines.append(((x_axis[0], yy, zz), (x_axis[-1], yy, zz)))
        for xx in selections["x"]:
            for zz in selections["z"]:
                mesh_lines.append(((xx, y_axis[0], zz), (xx, y_axis[-1], zz)))
        for xx in selections["x"]:
            for yy in selections["y"]:
                mesh_lines.append(((xx, yy, z_axis[0]), (xx, yy, z_axis[-1])))
        bounds = world.bounds
        return {
            "surfaces": [
                {"faces": [[[float(v) for v in point] for point in face] for face in faces],
                 "color": color if isinstance(color, str) else "#%02x%02x%02x" % tuple(round(255 * c) for c in color[:3]),
                 "alpha": float(alpha)}
                for faces, color, alpha in surfaces
            ],
            "mesh_lines": [[[float(v) for v in point] for point in line] for line in mesh_lines],
            "bounds": [bounds.x_min_m, bounds.x_max_m, y_axis[0], y_axis[-1], bounds.z_min_m, bounds.z_max_m],
            "cells": [len(x_axis) - 1, len(y_axis) - 1, len(z_axis) - 1],
        }

    def _rotation_start(self, event):
        self._rotation_anchor = (event.x, event.y)

    def _rotation_drag(self, event):
        if self.interactive_scene is None:
            return
        old_x, old_y = getattr(self, "_rotation_anchor", (event.x, event.y))
        self.interactive_azimuth += (event.x - old_x) * 0.7
        self.interactive_elevation = max(-85.0, min(85.0, self.interactive_elevation - (event.y - old_y) * 0.55))
        self._rotation_anchor = (event.x, event.y)
        self._draw_interactive_preview()

    def _zoom_interactive_preview(self, event):
        if self.interactive_scene is None:
            return "break"
        direction = 1 if getattr(event, "num", None) == 4 or getattr(event, "delta", 0) > 0 else -1
        factor = 1.12 if direction > 0 else 1 / 1.12
        self.interactive_zoom = max(0.45, min(5.0, self.interactive_zoom * factor))
        self._draw_interactive_preview()
        return "break"

    def _draw_interactive_preview(self):
        canvas = getattr(self, "interactive_canvas", None)
        if canvas is None or not canvas.winfo_exists():
            return
        canvas.delete("all")
        scene = self.interactive_scene
        width, height = max(canvas.winfo_width(), 2), max(canvas.winfo_height(), 2)
        if not scene:
            canvas.create_text(width / 2, height / 2,
                               text="Interactive rotation is available for 3D previews.\nBuild a 3D realization to view it here.",
                               fill="#4b5563", justify="center")
            return

        azimuth = self.interactive_azimuth * 3.141592653589793 / 180.0
        elevation = self.interactive_elevation * 3.141592653589793 / 180.0
        cos_az, sin_az = math.cos(azimuth), math.sin(azimuth)
        cos_el, sin_el = math.cos(elevation), math.sin(elevation)

        def project(point):
            x, y, z = point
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
        scale *= self.interactive_zoom
        offset_x = (width - scale * (max_x - min_x)) / 2 - scale * min_x
        offset_y = (height + scale * (max_y - min_y)) / 2 + scale * min_y

        def screen(point):
            horizontal, vertical, depth = project(point)
            return offset_x + scale * horizontal, offset_y - scale * vertical, depth

        polygons = []
        for surface in scene["surfaces"]:
            for face in surface["faces"]:
                points = [screen(point) for point in face]
                polygons.append((sum(p[2] for p in points) / len(points), points,
                                 surface["color"], surface["alpha"]))
        for _depth, points, color, alpha in sorted(polygons, key=lambda row: row[0]):
            stipple = "" if alpha >= 0.8 else ("gray50" if alpha >= 0.4 else "gray25")
            canvas.create_polygon(*[coord for point in points for coord in point[:2]],
                                  fill=color, outline="#485465", width=1, stipple=stipple)
        if self.show_mesh_var.get():
            for line in scene["mesh_lines"]:
                points = [screen(point) for point in line]
                canvas.create_line(points[0][0], points[0][1], points[1][0], points[1][1],
                                   fill="#53657b", width=1)
        if scene.get("slice_plane"):
            plane_points = [screen(point) for point in scene["slice_plane"]]
            canvas.create_polygon(*[coord for point in plane_points for coord in point[:2]],
                                  fill="#f59e0b", outline="#c2410c", width=2,
                                  stipple="gray25")
        nx, ny, nz = scene["cells"]
        plane_label = scene.get("slice_plane_label")
        view_action = f" · {plane_label}" if plane_label else ""
        canvas.create_text(width / 2, 13,
                           text=f"Drag to rotate · wheel to zoom ({self.interactive_zoom:.1f}×) · azimuth {self.interactive_azimuth:.0f}° · elevation {self.interactive_elevation:.0f}° · {nx} × {ny} × {nz} cells{view_action}",
                           fill="#263445", anchor="center")

    def _load_preview_png(self, path, description):
        try:
            image = tk.PhotoImage(file=str(path))
            factor = max(1, (image.width() + 879) // 880, (image.height() + 579) // 580)
            if factor > 1:
                image = image.subsample(factor, factor)
            self.tk_preview = image
            self.preview_image.configure(image=image, text="")
        except tk.TclError as exc:
            self.preview_image.configure(image="", text=f"{description} saved to {path}; Tk could not display it: {exc}")

    def _show_preview(self, result):
        is_slice = bool(result.get("is_3d_slice"))
        is_3d = str(result.get("dimension", "")).upper() == "3D"
        path = result["path"]
        if is_slice:
            if str(self.png_view) in self.visualization_tabs.tabs():
                self.visualization_tabs.forget(self.png_view)
            self.visualization_tabs.insert(0, self.interactive_view, text="Interactive 3D + slice")
            if self.slice_tab_added:
                self.visualization_tabs.insert(1, self.slice_view, text="2D cut PNG")
            else:
                self.visualization_tabs.add(self.slice_view, text="2D cut PNG")
                self.slice_tab_added = True
            try:
                cut_image = tk.PhotoImage(file=str(result["slice_path"]))
                factor = max(1, (cut_image.width() + 879) // 880, (cut_image.height() + 579) // 580)
                if factor > 1:
                    cut_image = cut_image.subsample(factor, factor)
                self.slice_photo = cut_image
                self.slice_cut_image.configure(image=cut_image, text="")
            except tk.TclError as exc:
                self.slice_cut_image.configure(image="", text=f"2D cut saved to {result['slice_path']}; Tk could not display it: {exc}")
            self.visualization_tabs.select(self.interactive_view)
        elif is_3d:
            if self.slice_tab_added:
                self.visualization_tabs.forget(self.slice_view)
                self.slice_tab_added = False
            self.visualization_tabs.insert(0, self.interactive_view, text="Interactive 3D")
            if str(self.png_view) in self.visualization_tabs.tabs():
                self.visualization_tabs.insert(1, self.png_view, text="PNG views")
            else:
                self.visualization_tabs.add(self.png_view, text="PNG views")
            self.visualization_tabs.select(self.interactive_view)
            self._load_preview_png(path, "PNG views")
        else:
            if self.slice_tab_added:
                self.visualization_tabs.forget(self.slice_view)
                self.slice_tab_added = False
            if str(self.png_view) not in self.visualization_tabs.tabs():
                self.visualization_tabs.insert(0, self.png_view, text="PNG preview")
            else:
                self.visualization_tabs.tab(self.png_view, text="PNG preview")
            self.visualization_tabs.insert(1, self.interactive_view, text="Interactive 3D")
            self.visualization_tabs.select(self.png_view)
            self._load_preview_png(path, "Preview")
        self.interactive_scene = result.get("interactive_scene")
        self.interactive_azimuth, self.interactive_elevation = -48.0, 52.0
        self.interactive_zoom = 1.0
        self._draw_interactive_preview()
        self._log(f"Built preview: {Path(path).relative_to(ROOT)}")

    def _plan_proposal(self):
        proposal_id = self.proposal_label_to_id.get(self.sim_proposal_var.get())
        if not proposal_id:
            return
        cmd = [sys.executable, "-u", str(RUNNER), "--proposal", proposal_id, "--proposal-root", str(PROPOSAL_ROOT), "--plan-only"]
        self._start_command("Resolve proposal", cmd)

    def _simulate_proposal(self):
        if self.worker_active:
            messagebox.showwarning("Task in progress", "Wait for the current task to finish.")
            return
        proposal_id = self.proposal_label_to_id.get(self.sim_proposal_var.get())
        if not proposal_id:
            return
        cmd = [sys.executable, "-u", str(RUNNER), "--proposal", proposal_id, "--proposal-root", str(PROPOSAL_ROOT)]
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
            self.simulation_progress_active = True
            self.simulation_progress.configure(value=0)
            self.simulation_progress_status.configure(text="Starting proposal simulation…")
            self._start_command("Proposal simulation", cmd, self._refresh_results)

    def _refresh_results(self):
        if not hasattr(self, "result_box"):
            return
        manifests = sorted(RESULTS_ROOT.glob("*/*/region_manifest.json"), key=lambda p: p.stat().st_mtime, reverse=True)
        values = list(dict.fromkeys(str(p.parent) for p in manifests))
        self.result_box.configure(values=values)
        if values and not self.result_dir_var.get():
            self.result_dir_var.set(values[0])

    def _browse_result(self):
        value = filedialog.askdirectory(initialdir=str(RESULTS_ROOT), title="Select saved proposal results")
        if value:
            self.result_dir_var.set(value)

    def _analyze_result(self):
        path = Path(self.result_dir_var.get().strip()).expanduser()
        if not path.is_absolute():
            path = (ROOT / path).resolve()
        if not path.is_dir():
            messagebox.showerror("Invalid result directory", "Select an existing saved result directory.")
            return
        self._start_command("Analyze results", [sys.executable, str(ANALYZER), str(path)], self._refresh_results)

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
        try:
            while True:
                kind, payload = self.events.get_nowait()
                if kind == "line":
                    self._log(payload)
                    if self.simulation_progress_active:
                        match = re.match(r"^\[\s*(\d{1,3})%\]\s+(.+)$", payload)
                        if match:
                            percent = max(0, min(100, int(match.group(1))))
                            self.simulation_progress.configure(value=percent)
                            self.simulation_progress_status.configure(text=f"{percent}% · {match.group(2)}")
                elif kind == "error":
                    self.worker_active = False
                    self._log(f"[{payload[0]}] {payload[1]}")
                    if payload[0] == "Proposal simulation":
                        self.simulation_progress_active = False
                        self.simulation_progress_status.configure(text="Simulation failed. See Activity for details.")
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
        except queue.Empty:
            pass
        self.after(100, self._poll_events)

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
