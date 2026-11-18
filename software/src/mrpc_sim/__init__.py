"""MRPC electroquasistatic simulation package.

Production simulation stages, proposal execution, and persistence are exposed
through their named subpackages.
"""

from mrpc_sim.shared.config import load_config

__all__ = ["load_config"]
