# EQS audit correction implementation

## Synchronization and HADES interpolation archive

The clean correction branch and its remote both resolved to
`dc9579d53197840f17cd3040a6a3294440c81099` after fetch and fast-forward pull.
The full active suite passed with 296 tests and zero failures using
`PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`.

The interpolation archive is under `results/hades_reference_70_hz_cm2/`.
All 18 source manifest checksums matched the saved summary. The archived
products preserve the original interpolation output. The evidence and
limitations note records the nine peak drops and the scope of the estimate.
The historical 700 Hz/cm² PDF is unchanged.

## Opt-in split transient solver

Set `temporal2d.newton.potential_representation` or
`temporal3d.newton.potential_representation` to `split`. The default is
`absolute`. The adaptive driver evaluates the full step and both half
steps with the same reference vector. Their correction differences supply
the temporal error in voltage and gas-gap field. Accepted split states
provide edge-current and terminal charge diagnostics. An ideal HV jump
uses the existing capacitance solve, with the free-node jump added using
a compensated sum. Schema 3 final states include both arrays. Split
controller version 2 restores both arrays, while version 1 remains the
absolute-potential format. Historical plotting arrays remain rounded views.

The targeted split suite passed 19 tests. The full suite passed 298 tests
and zero failures. The new tests compare both split arrays bitwise after
an interruption and scheduled HV change in 2D and 3D.

## Production stationary continuation

`SlowRPCSimulation.solve_stationary` accepts
`continuation_dt_s` and `continuation_max_steps` together to select
bounded split continuation. The result retains the split current
certificate and the sequence of stationary attempts and transient steps.
Failure reports distinguish a locally unanchored Jacobian, stagnation,
budget exhaustion and numerical failure. The direct stationary default
is unchanged. The targeted suite passed 20 tests. The full suite passed
298 tests in the isolated implementation checkout, which excludes one
checkout-dependent local artifact test.

## Split reference for metallic leads

An optional `newton.split_reference_min_conductance_S` selects
equipotential reference coordinates on high-conductance components.
The original initial voltage is retained exactly in the split pair and
the network retains every finite conductance. Unequal fixed voltages in
one reference component are an error. For the HADES rail slice,
conductances were observed below 1 S or above 100,000 S. A 10,000 S
coordinate threshold lies in that separation. A trial at 70 Hz/cm² on
the 1 MΩ/□ end-contact rail passed the physical current certificate in
three iterations, including at a 0.01 s step.
