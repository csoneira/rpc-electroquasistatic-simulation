from __future__ import annotations

import ast
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
LAUNCHER = ROOT / "software" / "orchestration" / "run_proposal.py"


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

    assert "mrpc_sim.proposal.run" in imports
    assert "mrpc_sim.proposal.plan" in imports
    assert not any(module == "mrpc_analysis" or module.startswith("mrpc_analysis.") for module in imports)

    forbidden = {
        "pandas",
        "matplotlib",
        "matplotlib.pyplot",
        "mrpc_analysis.shared.metrics",
        "mrpc_analysis.shared.comparisons",
        "mrpc_analysis.shared.validation",
        "mrpc_analysis.shared.store",
    }
    assert not (imports & forbidden)

    text = LAUNCHER.read_text(encoding="utf-8")
    assert "execute_proposal_to_store" in text
    assert "load_stored_region" not in text
