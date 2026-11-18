from __future__ import annotations

import ast
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
LAUNCHER = ROOT / "software" / "orchestration" / "analyze_proposal.py"
ANALYSIS_MODULE = ROOT / "software" / "src" / "mrpc_analysis" / "shared" / "region_summary.py"


def _imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            modules.add(node.module)
    return modules


def test_phase_space_analysis_launcher_cannot_run_simulation():
    imports = _imports(LAUNCHER)
    assert "mrpc_analysis.shared.store" in imports
    assert "mrpc_analysis.shared.region_summary" in imports
    assert not any(module == "mrpc_sim" or module.startswith("mrpc_sim.") for module in imports)

    text = LAUNCHER.read_text(encoding="utf-8")
    assert "load_stored_region" in text
    assert "execute_point" not in text
    assert "execute_region" not in text
    assert "execute_scan_plan_to_store" not in text
    assert "SlowRPCSimulation" not in text


def test_region_summary_is_downstream_only():
    imports = _imports(ANALYSIS_MODULE)
    assert not any(module == "mrpc_sim" or module.startswith("mrpc_sim.") for module in imports)
