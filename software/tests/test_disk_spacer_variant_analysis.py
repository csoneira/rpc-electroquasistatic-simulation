from __future__ import annotations

import ast
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "legacy" / "free_scripts" / "analyze_disk_spacer_variants.py"


def _imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            modules.add(node.module)
    return modules


def test_disk_spacer_variant_analysis_consumes_persisted_results_only():
    imports = _imports(SCRIPT)

    assert "mrpc_analysis.general.store" in imports
    assert not any(module == "mrpc_sim" or module.startswith("mrpc_sim.") for module in imports)

    text = SCRIPT.read_text(encoding="utf-8")
    assert "load_stored_region" in text
    assert "execute_point" not in text
    assert "SlowRPCSimulation" not in text
