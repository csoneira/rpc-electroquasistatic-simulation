"""Resolve canonical configuration inputs in a checkout or installed wheel."""
from pathlib import Path


def project_configs_root():
    here = Path(__file__).resolve()
    checkout = here.parents[4] / "configs"
    bundled = here.parents[1] / "_resources" / "configs"
    for candidate in (bundled, checkout):
        if (candidate / "shared" / "physical" / "materials.json").is_file():
            return candidate
    raise FileNotFoundError("MRPC scientific configuration resources are missing")
