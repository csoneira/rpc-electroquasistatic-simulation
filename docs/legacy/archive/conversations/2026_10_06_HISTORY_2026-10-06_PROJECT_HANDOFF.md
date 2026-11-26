# Project handoff — 2026-10-06

This document is a continuity record for moving to a new chat without losing the technical decisions, corrections, validation results, and open threads from the recent discussions.

It is intentionally broader than a changelog. It records both what is implemented and the reasoning that must not be silently lost. If this document and the live code ever disagree, inspect the current branch and treat the code/tests as the executable source of truth; this file explains intent and history.

Branch at the time this handoff was prepared:

`feature/finite-gas-spacer-conductivity`

Branch head immediately before adding this handoff:

`8ee206a289276a330fa3e1f06d0f873549c37264` — `Use hardened Carboni production EQS runner`

## Non-negotiable working rules for the next chat

1. Use the actual distributed production EQS solver for detector-physics results. Do not replace a requested solver calculation with a reduced lumped stationary equation unless the user explicitly asks for a reduced analytic cross-check.
2. When plotting or reporting HV-source current, use the Dirichlet reaction current from the EQS residual, with an independent boundary-flux cross-check when possible. Do not infer the plotted solver current from `I=(V0-Vgap)/R`.
3. The primary numerical unknown is the nodal potential `V(x,z,t)`. Electric field, current, surface charge, rate-capability observables, etc. are derived from that solution.
4. The external voltage boundaries and the avalanche/rate-loading source are conceptually distinct. Applied HV is an external Dirichlet condition; `Phi*q_dep(E)` is an internal gas-facing interface source.
5. Do not interpret `src/mrpc_sim/transient2d.py` as the current physical model. It is the legacy cell-centered prototype. The production path is the nodal full-stack solver.
6. Do not overclaim repository edits, runs, or CI. Verify the live branch before stating that a file, commit, artifact, or result exists.
7. The internal-midplane / "parallelized HV" idea is explicitly on standby. Do not continue it unless the user explicitly returns to it.

---

# 1. Canonical EQS model and boundary/source semantics

The current production model is centered on:

- `src/mrpc_sim/model2d_nodal.py`
- `src/mrpc_sim/runner2d_nodal_adaptive.py`
- `src/mrpc_sim/rate_loading.py`
- `src/mrpc_sim/mesh2d.py`

The continuum electroquasistatic equation away from impressed deposition interfaces is

\[
\nabla\cdot\left[\sigma(\mathbf r)\nabla V+\epsilon(\mathbf r)\nabla\dot V\right]=0,
\]

with

\[
\mathbf E=-\nabla V.
\]

After finite-volume discretization, the production nodal model is

\[
\boxed{C\dot V+GV=I_{\rm dep}(V)}.
\]

The z mesh contains every material interface as an explicit node. A single nodal potential is shared across adjacent materials at an interface, so potential continuity is built into the unknown structure.

The true external Dirichlet boundaries in the ordinary detector are the bottom and top electrode rows:

\[
V(x,z_{\rm bottom})=0,
\qquad
V(x,z_{\rm top})=V_{\rm HV}.
\]

Lateral sides are insulating / zero normal total EQS current.

The rate-loading quantity is **not** an outer boundary condition. It is an impressed internal source applied pairwise to the two gas-facing interfaces of every gap. The code adds equal and opposite currents to the lower and upper interface nodes, so the source transfers charge across a gap rather than creating net charge in the detector as a whole.

The generic chain is

\[
\Phi\rightarrow q_{\rm dep}(E)\rightarrow j=\Phi q_{\rm dep}(E)\rightarrow I_{\rm dep}(V)\rightarrow V(x,z,t).
\]

At the discretized level the Newton solve is enforcing current conservation at every free node:

\[
\frac{C_{ff}}{\Delta t}(V_f^{n+1}-V_f^n)
+G_{ff}V_f^{n+1}+G_{fb}V_b-I_f(V^{n+1})=0.
\]

The initial state is the capacitive/electrostatic state obtained from

\[
C_{ff}V_f(0)=-C_{fb}V_b.
\]

Thus the full problem is an initial-boundary-value problem consisting of the bulk EQS equation, external voltage boundaries, side insulation, material-interface continuity, internal deposition/interface sources, and the initial electrostatic state.

## Important update relative to an older boundary-condition discussion

An earlier discussion described the gas and spacer as zero-conductivity in the canonical configuration. The current production solver is more general: gas and spacer conductivities are independently configurable through `sigma_gas_S_m` and `sigma_spacer_S_m`. The conceptual source-versus-boundary distinction above remains unchanged.

---

# 2. Potential map is a primary plot, not an optional derived diagnostic

A recent explicit requirement was to include a full map of the potential at every solver node because this is the most direct quantity returned by the EQS solve.

The conceptual hierarchy should be kept visible:

\[
V(x,z)\rightarrow \mathbf E=-\nabla V\rightarrow \mathbf J,\rho_s,I_{\rm HV},\ldots
\]

Therefore a standalone full-stack potential plot is now part of the intended visualization set.

Current implementation:

- `src/mrpc_sim/potential_plotting.py`
- `scripts/make_potential_maps.py`
- `tests/test_potential_plotting.py`
- `docs/visualization/POTENTIAL_MAP.md`

The plot uses the actual nodal arrays `x_nodes_m`, `z_nodes_m`, and `V` from `equilibrium_2d.npz`.

Plotting rules:

- no gas-only masking;
- no differentiation;
- no normalization by nominal field;
- no averaging;
- convert volts to kV only for display;
- use the complete stack, including glass, gas, and spacer regions;
- thin equipotential contours may be overlaid only as a visual aid.

A sequential colormap is appropriate for absolute potential. If a future study wants rate-induced changes, use a **separate** derived plot such as

\[
\Delta V=V_{\rm irradiated}-V_{\rm reference},
\]

but never substitute that for the raw `V(x,z)` plot.

---

# 3. Rate loading and the Lippmann–Riegler q(E,gap) closure

The production rate-loading architecture is deliberately pluggable. The physical identity is

\[
j=\Phi q_{\rm dep}(E),
\]

while the phenomenology belongs in the constitutive closure `q_dep(E)`.

Current built-in charge models include:

- `zero`
- `constant`
- `normalized_logistic`
- `tabulated`
- `lippmann_riegler_qEg_lut`

The last of these is now wired into `src/mrpc_sim/rate_loading.py` and can be used directly by `RPC2DNodalTemporal`.

The provisional Lippmann–Riegler lookup surface lives in:

`src/mrpc_sim/lippmann_riegler_lut.py`

Its source of truth is the digitized 0.1, 0.2 and 0.3 mm Fig. 11a family. Inside each native field range it uses monotone PCHIP interpolation in `log10(q)`. Shared low- and high-field log-q slopes are used to continue the source family without crossings. Intermediate gaps are interpolated in log charge; extrapolation outside 0.1–0.3 mm uses a fitted field-scaling exponent and is explicitly provisional.

A finite-width C-infinity smooth low-field turn-off is applied below the first-field support locus. This prevents an indefinitely non-zero avalanche tail without altering native source points.

For the production Newton Jacobian, the LUT closure reconstructs the absolute field from `E/E0` and uses a small central finite difference in physical field to obtain `dq/d(E/E0)`.

This closure is constitutive input to the EQS solver. It does **not** replace the EQS solver.

---

# 4. HV reaction current formalism

The Backward-Euler residual at a step is

\[
R^{n+1}=C\frac{V^{n+1}-V^n}{\Delta t}+GV^{n+1}-I_{\rm dep}(V^{n+1}).
\]

At fixed Dirichlet nodes, the residual is the external source reaction required to maintain the prescribed voltage. The implementation is in:

`src/mrpc_sim/hv_reaction.py`

Important functions:

- `backward_euler_reaction`
- `direct_boundary_flux_reaction`

Sign convention used in the project: positive reaction current means the external source injects conventional current into the detector.

For a trustworthy current result, compare the residual-based reaction current against the direct boundary-flux reconstruction and verify global current conservation.

This is the current that should be used in solver-generated I–V and current-versus-rate figures.

---

# 5. Carboni high-rate current discussion — critical correction and current implementation

A recent mistake was to answer a Carboni-style current question using the reduced stationary relation

\[
I=\Phi S q(E),\qquad V_{\rm gap}=V_0-RI.
\]

That is useful as a planar analytic diagnostic, but it is **not** acceptable as the main calculation when the point is to test this repository's distributed solver.

The user explicitly corrected this: use the solver.

The Carboni validation has therefore been moved to the production EQS path in:

`scripts/validation/run_carboni_lut_validation.py`

The script states the intended rule clearly: every plotted Carboni current-vs-flux and I–V marker is obtained from `RPC2DNodalTemporal`, and the external current is reconstructed from the Dirichlet reaction current. The lumped `Vgap=V0-RI` relation is not used to generate the plotted solver points.

Current setup in that script:

- one gas gap, 2 mm;
- two 2 mm resistive plates;
- effective bakelite resistivity `6e11 ohm cm`;
- active area `2500 cm^2`;
- the production 2D model uses 1 m out-of-plane depth, so an x-domain of 0.25 m represents the same 0.25 m^2 area;
- the geometry is planar and uniform, so one x element is sufficient for this particular validation;
- the Lippmann–Riegler `q(E,gap)` LUT is used as the production rate-loading closure;
- the stationary state is obtained with the production implicit Newton step in the `dt -> infinity` limit, implemented numerically with a very large timestep (`1e30 s`) so the `C/dt` term is negligible;
- both `backward_euler_reaction` and `direct_boundary_flux_reaction` are evaluated and checked against each other;
- reaction conservation, independent current reconstruction, and free-node residual tolerances are validated before accepting output.

The current branch also has a dedicated workflow:

`.github/workflows/carboni-production-eqs.yml`

When continuing this thread in a new chat, recheck the live workflow/artifact status rather than relying on any old statement that a run is complete.

---

# 6. Lippmann–Riegler validation already established

Historical benchmark geometry:

- gas gap: 0.3 mm;
- active area: 3 x 3 cm^2;
- one 3 mm resistive plate;
- epsilon_r = 8;
- rho = 1e12 ohm cm = 1e10 ohm m;
- 3 kV across the gap, nominal 100 kV/cm.

For constant deposited charge `q=3 pC`, the exact stationary expectation is approximately

\[
\Delta E/E_0 [\%] = -0.03\,\Phi,
\]

with `Phi` in Hz/cm^2 for the benchmark convention used in the project.

Representative numerical comparisons from the discussion:

- 20 Hz/cm^2: solver about -0.563821%, exact -0.6%;
- 100: -2.913078%, exact -3%;
- 200: -5.926390%, exact -6%;
- 300: -8.820673%, exact -9%.

For the field-dependent Fig. 3b-style benchmark, the discussed Monte-Carlo/reference field-loss values were approximately:

- 100: -2.368050%
- 200: -4.115897%
- 300: -5.469068%
- 400: -6.496476%
- 500: -7.448708%
- 600: -8.175411%

A pressure-mapped q(E) prediction gave approximately:

- 100: -2.449192%
- 200: -4.069547%
- 300: -5.221851%
- 400: -6.103220%
- 500: -6.985959%
- 600: -7.731451%

with RMS discrepancy around 0.326 percentage points in that comparison.

Reference digitization:

`docs/publication/reference_data/lippmann_riegler_2004_fig11a_digitized.csv`

The source-pressure mapping used in the project is

\[
E_{1013}=E_{970}\frac{1013}{970}.
\]

At 100 kV/cm the reconstructed charge is about 3.09 pC. The lowest mapped source field of the 0.3 mm family is about 59.20 kV/cm.

The exact-vs-expanded planar comparison was also checked. Representative 3 kV results discussed were:

- rate 0: exact 100.000 kV/cm, expanded 99.999900 kV/cm;
- 300: exact 94.778149, expanded 94.778095 kV/cm;
- 50 kHz/cm^2: exact 76.849925, expanded 76.849919 kV/cm;
- 1 MHz/cm^2: exact 70.630099, expanded 70.630096 kV/cm.

The expanded-minus-exact difference across the historical rate points was of order `1e-4` percentage points or smaller.

---

# 7. Spacer geometry discussion: disk spacer versus fishing line

An earlier dedicated discussion compared the existing profile-cut disk spacer with a fishing-line spacer.

The requested fishing-line model was a circular cross-section in the x-z profile, with diameter equal to the gap thickness so that the geometrical gap closure is the same.

The important physical point was that this must not be a cosmetic drawing change. The geometry and the active/blocked gas region must change consistently in the field model.

The four operating corners discussed were:

- Low-R + cosmic
- Low-R + 10 kHz/cm^2
- high-R / floating-glass-like + cosmic
- high-R / floating-glass-like + 10 kHz/cm^2

Requested figures included local reduced-field maps with a shared color scale and mean reduced field versus x, comparing disk and fishing-line cases for aligned and staggered layouts.

Qualitative takeaway from that study:

- the disk spacer gives a broad, strong local suppression / blocked-gap effect;
- the fishing line produces a much narrower lateral disturbance;
- however, the curved line profile can generate a stronger local field concentration around the line in the gas;
- therefore the line is not simply "less intrusive": it is less laterally extended but can be more locally field-enhancing.

The old conversation artifact was called `Check Spacer Pitch.txt`; this section preserves its substantive content in the repository.

---

# 8. Case / detector / material registry architecture

The user explicitly distinguished three levels:

- **material** = reusable constitutive parameters;
- **detector** = geometry + electrodes + material assignments, referenced by codename;
- **case** = operating-condition / phase-space scan over a detector;
- a **run** is one concrete expanded point from a case.

Conceptual chain:

`CASE -> DETECTOR -> MATERIALS -> run/config`

Registry files include:

- `configs/registry/materials.json`
- `configs/registry/detectors.json`
- `configs/registry/cases.json`

and fragment files of the forms:

- `*.materials.json`
- `*.detectors.json`
- `*.cases.json`

Core code:

- `src/mrpc_sim/registry.py`
- `scripts/registry.py`

The registry supports fragment loading with duplicate checking, ready/incomplete status, material/detector/case resolution, case expansion, and materialized point configs.

Do not invent missing parameters for incomplete detectors.

---

# 9. Internal-midplane / "parallelized HV" idea — explicitly on standby

The proposed experiment was to split each intermediate resistive glass plate into two half-thickness glass slabs and place a thin fixed-potential conductive sheet at the middle, at the nominal intermediate ladder voltage.

For a canonical 3-gap 0–9 kV stack this corresponds conceptually to fixed internal sheets around 3 kV and 6 kV, while the gas-facing surfaces remain dynamic.

The purpose was to test whether an internal current escape path helps the detector maintain nominal gas field at high rate.

A local 1D bulk diagnostic was performed starting from a nominal pre-biased state with exactly 3 kV per gap.

Representative equilibrium results discussed:

300 Hz/cm^2:

- ordinary gaps: 117.358714, 117.358714, 117.358714 kV/cm;
- embedded-midplane variant: 117.038501, 118.006643, 117.038501 kV/cm;
- mean ordinary 117.358714;
- mean embedded 117.361215.

50 kHz/cm^2:

- ordinary: 87.934595, 87.934595, 87.934595 kV/cm;
- embedded: 87.357119, 89.354185, 87.357119 kV/cm;
- mean ordinary 87.934595;
- mean embedded 88.022808.

1 MHz/cm^2:

- ordinary: 73.416332, 73.416332, 73.416332 kV/cm;
- embedded: 72.843575, 74.813360, 72.843575 kV/cm;
- mean ordinary 73.416332;
- mean embedded 73.500170.

Interpretation:

- the internal sheet helps the central gap but slightly worsens the outer gaps because it redistributes the resistive drops;
- under uniform irradiation, the two surfaces of an intermediate plate receive approximately equal/opposite deposition currents, so the internal sheet is mainly a current-transfer point rather than a strong net drain;
- in the simple fixed-current linear limit, the average resistive sag is essentially unchanged;
- nonlinear `q(E)` feedback partially cancels any local field recovery because a slightly larger field produces a larger deposited charge/current;
- halving a dielectric thickness does not by itself change the Maxwell relaxation time `tau = rho*epsilon`, because R halves while C doubles.

The user explicitly asked to put this idea on standby and return to it later. Do not continue optimizing or extending it until asked.

---

# 10. Parallel-plate chamber / Pestov feedback thread

Another conceptual thread concerned representing low-resistivity / metallic electrodes versus a Pestov-like resistive counter, including feedback toward instability or breakdown.

The important conclusion was that the governing EQS equation remains

\[
C\dot V+GV=I_{\rm dep}(V).
\]

Instability can arise from the constitutive source closure itself; a separate auxiliary current state is not fundamentally required.

A simple externally imposed particle-flux source `j=Phi*q_dep(E)` with bounded logistic/Lippmann-like q(E) cannot represent a truly self-sustained Townsend discharge.

A proposed future closure was a Townsend-feedback model with

\[
M=e^{\alpha d},
\qquad
M_{\rm fb}=\frac{M}{1-\gamma(M-1)},
\]

and breakdown condition

\[
\gamma(e^{\alpha d}-1)=1.
\]

The intended physical distinction is:

- metal parallel-plate chamber: field remains pinned by the source, so above the feedback threshold there is no finite avalanche equilibrium;
- resistive/Pestov counter: increasing current causes resistive voltage drop, which lowers field, lowers alpha, lowers feedback gain, and can quench/stabilize the discharge.

Linearized EQS around an operating point:

\[
C\dot{\delta V}=-(G-\partial I_{\rm dep}/\partial V)\delta V.
\]

Proposed naming from the discussion:

- `parallel_plate_chamber_metal`
- `pestov_counter_resistive`
- case `parallel_plate_breakdown_validation`

An earlier auxiliary-current prototype with an arbitrary current ceiling was considered exploratory and should not be treated as the formal model.

---

# 11. Microscopic deposition matrix K and publication positioning

The longer-term generalization of the scalar local deposited-charge closure is a species-resolved transfer kernel

\[
K_{ji}^{(\alpha)},
\]

interpreted as the mean surface charge density deposited in receiver surface bin `j` for species `alpha` per incident particle in source bin `i`, with units of C m^-2 particle^-1.

Then

\[
j_j^{(\alpha)}=\sum_i \Phi_i A_i K_{ji}^{(\alpha)}.
\]

The current local scalar model is the diagonal/local limit

\[
K_{ji}\rightarrow \frac{q_{\rm dep}(E_i)}{A_j^{\rm surf}}\delta_{ji}.
\]

The publication-level novelty discussed is:

1. extend exact planar layered Green-function / rate-capability physics to a numerical heterogeneous distributed EQS framework with arbitrary 2D geometry, epsilon, sigma, multigap stacks, spacers, finite conductivity, and floating plates;
2. generalize a scalar local `q_dep(E)` to a field-dependent, potentially species-resolved deposition kernel `K`;
3. later couple the electrical solution to mechanics, so that geometry evolves self-consistently.

Planned electromechanical chain:

\[
X\rightarrow E\rightarrow K[E,X]\rightarrow I_{\rm dep}\rightarrow EQS\rightarrow f_{\rm mech}\rightarrow u\rightarrow X'\rightarrow\cdots
\]

Relevant publication/planning documents already in the repo include:

- `docs/publication/EQS_AND_DEPOSITION_MATRIX_FORMALISM.md`
- `docs/publication/MICROSCOPIC_K_GENERATION_PLAN.md`
- `docs/publication/HIGH_RATE_AVALANCHE_MODELING_SUMMARY.md`
- `docs/publication/HIGH_RATE_AVALANCHE_MODELING_CONVERSATION_TRANSCRIPT.md`
- `docs/publication/INTRODUCTION_REMARKS_COARSE_GRAINED_SURFACE_DEPOSITION.md`
- `docs/publication/INTRODUCTION_REMARKS_TIMESCALE_SEPARATION_AND_AVALANCHE_OVERLAP.md`
- `docs/publication/SPACER_ALIGNMENT_RATE_MECHANICS_LITERATURE_REVIEW.md`
- `docs/publication/MULTIPHYSICS_EQS_MECHANICAL_COUPLING.md`
- `docs/publication/PUBLICATION_POSITIONING_VALIDATION_AND_MULTIPHYSICS_ROADMAP.md`

---

# 12. Current files and components that matter most when resuming

Core solver and physics:

- `src/mrpc_sim/model2d_nodal.py`
- `src/mrpc_sim/runner2d_nodal_adaptive.py`
- `src/mrpc_sim/mesh2d.py`
- `src/mrpc_sim/rate_loading.py`
- `src/mrpc_sim/hv_reaction.py`
- `src/mrpc_sim/lippmann_riegler_lut.py`

Primary-solution visualization:

- `src/mrpc_sim/potential_plotting.py`
- `scripts/make_potential_maps.py`
- `docs/visualization/POTENTIAL_MAP.md`

Carboni / high-rate current validation:

- `scripts/validation/run_carboni_lut_validation.py`
- `.github/workflows/carboni-production-eqs.yml`
- `configs/registry/carboni.materials.json`
- `configs/registry/carboni.detectors.json`
- `configs/registry/carboni.cases.json`

Registry:

- `src/mrpc_sim/registry.py`
- `scripts/registry.py`
- `configs/registry/*`

Publication / formalism docs:

- `docs/publication/*`

---

# 13. What the next chat should do first

When this project is resumed in a new chat:

1. fetch the live head of `feature/finite-gas-spacer-conductivity` before making assumptions;
2. read this handoff;
3. inspect the exact files relevant to the requested task;
4. if returning to Carboni/current work, use the production EQS runner and reaction-current outputs, not the reduced stationary shortcut;
5. if returning to visualization, treat `V(x,z)` as the primitive solution and preserve the standalone potential map;
6. if returning to the internal-midplane-HV idea, only then take it off standby and re-check the implementation/current-indexing assumptions for additional fixed internal electrodes;
7. keep numerical validation explicit and do not infer success from intent or unverified previous claims.

---

# 14. Historical discussion sources folded into this handoff

Two project text files supplied with the conversation were used as source material for this archive:

- `Check Spacer Pitch.txt` — disk-vs-fishing-line spacer comparison, requested operating corners, plotting requirements, and the qualitative conclusion about narrower disturbance but stronger local field concentration around a line.
- `Boundary Condition Analysis.txt` — detailed explanation of external Dirichlet boundaries versus the nonlinear internal avalanche/interface source, the free-node Backward-Euler/Newton residual, the initial capacitive state, and the warning not to interpret the legacy cell-centered prototype as the current model.

This handoff also folds in the subsequent discussions on Lippmann–Riegler validation, q(E,gap) reconstruction, HV reaction currents, Carboni-style current saturation, potential-map plotting, registry architecture, the midplane-HV experiment, Townsend/Pestov feedback, and the microscopic K / multiphysics roadmap.

The most recent user correction to preserve verbatim in spirit is simple: **the whole point of the current-validation exercise is to use this solver.** Any future reduced model should be clearly labeled as a cross-check, not substituted for the requested production calculation.
