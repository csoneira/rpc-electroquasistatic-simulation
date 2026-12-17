from mrpc_sim.stage1_run.step_1_deposition.charge_closures import (
    configured_charge_closure_spec,
    get_charge_closure_spec,
    load_charge_closure_registry,
)


def test_builtin_charge_closures_have_controlled_metadata():
    registry = load_charge_closure_registry()
    assert "lippmann_riegler_qEg_lut" in registry
    assert "alice_250um_empirical" in registry
    assert "normalized_logistic" not in registry
    assert "tabulated" not in registry
    assert registry["tabulated_absolute_field"].field_coordinate == "absolute |E| in V/m"

    riegler = registry["lippmann_riegler_qEg_lut"]
    assert riegler.category == "literature_simulation_digitization"
    assert riegler.source.endswith(
        "data/simulations/lippmann_riegler_2004_nima_517_54/README.md"
    )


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


def test_abbrescia_anchor_is_a_provenance_named_tabulated_closure():
    cfg = {
        "rate_loading": {
            "deposited_charge_model": "abbrescia_2024_alice_std_anchor",
            "reference_charge": {"source": "fixed_pC", "value_pC": 45.09170281583245},
        }
    }
    spec = configured_charge_closure_spec(cfg)
    assert spec.closure_id == "abbrescia_2024_alice_std_anchor"
    assert spec.implementation_model == "tabulated_qEg_lut"


def test_lookup_is_explicit():
    alice = get_charge_closure_spec("alice_250um_empirical")
    assert alice.gap_support_mm == (0.25,)
