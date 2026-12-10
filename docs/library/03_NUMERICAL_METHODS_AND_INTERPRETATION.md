# 3. Numerical formulation and interpretation

This chapter records numerical principles that remain useful across software revisions. It does not describe a particular source tree, file layout, command, runtime option, output format, or benchmark machine. Those are implementation details and do not belong in the scientific reference book.

## 3.1 Conservative spatial discretization

Spatial discretization turns local current continuity into a sparse system. For a passive material with conductivity σ and permittivity ε,

\[
\mathbf J=\sigma\mathbf E+\epsilon\,\partial_t\mathbf E,
\qquad \mathbf E=-\nabla V.
\]

Integrating current balance over control volumes or applying a weak form produces the semi-discrete equation

\[
\mathbf C\dot{\mathbf V}+\mathbf G\mathbf V=\mathbf I_{\rm dep}(\mathbf V,t).
\]

Here \(\mathbf C\) represents dielectric storage, \(\mathbf G\) passive conduction, and \(\mathbf I_{\rm dep}\) the signed current deposited on physical receiving interfaces. Floating conductors remain electrical unknowns unless a physical voltage boundary or circuit connection fixes them. Material interfaces require consistent normal-current fluxes; unresolved thin layers or contacts cannot be repaired by a smoother plot.

For a two-node link with conductance \(g\) and capacitance \(c\), the conservative contributions are

\[
g\begin{bmatrix}1&-1\\-1&1\end{bmatrix},\qquad
c\begin{bmatrix}1&-1\\-1&1\end{bmatrix}.
\]

Assembling such local balances or their finite-element weak-form counterparts yields sparse matrices. The matrix equation alone does not identify the discretization; claims about finite volume or finite elements must match the actual numerical construction.

## 3.2 Meshes and meaningful spatial statistics

Nonuniform meshes can reduce cost by placing resolution near interfaces, spacers, electrodes, and feeds. Refinement must represent the physical feature rather than silently alter its dimensions. A mesh indicator based on material-map changes is not a solution-error estimator; compare observables with a finer reference and refine time as well as space.

On a nonuniform grid, node-wise arithmetic means are generally not physical averages. Weight values by represented width, area, or volume. Report physically weighted gap means, percentiles, fractions below thresholds, integrated currents, and residuals. Pointwise extrema at ideal sharp corners or zero-radius contacts may be singular or mesh-sensitive; state a finite contact geometry or use robust nearby/profile observables.

## 3.3 Time integration and nonlinear coupling

For backward Euler over a step \(\Delta t\), the free-degree residual is

\[
\mathbf R(\mathbf V^{n+1})=
\left(\frac{\mathbf C}{\Delta t}+\mathbf G\right)\mathbf V^{n+1}
-\frac{\mathbf C}{\Delta t}\mathbf V^n
-\mathbf I_{\rm dep}(\mathbf V^{n+1},t^{n+1}).
\]

When deposited charge depends on the evolving field, this is nonlinear. A Newton method requires a Jacobian consistent with the field dependence of the source. If a future source operator is supplied by microscopic calculations, its dependence on the macroscopic field must be differentiated or otherwise coupled consistently; importing a table alone does not define a complete implicit solve.

Convergence of the nonlinear algebraic solve is distinct from timestep accuracy, spatial accuracy, uncertainty in physical inputs, and adequacy of the physical model. A small residual establishes only that the discretized equations have been solved to that tolerance.

## 3.4 Two-dimensional cuts and three-dimensional physics

A two-dimensional model may represent a translationally invariant structure or a plane cut through a three-dimensional geometry. Those interpretations are not equivalent. A cut transfers the intersected geometry and materials but omits currents and field variation transverse to the plane. Its out-of-plane depth must be explicit when converting current density to extensive current.

A finite disk, finite-width feed, or square chamber has genuinely three-dimensional current paths. A 2D section can be a useful controlled approximation, but cannot establish the finite-geometry result by itself. Dimensionality claims should describe the solved equations and domain, not the appearance of a plot.

## 3.5 Charge transfer as a source-to-receiver map

The general deposition problem can be represented by a response operator \(K\) that maps incident-particle source bins to physical receiving surfaces. If \(\dot{\mathbf N}\) is the incident event-rate vector and \(\mathbf A_R\) the receiver areas, then an illustrative map is

\[
\mathbf j_{\rm dep}=\mathbf K\dot{\mathbf N},\qquad
\mathbf I_{\rm dep}=\mathbf P\mathbf A_R\mathbf K\dot{\mathbf N},
\]

where \(\mathbf P\) maps receiving-surface contributions to electrical degrees of freedom. Source and receiver meshes need not coincide. The columns of the response must preserve signed charge and account for every physical destination. Charge intercepted by a dielectric spacer cannot be discarded or reassigned to glass without an explicit physical model.

This matrix formulation is an extensibility boundary between microscopic avalanche calculations and macroscopic electrical evolution. It can carry spatial redistribution, species, and correlations among charge destinations beyond a scalar mean \(q(E)\). Its scientific value is that improved microscopic response calculations can replace or refine the closure without changing passive EQS physics. A general external microscopic-kernel coupling remains a capability to demonstrate, not a result implied by writing the operator.

The event-level collected charge is not Ramo-induced readout charge. Whether independent-event averaging is valid depends on avalanche duration, ion-clearing time, and event spacing. If events overlap in the gas, the closure may require additional temporal state or correlations.

## 3.6 Passivity, reference potential, and checks

For a passive system with fixed boundary values, symmetric positive semidefinite \(\mathbf C\) and \(\mathbf G\), and no impressed source,

\[
U=\tfrac12\mathbf V^T\mathbf C\mathbf V,\qquad
\frac{dU}{dt}=-\mathbf V^T\mathbf G\mathbf V\leq0.
\]

This energy identity is a useful sign and stability check after accounting for boundary work. An isolated resistor-capacitor network has no absolute voltage reference: a common offset leaves branch differences unchanged, producing a constant-vector null mode. The physical circuit must provide a reference, or the model must state a gauge choice; an arbitrary numerical pin is not a substitute for circuit physics.

Useful verification checks include passive relaxation, agreement with an independently calculated stationary limit using the same closure, current and charge balance, spatial and temporal refinement, high-contrast material tests, and comparison to an independent discretization. Agreement between solvers verifies numerical implementation only when both solve the same equations; it does not independently validate shared physical assumptions.

### Newton convergence and solver diagnostics

Transient Newton uses explicit call arguments, then the resolved dimension-specific
`newton.tol_V` and `newton.max_iter`, then defaults of 1e-7 V and 20 iterations.
The proposal manifest records the effective settings per point. Convergence also
requires the absolute current imbalance at each free node to satisfy an absolute
tolerance of 1e-12 A plus 1e-8 times the magnitude of the local deposition current
and a floating-point allowance. For residual A·V − b − I, the allowance is
32 times machine epsilon times |A|·|V| + |b| + |I|, evaluated row by row to
account for cancellation. This is a nonlinear solve tolerance for the discrete
equations. Its absolute current floor is mesh dependent.

The sparse linear solver reports the relative 2-norm residual and the normwise
infinity-norm backward error. These describe the linear system solve. The
transient EQS residual tests the time-discrete current balance, while the
stationary residual omits the capacitive term and tests steady current balance.

### Production planar verification

Both production backends recover 3818.18 V immediately after a 6000 V step
for a 1 mm perfectly insulating gas gap between two 2 mm glass plates
(relative permittivity 7 and bulk resistivity 2.1e10 Ω cm). The series RC
model gives a gas voltage approaching 6000 V with a time constant of
approximately 0.02045 s. Tests compare every step through five time constants
against the exact backward Euler recurrence for one, two, and five gap cells.
They also require first-order convergence to the continuous exponential
when the timestep is halved. A separate uniform irradiation test checks
the stationary voltage against a scalar root with a known linear tabulated
charge law. These benchmarks verify the ideal planar electrical limit.

### Stationarity and floating charge

The equilibrium stop policy can use a scaled current balance at every free
node. Set `current_density_atol_A_m3` and/or `local_current_rtol`. The
absolute current allowance is the density tolerance times that node's dual
volume. The relative allowance is the relative tolerance times the sum of
the magnitudes of incident conductive currents and deposited current. The
implementation sums edge currents directly from voltage differences.
In 2D the dual volume uses the model's extrusion depth. This gives
consistent scaling for volume contributions and for equivalent planar
extrusions. Deposited current on an interface is an area contribution,
so the stop policy also accepts `surface_current_atol_A_m2`. This tolerance
is multiplied by the area of the assembled receiving patches at the node.
The volume, surface, and relative allowances are added in amperes. Applied
HV or flux changes reset the count of consecutive balanced steps, and the
equilibrium stop waits for all scheduled operations. Existing proposals can still use the legacy
`residual_inf_A` option by leaving the scaled settings unset.

These criteria test steady current balance at the applied voltage and flux.
The observation window used for HV cutoff and post-cutoff stopping instead
tests operational stability. A nonlinear transient step can satisfy its
time-discrete equations while both steady-state criteria remain unmet.

In a passive stationary solve, a free conductive component with no
conductive connection to a prescribed node retains its total capacitive
charge from the supplied seed or the electrostatic initial state. The solver
adds a charge constraint per component and verifies the original current
balance. It adds no conductivity. Irradiated cases start from the
electrostatic state when no seed is supplied. In an irradiated solve, a floating component retains its seed charge if its
area-weighted sum of deposition receiver coefficients is zero for every
enabled source column under both field polarities. The connectivity check uses
unit source amplitudes and the configured transport and receiver mapping. It
is independent of the seed field and the physical charge closure. This includes interior nodes of a perfectly insulating gas
gap subdivided into multiple intervals. The constrained Newton solve verifies
the original current balance and the charge constraints. A stationary
Jacobian that remains singular can still require transient continuation.

### 3D geometry and material assembly

Both 3D mesh construction and edge assembly use the same
`temporal3d.mesh.preserve_material_interfaces` setting. It defaults to true.
Turning off local refinement still anchors planar material boundaries, including
thin feed insulation, so a cell-centred raster can represent the layer before
the dual-face conductance and capacitance are assembled. Curved interfaces
remain raster approximations and require a resolution study.

### Regression gates

The active pytest suite runs on pushes and pull requests. Proposal fixtures select
the abstract experiment and dimension independently. Store fixtures use the
current manifest schema and execution digest so they test result integrity and
resume compatibility, rather than failing before those checks. Carboni and
Abbrescia remain manual production proposal workflows. Historical Mariana
presentation workflows are archived under `legacy/workflows`.

### Cached direct solutions

Both backends verify cached capacitance and passive-step solutions against the
original matrix and right-hand side. Reusing an LU factor or equilibrating the
matrix does not change the acceptance test. Stationary solver configuration is
selected from the actual backend. The base-preconditioned 3D GMRES identifiers
refer to transient matrices. Stationary solves accept direct or generic GMRES
and report a configuration error for transient-only choices.

### Adaptive temporal accuracy

The driver compares one backward Euler step of duration h with two steps
of duration h/2. Their difference estimates the leading local error of
the two-half-step solution because backward Euler is first order. The
driver accepts that solution only when the maximum nodal difference,
divided by `potential_atol_V + potential_rtol * max(abs(V_old), abs(V_new))`,
is at most one. The defaults are 1 V and 1e-3. Attempts record the
normalized estimate in the timing log. Gap field variation is retained
as a diagnostic and limits step growth. Scheduled changes are applied at
their exact time after the preceding step completes under the old settings.
An error above tolerance at the minimum or event-limited timestep terminates
the run. Production driver tests verify first-order convergence in both
dimensions, event alignment, rejection, and successful retry.

The Lippmann–Riegler and LIP monogap equilibrium proposals now combine scaled
current balance with a 10 s voltage observation window. Their current tolerances
are 1e-4 A/m³ for volume, 1e-8 A/m² for surfaces, and 1e-3 relative. The voltage
test requires the full excursion at every node over the window to be at most
0.1 V. The driver linearly interpolates the state at the window start and
waits until the window lies entirely after the most recent HV or flux change.
The potential history is recorded for this check and can be inspected later.
These are operational stopping tolerances. The finite window does not bound
the distance to the asymptotic voltage in the presence of slower modes.
The settings have not yet been assessed in production reruns.

### Nonlinear irradiated transient and stationary policy

A planar rate-step regression compares the production transient against an
independent scalar integration of the series stack. For gap voltage Vg,
applied voltage Vhv, plate resistance-area product R, and relaxation time
tau, the equation is tau dVg/dt = Vhv − Vg − R j(Vg). The tabulated charge
slope changes during the transient. Tightening the step-doubling voltage
tolerance from 2 V to 0.02 V reduces the maximum errors at the sampled times
by more than a factor of two for both gas voltage and deposited current in
both dimensions.

The direct stationary solve reads `temporal2d.stationary` or
`temporal3d.stationary` according to the active backend. It defaults to
direct linear solves, a voltage tolerance of 1e-8 V, and 60 Newton
iterations. Explicit arguments override these settings. Transient
`newton` settings apply only to time stepping. Stationary GMRES is available
via the stationary block. Its preconditioner applies to the stationary
Jacobian rather than a timestep-dependent matrix.

The canonical planar Lippmann–Riegler 3D rerun reached the combined cut in
all 14 cases over 31.1–59.4 s of simulated time. The largest saved final
10 s excursion was 0.062 V. An independent check of the stored endpoints
also passed the scaled current criterion. The 2D reference with the
Lippmann–Riegler closure at 100 Hz/cm² passed at 28.58 s with a 0.079 V
window excursion. These checks cover planar cases and leave the spacer
and external feed configurations for spatial verification.

### Spatial verification pilot

The 6 mm 3D external-feed, disk, and fishing-line pilots compare three
target mesh spacings with geometry anchors fixed. The finest mesh is also
compared with 2 mm of extra exterior space on each side. Reproduce the
12 cases with:

```sh
PYTHONPATH=software/src OPENBLAS_NUM_THREADS=1 python software/benchmarks/spatial_verification.py --output results/spatial_verification/20261202/pilot.csv
```

| Geometry | Mean active gap field, medium to fine | Mean active gap field, larger exterior | Terminal capacitance, medium to fine | Terminal capacitance, larger exterior |
|---|---:|---:|---:|---:|
| External feed | −2.21% | −10.71% | −0.19% | +1.26% |
| Disk spacer | +2.74% | −2.92% | −2.46% | +20.02% |
| Fishing line | +1.93% | −2.96% | −2.01% | +19.90% |

These are initial electrostatic results immediately after the HV step.
The mean excludes blocked source patches. The deposited current at this
state was zero under the configured closure, so the pilot does not test
nonzero deposited-current convergence. All four external-feed DC solves
were rejected by the direct residual check. Backward errors were below
3e-18 while residuals relative to the right-hand side ranged from 0.24
to 97. This discrepancy points to the need to examine the conditioning
and physical edge-current balance before reporting leakage. The field
and capacitance differences also show that larger exterior domains and
further mesh refinement are needed before drawing convergence conclusions.

#### Exterior extension and feed DC diagnostic

At the finest pilot spacing, increasing exterior padding from 2 to 4 mm
changed the disk and fishing-line mean fields by −0.36% and −0.43% and
their terminal capacitances by +2.67% and +2.68%. The external-feed
capacitance changed by +0.21%, but its mean initial gap field still fell by
9.40%. These figures describe sensitivity to the tested boundary locations.

The feed diagnostic reconstructs branch currents as conductance times node
voltage difference, then sums them with extended-precision arithmetic.
The unchecked finite-lead LU on the terminal-connected subgraph had a
relative matrix residual of 1.5e-15, yet its largest free-node branch-current
imbalance was 9.5e-8 A and its terminal currents did not balance. Extended
precision in summation cannot recover voltage differences already lost in
the stored absolute potentials.

In a separate ideal-conductor approximation, collapsing conductance edges
above 1e-4, 1e-2, or 1 S selects the same 530 edges. Combining each such
component into one node allows the terminal current to be evaluated on
its boundary. This gives 6.900–6.907 fA over three meshes, with free-node
imbalance below 3e-23 A. This is a reduced-model diagnostic, not validation
of the finite-conductivity production leakage calculation.

```sh
PYTHONPATH=software/src OPENBLAS_NUM_THREADS=1 python software/benchmarks/spatial_verification.py --extend-exterior-mm 4 --output results/spatial_verification/20261202/exterior_extension.csv
PYTHONPATH=software/src OPENBLAS_NUM_THREADS=1 python software/benchmarks/feed_dc_diagnostic.py --output results/spatial_verification/20261202/feed_dc_diagnostic.csv
```

All 14 canonical planar Lippmann–Riegler 2D cases subsequently passed the
scaled current and 10 s voltage-window cuts. The stored endpoints were
independently checked. They span 26.98–51.36 s of simulated time, and the
largest final-window excursion was 0.079 V.

#### Finite lead currents and fixed-interior exterior sweep

The follow-up benchmark solves the finite-conductance network using
a split voltage V = Vref + δV. The ideal-conductor solution provides Vref.
The full, uncontracted conductance matrix acts on δV. The right-hand side
is minus the free-node edge-current balance of Vref. Branch currents
use g[(Vref_i − Vref_j) + (δV_i − δV_j)]. Keeping the two differences
separate avoids rounding away the lead drop. Disconnected passive components
make no contribution to terminal leakage in this benchmark.

The analytical lead-plus-leakage series circuit matches both terminal
currents at conductance contrasts from 1e6 to 1e18. On the three external-feed
meshes, the finite-lead currents are 6.8997–6.9066 fA. The largest free-node
current imbalance is below 3e-28 A, and the supply and return agree within
6e-28 A. This is a verified calculation for the pilot network. The production
stationary API still returns a single absolute voltage array, which cannot
represent the small corrections needed to reconstruct these currents.

A frozen-interior sweep retains every original coordinate and material cell
and adds mesh intervals only outside the original WORLD. At 2, 4 and 6 mm of
padding, the mean active initial gap field is 0.05016, 0.04548 and
0.04322 kV/cm, respectively. The 4-to-6 mm change is about 5%, while the
terminal capacitance changes by 0.04%. The remaining field sensitivity is
therefore attributable to the exterior extension rather than remeshing
inside the original WORLD.

```sh
PYTHONPATH=software/src OPENBLAS_NUM_THREADS=1 python software/benchmarks/feed_dc_diagnostic.py --output results/spatial_verification/20261202/feed_dc_split_voltage.csv
PYTHONPATH=software/src OPENBLAS_NUM_THREADS=1 python software/benchmarks/spatial_verification.py --freeze-feed-interior --extend-exterior-mm 2 4 6 --output results/spatial_verification/20261202/exterior_frozen_feed.csv
```

#### Active spacer stationary mesh check

The active disk and fishing-line checks use the production 3D geometry,
material assembly, deposition operator, and stationary solver at 1000 Hz/cm²
and 2000 V/gap. The Lippmann–Riegler table gives zero charge over nearly all
of this pilot's initial field range, so this numerical check deliberately
uses the existing constant-charge closure with 45.0917 pC/event. This is a
controlled nonzero-source forcing, not a detector-response prediction or a
validation of that charge at a 0.2 mm gap. The passive stationary solution
on the same mesh supplies the field reference for the rate-induced sag.

| Spacer | Nodes, medium → fine | Active current | Passive-to-active mean field sag, medium → fine | Relative change in sag |
|---|---:|---:|---:|---:|
| Disk | 7,752 → 12,936 | 15.88 nA | 8.506 → 8.509 kV/cm | 0.044% |
| Fishing line | 6,084 → 9,600 | 15.52 → 15.56 nA | 8.356 → 8.368 kV/cm | 0.147% |

All six stationary solves converged in 2–3 Newton iterations. Their largest
free-node current residual was below 4e-23 A. The active-area 10th, 50th and
90th field percentiles changed by less than 0.007 kV/cm between the medium
and fine levels. These results establish mesh stability for this
small controlled forcing and geometry; they do not establish WORLD-size
convergence, temporal accuracy, or physical spacer response. The tested
spacer area changes slightly with mesh rasterization, which is why the active
area and blocked area are retained in the output table.

The default 10 nV stationary voltage-update tolerance stagnated on one medium
mesh after the current residual had fallen below 3e-23 A. The benchmark uses
an explicitly recorded 1 μV update tolerance, still far below its field
observables, for every case to keep the comparison consistent.

```sh
PYTHONPATH=software/src:software/benchmarks OPENBLAS_NUM_THREADS=1 python3 software/benchmarks/active_spacer_verification.py --output results/spatial_verification/20261202/active_spacers.csv
```

#### Active spacer sensitivity to WORLD size

The exterior sweep starts from the coarse mesh for each spacer. It keeps
all original mesh coordinates and material cells and adds intervals only
outside the original WORLD. The applied voltage, incident flux, and fixed
charge per event match the active spacer mesh check. Each run compares the
irradiated stationary field with the zero-flux stationary field on that same
mesh. The initial field is also recorded to track sensitivity at HV turn-on.

```sh
PYTHONPATH=software/src OPENBLAS_NUM_THREADS=1 python3 software/benchmarks/active_spacer_verification.py --exterior-mm 2 4 6 --output results/spatial_verification/20261203/active_spacers_exterior.csv
```

| Spacer | Mean rate-induced sag at 0, 2, 4 and 6 mm padding (kV/cm) | Change from 4 to 6 mm |
|---|---|---:|
| Disk | 8.319, 8.010, 8.010, 7.973 | −0.45% |
| Fishing line | 8.141, 7.844, 7.843, 7.809 | −0.44% |

All eight cases converged with free-node current residuals below 7.4e-23 A.
Active area and deposited current were constant to rounding. The largest
extension reduced the sag by about 4% relative to the original WORLD.
Added intervals were at most 3 mm to limit stationary factorization cost.
The 4 to 6 mm comparison also coarsens those added intervals from about
2 mm to 3 mm. The resulting sub-percent changes measure sensitivity to
this combined change. Separate exterior mesh refinement is needed to
quantify the boundary placement error alone.

#### Separate checks of boundary placement and exterior spacing

At a fixed 2 mm exterior spacing, moving the boundary from 4 to 6 mm
changed the steady mean sag by at most 2.7e-6 kV/cm across the two
spacers. The initial mean gap field changed by about 0.009 kV/cm.
This comparison holds the original mesh and the 4 mm of added cells
fixed. The earlier approximately 0.45% change in steady sag therefore
does not persist when exterior spacing is held fixed.

```sh
export PYTHONPATH=software/src OPENBLAS_NUM_THREADS=1
python3 software/benchmarks/active_spacer_verification.py --exterior-mm 4 6 --exterior-spacing-mm 2 --output results/spatial_verification/20261203/active_spacers_spacing_2mm.csv
python3 software/benchmarks/active_spacer_verification.py --exterior-mm 6 --exterior-spacing-mm 1 --output results/spatial_verification/20261203/active_spacers_spacing_1mm.csv
```

At fixed 6 mm padding, halving the exterior spacing from 2 to 1 mm
increased mean steady sag from 8.00956 to 8.06276 kV/cm for the disk
and from 7.84341 to 7.89469 kV/cm for the fishing line. These changes
are 0.66% and 0.65%. Across the two spacers, the steady 10th, 50th
and 90th percentiles shifted by at most 0.017, 0.019 and 0.134 kV/cm,
respectively. The initial mean field rose by 0.114 and 0.106 kV/cm.
All stationary current residuals were below 5.5e-23 A. The measured
spacing dependence is larger than the boundary dependence at 2 mm
spacing. Further refinement would be needed to bound the remaining
spacing error.

#### Active spacers with field-dependent deposited charge

The 3D benchmark uses the Lippmann–Riegler table at 0.2 mm, 1013 mbar,
3600 V/gap and 1000 Hz/cm². A uniform planar stack with two 1 mm glass
plates and insulating gas independently verifies the stationary balance
(V_g + 2\rho t\Phi q(V_g/g) = V_{\mathrm{HV}}). The scalar reference
interpolates the CSV directly. Both calculations give 3456.594696 V
across the gas, with a maximum nodal-column difference below 1e-9 V.

| Spacer | Deposited current, medium → fine (nA) | Mean sag, medium → fine (kV/cm) | Fine 10th percentile (kV/cm) |
|---|---:|---:|---:|
| Disk | 12.3898 → 12.3959 | 6.60781 → 6.60994 | 172.89965 |
| Fishing line | 12.1676 → 12.1894 | 6.51765 → 6.52497 | 172.89571 |

The fine-mesh sag difference is 0.085 kV/cm, larger than either
medium-to-fine shift. The 10th-percentile difference is only 0.004 kV/cm,
comparable to the refinement shift. All four active solves converged
with residuals below 2.7e-19 A. Active stationary fields stayed below
176 kV/cm, within the table's 0–200 kV/cm range. The lower total current
for the fishing line accompanies a smaller active area and a slightly
higher mean charge per event. These runs use the original WORLD and
binary spacer mask. The earlier exterior sweep used constant forcing,
so it does not bound exterior error for this closure.

```sh
PYTHONPATH=software/src OPENBLAS_NUM_THREADS=1 python3 software/benchmarks/active_spacer_verification.py --field-dependent --output results/spatial_verification/20261203/active_spacers_tabulated.csv
```

#### Boundary and exterior spacing with the field-dependent closure

This sweep holds the coarse detector mesh fixed within each spacer
geometry. It uses the same lookup table, 3600 V/gap and 1000 Hz/cm²
as the preceding nonlinear benchmark. The coarse baseline is included
because the preceding medium-to-fine sweep used different detector meshes.

```sh
export PYTHONPATH=software/src OPENBLAS_NUM_THREADS=1
python3 software/benchmarks/active_spacer_verification.py --field-dependent --exterior-mm 4 6 --exterior-spacing-mm 2 --output results/spatial_verification/20261203/tabulated_exterior_2mm.csv
python3 software/benchmarks/active_spacer_verification.py --field-dependent --exterior-mm 6 --exterior-spacing-mm 1 --output results/spatial_verification/20261203/tabulated_exterior_1mm.csv
```

| Padding and exterior spacing | Disk minus line mean sag (kV/cm) | Disk minus line deposited current (nA) | Disk minus line field P10 (kV/cm) |
|---|---:|---:|---:|
| Original WORLD | 0.107497 | 0.258202 | 0.030622 |
| 4 mm padding, 2 mm cells | 0.102185 | 0.264398 | 0.044271 |
| 6 mm padding, 2 mm cells | 0.102185 | 0.264398 | 0.044270 |
| 6 mm padding, 1 mm cells | 0.103048 | 0.263308 | 0.041858 |

At 6 mm padding, refinement increased the individual sags by 0.0342
and 0.0333 kV/cm, with a change of only 0.00086 kV/cm in their
difference. All reported active solves converged with residuals below
1e-22 A. The sign of the mean-sag difference is stable across both
the detector refinement and exterior sweeps. The P10 difference is
sensitive to detector resolution. The finest detector mesh and the
refined exterior were assessed in separate sweeps.

### High-contrast passive DC current API

The production Step-2 module `passive_dc.py` exposes a separate
`solve_passive_dc_currents(model, reference_V)` API for zero irradiation.
It operates on the original finite-conductance edges, retains reference and
correction separately, returns oriented edge currents and nodal/terminal
currents, and checks local and terminal current conservation. The reference
must satisfy the prescribed terminal potentials. Disconnected components
carry zero DC current; their potentials are arbitrary, not charge-conserving
states. This API is not a transient initializer, does not alter the existing
stationary voltage API, and does not yet serialize split states. The spatial
benchmark uses the same numerical core. Analytical series cases at contrasts
up to 1e18 are included in pytest.

### Split-potential transient coordinates and switching

The opt-in transient solver in `split_eqs.py` retains two float64 vectors,
V = V_ref + δV. An electrical edge difference is computed as
(V_ref,i − V_ref,j) + (δV_i − δV_j), not by subtracting two rounded
absolute potentials. This matters when a finite copper lead carries a
small current at kilovolt bias: a single floating-point spacing in
absolute voltage can be much larger than the physical conductive drop.

The optional conductance threshold selects connected reference-coordinate
components. Reference values are flat within selected components, but
physical voltages are not constrained to be equal: all original C and G
edges remain, and corrections carry the finite voltage differences.
Components containing unequal prescribed terminal voltages cannot be
flattened. The threshold is in S (edge conductance, not bulk conductivity
in S/m); 1 S was used in the documented finite-feed case, with selected
edges ≥5.8e6 S and unselected edges ≤2.38e-8 S. It is not a universal
material threshold.

An ideal prescribed-HV event satisfies (C ΔV)_free = 0, with terminal
charge impulses rather than finite-time currents. A spatially nonuniform
capacitive jump may destroy the flat reference convention. With grouping
enabled, the implementation transfers the pair to new coordinates:
δV' = (V_ref − V'_ref) + δV, using extended precision for the transfer.
The rounded companion selects reference coordinates only; it is not the
physical initial state. The original realized impulse is recertified
after transfer, and a failed certificate rejects the event. Flux-only
events leave the pair unchanged. Within an accepted implicit advance,
the reference remains fixed, allowing backward-Euler increments to use
the correction differences.

Evidence and limits: [RPC-037](../audit/reports/RPC-037.md) to
[RPC-041](../audit/reports/RPC-041.md) verify seeded finite-feed irradiation and
dark recovery. [RPC-044](../audit/reports/RPC-044.md) shows that a 10 s smoothstep
staircase alone did not resolve the first post-HV-event solve.
[RPC-045](../audit/reports/RPC-045.md) restored the coordinates and reduced the
normalized current error from 4.96e7 to 6.47e-4 for the same 2 ms
advance, independently certified against the original post-event state.
[RPC-046](../audit/reports/RPC-046.md) accepted the first event and six following
adaptive steps, but rejected the second event (local residual
3.07e-29 C exceeded 1.25e-29 C). Full finite-feed switching remains
experimental. The charge tolerance was not relaxed. Smoothstep is a
phenomenological waveform, not a measured supply response or guaranteed
numerical cure. No full-cycle or general 3D certification follows.

The stored final pair is authoritative; rounded histories/snapshots
are visualization views, not precision electrical histories or restart
states. Common derived schema 6 omits split historical electrical
diagnostics and uses the final pair for closure coverage. Accepted
terminal reaction integration is a separate actual-trajectory product.

#### Combined detector and exterior refinement

The active-spacer benchmark now accepts an explicit detector mesh level
(coarse, medium, fine), including when exterior padding is requested.
For example, the following command combines the finest existing detector
mesh with a 1 mm exterior spacing and 6 mm padding, retaining the original
fine mesh coordinates and material raster:

```sh
PYTHONPATH=software/src OPENBLAS_NUM_THREADS=1 python software/benchmarks/active_spacer_verification.py --field-dependent --mesh-level fine --exterior-mm 6 --exterior-spacing-mm 1 --output results/spatial_verification/combined_fine_1mm.csv
```

This is a proposed verification run, not a reported result. Repeat with
2 mm and, if feasible, 0.5 mm exterior spacing, and increase the padding
at fixed spacing. The CSV has a companion manifest recording the input
digest, source commit, benchmark hashes, effective configurations, mesh
axis hashes, environment and output checksum. A manifest marked running
is not evidence of a complete sweep.

New point stores use schema 3 with raw payload SHA-256 checksums. Legacy
schemas 1 and 2 remain readable for analysis, but are not checksum-verified;
legacy schema 2 seeds remain readable for compatibility. Reuse and wall-clock
resume require the current schema. A replacement invalidates the previous
manifest before writing payloads and atomically publishes the new manifest
last. This does not provide multi-writer locking or preserve the previous
result if an overwrite is interrupted.

### Runtime charge-table support policy

Tabulated q(E,P,g) closures now accept `rate_loading.tabulated_qEg_lut.out_of_support`:
`warn` (default), `allow` (explicit endpoint extension), or `error` (reject).
The policy covers gap and pressure outside the tabulated range and actual
field evaluations above the support of any contributing interpolation curve.
Low-field zero remains the prescribed turnoff convention, including startup.
Warn and allow produce exactly the same numerical charge and derivative as
previously. Strict mode may reject intermediate nonlinear trial states;
select it deliberately. These controls describe numerical table support,
not experimental validity of the table or its preparation assumptions.
