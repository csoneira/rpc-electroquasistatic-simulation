from __future__ import annotations

import ast
from copy import deepcopy
from pathlib import Path

import numpy as np
import pytest

from mrpc_analysis.comparisons import compare_gap_fields
from mrpc_analysis.metrics import temporal_history_dataframe
from mrpc_sim.config import load_config
from mrpc_sim.operating_points import case_definitions, case_end_time
from mrpc_sim.simulation import (
    DirectRPC2DSpec,
    FixedTimeStop,
    PhaseSpaceRegion,
    RecordingPolicy,
    SlowRPCSimulation,
    execute_point,
    execute_region,
    spec_from_case,
)


ROOT = Path(__file__).resolve().parents[1]

CANONICAL_SCIENTIFIC_DRIVERS = (
    ROOT / "scripts" / "studies" / "compare_spacer_k_width_vs_diagonal.py",
    ROOT / "scripts" / "studies" / "compare_trapezoid_vs_disk.py",
    ROOT / "scripts" / "studies" / "compare_embedded_conductor.py",
    ROOT / "scripts" / "studies" / "compare_external_hv_feed.py",
    ROOT / "scripts" / "studies" / "compare_closed_rpc_hv_boundary.py",
    ROOT / "scripts" / "studies" / "compare_small_disk_assembly_stagger.py",
    ROOT / "scripts" / "compare_bulk_leakage.py",
    ROOT / "scripts" / "compare_bulk_leakage_long_time.py",
    ROOT / "scripts" / "validation" / "run_mondal_2022_gifpp.py",
    ROOT / "scripts" / "validation" / "run_mondal_2022_qe_closures.py",
    ROOT / "scripts" / "validation" / "run_mondal_2022_current_anchored_gamma.py",
    ROOT / "scripts" / "validation" / "run_carboni_production_eqs.py",
    ROOT / "scripts" / "validation" / "run_abbrescia_2024_independent_rate_validation.py",
    ROOT / "scripts" / "validation" / "run_more_rate_capability_validations.py",
)

REMOVED_LEGACY_PATHS = (
    ROOT / "src" / "mrpc_sim" / "transient2d.py",
    ROOT / "src" / "mrpc_sim" / "runner2d.py",
    ROOT / "src" / "mrpc_sim" / "potential_plotting.py",
    ROOT / "src" / "mrpc_sim" / "plotting.py",
    ROOT / "src" / "mrpc_sim" / "io.py",
    ROOT / "tests" / "test_transient2d.py",
    ROOT / "scripts" / "check_physics_fast_ci.py",
)


def _small_cfg() -> dict:
    cfg = deepcopy(load_config(ROOT / "configs" / "default.json"))
    cfg["geometry"].update(
        {
            "n_gaps": 1,
            "gap_mm": 0.25,
            "glass_thickness_mm": 0.7,
            "spacer_width_mm": 0.0,
            "domain_mm": 2.0,
            "aligned_offset_mm": 10.0,
            "stagger_offsets_mm": [10.0],
        }
    )
    cfg["electrical"]["voltage_per_gap_V"] = 2500.0
    cfg["rate_loading"]["deposited_charge_model"] = "constant"
    cfg["rate_loading"]["reference_charge"] = {
        "source": "fixed_pC",
        "value_pC": 1.0,
    }
    cfg["temporal2d"].setdefault("adaptive_time", {}).update(
        {
            "dt_min_s": 0.001,
            "dt_initial_s": 0.001,
            "dt_max_s": 0.002,
            "growth_factor": 2.0,
            "shrink_factor": 0.5,
            "max_gap_field_change_fraction": 0.05,
            "grow_below_fraction": 0.001,
        }
    )
    return cfg


def _imported_modules(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            modules.add(node.module)
    return modules


def test_canonical_transient_returns_primitive_result_and_analysis_is_external():
    cfg = _small_cfg()
    spec = spec_from_case(cfg, "lowR_cos", "aligned", "disk")
    result = SlowRPCSimulation(spec).run_transient(
        end_time_s=0.003,
        checkpoints=[0.0, 0.001, 0.003],
    )

    assert result.V.shape == (result.model.N,)
    assert result.times_s[0] == 0.0
    assert result.times_s[-1] == 0.003
    assert sorted(result.snapshots) == [0.0, 0.001, 0.003]
    assert result.gap_effective_fields_V_m.shape[0] == len(result.times_s)
    assert result.gap_current_density_A_cm2.shape == result.gap_effective_fields_V_m.shape
    assert result.completed
    assert result.stop_reason == "fixed_time_reached"
    assert result.step3_status == "idle"

    history = temporal_history_dataframe(result)
    assert len(history) == len(result.times_s)
    assert {
        "mean_effective_gap_E_kVcm",
        "median_effective_gap_E_kVcm",
        "mean_q_dep_pC",
        "mean_abs_j_nAcm2",
    } <= set(history.columns)


def test_point_execution_is_final_only_by_default():
    cfg = _small_cfg()
    point = spec_from_case(cfg, "lowR_cos", "aligned", "disk")
    result = execute_point(point, FixedTimeStop(0.003))

    assert result.completed
    assert result.supersteps >= 1
    assert result.V.shape == (result.model.N,)
    assert result.potential_history_V is None
    assert result.gap_effective_fields_V_m is None
    assert result.gap_current_density_A_cm2 is None
    assert result.stationary_residual_inf_A is None
    with pytest.raises(ValueError, match="temporal field history was not recorded"):
        temporal_history_dataframe(result)


def test_recording_policy_can_retain_full_V_history_only_when_requested():
    cfg = _small_cfg()
    point = spec_from_case(cfg, "lowR_cos", "aligned", "disk")
    policy = RecordingPolicy.full_state_history(snapshot_times_s=(0.001, 0.003))
    result = execute_point(point, FixedTimeStop(0.003), recording_policy=policy)

    assert result.potential_history_V is not None
    assert result.potential_history_V.shape == (len(result.times_s), result.model.N)
    assert result.gap_effective_fields_V_m is not None
    assert result.gap_current_density_A_cm2 is not None
    assert result.stationary_residual_inf_A is not None
    assert sorted(result.snapshots) == [0.001, 0.003]


def test_phase_space_region_executes_points_before_analysis():
    cfg = _small_cfg()
    p1 = spec_from_case(cfg, "lowR_cos", "aligned", "disk")
    p2 = type(p1)(
        cfg=p1.cfg,
        point_id="second_point",
        label="second point",
        rho_ohm_cm=p1.rho_ohm_cm,
        rate_hz_cm2=2.0 * p1.rate_hz_cm2,
        layout=p1.layout,
        spacer_shape=p1.spacer_shape,
    )
    region = PhaseSpaceRegion("tiny_region", (p1, p2))
    result = execute_region(region, FixedTimeStop(0.001))

    assert tuple(r.spec.point_id for r in result.point_results) == (
        p1.point_id,
        p2.point_id,
    )
    assert all(r.completed for r in result.point_results)
    assert set(result.by_id()) == {p1.point_id, p2.point_id}


def test_direct_validation_spec_uses_same_stationary_step2_solver():
    cfg = _small_cfg()
    t = cfg["geometry"]["glass_thickness_mm"] * 1e-3
    g = cfg["geometry"]["gap_mm"] * 1e-3
    spec = DirectRPC2DSpec(
        cfg=cfg,
        point_id="direct_validation",
        label="direct validation",
        x_nodes_m=np.array([0.0, 0.001, 0.002]),
        z_nodes_m=np.array([0.0, t, t + g, 2.0 * t + g]),
        rho_ohm_m=1.0e8,
        rate_hz_cm2=10.0,
    )
    result = SlowRPCSimulation(spec).solve_stationary()
    assert result.V.shape == (result.model.N,)
    assert np.all(np.isfinite(result.V))
    assert result.iterations >= 1
    assert np.isfinite(result.residual_inf_A)


def test_analysis_comparison_does_not_modify_simulation_state():
    cfg = _small_cfg()
    spec = spec_from_case(cfg, "lowR_cos", "aligned", "disk")
    result = SlowRPCSimulation(spec).run_transient(
        end_time_s=0.001,
        checkpoints=[0.0, 0.001],
    )
    before = result.V.copy()
    comparison = compare_gap_fields(result.model, result.snapshots[0.0], result.model, result.V)
    assert comparison.delta_E_kVcm.shape == result.model.blocked_columns.shape
    assert np.array_equal(result.V, before)


def test_named_operating_points_are_solver_neutral():
    cfg = load_config(ROOT / "configs" / "default.json")
    cases = case_definitions(cfg)

    assert set(cases) == {"lowR_cos", "lowR_hi", "highR_cos", "highR_hi"}
    assert case_end_time(cfg, "lowR_hi") == pytest.approx(300.0)
    assert case_end_time(cfg, "lowR_cos") == pytest.approx(10000.0)
    assert case_end_time(cfg, "highR_cos") == pytest.approx(50000.0)


def test_removed_alternate_paths_stay_removed():
    for path in REMOVED_LEGACY_PATHS:
        assert not path.exists(), path


def test_simulation_package_has_no_plotting_dependency():
    sim_root = ROOT / "src" / "mrpc_sim"
    for path in sim_root.glob("*.py"):
        imports = _imported_modules(path)
        assert not any(
            module == "matplotlib" or module.startswith("matplotlib.")
            for module in imports
        ), path


def test_simulation_core_has_no_analysis_dependency():
    sim_root = ROOT / "src" / "mrpc_sim"
    allowed_analysis_bridge = {"runner2d_nodal_adaptive.py"}
    for path in sim_root.glob("*.py"):
        imports = _imported_modules(path)
        if path.name not in allowed_analysis_bridge:
            assert not any(
                module == "mrpc_analysis" or module.startswith("mrpc_analysis.")
                for module in imports
            ), path
        if path.name in {"simulation.py", "eqs_solver.py", "model2d_nodal.py"}:
            assert not any(
                module == "pandas" or module.startswith("pandas.")
                for module in imports
            ), path


def test_canonical_simulation_does_not_depend_on_legacy_runner_facade():
    imports = _imported_modules(ROOT / "src" / "mrpc_sim" / "simulation.py")
    assert "runner" not in imports
    assert "mrpc_sim.runner" not in imports
    assert "operating_points" in imports


def test_production_modules_do_not_depend_on_2d_compatibility_runner():
    sim_root = ROOT / "src" / "mrpc_sim"
    for path in sim_root.glob("*.py"):
        if path.name == "runner2d_nodal_adaptive.py":
            continue
        imports = _imported_modules(path)
        assert "runner2d_nodal_adaptive" not in imports, path
        assert "mrpc_sim.runner2d_nodal_adaptive" not in imports, path


def test_study_scripts_cannot_bypass_canonical_simulation_facade():
    studies = ROOT / "scripts" / "studies"
    for path in studies.glob("*.py"):
        imports = _imported_modules(path)
        text = path.read_text(encoding="utf-8")
        assert "mrpc_sim.runner" not in imports, path
        assert "mrpc_sim.model2d_nodal" not in text, path
        assert "mrpc_sim.runner2d_nodal_adaptive" not in text, path
        assert "RPC2DNodalTemporal(" not in text, path
        assert ".implicit_step(" not in text, path


def test_validation_scripts_cannot_touch_production_solver_internals():
    """Independent references are allowed; production internals are not."""
    validations = ROOT / "scripts" / "validation"
    forbidden_imports = {
        "mrpc_sim.model2d_nodal",
        "mrpc_sim.eqs_solver",
        "mrpc_sim.runner2d_nodal_adaptive",
        "scipy.sparse.linalg",
    }
    for path in validations.glob("*.py"):
        imports = _imported_modules(path)
        text = path.read_text(encoding="utf-8")
        assert not (imports & forbidden_imports), path
        assert "RPC2DNodalTemporal(" not in text, path
        assert ".implicit_step(" not in text, path


def test_canonical_scientific_drivers_share_simulation_mechanics():
    """Production-solver studies may vary cases/analysis, never solver mechanics."""
    for path in CANONICAL_SCIENTIFIC_DRIVERS:
        imports = _imported_modules(path)
        text = path.read_text(encoding="utf-8")
        assert "mrpc_sim.simulation" in imports, path
        assert "mrpc_sim.runner" not in imports, path
        assert "mrpc_sim.model2d_nodal" not in imports, path
        assert "mrpc_sim.runner2d_nodal_adaptive" not in imports, path
        assert "scipy.sparse.linalg" not in imports, path
        assert "RPC2DNodalTemporal(" not in text, path
        assert ".implicit_step(" not in text, path
