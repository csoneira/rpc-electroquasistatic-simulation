# Closed-RPC HV boundary comparison

This controlled study compares two ways of biasing the same spacer-free,
one-gap RPC geometry:

1. Dirichlet conditions on the complete detector electrode surfaces;
2. Dirichlet conditions only at two remote source-terminal nodes.

Both calculations contain exactly the same glass, gas, finite-width electrode
coatings, three-segment 90-degree routes, source enclosure, materials, WORLD,
mesh, rate-loading closure, incident rate, and integration policy. In the first
case both the remote terminals and the detector electrode surfaces are held at
their nominal branch voltages. In the second case only the remote terminals are
held, while the detector electrode surfaces are ordinary internal surfaces.
Thus both branches have the same connected electrical topology and the only
controlled change is whether the detector surfaces are additionally clamped.

The routing material has `sigma = 1 S/m`, `epsilon_r = 1`, and a width of
`0.1 mm`. Its conductivity is deliberately finite and is evaluated by the same
EQS material matrices as all other regions. It is about eight orders of magnitude
more conductive than the Low-R glass used by the representative case, so it is
an effectively equipotential bus on detector scales. A literal copper
conductivity was not used: the approximately fifteen-order conductivity
contrast against glass makes the present unscaled linear system ill-conditioned.
This is a numerical representation choice for the feed, not a retuning of the
detector.

Run the geometry-only check with:

```bash
.venv/bin/python scripts/studies/compare_closed_rpc_hv_boundary.py --geometry-only
```

Run the representative 300 s high-rate comparison with:

```bash
.venv/bin/python scripts/studies/compare_closed_rpc_hv_boundary.py
```

Outputs, including the geometry plot, raw canonical point results, final nodal
arrays, comparison figures, configuration provenance, and summary diagnostics,
are written under `results/closed_rpc_hv_boundary_study/manual/` by default.
The earlier committed outputs are archived at
`legacy/PAST_ARTIFACTS/closed_rpc_hv_boundary_study/`.

For the representative `lowR_hi` run at 300 s, both variants used 66 accepted
supersteps. The largest nodal-potential difference was approximately
`3.48e-4 V`; the largest effective gas-field difference was approximately
`9.96e-6` percentage points. Thus, for this short, highly conductive feed and
spacer-free chamber, moving the detector-surface Dirichlet constraints to the
remote terminals has a resolved but negligible effect. This conclusion belongs
to this controlled geometry and routing conductivity; it is not an assertion
that all practical HV distribution networks are negligible.
