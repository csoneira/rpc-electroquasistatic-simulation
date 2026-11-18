# PRIORITY / FUTURE CHECK: Das et al. 2022 spacer-resistivity, RPC-current, and local-field validation

**Status:** PRIORITY / FUTURE VALIDATION — NOT YET EXECUTED  
**Scope of this file:** preparation only. No new simulation, scan, validation script, digitization, or result is introduced here.  
**Target paper:** S. Das, J. Datta, N. Majumdar and S. Mukhopadhyay, “Studies on electrical properties of Resistive Plate Chamber (RPC),” *Journal of Instrumentation* **17** (2022) P09041. DOI: <https://doi.org/10.1088/1748-0221/17/09/P09041>, arXiv: <https://arxiv.org/abs/2204.12986>.

## 1. Why this is a priority validation

Das et al. is unusually close to the passive electrical part of the present project. Their FEM model is organized around full current conservation and finite electrical properties of the RPC electrodes, gas and spacers. They use it to study dark current, electrode-potential redistribution and the resulting gas-gap electric field.

The production model in this repository now solves the complete x-z detector as a coupled electroquasistatic system,

\[
C\,\frac{dV}{dt}+GV=I_{\rm dep}(V),
\]

with piecewise finite conductivity and permittivity in the modeled material regions. In the source-free limit,

\[
I_{\rm dep}=0,
\]

the stationary problem is exactly the passive current-conservation problem needed for a direct test of the main Das spacer-material conclusions.

This repository also has a particularly useful unifying observable that should be made central to this comparison: the **current flowing through the external RPC electrodes**, i.e. the chamber-level “RPC current”. The production final-state diagnostics already persist

```text
bottom_electrode_current_A_per_m_depth
top_electrode_current_A_per_m_depth
electrode_balance_rel
```

for every completed point. For a balanced stationary solution, define the validation observable

\[
I_{\rm RPC}
=\frac{1}{2}\left(|I_{\rm bottom}|+|I_{\rm top}|\right),
\]

reported in A per metre of modeled out-of-plane depth. The top/bottom mismatch must be checked through `electrode_balance_rel`; the mean must not be used to hide a conservation failure.

This gives a clean hierarchy for the future validation:

```text
material resistivities / geometry
        -> local conductive-current paths around spacers
        -> local electrode-potential loss
        -> local gas-field distortion
        -> total electrode / RPC current
```

The chamber-level current and the local spacer diagnostics must be interpreted together. A match in total current alone is not sufficient because different current paths can produce similar totals.

## 2. Das conclusions that must be tested

The following are the specific conclusions to validate. They should be treated as externally defined targets, not as assumptions to be built into the model.

### 2.1 Preferential dark-current path through spacers

For the glass-RPC configuration studied by Das et al., the gas is assigned a much larger bulk resistivity than the spacer material. Their current-density maps show that a large fraction of the dark current preferentially uses the button and side spacers rather than the gas volume.

**Future repository test:** in a source-free stationary calculation, reconstruct the conductive current density

\[
\mathbf J_{\rm cond}=\sigma\mathbf E
\]

from the persisted final field and the resolved material properties, and explicitly integrate the normal conductive flux through selected cross-sections of:

- the button-spacer surrogate;
- the side-spacer surrogate, if included in the validation WORLD;
- the gas region away from spacers;
- the external electrodes for the total `I_RPC` check.

The analysis must use signed normal flux for current partitioning. `sigma*|E|` is useful as a local magnitude diagnostic but is not a replacement for an integrated current through a defined surface.

### 2.2 Spacer resistivity as a strong control of RPC dark current

Das et al. report that increasing spacer bulk resistivity can reduce the total dark current much more strongly than a comparable percentage increase of electrode bulk resistivity in their studied parameter range. Their figure 11 varies electrode and spacer volume resistivity separately.

**Future repository test:** perform two matched one-coordinate scans around the paper reference point:

1. vary `rho_electrode` with `rho_spacer` fixed;
2. vary `rho_spacer` with `rho_electrode` fixed.

For every point report at least:

- `I_RPC`;
- fractional change in `I_RPC` relative to the reference point;
- local spacer-current integrals;
- center and spatial distribution of electrode potential;
- gas-field distribution and near-spacer metrics.

The qualitative acceptance criterion is that the production solver independently recovers the ordering of sensitivities reported by Das et al. A quantitative comparison to their figure 11 should be attempted only after the reference geometry and plotted points have been extracted into repository reference data.

### 2.3 The ratio `rho_spacer / rho_electrode` as a governing variable

A central Das conclusion is that the relative spacer/electrode bulk resistivity is a key control parameter for potential and field uniformity. Their paper contrasts ratios of order `10` and `1e3` and concludes that a spacer resistivity roughly three orders of magnitude or more above the electrode resistivity is favorable for maintaining a uniform potential/field in the studied RPC.

**Future repository test:** introduce a validation coordinate

```text
rho_spacer_over_rho_electrode
```

or an equivalent coupled pair of existing resistivity coordinates. At minimum include

```text
10
1e2
1e3
1e4
1e5
```

with denser sampling around `1e3` if the transition is not already resolved.

Do not infer a universal `1e3` design rule from a successful reproduction. The acceptance target is that, for the Das-like geometry and boundary conditions, the present independent solver reproduces the same trend and approximately the same transition scale. The ratio should then be rescanned in the project’s own MRPC geometries as a separate design study.

### 2.4 Local field distortion must be checked specifically around spacer boundaries

Das et al. show field maps for different spacer/electrode resistivity ratios and explicitly examine the recovery of the gas field with distance from a button-spacer edge and from the corner of a side spacer.

A global mean field is therefore inadequate for this validation.

**Future repository test:** for every resistivity-ratio point, calculate local field observables around each modeled spacer:

- full x-z map of `|E|/E0` in gas;
- `Ex/E0` and `Ez/E0` maps, not only magnitude;
- line/profile of `|E|/E0` versus signed distance from the spacer boundary;
- near-spacer P01/P05/P50/P95/P99 distributions;
- RMS fractional deviation from nominal;
- P95 absolute fractional deviation from nominal;
- fraction of gas area below selected thresholds such as `0.95 E0` and `0.90 E0`;
- recovery distance to a predefined field-uniformity band, for example the nearest distance beyond which `|E/E0 - 1| < 1%` remains satisfied over the chosen profile.

Pointwise maxima at idealized contacts must not be an acceptance observable. Existing project work has already established that ideal tangent/contact peaks are mesh/contact-model sensitive. The comparison should emphasize profiles, percentiles and finite-distance recovery.

### 2.5 Electrode-potential redistribution must be compared directly

The physical chain in Das et al. is not only `spacer resistivity -> dark current`; the increased current produces a potential loss on the resistive electrode, which changes the gas field.

The future analysis must therefore include potential observables from the persisted `potential_V` field:

- electrode potential along x on the gas-facing surfaces;
- center potential relative to the applied coating potential;
- near-spacer potential gradients;
- maximum and percentile potential deficit relative to the far-field electrode potential;
- correlation between local potential deficit, local spacer current and local gas-field distortion.

The validation should demonstrate the complete causal chain rather than matching isolated plots.

## 3. The RPC current should be the primary unified scalar observable

The repository already persists the external electrode currents from the production EQS conductance operator. This is preferable to inventing a new surrogate scalar for the Das comparison.

For each stationary validation point, the analysis table should contain

```text
point_id
rho_electrode_ohm_cm
rho_spacer_ohm_cm
rho_spacer_over_rho_electrode
sigma_gas_S_m
applied_voltage_V
bottom_electrode_current_A_per_m_depth
top_electrode_current_A_per_m_depth
I_RPC_A_per_m_depth
electrode_balance_rel
I_spacer_button_A_per_m_depth
I_spacer_side_A_per_m_depth
I_gas_A_per_m_depth
spacer_fraction_of_RPC_current
center_electrode_potential_V
field_P05_over_E0
field_P50_over_E0
field_P95_over_E0
near_spacer_P95_abs_deviation
field_recovery_distance_mm
stationary_residual_rel_gap_current
```

Not every current-partition column can be produced without a small new analysis routine, but no new electrical law is required. The primitive final state already contains the potential, element `Ex`, `Ez`, `|E|`, region classification, mesh coordinates and full resolved configuration. The current partition should be an **analysis of stored primitives**, not a second solver.

### Important unit convention

The production WORLD is x-z with an implicit unit depth in the omitted direction. Consequently, the persisted electrode currents are A/m of modeled depth. This is an excellent internally consistent “RPC current” for comparing parameter trends and current conservation.

It must **not** be relabeled as the absolute current of the physical 300 x 300 mm Das chamber unless the mapping from the 2D surrogate to the real out-of-plane geometry is explicitly defined. Normalized current changes and current fractions are safer validation quantities when the 3D geometry is not faithfully represented.

## 4. What the current repository can already do without new simulation physics

The future check should reuse the canonical architecture rather than create an alternative solver.

### 4.1 Production EQS physics already available

The current production solver already supports:

- finite glass bulk conductivity through the configured electrode resistivity;
- finite gas conductivity through `sigma_gas_S_m`;
- finite spacer conductivity through `sigma_spacer_S_m`;
- arbitrary configured gas/glass/spacer permittivity;
- full x-z potential and field solution;
- source-free operation by setting the deposition source to zero;
- stationary and transient EQS evolution;
- persisted final-state field components and potential;
- external top/bottom electrode current and conservation diagnostics.

Therefore the core stationary Das validation does **not** require a new physical term in `mrpc_sim`.

### 4.2 Existing source-free control

The repository already documents a prepared `no_avalanche_limit` control with explicit `q_dep(E)=0`, intended to isolate geometry/permittivity/conductivity from irradiation loading.

The Das validation should follow this physical logic, but it should be implemented as a dedicated validation family under `scripts/validation/`, not by overloading an unrelated detector-design scan. The normal architecture rule remains:

```text
physical point / WORLD
    -> canonical simulation
    -> persisted primitive result
    -> validation analysis
```

No copied Newton loop or independent production solver should be introduced.

### 4.3 Existing final-state primitives

`result_store` already persists, among other quantities:

```text
potential_V
x_nodes_m
z_nodes_m
region_elem
gap_index_elem
blocked_columns
element_Ex_V_m
element_Ez_V_m
element_E_magnitude_V_m
gap_effective_fields_V_m
gap_current_density_A_cm2
deposition_current_A
```

and the final electrical diagnostics include the external electrode currents and stationary residual. This is enough for the first stationary comparison, provided the validation geometry is restricted to material roles that can be unambiguously reconstructed from the stored configuration and region maps.

`gap_current_density_A_cm2` is the deposited/event-rate source current density and must **not** be confused with the passive conductive dark-current density. For the source-free Das check it should be zero. Passive dark current must be obtained from `sigma*E` / conductive flux and from the external electrode-current diagnostic.

### 4.4 Existing MARQ spacer-material study is useful but is not this validation

The repository already contains a MARQ TOF-tracker spacer-material/conductivity campaign that varies `epsilon_r_spacer` and `sigma_spacer_S_m` and analyzes local field quality versus spacer leakage scale. That work is a useful implementation precedent.

It must not be relabeled as a Das validation because:

- the geometry is different;
- the rate-loading conditions are different;
- the current material grid was chosen for the MARQ question;
- its analysis uses an analytical single-dot current scale in addition to simulated local field quantities;
- it does not sample the Das `rho_spacer/rho_electrode` transition densely enough;
- it does not yet provide the required integrated passive-current partition through spacer/gas channels.

The Das validation should reuse its analysis patterns where appropriate but remain a separate, literature-defined validation family.

## 5. Geometry strategy and dimensionality limits

The paper contains both button spacers and side spacers in a real three-dimensional RPC. The present production solver is a genuine x-z finite-volume EQS model with unit out-of-plane depth, not a full 3D chamber model.

This distinction must determine what is claimed.

### 5.1 Paper parameters to reconstruct before implementation

The JINST/arXiv paper should be audited and the exact validation inputs recorded before coding. The glass-RPC section uses, approximately:

- one 2 mm gas gap;
- 3 mm float-glass electrodes;
- approximately 300 x 300 mm electrode area;
- electrode bulk resistivity around `1e12 ohm cm` in the studied reference configuration;
- gas effective resistivity around `1e18 ohm cm` for the passive/no-ionization calculation;
- polymer side/button spacers with reference resistivity around `1e14 ohm cm` in the key current-path discussion;
- approximately 10 mm button-spacer diameter;
- approximately 5 mm side-spacer width;
- applied potentials of approximately `+/- 5 kV` for the 50 kV/cm field-map comparison.

These values are listed here only as implementation preparation. Before creating the future configuration, extract the exact table entries, coating properties, geometry, spacer positions, boundary conditions and figure definitions from the paper and record them in source metadata. Do not silently fill unspecified parameters with `configs/core/default.json` values.

### 5.2 Two validation levels

Use two explicitly different claims.

**Level A — conclusion/trend validation in the canonical 2D model.**  
Construct a controlled Das-like x-z WORLD with the published material ratios and representative spacer cross-sections. Test whether the independent solver recovers the reported trends in RPC current, potential loss and near-spacer field distortion. This level is fully compatible with the present model.

**Level B — quantitative reproduction of absolute button/side-spacer current fractions.**  
This is only defensible if the real 3D geometry can be reduced to the x-z unit-depth model with an explicit geometric mapping. A circular button represented as an x-z strip is not a finite 3D cylindrical button. If that mapping cannot be justified, exact absolute-current agreement for the button contribution must remain out of scope until a 3D calculation is available.

Side-spacer cross-sections are generally better suited to an x-z extrusion than isolated button spacers, but the actual chamber orientation and integration surface still need to be stated.

## 6. Proposed future implementation, following repository architecture

This section defines the intended work but does not implement it.

### 6.1 External reference data

Create a reference-data package, not a production physics input, for the paper-defined comparison targets, for example:

```text
data/reference/das_2022_rpc_electrical_properties/
    metadata.json
    fig11_dark_current_resistivity_variation.csv
    fig13_button_field_recovery.csv
    fig13_side_field_recovery.csv
```

Only digitize quantities actually needed for acceptance tests. `metadata.json` must record source figure/table, axis definition, units, digitization method and uncertainty/limitations, following the repository scientific-data policy.

Published simulation curves from Das belong in `data/reference/`, not `data/experimental/`. Any genuinely measured potential-build-up data used in a later time-constant validation should be stored separately as experimental evidence.

### 6.2 Validation configuration

Create a dedicated Das configuration rather than modifying `configs/core/default.json`. It should contain only source-backed values plus explicitly labeled study assumptions.

If the validation requires side spacers or other geometry that is not expressible through the ordinary RPC spacer layout, construct a specialized validation `World2D` while still calling the canonical `SlowRPCSimulation` / production model. Specialized geometry is acceptable; a specialized electrical solver is not.

### 6.3 Validation driver

Add a script under

```text
scripts/validation/
```

that:

1. resolves the paper-defined source-free points;
2. executes them through the canonical simulation facade;
3. persists raw primitive results under `results/validation/...`;
4. performs analysis only from completed persisted points;
5. writes one compact validation summary with explicit pass/fail criteria.

If a new downstream observable requires additional primitive recording, declare it through the analysis-requirement/recording-policy machinery before launch. Do not make analysis silently rerun or advance a detector state.

### 6.4 Suggested future command

Once implemented, expose one canonical command such as

```text
make validate-das
```

and, only after acceptance, consider adding it to `validate-core`. It should not enter `validate-core` merely because the script exists.

## 7. Minimum validation matrix

The first useful matrix should stay compact and diagnostic.

### Matrix A — spacer/electrode resistivity ratio

Hold the Das-like geometry and electrode resistivity fixed and scan

```text
rho_spacer / rho_electrode = 10, 1e2, 1e3, 1e4, 1e5
```

with `I_dep=0`.

Primary outputs:

- `I_RPC`;
- local spacer-current integrals;
- electrode-potential profile;
- full gas-field map;
- button/side near-spacer field-recovery profiles.

### Matrix B — matched percentage variation test

Starting from the paper reference point, reproduce the figure-11 logic:

- vary electrode bulk resistivity by the same percentage ladder used by Das while spacer resistivity is fixed;
- vary spacer bulk resistivity by that percentage ladder while electrode resistivity is fixed.

Primary output:

```text
Delta I_RPC / I_RPC_reference
```

with local-current and field diagnostics as secondary outputs.

### Matrix C — project transfer check

Only after Matrices A and B pass, repeat the resistivity-ratio coordinate in one representative project geometry, preferably the reference three-gap MRPC with a clearly chosen spacer shape and no irradiation first.

Then, as a separate extension, turn the event-rate source back on and ask whether the Das passive-material ordering remains valid under

\[
j=\Phi q_{\rm dep}(E_{\rm eff}).
\]

This final stage is not part of the literature validation. It is the scientifically interesting transfer of the validated mechanism into the project’s high-rate MRPC problem.

## 8. Acceptance criteria

The validation must distinguish qualitative mechanism checks from quantitative paper reproduction.

### Required qualitative acceptance

All of the following should be recovered without tuning the solver to the target curves:

1. lowering spacer resistivity relative to the electrode increases the conductive current carried near/through spacers;
2. this produces a larger electrode-potential deficit near the spacer current path;
3. lower `rho_spacer/rho_electrode` produces larger gas-field distortion near spacers;
4. increasing the ratio toward and beyond the paper’s `~1e3` scale improves potential/field uniformity for the Das-like geometry;
5. in the paper reference region, `I_RPC` is more sensitive to the spacer-resistivity variation than to the matched electrode-resistivity variation, if the geometry reduction preserves the relevant current paths;
6. the external top/bottom currents balance and the stationary residual remains within the repository’s accepted numerical tolerances.

Failure of one of these conclusions is scientifically meaningful and must not be repaired by arbitrary parameter tuning.

### Quantitative acceptance

Quantitative tolerances should be set only after the paper curves/tables are stored with digitization uncertainty. Candidate quantities are:

- fractional `I_RPC` change versus the figure-11 variation coordinate;
- field-recovery profiles corresponding to figure 13;
- normalized field distortion between the ratio-10 and ratio-1e3 cases;
- absolute current partition only where the 2D-to-3D geometry mapping is defensible.

The tolerance must include digitization uncertainty, model-dimensionality uncertainty and any explicit geometry simplification. A single visual similarity of color maps is not a quantitative validation.

## 9. Numerical and scientific controls

Every future Das validation run should include the following controls.

### Source-off invariant

Require

```text
net deposition current = 0
```

within numerical precision. The Das dark-current comparison is passive conduction, not the project’s irradiation-loading current.

### Current conservation

Require small:

```text
electrode_balance_rel
stationary_residual_rel_gap_current
```

and report both in the validation summary.

### Mesh convergence near spacers

Repeat representative ratio-10 and ratio-1e3 points with a finer spacer-edge mesh. Acceptance metrics should be stable under refinement even if raw contact maxima are not.

### Far-field control

Include a region sufficiently far from every spacer to check that the expected nominal field is recovered when the material ratio is favorable.

### No hidden source-closure dependence

The primary stationary validation must use `I_dep=0`. It must not depend on the Lippmann-Riegler, ALICE empirical, constant-charge or normalized-logistic avalanche closure.

## 10. Optional second-stage validation: potential build-up time

Das et al. also study the time constant for electrode-potential build-up and compare the model with measurements. The present project has a temporal EQS solver and therefore could test this independently.

This should be treated as a **second validation family**, after the stationary spacer/current conclusions are established. It may require a dedicated recording requirement for time-resolved electrode current or potential probes if the currently persisted temporal primitives are insufficient for an analysis-only reconstruction.

Do not mix the time-constant acceptance criterion into the first spacer-resistivity validation. The first priority is the cleaner stationary chain

```text
rho_spacer / rho_electrode
    -> spacer conductive current
    -> electrode potential
    -> local field
    -> total RPC current.
```

## 11. Required outputs when this future check is eventually run

At minimum, promote the following compact evidence:

```text
results/validation/das_2022_spacer_current/
    validation_summary.csv
    validation_summary.txt
    rpc_current_vs_resistivity_ratio.png
    matched_resistivity_variation_rpc_current.png
    current_partition_vs_resistivity_ratio.png
    electrode_potential_profiles.png
    gas_field_ratio10_vs_ratio1e3.png
    button_field_recovery_comparison.png
    side_field_recovery_comparison.png
    mesh_convergence_metrics.csv
```

If the result becomes an accepted validation anchor, preserve a compact reference result or artifact according to the repository’s normal validation/provenance convention. Do not commit a large arbitrary campaign tree merely to prove that it was run.

## 12. Relation to current project claims

Until this validation is executed, the repository may state that:

- its production EQS formulation supports finite spacer conductivity and the passive current-conservation physics needed to test Das et al.;
- its default spacer conductivity lies in a very high-resistivity regime where a small passive spacer-leakage effect is expected;
- local spacer field distortions and chamber-level electrode current are both available observables;
- a dedicated Das validation is a priority future check.

It should **not** yet state that the project has quantitatively reproduced the Das spacer-resistivity threshold, their dark-current partition, or their figure-11/figure-13 results.

A successful future validation would be valuable because it would independently connect four quantities already central to this project:

\[
\boxed{
\text{spacer material}
\rightarrow
\text{local current path}
\rightarrow
\text{local field quality}
\rightarrow
I_{\rm RPC}
}
\]

and would then provide a validated passive baseline before the project adds its genuinely new ingredients: irradiation-driven deposition, multigap coupling, spacer registration/alignment and time-dependent high-rate field redistribution.
