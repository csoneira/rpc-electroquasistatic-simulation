"""Retired normalized deposition API must not return to active source/config."""
import ast
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def test_active_deposition_has_no_nominal_field_coordinate():
    obsolete = {
        "E0_V_m", "dcharge_dratio_C", "dcurrent_density_dratio_A_cm2",
        "dcurrent_dratio_A_per_source", "deposited_charge_derivative_C_per_ratio",
        "current_density_derivative_A_cm2_per_ratio",
    }
    source = ROOT / "software/src"
    deposition = source / "mrpc_sim/stage1_run/step_1_deposition"
    for path in source.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            name = None
            if isinstance(node, ast.Attribute):
                name = node.attr
            elif isinstance(node, ast.Name):
                name = node.id
            elif isinstance(node, ast.keyword):
                name = node.arg
            elif isinstance(node, ast.arg):
                name = node.arg
            elif isinstance(node, ast.alias):
                name = node.name.rsplit(".", 1)[-1]
            assert name not in obsolete, (path, name)
            if path.is_relative_to(deposition):
                assert name not in {"E0", "E_over_E0"}, (path, name)

    def visit(value, path):
        if isinstance(value, dict):
            assert value.get("deposited_charge_model") != "tabulated", path
            assert "E_over_E0" not in value, path
            for child in value.values():
                visit(child, path)
        elif isinstance(value, list):
            for child in value:
                visit(child, path)

    for path in (ROOT / "configs").rglob("*.json"):
        visit(json.loads(path.read_text(encoding="utf-8")), path)
