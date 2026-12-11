"""Inheritance metadata must describe the exact sources used by planning."""
import hashlib
import json
from pathlib import Path

import pytest

from mrpc_sim.shared.config import load_config, load_config_with_sources, load_config_pair_with_sources
from mrpc_sim.proposal import plan as planning
from mrpc_sim.proposal.run import _region_manifest
from test_configuration_integrity import ROOT


def _write(path, value):
    path.write_text(json.dumps(value), encoding="utf-8")
    return path


def test_source_chain_tracks_exact_bytes_and_variable_replacement(tmp_path):
    base = _write(tmp_path / "base.json", {
        "geometry": {"gap_mm": None, "array": [1, 2]},
        "_variables": {"gap": "geometry.gap_mm"},
    })
    middle = _write(tmp_path / "middle.json", {
        "_extends": "base.json", "geometry": {"array": [3]},
    })
    leaf = _write(tmp_path / "leaf.json", {
        "_extends": "middle.json", "_variables": {},
    })
    resolved, sources = load_config_with_sources(leaf)
    assert resolved == load_config(leaf) == {"geometry": {"gap_mm": None, "array": [3]}, "_variables": {}}
    assert [row["path"] for row in sources] == [str(p) for p in (base, middle, leaf)]
    assert [row["sha256"] for row in sources] == [
        hashlib.sha256(p.read_bytes()).hexdigest() for p in (base, middle, leaf)]
    assert [row["declares_variables"] for row in sources] == [True, False, True]
    base.write_text(base.read_text() + "\n")
    again, changed = load_config_with_sources(leaf)
    assert again == resolved
    assert changed[0]["sha256"] != sources[0]["sha256"]
    assert changed[1:] == sources[1:]


def test_pair_provenance_keeps_declarations_outside_point_configuration(tmp_path):
    physical = _write(tmp_path / "physical.json", {
        "geometry": {"gap_mm": None}, "_variables": {"gap": "geometry.gap_mm"},
    })
    computational = _write(tmp_path / "computational.json", {
        "temporal2d": {"adaptive_time": {"dt_max_s": None}},
        "_variables": {"dt": "temporal2d.adaptive_time.dt_max_s"},
    })
    cfg, raw_computational, provenance = load_config_pair_with_sources(physical, computational)
    assert "_variables" not in cfg
    assert raw_computational["_variables"] == {"dt": "temporal2d.adaptive_time.dt_max_s"}
    assert provenance["physical"]["variable_targets"] == {"gap": "geometry.gap_mm"}
    assert provenance["computational"]["variable_targets"] == raw_computational["_variables"]
    assert provenance["physical"]["sources"][0]["path"] == str(physical)


def test_provenance_loader_preserves_cycle_detection(tmp_path):
    a = _write(tmp_path / "a.json", {"_extends": "b.json"})
    _write(tmp_path / "b.json", {"_extends": "a.json"})
    with pytest.raises(ValueError, match="cyclic configuration inheritance"):
        load_config_with_sources(a)


def test_region_manifest_records_setup_sources_and_variable_targets():
    with pytest.warns(RuntimeWarning, match="single-gap table anchor"):
        plan = planning.build_proposal_plan(ROOT, "abbrescia_alice_direct_electrode")
    manifest = _region_manifest(plan, revision="test", code_digest="test")
    assert manifest["abstract_experiments"]
    for entry in manifest["abstract_experiments"].values():
        for domain in ("physical", "computational"):
            trace = entry["setup_inheritance"][domain]
            assert trace["sources"][-1]["path"] == entry[f"{domain}_setup"]
            assert len(trace["sources"]) >= 2
            for source in trace["sources"]:
                assert source["sha256"] == hashlib.sha256(Path(source["path"]).read_bytes()).hexdigest()
    for point in plan.region.points:
        fixed = manifest["fixed_experiments"][point.point_id]
        entry = manifest["abstract_experiments"][fixed["abstract_experiment_id"]]
        for domain in ("physical", "computational"):
            assert set(fixed[f"{domain}_variables"]) == set(entry["setup_inheritance"][domain]["variable_targets"])


def test_planning_rejects_changing_setup_sources(monkeypatch):
    original = planning.resolve_setup_configs
    count = 0

    def resolve(*args, **kwargs):
        nonlocal count
        result = original(*args, **kwargs)
        count += 1
        if count == 2:
            kwargs["setup_provenance"]["physical"]["sources"][0]["sha256"] = "changed"
        return result

    monkeypatch.setattr(planning, "resolve_setup_configs", resolve)
    with pytest.raises(ValueError, match="setup sources changed during planning"):
        planning.build_proposal_plan(ROOT, "abbrescia_alice_direct_electrode")
