"""Call-local capacitance solve results and boundary-operation work history."""
from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping

import numpy as np


@dataclass(frozen=True)
class CapacitanceSolveReport:
    solution_V: np.ndarray
    diagnostics: Mapping[str, object]

    def __post_init__(self):
        object.__setattr__(self, "diagnostics", MappingProxyType(dict(self.diagnostics)))


class CapacitanceSolveHistory:
    """Adapt explicit reports to the array-only physical refinement callback.

    Each instance belongs to one boundary operation. Only completed solves
    are recorded; a failed operation propagates its original exception.
    """

    def __init__(self, solve):
        self._solve = solve
        self._reports = []

    def __call__(self, rhs):
        report = self._solve(rhs)
        self._reports.append(dict(report.diagnostics))
        return report.solution_V

    def diagnostics(self):
        if not self._reports:
            return {}
        rows = [dict(row) for row in self._reports]
        # Preserve final-solve labels and legacy residual names. The explicit
        # history removes ambiguity about earlier solves and mixed methods.
        out = dict(rows[-1])
        out["capacitance_solves"] = rows
        out["capacitance_solve_count"] = len(rows)
        for key in ("capacitance_factorization_s", "capacitance_solve_s",
                    "capacitance_cg_iterations"):
            out[key] = sum(row.get(key, 0) for row in rows)
        out["capacitance_direct_fallback"] = any(
            row.get("capacitance_direct_fallback", False) for row in rows
        )
        for keys, target in (
            (("capacitance_relative_residual", "capacitance_linear_residual"),
             "capacitance_max_relative_residual"),
            (("capacitance_backward_error_inf",), "capacitance_max_backward_error_inf"),
        ):
            values = [row[key] for row in rows for key in keys if key in row]
            if values:
                out[target] = max(values)
        return out
