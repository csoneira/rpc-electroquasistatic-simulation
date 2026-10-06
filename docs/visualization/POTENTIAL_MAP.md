# Full-stack nodal potential map

The electroquasistatic solver advances the nodal potential `V(x,z)` as its primary unknown. The electric field, current density, surface charge, reaction currents, and rate-capability observables are derived from this potential.

For that reason, every 2D result should be inspectable first through a full-stack map of `V(x,z)`.

The potential map deliberately:

- uses the saved nodal `V` array directly;
- covers the entire stack, including glass, gas and spacer regions;
- does not mask materials;
- does not differentiate or average the solution;
- converts volts to kilovolts only for display;
- optionally overlays thin equipotential contours.

Saved scan points already contain the required arrays in `equilibrium_2d.npz`:

```text
x_nodes_m
z_nodes_m
V
```

Generate maps for every point in a saved scan with:

```bash
python scripts/make_potential_maps.py results/scans/<scan-label>
```

For the canonical scan directory layout this creates:

```text
results/scans/<scan-label>/figures/points/p0001_potential_map.png
results/scans/<scan-label>/figures/points/p0002_potential_map.png
...
```

The plotting implementation lives in `src/mrpc_sim/potential_plotting.py` and can also be called directly from other validation or publication scripts.

This plot should be interpreted as the most direct visualization of the numerical solution. Field maps are then obtained from `E = -grad(V)`, while current and charge maps require the additional constitutive and source terms of the EQS model.
