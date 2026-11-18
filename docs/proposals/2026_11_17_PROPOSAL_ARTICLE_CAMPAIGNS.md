# Proposed article campaigns

This is the current ordered campaign plan for the article. A campaign is a
scientific question; it may contain multiple setups, and each setup expands to
the phase-space points to simulate. Campaigns 1–10 are now represented in the
canonical scan catalog, with paired 2D and 3D selections.

## Main article campaigns

1. **Passive EQS relaxation and HV turn-on**
   - Directly biased one-gap, two-plate RPC with no spacers.
   - Closed one-gap RPC with three spacers, finite-material HV connectors, and
     insulation around those connectors.
   - Set flux and avalanche deposition to zero throughout. Apply HV as a
     top-hat operation: turn it on, detect equilibrium, turn it off, then
     follow the passive discharge to equilibrium. Compare relaxation times,
     the central response of the closed geometry with the simple RPC, and each
     transient's final state with its corresponding DC solution.
   - Campaign 1a (2D) and 1b (3D) use three fishing-line spacers at the same
     x positions. Campaign 1c is their 2D disk-spacer counterpart, and 1d is
     the corresponding 3D disk-spacer case. All use a full-potential
     equilibrium condition to turn HV off, then stop after the passive field
     again meets that condition, with 20,000 s as a fallback horizon.
   - Campaign 1c has three 2D flat-disk cross sections centered at x = 5, 10,
     and 15 mm. Campaign 1d has nine cylindrical disk spacers at those same x
     positions and y = -5, 0, and 5 mm. Its y = 0 slice therefore reproduces
     Campaign 1c's rectangular x-z spacer geometry. Campaign 1b's three
     finite-length fishing lines also use x = 5, 10, and 15 mm.
   - Campaign 1d is executable as
     `passive_hv_turn_on_3d_disk_spacers_1d`. Its initial 3D mesh uses 0.5 mm
     cells around 2 mm disks, 0.2 mm cells in the gas gap, and 0.5 mm cells in
     the glass. Gas and spacer conduction are set to zero while their
     permittivities remain positive. Treat this mesh as a computational first
     pass until a convergence study is run. Previously generated 2x2 Campaign
     1c outputs predate this geometry revision and do not validate Campaign 1d.

2. **Lippmann–Riegler DC comparison**
   - Reproduce the published DC result with the Lippmann–Riegler charge
     closure, including the intended planar and geometry-transfer comparisons.
   - The 2D and 3D scans are defined as `lippmann_riegler_dc_2d` and
     `lippmann_riegler_dc_3d`. They compare a spacer-free planar reference and
     a finite two-spacer setup, including a zero-deposition baseline. The
     analysis overlays the stored Riegler DC reference curve. The 3D model
     resolves source and receiver patches over x-y and uses the same local
     q(E,g) closure.

3. **Carboni RPC high-rate response**
   - Reconstruct Carboni's detector as closely as available information allows,
     including the closed geometry and external HV connectors.
   - Use the Lippmann–Riegler charge closure and scan HV and flux to reproduce
     the potential-limit curves. State clearly which comparisons are
     qualitative and which are quantitatively calibrated.
   - The 2D and 3D scans are defined as `carboni_high_rate_2d` and
     `carboni_high_rate_3d`, including the external feed and insulation,
     nested HV/flux top hats, and a pre-flux-off snapshot at 999 s for the
     center-field limit curves. The 3D model uses the full 50 x 50 cm² plan
     dimensions with a coarser adaptive mesh. The 2 mm-gap use of the
     Lippmann–Riegler table remains an explicitly provisional extrapolation.

4. **Abbrescia ALICE RPC validation**
   - Reconstruct the ALICE RPC and external connector arrangement.
   - Derive a constant deposited charge from one measured flux point: infer
     current from the measured voltage drop using the Ohmic law, then calculate
     `q = I / flux`. Store this as a documented constant closure, alongside the
     separate Lippmann–Riegler table, and select either through the same
     closure interface.
   - Compare predictions against the selected measured operating conditions.
   - Executable as `abbrescia_alice_2d` and `abbrescia_alice_3d`. The configured
     charge closure is `abbrescia_2024_alice_std_anchor`, 45.0917 pC from the
     ABS=10 knee (71.8059 Hz/cm²); the
     second measured point is retained as a cross-check. The 3D plan spans the
     500 × 500 mm² active area with a coarse startup mesh.

5. **Glass-resistivity transient response**
   - Use a fixed one-gap RPC geometry and compare float glass through the
     relevant lower-resistivity glasses, including the DFH glass.
   - Vary HV and irradiation. Measure nominal-field loss, stabilization time,
     and post-irradiation dissipation time.
   - Use the standard timed top-hat protocol described below.
     Analyze the turn-on, irradiation relaxation, and turn-off modes from
     saved transient data.
   - Executable as `glass_resistivity_transients_2d` and
     `glass_resistivity_transients_3d`. The 0.25 mm gap keeps the selected
     Lippmann–Riegler closure within its native gap range; the 3D case is a
     finite 20 mm-wide representative patch.

6. **Nylon-filament microgap field redistribution**
   - Sweep microgap size in the fishing-line/contact defect geometry.
   - Quantify both the enhanced field in the microgap and the field reduction
     in its surroundings.
   - Executable as `microgap_field_redistribution_2d` and
     `microgap_field_redistribution_3d`. The shared WORLD builder places the
     line against the lower plate. The 3D geometry is a finite 1 mm line segment
     in a local 1.5 mm-wide WORLD. The four line diameters leave upper gas
     clearances of 50, 25, 10, and 5 µm.

7. **Santonico–Cardarelli 1981 RPC application example**
   - Historical one-gap Bakelite RPC geometry, used as a fixed-geometry
     application example with selected HV and flux operating points.
   - Labels: `santonico_cardarelli_1981_2d` and
     `santonico_cardarelli_1981_3d`. Both include an external feed; the 3D
     version models a finite 40 mm segment. The constant 500 pC streamer anchor
     is an explicit modeling assumption.
8. **miniTRASGO RPC application example**
   - Fixed two-gap float-glass geometry, including its cosmic-ray operating
     case and selected HV/flux points.
   - Labels: `minitrasgo_application_2d` and `minitrasgo_application_3d`, with
     an external feed and a finite 50 mm 3D segment. The Lippmann–Riegler
     closure at the 1 mm gap is outside its native gap table and is therefore
     an explicitly provisional transfer for this application example.
9. **MARQ TOF tracker multigap application example**
   - Labels: `marq_tof_tracker_application_2d` and
     `marq_tof_tracker_application_3d`, with an external feed and documented
     500 mm active width. Spacer placement remains unspecified where the
     prototype layout is not established.

   These are fixed-geometry examples of applying the simulation to distinct
   RPC designs. Within each geometry, scan selected HV and flux operating
   points. Use the same nested top-hat protocol:

   ```text
   HV on ── passive relaxation to equilibrium ── HV plateau ── HV off
                                      flux on ── flux off
   ```

   The flux-on interval lies strictly inside the HV-on interval. The initial
   fixed timing is HV on at 10 s, flux on at 100 s, flux off at 1,000 s, and
   HV off at 10,000 s. Continue recording after HV-off to capture discharge.
   These are provisional fixed times; analyze the potential evolution to see
   whether each plateau is adequately equilibrated before later adopting an
   equilibrium-triggered protocol.

10. **DFH multigap: aligned versus staggered disk spacers — final main result**
    - Compare aligned and staggered disk-spacer setups in the representative
      DFH multigap geometry, with particular attention to high-rate operation.
    - Resolve electrode charge relaxation and spatial electric-field histories.
      The central claim is that staggered spacers perturb electrode charge
      relaxation under high-rate conditions and produce a strongly varying
      electric field.
    - Labels: `dfh_aligned_staggered_2d` and
      `dfh_aligned_staggered_3d`. Each compares aligned and staggered setups;
      the 2D family uses three spacer cross sections per gap and the 3D family
      uses matching 3 × 3 finite cylindrical disks per gap, with external feed
      geometry in both dimensions. The parent config records the present DFH
      spacer-position and charge-closure transfer assumptions.

This ordering follows the article argument: establish that the transient code
works; compare against the mathematical model and independent simulation;
compare against experiments; present material and geometry predictions; show
application examples; and finish with the DFH aligned/staggered result.

## Additional active-deposition solver case

`campaign_12_active_rate_hv_turn_on_3d` reuses the Campaign 1B direct-electrode
and external-feed geometries with a 0.2 mm gap and 1 kHz/cm² irradiation. Its
fixed top hat turns HV on at 10 s, flux on at 100 s, flux off at 1,000 s, and HV
off at 10,000 s. This is an active-deposition extension for solver development
and transient inspection; the 100 s flux-on time is provisional and does not
assert that the entire spatial potential has equilibrated.

The campaign uses 2 kV per gap, giving a nominal field of 100 kV/cm within the
native 0.2 mm Lippmann–Riegler range (about 60–130 kV/cm). Local field peaks can
still exceed the tabulated range and should be checked in analysis.

## Standard timed operation protocol

Run a proposal by its catalog label. `--plan-only` resolves its phase-space
points and policies without solving; omitting it executes the campaign and
then launches the configured proposal analysis. For example:

```bash
python scripts/01_phase_space/run_phase_space_region.py --scan passive_hv_turn_on_direct --plan-only
python scripts/01_phase_space/run_phase_space_region.py --scan passive_hv_turn_on_direct
python scripts/01_phase_space/run_phase_space_region.py --scan passive_hv_turn_on_3d
python scripts/01_phase_space/run_phase_space_region.py --scan passive_hv_turn_on_2d_disk_spacers
python scripts/01_phase_space/run_phase_space_region.py --scan passive_hv_turn_on_3d_disk_spacers_1d
python scripts/01_phase_space/run_phase_space_region.py --scan lippmann_riegler_dc_2d --plan-only
python scripts/01_phase_space/run_phase_space_region.py --scan lippmann_riegler_dc_2d
python scripts/01_phase_space/run_phase_space_region.py --scan lippmann_riegler_dc_3d
python scripts/01_phase_space/run_phase_space_region.py --scan carboni_high_rate_2d
python scripts/01_phase_space/run_phase_space_region.py --scan carboni_high_rate_3d
python scripts/01_phase_space/run_phase_space_region.py --scan abbrescia_alice_2d --plan-only
python scripts/01_phase_space/run_phase_space_region.py --scan glass_resistivity_transients_3d --plan-only
python scripts/01_phase_space/run_phase_space_region.py --scan microgap_field_redistribution_3d --plan-only
python scripts/01_phase_space/run_phase_space_region.py --scan santonico_cardarelli_1981_2d --plan-only
python scripts/01_phase_space/run_phase_space_region.py --scan minitrasgo_application_3d --plan-only
python scripts/01_phase_space/run_phase_space_region.py --scan marq_tof_tracker_application_2d --plan-only
python scripts/01_phase_space/run_phase_space_region.py --scan dfh_aligned_staggered_3d --plan-only
```

The newly assembled campaigns use `scripts/04_analysis/analyze_phase_space_region.py`
for the shared stored-result summary. Campaign-specific scientific reductions
and publication figures remain a separate analysis task; the launcher does not
advance or rerun simulation physics during analysis.

The current 3D backend supports uniform irradiation with local zero-spread
charge deposition. A representative Campaign 2 point completed with the
nonlinear q(E,g) source active. On the first coarse mesh its field reduction
was about -3.97%, compared with -2.45% in the stored planar DC reference; that
mesh is not adequate to claim agreement. A denser 3D run was stopped after
showing that the present transient path is too expensive for the full scan.
Campaigns 2 and 3 therefore still need a practical 3D mesh/time strategy and
mesh-convergence checks before their 3D outputs can be used as article results.

For campaigns with irradiation, the initial shared top-hat schedule is:

1. At `t = 10 s`, turn HV on; flux remains off.
2. At `t = 100 s`, turn flux on.
3. At `t = 1,000 s`, turn flux off.
4. At `t = 10,000 s`, turn HV off.
5. Continue the run after HV-off so the discharge is recorded.

Campaign 1 keeps flux off throughout; its direct-bias setup uses the HV-on at
10 s and HV-off at 10,000 s transitions only. The fixed timings are an initial
protocol, not an assertion that equilibrium has been reached. Store full
potential histories and assess the complete spatial evolution after these
timings. If the plateaus prove too short, the schedule can later use an
equilibrium condition based on the full potential state, with its norm,
tolerance, observation window, and maximum wait made explicit.

## Optional improvement campaigns

These are separate follow-on campaigns. They demonstrate use of the model to
estimate possible design improvements and do not interrupt the validation-to-
main-result narrative above:

1. **Intermediate HV coating/sheet between electrodes** — compare ordinary
   floating intermediate glass with a configuration that provides an internal
   fixed-potential charge-escape path.
2. **Conductive-core spacers** — evaluate spacer variants with a conductive
   core, including whether a controlled connection or resistance changes the
   transient or steady high-rate field.

## Closure policy

The normalized-logistic deposited-charge closure has been removed from the
supported production choices. The article campaigns above use the no-avalanche
closure, Lippmann–Riegler closure, or the Abbrescia-derived constant charge
closure as appropriate. The separate sigmoid efficiency response is outside
the simulation rate-loading path.

## Previously explored studies reserved for later

These repository studies are not currently in the ordered article campaign
list. They remain candidates for supporting material, a later paper, or
internal model checks:

- three-gap rate/resistivity/layout matrix and disk-versus-fishing-line studies;
- trapezoidal disk spacers and small-disk assembly/staggering;
- MARQ spacer-array and spacer-material sensitivity studies, beyond its fixed
  geometry application campaign above;
- miniTRASGO HV/noise studies and Santonico–Cardarelli resistivity scans, beyond
  their application campaigns above;
- Mondal 2022 GIF++ efficiency and current-anchored model-limit studies;
- Liu relative-rate-capability and Zhu thin-glass studies;
- one-way electromechanical response and spacer-support-distance studies;
- metallic/resistive breakdown and stationary Townsend-feedback studies;
- deposition-kernel width, charge-receiver conservation, mesh convergence, and
  timestep/stationarity checks.

The historical inventory and reported study outcomes are summarized in
[`STUDIES_AND_TESTS_SUMMARY.md`](../studies/2026_10_16_STUDY_STUDIES_AND_TESTS_SUMMARY.md). Inclusion in
that inventory does not imply that a study is currently represented as a
proposal or runs through the canonical scan interface.
