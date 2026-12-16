"""All three exact-delta modes share mandatory F state identity validation."""
import numpy as np
import pytest

from mrpc_sim.stage1_run.step_1_deposition.delta_execution import DeltaExecution, MODES
from mrpc_sim.stage1_run.step_1_deposition.deposition_contracts import DepositionError
from test_planar_eqs_verification import planar_model


@pytest.fixture
def native_trial():
    model = planar_model("3D", 1, active=True)
    return DeltaExecution(model), model.initial_state()


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("override,message", [
    ({"time_s": -1.}, "time must be nonnegative"),
    ({"time_s": np.nan}, "time must be finite"),
    ({"time_s": np.inf}, "time must be finite"),
    ({"time_s": [0.]}, "time must be scalar"),
    ({"time_s": True}, "time must be real numeric"),
    ({"state_id": ""}, "state ID must be"),
    ({"state_id": " trial "}, "state ID must be"),
    ({"state_kind": "unknown"}, "state kind must be"),
    ({"state_kind": np.array(["accepted", "trial"])}, "state kind must be"),
])
def test_delta_modes_reject_invalid_state_declaration(native_trial, mode, override, message):
    binding, voltage = native_trial
    metadata = dict(time_s=0., state_id="trial", state_kind="trial")
    metadata.update(override)
    with pytest.raises(DepositionError, match=message):
        binding.evaluate(voltage, mode=mode, with_jacobian=False, **metadata)


@pytest.mark.parametrize("state_kind", ["accepted", "trial"])
def test_direct_valid_identity_preserves_snapshot_free_action(native_trial, state_kind, monkeypatch):
    binding, voltage = native_trial
    expected = binding._direct.evaluate_action(voltage, with_jacobian=False)

    def forbidden(*args, **kwargs):
        raise AssertionError("direct path constructed explicit F snapshot")

    monkeypatch.setattr(binding._direct._input, "capture", forbidden)
    monkeypatch.setattr(binding._planar._input, "capture", forbidden)
    actual = binding.evaluate(voltage, mode="delta_direct", time_s=0.,
                              state_id="zero-time", state_kind=state_kind,
                              with_jacobian=False)
    assert actual.physical_output is None
    assert actual.residual_jacobian_S is None
    np.testing.assert_array_equal(actual.current_A, expected.current_A)
