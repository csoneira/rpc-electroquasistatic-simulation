from __future__ import annotations

import ast
from copy import deepcopy
from pathlib import Path

import numpy as np
import pytest

from mrpc_analysis.shared.comparisons import compare_gap_fields
from mrpc_analysis.shared.metrics import temporal_history_dataframe
from mrpc_sim.shared.config import load_shared_default_config
from mrpc_sim.backends.two_d_types import DirectRPC2DSpec
from mrpc_sim.shared.phase_space import WorldRPCSpec
from mrpc_sim.shared.recording import RecordingPolicy
from mrpc_sim.shared.run_contracts import FixedTimeStop
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import (
    SlowRPCSimulation,
    execute_point,
)


ROOT = Path(__file__).resolve().parents[2]

REMOVED_LEGACY_PATHS = (
    ROOT / "software" / "src" / "mrpc_sim" / "transient2d.py",
    ROOT / "software" / "src" / "mrpc_sim" / "runner2d.py",
    ROOT / "software" / "src" / "mrpc_sim" / "potential_plotting.py",
    ROOT / "software" / "src" / "mrpc_sim" / "plotting.py",
    ROOT / "software" / "src" / "mrpc_sim" / "io.py",
    ROOT / "software" / "tests" / "test_transient2d.py",
    ROOT / "software" / "orchestration" / "check_physics_fast_ci.py",
)


def _small_cfg() -> dict:
    cfg = deepcopy(load_shared_default_config())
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


def _point(cfg: dict, *, point_id: str = "lowR_cos_aligned_disk", rate: float | None = None) -> WorldRPCSpec:
    return WorldRPCSpec(
        cfg=cfg,
        point_id=point_id,
        label=point_id,
        rho_ohm_cm=float(cfg["electrical"]["rho_low_ohm_cm"]),
        rate_hz_cm2=(
            float(cfg["avalanche"]["rate_cosmic_Hz_cm2"])
            if rate is None
            else float(rate)
        ),
        layout="aligned",
        spacer_shape="disk",
    )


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
    spec = _point(cfg)
    result = SlowRPCSimulation(spec).run_transient(
        end_time_s=0.003,
        checkpoints=[0.0, 0.001, 0.003],
        recording_policy=RecordingPolicy.full_state_history(),
    )

    assert result.V.shape == (result.model.N,)
    assert result.times_s[0] == 0.0
    assert result.times_s[-1] == 0.003
    assert sorted(result.snapshots) == [0.0, 0.001, 0.003]
    assert result.potential_history_V.shape[0] == len(result.times_s)
    assert not hasattr(result, "gap_effective_fields_V_m")
    assert not hasattr(result, "gap_current_density_A_cm2")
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
    point = _point(cfg)
    result = execute_point(point, FixedTimeStop(0.003))

    assert result.completed
    assert result.supersteps >= 1
    assert result.V.shape == (result.model.N,)
    assert result.potential_history_V is None
    with pytest.raises(ValueError, match="potential history was not recorded"):
        temporal_history_dataframe(result)


def test_recording_policy_can_retain_full_V_history_only_when_requested():
    cfg = _small_cfg()
    point = _point(cfg)
    policy = RecordingPolicy.full_state_history(snapshot_times_s=(0.001, 0.003))
    result = execute_point(point, FixedTimeStop(0.003), recording_policy=policy)

    assert result.potential_history_V is not None
    assert result.potential_history_V.shape == (len(result.times_s), result.model.N)
    assert not hasattr(result, "gap_effective_fields_V_m")
    assert not hasattr(result, "gap_current_density_A_cm2")
    assert not hasattr(result, "stationary_residual_inf_A")
    assert sorted(result.snapshots) == [0.001, 0.003]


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
    spec = _point(cfg)
    result = SlowRPCSimulation(spec).run_transient(
        end_time_s=0.001,
        checkpoints=[0.0, 0.001],
        recording_policy=RecordingPolicy.final_only(snapshot_times_s=(0.0, 0.001)),
    )
    before = result.V.copy()
    comparison = compare_gap_fields(result.model, result.snapshots[0.0], result.model, result.V)
    assert comparison.delta_E_kVcm.shape == result.model.blocked_columns.shape
    assert np.array_equal(result.V, before)


def test_removed_alternate_paths_stay_removed():
    for path in REMOVED_LEGACY_PATHS:
        assert not path.exists(), path


def test_simulation_package_has_no_plotting_dependency():
    sim_root = ROOT / "software" / "src" / "mrpc_sim"
    for path in sim_root.rglob("*.py"):
        imports = _imported_modules(path)
        assert not any(
            module == "matplotlib" or module.startswith("matplotlib.")
            for module in imports
        ), path


def test_simulation_core_has_no_analysis_dependency():
    sim_root = ROOT / "software" / "src" / "mrpc_sim"
    for path in sim_root.rglob("*.py"):
        imports = _imported_modules(path)
        assert not any(
            module == "mrpc_analysis" or module.startswith("mrpc_analysis.")
            for module in imports
        ), path
        if path.name in {"simulation.py", "eqs_solver.py", "spatial_model_2d.py"}:
            assert not any(
                module == "pandas" or module.startswith("pandas.")
                for module in imports
            ), path


def test_canonical_simulation_does_not_depend_on_legacy_runner_facade():
    imports = _imported_modules(
        ROOT
        / "software"
        / "src"
        / "mrpc_sim"
        / "stage1_run"
        / "step_2_eqs_evolution"
        / "simulation.py"
    )
    assert "runner" not in imports
    assert "mrpc_sim.runner" not in imports
    assert not any(module.endswith("operating_points") for module in imports)


def test_production_modules_do_not_depend_on_2d_compatibility_runner():
    sim_root = ROOT / "software" / "src" / "mrpc_sim"
    for path in sim_root.rglob("*.py"):
        imports = _imported_modules(path)
        assert "runner2d_nodal_adaptive" not in imports, path
        assert "mrpc_sim_legacy.frontends.two_d_nodal" not in imports, path


def test_study_scripts_cannot_bypass_canonical_simulation_facade():
    studies = ROOT / "legacy" / "studies"
    for path in studies.glob("*.py"):
        imports = _imported_modules(path)
        text = path.read_text(encoding="utf-8")
        assert "mrpc_sim.runner" not in imports, path
        assert "mrpc_sim.stage1_run.step_2_eqs_evolution.spatial_model_2d" not in text, path
        assert "mrpc_sim_legacy.frontends.two_d_nodal" not in text, path
        assert "RPC2DNodalTemporal(" not in text, path
        assert ".implicit_step(" not in text, path


def test_validation_scripts_cannot_touch_production_solver_internals():
    """Inspect nested analyzers; distinguish benchmark algebra from evolution."""
    validations = ROOT / "software" / "src" / "mrpc_analysis" / "specific"
    paths = sorted(validations.rglob("*.py"))
    benchmark = validations / "disk_spacer_mesh_scaling" / "analyze.py"
    assert benchmark in paths, "nested analysis package was not discovered"
    forbidden_imports = {
        "mrpc_sim.stage1_run.step_2_eqs_evolution.spatial_model_2d",
        "mrpc_sim.stage1_run.step_2_eqs_evolution.spatial_model_3d",
        "mrpc_sim.stage1_run.step_2_eqs_evolution.eqs_solver",
        "mrpc_sim_legacy.frontends.two_d_nodal",
        "scipy.sparse.linalg",
    }
    forbidden_calls = {
        "RPC2DNodalTemporal",
        "RPC3DNodalTemporal",
        "implicit_step",
        "implicit_step_report",
        "_implicit_step",
        "run_transient",
        "solve_stationary",
        "execute_point",
    }
    for path in paths:
        imports = _imported_modules(path)
        forbidden = forbidden_imports
        if path == benchmark:
            # This explicitly designated performance study benchmarks sparse
            # algebra on an assembled passive system, not a stored trajectory.
            forbidden = forbidden - {"scipy.sparse.linalg"}
        violations = {
            module for module in imports
            if any(module == prefix or module.startswith(prefix + ".")
                   for prefix in forbidden)
        }
        assert not violations, (path, sorted(violations))

        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                name = (node.func.attr if isinstance(node.func, ast.Attribute)
                        else node.func.id if isinstance(node.func, ast.Name)
                        else None)
                assert name not in forbidden_calls, (path, node.lineno, name)
