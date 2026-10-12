# ALICE 250 µm empirical production charge input

`charge_curve.csv` preserves both the raw digitized voltage/total-charge
coordinates and the field/per-gap charge values explicitly adopted by the
production `alice_250um_empirical` closure.

The per-gap charge is the repository assumption `Q_total_10gaps / 10`; it is
not a directly measured per-gap observable. The field column uses the intended
five-gap HV setpoints documented in `metadata.json`, not the slightly displaced
raw digitized x coordinates. Production interpolation remains piecewise linear
with clamped endpoints.

This measurement-derived table is under `physics_inputs`, rather than
`experimental`, because `mrpc_sim` evaluates it while solving the model.
