from __future__ import annotations

import ast
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
LAUNCHER = ROOT / "scripts" / "01_phase_space" / "run_phase_space_region.py"


def _imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            modules.add(node.module)
    return modules


def test_phase_space_launcher_is_execution_only():
    imports = _imports(LAUNCHER)

    assert "mrpc_sim.campaign" in imports
    assert "mrpc_sim.scan_region" in imports
    assert "mrpc_analysis.requirements" in imports

    forbidden = {
        "pandas",
        "matplotlib",
        "matplotlib.pyplot",
        "mrpc_analysis.metrics",
        "mrpc_analysis.comparisons",
        "mrpc_analysis.validation",
        "mrpc_analysis.store",
    }
    assert not (imports & forbidden)

    text = LAUNCHER.read_text(encoding="utf-8")
    assert "execute_scan_plan_to_store" in text
    assert "load_stored_region" not in text
