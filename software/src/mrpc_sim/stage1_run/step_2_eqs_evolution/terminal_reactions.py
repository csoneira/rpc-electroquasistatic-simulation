"""Discrete terminal charge accounting for the accepted EQS trajectory.

Terminal groups use explicit WORLD terminal IDs when supplied and nominal
Dirichlet voltage as the legacy fallback. An ideal HV jump transfers charge.
"""
from __future__ import annotations

import numpy as np

from .split_eqs import SplitVoltageState


TERMINAL_ID_KEY = "terminal_id"
TERMINAL_HISTORY_KEYS = frozenset({
    "terminal_nominal_voltage_V", "terminal_charge_C", "terminal_mean_current_A",
})


class TerminalReactionOperator:
    """Evaluate crossing-edge currents for nominal Dirichlet voltage groups."""

    def __init__(self, model):
        self.model = model
        fixed = np.asarray(model.fixed_idx, dtype=int)
        self.fixed = fixed
        nominal = np.asarray(model._nominal_fixed_V, dtype=float)
        labels = getattr(model, "fixed_terminal_ids", (None,) * len(fixed))
        self.terminal_ids = None
        if not any(label is not None for label in labels):
            self.levels, self.groups = np.unique(nominal, return_inverse=True)
        else:
            group_voltages = {}
            keys = [(label is not None, label if label is not None else float(value))
                    for label, value in zip(labels, nominal)]
            for key, value in zip(keys, nominal):
                if group_voltages.setdefault(key, value) != value:
                    raise ValueError(f"terminal {key[1]!r} has unequal prescribed voltages")
            ordered = sorted(group_voltages, key=lambda key: (group_voltages[key], str(key)))
            lookup = {key: i for i, key in enumerate(ordered)}
            self.groups = np.array([lookup[key] for key in keys], dtype=int)
            self.levels = np.array([group_voltages[key] for key in ordered])
            self.terminal_ids = np.array([
                key[1] if key[0] else f"nominal_voltage:{key[1]:.17g}" for key in ordered
            ])
            if np.unique(self.terminal_ids).size != self.terminal_ids.size:
                raise ValueError("explicit terminal ID collides with an implicit voltage label")
        group_at_node = np.full(model.N, -1, dtype=int)
        group_at_node[fixed] = self.groups
        self.edges = {}
        for name in ("C", "G"):
            matrix = getattr(model, name)[fixed, :].tocoo()
            row_group = self.groups[matrix.row]
            # Edges internal to a terminal group cancel exactly. Keep each
            # crossing edge oriented from the terminal to its other endpoint.
            keep = (group_at_node[matrix.col] != row_group) & (matrix.data != 0)
            self.edges[name] = (
                fixed[matrix.row[keep]], matrix.col[keep],
                -np.asarray(matrix.data[keep], dtype=np.longdouble), row_group[keep],
            )

    def _sum(self, values, groups):
        result = np.zeros(len(self.levels), dtype=np.longdouble)
        np.add.at(result, groups, values)
        return result

    def _edge_sum(self, name, voltage, previous=None):
        u, v, weights, groups = self.edges[name]
        if isinstance(voltage, SplitVoltageState):
            if previous is None:
                drop = voltage.difference(u, v)
            else:
                ref = voltage.reference_V.astype(np.longdouble) - previous.reference_V
                corr = voltage.correction_V.astype(np.longdouble) - previous.correction_V
                drop = (ref[u] - ref[v]) + (corr[u] - corr[v])
        else:
            voltage = np.asarray(voltage, dtype=np.longdouble)
            if previous is not None:
                # Difference each node in time before differencing in space.
                # Subtracting two large edge drops can erase a small change
                # that is still representable in the stored nodal states.
                voltage = voltage - np.asarray(previous, dtype=np.longdouble)
            drop = voltage[u] - voltage[v]
        return self._sum(weights * drop, groups)

    def _deposition(self, voltage, current=None):
        model = self.model
        if current is None:
            if getattr(model, "_flux_Hz_cm2", None) == 0.0:
                return np.zeros(len(self.levels), dtype=np.longdouble)
            if isinstance(voltage, SplitVoltageState):
                geometry = getattr(model, "_deposition_geometry", None)
                if geometry is None:
                    geometry = model.deposition_geometry
                fields = np.asarray(voltage.difference(geometry.upper_nodes, geometry.lower_nodes)
                                    / model.gap, dtype=float)
                current = model.deposition_from_gap_fields(fields).current_A
            elif hasattr(model, "_local_deposition_current") and hasattr(model, "_local_deposition_terms"):
                current = model._local_deposition_current(model._local_deposition_terms(voltage))
            else:
                current = model.deposition_result(voltage).current_A
        return self._sum(np.asarray(current, dtype=np.longdouble)[self.fixed], self.groups)

    def stationary_terms(self, voltage, *, deposition_current_A=None):
        """Return grouped conductive and deposited currents (not displacement)."""
        return self._edge_sum("G", voltage), self._deposition(voltage, deposition_current_A)

    def backward_euler_terms(self, old, new, dt, *, deposition_current_A=None):
        """Return grouped conductive, displacement, and deposition currents."""
        if not np.isfinite(dt) or dt <= 0.0:
            raise ValueError("step duration must be finite and positive")
        conductive, deposited = self.stationary_terms(
            new, deposition_current_A=deposition_current_A
        )
        return conductive, self.impulse(old, new) / dt, deposited

    def impulse(self, old, new):
        return self._edge_sum("C", new, old)

class TerminalReactionRecorder(TerminalReactionOperator):
    """Retain the integrated reactions of the accepted simulation trajectory."""

    def __init__(self, model):
        super().__init__(model)
        self.charges = []
        self.currents = []

    def accepted_charge(self, old, midpoint, new, dt):
        """Integrate the two accepted backward-Euler half-step reactions."""
        if not np.isfinite(dt) or dt <= 0.0:
            raise ValueError("accepted step duration must be finite and positive")
        displacement = self.impulse(old, new)
        midpoint_reaction = self._edge_sum("G", midpoint) - self._deposition(midpoint)
        final_reaction = self._edge_sum("G", new) - self._deposition(new)
        return displacement + (dt / 2.0) * (midpoint_reaction + final_reaction)

    def append(self, dt, charge=None):
        if charge is None:
            if dt != 0.0:
                raise ValueError("accepted step is missing terminal charge")
            charge = np.zeros(len(self.levels))
        charge = np.asarray(charge, dtype=float)
        if charge.shape != self.levels.shape or not np.all(np.isfinite(charge)):
            raise ValueError("nonfinite or incompatible terminal charge")
        self.charges.append(charge.copy())
        self.currents.append(charge / dt if dt > 0 else np.full(len(self.levels), np.nan))

    def restore(self, history, dts):
        if not TERMINAL_HISTORY_KEYS <= history.keys():
            raise ValueError("checkpoint is missing terminal reaction history")
        ids = history.get(TERMINAL_ID_KEY)
        if (ids is None) != (self.terminal_ids is None) or (
            ids is not None and not np.array_equal(ids, self.terminal_ids)
        ):
            raise ValueError("checkpoint terminal identifiers are incompatible")
        levels = np.asarray(history["terminal_nominal_voltage_V"])
        charges = np.asarray(history["terminal_charge_C"], dtype=float)
        currents = np.asarray(history["terminal_mean_current_A"], dtype=float)
        dts = np.asarray(dts, dtype=float)
        expected = (len(dts), len(self.levels))
        if (not np.array_equal(levels, self.levels)
                or charges.shape != expected or currents.shape != expected
                or not np.all(np.isfinite(charges)) or not np.all(np.isfinite(dts))
                or np.any(dts < 0.0)):
            raise ValueError("checkpoint terminal reaction history is incompatible")
        positive = dts > 0.0
        if (not np.all(np.isnan(currents[~positive]))
                or not np.allclose(currents[positive], charges[positive] / dts[positive, None],
                                   rtol=1e-12, atol=0.0)):
            raise ValueError("checkpoint terminal charge and current are inconsistent")
        self.charges = [row.copy() for row in charges]
        self.currents = [row.copy() for row in currents]

    def arrays(self):
        return {
            **({TERMINAL_ID_KEY: self.terminal_ids.copy()} if self.terminal_ids is not None else {}),
            "terminal_nominal_voltage_V": self.levels.copy(),
            "terminal_charge_C": np.asarray(self.charges, dtype=float).reshape(-1, len(self.levels)),
            "terminal_mean_current_A": np.asarray(self.currents, dtype=float).reshape(-1, len(self.levels)),
        }
