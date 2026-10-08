from mrpc_sim.charge_closures import (
    configured_charge_closure_spec,
    get_charge_closure_spec,
    load_charge_closure_registry,
)


def test_builtin_charge_closures_have_controlled_metadata():
    registry = load_charge_closure_registry()
    assert "lippmann_riegler_qEg_lut" in registry
    assert "alice_250um_empirical" in registry
    assert "normalized_logistic" in registry

    logistic = registry["normalized_logistic"]
    assert logistic.category == "legacy_toy"
    assert logistic.status == "legacy_not_recommended"

    riegler = registry["lippmann_riegler_qEg_lut"]
    assert riegler.category == "literature_simulation_digitization"
    assert riegler.source.endswith("LIPPMANN_RIEGLER_FIG11A_REFERENCE.md")


def test_configuration_resolves_to_same_implementation_during_migration():
    cfg = {
        "rate_loading": {
            "deposited_charge_model": "constant",
            "reference_charge": {"source": "fixed_pC", "value_pC": 2.0},
        }
    }
    spec = configured_charge_closure_spec(cfg)
    assert spec.closure_id == "constant"
    assert spec.implementation_model == "constant"


def test_lookup_is_explicit():
    alice = get_charge_closure_spec("alice_250um_empirical")
    assert alice.gap_support_mm == (0.25,)
