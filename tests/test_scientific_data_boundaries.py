from __future__ import annotations

import ast
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SIM_ROOT = ROOT / "src" / "mrpc_sim"
ANALYSIS_ROOT = ROOT / "src" / "mrpc_analysis"
DATA_ROOT = ROOT / "data"


def _imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            modules.add(node.module)
    return modules


def _assignment_names(node: ast.Assign | ast.AnnAssign) -> set[str]:
    targets = node.targets if isinstance(node, ast.Assign) else [node.target]
    names: set[str] = set()
    for target in targets:
        for child in ast.walk(target):
            if isinstance(child, ast.Name):
                names.add(child.id.lower())
    return names


def _contains_substantial_numeric_literal(value: ast.AST) -> bool:
    for node in ast.walk(value):
        if isinstance(node, (ast.List, ast.Tuple)) and len(node.elts) >= 6:
            if all(
                isinstance(item, ast.Constant)
                and isinstance(item.value, (int, float))
                and not isinstance(item.value, bool)
                for item in node.elts
            ):
                return True
    return False


def test_simulation_cannot_import_external_evidence_or_validation_code():
    forbidden_modules = {
        "mrpc_analysis.external_data",
        "scripts.validation",
    }
    for path in SIM_ROOT.glob("*.py"):
        imports = _imports(path)
        assert not any(
            module == forbidden or module.startswith(forbidden + ".")
            for module in imports
            for forbidden in forbidden_modules
        ), path


def test_simulation_cannot_resolve_experimental_or_reference_data_paths():
    forbidden_fragments = ("data/experimental", "data/reference")
    for path in SIM_ROOT.glob("*.py"):
        source = path.read_text(encoding="utf-8")
        assert not any(fragment in source for fragment in forbidden_fragments), path


def test_external_data_loader_is_analysis_only():
    imports = _imports(ANALYSIS_ROOT / "external_data.py")
    assert not any(
        module == "mrpc_sim" or module.startswith("mrpc_sim.")
        for module in imports
    )


def test_production_modules_do_not_embed_named_published_data_arrays():
    evidence_tokens = ("digitized", "experimental", "published", "reference_points")
    for path in SIM_ROOT.glob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if not isinstance(node, (ast.Assign, ast.AnnAssign)):
                continue
            names = _assignment_names(node)
            if not any(token in name for name in names for token in evidence_tokens):
                continue
            value = node.value
            assert not _contains_substantial_numeric_literal(value), (path, names)


def test_scientific_data_tree_has_only_declared_categories_and_files():
    assert {path.name for path in DATA_ROOT.iterdir() if path.is_dir()} == {
        "experimental",
        "reference",
        "physics_inputs",
    }
    expected_classification = {
        "experimental": "experimental",
        "reference": "reference",
        "physics_inputs": "physics_input",
    }
    for category, classification in expected_classification.items():
        for source in (DATA_ROOT / category).iterdir():
            if not source.is_dir():
                continue
            metadata = json.loads((source / "metadata.json").read_text(encoding="utf-8"))
            assert metadata["classification"] == classification, source
            assert metadata["datasets"], source
            for dataset in metadata["datasets"].values():
                assert (source / dataset["file"]).is_file(), (source, dataset)


def test_builtin_production_charge_tables_use_physics_input_paths():
    config = json.loads(
        (ROOT / "configs" / "test_physics_charge_models.json").read_text(
            encoding="utf-8"
        )
    )
    alice = config["rate_loading"]["alice_250um_empirical"]
    assert alice == {"dataset": "alice_250um_empirical/charge_curve.csv"}

    lut_source = (SIM_ROOT / "lippmann_riegler_lut.py").read_text(encoding="utf-8")
    assert '"data/physics_inputs/lippmann_riegler_qE/source_curves.csv"' in lut_source
