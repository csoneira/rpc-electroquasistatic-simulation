"""Independent cell-energy and Dirichlet enforcement contracts."""
from types import SimpleNamespace
from itertools import product

import numpy as np
import pytest
from scipy.sparse import eye

from mrpc_sim.shared.physics import EPS0
from mrpc_sim.stage0_setup.world import (
    WorldDefinitionError, WorldPoint2D, WorldSurface2D,
)
from mrpc_sim.stage1_run.step_2_eqs_evolution.spatial_model_2d_network import RPC2DNetworkMixin
from mrpc_sim.stage1_run.step_2_eqs_evolution.spatial_model_3d_network import RPC3DNetworkMixin


def _owner(dimension):
    owner = RPC2DNetworkMixin() if dimension == "2D" else RPC3DNetworkMixin()
    owner.x = np.array([0., 0.1, 0.4])
    owner.z = np.array([0., 0.2, 0.7])
    owner.nx, owner.nz = len(owner.x), len(owner.z)
    owner.dx, owner.dz = np.diff(owner.x), np.diff(owner.z)
    owner._flux_Hz_cm2 = 0.
    if dimension == "2D":
        owner.N = owner.nx * owner.nz
        owner.depth = 0.6
        owner.node = lambda k, i: k * owner.nx + i
        owner._factorize_capacitance = lambda: None
        owner.setup_fixed = owner._setup_fixed
        shape = (2, 2)
    else:
        owner.y = np.array([-0.3, -0.1, 0., 0.3])
        owner.ny = len(owner.y)
        owner.dy = np.diff(owner.y)
        owner.N = owner.nx * owner.ny * owner.nz
        owner.cfg = {"geometry": {"domain_mm": 600.}}
        def dual(nodes):
            d = np.diff(nodes)
            return np.r_[d[0]/2, (d[:-1]+d[1:])/2, d[-1]/2]
        owner.wx, owner.wy, owner.wz = map(dual, (owner.x, owner.y, owner.z))
        owner.setup_fixed = owner._setup_fixed_values
        shape = (2, 3, 2)
    owner.epsr_elem = np.arange(1., np.prod(shape)+1).reshape(shape)
    owner.sigma_elem = np.arange(np.prod(shape), dtype=float).reshape(shape) * 0.3
    return owner


def _surface(name, orientation, coordinate, lo, hi, value):
    return WorldSurface2D(name, orientation, coordinate, lo, hi,
                          boundary_condition={"type": "dirichlet", "value_V": value})


@pytest.mark.parametrize("dimension", ["2D", "3D"])
@pytest.mark.parametrize("other", ["surface", "point"])
def test_conflicting_dirichlet_values_are_not_relative_to_voltage_scale(dimension, other):
    model = _owner(dimension)
    first = _surface("first", "horizontal", 0., 0., 0.4, 9000.)
    second = _surface("second", "horizontal", 0., 0., 0.4, 9000.01)
    point = WorldPoint2D("tap", 0., 0., boundary_condition={
        "type": "dirichlet", "value_V": 9000.01})
    model.C = model.G = eye(model.N, format="csc")
    model.world = SimpleNamespace(surfaces=(first, second) if other == "surface" else (first,),
                                  points=(point,) if other == "point" else ())
    with pytest.raises(WorldDefinitionError, match="conflicting Dirichlet"):
        model.setup_fixed()


@pytest.mark.parametrize("orientation", ["horizontal", "vertical"])
@pytest.mark.parametrize("failure", ["plane", "span", "y"])
def test_3d_surface_must_be_represented_even_with_another_terminal(orientation, failure):
    model = _owner("3D")
    coordinate = 0.05 if failure == "plane" else 0.
    lo, hi = (0.02, 0.04) if failure == "span" else (0., 0.1)
    if failure == "y":
        model.y = np.array([0.4, 0.5, 0.6, 0.7])
        model.cfg["hv_feed"] = {"detector_tap_y_mm": 400.}
    bad = _surface("missing", orientation, coordinate, lo, hi, 9000.)
    point = WorldPoint2D("return", 0., 0., boundary_condition={
        "type": "dirichlet", "value_V": 0.})
    model.C = model.G = eye(model.N, format="csc")
    model.world = SimpleNamespace(surfaces=(bad,), points=(point,))
    with pytest.raises(WorldDefinitionError, match="misses Dirichlet surface|contains no mesh nodes"):
        model.setup_fixed()


@pytest.mark.parametrize("dimension", ["2D", "3D"])
def test_cellwise_energy_and_laplacian_invariants(dimension):
    model = _owner(dimension)
    if dimension == "2D":
        matrices = model._build_matrices()
        axes = (model.z, model.x)
        shape = (model.nz, model.nx)
        depth = model.depth
    else:
        model._build_network()
        matrices = (model.C, model.G)
        axes = (model.z, model.y, model.x)
        shape = (model.nz, model.ny, model.nx)
        depth = 1.
    voltage = np.random.default_rng(42).normal(size=shape)
    flat = voltage.ravel()
    dim = len(shape)
    for matrix, material in zip(matrices, (EPS0 * model.epsr_elem, model.sigma_elem)):
        # Independent sum of cell-local contributions: each cell divides
        # its transverse face equally among its 2**(dim-1) parallel edges.
        expected = 0.
        for cell in np.ndindex(material.shape):
            lengths = [axis[i+1]-axis[i] for axis, i in zip(axes, cell)]
            volume = depth * np.prod(lengths)
            for direction in range(dim):
                weight = material[cell] * volume / (lengths[direction]**2 * 2**(dim-1))
                for corners in product((0, 1), repeat=dim-1):
                    offsets = list(corners)
                    offsets.insert(direction, 0)
                    u = tuple(i+o for i, o in zip(cell, offsets))
                    v = list(u)
                    v[direction] += 1
                    expected += weight * (voltage[u] - voltage[tuple(v)])**2
        scale = np.max(np.abs(matrix.data))
        np.testing.assert_allclose(matrix.toarray(), matrix.T.toarray(),
                                   rtol=0., atol=0.)
        np.testing.assert_allclose(matrix @ np.ones(model.N), 0.,
                                   atol=1e-14 * scale)
        off = matrix.toarray().copy()
        np.fill_diagonal(off, 0.)
        assert np.max(off) <= 0.
        assert expected > 0.
        assert flat @ (matrix @ flat) == pytest.approx(expected, rel=1e-13, abs=0.)
