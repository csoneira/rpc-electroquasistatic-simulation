"""Plot prepared q(E,P,g) points and evaluate curves through the solver API."""

from __future__ import annotations

import csv
from pathlib import Path
import sys

import matplotlib.pyplot as plt
import numpy as np

REPOSITORY_ROOT = next(
    parent
    for parent in Path(__file__).resolve().parents
    if (parent / "pyproject.toml").is_file()
)
sys.path.insert(0, str(REPOSITORY_ROOT / "software" / "src"))

from mrpc_sim.stage1_run.step_1_deposition.charge_closures import evaluate_charge_closure  # noqa: E402


def read_qepg_rows(table_path: str | Path) -> list[dict[str, float]]:
    with Path(table_path).open(newline="", encoding="utf-8") as handle:
        return [
            {key: float(value) for key, value in row.items()}
            for row in csv.DictReader(handle)
        ]


def gap_colors(rows: list[dict[str, float]]) -> dict[float, tuple]:
    gaps = sorted({row["gap_mm"] for row in rows})
    cmap = plt.get_cmap("tab10")
    return {gap: cmap(index % 10) for index, gap in enumerate(gaps)}


def plot_table_and_runtime(
    ax,
    *,
    closure_id: str,
    table_path: str | Path,
    field_max_kV_cm: float | None = None,
    colors: dict[float, tuple] | None = None,
    point_size: float = 8.0,
) -> dict[float, tuple]:
    """Show table knots and the exact q curve returned by the solver API."""

    rows = read_qepg_rows(table_path)
    colors = gap_colors(rows) if colors is None else colors
    selections = sorted(
        {(row["gap_mm"], row["pressure_mbar"]) for row in rows}
    )
    pressure_styles = ["-", "--", ":", "-."]
    pressure_markers = ["o", "s", "^", "D"]
    pressures = sorted({pressure for _, pressure in selections})
    style_by_pressure = {
        pressure: pressure_styles[index % len(pressure_styles)]
        for index, pressure in enumerate(pressures)
    }
    table_max = max(row["field_kV_cm"] for row in rows)
    plot_max = table_max if field_max_kV_cm is None else field_max_kV_cm

    for gap_mm, pressure_mbar in selections:
        selected = [
            row
            for row in rows
            if row["gap_mm"] == gap_mm and row["pressure_mbar"] == pressure_mbar
        ]
        selected.sort(key=lambda row: row["field_kV_cm"])
        fields = np.asarray([row["field_kV_cm"] for row in selected])
        charges = np.asarray([row["q_pC_per_gap"] for row in selected])
        color = colors[gap_mm]
        style = style_by_pressure[pressure_mbar]
        selection_label = f"g={gap_mm:g} mm, P={pressure_mbar:g} mbar"
        pressure_index = pressures.index(pressure_mbar)
        point_label = (
            f"CSV samples, P={pressure_mbar:g} mbar"
            if gap_mm == min(colors)
            else "_nolegend_"
        )
        ax.scatter(
            fields,
            charges,
            s=point_size,
            color=color,
            alpha=0.42,
            marker=pressure_markers[pressure_index % len(pressure_markers)],
            label=point_label,
            zorder=2,
        )

        eval_fields = np.linspace(0.0, plot_max, 1500)
        nominal_field = 100.0
        cfg = {
            "geometry": {"gap_mm": gap_mm},
            "electrical": {
                "voltage_per_gap_V": nominal_field * gap_mm * 100.0,
            },
            "environment": {"internal_pressure_mbar": pressure_mbar},
            "rate_loading": {"deposited_charge_model": closure_id},
        }
        charge_C, _ = evaluate_charge_closure(eval_fields / nominal_field, cfg)
        ax.plot(
            eval_fields,
            charge_C * 1.0e12,
            color=color,
            linestyle=style,
            linewidth=1.7,
            label=f"runtime interpolation: {selection_label}",
            zorder=3,
        )

    return colors
