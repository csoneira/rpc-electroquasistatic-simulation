# Full-stack nodal potential map

The EQS solver advances the nodal potential `V(x,z)` as its primary electrical
unknown. Electric field, current density, reaction currents, and rate-capability
observables are derived from that solution.

Potential visualization therefore belongs to the **analysis layer**, not to
`mrpc_sim`.

## Canonical persisted result

Each canonical point store contains:

```text
final_state.npz
  x_nodes_m
  z_nodes_m
  potential_V
```

For a complete phase-space campaign, generate one potential map per point with:

```bash
python scripts/make_potential_maps.py results/phase_space/<scan-id>
```

The default output is:

```text
results/phase_space/<scan-id>/analysis/potential-maps/
```

The implementation lives in:

```text
src/mrpc_analysis/potential_plotting.py
```

The plotting utility uses the saved nodal potential directly. It does not mask
materials, rerun the detector, differentiate the solution, or reconstruct a
second field model.

## Archived output compatibility

Historical pandas-oriented 2D outputs stored the same primary solution in:

```text
equilibrium_2d.npz
  x_nodes_m
  z_nodes_m
  V
```

`make_potential_maps.py` and `mrpc_analysis.potential_plotting` still accept this
format for reproduction of archived publication results, but new simulation
persistence uses the canonical `result_store` layout above.

## Interpretation

The potential map is the most direct visualization of the solved electrical
state. Field maps then follow from the model-defined spatial gradient, while
current and deposited-charge observables require the corresponding constitutive
and source terms.
