from types import SimpleNamespace

import numpy as np
import pytest

from mrpc_sim.stage0_setup.world import WorldDefinitionError, register_terminal_id
from mrpc_sim.stage1_run.step_2_eqs_evolution.passive_dc import laplacian
from mrpc_sim.stage1_run.step_2_eqs_evolution.terminal_reactions import TerminalReactionRecorder


def test_equal_voltage_terminals_keep_separate_currents_and_history():
    matrix = laplacian(3, np.array([0, 1]), np.array([2, 2]), np.array([1., 2.]))
    model = SimpleNamespace(N=3, fixed_idx=np.array([0, 1, 2]), C=matrix, G=matrix,
                            _flux_Hz_cm2=0., _nominal_fixed_V=np.array([10., 10., 0.]),
                            fixed_terminal_ids=("branch_a", "branch_b", "return"))
    recorder = TerminalReactionRecorder(model)
    reaction, dep = recorder.stationary_terms(model._nominal_fixed_V)
    np.testing.assert_array_equal(reaction - dep, [-30, 10, 20])
    recorder.append(1., reaction)
    arrays = recorder.arrays()
    np.testing.assert_array_equal(arrays["terminal_id"], ["return", "branch_a", "branch_b"])
    restored = TerminalReactionRecorder(model)
    restored.restore(arrays, [1.])
    np.testing.assert_array_equal(restored.arrays()["terminal_charge_C"], [[-30, 10, 20]])
    model.fixed_terminal_ids = ("other", "branch_b", "return")
    with pytest.raises(ValueError, match="identifiers"):
        TerminalReactionRecorder(model).restore(arrays, [1.])


def test_overlapping_distinct_terminal_labels_rejected():
    ids = {}
    register_terminal_id(ids, 2, {"terminal_id": "left"})
    register_terminal_id(ids, 2, {})
    with pytest.raises(WorldDefinitionError, match="conflicting terminal IDs"):
        register_terminal_id(ids, 2, {"terminal_id": "right"})


def test_legacy_reaction_aggregates_all_independent_hv_terminals():
    from mrpc_analysis.shared.electrode_currents import backward_euler_reaction
    matrix = laplacian(3, np.array([0, 1]), np.array([2, 2]), np.array([1., 2.]))
    model = SimpleNamespace(N=3, fixed_idx=np.array([0, 1, 2]), free_idx=np.array([], dtype=int),
                            C=matrix, G=matrix, _nominal_fixed_V=np.array([10., 10., 0.]),
                            fixed_terminal_ids=("branch_a", "branch_b", "return"),
                            deposition_result=lambda _: SimpleNamespace(current_A=np.zeros(3)))
    v = model._nominal_fixed_V
    result = backward_euler_reaction(model, v, v, 1.)
    assert result["I_plus_A"] == 30.
    assert result["I_minus_A"] == -30.
    np.testing.assert_array_equal(result["terminal_reaction_A"], [-30., 10., 20.])
