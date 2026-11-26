# Lippmann–Riegler irradiated multigap stabilization check

This 2D proposal reruns two documented configurations at the same uniform
particle rate, `10 kHz/cm²`, using the shared `lippmann_riegler_qEg_lut`
`q(E,P,g)` closure at 1013 mbar. Each has a matched zero-flux control. The HV
is applied at 10 s and the flux setpoint changes at 100 s; both remain on for
the 2000 s observation horizon. At zero rate, the flux operation is present
but deposits no avalanche charge.

| Case | Gaps | Gap / voltage per gap | Glass / resistivity | Nominal field |
|---|---:|---:|---:|---:|
| Three-gap reference | 3 | 0.30 mm / 3.00 kV | 0.35 mm / 10¹² Ω·cm | 100 kV/cm |
| DFH-inspired | 5 | 0.17 mm / 1.14 kV | 0.70 mm / 1.5×10¹⁰ Ω·cm | 67.1 kV/cm |

These cases deliberately retain their documented material and operating
parameters. The difference therefore cannot be attributed to gap count alone:
gap width, nominal field, resistivity, electrode thickness, spacer placement,
HV connection, and the 2D geometry definition also differ. The 0.17 mm DFH
gap is between the 0.1 and 0.2 mm support curves in the Lippmann–Riegler table;
the closure is not calibrated to the DFH gas mixture, so this remains a
cross-closure sensitivity comparison, not a detector prediction.

The three-gap case uses its historical explicit 2D geometry. The DFH case is a
2D `y=0` slice of the proposal's five-gap 3D geometry, including its external
HV feed. The 3D DFH setup now places one staggered row at `y=0` in every gap,
with x positions matching the intended 2D stagger, plus two additional rows at
`y=±5 mm`. Thus the central 2D slice contains spacers in all five gaps. The
previous `fixed_2000s_10k_20261123` result predates this correction and still
contains spacers in only one gap; it must be rerun to represent the corrected
geometry. The two cases are not identical geometrical abstractions.

The specific 2D analysis also writes one four-panel material/field map per
fixed experiment (`*_material_field_maps.png`) into that run's `analysis/`
directory. It shows relative permittivity, log conductivity, potential, and
the electric-field magnitude calculated from the saved potential. Spacer
outlines are overlaid to make the resolved cut geometry visible.

The zero-flux controls separate an irradiation-driven field sag from a field
imbalance already present in the detector/feed geometry. In particular, the
active DFH run must be compared against its own zero-flux control before
interpreting any gap-to-gap field difference as an irradiation effect.

The comparison is not a controlled study of gap count. Besides three versus
five gaps, the cases differ in gap width, nominal field, glass thickness and
resistivity, spacer placement, and HV-feed representation. The DFH-inspired
case is useful for asking whether the three-gap behavior carries over to a
published multigap geometry; it cannot isolate the causal effect of adding two
gaps.

## Stabilization measurement

The production equilibrium stop currently tests an absolute stationary
residual in amperes. In the connected-feed setup, the high-conductivity feed
creates large matrix terms whose cancellation leaves an absolute residual
dominated by floating-point error (an exploratory partial state gave about
7.8 mA, while local deposition currents were around 10⁻¹² A). That residual is
not a defensible convergence measure for this comparison, so the proposal runs
to 2000 s and measures stabilization afterward.

The specific analysis uses the accepted-step maximum change in effective gap
field, normalized by nominal `E0`. It sums those absolute changes over a
rolling 100 s window. This is a conservative upper bound on the maximum field
change over the window. Stabilization is reported when that bound is at most
0.1% of `E0` for three consecutive accepted samples after irradiation begins.
The output is a per-gap width-weighted field summary, plus the detected
stabilization time (or a clear indication that it was not reached by 2000 s).

Run in 2D through the standard proposal pipeline. Results and analysis are
written under `results/lippmann_riegler_multigap_equilibrium/<run>/`.

To compare irradiation against the matched dark state, analyze the active and
zero-flux runs together:

```sh
python3 software/src/mrpc_analysis/specific/lippmann_riegler_multigap_equilibrium/analyze_2d.py \
  results/lippmann_riegler_multigap_equilibrium/<active-run> \
  --control-run results/lippmann_riegler_multigap_equilibrium/<dark-control-run>
```

This writes `active_vs_dark_control.csv` and `active_vs_dark_control.svg` into
the active run's analysis directory. The CSV reports the per-gap field change
caused by irradiation after subtracting each geometry's own zero-flux field.
