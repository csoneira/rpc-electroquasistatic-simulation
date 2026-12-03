# EQS source-audit corrections (2026-12-03)

The corrections in this branch preserve the existing EQS equations and the
configured physical charge closures. They address source-level implementation
defects identified against commit `322e0f6410cbe76d3d6c034eb00b927d57295975`.

## Corrected

- Physical RPC transverse geometry is independent of the exterior WORLD and
  DOMAIN bounds. The mesh clips physical geometry instead of changing it.
- Restart restores operating setpoints without repeating a physical HV jump.
- Derived deposition and stationary residuals replay the actual applied
  operations. Positive-duration rows are pre-event; zero-duration event rows
  are post-event. Dynamic-cutoff snapshots use the post-event state.
- Common field/current statistics use active source patch areas; bulk-current
  means use cell volumes. Closure coverage excludes inactive sources.
- Two-terminal diagnostics use nominal prescribed-node groups, not mesh rows.
  Stationary reactions exclude displacement current; transient reactions
  require the accepted substep states. High-contrast accuracy is not established
  by this diagnostic.
- Automatic HV cutoff uses the full voltage excursion in its observation window.
- Wall budgets are checked before attempts and between retries; an individual
  sparse solve is still not interruptible.
- Active 2D steps no longer factor an unused passive matrix.
- Invalid adaptive controls, conflicting 3D prescribed voltages, cyclic setup
  inheritance and mismatched charge-catalog search paths are rejected.
- Common analysis checks producing simulation input digests. Historical
  reinterpretation requires the explicit `--allow-changed-simulation-inputs`
  option and is labeled in the analysis manifest. Mesh/material equality
  remains mandatory. Old points without provenance are marked unverified.

## Remaining research and numerical verification

The following are not resolved by these corrections:

- High-contrast active-current accuracy and a robust passive split-voltage
  reference for every relevant detector topology.
- Stationary Jacobian singularities when structural deposition connectivity
  exists but the differential source Jacobian vanishes.
- Fractional source-patch/spacer intersection areas and mesh convergence.
- Trajectory-resolved avalanche closure near curved spacers.
- Gas-gap-field temporal error control and physical tolerance calibration.
- Closure discontinuities and physical low-field turnoff behavior.
- Exact transient terminal reaction averages from accepted half steps.
- Fishing-line diameter/contact validation and migration of its physical key.
- Runtime input-cache invalidation, package resources, and complete initial
  state/archived dataset provenance.

Existing numerical datasets were not modified. Re-run affected geometry and
checkpointed campaigns using the corrected code. Re-derive historical
observables only with verified producing inputs, or label reinterpretations
explicitly. Do not treat successful regression tests as proof of quantitative
spatial convergence or experimental validity.


## Follow-up numerical improvements

The optional adaptive controls `gap_field_atol_V_m` (positive, in V/m)
and `gap_field_rtol` (nonnegative) enable signed active-gap-field
step-doubling error acceptance in addition to the nodal-potential criterion.
Both normalized errors must be at most one. Without the absolute field
tolerance, the existing potential-only criterion is unchanged.
Charge-closure evaluations now exclude inactive sources before any table
support checks, and checkpoint restart avoids unused electrostatic solves.

For 3D zero-spread deposition, set
`temporal3d.mesh.deposition_patch_rule = "fractional"` to integrate the
projected gas area on each nodal dual patch after subtracting the union
of circular disk and extruded spacer/side-closure shadows.
The legacy `"node_mask"` remains the default. The fractional rule is
a geometric quadrature correction: it still uses one effective gap field
per patch, retains the existing material raster, and does not model
electron trajectories or finite lateral spreading. Test area convergence
and local fields independently before selecting it for production.


### Additional reproducibility protections

Model construction refreshes prepared closure caches. The simulation facade
captures the input digest before model construction, checks it before and
after execution, and persists the producing digest rather than a newly computed
digest at save time. This protects normal single-process campaigns against
changes between runs or execution and persistence; it is not a filesystem
transaction against concurrent edits. Derived products now carry the hash of
the raw point manifest plus checksums of their own numerical payloads.
Stale or legacy unlinked analysis products must be re-derived, not silently
reused after a point is rerun.


### Accepted-step terminal reaction recording

Enable `outputs.terminal_reaction_history: true` in the proposal, or use
`RecordingPolicy(record_terminal_reaction_history=True)`. The raw
`diagnostics.npz` contains sorted nominal terminal voltage groups
(`terminal_nominal_voltage_V`), signed transferred charge for each
recorded interval (`terminal_charge_C`) and interval-mean terminal current
(`terminal_mean_current_A`). The accepted two backward-Euler half steps
are integrated directly, not reconstructed from only their final state.
The zero-duration rows at ideal voltage jumps store impulse charge and
NaN current (instantaneous current is not finite); the initial row has
zero transfer and NaN current. The history is checkpointed independently
of potential history. Equal nominal voltage nodes are aggregated, so
independent terminals with the same nominal voltage are not distinguished.
The edge-difference implementation reduces common-mode cancellation from
Laplacian products but cannot recover voltage differences already lost
in double-precision states; high-contrast active current accuracy remains
a separate verification problem.


### Additional geometry corrections

The fractional projected-area rule is also available for 2D zero-spread
deposition via `temporal2d.mesh.deposition_patch_rule: fractional`.
It subtracts unions of physical spacer projections from clipped dual
intervals. Finite-spread combinations are rejected because partially
obstructed transport paths and receiver surfaces are not yet modeled.
Legacy node-mask behavior is unchanged. Fishing-line diameters must now
be finite, positive and no larger than the gas gap for every contact
position. An oversized line is no longer silently clipped.


### Operating-state and stationary solver safeguards

A new unscheduled transient explicitly starts at nominal HV and flux, even
when reusing a facade that previously switched them off. An optional
`enforce_max_gap_field_change: true` adaptive control rejects ordinary steps
whose maximum signed active-gap change divided by the nominal field exceeds
`max_gap_field_change_fraction`. It is independent of truncation error and
does not reject ideal scheduled voltage jumps.

The stationary solver now detects exact locally unanchored floating-component
Newton equations before calling a direct or iterative solver. Such a component
has no conductive path to fixed nodes, no global structural charge constraint,
and zero differential net deposition at the current iterate. The exception
reports the component net residual and iteration; it does not claim global
nonexistence or nonuniqueness of nonlinear equilibria. Other linear solver
failures retain their original causes. No artificial conductance or additional
charge constraint is introduced.


### Seed compatibility and publication safeguards

Final-state seeding now validates actual source endpoint HV and irradiation
against target initial conditions, checks computational DOMAIN and mesh
shape, and rejects mismatched prescribed voltages instead of silently
changing them. Log-rate interpolation verifies both selected endpoints and
persists their manifest checksums, operating scales, rates and weights.
Raw, region and derived manifests use a shared atomic JSON writer with
same-directory temporary files and failure cleanup. This protects commit
markers against interrupted writes, not concurrent writers to one directory.


### Edge-based postprocessing

Common electrical analysis now computes terminal reactions from crossing
edges, explicitly cancelling same-terminal-group edges. Full nodal
conductive/displacement diagnostics use pairwise edge accumulation. The
existing algebraic stationary residual remains available; a separate
edge-based residual identifies the balance of the graph represented by
the stored potentials. Regression tests include a high-contrast network
where the rounded diagonal loses a small conductance but its off-diagonal
edge survives. These diagnostics cannot recover a physical voltage drop
already rounded away in the simulation state. Active split-voltage
integration and quantitative production current accuracy remain open.


### Split-voltage active EQS reference API

`split_eqs.SplitEQSSolver` provides fixed-setpoint stationary and backward-Euler
reference solves. A `SplitVoltageState` retains reference and correction
separately across steps, computes physical edge voltage differences and
effective gap fields without recombining the state, and uses the existing
Step-1 closure and Jacobian. The Newton residual is assembled from edge
balances; convergence also requires a user-controlled local physical current
tolerance and global terminal current balance. The stationary solver preserves
the existing structural floating-charge constraints. No conductivity is
modified. The sparse Jacobian/factorization remains float64 and a poor reference
or a badly conditioned network can still cause failure. This API is not yet
integrated into adaptive stepping, operation jumps, or persistent production
states. Rounded exports must not be used to reconstruct high-contrast currents.
Analytical active lead and RC tests cover conductance contrasts up to 1e18.


### Continuous signed zero-field derivative

For a continuous closure with q(0)=0, the zero-spread signed current
sign(E)*q(abs(E)) has a derivative at zero given by the right derivative of
the magnitude law. The tabulated origin slope and the zero-spread derivative
operator now preserve this derivative while the actual current and polarity
remain zero. Both production backends are verified by centered finite
differences. Constant charge and discontinuous thresholds are not smoothed;
finite-spread transport can have different directional derivatives and is
unchanged. This is a Jacobian correction, not a change to the physical law.


### Bounded stationary continuation

The reference solver offers explicit `continue_stationary(seed, dt_s=...,
max_steps=...)`. Only a classified locally unanchored stationary mode
triggers physical backward-Euler continuation. At each new state the
stationary Newton solve is retried and must satisfy the same current and
charge checks. The user selects the timestep and finite step budget;
stagnation or exhaustion raises a distinct failure. This does not select
an arbitrary voltage on an undetermined branch, change the closure, or
assert global uniqueness. Two-gap planar tests exercise recovery from a
flat below-threshold source to an analytically determined active root;
an undetermined flat branch remains a reported failure.


### Paint-scan analysis and HADES context

The December 2 evidence summary now uses the project-supplied HADES
reference of 70 Hz/cm², not 700 Hz/cm². Historical values remain
historical; bulk campaigns are local and have not been independently
re-executed. The corrected reference analysis reads raw coating profiles,
with the missing gas-gap thickness restored in the extension extractor
and a shared thickness-weighted coating integration. The standalone
reference report brackets 70 Hz/cm² by actual rates, records source
manifest checksums and distinguishes absolute HV loss from spatial span.
The observed interactive surface uses prescribed nominal HV rather than
maximum sampled voltage, renders the selected absolute voltage geometry
correctly, and reports actual saved durations instead of assuming 20 s.
See docs/debrief/2026-12-03-hades-reference-rate.md.
