# Scientific proposals, phase-space regions, and executable cases

## Scientific unit of work

A **proposal** is one scientific question and the family of simulations needed
to answer it. In the user-facing workflow, that executable family is a
**scan**, and its resolved region is a **phase-space region**. A scan ID names
the whole family; it is not one simulator launch.

The scan definition is the complete experimental request. It specifies the
runtime/numerical policy, the phase-space region, the physics models, the
time-dependent experimental operations, the simulation outputs to retain, and
the separate analysis entry point. A geometry or source schedule is incomplete
as an executable proposal unless the requested observables and recording
coverage are defined as well.

## Information a proposal must resolve

The following are information groups to account for, not a required file
layout or a fixed number of top-level sections. The proposal format should
follow sound existing code boundaries and combine them where users currently
have to hunt across unrelated files or command-line flags. Reusable definitions
should remain reusable; the scan should select and vary them, and the resolved
plan/result should record what was actually used.

1. **Runtime** — mesh, time-step controls, solver tolerances, stopping rule,
   and execution policy. These choices affect numerical resolution and
   reproducibility, not the physical phase-space coordinates.
2. **Phase space** — one or more geometry definitions and the coordinates
   explored across them: gap count and dimensions, plate closure, electrode
   placement, spacer shape/layout, HV feed geometry, and all material
   properties. Material properties include tensor/anisotropic conductivity
   where supported. A coordinate can be fixed for a family or varied across
   its cases. Reusable named geometries live in the detector/geometry library;
   the scan selects them and supplies overrides or axes.
3. **Physics** — the gas/avalanche/deposition and transport models used by each
   case, such as no-avalanche (`q(E)=0`), a constant closure, or an empirical
   lookup table. Model selection and its parameters are explicit, even when
   fixed across the phase-space region.
4. **Operations** — time schedules for applied HV and irradiation/flux,
   including turn-on, turn-off, and changes in source conditions. These are
   part of the simulated experimental protocol and must not be confused with
   numerical stopping controls.
5. **Outputs and analysis** — requested primary state, spatial/time coverage,
   and sampling, followed by an optional proposal-specific analysis program.
   The simulation persists the requested primary data; the named analysis runs
   afterward as a separate process. Derived quantities such as field are
   calculated from saved potential and mesh where possible.

The current implementation is not yet unified. This table maps the information
groups to today's configuration surfaces and identifies the concrete seams to
address. It is an inventory, not a mandate to create five new blocks.

| Information group | Current support | Gap to the intended proposal workflow |
| --- | --- | --- |
| Runtime | Mesh and solver controls in the selected base config; stop policy in scan | Runtime settings are not yet an explicit scan block or independently sweepable |
| Phase space | A subset of geometry/material/operating coordinates via `fixed`, `axes`, and `coupled_axes`; detector setup mostly selected through `base_config` | Gap count, full plate/electrode/feed geometry and anisotropic material tensors are not general scan coordinates; registry geometry is not the canonical scan selector |
| Physics | Deposited-charge closure is selectable as a coordinate; other model parameters mostly reside in base config | Physics does not yet have a dedicated proposal block; model availability and parameters need consistent resolution/provenance |
| Operations | Static voltage and flux/rate only | Time-dependent HV and flux schedules are not supported by the canonical transient path |
| Outputs and analysis | Potential history/snapshots; optional analysis script launched separately | Spatial/time-window selection, analysis entry-point structure, and full primary-state provenance need completion |

The repository already has detector and material libraries, case and
environment metadata, solver-ready base configs, and labeled scan families
using `fixed`, `axes`, and `coupled_axes`. Those are valuable existing
boundaries. Unification should make a scan selection and its overrides clear,
connect those objects to the canonical plan, and persist complete resolved
provenance. It should not copy full detector and material definitions into
every scan or invent redundant hierarchy. Existing scan entries remain
supported during this transition.

## Dimensional independence and future 3D support

The campaign/orchestration contract must not assume that the selected solver is
2D. Campaigns, setups, phase-space expansion, HV/flux schedules, charge-closure
selection, output requests, persistence, and analysis dispatch should describe
the physical problem independently of spatial dimension. A resolved setup is
passed to a dimension-appropriate WORLD builder and solver backend. The
dimension-specific work belongs primarily in WORLD construction, mesh/state
representation, and the solver implementation.

Physics models such as flux normalization and deposited-charge closures should
retain the same physical meaning in 2D and 3D. Their interfaces should consume
physical quantities and solver-provided field/receiver context, rather than
depending on hard-coded two-dimensional array shapes. Likewise, the campaign
layer should not construct meshes or inspect field-array dimensions.

This is a forward-compatibility constraint, not a claim that today's code is
dimension-agnostic. The current canonical path still extracts runtime settings
from `temporal2d`, and scan coordinates include 2D-specific spacer fields. As
those interfaces are unified, new campaign-level contracts should avoid adding
further 2D assumptions; legacy 2D configuration can be adapted at the backend
boundary until a 3D backend is implemented.

```text
scientific proposal
  → scan ID
  → phase-space region (family)
  → fully specified cases (points)
  → canonical simulation execution
  → persisted results
  → comparison with reference data and article analysis
  → machine-checkable regression criteria
```

For example, a proposal to validate a Carboni limit would define the whole
family needed to test that claim. Each Carboni operating condition or geometry
within the selected region is a case. Running the scan executes all of its
cases and produces both the scientific evidence and repeatable checks for code
changes.

## Cases and phase-space coordinates

Each case is one fully resolved physical simulation point. Physical phase space
includes every physical choice that defines that point, including:

- detector geometry: gap count, gap and plate dimensions, domain, electrodes,
  spacer shape, size, layout, offsets, and feed geometry;
- materials: gas, glass, spacer, electrode, and feed constitutive properties,
  including dielectric and conductive properties;
- environment and source conditions: gas state, incident flux/profile,
  deposited-charge model, applied-voltage protocol, and other physical inputs;
- operating choices such as voltage and irradiation rate.

Geometry and material properties are both phase-space quantities. A quantity
may be fixed across a proposal's region or varied over an axis; fixed does not
make it less part of the physical point. Numerical policy—mesh, timestep,
nonlinear tolerances, and stopping criteria—is recorded separately from
physical phase space, while still being explicit and reproducible.

A proposal/scan may contain one case or many. A multi-case family can use independent
axes, coupled axes, or explicitly enumerated cases, but each expanded case must
record its complete resolved physical inputs rather than depend on an
undocumented default.

## Evidence and regression role

Each proposal states what it is intended to establish and how the result will
be judged. Its definition should identify, as applicable:

- the physical claim or model limit under study;
- the experimental data, analytical result, or independent reference used for
  comparison, including provenance and units;
- the observables, reduction method, tolerances, and validity domain;
- the required simulation outputs and recording policy;
- the article figures/tables or result files to produce;
- machine-checkable acceptance criteria that can detect unintended code
  changes.

The scientific run is the evidence-producing calculation. Regression tests
should check its resolved plan, data integrity, and agreed quantitative
criteria. Expensive scans need not run during every small unit-test invocation,
but they must remain runnable by their scan ID through the canonical launcher
and in deliberate validation/regression workflows.

The requested outputs belong to the scan definition because they determine
what the simulator must record. Request the primary state needed by the
analysis—for example, the full potential history `V(x,z,t)` or potential
history over a specified region—and only additional quantities that cannot be
reconstructed later from that state and its saved provenance. A request may
limit a history to a time window such as `t > t0` or prescribe an output
sampling interval. The plan must resolve these requests into explicit
recording requirements before simulation starts.

Do not store derived data redundantly when the requested primary state is
sufficient. In this EQS model, electric field is calculated from the potential
and mesh, so a saved potential history plus the mesh/geometry can support later
field maps and regional field histories. If only a spatial subset of potential
is retained, include enough neighboring mesh data for the requested discrete
derivatives. Downstream analysis derives article metrics and figures from the
persisted primary state and provenance; it does not rerun physics.

## One simulation entry point

New scientific simulations are launched through the canonical phase-space
script using the scan ID. The launcher resolves the scan's primitive output
request, executes its cases through `mrpc_sim.simulation`, and writes their
primitive outputs. After a successful run, it may launch the configured
proposal-specific analysis entry point as a separate process, passing the
persisted scan-results directory. It knows the entry-point location, but does
not import or call analysis implementation code. The simulation engine and
campaign layer never depend on analysis code.

Study-specific physics must extend the canonical configuration, WORLD, source,
recording, and analysis contracts. A new scientific question must not acquire a
separate user-facing solver or study runner. Historical scripts may remain in
`legacy/` for provenance, but they are not entry points for new proposals.

## Current repository state

The current implementation is a partial match:

- `configs/parameter_scans.json` contains labeled families with `fixed`,
  `axes`, and `coupled_axes`; `scan_region.py` expands them into
  `PhaseSpaceRegion` points, and the canonical launcher executes each point.
- The launcher accepts `--scan <id>`; a scan is the executable representation
  of a scientific proposal family.
- Scan definitions can now declare the currently supported primitive output
  histories/snapshots, and the runner no longer imports
  `mrpc_analysis.requirements`. Spatially restricted and time-windowed
  potential histories still need implementation. Proposal-specific analysis
  dispatch is a separate post-run subprocess configured by script path.
- Scan-level `outputs` currently requests full potential history and snapshots.
  The lower-level recording API retains compatibility options for other
  histories, but new proposals should request primary state and derive fields
  and other reconstructible quantities downstream. Spatial-region selection
  and time-windowed history retention still need implementation.
- The supported coordinate map does not yet expose every physical dimension as
  a phase-space coordinate. For example, gap count and domain width remain in
  the base config.
- Several focused study and validation scripts still provide their own
  top-level execution commands. Accepted new scientific cases must be migrated
  into the scan-labeled canonical route; historical reproduction scripts
  may remain legacy.
- Detector/material registry data and base-config values coexist. Proposal
  resolution must select or resolve them explicitly and persist the resolved
  physical point.
- Piecewise-constant HV/flux operation schedules are now resolved from scan
  definitions and applied at exact event times by the transient runner. The
  first direct-bias no-avalanche scan uses the scheduled HV step. Broader
  geometry/setup alternatives, automatic equilibrium-triggered transitions,
  and standard scheduled-flux proposals remain to be migrated or implemented.

The target vocabulary and semantics are therefore **scientific proposal → scan
ID → phase-space region → case → simulation result**. The scan catalog is the
current user-facing way to identify and run the scientific family.
