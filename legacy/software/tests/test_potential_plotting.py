import numpy as np

from mrpc_analysis.shared.potential_plotting import (
    plot_equilibrium_potential_npz,
    plot_nodal_potential_map,
    plot_saved_potential_npz,
)


def test_nodal_potential_map_writes_complete_solution(tmp_path):
    x = np.array([0.0, 0.5e-3, 1.0e-3])
    z = np.array([0.0, 0.2e-3, 0.4e-3, 0.6e-3])
    V = np.array(
        [
            [0.0, 0.0, 0.0],
            [1000.0, 950.0, 1000.0],
            [2000.0, 2050.0, 2000.0],
            [3000.0, 3000.0, 3000.0],
        ]
    )
    out = tmp_path / "potential.png"

    returned = plot_nodal_potential_map(x, z, V, out)

    assert returned == out
    assert out.exists()
    assert out.stat().st_size > 0


def test_canonical_final_state_adapter_reads_potential_V(tmp_path):
    x = np.array([0.0, 1.0e-3])
    z = np.array([0.0, 0.5e-3, 1.0e-3])
    V = np.array([[0.0, 0.0], [1500.0, 1400.0], [3000.0, 3000.0]])
    source = tmp_path / "final_state.npz"
    np.savez_compressed(source, x_nodes_m=x, z_nodes_m=z, potential_V=V)
    out = tmp_path / "map.png"

    plot_saved_potential_npz(source, out, contour_levels=0)

    assert out.exists()
    assert out.stat().st_size > 0


def test_archived_equilibrium_npz_adapter_remains_supported(tmp_path):
    x = np.array([0.0, 1.0e-3])
    z = np.array([0.0, 0.5e-3, 1.0e-3])
    V = np.array([[0.0, 0.0], [1500.0, 1400.0], [3000.0, 3000.0]])
    source = tmp_path / "equilibrium_2d.npz"
    np.savez_compressed(source, x_nodes_m=x, z_nodes_m=z, V=V)
    out = tmp_path / "map.png"

    plot_equilibrium_potential_npz(source, out, contour_levels=0)

    assert out.exists()
    assert out.stat().st_size > 0


def test_potential_map_rejects_wrong_nodal_shape(tmp_path):
    x = np.array([0.0, 1.0])
    z = np.array([0.0, 1.0])
    V = np.zeros((3, 2))

    try:
        plot_nodal_potential_map(x, z, V, tmp_path / "bad.png")
    except ValueError as exc:
        assert "shape" in str(exc)
    else:
        raise AssertionError("wrong potential shape should be rejected")
