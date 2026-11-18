from __future__ import annotations

"""Lookup for spatial simulation backends."""

from functools import lru_cache


@lru_cache(maxsize=None)
def backend_for_dimension(dimension: str):
    """Return the implementation for a fixed-experiment dimension.

    A requested dimension without an implementation fails during planning or
    execution, rather than silently running through a different-dimensional
    solver.
    """

    key = str(dimension).strip().upper()
    if key == "2D":
        from mrpc_sim.backends.backend_2d import TwoDBackend

        return TwoDBackend()
    if key == "3D":
        from mrpc_sim.backends.backend_3d import ThreeDBackend

        return ThreeDBackend()
    raise ValueError(
        f"simulation dimension {dimension!r} is not available; supported "
        "dimensions: 2D, 3D"
    )
