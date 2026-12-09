import numpy as np
import pytest

from mrpc_analysis.shared.hv_coating_profile import top_hv_coating_profile
from mrpc_analysis.specific.lip_monogap_rpc_2d_paint_resistivity_scan_2m.reference_rate import (
    HADES_RATE_HZ_CM2, reference_rows, write_reference_analysis,
)


def test_coating_profile_includes_gap_and_integrates_nonuniform_thickness():
    cfg = {
        "geometry": {"n_gaps": 1, "glass_thickness_mm": 0.6, "gap_mm": 0.3, "domain_mm": 2.0},
        "world": {"detector_origin_x_mm": 1.0, "detector_origin_z_mm": 0.2},
        "geometry3d": {"electrode_model": {"layer_thickness_mm": 0.1}},
    }
    x = np.array([0., 1., 2., 3., 4.])*1e-3
    z = np.array([0., 1.4, 1.5, 1.7, 1.72, 1.8, 2.])*1e-3
    v = np.broadcast_to(np.array([0., 1000., 1100., 2700., 2740., 2900., 3000.])[:,None],
                        (z.size, x.size))
    xx, profile = top_hv_coating_profile(cfg, x, z, v)
    np.testing.assert_allclose(xx, [1., 2., 3.])
    np.testing.assert_allclose(profile, 2800.)
    with pytest.raises(ValueError, match="interface"):
        top_hv_coating_profile(cfg, x, np.delete(z, 3), np.delete(v, 3, axis=0))


def profile(rate, voltage, x=(0., 1., 2.)):
    return dict(setup_id="resistive_paint_2d_hv_slice",
                surface_resistivity_ohm_square=1e8, rate_Hz_cm2=rate,
                x_mm=np.array(x), voltage_V=np.array(voltage),
                nominal_voltage_V=3000., point_id=f"p{rate}")


def test_hades_reference_brackets_70_and_preserves_contact_drop(tmp_path):
    p = [profile(10., [2990., 2980., 2990.]), profile(100., [2900., 2800., 2900.])]
    rows, points = reference_rows(p)
    assert HADES_RATE_HZ_CM2 == 70.
    row = rows[0]
    assert (row["lower_rate_Hz_cm2"], row["upper_rate_Hz_cm2"]) == (10., 100.)
    assert row["peak_drop_V"] == pytest.approx(140.)
    assert row["spatial_voltage_span_V"] == pytest.approx(70.)
    assert row["peak_drop_percent"] == pytest.approx(140/30)
    assert row["log_rate_peak_drop_V"] != row["peak_drop_V"]
    assert min(point["coating_voltage_V"] for point in points) == pytest.approx(2860.)
    assert write_reference_analysis(p, tmp_path).is_file()
    assert "70 Hz/cm²" in (tmp_path/"reference_rate_report.md").read_text()


def test_reference_exact_and_invalid_brackets():
    p = profile(70., [2990., 2900., 2980.])
    rows, _ = reference_rows([p])
    assert rows[0]["method"] == "direct_saved_state"
    assert rows[0]["peak_drop_V"] == 100.
    with pytest.raises(ValueError, match="no bracket"):
        reference_rows([p], 700.)
    with pytest.raises(ValueError, match="duplicate"):
        reference_rows([p,p])


def test_latest_reference_campaign_selection_skips_smoke_runs(tmp_path):
    import json
    from mrpc_analysis.specific.lip_monogap_rpc_2d_paint_resistivity_scan_2m.reference_rate import (
        PROPOSAL_IDS, SETUPS, latest_completed_runs,
    )
    def run(proposal, label, rhos, rates, created):
        root = tmp_path / proposal / label
        root.mkdir(parents=True)
        (root/"region_manifest.json").write_text(json.dumps({
            "proposal_id": proposal, "created_utc": created, "execution": {"status": "completed"},
        }))
        i = 0
        for rho in rhos:
            for setup in SETUPS:
                for rate in rates:
                    pid = f"{setup}__p{i}"
                    point = root/"points"/pid
                    point.mkdir(parents=True)
                    (point/"manifest.json").write_text(json.dumps({
                        "point": {"point_id": pid, "rate_hz_cm2": rate, "cfg": {
                            "geometry3d": {"electrode_model": {"surface_resistivity_ohm_square": rho}}
                        }},
                        "execution": {"completed": True},
                    }))
                    i += 1
        return root
    baseline = run(PROPOSAL_IDS[0], "full", [5e6], [10,100], "2026-12-01")
    extension = run(PROPOSAL_IDS[1], "full", [1e6,1e8], [10,100], "2026-12-01")
    run(PROPOSAL_IDS[1], "smoke", [1e6], [100], "2026-12-02")
    assert latest_completed_runs(tmp_path) == [baseline, extension]


def test_observed_surface_uses_absolute_drop_and_correct_voltage_geometry(tmp_path):
    import csv
    import json
    import re
    from mrpc_analysis.specific.lip_monogap_rpc_2d_paint_resistivity_scan_2m.plot_rate_resistivity_surface import analyze
    path = tmp_path/"profiles.csv"
    with path.open("w") as stream:
        writer = csv.DictWriter(stream, fieldnames=[
            "setup_id", "surface_resistivity_ohm_square", "rate_Hz_cm2", "point_id",
            "x_mm", "HV_electrode_potential_V", "nominal_voltage_V",
        ])
        writer.writeheader()
        for x, v in [(0, 2900), (1, 2800), (2, 2900)]:
            writer.writerow(dict(setup_id="resistive_paint_2d_hv_slice",
                                 surface_resistivity_ohm_square=1e8, rate_Hz_cm2=100,
                                 point_id="p1", x_mm=x, HV_electrode_potential_V=v,
                                 nominal_voltage_V=3000))
    html_path, states, report = analyze(path, tmp_path, [])
    html = html_path.read_text()
    data = json.loads(re.search(r"const DATA=(.*?);\n", html).group(1))
    group = next(iter(data.values()))
    assert group["nominal_voltage_V"] == [3000.]
    assert min(group["observed_drop_V"][0]) == 100.
    assert "return project(ii/(nx-1),jj,observed[jj][ii])" in html
    assert "Vnom − V (absolute coating drop)" in html
    assert "unknown" in report.read_text()
    assert "All points end at 20 s" not in report.read_text()


def test_archived_hades_seed_keeps_split_correction(tmp_path, monkeypatch):
    import importlib.util
    import json
    from pathlib import Path
    from types import SimpleNamespace
    from mrpc_sim.shared.payload_integrity import sha256_file
    from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitVoltageState

    script = Path(__file__).resolve().parents[2] / "software/orchestration/run_hades_70.py"
    spec = importlib.util.spec_from_file_location("hades_runner_test", script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "ROOT", tmp_path)
    # Use the actual dataclass replacement contract expected by archived_seed.
    from mrpc_sim.shared.phase_space import WorldRPCSpec
    point = WorldRPCSpec(cfg={"world": {"world_id": "test"}}, point_id="p",
                         label="p", rho_ohm_cm=1., rate_hz_cm2=70.,
                         layout="aligned", spacer_shape="disk")
    row = {}
    seeds = []
    for side, rate, correction in (("lower", 10., 1e-18), ("upper", 100., 3e-18)):
        source = tmp_path / "results" / side / "manifest.json"
        source.parent.mkdir(parents=True)
        source.write_text(json.dumps({"point": {"cfg": {"world": {"world_id": "source"}}}}))
        row[f"{side}_source_manifest"] = str(source)
        row[f"{side}_source_manifest_sha256"] = sha256_file(source)
        row[f"{side}_rate_Hz_cm2"] = rate
        state = SplitVoltageState([2000., 2000.], [0., correction])
        seeds.append({"split_state": state, "potential_V": state.rounded_potential_V(),
                      "x_nodes_m": np.array([0., 1.]), "z_nodes_m": np.array([0., 1.]),
                      "provenance": {"source_points": [{"point_id": side}]}})
    monkeypatch.setattr(module, "load_final_state_seed", lambda *a, **k: seeds.pop(0))
    voltage, axes, provenance = module.archived_seed(point, row)
    assert isinstance(voltage, SplitVoltageState)
    assert voltage.correction_V[1] == pytest.approx(
        (1+2*np.log(7)/np.log(10))*1e-18, rel=1e-12, abs=0.)
    assert provenance["potential_representation"] == "split"
    assert np.array_equal(voltage.rounded_potential_V(), [2000., 2000.])
