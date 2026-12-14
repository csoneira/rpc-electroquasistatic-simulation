"""Install the canonical scientific inputs alongside the Python package."""
from pathlib import Path
from shutil import copytree

from setuptools.command.build_py import build_py


class BuildWithScientificInputs(build_py):
    def run(self):
        super().run()
        source = Path(__file__).resolve().parents[2] / "configs"
        target = Path(self.build_lib) / "mrpc_sim" / "_resources" / "configs"
        copytree(source, target, dirs_exist_ok=True)

