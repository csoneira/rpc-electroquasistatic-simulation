"""The production stationary-field analysis must load its archived reference."""
import csv
import json
import sys

import numpy as np
import pytest

from mrpc_analysis.shared.derived_point import point_analysis_directory
from mrpc_analysis.specific.lippmann_riegler_dc import analyze_2d, analyze_3d


@pytest.mark.parametrize("dimension,module,output,field_column", [
    ("2D", analyze_2d, "stationary_field.csv", "field_change_percent"),
    ("3D", analyze_3d, "stationary_field_3d.csv", "center_field_change_percent"),
])
def test_stationary_analysis_reads_archived_reference(tmp_path, monkeypatch,
                                                      dimension, module, output, field_column):
    # Minimal completed stored point, with the actual analysis input files.
    # No simulation or substitute reference path is used by this test.
    point_id = "planar"
    point = tmp_path / "points" / point_id
    point.mkdir(parents=True)
    physical = {"setup_id": "planar", "rate_Hz_cm2": 500.,
                "deposited_charge_model": "lippmann_riegler_qEg_lut",
                "voltage_per_gap_V": 3000., "gap_mm": 0.3}
    (tmp_path / "region_manifest.json").write_text(json.dumps({
        "fixed_experiment_parameters": {point_id: physical},
        "fixed_experiments": {point_id: {"computational_dimension": dimension}},
    }))
    cfg = {"geometry": {"domain_mm": 30., "gap_mm": 0.3},
           "electrical": {"voltage_per_gap_V": 3000.}, "world": {}}
    (point / "manifest.json").write_text(json.dumps({
        "point": {"cfg": cfg}, "execution": {"completed": True, "end_time_s": 100.},
    }))
    np.savez(point / "final_state.npz", x_nodes_m=[0., .015, .03],
             y_nodes_m=[-.015, 0., .015])
    analysis = point_analysis_directory(point)
    analysis.mkdir(parents=True)
    shape = (1, 3) if dimension == "2D" else (1, 3, 3)
    np.savez(analysis / "derived_state.npz",
             gap_effective_fields_V_m=np.full(shape, 9.3e6))
    np.savez(analysis / "diagnostics.npz", final_stationary_residual_inf_A=1e-14)
    monkeypatch.setattr(sys, "argv", [str(module.__file__), str(tmp_path)])
    module.main()
    with (tmp_path / output).open(newline="") as stream:
        row, = csv.DictReader(stream)
    assert float(row[field_column]) == pytest.approx(-7.)
    # Archived reconstructed DC curve at 500 Hz/cm2, not published MC data.
    assert float(row["published_planar_DC_percent"]) == pytest.approx(-6.92527027134265)
    figure = tmp_path / output.replace(".csv", ".svg")
    assert figure.is_file()
    assert "Archived planar DC reconstruction" in figure.read_text()
