"""Mesh configuration keys and flags must not be silently ignored."""
import numpy as np
import pytest

from mrpc_sim.proposal import plan as planning
from mrpc_sim.stage0_setup.mesh_policy import effective_2d_mesh, validate_mesh_configuration
from mrpc_sim.stage1_run.step_2_eqs_evolution.simulation import build_model
from test_configuration_integrity import ROOT
from test_planar_eqs_verification import planar_spec


@pytest.mark.parametrize("dimension,key", [("2D", "x_coarse_dx_mmm"), ("3D", "dy_feature_mmm"),
                                          ("2D", "dy_mm"), ("3D", "z_gap_dz_mm")])
def test_model_rejects_unknown_mesh_keys(dimension, key):
    point = planar_spec(dimension, 1)
    point.cfg[f"temporal{dimension.lower()}"]["mesh"][key] = 1.0
    with pytest.raises(ValueError, match=key):
        build_model(point)


@pytest.mark.parametrize("key", ["refine_local_features", "preserve_material_interfaces"])
def test_3d_flags_are_not_string_truthiness(key):
    point = planar_spec("3D", 1)
    point.cfg["temporal3d"]["mesh"][key] = "false"
    with pytest.raises(ValueError, match=key):
        build_model(point)


@pytest.mark.parametrize("block,value,key", [
    ("mesh_by_shape", {"disk": {"x_coarse_dx_mmm": 1.0}}, "x_coarse_dx_mmm"),
    ("mesh_by_shape", {"disk": {"deposition_patch_rule": "fractional"}}, "deposition_patch_rule"),
    ("mesh_adaptation", {"enabled": "false"}, "enabled"),
    ("mesh_adaptation", {"spacing_mm": {"x_mim": 0.1}}, "x_mim"),
    ("material_averaging", {"enabled": "false"}, "enabled"),
    ("material_averaging", {"subcell_sample": 4}, "subcell_sample"),
])
def test_2d_auxiliary_mesh_controls(block, value, key):
    point = planar_spec("2D", 1)
    point.cfg["temporal2d"][block] = value
    with pytest.raises(ValueError, match=key):
        build_model(point)


def test_shape_spacing_override_changes_real_mesh_not_base_config():
    point = planar_spec("2D", 1)
    baseline = build_model(point)
    point.cfg["temporal2d"]["mesh_by_shape"] = {"disk": {"z_gap_dz_mm": 0.25}}
    resolved = effective_2d_mesh(point.cfg, "disk")
    assert resolved["z_gap_dz_mm"] == 0.25
    assert point.cfg["temporal2d"]["mesh"]["z_gap_dz_mm"] == 1.0
    model = build_model(point)
    assert len(model.z) > len(baseline.z)
    assert np.count_nonzero((model.z >= 2e-3 - 1e-12) & (model.z <= 3e-3 + 1e-12)) == 5
    np.testing.assert_array_equal(model.x, baseline.x)


def test_planning_rejects_bad_mesh_before_model_build(monkeypatch):
    original = planning.config_for_point

    def expand(*args, **kwargs):
        cfg = original(*args, **kwargs)
        cfg["temporal2d"]["mesh"]["x_fine_dx_mmm"] = 0.1
        return cfg

    monkeypatch.setattr(planning, "config_for_point", expand)
    with pytest.raises(ValueError, match=r"proposal .*point .*x_fine_dx_mmm"):
        planning.build_proposal_plan(ROOT, "abbrescia_alice_direct_electrode")


def test_unused_dimension_not_validated():
    point = planar_spec("2D", 1)
    point.cfg["temporal3d"]["mesh"]["unknown"] = 1
    assert validate_mesh_configuration(point.cfg, "2D") == point.cfg["temporal2d"]["mesh"]
