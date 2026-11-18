from __future__ import annotations

import ast
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SIM_ROOT = ROOT / "software" / "src" / "mrpc_sim"
ANALYSIS_ROOT = ROOT / "software" / "src" / "mrpc_analysis"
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
        "mrpc_analysis.shared.external_data",
        "scripts.validation",
    }
    for path in SIM_ROOT.rglob("*.py"):
        imports = _imports(path)
        assert not any(
            module == forbidden or module.startswith(forbidden + ".")
            for module in imports
            for forbidden in forbidden_modules
        ), path


def test_simulation_cannot_resolve_experimental_or_reference_data_paths():
    forbidden_fragments = (
        "data/measurements",
        "data/simulations",
    )
    for path in SIM_ROOT.rglob("*.py"):
        source = path.read_text(encoding="utf-8")
        assert not any(fragment in source for fragment in forbidden_fragments), path


def test_external_data_loader_is_analysis_only():
    imports = _imports(ANALYSIS_ROOT / "shared" / "external_data.py")
    assert not any(
        module == "mrpc_sim" or module.startswith("mrpc_sim.")
        for module in imports
    )


def test_production_modules_do_not_embed_named_published_data_arrays():
    evidence_tokens = ("digitized", "experimental", "published", "reference_points")
    for path in SIM_ROOT.rglob("*.py"):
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
        "measurements",
        "simulations",
    }
    allowed_classifications = {
        "measurements": {"experimental", "digitized_source"},
        "simulations": {"reference", "digitized_source"},
    }
    for category, classifications in allowed_classifications.items():
        for source in (DATA_ROOT / category).iterdir():
            if not source.is_dir():
                continue
            metadata = json.loads((source / "metadata.json").read_text(encoding="utf-8"))
            assert metadata["classification"] in classifications, source
            assert metadata["datasets"], source
            for dataset in metadata["datasets"].values():
                assert (source / dataset["file"]).is_file(), (source, dataset)


def test_builtin_production_charge_tables_use_prepared_config_inputs():
    config = json.loads(
        (
            ROOT
            / "software"
            / "tests"
            / "fixtures"
            / "configs"
            / "validation"
            / "physics"
            / "test_physics_charge_models.json"
        ).read_text(
            encoding="utf-8"
        )
    )
    assert "rate_loading" not in config
    closure_catalog = json.loads(
        (ROOT / "configs" / "shared" / "charge_closures" / "catalog.json").read_text(
            encoding="utf-8"
        )
    )
    alice = closure_catalog["charge_closures"]["alice_250um_empirical"]
    assert alice["table_file"] == "alice_250um_empirical.csv"
    expected_columns = [
        "gap_mm",
        "pressure_mbar",
        "field_kV_cm",
        "q_pC_per_gap",
    ]
    for closure_id in (
        "alice_250um_empirical",
        "lippmann_riegler_qEg_lut",
        "abbrescia_2024_alice_std_anchor",
    ):
        entry = closure_catalog["charge_closures"][closure_id]
        assert entry["implementation_model"] == "tabulated_qEg_lut"
        table = ROOT / "configs" / "shared" / "charge_closures" / entry["table_file"]
        assert table.read_text(encoding="utf-8").splitlines()[0].split(",") == expected_columns
    assert (
        ROOT
        / "data"
        / "measurements"
        / "akindinov_et_al_2004_nima_532_562"
        / "charge_curve.csv"
    ).is_file()

    lut_source = (
        SIM_ROOT / "stage1_run" / "step_1_deposition" / "rate_loading.py"
    ).read_text(encoding="utf-8")
    assert "_tabulated_qeg_lut_charge" in lut_source
    assert "field_kV_cm" in lut_source
    assert "pressure_mbar" in lut_source
    assert "gap_mm" in lut_source
    assert (
        ROOT
        / "data"
        / "simulations"
        / "lippmann_riegler_2004_nima_517_54"
        / "source_curves.csv"
    ).is_file()
