from mrpc_analysis.shared.legacy_io import glass_charge_to_table, glass_current_to_table
from mrpc_sim.shared.config import load_shared_default_config
from mrpc_sim_legacy.operating_points import case_end_time
from mrpc_sim_legacy.reduced_order_1d.runner1d import run_case


def test_case_specific_equilibrium_times():
    cfg = load_shared_default_config()
    assert case_end_time(cfg, "lowR_cos") == 10000.0
    assert case_end_time(cfg, "highR_cos") == 50000.0
    assert case_end_time(cfg, "lowR_hi") == 300.0


def test_run_case_records_field_statistics_and_solved_snapshots():
    cfg = load_shared_default_config()
    result = run_case(cfg, "lowR_hi", "staggered", end_time_s=0.02)

    assert {
        "mean_active_E_kVcm",
        "median_active_E_kVcm",
        "std_active_E_kVcm",
    } <= set(result.history.columns)
    assert len(result.history) > 2
    assert sorted(result.snapshots) == [0.0, 0.01, 0.02]
    assert all(state.shape == result.V.shape for state in result.snapshots.values())

    charge = glass_charge_to_table(result)
    assert len(charge) == result.model.n_plates * 2 * result.model.nx
    assert {
        "plate",
        "face",
        "node_charge_C",
        "surface_charge_density_nC_cm2",
    } <= set(charge.columns)
    assert charge.surface_charge_density_nC_cm2.notna().all()

    current = glass_current_to_table(result)
    assert len(current) == result.model.n_plates * result.model.nx
    assert {
        "plate",
        "Jx_lower_A_m2",
        "Jx_upper_A_m2",
        "Jz_A_m2",
    } <= set(current.columns)
    assert current[["Jx_lower_A_m2", "Jx_upper_A_m2", "Jz_A_m2"]].notna().all().all()
