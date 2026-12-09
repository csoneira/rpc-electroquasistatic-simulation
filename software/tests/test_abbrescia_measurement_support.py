"""Experimental response reconstruction must not extrapolate dark current."""
import csv
import json

import numpy as np
import pytest

from mrpc_analysis.specific.abbrescia_alice import analyze_campaign as analysis


@pytest.mark.parametrize("setting,lower", [("10",9062.388591800356),("2.2",9055.258467023174)])
def test_actual_measurement_support_and_knee_consistency(setting, lower):
    knees, responses = analysis._measured_evidence()
    response = responses[setting]
    gas = response["HV_gas_V"]
    assert gas[0] == pytest.approx(lower)
    assert gas[-1] == pytest.approx(10057.04099821747)
    assert np.all(np.diff(response["source_voltage_V"]) > 0)
    # A dark-current knot inside both measured ranges must be retained.
    assert np.any(np.isclose(gas, 9557.932263814617, rtol=0., atol=1e-10))
    knee = knees[setting]
    source = knee["source_voltage_from_gamma_drop_V"]
    for field, expected in [
        ("HV_gas_V", knee["HV_gas_knee_V"]),
        ("gamma_current_density_uA_cm2", knee["gamma_current_density_uA_cm2"]),
        ("inferred_q_gamma_pC", knee["inferred_q_gamma_pC"]),
    ]:
        assert np.interp(source,response["source_voltage_V"],response[field]) == pytest.approx(
            expected, rel=1e-12, abs=1e-12
        )


def test_analysis_retains_unsupported_production_cross_combination(tmp_path):
    # Minimal completed stored states, not executed simulation results.
    # These are the actual voltage/rate axes of the production proposal.
    params = {}
    experiments = {}
    for rate in (71.80591805289168,267.97211565673985):
        for voltage in (9876.359042607131,10353.622483012701):
            key = f"p{len(params)}"
            params[key] = {"rate_Hz_cm2":rate,"voltage_per_gap_V":voltage}
            experiments[key] = {"computational_dimension":"2D"}
            point = tmp_path/"points"/key
            point.mkdir(parents=True)
            cfg = {"geometry":{"domain_mm":500.,"glass_thickness_mm":2.,"gap_mm":2.}}
            (point/"manifest.json").write_text(json.dumps({
                "point":{"dimension":"2D","cfg":cfg},"execution":{"completed":True}
            }))
            np.savez(point/"final_state.npz",x_nodes_m=[0.,.5],z_nodes_m=[0.,.002,.004,.006])
            np.savez(point/"snapshots.npz",time_s=[999.],
                     potential_V=[[0.,0.,0.,0.,9750.,9750.,voltage,voltage]])
    (tmp_path/"region_manifest.json").write_text(json.dumps({
        "fixed_experiment_parameters":params,"fixed_experiments":experiments
    }))
    out = analysis.analyze(tmp_path,"2D")
    with (out/"simulation_measurement_comparison.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 4
    unsupported = [r for r in rows if r["measurement_comparison_status"] == "outside_common_current_support"]
    row, = unsupported
    assert float(row["rate_Hz_cm2"]) == 71.80591805289168
    assert float(row["source_voltage_V"]) == 10353.622483012701
    assert float(row["gap_voltage_mean_over_detector_V"]) == 9750.
    for key in ("measured_HV_gas_at_source_voltage_V","gap_voltage_residual_to_measured_curve_V",
                "measured_gamma_current_density_uA_cm2","measured_inferred_q_gamma_pC"):
        assert row[key] == ""
    supported = [r for r in rows if r["measurement_comparison_status"] == "within_support"]
    assert len(supported) == 3
    assert all(r["measured_HV_gas_at_source_voltage_V"] for r in supported)
    summary = json.loads((out/"comparison_summary.json").read_text())
    assert summary["simulation_points"] == 4
    assert summary["measurement_comparison_points"] == 3
    assert (out/"gap_voltage_comparison.png").is_file()


def test_direct_proposal_analysis_identity_and_matched_points(tmp_path):
    # Synthetic persisted fixtures for analyzer metadata, not physical evidence.
    proposal_id = "abbrescia_alice_direct_electrode"
    params, experiments = {}, {}
    for rate, voltage in ((71.80591805289168, 9876.359042607131),
                          (267.97211565673985, 10353.622483012701)):
        key = f"p{len(params)}"
        params[key] = {"rate_Hz_cm2": rate, "voltage_per_gap_V": voltage}
        experiments[key] = {"computational_dimension": "2D"}
        point = tmp_path / "points" / key
        point.mkdir(parents=True)
        cfg = {"geometry": {"domain_mm": 500., "glass_thickness_mm": 2., "gap_mm": 2.}}
        (point / "manifest.json").write_text(json.dumps({
            "point": {"dimension": "2D", "cfg": cfg}, "execution": {"completed": True}}))
        np.savez(point / "final_state.npz", x_nodes_m=[0., .5], z_nodes_m=[0., .002, .004, .006])
        np.savez(point / "snapshots.npz", time_s=[999.],
                 potential_V=[[0., 0., 0., 0., 9750., 9750., voltage, voltage]])
    (tmp_path / "region_manifest.json").write_text(json.dumps({
        "proposal_id": proposal_id, "fixed_experiment_parameters": params,
        "fixed_experiments": experiments}))
    out = analysis.analyze(tmp_path, "2D")
    summary = json.loads((out / "comparison_summary.json").read_text())
    assert summary["proposal_id"] == proposal_id
    assert summary["simulation_points"] == summary["measurement_comparison_points"] == 2
    assert summary["elapsed_full_flux_time_s"] == 889.
    assert summary["configured_constant_q_pC"] == pytest.approx(45.091702815832456)


def test_gap_voltage_map_rejects_split_snapshot_before_reading_it(tmp_path):
    (tmp_path / "manifest.json").write_text(json.dumps({
        "point": {"dimension": "2D", "cfg": {}}, "execution": {"completed": True},
    }))
    np.savez(tmp_path / "final_state.npz", potential_V=[2000., 2000.],
             potential_reference_V=[2000., 2000.], potential_correction_V=[0., 1e-18])
    with pytest.raises(ValueError, match="authoritative split history"):
        analysis._gap_voltage_map(tmp_path, 999.)
