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
