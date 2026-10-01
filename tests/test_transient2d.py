from copy import deepcopy

import numpy as np

from mrpc_sim.config import load_config
from mrpc_sim.transient2d import (
    RPC2DTransient,
    build_transient2d_x_edges,
)


def _small_cfg():
    cfg = deepcopy(load_config("configs/default.json"))
    cfg["geometry"]["domain_mm"] = 8.0
    cfg["geometry"]["stagger_offsets_mm"] = [0.0, -2.0, 2.0]
    cfg["transient2d"]["mesh"].update(
        {
            "fine_dx_mm": 0.05,
            "medium_dx_mm": 0.2,
            "coarse_dx_mm": 1.0,
            "fine_halfwidth_mm": 0.4,
            "medium_halfwidth_mm": 1.0,
            "gap_dz_mm": 0.025,
            "glass_dz_mm": 0.07,
        }
    )
    cfg["transient2d"]["nonlinear_max_iter"] = 8
    cfg["transient2d"]["nonlinear_tolerance_V"] = 0.02
    return cfg


def test_transient2d_mesh_is_sparse_far_from_spacers():
    cfg = _small_cfg()
    edges = build_transient2d_x_edges(
        cfg,
        layout="aligned",
        spacer_shape="fishing_line",
    )
    centers = 0.5 * (edges[:-1] + edges[1:])
    dx_mm = np.diff(edges) * 1e3
    center_m = 0.5 * cfg["geometry"]["domain_mm"] * 1e-3
    near = np.abs(centers - center_m) < 0.4e-3
    far = np.abs(centers - center_m) > 1.5e-3
    assert dx_mm[near].max() <= 0.050001
    assert dx_mm[far].max() >= 0.99


def test_transient2d_initial_state_is_finite():
    cfg = _small_cfg()
    model = RPC2DTransient(
        cfg,
        layout="aligned",
        spacer_shape="fishing_line",
        rho_ohm_m=2.1e8,
        flux_hz_cm2=10000.0,
    )
    V = model.initial_state()
    assert V.shape == (model.N,)
    assert np.all(np.isfinite(V))
    assert 0.0 < V.min() < V.max() < model.V_HV


def test_transient2d_implicit_step_runs_same_full_model():
    cfg = _small_cfg()
    model = RPC2DTransient(
        cfg,
        layout="staggered",
        spacer_shape="disk",
        rho_ohm_m=2.1e8,
        flux_hz_cm2=10000.0,
    )
    V0 = model.initial_state()
    V1, info = model.implicit_step(V0, 0.01)
    assert np.all(np.isfinite(V1))
    assert info["iterations"] >= 1
    assert np.max(np.abs(V1 - V0)) > 0.0
    stats = model.active_field_statistics(V1)
    assert stats["mean_active_E_kVcm"] > 0.0
    assert stats["max_active_E_kVcm"] >= stats["min_active_E_kVcm"]
