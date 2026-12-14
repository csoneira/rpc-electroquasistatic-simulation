"""In-tree PEP 517 backend: delegate to setuptools and bundle canonical inputs."""
from pathlib import Path
from shutil import copytree

# Expose the standard setuptools hooks, including PEP 660 editable builds.
from setuptools.build_meta import (
    build_editable,
    build_sdist,
    build_wheel,
    get_requires_for_build_editable,
    get_requires_for_build_sdist,
    get_requires_for_build_wheel,
    prepare_metadata_for_build_editable,
    prepare_metadata_for_build_wheel,
)
from setuptools.command.build_py import build_py


class BuildWithScientificInputs(build_py):
    def run(self):
        super().run()
        source = Path(__file__).resolve().parents[2] / "configs"
        target = Path(self.build_lib) / "mrpc_sim" / "_resources" / "configs"
        copytree(source, target, dirs_exist_ok=True)

