from pathlib import Path
import shutil

from mrpc_sim.shared import resources
from mrpc_sim.shared.config import load_config
from mrpc_sim.storage.timing_log import simulation_code_digest


def test_installed_config_root_and_input_digest(tmp_path, monkeypatch):
    checkout = resources.project_configs_root()
    package = tmp_path / "lib/site-packages/mrpc_sim"
    fake_module = package / "shared/resources.py"
    fake_module.parent.mkdir(parents=True)
    fake_module.write_text("# installed package fixture\n")
    bundled = package / "_resources/configs"
    shutil.copytree(checkout / "shared", bundled / "shared")
    monkeypatch.setattr(resources, "__file__", str(fake_module))
    assert resources.project_configs_root() == bundled
    assert load_config(bundled / "shared/physical/defaults/default.json")["geometry"]
