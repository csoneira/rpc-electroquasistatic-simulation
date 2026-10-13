"""MRPC electroquasistatic simulation package.

Use explicit submodules for simulation, campaign execution, persistence, and
physics components. The package root intentionally stays lightweight and does
not expose historical runner APIs as if they were canonical.
"""

from .config import load_config
from .registry import ProjectRegistry, RegistryError, load_project_registry

__all__ = [
    "load_config",
    "ProjectRegistry",
    "RegistryError",
    "load_project_registry",
]
