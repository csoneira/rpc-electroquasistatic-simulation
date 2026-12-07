from __future__ import annotations

"""Post-run reaction-current diagnostics at prescribed-potential electrodes.

These are analysis routines. They are not called by the time integrator and do
not contribute to the state update. They evaluate information from completed
potential states and the assembled model. No new physical source is introduced:
the detector evolves from

    C dV/dt + G V = I_dep

on the unconstrained degrees of freedom.  The functions in this module only
reconstruct the currents that an ideal external voltage source must provide in
order to enforce the existing Dirichlet electrode potentials.

With the sign convention used by the nodal EQS assembly, positive reported
reaction current means conventional current injected by the external source
into the simulated detector.
"""

import numpy as np

from mrpc_sim.shared.physics import EPS0
from mrpc_sim.stage1_run.step_2_eqs_evolution.passive_dc import laplacian_edge_balance
from mrpc_sim.stage1_run.step_2_eqs_evolution.terminal_reactions import TerminalReactionOperator
from mrpc_sim.stage1_run.step_2_eqs_evolution.split_eqs import SplitEQSSolver, SplitVoltageState


def terminal_groups(model):
    """Return return-side and HV-side nodes for the two-terminal RPC contract.

    Use nominal prescribed voltages so the groups remain identifiable when HV
    is switched off. Do not infer terminals from mesh row or index order.
    """
    nodes = np.asarray(model.fixed_idx, dtype=int)
    nominal = np.asarray(model._nominal_fixed_V, dtype=float)
    values = np.unique(nominal)
    if values.size != 2:
        raise ValueError("two-terminal current diagnostics require two nominal voltage levels")
    return nodes[nominal == values[0]], nodes[nominal == values[1]]


def backward_euler_reaction(model, V_old, V_new, dt_s: float) -> dict:
    """Return the full backward-Euler Dirichlet reaction-current balance.

    The discrete residual is

        R = C (V_new - V_old)/dt + G V_new - I_dep(V_new).

    Free rows are solved to zero by the EQS step.  The prescribed rows are the
    external-source reactions required to keep their potentials fixed.
    """

    dt_s = float(dt_s)
    if not np.isfinite(dt_s) or dt_s <= 0.0:
        raise ValueError("dt_s must be finite and positive")

    if isinstance(V_new, SplitVoltageState) or isinstance(V_old, SplitVoltageState):
        if not isinstance(V_new, SplitVoltageState) or not isinstance(V_old, SplitVoltageState):
            raise ValueError("both backward-Euler states must use the same representation")
        solver = SplitEQSSolver(model)
        solver._validate(V_new)
        if V_old.reference_V.shape != (model.N,):
            raise ValueError("old split state has incompatible shape")
        I_dep = model.deposition_from_gap_fields(solver.fields(V_new)).current_A
        ref_change = V_new.reference_V.astype(np.longdouble) - V_old.reference_V
        corr_change = V_new.correction_V.astype(np.longdouble) - V_old.correction_V
        I_disp = laplacian_edge_balance(model.C, ref_change, corr_change) / dt_s
        I_cond = laplacian_edge_balance(model.G, V_new.reference_V, V_new.correction_V)
    else:
        V_old = np.asarray(V_old, dtype=float)
        V_new = np.asarray(V_new, dtype=float)
        if V_old.shape != (model.N,) or V_new.shape != (model.N,):
            raise ValueError("V_old and V_new must be full nodal state vectors")
        I_dep = model.deposition_result(V_new).current_A
        # Form the temporal increment first to avoid cancellation of
        # large, nearly equal spatial voltage drops.
        change = V_new.astype(np.longdouble) - V_old.astype(np.longdouble)
        I_disp = laplacian_edge_balance(model.C, change) / dt_s
        I_cond = laplacian_edge_balance(model.G, V_new)
    residual = I_disp + I_cond - I_dep

    terminal_groups(model)  # This legacy API requires exactly two voltage levels.
    terminal = TerminalReactionOperator(model)
    cond, disp, dep = terminal.backward_euler_terms(
        V_old, V_new, dt_s, deposition_current_A=I_dep
    )
    reaction = cond + disp - dep
    low, high = np.unique(terminal.levels)
    minus, plus = terminal.levels == low, terminal.levels == high
    return {
        "terminal_nominal_voltage_V": terminal.levels.copy(),
        "terminal_reaction_A": np.asarray(reaction, dtype=float),
        **({"terminal_id": terminal.terminal_ids.copy()} if terminal.terminal_ids is not None else {}),
        "reaction_vector_A": np.asarray(residual, dtype=float),
        "displacement_vector_A": np.asarray(I_disp, dtype=float),
        "conductive_vector_A": np.asarray(I_cond, dtype=float),
        "deposition_vector_A": I_dep,
        "I_plus_A": float(reaction[plus].sum()),
        "I_minus_A": float(reaction[minus].sum()),
        "I_plus_cond_A": float(cond[plus].sum()),
        "I_minus_cond_A": float(cond[minus].sum()),
        "I_plus_disp_A": float(disp[plus].sum()),
        "I_minus_disp_A": float(disp[minus].sum()),
        "I_plus_dep_A": float(dep[plus].sum()),
        "I_minus_dep_A": float(dep[minus].sum()),
        "free_residual_max_A": float(
            np.max(np.abs(residual[model.free_idx]), initial=0.0)
        ),
        "global_residual_sum_A": float(np.sum(residual)),
    }


def _vertical_boundary_edge_coefficients(model, element_row: int, i: int):
    """Rebuild one vertical FV edge coefficient directly from materials."""

    adjacent = []
    if i > 0:
        adjacent.append((i - 1, 0.5 * model.dx[i - 1]))
    if i < model.nx - 1:
        adjacent.append((i, 0.5 * model.dx[i]))

    c_int = 0.0
    g_int = 0.0
    for ie, width in adjacent:
        c_int += EPS0 * model.epsr_elem[element_row, ie] * width
        g_int += model.sigma_elem[element_row, ie] * width

    c_edge = c_int * model.depth / model.dz[element_row]
    g_edge = g_int * model.depth / model.dz[element_row]
    return c_edge, g_edge


def direct_boundary_flux_reaction(model, V_old, V_new, dt_s: float) -> dict:
    """Independent top/bottom reaction from direct FV boundary-edge fluxes.

    This check does not use the eliminated reduced matrices or full matrix rows.
    It reconstructs each vertical boundary-edge coefficient from the material
    arrays and geometry used by the finite-volume assembly. Both ordinary
    full nodal vectors and split states are supported; split reference and
    correction drops are evaluated separately, including the deposition field.
    """

    dt_s = float(dt_s)
    if not np.isfinite(dt_s) or dt_s <= 0.0:
        raise ValueError("dt_s must be finite and positive")

    bottom, top = terminal_groups(model)
    if (not np.array_equal(bottom, np.arange(model.nx))
            or not np.array_equal(top, np.arange(model.N - model.nx, model.N))):
        raise ValueError("direct boundary flux check requires fully biased outer mesh rows")
    split_old = isinstance(V_old, SplitVoltageState)
    split_new = isinstance(V_new, SplitVoltageState)
    if split_old != split_new:
        raise ValueError("both boundary-flux states must use the same representation")

    def component_grids(state):
        components = ((state.reference_V, state.correction_V) if split_new
                      else (state,))
        grids = []
        for component in components:
            values = np.asarray(component, dtype=np.longdouble)
            if values.shape != (model.N,) or not np.all(np.isfinite(values)):
                raise ValueError("boundary-flux states must be finite full nodal vectors")
            grids.append(values.reshape(model.nz, model.nx))
        return tuple(grids)

    old_components = component_grids(V_old)
    new_components = component_grids(V_new)
    # Difference each component in time before differencing in space.
    # Do not recombine split nodal voltages, even in extended precision.
    changes = tuple(new - old for old, new in zip(old_components, new_components))
    if split_new:
        lower = np.asarray(model.lower_interface_rows, dtype=int)
        upper = np.asarray(model.upper_interface_rows, dtype=int)
        fields = sum(grid[upper] - grid[lower] for grid in new_components) / model.gap
        I_dep = model.deposition_from_gap_fields(np.asarray(fields, dtype=float)).current_A
    else:
        I_dep, _ = model.source_vector(V_new)
    I_dep_grid = np.asarray(I_dep).reshape(model.nz, model.nx)

    def sum_boundary(name: str) -> float:
        if name == "bottom":
            element_row = 0
            prescribed_row = 0
            interior_row = 1
        elif name == "top":
            element_row = model.nz - 2
            prescribed_row = model.nz - 1
            interior_row = model.nz - 2
        else:
            raise ValueError("boundary must be 'bottom' or 'top'")

        total = 0.0
        for i in range(model.nx):
            c_edge, g_edge = _vertical_boundary_edge_coefficients(
                model, element_row, i
            )
            dv_new = sum(grid[prescribed_row, i] - grid[interior_row, i]
                         for grid in new_components)
            dv_change = sum(grid[prescribed_row, i] - grid[interior_row, i]
                            for grid in changes)
            total += (
                c_edge * dv_change / dt_s
                + g_edge * dv_new
                - I_dep_grid[prescribed_row, i]
            )
        return float(total)

    return {
        "I_plus_A": sum_boundary("top"),
        "I_minus_A": sum_boundary("bottom"),
    }
