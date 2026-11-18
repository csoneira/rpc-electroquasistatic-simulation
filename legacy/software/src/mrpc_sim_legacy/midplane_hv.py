from __future__ import annotations

"""Embedded mid-plane HV sheets for intermediate resistive plates.

This module implements a deliberately non-standard boundary condition used to
study whether an equipotential conductive sheet embedded halfway through every
*intermediate* glass plate provides a useful charge-release path at high rate.

The ordinary MRPC keeps only the two external electrodes at fixed potential and
lets intermediate glass plates float. In the variant implemented here, each
intermediate plate is represented by two half-thickness glass slabs separated
by an infinitesimally thin sheet held at the nominal voltage-ladder potential.
The sheet has no bulk thickness or material volume; it is a Dirichlet plane.

No avalanche/source physics is changed. The same electroquasistatic equation
and the same interface source j = Phi*q_dep(E) are used.
"""

from dataclasses import replace

import numpy as np

from mrpc_sim.stage0_setup.mesh2d import build_temporal_2d_x_mesh, build_temporal_2d_z_mesh
from mrpc_sim.stage1_run.step_2_eqs_evolution.model2d_nodal import RPC2DNodalTemporal
from mrpc_sim.stage0_setup.rpc_environment import build_rpc_world_environment
from mrpc_sim.stage0_setup.rpc_world import build_rpc_world_setup


BC_KEY = "intermediate_plate_midplane_hv"


def midplane_hv_enabled(cfg: dict) -> bool:
    """Return whether the embedded intermediate-electrode BC is enabled."""

    bc = cfg.get("boundary_conditions", {}).get(BC_KEY, {})
    return bool(bc.get("enabled", False))


def intermediate_plate_midplanes_m(cfg: dict) -> np.ndarray:
    """Return z coordinates of the intermediate plate mid-planes.

    Plate 0 and plate n_gaps are the two external plates and are intentionally
    excluded: their outer surfaces already carry the ordinary fixed electrodes.
    """

    g = cfg["geometry"]
    n_gaps = int(g["n_gaps"])
    glass_t = float(g["glass_thickness_mm"]) * 1e-3
    gap = float(g["gap_mm"]) * 1e-3
    return np.asarray(
        [p * (glass_t + gap) + 0.5 * glass_t for p in range(1, n_gaps)],
        dtype=float,
    )


def build_midplane_hv_z_mesh(cfg: dict, spacer_shape: str | None = None):
    """Return the standard layer-conforming z mesh plus exact plate mid-planes."""

    z, _, _ = build_temporal_2d_z_mesh(cfg, spacer_shape)
    mids = intermediate_plate_midplanes_m(cfg)
    if mids.size:
        z = np.unique(np.r_[z, mids])
    return z, 0.5 * (z[:-1] + z[1:]), np.diff(z)


class RPC2DNodalTemporalMidplaneHV(RPC2DNodalTemporal):
    """RPC2DNodalTemporal with fixed-potential sheets inside intermediate glass.

    For intermediate plate index p=1..n_gaps-1, the full-width mid-plane sheet
    is held at p*V_per_gap. Thus the nominal voltage ladder is imposed not only
    at the external electrodes but also at the centers of the intermediate
    plates. Gas-facing surfaces remain dynamical and are separated from the
    sheet by half a glass thickness, so finite bulk resistivity still matters.

    This study is defined to start from a pre-biased nominal state rather than
    from the instantaneous capacitive state immediately after switching on HV.
    """

    def _setup_fixed(self):
        bottom = np.asarray([self.node(0, i) for i in range(self.nx)], dtype=int)
        top = np.asarray(
            [self.node(self.nz - 1, i) for i in range(self.nx)], dtype=int
        )

        fixed_blocks = [bottom]
        voltage_blocks = [np.zeros(self.nx)]
        self.midplane_sheet_rows = []
        self.midplane_sheet_potentials_V = []

        if midplane_hv_enabled(self.cfg):
            mids = intermediate_plate_midplanes_m(self.cfg)
            for plate_index, zmid in enumerate(mids, start=1):
                row = int(np.argmin(np.abs(self.z - zmid)))
                if abs(self.z[row] - zmid) > 1e-10:
                    raise ValueError(
                        "z mesh missing intermediate glass mid-plane required "
                        "by embedded HV-sheet boundary condition"
                    )
                potential = plate_index * self.V_per_gap
                fixed_blocks.append(
                    np.asarray([self.node(row, i) for i in range(self.nx)], dtype=int)
                )
                voltage_blocks.append(np.full(self.nx, potential, dtype=float))
                self.midplane_sheet_rows.append(row)
                self.midplane_sheet_potentials_V.append(float(potential))

        fixed_blocks.append(top)
        voltage_blocks.append(np.full(self.nx, self.V_HV, dtype=float))

        self.fixed_idx = np.concatenate(fixed_blocks)
        self.fixed_V = np.concatenate(voltage_blocks)

        if len(np.unique(self.fixed_idx)) != len(self.fixed_idx):
            raise ValueError("embedded HV-sheet fixed-node sets overlap")

        mask = np.ones(self.N, bool)
        mask[self.fixed_idx] = False
        self.free_idx = np.where(mask)[0]
        self.global_to_free = -np.ones(self.N, int)
        self.global_to_free[self.free_idx] = np.arange(len(self.free_idx))

        self.Cff = self.C[self.free_idx, :][:, self.free_idx].tocsc()
        self.Cfb = self.C[self.free_idx, :][:, self.fixed_idx].tocsc()
        self.Gff = self.G[self.free_idx, :][:, self.free_idx].tocsc()
        self.Gfb = self.G[self.free_idx, :][:, self.fixed_idx].tocsc()

    def initial_state(self):
        """Return the intended pre-biased nominal voltage ladder.

        Each resistive plate starts equipotential at p*V_per_gap and each gas
        gap starts with a linear one-gap voltage drop. This is the physically
        relevant initial condition for the proposed experiment: first establish
        the desired plate voltages, then turn on irradiation and watch charge
        redistribution away from that state.
        """

        grid = np.empty((self.nz, self.nx), dtype=float)
        tol = 1e-12
        for j, zz in enumerate(self.z):
            cursor = 0.0
            value = self.V_HV
            for plate in range(self.n_plates):
                glass_end = cursor + self.glass_t
                if zz <= glass_end + tol:
                    value = plate * self.V_per_gap
                    break
                cursor = glass_end

                if plate < self.n_gaps:
                    gap_end = cursor + self.gap
                    if zz <= gap_end + tol:
                        fraction = np.clip((zz - cursor) / self.gap, 0.0, 1.0)
                        value = (plate + fraction) * self.V_per_gap
                        break
                    cursor = gap_end
            grid[j, :] = value

        V = grid.ravel()
        V[self.fixed_idx] = self.fixed_V
        return V


def build_midplane_hv_model(
    cfg: dict,
    rho_ohm_cm: float,
    rate_hz_cm2: float,
    layout: str,
    shape: str,
) -> RPC2DNodalTemporalMidplaneHV:
    """Build the configured 2D model with embedded intermediate HV sheets."""

    if not midplane_hv_enabled(cfg):
        raise ValueError(
            "boundary_conditions.intermediate_plate_midplane_hv.enabled must "
            "be true for build_midplane_hv_model"
        )

    rho_ohm_m = float(rho_ohm_cm) / 100.0
    setup = build_rpc_world_setup(cfg, layout, shape, rho_ohm_m)
    environment = build_rpc_world_environment(setup.world, setup.materials, cfg)
    world = replace(setup.world, environment=environment)

    x_nodes, _, _ = build_temporal_2d_x_mesh(cfg, layout, shape)
    z_nodes, _, _ = build_midplane_hv_z_mesh(cfg, shape)
    return RPC2DNodalTemporalMidplaneHV(
        x_nodes,
        z_nodes,
        layout,
        shape,
        rho_ohm_m,
        float(rate_hz_cm2),
        cfg,
        world=world,
        materials=setup.materials,
    )
