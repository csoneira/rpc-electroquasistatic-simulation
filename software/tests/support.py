"""Shared construction helpers for numerical solver tests."""

from __future__ import annotations

import numpy as np

from mrpc_sim.backends.backend_2d import TwoDBackend
from mrpc_sim.backends.two_d_types import DirectRPC2DSpec


def build_2d_model(
    x_nodes_m,
    z_nodes_m,
    *,
    cfg,
    rho_ohm_m,
    rate_hz_cm2=0.0,
    layout="aligned",
    spacer_shape="disk",
):
    """Construct a 2D model through the same WORLD/backend path as proposals."""

    spec = DirectRPC2DSpec(
        cfg=cfg,
        point_id="test_point",
        label="test point",
        x_nodes_m=np.asarray(x_nodes_m, dtype=float),
        z_nodes_m=np.asarray(z_nodes_m, dtype=float),
        rho_ohm_m=float(rho_ohm_m),
        rate_hz_cm2=float(rate_hz_cm2),
        layout=layout,
        spacer_shape=spacer_shape,
    )
    return TwoDBackend().build_model(spec)
