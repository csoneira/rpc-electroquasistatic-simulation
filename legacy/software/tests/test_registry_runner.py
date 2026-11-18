from mrpc_sim_legacy.midplane_hv import RPC2DNodalTemporalMidplaneHV
from mrpc_sim_legacy.registry.registry import ProjectRegistry
from mrpc_sim_legacy.registry.runner import build_case_point_model


def test_registry_case_builds_ordinary_and_midplane_hv_backends():
    registry = ProjectRegistry()
    points = registry.expand_case(
        "intermediate_electrode_charge_escape_comparison"
    )

    ordinary = next(
        p for p in points
        if p["detector_id"] == "reference_mrpc_3gap_staggered_disk"
        and p["parameters"]["rate_Hz_cm2"] == 50000.0
        and p["parameters"]["rho_ohm_cm"] == 1300000000000.0
    )
    embedded = next(
        p for p in points
        if p["detector_id"]
        == "reference_mrpc_3gap_staggered_disk_midplane_hv"
        and p["parameters"]["rate_Hz_cm2"] == 50000.0
        and p["parameters"]["rho_ohm_cm"] == 1300000000000.0
    )

    ordinary_model = build_case_point_model(ordinary, registry)
    embedded_model = build_case_point_model(embedded, registry)

    assert ordinary_model.n_gaps == embedded_model.n_gaps == 3
    assert ordinary_model.flux_Hz_cm2 == embedded_model.flux_Hz_cm2 == 50000.0
    assert not isinstance(ordinary_model, RPC2DNodalTemporalMidplaneHV)
    assert isinstance(embedded_model, RPC2DNodalTemporalMidplaneHV)
    assert embedded_model.midplane_sheet_potentials_V == [3000.0, 6000.0]

    # The registry environment is a physical case coordinate and must survive
    # the legacy-config bridge for both detector backends. This case deliberately
    # leaves p/T/gas identity unspecified; WORLD must preserve that as null,
    # rather than inventing atmospheric values.
    for model in (ordinary_model, embedded_model):
        environment = model.world.environment
        assert environment is not None
        assert environment.fill_state.temperature_K is None
        assert environment.state_for_region("rpc_gap_0").pressure_Pa is None
        assert environment.state_for_region("rpc_gap_0").gas_mixture.status == "unspecified"
