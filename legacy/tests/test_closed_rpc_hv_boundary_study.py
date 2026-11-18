from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "legacy/studies"))

from compare_closed_rpc_hv_boundary import build_pair, prepare_config


def test_closed_rpc_pair_has_no_spacers_and_only_changes_hv_feed():
    cfg = prepare_config(ROOT / "legacy/configs/studies/closed_rpc_hv_boundary/closed_rpc_hv_boundary_study.json")
    pair, mesh = build_pair(cfg, case="lowR_hi")
    direct = pair["fixed_electrodes"].model
    routed = pair["routed_source"].model

    assert direct.n_gaps == routed.n_gaps == 1
    assert tuple(region.region_id for region in direct.world.regions) == tuple(
        region.region_id for region in routed.world.regions
    )
    assert np.array_equal(direct.material_id_elem, routed.material_id_elem)
    assert not np.any(direct.spacer_elem)
    assert not np.any(routed.spacer_elem)
    inside = (
        (direct.x >= direct.detector_x_min_m - 1e-15)
        & (direct.x <= direct.detector_x_max_m + 1e-15)
    )
    assert not np.any(direct.blocked_columns[:, inside])
    assert not np.any(routed.blocked_columns[:, inside])
    assert np.array_equal(direct.x, routed.x)
    assert np.array_equal(direct.z, routed.z)
    assert np.array_equal(direct.x, mesh[0])
    assert direct.fixed_idx.size > 2
    assert routed.fixed_idx.size == 2
    assert direct.rho == routed.rho
    assert direct.flux_Hz_cm2 == routed.flux_Hz_cm2
    assert direct.gap == routed.gap
    assert direct.glass_t == routed.glass_t
