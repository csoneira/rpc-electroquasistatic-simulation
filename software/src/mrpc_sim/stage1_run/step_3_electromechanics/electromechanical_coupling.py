"""Reserved Step 3 interface for electromechanical feedback.

The production transient currently ends after Step 2. This module deliberately
contains no mechanics and is not imported by the solver loop; it marks the
future location for a coupled displacement/stress update without suggesting
that such feedback is active today.
"""

from __future__ import annotations

from typing import Any


class ElectromechanicalCoupling:
    """Idle extension point for a future Step 3 implementation."""

    status = "idle"

    def advance(self, *, world: Any, potential_V, dt_s: float, state: Any = None):
        """Return the unchanged state until a physical model is implemented.

        The production simulation does not call this method. Keeping the stub
        explicit prevents an accidental no-op from being mistaken for solved
        electromechanical behavior.
        """

        return state
