from __future__ import annotations

"""Persist and plot the charge-closure response used by each fixed experiment.

The point product is prepared while the common analysis already has the
reconstructed spatial model available. This avoids rebuilding potentially large
meshes solely for a diagnostic plot.
"""

import csv
import json
from pathlib import Path
from typing import Mapping

import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import numpy as np

from mrpc_sim.stage1_run.step_1_deposition.charge_closures import (
    configured_charge_closure_id,
    evaluate_charge_closure,
    load_charge_closure_registry,
)
from mrpc_sim.stage1_run.step_1_deposition.closure_inputs import (
    load_numeric_charge_closure_input,
)


def _jsonable(value):
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, (list, tuple)):
        return [_jsonable(item) for item in value]
    if isinstance(value, Mapping):
        return {str(key): _jsonable(item) for key, item in value.items()}
    return value


def _table_for_spec(spec, table_file: str | None = None):
    selected_file = table_file or (spec.table_file if spec is not None else "")
    if not selected_file:
        return None
    return load_numeric_charge_closure_input(
        selected_file,
        ("gap_mm", "pressure_mbar", "field_kV_cm", "q_pC_per_gap"),
    )


def _bracketing_values(value: float, axis: np.ndarray) -> tuple[float, ...]:
    axis = np.unique(np.asarray(axis, dtype=float))
    if len(axis) == 1 or value <= axis[0]:
        return (float(axis[0]),)
    if value >= axis[-1]:
        return (float(axis[-1]),)
    upper = int(np.searchsorted(axis, value, side="left"))
    if axis[upper] == value:
        return (float(axis[upper]),)
    return float(axis[upper - 1]), float(axis[upper])


def _flat_finite_fields(model, potential_V) -> np.ndarray:
    from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitEQSSolver, SplitVoltageState
    raw = np.asarray(
        SplitEQSSolver(model).fields(potential_V) if isinstance(potential_V, SplitVoltageState)
        else model.gap_effective_fields(potential_V), dtype=float,
    )
    geometry = getattr(model, "deposition_geometry", None)
    blocked = getattr(geometry, "blocked_columns", None)
    if blocked is not None:
        blocked = np.asarray(blocked, dtype=bool)
        if blocked.size != raw.size:
            raise ValueError("deposition mask is incompatible with the gap field array")
        raw = raw[~blocked.reshape(raw.shape)]
    values = np.abs(raw.reshape(-1))
    return values[np.isfinite(values)]


def build_point_charge_closure_product(
    *,
    model,
    cfg: dict,
    final_potential_V: np.ndarray,
    history_potential_V: np.ndarray | None,
    history_times_s: np.ndarray | None,
    snapshots_potential_V: np.ndarray | None = None,
    snapshot_times_s: np.ndarray | None = None,
    final_split_state=None,
) -> tuple[dict, dict[str, np.ndarray]]:
    """Build a compact, exact-runtime q(E) curve and accepted-state coverage.

    The q values are evaluated by the same closure API as the solver. Field
    coverage is measured over the final state and every accepted history state
    when that history was requested; Newton trial iterates are not persisted by
    the simulator and therefore are explicitly outside this diagnostic.
    """

    closure_id = configured_charge_closure_id(cfg)
    spec = load_charge_closure_registry().get(closure_id)
    rate_loading = cfg.get("rate_loading", {})
    table_parameters = rate_loading.get(
        spec.implementation_model if spec is not None else closure_id, {}
    )
    configured_table = table_parameters.get("table_file")
    table_file = configured_table or (spec.table_file if spec is not None else "")
    table = _table_for_spec(spec, table_file)
    gap_mm = float(cfg["geometry"]["gap_mm"])
    voltage_per_gap_V = float(cfg["electrical"]["voltage_per_gap_V"])
    if gap_mm <= 0.0 or voltage_per_gap_V <= 0.0:
        raise ValueError("charge-closure report requires positive gap and voltage")
    nominal_field_V_m = voltage_per_gap_V / (gap_mm * 1.0e-3)
    environment = cfg.get("environment", {})
    pressure_mbar = environment.get("internal_pressure_mbar")
    if pressure_mbar is None:
        pressure_mbar = table_parameters.get(
            "pressure_mbar",
            (spec.reference_environment or {}).get("pressure_mbar", 1013.0)
            if spec is not None
            else 1013.0,
        )
    pressure_mbar = float(pressure_mbar)

    if final_split_state is not None:
        # Rounded temporal views cannot certify which closure fields were
        # actually visited. Restrict exact-runtime coverage to the final pair.
        states = np.asarray(final_potential_V, dtype=float)[None, :]
        times = np.asarray([np.nan], dtype=float)
        source = "final_state_only"
    elif history_potential_V is not None and len(history_potential_V):
        states = np.asarray(history_potential_V, dtype=float)
        times = (
            np.asarray(history_times_s, dtype=float)
            if history_times_s is not None
            else np.arange(len(states), dtype=float)
        )
        source = "accepted_potential_history"
    elif snapshots_potential_V is not None and len(snapshots_potential_V):
        states = np.asarray(snapshots_potential_V, dtype=float)
        times = (
            np.asarray(snapshot_times_s, dtype=float)
            if snapshot_times_s is not None
            else np.arange(len(states), dtype=float)
        )
        source = "requested_snapshots"
    else:
        states = np.asarray(final_potential_V, dtype=float)[None, :]
        times = np.asarray([np.nan], dtype=float)
        source = "final_state_only"

    # Ensure the persisted final state participates even if history sampling or
    # a snapshot schedule ended before the final accepted state.
    if states.shape[0] == 0 or not np.array_equal(states[-1], final_potential_V):
        states = np.concatenate((states, np.asarray(final_potential_V)[None, :]), axis=0)
        times = np.append(times, np.nan)

    table_gaps = np.unique(table["gap_mm"]) if table is not None else np.asarray([])
    table_pressures = (
        np.unique(table["pressure_mbar"]) if table is not None else np.asarray([])
    )
    selected_gaps = (
        _bracketing_values(gap_mm, table_gaps) if table is not None else ()
    )
    selected_pressures = (
        _bracketing_values(pressure_mbar, table_pressures)
        if table is not None
        else ()
    )
    # The supported interval is the intersection of the contributing curves,
    # not the union of their field knots. Match the runtime LUT contract.
    table_low = table_high = None
    if table is not None:
        bounds = []
        for gap in selected_gaps:
            for pressure in selected_pressures:
                mask = (table["gap_mm"] == gap) & (table["pressure_mbar"] == pressure)
                fields = table["field_kV_cm"][mask]
                if not fields.size:
                    raise ValueError("missing contributing charge-closure table curve")
                bounds.append((float(np.min(fields)), float(np.max(fields))))
        table_low = max(low for low, _ in bounds)
        table_high = min(high for _, high in bounds)

    observed_min = np.inf
    observed_max = 0.0
    observed_count = 0
    below_count = 0
    above_count = 0
    plotted_field: list[np.ndarray] = []
    plotted_charge: list[np.ndarray] = []
    plotted_time: list[np.ndarray] = []
    sample_indices = set(
        np.linspace(0, len(states) - 1, min(8, len(states)), dtype=int).tolist()
    )

    for index, potential in enumerate(states):
        state = final_split_state if final_split_state is not None and index == len(states)-1 else potential
        fields_V_m = _flat_finite_fields(model, state)
        if not fields_V_m.size:
            continue
        fields_kV_cm = fields_V_m / 1.0e5
        observed_min = min(observed_min, float(np.min(fields_kV_cm)))
        observed_max = max(observed_max, float(np.max(fields_kV_cm)))
        observed_count += int(fields_kV_cm.size)
        if table_low is not None and table_high is not None:
            below_count += int(np.count_nonzero(fields_kV_cm < table_low))
            above_count += int(np.count_nonzero(fields_kV_cm > table_high))
        if index not in sample_indices:
            continue
        # Bound the PDF payload independently of mesh size.
        stride = max(1, int(np.ceil(fields_kV_cm.size / 600)))
        sampled_fields = fields_kV_cm[::stride]
        q_C, _ = evaluate_charge_closure(sampled_fields * 1.0e5 / nominal_field_V_m, cfg)
        plotted_field.append(sampled_fields)
        plotted_charge.append(np.asarray(q_C, dtype=float) * 1.0e12)
        plotted_time.append(
            np.full(sampled_fields.shape, times[index], dtype=float)
        )

    field_max = max(
        observed_max if np.isfinite(observed_max) else 0.0,
        table_high or 0.0,
        voltage_per_gap_V / gap_mm / 100.0,
        1.0,
    )
    # Synthetic plotting samples must not manufacture upper-domain violations.
    # Actual accepted-state samples above support are still evaluated using the
    # configured warning/error policy and counted in the coverage metadata.
    plot_high = table_high if table_high is not None else 1.05 * field_max
    runtime_field = np.linspace(0.0, plot_high, 600)
    runtime_q_C, _ = evaluate_charge_closure(
        runtime_field * 1.0e5 / nominal_field_V_m, cfg
    )

    gap_outside = bool(
        table is not None and (gap_mm < table_gaps[0] or gap_mm > table_gaps[-1])
    )
    pressure_outside = bool(
        table is not None
        and (
            pressure_mbar < table_pressures[0]
            or pressure_mbar > table_pressures[-1]
        )
    )
    extrapolation = spec.extrapolation_policy if spec is not None else {}
    used = gap_outside or pressure_outside or below_count > 0 or above_count > 0
    observed_range = (
        [float(observed_min), float(observed_max)]
        if np.isfinite(observed_min)
        else None
    )
    metadata = {
        "closure_id": closure_id,
        "implementation_model": (
            spec.implementation_model if spec is not None else closure_id
        ),
        "table_file": table_file or None,
        "requested_gap_mm": gap_mm,
        "requested_pressure_mbar": pressure_mbar,
        "nominal_field_kV_cm": voltage_per_gap_V / gap_mm / 100.0,
        "table_gap_support_mm": [float(table_gaps[0]), float(table_gaps[-1])]
        if table is not None
        else None,
        "table_pressure_support_mbar": [
            float(table_pressures[0]), float(table_pressures[-1])
        ]
        if table is not None
        else None,
        "table_field_support_kV_cm": [float(table_low), float(table_high)]
        if table_low is not None and table_high is not None
        else None,
        "runtime_gap_curve_coordinates_mm": list(selected_gaps),
        "runtime_pressure_curve_coordinates_mbar": list(selected_pressures),
        "extrapolation_policy": extrapolation,
        "gap_extrapolation_used": gap_outside,
        "pressure_extrapolation_used": pressure_outside,
        "field_below_support_accepted_state_samples": below_count,
        "field_above_support_accepted_state_samples": above_count,
        "accepted_state_field_sample_count": observed_count,
        "accepted_state_field_range_kV_cm": observed_range,
        "accepted_state_coverage_source": source,
        "potential_precision": (
            "split_final" if final_split_state is not None else "absolute_float64"
        ),
        "accepted_states_plotted": len(sample_indices),
        "maximum_spatial_samples_per_plotted_state": 600,
        "extrapolation_observed": used,
        "coverage_note": (
            "Split coverage uses only the authoritative final pair; rounded temporal "
            "views and Newton trial fields are excluded."
            if final_split_state is not None else
            "Field coverage uses persisted accepted states/snapshots and final state; "
            "the solver does not currently persist Newton trial fields."
        ),
    }
    arrays = {
        "runtime_field_kV_cm": runtime_field,
        "runtime_q_pC_per_gap": np.asarray(runtime_q_C, dtype=float) * 1.0e12,
        "observed_field_kV_cm": (
            np.concatenate(plotted_field) if plotted_field else np.asarray([])
        ),
        "observed_q_pC_per_gap": (
            np.concatenate(plotted_charge) if plotted_charge else np.asarray([])
        ),
        "observed_time_s": (
            np.concatenate(plotted_time) if plotted_time else np.asarray([])
        ),
    }
    return metadata, arrays


def _draw_closure_page(pdf, *, point_id: str, metadata: dict, arrays: dict):
    fig, ax = plt.subplots(figsize=(8.4, 5.8), constrained_layout=True)
    closure_id = metadata["closure_id"]
    table_file = metadata.get("table_file")
    if table_file:
        spec = load_charge_closure_registry().get(closure_id)
        table = _table_for_spec(spec, metadata.get("table_file"))
        selected_gaps = set(metadata["runtime_gap_curve_coordinates_mm"])
        selected_pressures = set(
            metadata["runtime_pressure_curve_coordinates_mbar"]
        )
        selected = (
            np.isin(table["gap_mm"], list(selected_gaps))
            & np.isin(table["pressure_mbar"], list(selected_pressures))
        )
        for gap_mm in sorted(selected_gaps):
            for pressure_mbar in sorted(selected_pressures):
                mask = (
                    selected
                    & (table["gap_mm"] == gap_mm)
                    & (table["pressure_mbar"] == pressure_mbar)
                )
                if not np.any(mask):
                    continue
                order = np.argsort(table["field_kV_cm"][mask])
                label = f"CSV LUT: g={gap_mm:g} mm, P={pressure_mbar:g} mbar"
                ax.scatter(
                    table["field_kV_cm"][mask][order],
                    table["q_pC_per_gap"][mask][order],
                    s=22,
                    alpha=0.7,
                    label=label,
                    zorder=3,
                )
    ax.plot(
        arrays["runtime_field_kV_cm"],
        arrays["runtime_q_pC_per_gap"],
        color="black",
        linewidth=2,
        label="Configured runtime q(E) closure",
        zorder=2,
    )
    observed_field = arrays["observed_field_kV_cm"]
    observed_q = arrays["observed_q_pC_per_gap"]
    if len(observed_field):
        observed_time = arrays["observed_time_s"]
        finite_time = np.isfinite(observed_time)
        if np.count_nonzero(finite_time) > 1 and np.ptp(observed_time[finite_time]) > 0.0:
            points = ax.scatter(
                observed_field[finite_time],
                observed_q[finite_time],
                c=observed_time[finite_time],
                cmap="viridis",
                s=8,
                alpha=0.35,
                rasterized=True,
                label="Accepted-state fields evaluated with runtime closure",
                zorder=1,
            )
            fig.colorbar(points, ax=ax, label="accepted-state time (s)")
        else:
            ax.scatter(
                observed_field,
                observed_q,
                s=8,
                alpha=0.24,
                color="tab:red",
                rasterized=True,
                label="Accepted-state fields evaluated with runtime closure",
                zorder=1,
            )
    if metadata.get("table_field_support_kV_cm"):
        low, high = metadata["table_field_support_kV_cm"]
        ax.axvspan(0.0, low, color="tab:orange", alpha=0.08)
        xmax = max(float(arrays["runtime_field_kV_cm"][-1]),
                   float(np.max(observed_field)) if len(observed_field) else 0.0)
        if high < xmax:
            ax.axvspan(high, xmax, color="tab:red", alpha=0.07)
        ax.axvline(low, color="tab:orange", linewidth=0.8, linestyle=":")
        ax.axvline(high, color="tab:red", linewidth=0.8, linestyle=":")
    ax.set_xlabel(r"$|E_{\mathrm{eff}}|$ (kV/cm)")
    ax.set_ylabel(r"$q_{\mathrm{dep}}$ (pC per event per gap)")
    ax.set_title(
        f"{point_id} — {closure_id}\n"
        f"requested g={metadata['requested_gap_mm']:g} mm, "
        f"P={metadata['requested_pressure_mbar']:g} mbar; "
        f"observed accepted-state |E|={metadata['accepted_state_field_range_kV_cm']} kV/cm"
    )
    notes = []
    if metadata["gap_extrapolation_used"]:
        notes.append(
            "gap extrapolation: "
            + str(metadata["extrapolation_policy"].get("gap_outside", "unspecified"))
        )
    if metadata["pressure_extrapolation_used"]:
        notes.append(
            "pressure extrapolation: "
            + str(metadata["extrapolation_policy"].get("pressure_outside", "unspecified"))
        )
    if metadata["field_below_support_accepted_state_samples"]:
        notes.append(
            f"accepted-state samples below LUT field support: "
            f"{metadata['field_below_support_accepted_state_samples']}"
        )
    if metadata["field_above_support_accepted_state_samples"]:
        notes.append(
            f"accepted-state samples above LUT field support: "
            f"{metadata['field_above_support_accepted_state_samples']}"
        )
    if notes:
        ax.text(
            0.02,
            0.98,
            "EXTRAPOLATION / SUPPORT NOTE\n" + "\n".join(notes),
            transform=ax.transAxes,
            va="top",
            ha="left",
            fontsize=8,
            bbox={"facecolor": "white", "edgecolor": "tab:red", "alpha": 0.9},
        )
    ax.grid(True, alpha=0.25)
    ax.legend(fontsize=7, loc="best")
    pdf.savefig(fig)
    plt.close(fig)


def write_charge_closure_report(
    run_directory: str | Path,
) -> tuple[Path | None, Path]:
    """Write one multipage q(E) PDF and a point-by-point extrapolation CSV."""

    run_directory = Path(run_directory)
    analysis_root = run_directory / "analysis" / "common"
    point_root = analysis_root / "points"
    report_root = analysis_root / "charge_closure"
    report_root.mkdir(parents=True, exist_ok=True)
    pdf_path = report_root / "q_vs_effective_field.pdf"
    csv_path = report_root / "charge_closure_usage.csv"
    manifest = json.loads(
        (run_directory / "region_manifest.json").read_text(encoding="utf-8")
    )
    rows = []
    with PdfPages(pdf_path) as pdf:
        for point_id in manifest["point_order"]:
            product_dir = point_root / str(point_id)
            metadata_path = product_dir / "charge_closure.json"
            arrays_path = product_dir / "charge_closure.npz"
            if not metadata_path.is_file() or not arrays_path.is_file():
                continue
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            with np.load(arrays_path, allow_pickle=False) as payload:
                arrays = {key: np.asarray(payload[key]) for key in payload.files}
            _draw_closure_page(
                pdf, point_id=str(point_id), metadata=metadata, arrays=arrays
            )
            rows.append({"point_id": str(point_id), **metadata})
    if not rows:
        pdf_path.unlink(missing_ok=True)
        pdf_result = None
    else:
        pdf_result = pdf_path
    flattened_rows = []
    for row in rows:
        flattened_rows.append(
            {
                "point_id": row["point_id"],
                "closure_id": row["closure_id"],
                "table_file": row["table_file"],
                "runtime_curve_csv": row["runtime_curve_csv"],
                "requested_gap_mm": row["requested_gap_mm"],
                "requested_pressure_mbar": row["requested_pressure_mbar"],
                "table_gap_support_mm": json.dumps(row["table_gap_support_mm"]),
                "table_pressure_support_mbar": json.dumps(
                    row["table_pressure_support_mbar"]
                ),
                "table_field_support_kV_cm": json.dumps(
                    row["table_field_support_kV_cm"]
                ),
                "accepted_state_field_range_kV_cm": json.dumps(
                    row["accepted_state_field_range_kV_cm"]
                ),
                "accepted_state_coverage_source": row[
                    "accepted_state_coverage_source"
                ],
                "accepted_states_plotted": row["accepted_states_plotted"],
                "field_below_support_samples": row[
                    "field_below_support_accepted_state_samples"
                ],
                "field_above_support_samples": row[
                    "field_above_support_accepted_state_samples"
                ],
                "gap_extrapolation_used": row["gap_extrapolation_used"],
                "pressure_extrapolation_used": row["pressure_extrapolation_used"],
                "any_extrapolation_observed": row["extrapolation_observed"],
                "extrapolation_policy": json.dumps(
                    row["extrapolation_policy"], sort_keys=True
                ),
            }
        )
    fields = list(flattened_rows[0]) if flattened_rows else ["point_id"]
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(flattened_rows)
    return pdf_result, csv_path


def write_point_charge_closure_product(
    output_directory: str | Path,
    *,
    model,
    cfg: dict,
    final_potential_V: np.ndarray,
    history_potential_V: np.ndarray | None,
    history_times_s: np.ndarray | None,
    snapshots_potential_V: np.ndarray | None = None,
    snapshot_times_s: np.ndarray | None = None,
    final_split_state=None,
) -> dict:
    """Persist one point's runtime curve and observed field-support metadata."""

    metadata, arrays = build_point_charge_closure_product(
        model=model,
        cfg=cfg,
        final_potential_V=final_potential_V,
        history_potential_V=history_potential_V,
        history_times_s=history_times_s,
        snapshots_potential_V=snapshots_potential_V,
        snapshot_times_s=snapshot_times_s,
        final_split_state=final_split_state,
    )
    output_directory = Path(output_directory)
    output_directory.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(output_directory / "charge_closure.npz", **arrays)
    curve_path = output_directory / "charge_closure_runtime_curve.csv"
    with curve_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["field_kV_cm", "q_pC_per_event_per_gap"])
        writer.writerows(
            zip(
                arrays["runtime_field_kV_cm"],
                arrays["runtime_q_pC_per_gap"],
            )
        )
    metadata["runtime_curve_csv"] = curve_path.name
    (output_directory / "charge_closure.json").write_text(
        json.dumps(_jsonable(metadata), indent=2, sort_keys=True), encoding="utf-8"
    )
    return metadata
