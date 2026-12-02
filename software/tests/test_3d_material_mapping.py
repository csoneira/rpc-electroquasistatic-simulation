import numpy as np
import pytest

from mrpc_sim.shared.physics import EPS0
from mrpc_sim.stage1_run.step_2_eqs_evolution.spatial_model_2d_network import (
    RPC2DNetworkMixin,
)

from mrpc_sim.stage1_run.step_2_eqs_evolution.spatial_model_3d_network import (
    RPC3DNetworkMixin,
)


def _dual_widths(nodes):
    widths = np.empty_like(nodes)
    widths[0] = 0.5 * (nodes[1] - nodes[0])
    widths[-1] = 0.5 * (nodes[-1] - nodes[-2])
    widths[1:-1] = 0.5 * (nodes[2:] - nodes[:-2])
    return widths


def _network(z_nodes, sigma_cells, epsilon_cells=None, *, x_nodes=None):
    x_nodes = np.array([0.0, 1.0] if x_nodes is None else x_nodes)
    y_nodes = np.array([0.0, 1.0])
    owner = RPC3DNetworkMixin()
    owner.cfg = {}
    owner.x, owner.y, owner.z = x_nodes, y_nodes, np.asarray(z_nodes)
    owner.nx, owner.ny, owner.nz = len(x_nodes), len(y_nodes), len(z_nodes)
    owner.N = owner.nx * owner.ny * owner.nz
    owner.dx, owner.dy, owner.dz = (
        np.diff(owner.x), np.diff(owner.y), np.diff(owner.z)
    )
    owner.wx, owner.wy, owner.wz = map(
        _dual_widths, (owner.x, owner.y, owner.z)
    )
    owner.sigma_elem = np.asarray(sigma_cells, dtype=float)
    if epsilon_cells is None:
        epsilon_cells = np.ones_like(owner.sigma_elem)
    owner.epsr_elem = np.asarray(epsilon_cells, dtype=float)
    owner._build_network()
    return owner


@pytest.mark.parametrize("gap_cells", [1, 2, 5])
def test_insulating_gap_edges_have_gas_capacitance_and_zero_conductance(gap_cells):
    gap = 0.3e-3
    z = np.r_[0.0, np.linspace(0.6e-3, 0.6e-3 + gap, gap_cells + 1), 1.5e-3]
    sigma = np.r_[1e-10, np.zeros(gap_cells), 1e-10][:, None, None]
    epsr = np.r_[7.0, np.ones(gap_cells), 7.0][:, None, None]
    owner = _network(z, sigma, epsr)
    area = owner.wx[0] * owner.wy[0]
    for k in range(1, gap_cells + 1):
        u, v = owner.node(k, 0, 0), owner.node(k + 1, 0, 0)
        assert owner.G[u, v] == 0.0
        assert -owner.C[u, v] == pytest.approx(EPS0 * area / owner.dz[k], rel=1e-14)


def test_normal_edges_weight_transverse_cells_by_their_dual_face_areas():
    # The central node takes half of each adjacent x interval and half of y.
    owner = _network(
        [0.0, 0.2], [[[2.0, 6.0]]], [[[3.0, 7.0]]],
        x_nodes=[0.0, 0.1, 0.4],
    )
    u, v = owner.node(0, 0, 1), owner.node(1, 0, 1)
    areas = np.array([0.1, 0.3]) / 4
    assert -owner.G[u, v] == pytest.approx(areas @ [2.0, 6.0] / 0.2)
    assert -owner.C[u, v] == pytest.approx(EPS0 * (areas @ [3.0, 7.0]) / 0.2, rel=1e-14)


def test_homogeneous_network_recovers_edge_area_over_length_in_each_direction():
    owner = _network([0.0, 0.2], [[[2.0]]], [[[7.0]]], x_nodes=[0.0, 0.1])
    origin = owner.node(0, 0, 0)
    for neighbor, area, length in (
        (owner.node(0, 0, 1), owner.wy[0] * owner.wz[0], owner.dx[0]),
        (owner.node(0, 1, 0), owner.wx[0] * owner.wz[0], owner.dy[0]),
        (owner.node(1, 0, 0), owner.wx[0] * owner.wy[0], owner.dz[0]),
    ):
        assert -owner.G[origin, neighbor] == pytest.approx(2.0 * area / length)
        assert -owner.C[origin, neighbor] == pytest.approx(
            7.0 * EPS0 * area / length, rel=1e-14
        )


def test_extruded_nonuniform_material_network_matches_2d_operators():
    owner = _network(
        [0.0, 0.2, 0.6],
        [[[2.0, 6.0]], [[0.0, 3.0]]],
        [[[3.0, 7.0]], [[1.0, 4.0]]],
        x_nodes=[0.0, 0.1, 0.4],
    )
    section = RPC2DNetworkMixin()
    section.nx, section.nz = owner.nx, owner.nz
    section.N = section.nx * section.nz
    section.dx, section.dz = owner.dx, owner.dz
    section.depth = owner.y[-1] - owner.y[0]
    section.epsr_elem = owner.epsr_elem[:, 0, :]
    section.sigma_elem = owner.sigma_elem[:, 0, :]
    c_2d, g_2d = section._build_matrices()
    # Repeat every x-z potential at both y nodes and sum their currents.
    embedding = np.repeat(
        np.eye(section.N).reshape(section.nz, 1, section.nx, section.N),
        owner.ny, axis=1,
    ).reshape(owner.N, section.N)
    np.testing.assert_allclose(embedding.T @ owner.C @ embedding, c_2d.toarray(),
                               rtol=2e-15, atol=1e-25)
    np.testing.assert_allclose(embedding.T @ owner.G @ embedding, g_2d.toarray(),
                               rtol=2e-15, atol=1e-14)


def test_node_material_mapping_conserves_cell_integrals_on_nonuniform_mesh():
    z_nodes = np.array([0.0, 1.5e-3, 1.6e-3, 2.1e-3, 2.25e-3])
    sigma = np.array([0.0, 2e-3, 6.3e7, 0.0], dtype=float)[:, None, None]
    epsilon = np.array([1.0006, 1.0, 1.0, 1.0006])[:, None, None]
    owner = _network(z_nodes, sigma, epsilon)

    cell_volume = (
        owner.dz[:, None, None]
        * owner.dy[None, :, None]
        * owner.dx[None, None, :]
    )
    node_volume = (
        owner.wz[:, None, None]
        * owner.wy[None, :, None]
        * owner.wx[None, None, :]
    )
    sigma_nodes = owner._node_material_average(owner.sigma_elem)
    epsilon_nodes = owner._node_material_average(owner.epsr_elem)
    np.testing.assert_allclose(
        np.sum(sigma_nodes * node_volume),
        np.sum(owner.sigma_elem * cell_volume),
        rtol=2e-15,
        atol=0.0,
    )
    np.testing.assert_allclose(
        np.sum(epsilon_nodes * node_volume),
        np.sum(owner.epsr_elem * cell_volume),
        rtol=2e-15,
        atol=0.0,
    )


def test_one_cell_paint_and_silver_sheet_resistances_are_preserved():
    z_nodes = np.array([0.0, 1.5e-3, 1.6e-3, 2.1e-3, 2.25e-3])
    sigma = np.array([0.0, 1e-4, 6.3e7, 0.0])[:, None, None]
    owner = _network(z_nodes, sigma)

    # Sum all x-directed resistive edges in parallel through the z stack,
    # then convert that strip conductance to a conductance per square.
    edge_conductances = np.array([
        -owner.G[owner.node(k, 0, 0), owner.node(k, 0, 1)]
        for k in range(owner.nz)
    ])
    sheet_conductance = (
        np.sum(edge_conductances) * owner.dx[0] / owner.wy[0]
    )
    expected = 1e-4 * 0.1e-3 + 6.3e7 * 0.5e-3
    np.testing.assert_allclose(sheet_conductance, expected, rtol=2e-15)


def test_100_mohm_per_square_paint_layer_is_not_lost_or_rescaled():
    z_nodes = np.array([0.0, 1.5e-3, 1.6e-3, 2.1e-3, 2.25e-3])
    sigma = np.array([0.0, 1e-4, 0.0, 0.0])[:, None, None]
    owner = _network(z_nodes, sigma)
    edge_conductances = np.array([
        -owner.G[owner.node(k, 0, 0), owner.node(k, 0, 1)]
        for k in range(owner.nz)
    ])
    sheet_conductance = np.sum(edge_conductances) * owner.dx[0] / owner.wy[0]
    np.testing.assert_allclose(sheet_conductance, 1.0 / 100_000_000.0, rtol=2e-15)


def test_layered_rpc_normal_resistance_and_capacitance_match_series_materials():
    dz = np.array([0.1, 0.6, 0.3, 0.6, 0.1]) * 1e-3
    z_nodes = np.concatenate(([0.0], np.cumsum(dz)))
    sigma_glass = 1.0 / (1.3e12 * 100.0)
    sigma = np.array([1e-4, sigma_glass, 1e-17, sigma_glass, 1e-4])
    epsilon = np.array([1.0, 7.0, 1.0, 7.0, 1.0])
    owner = _network(z_nodes, sigma[:, None, None], epsilon[:, None, None])

    edge_g = np.array([
        -owner.G[owner.node(k, 0, 0), owner.node(k + 1, 0, 0)]
        for k in range(owner.nz - 1)
    ])
    edge_c = np.array([
        -owner.C[owner.node(k, 0, 0), owner.node(k + 1, 0, 0)]
        for k in range(owner.nz - 1)
    ])
    area = owner.wx[0] * owner.wy[0]
    resistance_area = np.sum(area / edge_g)
    capacitance_per_area = 1.0 / (area * np.sum(1.0 / edge_c))

    expected_resistance_area = np.sum(dz / sigma)
    expected_capacitance_per_area = 8.8541878128e-12 / np.sum(dz / epsilon)
    np.testing.assert_allclose(
        resistance_area, expected_resistance_area, rtol=2e-15
    )
    np.testing.assert_allclose(
        capacitance_per_area, expected_capacitance_per_area, rtol=2e-15
    )
