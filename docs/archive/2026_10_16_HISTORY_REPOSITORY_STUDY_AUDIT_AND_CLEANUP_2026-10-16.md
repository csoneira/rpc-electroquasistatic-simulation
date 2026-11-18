# Studies, geometries, tests and cleanup proposal

**Repository audit date:** 2026-10-16  
**Audited branch:** `main`  
**Purpose:** distinguish what the repository can run, what has committed evidence of having been run, what is validation, and what is software regression infrastructure; then define a conservative cleanup path that keeps scientific provenance while making new investigations easy to reproduce.

## Executive summary

The repository already has a sound architectural separation:

- `src/mrpc_sim/` contains the production simulation machinery;
- `configs/parameter_scans.json` defines the canonical phase-space campaigns;
- `scripts/studies/` contains focused detector-design experiments;
- `scripts/validation/` contains literature/scientific validation work;
- `tests/` contains software, integration and architecture-regression tests;
- `results/` is primarily for generated campaign/validation output;
- `legacy/PAST_ARTIFACTS/` contains deliberately committed scientific outputs from selected focused studies.

The main cleanup need is therefore **not** a large directory rewrite. The main problem is that the scientific history is spread over several generations of configuration files and scripts, and a reader cannot immediately tell whether a named case is:

1. a reusable detector geometry;
2. a configured campaign that may or may not have been executed locally;
3. a focused study with committed numerical evidence;
4. a literature validation;
5. a historical compatibility workflow;
6. a software test.

The recommended cleanup is to preserve all scientifically useful history, but establish one obvious canonical route for active work:

```text
physical geometry / source assumptions
        -> config or registry entry
        -> canonical campaign or focused study wrapper
        -> mrpc_sim.simulation
        -> canonical raw result store
        -> mrpc_analysis / study-specific reductions
```

No deletion or code move is performed by this documentation change.

---

# 1. Status labels used in this inventory

- **COMMITTED RESULT:** the repository contains tracked numerical/plot artifacts demonstrating that the study was executed and deliberately promoted as scientific evidence.
- **CANONICAL SCAN DEFINITION:** the campaign is defined in the canonical scan catalog. Generated results may exist locally but are intentionally not inferred from the Git repository because normal generated results are ignored.
- **FOCUSED STUDY SCRIPT:** an explicit scientific study exists under `scripts/studies/`; execution is not called a committed result unless a corresponding tracked artifact is present.
- **VALIDATION:** literature/reference comparison or architecture-bound physics validation.
- **HISTORICAL/COMPATIBILITY:** retained to reproduce older results, figures or APIs; not a template for new simulations.
- **SOFTWARE TEST:** pytest/integration/architecture test. This is not itself a detector-design result.

This distinction is important: absence of a tracked `results/phase_space/<scan>` directory is **not** evidence that a canonical scan has never been executed, because generated result trees are intentionally untracked. Conversely, a config file alone should not be described as a completed scientific result.

---

# 2. Production reference geometry

The default active reference detector is a three-gap x-z MRPC:

| Quantity | Value |
|---|---:|
| number of gas gaps | 3 |
| gas-gap thickness | 0.25 mm |
| glass thickness | 0.35 mm |
| lateral domain | 80 mm |
| voltage per gap | 3 kV |
| nominal gas field | 120 kV/cm |
| reference disk-profile width | 2 mm |
| stagger offsets | 0, -17.5, +17.5 mm |
| Low-R reference | 2.1e10 ohm cm |
| high-R / float-glass reference | 1.3e12 ohm cm |
| high-rate reference | 10 kHz/cm2 |
| cosmic reference | 0.013 Hz/cm2 |

The current model supports both rectangular-profile `disk` spacers and circular-profile `fishing_line` spacers. For a fishing line, the circular x-z cross-section is represented in the physical geometry rather than merely changing the plotted shape.

The principal production execution path is through `mrpc_sim.simulation` and the canonical campaign layer. Historical result-ABI adapters and the reduced-order 1D reference model should not be used as templates for new detector-design work.

---

# 3. Canonical phase-space campaigns currently defined

The following scan IDs are defined in `configs/parameter_scans.json`.

## 3.1 Fast physics regression

### `test_physics_fast`
**Status:** CANONICAL SCAN DEFINITION / regression case.

One 1 mm gas gap between 2 mm Low-R glass plates, 6 kV, 10 kHz/cm², one centered 1 mm fishing line in a 20 mm domain. Aligned layout only.

**Role:** very cheap end-to-end physics smoke point. Keep.

## 3.2 Deposited-charge closure comparison

### `test_physics_charge_models`
**Status:** CANONICAL SCAN DEFINITION / physics regression.

One 0.25 mm gap, 0.35 mm glass, 0.25 mm fishing line, aligned, 10 kHz/cm². Six per-gap voltages from 2.3 to 2.8 kV. Compares:

- constant deposited charge;
- normalized-logistic closure;
- digitized ALICE 250 micrometre empirical closure.

**Role:** closure sensitivity and regression. Keep, but treat it as source-model validation rather than a new geometry study.

## 3.3 One-gap electromechanics with two fishing lines

### `test_electromechanical_two_lines`
**Status:** CANONICAL SCAN DEFINITION.

One 1 mm gap, 2 mm glass, 6 kV, 10 kHz/cm², two 1 mm fishing lines at x approximately 5 and 15 mm, followed by one-way Maxwell-traction/beam postprocessing.

**Role:** electromechanical regression. Keep isolated from the core spacer-layout program.

## 3.4 Thin timing-RPC spacer-distance electromechanics

### `electromechanical_250um_distance_scan`
**Status:** CANONICAL SCAN DEFINITION.

One 0.25 mm gap with 0.25 mm glass, two 0.25 mm fishing lines, 2.5 kV/gap, 10 kHz/cm², support separation scanned from 1 to 18 mm.

**Role:** one-way mechanical support-distance study.

## 3.5 Timing-RPC local-field flux saturation

### `timing_rpc_flux_saturation`
**Status:** CANONICAL SCAN DEFINITION.

Same thin one-gap timing geometry, two fishing lines separated by 10 mm, nominal field 100 kV/cm. Flux is scanned from `1e2` to `1e9 Hz/cm²` to identify field saturation/failure behaviour in a central region away from supports.

**Interpretation warning:** the high end is an intentional stress/extrapolation study and should not be described as a validated detector operating range.

## 3.6 Original three-gap fishing-line four-corner regression

### `test_physics_complete`
**Status:** CANONICAL SCAN DEFINITION.

Reference three-gap chamber, 0.25 mm gas / 0.35 mm glass / 3 kV per gap, **staggered fishing lines**, with the four resistivity/rate corners:

- Low-R + cosmic;
- Low-R + 10 kHz/cm²;
- high-R + cosmic;
- high-R + 10 kHz/cm².

**Role:** compact full-physics regression for the circular spacer implementation.

## 3.7 Reference rate scan

### `rate_test`
**Status:** CANONICAL SCAN DEFINITION.

Reference three-gap geometry with **disk spacers**, both Low-R and high-R glass references, aligned and staggered layouts, rates:

```text
0.013, 0.1, 1, 10, 100, 1000, 10000 Hz/cm2
```

**Role:** central rate/resistivity/layout phase-space scan. This should remain one of the primary simple investigations.

## 3.8 Disk-diameter sensitivity

### `disk_diameter_high_rate`
**Status:** CANONICAL SCAN DEFINITION.

Reference three-gap Low-R chamber at 10 kHz/cm², disk-profile diameter/width values:

```text
0.25, 0.5, 1, 1.5, 2, 3, 4 mm
```

with aligned and staggered layouts.

**Role:** spacer-size sensitivity. Keep, but describe the 2D quantity as profile width rather than a full 3D disk diameter when interpreting detector area.

## 3.9 Gap/glass thickness scan at fixed HV

### `width_test_fixed_hv`
**Status:** CANONICAL SCAN DEFINITION.

At 10 kHz/cm², Low-R glass and disk spacers, scans:

```text
gap = 0.25, 0.5, 0.75, 1.0 mm
glass = 0.35, 0.7, 1.05, 1.4 mm
layout = aligned, staggered
Vgap = 3 kV fixed
```

Nominal gas field changes with gap width.

## 3.10 Gap/glass thickness scan at fixed nominal field

### `width_test_fixed_reduced_field`
**Status:** CANONICAL SCAN DEFINITION.

Same geometry family, but keeps nominal field at 120 kV/cm by coupling gap width to per-gap voltage:

```text
0.25 mm -> 3 kV
0.50 mm -> 6 kV
0.75 mm -> 9 kV
1.00 mm -> 12 kV
```

**Role:** the physically cleaner companion to the fixed-HV thickness scan.

## 3.11 miniTRASGO-like two-gap RPC

### `minitrasgo_rpc`
**Status:** CANONICAL SCAN DEFINITION.

Two 1 mm gas gaps, three 2 mm float-glass electrodes, 6 kV per gap, 1 mm fishing lines, cosmic flux, aligned and staggered layouts.

### `minitrasgo_hv_scan`
Same geometry with per-gap voltage from 3 to 7.2 kV and aligned/staggered layouts.

### `minitrasgo_noise_scan`
Same baseline geometry at 6 kV/gap, with dark/noise rate added to the 0.013 Hz/cm² cosmic baseline from zero to 1 Hz/cm².

**Role:** real-detector-inspired low-rate RPC family. Keep as a separate detector family, not mixed into the high-rate MRPC reference study.

## 3.12 Reference HV scan

### `hv_scan`
**Status:** CANONICAL SCAN DEFINITION.

Reference three-gap Low-R chamber at 10 kHz/cm² with disk spacers, aligned/staggered, per-gap voltage:

```text
1.5, 2.25, 3.0, 3.3, 3.6 kV
```

**Role:** operating-margin scan.

---

# 4. Additional prepared scan definitions

`legacy/configs/canonical_irradiation_scans.json` contains two useful prepared definitions but explicitly states that they are **prepared cases, not results**.

### `canonical_irradiation_rates`
Reference three-gap MRPC with disk spacers, both resistivities and both layouts, using a standard rate ladder:

```text
0
0.013 Hz/cm2
300 Hz/cm2
50 kHz/cm2
1 MHz/cm2
```

The 1 MHz/cm² point is explicitly an extreme extrapolation/stress test.

### `no_avalanche_limit`
Explicit `q_dep(E)=0` passive-EQS limit with aligned/staggered and disk/fishing-line variants. This is a useful control because it cleanly isolates geometry/permittivity/conductivity from irradiation loading.

**Cleanup recommendation:** these definitions should either be incorporated into `parameter_scans.json` as clearly named controls or their separate-file status should be documented as deliberate. There should not be two partially overlapping scan catalogs without an obvious reason.

---

# 5. Detector/geometry registry entries

The reusable registry currently contains the following central detector entries.

## Ready

### `reference_mrpc_3gap_staggered_disk`
Three-gap 0.25 mm / 0.35 mm reference MRPC with 2 mm rectangular-profile disk supports at offsets `0, -17.5, +17.5 mm`.

### `reference_mrpc_3gap_staggered_fishing_line`
Same reference chamber with 0.25 mm circular fishing-line profiles.

### `minitrasgo_rpc`
Two 1 mm gaps, 2 mm glass, 1 mm fishing lines, two-gap staggered reference representation.

### `lippmann_like_3gap_staggered_disk`
Three 0.3 mm gaps, 0.35 mm glass, staggered 2 mm disk-profile supports, using the Lippmann-Riegler charge closure family.

### `riegler_exact`
Historical one-resistive-plate planar/stationary Riegler validation geometry with a 0.3 mm gas gap and 3 mm resistive plate. No spacers.

### `riegler_expanded`
Finite 100 mm 2D extension of the Riegler case with two 1 mm rectangular spacers, side closures and inset HV coating. Used to show recovery of the planar solution in the central bulk region.

## Intentionally incomplete / reserved

### `dfh_rpc`
Reserved codename; not runnable as an authoritative detector because the registry explicitly lists missing geometry/material information.

### `mrpc_5gap_staggered_disk`
Reserved five-gap detector codename with intentionally missing gap, glass, offsets and HV data.

**Cleanup rule:** incomplete registry entries are acceptable as placeholders only if they remain unmistakably `status: incomplete` and are never silently filled with the default three-gap values.

---

# 6. Specialized real-detector and literature-derived configurations

## MARQ/J-PARC TOF-tracker 2026 family

### `marq_tof_tracker_2026.json`
Five gaps, approximately 0.26 mm gas gap, 0.4 mm soda-lime glass, 500 mm model width, approximately 2.6 kV/gap as an explicit study assumption, and a resistivity sensitivity range extending roughly `3e11` to `3e12 ohm cm`. The config explicitly notes that the published spacer layout was not encoded in the base planar rate campaign.

### `marq_tof_tracker_2026_spacer_array.json`
Adds a 2 mm spacer-profile array on an interpreted approximately 16 mm lattice. The config explicitly records that identical registration in all five gaps is an assumption and that the 2D row surrogate over-represents the area of isolated 3D dots.

### `marq_tof_tracker_2026_spacer_materials.json`
Material-conductivity study for the MARQ adhesive/dot surrogate, including Mylar, Kapton and controlled synthetic conductivity sweeps.

### Study scripts

- `scripts/studies/analyze_marq_tof_tracker_2026.py`
- `scripts/studies/analyze_marq_tof_tracker_2026_spacer_array.py`
- `scripts/studies/analyze_marq_tof_tracker_2026_spacer_materials.py`

**Status:** FOCUSED STUDY SCRIPTS / specialized configs. The repository audit does not infer completion merely from these files unless corresponding promoted artifacts are present.

## Mariana / DFH presentation study

### `mariana_dfh_disk_study.json`
Five-gap half-stack surrogate with 0.17 mm gaps, 0.7 mm glass, 2 mm disk profiles, approximately 1.14 kV/gap, Low-R reference `1.5e10 ohm cm`, high-rate reference 50 kHz/cm² and deliberately non-monotonic stagger offsets.

The config itself warns that the stagger pattern is a controlled 2D design study and is **not asserted to reproduce the actual built DFH spacer placement**.

**Status:** historical/presentation-oriented focused geometry. Preserve provenance, but do not promote it as an authoritative detector geometry without additional source reconstruction.

---

# 7. Focused study scripts currently present

The current `scripts/studies/` inventory is:

- `analyze_marq_tof_tracker_2026.py`
- `analyze_marq_tof_tracker_2026_spacer_array.py`
- `analyze_marq_tof_tracker_2026_spacer_materials.py`
- `analyze_santonico_cardarelli_1981.py`
- `compare_closed_rpc_hv_boundary.py`
- `compare_embedded_conductor.py`
- `compare_external_hv_feed.py`
- `compare_small_disk_assembly_stagger.py`
- `compare_spacer_k_width_vs_diagonal.py`
- `compare_trapezoid_vs_disk.py`
- `spacer_variant_tools.py` (shared helper rather than an independent physics question)

These are specialized research drivers. New drivers should continue to modify/instantiate a physical WORLD and call the canonical simulation facade rather than carrying their own Newton loop or timestepper.

---

# 8. Focused studies with committed evidence

The following studies have tracked output under `legacy/PAST_ARTIFACTS/` and can therefore be called **confirmed promoted studies**.

## 8.1 Closed-RPC HV boundary comparison

**Directory:** `legacy/PAST_ARTIFACTS/closed_rpc_hv_boundary_study/`  
**Driver:** `scripts/studies/compare_closed_rpc_hv_boundary.py`  
**Status:** COMMITTED RESULT.

Geometry:

- one 1 mm gas gap;
- 2 mm glass;
- 20 mm domain;
- no internal spacer;
- Low-R/high-rate operating case;
- direct detector-surface Dirichlet bias compared with explicit finite routing/source contacts.

The tracked metadata reports negligible gap-field differences at the studied operating point, making this primarily a boundary-condition/implementation control rather than an active spacer-design axis.

## 8.2 Embedded conductive core inside an insulating disk spacer

**Directory:** `legacy/PAST_ARTIFACTS/embedded_conductor_spacer_study/`  
**Driver:** `scripts/studies/compare_embedded_conductor.py`  
**Status:** COMMITTED RESULT.

Reference three-gap geometry with 2 mm disk supports, aligned and staggered, for both Low-R/high-rate and high-R/high-rate cases. A 0.5 mm electrically isolated core is embedded inside the insulating spacer and finite conductivities `1e-5`, `1e-4`, `1e-3 S/m` are compared with the insulating reference.

This is an intentionally 2D floating-conductor surrogate, not a finite 3D wire/button-core model.

## 8.3 Small assembly misalignment / stagger of nominally aligned disks

**Directory:** `legacy/PAST_ARTIFACTS/small_disk_assembly_stagger_study/`  
**Driver:** `scripts/studies/compare_small_disk_assembly_stagger.py`  
**Status:** COMMITTED RESULT.

Reference three-gap Low-R/high-rate detector with 2 mm disks. Compares perfect alignment `[0,0,0]` with small assembly offsets approximately `[-0.5, 0, +0.5] mm`, i.e. 25% of the disk width/diameter surrogate.

This is particularly relevant to the new literature-driven registration program because it already provides a controlled local perturbation between exact alignment and modest misregistration.

## 8.4 Trapezoidal spacer profile versus ordinary disk profile

**Directory:** `legacy/PAST_ARTIFACTS/trapezoid_spacer_study/`  
**Driver:** `scripts/studies/compare_trapezoid_vs_disk.py`  
**Status:** COMMITTED RESULT.

Reference three-gap detector, aligned and staggered, Low-R/high-rate and high-R/high-rate. Compares the ordinary 2 mm disk-profile support with a sliced trapezoidal/wedge surrogate having a 1 mm narrow face. Both taper orientations relative to HV are studied.

The metadata correctly notes that the x-z trapezoid is extruded through the suppressed coordinate and is therefore a surrogate for a 3D tapered button/frustum.

## 8.5 Trapezoid plus explicit external-HV routing

**Directory:** `legacy/PAST_ARTIFACTS/trapezoid_external_hv_feed_study/`  
**Driver:** `scripts/studies/compare_external_hv_feed.py`  
**Status:** COMMITTED RESULT, static stage.

Low-R/high-rate, aligned trapezoid case. Compares direct surface Dirichlet bias with finite-width conducting routes/contact points on a shared mesh. The tracked metadata currently marks the completed stage as `static`; transient summary is null.

This should remain a boundary/feed study rather than becoming part of the main spacer-layout campaign unless a future detector requires explicit routing.

---

# 9. Known spacer-profile comparison from the project work history

A disk-versus-fishing-line comparison has already been carried out for the four reference operating corners:

- Low-R + cosmic;
- Low-R + 10 kHz/cm²;
- high-R/float glass + cosmic;
- high-R/float glass + 10 kHz/cm²;

for both aligned and staggered layouts, using common colour scales and mean-field comparisons. The circular fishing-line implementation used diameter equal to the 0.25 mm gap and an x-dependent partial-spacer treatment rather than a cosmetic plotting substitution.

The qualitative result was that the fishing line produces a narrower disturbance than the disk-profile support but can produce stronger local field concentration around the circular profile.

**Repository-audit status:** this result is known from the project work record, but no dedicated top-level committed `legacy/PAST_ARTIFACTS/disk_vs_fishing_line_*` directory is visible in the audited `main` branch. It should therefore be treated as **performed but not yet promoted into the repository's committed scientific-evidence convention**.

**Cleanup recommendation:** make this a canonical named study, for example `spacer_profile_comparison`, and preserve one compact promoted artifact containing the shared config snapshot, summary table and essential common-scale plots. This is directly relevant to the real-detector literature program and should be easier to reproduce than an external ZIP/result bundle.

---

# 10. Literature/scientific validation families

`scripts/validation/` is conceptually separate from detector-design studies. Its role is to test the physics model against analytical/reference calculations and published detector behaviour.

The principal accepted anchors exposed by the Makefile are:

### Lippmann-Riegler

`make validate-riegler`

Quantitative stationary planar electrodynamic validation. The key check is recovery of the Riegler DC fixed point when using the same `q(E)` closure. Associated scripts include extraction/plotting of the historical reference and exact-versus-expanded finite-geometry comparisons.

### Carboni

`make validate-carboni`

Qualitative high-rate mechanism validation, including current saturation / I-V linearization studies and production-EQS comparison. The repository correctly avoids claiming an absolute calibration of Carboni's irradiation coordinate unless independently justified.

### Abbrescia 2024 / ALICE STD

`make validate-abbrescia`

Independent rate/current cross-validation of the macroscopic `flux -> charge -> current -> resistive voltage loss` chain, including digitized-figure and leave-one-condition-out comparisons.

Additional validation scripts cover, among other things:

- Lippmann-like staggered MRPC demonstration;
- Mondal 2022 rate/bandwidth/current diagnostics;
- historical figure extraction and rendering.

**Cleanup rule:** these scripts should stay under `scripts/validation/`, but each validation family should have one documented canonical command and one short README/index entry stating the scientific acceptance criterion. Extraction/rendering helpers should be clearly marked as evidence-preparation tools rather than alternative solvers.

---

# 11. Software and architecture tests

The `tests/` directory contains many pytest/integration checks. These should not be mixed into a list of detector geometries.

From the current tree, test coverage includes at least:

- analysis-only launch and output requirements;
- analysis requirement registry and result-store integrity;
- campaign execution order and campaign result storage;
- charge-closure registry behaviour;
- breakdown feedback;
- closed-RPC boundary study plumbing;
- compatibility facades;
- deposition Step-1 behaviour;
- disk-spacer variant construction and analysis;
- architecture/campaign/simulation-analysis boundary checks.

The normal user-facing distinction should remain:

```text
make smoke          # cheap structural/reference gate
make test           # full software/unit/integration suite
make architecture   # execution-boundary regression
make validate-core  # scientific validation anchors
make scan ...       # actual detector physics campaign
```

This is already a good convention and should be reinforced rather than replaced.

---

# 12. Historical and compatibility workflows

The repository deliberately retains older workflows for reproducibility, including reduced-order 1D corners/mesh work, former pandas-oriented 2D output generation, Mariana presentation pipelines and the older rich parameter-scan orchestrator used by selected electromechanical/flux studies.

These are useful provenance, but the rule should be:

> Historical code may reproduce historical output. It should not be the starting point for a new physical study.

When an old physical question becomes active again, migrate the physical definition to the canonical simulation/result-store API first.

---

# 13. Proposed cleanup

The objective is **fewer choices for a new investigation**, without destroying provenance.

## Phase A: documentation and naming only

Safe, low-risk cleanup.

1. Keep `configs/parameter_scans.json` as the single obvious catalog for active canonical campaigns.
2. Add a short status next to each scan: `regression`, `reference-physics`, `detector-study`, `stress-test` or `historical`.
3. Keep specialized JSON files only when a focused study genuinely needs a geometry that is not naturally a phase-space axis.
4. Add this inventory to the normal documentation index and keep its audit date visible.
5. Make every new literature-derived detector config record source provenance and `[P]/[R]/[A]/[H]` status for critical quantities.

## Phase B: consolidate overlapping active studies

### B1. Create one canonical spacer-layout family

The active scientific core should be a small number of orthogonal axes rather than many ad hoc scripts:

```text
layout: aligned / controlled stagger patterns
spacer profile: disk / fishing line / trapezoid / pad-row surrogate
spacer size or pitch
number of gaps / registration pattern
rho
rate
Vgap or E0
gap thickness
glass thickness
```

Do not force every geometry into one giant Cartesian product. The point is to reuse the same parameter vocabulary and result metrics.

### B2. Promote disk-versus-fishing-line to a first-class study

The comparison is already scientifically central and already performed. Give it one stable config/study ID and one compact committed artifact package. Remove the need to reproduce it from an external working directory.

### B3. Merge the two irradiation catalogs or define their roles explicitly

`parameter_scans.json` and `canonical_irradiation_scans.json` overlap conceptually. Preferred outcome:

- active runnable standard ladders live in `parameter_scans.json`;
- a separate file is retained only if it is explicitly a conventions/reference-data file rather than a second execution catalog.

### B4. Separate geometry controls from detector claims

Names such as `mariana_dfh_disk_study` and MARQ spacer-array surrogates should retain explicit terms such as `surrogate`, `assumed_registration` or `design_study` where the geometry is not a documented built detector. This prevents future plots from acquiring stronger provenance than their inputs.

## Phase C: simplify focused-study code

The five committed artifact studies reveal repeated tasks: construct a variant WORLD, run the same cases, compute the same field metrics, save metadata, and plot comparisons.

Extract/retain shared utilities for:

- variant geometry construction;
- common aligned/staggered registration patterns;
- standard field metrics;
- `N_good(x)` / active-gap count;
- common-scale field-map plotting;
- standardized `study_metadata.json` creation;
- canonical artifact export.

Then focused drivers should become thin declarations of the changed physical variable rather than 10–25 kB one-off orchestration programs.

`spacer_variant_tools.py` is already the natural seed for this direction.

## Phase D: result hygiene

### Generated results

Keep the existing principle:

```text
results/phase_space/<scan>/
results/validation/
results/generated*/
```

are generated and normally untracked.

### Promoted scientific evidence

Use `legacy/PAST_ARTIFACTS/<study>/` only when the result is intentionally part of the repository record. Each promoted study should contain, at minimum:

```text
study_metadata.json
summary.csv or summary.json
one or a few essential figures
```

Raw state stores should be committed only when they are reasonably sized and materially necessary to reproduce the published reduction.

### Required provenance fields

Every promoted study should record:

- date generated;
- git commit SHA;
- canonical simulation entry point;
- complete resolved physical config or a content hash plus archived snapshot;
- deposited-charge closure;
- rate units and whether rate is detector-local;
- solver/numerical policy;
- explicit assumptions;
- output metric definitions.

## Phase E: simplify the user-facing run commands

A new researcher should need only the following conceptual commands:

```bash
make smoke
make scan-list
make scan-plan SCAN=<id>
make scan SCAN=<id>
make scan-resume SCAN=<id>
make analyze SCAN=<id>
make validate-core
make test
```

A focused study that cannot fit the general scan launcher should have exactly one documented command such as:

```bash
python scripts/studies/<study>.py --config <config>
```

Avoid requiring a reader to choose among old 1D, old 2D, canonical 2D, presentation runners and ad hoc plot scripts for the same active question.

---

# 14. Proposed active scientific core after cleanup

For day-to-day spacer/rate investigation, the repository can be conceptually reduced to six study families:

1. **Reference rate/resistivity/layout:** `rate_test`.
2. **Spacer profile:** disk versus fishing line, later including pad/trapezoid controls.
3. **Spacer registration:** exact alignment, small assembly offset, controlled multi-phase staggering.
4. **Spacer size/pitch:** disk/profile width and support pitch.
5. **Detector operating margin:** HV/field, gap thickness, glass thickness and resistivity.
6. **Real-detector transfer:** CBM MRPC2/MRPC1/MRPC3, MARQ/J-PARC, BM@N and other literature-derived configurations with provenance.

Electromechanics, explicit HV routing, embedded conductors and historical presentation geometries remain available, but they should not clutter the default route for answering the central spacer/rate question.

---

# 15. Immediate recommended next changes

In order of value and with minimal disruption:

1. **Add a canonical `spacer_profile_comparison` study** reproducing the existing disk/fishing-line four-corner comparison through the current execution API.
2. **Add a canonical `spacer_registration` study** that subsumes exact alignment, small assembly offset and several controlled stagger phases using common metrics.
3. **Add `N_good(x)` and low/high-field area fractions to the standard analysis layer**, because they are more directly relevant to multi-gap efficiency than mean field alone.
4. **Move the canonical irradiation-rate ladder into the primary scan catalog** or explicitly mark the secondary file as a non-execution convention file.
5. **Create versioned CBM literature configs** only after each quantity is tagged as published/reconstructed/assumed; do not reuse the generic reference detector under a CBM name.
6. **Do not delete historical runners yet.** First establish that every scientifically important historical result has either a committed artifact or a canonical replacement command.

After these steps, a second cleanup pass can safely identify dead scripts, redundant plot generators and compatibility wrappers that no longer reproduce unique scientific evidence.

---

# 16. Audit conclusion

The repository is not fundamentally disorganized. Its current architecture is already substantially cleaner than the historical code base. The scientific complexity comes from the number of exploratory questions accumulated during development.

The correct cleanup strategy is therefore:

> preserve provenance, reduce active entry points, standardize study metadata and metrics, and make the central spacer/rate/layout investigations config-driven.

The real-detector program documented in `REAL_DETECTOR_SIMULATION_TARGETS_2026-10-16.md` should become the criterion for what remains in the active path. Studies that directly help determine the aligned-versus-staggered crossover, spacer-profile field extrema, rate/resistivity loading or detector transfer deserve first-class support. Specialized electromechanical, routing and historical studies can remain reproducible without being exposed as competing default workflows.
