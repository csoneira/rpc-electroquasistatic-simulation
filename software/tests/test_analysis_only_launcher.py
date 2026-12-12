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


def test_common_only_analysis_keeps_common_outputs_and_does_not_resolve_hook(tmp_path, monkeypatch, capsys):
    import importlib.util
    import json
    import sys
    from types import SimpleNamespace

    spec = importlib.util.spec_from_file_location("analysis_launcher_common_only", LAUNCHER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    run = tmp_path / "run"
    run.mkdir()
    marker = run / "region_manifest.json"
    original = json.dumps({
        "proposal_id": "selected_mesh",
        "stop_policy": {"type": "FixedTimeStop", "end_time_s": 10.0},
        "fixed_experiments": {"middle": {"computational_dimension": "3D"}},
        "post_analysis": {"ALL": {"script": "missing_full_campaign.py"}},
    })
    marker.write_text(original)
    calls = []

    def derive(directory, *, allow_changed_simulation_inputs):
        assert directory == run
        assert allow_changed_simulation_inputs is False
        calls.append("derive")
        return (run / "derived",)

    def closure(directory):
        assert directory == run
        calls.append("closure")
        return None, run / "closure.csv"

    def load(directory, *, require_complete, load_history, load_snapshots):
        assert directory == run
        assert require_complete is True
        assert load_history is False and load_snapshots is False
        calls.append("load")
        return SimpleNamespace(manifest=json.loads(marker.read_text()))

    def summary(region):
        calls.append("summary")
        return ({"point_id": "middle", "end_time_s": 10.0},)

    def maps(region, output):
        assert output == run / "analysis" / "mesh"
        calls.append("maps")
        return ()

    def forbidden(*args, **kwargs):
        raise AssertionError("common-only must not resolve or launch a campaign hook")

    monkeypatch.setattr(module, "derive_proposal_run_outputs", derive)
    monkeypatch.setattr(module, "write_charge_closure_report", closure)
    monkeypatch.setattr(module, "load_stored_region", load)
    monkeypatch.setattr(module, "summarize_stored_region", summary)
    monkeypatch.setattr(module, "write_region_mesh_maps", maps)
    monkeypatch.setattr(module, "_proposal_analysis_scripts", forbidden)
    monkeypatch.setattr(module.subprocess, "run", forbidden)
    monkeypatch.setattr(sys, "argv", [str(LAUNCHER), str(run), "--common-only"])
    module.main()

    assert calls == ["derive", "closure", "load", "summary", "maps"]
    out = run / "analysis" / "final-state"
    assert json.loads((out / "summary.json").read_text()) == [
        {"point_id": "middle", "end_time_s": 10.0}
    ]
    assert (out / "summary.csv").read_text().splitlines() == [
        "point_id,end_time_s", "middle,10.0",
    ]
    assert marker.read_text() == original
    assert "common-only requested" in capsys.readouterr().out

    # Without the explicit option the default still resolves its declared
    # specific hook; there is no silent fallback to common-only.
    import pytest
    monkeypatch.setattr(sys, "argv", [str(LAUNCHER), str(run)])
    with pytest.raises(AssertionError, match="must not resolve"):
        module.main()
