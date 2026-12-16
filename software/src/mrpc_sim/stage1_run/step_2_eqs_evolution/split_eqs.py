"""Opt-in split-voltage reference solver for fixed-setpoint EQS.

Preserve V = reference + correction without assembling their sum for edge
currents or gap fields. The sparse Newton Jacobian is still float64; strict
edge-based physical balance rejects unsuccessful solves. This is a reference
API, not an automatic replacement for the adaptive campaign driver.
"""
from __future__ import annotations

from dataclasses import dataclass
from uuid import uuid4

import numpy as np
from scipy.sparse import coo_matrix, triu
from scipy.sparse.csgraph import connected_components

from .eqs_solver import (
    _floating_charge_constraints, _unconstrained_floating_membership,
    _check_local_stationary_modes, _augment_charge_constraints, StationarySolveError,
)
from .linear_solver import solve_sparse_system


@dataclass(frozen=True)
class SplitVoltageState:
    reference_V: np.ndarray
    correction_V: np.ndarray

    def __post_init__(self):
        ref = np.array(self.reference_V, dtype=float, copy=True)
        corr = np.array(self.correction_V, dtype=float, copy=True)
        if (ref.ndim != 1 or corr.shape != ref.shape
                or not np.all(np.isfinite(ref)) or not np.all(np.isfinite(corr))):
            raise ValueError("split voltage requires matching finite vectors")
        ref.setflags(write=False)
        corr.setflags(write=False)
        object.__setattr__(self, "reference_V", ref)
        object.__setattr__(self, "correction_V", corr)

    @classmethod
    def from_reference(cls, reference_V):
        return cls(reference_V, np.zeros_like(reference_V, dtype=float))

    def rounded_potential_V(self):
        """Lossy export for visualization only; not a restart or current state."""
        return self.reference_V + self.correction_V

    @classmethod
    def from_stored(cls, stored):
        """Read a complete split pair and verify its lossy companion array."""
        names = {"potential_reference_V", "potential_correction_V"}
        present = names & set(stored.keys())
        if not present:
            return None
        if present != names:
            raise ValueError("stored split potential is incomplete")
        state = cls(stored["potential_reference_V"], stored["potential_correction_V"])
        if not np.array_equal(state.rounded_potential_V(), stored["potential_V"]):
            raise ValueError("stored split potential disagrees with rounded companion")
        return state

    def difference(self, upper, lower):
        ref = self.reference_V.astype(np.longdouble)
        corr = self.correction_V.astype(np.longdouble)
        return (ref[upper] - ref[lower]) + (corr[upper] - corr[lower])


def interpolate_split_states(low, high, fraction):
    """Interpolate corrections separately, retaining the shared reference.

    For different references, preserve the extended-precision rounding
    remainder of their weighted mean. This is a seed, not a solved state.
    """
    if not np.isfinite(fraction) or not 0 <= fraction <= 1:
        raise ValueError("split interpolation fraction must be in [0, 1]")
    if low.reference_V.shape != high.reference_V.shape:
        raise ValueError("split seed shapes differ")
    f = np.longdouble(fraction)
    a, b = low.reference_V.astype(np.longdouble), high.reference_V.astype(np.longdouble)
    weighted_ref = a + f * (b - a)
    ref = weighted_ref.astype(float)
    corr = (weighted_ref - ref.astype(np.longdouble)
            + (1-f)*low.correction_V.astype(np.longdouble)
            + f*high.correction_V.astype(np.longdouble))
    return SplitVoltageState(ref, corr)


def split_linear_controls(block=None):
    """Validate Newton linear solver settings; active Jacobians need not be SPD."""
    defaults = dict(method="direct", preconditioner="none", rtol=1e-8, atol=0.,
                    maxiter=None, restart=40, fallback_to_direct=True)
    block = {} if block is None else block
    if not isinstance(block, dict) or set(block) - defaults.keys():
        raise ValueError("invalid split_newton linear_solver settings")
    out = {**defaults, **block}
    if out["method"] not in {"direct", "gmres"}:
        raise ValueError("split_newton linear_solver method must be direct or gmres")
    if out["preconditioner"] not in {"none", "identity", "jacobi", "ilu", "amg"}:
        raise ValueError("invalid split_newton linear_solver preconditioner")
    if out["method"] == "direct" and out["preconditioner"] not in {"none", "identity"}:
        raise ValueError("split_newton direct solver does not use a preconditioner")
    for key in ("rtol", "atol"):
        if isinstance(out[key], bool):
            raise ValueError(f"invalid split_newton linear_solver {key}")
        out[key] = float(out[key])
        if not np.isfinite(out[key]) or out[key] < 0 or (key == "rtol" and out[key] == 0):
            raise ValueError(f"invalid split_newton linear_solver {key}")
    for key in ("maxiter", "restart"):
        if key == "maxiter" and out[key] is None:
            continue
        if isinstance(out[key], bool) or not isinstance(out[key], (int, np.integer)) or out[key] <= 0:
            raise ValueError(f"invalid split_newton linear_solver {key}")
        out[key] = int(out[key])
    if not isinstance(out["fallback_to_direct"], bool):
        raise ValueError("split_newton linear_solver fallback_to_direct must be boolean")
    return out


def split_newton_controls(settings):
    """Resolve explicit split-solver controls without changing legacy defaults."""
    defaults = dict(current_atol_A=1e-18, current_rtol=1e-8,
                    voltage_atol_V=1e-8, max_iter=40, max_line_search=16,
                    linear_solver=None)
    block = settings.get("split_newton", {})
    if not isinstance(block, dict) or set(block) - defaults.keys():
        raise ValueError("invalid split_newton settings")
    out = {**defaults, **block}
    for key in ("current_atol_A", "current_rtol", "voltage_atol_V"):
        if isinstance(out[key], bool):
            raise ValueError(f"invalid split_newton {key}")
        out[key] = float(out[key])
        if not np.isfinite(out[key]) or out[key] <= 0 or (key == "current_rtol" and out[key] >= 1):
            raise ValueError(f"invalid split_newton {key}")
    for key in ("max_iter", "max_line_search"):
        if isinstance(out[key], bool) or not isinstance(out[key], (int, np.integer)) or out[key] <= 0:
            raise ValueError(f"invalid split_newton {key}")
        out[key] = int(out[key])
    out["linear_solver"] = split_linear_controls(out["linear_solver"])
    return out


def _equipotential_reference_coordinates(model, voltage, min_conductance_S, fixed_V):
    """Select coordinates and participating nodes; never modify conductances."""
    if not np.isfinite(min_conductance_S) or min_conductance_S <= 0:
        raise ValueError("split reference conductance threshold must be finite and positive")
    fixed_V = np.asarray(fixed_V, dtype=float)
    if (voltage.shape != (model.N,) or fixed_V.shape != model.fixed_idx.shape
            or not np.array_equal(voltage[model.fixed_idx], fixed_V)):
        raise ValueError("split reference requires a compatible voltage with fixed terminals")
    edges = triu(model.G, k=1, format="coo")
    keep = -edges.data >= min_conductance_S
    u, v = edges.row[keep], edges.col[keep]
    graph = coo_matrix((np.ones(len(u)), (u, v)), shape=edges.shape)
    _, labels = connected_components(graph, directed=False)
    _, representatives = np.unique(labels, return_index=True)
    reference = voltage[representatives].copy()
    prescribed = {}
    for group, value in zip(labels[model.fixed_idx], fixed_V):
        if prescribed.setdefault(group, value) != value:
            raise ValueError("split reference would group unequal prescribed voltages")
        reference[group] = value
    return reference[labels], np.unique(np.r_[u, v])


def equipotential_reference_state(model, voltage, min_conductance_S):
    """Choose flat reference coordinates on highly conductive components.

    Retain the supplied voltage in the correction, and solve with all of the
    original finite conductances. A component containing unequal prescribed
    voltages cannot use a flat reference.
    """
    voltage = np.asarray(voltage, dtype=float)
    reference, _ = _equipotential_reference_coordinates(
        model, voltage, min_conductance_S, model.fixed_V,
    )
    state = SplitVoltageState(reference, voltage - reference)
    if not np.array_equal(state.rounded_potential_V(), voltage):
        raise ValueError("split reference cannot represent the supplied initial voltage exactly")
    return state


def rebase_split_reference(model, state, min_conductance_S, *, fixed_V):
    """Restore flat conductive coordinates after an ideal HV event.

    The rounded potential selects coordinates only. Transfer the stored
    two components in extended precision; never replace the state with
    a rounded potential. Nodes outside selected conductive components
    retain both original components. Fixed values describe the new event
    setpoints, which need not have been committed to the model yet.

    A float64 correction may lose precision in the transfer. The caller
    must independently certify the realized capacitive jump before using
    this state. This is not a physical equipotential constraint.
    """
    rounded = state.rounded_potential_V()
    if (not np.array_equal(state.reference_V[model.fixed_idx], fixed_V)
            or np.any(state.correction_V[model.fixed_idx])):
        raise ValueError("split reference transfer requires prescribed fixed values")
    flat, nodes = _equipotential_reference_coordinates(
        model, rounded, min_conductance_S, fixed_V,
    )
    if not len(nodes):
        return state
    reference = state.reference_V.copy()
    reference[nodes] = flat[nodes]
    correction = state.correction_V.copy()
    correction[nodes] = (
        (state.reference_V[nodes].astype(np.longdouble)
         - reference[nodes].astype(np.longdouble))
        + state.correction_V[nodes].astype(np.longdouble)
    ).astype(float)
    transferred = SplitVoltageState(reference, correction)
    if not np.array_equal(transferred.rounded_potential_V(), rounded):
        raise RuntimeError("split reference transfer changed the rounded potential companion")
    return transferred


@dataclass(frozen=True)
class SplitEQSResult:
    state: SplitVoltageState
    iterations: int
    conductive_current_A: np.ndarray
    displacement_current_A: np.ndarray
    deposition_current_A: np.ndarray
    reaction_A: np.ndarray
    free_residual_inf_A: float
    max_normalized_current_error: float
    linear_iterations: int
    linear_direct_fallbacks: int
    max_linear_relative_residual: float | None

    def timing_details(self) -> dict[str, object]:
        """Diagnostics for this completed advance, not an accepted superstep."""
        details = {
            "nonlinear_iterations": self.iterations,
            "nonlinear_krylov_iterations": self.linear_iterations,
            "nonlinear_direct_fallbacks": self.linear_direct_fallbacks,
            "split_free_residual_inf_A": self.free_residual_inf_A,
            "split_max_normalized_current_error": self.max_normalized_current_error,
        }
        if self.max_linear_relative_residual is not None:
            details.update(
                nonlinear_linear_relative_residual=self.max_linear_relative_residual,
                nonlinear_linear_residual_measured=True,
            )
        return details


@dataclass(frozen=True)
class ContinuationAttempt:
    time_s: float
    status: str
    iterations: int | None
    residual_inf_A: float | None
    locally_unanchored_components: int = 0


@dataclass(frozen=True)
class StationaryContinuationResult:
    stationary: SplitEQSResult
    continuation_steps: int
    continuation_time_s: float
    history: tuple[ContinuationAttempt, ...] = ()


class StationaryContinuationError(RuntimeError):
    """Bounded transient continuation did not establish a stationary root."""

    def __init__(self, reason, steps, dt, *, history=()):
        self.continuation_steps = steps
        self.continuation_time_s = steps * dt
        self.history = tuple(history)
        super().__init__(f"{reason}; steps={steps}, continuation_time_s={steps*dt:.9g}")


class _EdgeGraph:
    def __init__(self, matrix):
        edges = triu(matrix, k=1, format="coo")
        if np.any(edges.data > 0) or not np.all(np.isfinite(edges.data)):
            raise ValueError("split EQS requires a finite graph Laplacian")
        keep = edges.data < 0
        self.u, self.v = edges.row[keep], edges.col[keep]
        self.weights = np.asarray(-edges.data[keep], dtype=np.longdouble)
        self.n = matrix.shape[0]

    def drops(self, state):
        return state.difference(self.u, self.v)

    def balance(self, drops):
        current = self.weights * drops
        net = np.zeros(self.n, dtype=np.longdouble)
        scale = np.zeros_like(net)
        np.add.at(net, self.u, current)
        np.add.at(net, self.v, -current)
        np.add.at(scale, self.u, np.abs(current))
        np.add.at(scale, self.v, np.abs(current))
        return net, scale


class SplitEQSSolver:
    """Reference Newton solver retaining small voltage corrections.

    Supply a reference satisfying the prescribed voltages, ideally with
    nearly equipotential high-conductivity regions already constant.
    Keep the returned split state between steps. Fixed HV is required;
    ideal HV jumps and adaptive driver/persistence are not supported here.

    experimental_local_action opts this solver instance into native matched
    zero-spread F–A evaluation for Newton iterations and line searches.
    Structural kernels and the independent stationary residual diagnostic
    retain the historical evaluator. Alternatively, experimental_delta_mode
    selects one of the three matched planar 3D delta execution paths.
    This comparison interface requires an explicit deposition_time_s on
    each step/stationary solve, and unique per-evaluation trial IDs.
    No persisted configuration is changed.
    """

    def __init__(self, model, *, experimental_local_action=False,
                 experimental_delta_mode=None):
        if not isinstance(experimental_local_action, bool):
            raise ValueError("experimental_local_action must be boolean")
        if experimental_local_action and experimental_delta_mode is not None:
            raise ValueError("choose either local action or delta execution mode")
        self.model = model
        self._local_action = None
        self._delta_execution = None
        self._delta_mode = experimental_delta_mode
        if experimental_delta_mode is not None:
            from mrpc_sim.stage1_run.step_1_deposition.delta_execution import (
                DeltaExecution, MODES,
            )
            if experimental_delta_mode not in MODES:
                raise ValueError("unknown experimental delta mode")
            self._delta_execution = DeltaExecution(model)
            self._delta_id = uuid4().hex
            self._delta_evaluations = 0
        if experimental_local_action:
            from mrpc_sim.stage1_run.step_1_deposition.step_05_mandatory_local_eqs_output import (
                LocalEQSOutputBinding,
            )
            self._local_action = LocalEQSOutputBinding(model)
        self.g = _EdgeGraph(model.G)
        self.c = _EdgeGraph(model.C)
        self.fixed = np.asarray(model.fixed_idx, dtype=int)
        self.free = np.asarray(model.free_idx, dtype=int)
        self.fixed_V = np.asarray(model.fixed_V, dtype=float).copy()
        self.geometry = model.deposition_geometry

    def _validate(self, state):
        if not isinstance(state, SplitVoltageState) or state.reference_V.shape != (self.model.N,):
            raise ValueError("state must be a compatible SplitVoltageState")
        if (not np.array_equal(self.model.fixed_V, self.fixed_V)
                or not np.array_equal(state.reference_V[self.fixed], self.fixed_V)
                or np.any(state.correction_V[self.fixed] != 0)):
            raise ValueError("split EQS requires unchanged prescribed voltages")

    def fields(self, state):
        self._validate(state)
        g = self.geometry
        return np.asarray(state.difference(g.upper_nodes, g.lower_nodes) / self.model.gap,
                          dtype=float)

    def _deposition(self, state, structural_polarity=None):
        return self.model.deposition_from_gap_fields(
            self.fields(state), structural_polarity=structural_polarity,
        )

    def stationary_residual_inf_A(self, state):
        conductive, _ = self.g.balance(self.g.drops(state))
        residual = conductive - self._deposition(state).current_A
        return float(np.max(np.abs(residual[self.free]), initial=0.0))

    def solve_stationary(self, seed, **kwargs):
        return self._solve(seed, dt=None, **kwargs)

    def continue_stationary(self, seed, *, dt_s, max_steps, **kwargs):
        """Explicit bounded backward-Euler continuation through a flat closure.

        Attempt the ordinary stationary solve first. Only the classified local
        loss of a source Jacobian mode triggers continuation. The user chooses
        the time step and step budget; no artificial conductance or gauge is
        introduced. A stationary Newton solve with a current certificate is
        still required at the end. This does not prove a unique global root.
        """
        if self._delta_execution is not None:
            raise ValueError("three-mode delta continuation is not yet supported; use explicit timed steps")
        dt_s = float(dt_s)
        if (not np.isfinite(dt_s) or dt_s <= 0 or isinstance(max_steps, bool)
                or not isinstance(max_steps, (int, np.integer)) or max_steps < 1):
            raise ValueError("continuation requires a positive finite timestep and integer step budget")
        state = seed
        history = []
        for steps in range(max_steps + 1):
            try:
                stationary = self.solve_stationary(state, **kwargs)
                history.append(ContinuationAttempt(
                    steps * dt_s, "stationary_certified", stationary.iterations,
                    stationary.free_residual_inf_A,
                ))
                return StationaryContinuationResult(stationary, steps, steps * dt_s, tuple(history))
            except StationarySolveError as error:
                history.append(ContinuationAttempt(
                    steps * dt_s, error.reason, error.iteration, error.residual_inf_A,
                    error.locally_unanchored_components,
                ))
                if not error.locally_unanchored_components:
                    raise StationaryContinuationError(
                        f"stationary continuation numerical failure: {error}",
                        steps, dt_s, history=history,
                    ) from error
                if steps == max_steps:
                    raise StationaryContinuationError(
                        "stationary continuation exhausted its step budget", steps, dt_s,
                        history=history,
                    ) from error
                previous_failure = error
            except RuntimeError as error:
                raise StationaryContinuationError(
                    f"stationary continuation numerical failure: {error}",
                    steps, dt_s, history=history,
                ) from error
            try:
                step = self.step(state, dt_s, **kwargs)
            except RuntimeError as error:
                raise StationaryContinuationError(
                    f"stationary continuation transient advance failed: {error}",
                    steps, dt_s, history=history,
                ) from error
            history.append(ContinuationAttempt(
                (steps + 1) * dt_s, "transient_advanced", step.iterations,
                step.free_residual_inf_A,
            ))
            if np.array_equal(step.state.correction_V, state.correction_V):
                raise StationaryContinuationError(
                    "stationary continuation stagnated on a locally unanchored branch",
                    steps + 1, dt_s, history=history,
                ) from previous_failure
            state = step.state

    def step(self, old, dt, **kwargs):
        if not np.isfinite(dt) or dt <= 0.0:
            raise ValueError("split EQS timestep must be finite and positive")
        return self._solve(old, dt=float(dt), **kwargs)

    def _solve(self, old, *, dt, current_atol_A=1e-18, current_rtol=1e-8,
               voltage_atol_V=1e-8, max_iter=40, max_line_search=16, linear_solver=None,
               deposition_time_s=None):
        self._validate(old)
        if self._delta_execution is not None:
            if (deposition_time_s is None or isinstance(deposition_time_s,(bool,np.bool_))
                    or not np.isscalar(deposition_time_s)):
                raise ValueError("delta execution requires explicit deposition_time_s")
            deposition_time_s = float(deposition_time_s)
            if not np.isfinite(deposition_time_s) or deposition_time_s<0:
                raise ValueError("deposition_time_s must be finite and nonnegative")
        linear_controls = split_linear_controls(linear_solver)
        if (not np.isfinite(current_atol_A) or current_atol_A <= 0
                or not np.isfinite(current_rtol) or not 0 < current_rtol < 1
                or not np.isfinite(voltage_atol_V) or voltage_atol_V <= 0
                or max_iter <= 0 or max_line_search <= 0):
            raise ValueError("invalid split EQS solver controls")
        model = self.model
        free = self.free
        constraints = membership = None
        base = model.Gff
        if dt is None:
            passive = (getattr(model, "flux_Hz_cm2", None) == 0
                       or model.cfg.get("rate_loading", {}).get("deposited_charge_model") == "zero")
            kernels = () if passive else tuple(
                self._deposition(old, polarity).kernel for polarity in (-1, 1)
            )
            constraints = _floating_charge_constraints(model, kernels)
            membership = _unconstrained_floating_membership(model, constraints)
        else:
            base = base + model.Cff / dt

        def evaluate(state, *, with_jacobian):
            if self._delta_execution is not None:
                self._validate(state)
                self._delta_evaluations += 1
                dep = self._delta_execution.evaluate(
                    state, mode=self._delta_mode, time_s=deposition_time_s,
                    state_id=f"split-{self._delta_id}-{self._delta_evaluations}",
                    state_kind="trial", with_jacobian=with_jacobian)
            elif self._local_action is None:
                dep = self._deposition(state)
            else:
                self._validate(state)
                dep = self._local_action.evaluate_action(state, with_jacobian=with_jacobian)
            cond, scale = self.g.balance(self.g.drops(state))
            disp = np.zeros_like(cond)
            if dt is not None:
                # The reference is identical in both states. Difference the
                # corrections before evaluating capacitive edge drops.
                change = state.correction_V.astype(np.longdouble) - old.correction_V.astype(np.longdouble)
                disp, cap_scale = self.c.balance((change[self.c.u] - change[self.c.v]) / dt)
                scale += cap_scale
            residual = cond + disp - dep.current_A
            scale += np.abs(dep.current_A)
            if not np.all(np.isfinite(residual)) or not np.all(np.isfinite(scale)):
                raise RuntimeError("split EQS encountered a nonfinite physical current or scale")
            local_limit = current_atol_A + current_rtol * scale[free]
            local_error = np.max(np.abs(residual[free]) / local_limit, initial=0.0)
            terminal_scale = np.sum(scale[self.fixed])
            global_limit = current_atol_A + current_rtol * terminal_scale
            global_error = abs(np.sum(residual[self.fixed])) / global_limit
            error = float(max(local_error, global_error))
            return dep, cond, disp, residual, error

        def charge_error(state):
            if constraints is None:
                return np.empty(0)
            return constraints[1] @ (old.correction_V[free] - state.correction_V[free])

        state = old
        linear_iterations = 0
        linear_fallbacks = 0
        max_linear_residual = None
        for iteration in range(1, max_iter + 1):
            dep, cond, disp, residual, error = evaluate(state, with_jacobian=True)
            jac = (model.deposition_residual_jacobian(dep)
                   if self._local_action is None and self._delta_execution is None
                   else dep.residual_jacobian_S)
            _check_local_stationary_modes(membership, jac, residual[free], iteration)
            rhs = -np.asarray(residual[free], dtype=float)
            matrix = base + jac
            charge_rhs = charge_error(state)
            if constraints is not None:
                matrix, rhs = _augment_charge_constraints(matrix, rhs, constraints, charge_rhs)
            if free.size:
                linear_report = solve_sparse_system(matrix, rhs, **linear_controls)
                delta = linear_report.solution[:free.size]
                linear_iterations += linear_report.iterations
                linear_fallbacks += int(linear_report.fallback_used)
                residual_rel = linear_report.relative_residual
                max_linear_residual = (residual_rel if max_linear_residual is None
                                       else max(max_linear_residual, residual_rel))
            else:
                delta = np.empty(0)
            if (error <= 1.0 and np.max(np.abs(delta), initial=0.0) <= voltage_atol_V
                    and np.max(np.abs(charge_rhs), initial=0.0) <= voltage_atol_V):
                return SplitEQSResult(
                    state, iteration, cond, disp, np.asarray(dep.current_A), residual,
                    float(np.max(np.abs(residual[free]), initial=0.0)), error,
                    linear_iterations, linear_fallbacks, max_linear_residual,
                )
            # Use a fixed physical-current merit scale for the line search.
            # The scale-dependent acceptance certificate is checked separately.
            merit = np.max(np.abs(residual[free]), initial=0.0)
            for k in range(max_line_search):
                correction = state.correction_V.copy()
                correction[free] += (0.5**k) * delta
                trial = SplitVoltageState(state.reference_V, correction)
                trial_eval = evaluate(trial, with_jacobian=False)
                trial_merit = np.max(np.abs(trial_eval[3][free]), initial=0.0)
                if (trial_merit <= merit
                        and np.max(np.abs(charge_error(trial)), initial=0.0)
                        <= max(voltage_atol_V, np.max(np.abs(charge_rhs), initial=0.0))):
                    if np.array_equal(trial.correction_V, state.correction_V):
                        raise RuntimeError(
                            f"split EQS stagnated before physical current balance; normalized error={error:.6g}"
                        )
                    state = trial
                    break
            else:
                raise RuntimeError(f"split EQS line search failed; normalized current error={error:.6g}")
        raise RuntimeError(f"split EQS did not converge; normalized current error={error:.6g}")
