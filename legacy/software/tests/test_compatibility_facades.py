from pathlib import Path

from mrpc_sim_legacy.reduced_order_1d.mesh import (
    build_nonuniform_mesh as facade_build_nonuniform_mesh,
    build_uniform_mesh as facade_build_uniform_mesh,
)
from mrpc_sim_legacy.reduced_order_1d.mesh1d import build_nonuniform_mesh, build_uniform_mesh
from mrpc_sim_legacy.reduced_order_1d.model import RPC1DVariableMesh as FacadeRPC1DVariableMesh
from mrpc_sim_legacy.reduced_order_1d.model1d import RPC1DVariableMesh


ROOT = Path(__file__).resolve().parents[3]
REFERENCE_1D_MODULES = {
    "mesh.py",
    "mesh1d.py",
    "model.py",
    "model1d.py",
    "runner.py",
    "runner1d.py",
}


def test_generic_model_module_is_only_a_1d_compatibility_facade():
    assert FacadeRPC1DVariableMesh is RPC1DVariableMesh


def test_generic_mesh_module_is_only_a_1d_compatibility_facade():
    assert facade_build_nonuniform_mesh is build_nonuniform_mesh
    assert facade_build_uniform_mesh is build_uniform_mesh


def test_production_modules_do_not_import_1d_reference_or_facade_modules():
    sim_root = ROOT / "software" / "src" / "mrpc_sim"
    forbidden = (
        "from .mesh import",
        "from .mesh1d import",
        "from .model import",
        "from .model1d import",
        "from .runner import",
        "from .runner1d import",
    )
    for path in sim_root.glob("*.py"):
        if path.name in REFERENCE_1D_MODULES:
            continue
        text = path.read_text(encoding="utf-8")
        for marker in forbidden:
            assert marker not in text, (path, marker)
