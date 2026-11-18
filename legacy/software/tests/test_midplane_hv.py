from copy import deepcopy

import numpy as np

from mrpc_sim.shared.config import load_shared_default_config
from mrpc_sim_legacy.midplane_hv import (
    build_midplane_hv_model,
    intermediate_plate_midplanes_m,
)


def _cfg():
    cfg = load_shared_default_config()
    cfg = deepcopy(cfg)
    cfg.setdefault("boundary_conditions", {})[
        "intermediate_plate_midplane_hv"
    ] = {
        "enabled": True,
        "coverage": "full_width",
        "potential_rule": "nominal_ladder",
    }
    return cfg


def test_midplane_hv_mesh_contains_intermediate_plate_centers():
    cfg = _cfg()
    model = build_midplane_hv_model(
        cfg,
        rho_ohm_cm=1.3e12,
        rate_hz_cm2=0.0,
        layout="staggered",
        shape="disk",
    )
    mids = intermediate_plate_midplanes_m(cfg)
    assert len(model.midplane_sheet_rows) == cfg["geometry"]["n_gaps"] - 1
    for row, zmid in zip(model.midplane_sheet_rows, mids):
        assert np.isclose(model.z[row], zmid, atol=1e-12)


def test_midplane_hv_sheets_hold_nominal_voltage_ladder():
    cfg = _cfg()
    model = build_midplane_hv_model(
        cfg,
        rho_ohm_cm=1.3e12,
        rate_hz_cm2=0.0,
        layout="staggered",
        shape="disk",
    )
    assert model.midplane_sheet_potentials_V == [3000.0, 6000.0]

    V = model.initial_state()
    grid = model.potential_grid(V)
    for row, value in zip(
        model.midplane_sheet_rows,
        model.midplane_sheet_potentials_V,
    ):
        assert np.allclose(grid[row], value, rtol=0.0, atol=1e-8)

    # With no rate loading, the embedded sheets must not disturb the nominal
    # gas field: all unblocked columns remain at one nominal gap voltage.
    E = model.gap_effective_fields(V)
    active = ~model.blocked_columns
    assert np.allclose(np.abs(E[active]), model.E0, rtol=1e-9, atol=1e-3)


def test_midplane_hv_nodes_remain_fixed_after_high_rate_step():
    cfg = _cfg()
    model = build_midplane_hv_model(
        cfg,
        rho_ohm_cm=1.3e12,
        rate_hz_cm2=50000.0,
        layout="staggered",
        shape="disk",
    )
    V0 = model.initial_state()
    V1 = model.implicit_step(V0, 0.002)
    grid = model.potential_grid(V1)
    for row, value in zip(
        model.midplane_sheet_rows,
        model.midplane_sheet_potentials_V,
    ):
        assert np.allclose(grid[row], value, rtol=0.0, atol=1e-10)
