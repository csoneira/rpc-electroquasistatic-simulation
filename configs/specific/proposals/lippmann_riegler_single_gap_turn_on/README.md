# Single-gap Lippmann–Riegler irradiation turn-on

This focused 2D case uses a one-gap, spacer-free RPC with the native 0.30 mm
Lippmann–Riegler charge-closure curve. It applies 3.0 kV at 10 s, turns on a
uniform 600 Hz/cm² flux at 100 s, turns the flux off at 1000 s, and turns the
HV off at 2000 s. The run ends at 2500 s so the post-HV discharge is retained.
The glass and gap dimensions, resistivity, permittivity, and voltage match the
planar Lippmann–Riegler reference setup.

The 2D model is the `y=0` plane cut of the corresponding 3D planar setup. The
physical geometry has zero spacer width; the computational mesh therefore does
not spend resolution on spacer features. Potential history and event-adjacent
snapshots are retained to inspect the whole staged transient.

The specific analysis reports the detector voltage and gap-effective field
versus time, estimates when the irradiated field stabilizes and how it relaxes
after the flux and HV are removed, and writes material and field maps both
immediately before flux turn-off (the loaded state) and before HV turn-off.
This uses a fixed
2500 s horizon rather than the absolute-current equilibrium stop, so all four
operation events and the final discharge state are retained.

Run with:

```sh
make proposal-run PROPOSAL=lippmann_riegler_single_gap_turn_on DIMENSION=2D
```

Results are stored under
`results/lippmann_riegler_single_gap_turn_on/<run>/`.
