"""The simulation fingerprint tracks inputs, not interpreter artifacts."""
from mrpc_sim.storage.timing_log import simulation_code_digest


def test_source_digest_ignores_runtime_artifacts_and_tracks_inputs(tmp_path):
    inputs = {
        "software/src/mrpc_sim/example.py": "x = 1\n",
        "software/orchestration/run_proposal.py": "# launcher\n",
        "configs/shared/charge_closures/catalog.json": "{}",
        "configs/shared/charge_closures/charge.csv": "q\n1\n",
        "configs/shared/physical/materials.json": "{}",
        "pyproject.toml": "[project]\n",
    }
    for name, value in inputs.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value, encoding="utf-8")
    initial = simulation_code_digest(tmp_path)
    for name in (
        "software/src/mrpc_sim/__pycache__/example.cpython-311.pyc",
        "software/src/mrpc_sim/example.py~",
        "software/src/mrpc_sim/.cache/generated.py",
        "configs/shared/charge_closures/notes.txt",
    ):
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"runtime artifact")
    assert simulation_code_digest(tmp_path) == initial
    for name, original in inputs.items():
        path = tmp_path / name
        path.write_text(original + "\n# edit", encoding="utf-8")
        assert simulation_code_digest(tmp_path) != initial
        path.write_text(original, encoding="utf-8")
        assert simulation_code_digest(tmp_path) == initial
