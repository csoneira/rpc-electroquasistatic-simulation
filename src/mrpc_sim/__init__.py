"""MRPC distributed-RC proof-of-concept simulation package."""

from .config import load_config
from .model import RPC1DVariableMesh
from .registry import ProjectRegistry, RegistryError, load_project_registry
from .runner import run_case, run_four_corners

__all__ = [
    "load_config",
    "ProjectRegistry",
    "RegistryError",
    "load_project_registry",
    "RPC1DVariableMesh",
    "run_case",
    "run_four_corners",
]
