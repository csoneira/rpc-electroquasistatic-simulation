# HV shutdown and relaxation spectrum study

**Status:** proposed future work; no shutdown campaign or implementation is included yet.

## Original request

> also i need you to add to a list of future/inminent work this: test the relaxation time of the system by performing a simulation in which a certain intensity is set uniformly for avalanches, and then suddenly it's turned off, so that you see the relaxation times of the system. We could even write it extremely cleanly within the scope of our simualtion: use the external HV power source geometric model and, at a certain t in which all in equilibrium with the current, we set HV = 0, so that we effectively "turn off" the HV. This means not only that we can do this nicely and physically, but also that we can do it for a HV range scan and also for a flux scan, so that we can have a 2D plane of relaxation time modes in HV and Flux. Basically this would be all done purely in analysis, because we only need V(t) after the turnoff and from there we can apply Fourier or whatever. Describe very good what i just said, even copy literally my prompt in the head of a markdown file in which after it you describe what we should do, so basically this markdown is kind of a "experimental proposal", saying what capabilities of the model we need, which geometry, etc. as if it was the procedure by which a researcher asks to use a scientific installation or resource.

## Proposed study

### Purpose

Measure how the detector's electrical state relaxes after it has reached a steady operating point under uniform irradiation, then the external high-voltage (HV) supply is switched off. Repeat this transient at several initial HV and flux values. The result should show which relaxation modes are excited at each operating point and how strongly they appear in the detector voltage and field signals.

The study uses the simulator's external-HV feed as part of the detector WORLD. The feed has explicit material geometry and finite conductance/capacitance, with the source applied at its terminal node. This makes the shutdown a boundary-condition event in the existing electroquasistatic (EQS) model, rather than an imposed decay curve on detector voltages.

### Physical question

For a selected RPC/MRPC geometry and material stack, what voltage and field relaxation follows an HV shutdown from equilibrium, and how do the observed transient and its modal amplitudes depend on the initial per-gap HV and uniform incident flux?

The model advances the distributed electrical state according to

\[
\mathbf C\dot{\mathbf V}+\mathbf G\mathbf V=\mathbf I_{\rm dep}(\mathbf V,\Phi),
\]

where the external source geometry contributes to the WORLD and its EQS matrices, and the irradiation source follows the configured flux and deposited-charge closure. The requested observable is the post-switch voltage history `V(t)`; derived field histories and source/boundary currents should be recorded where available to interpret it.

### Requested operating protocol

1. Select one detector geometry, material set, spacer arrangement, external-HV feed geometry, and numerical policy. Keep these fixed over the HV–flux plane.
2. Apply a spatially uniform incident flux, `Phi(x) = Phi_ref`, using the existing uniform irradiation profile. Set an initial per-gap voltage `V_gap` and let the complete system reach its stationary operating state. Define equilibrium using the existing residual/stationarity criteria, not a visually flat plot alone.
3. At a recorded switch time `t0`, change the external source terminal voltage so the applied differential HV becomes zero. Preserve the simulated geometry and all internal EQS state at the switch; do not reset internal plate potentials or stored capacitive charge.
4. Continue the canonical transient solver after `t0`. Record the complete voltage state `V(x,z,t)` at sufficient temporal resolution to capture the fastest relevant route and detector relaxation, and for long enough to capture the slow tail. Record the source command, accepted time steps, boundary reactions/currents, and effective-gap-field observables alongside the state history.
5. Repeat over a planned grid of initial `V_gap` and `Phi_ref` values. Each point starts from its own equilibrated state. Keep mesh, material properties, feed geometry, source switching rule, and numerical tolerances consistent across the grid.

For the first pass, the HV change can be an ideal step at the source terminal. The proposal should record that this represents an idealized supply switch. A finite source impedance or finite switch ramp can be added as a separately parameterized follow-up if it is required by the intended hardware comparison.

### Shutdown controls

The primary requested run switches the HV source to zero while leaving the configured incident flux unchanged. This is an HV-trip response: the avalanche deposition then follows the model's field-dependent closure during the transient. Check that the closure behaves physically as the gap field falls; the simulation must not retain a nonphysical finite avalanche source at zero effective field.

Two controls make the interpretation clearer:

- **Irradiation stop only:** set `Phi` to zero at `t0` while holding the external HV at its operating value. This measures field recovery after the loading source is removed.
- **Combined shutdown:** set both the source HV and `Phi` to zero at `t0`. This gives the cleanest passive redistribution transient from the operating-point charge state.

These are distinct boundary/source protocols and should be labeled separately in results. They should not be combined into one curve called “HV relaxation.”

### Geometry and model capabilities required

The study can use the existing canonical phase-space and simulation path; it should not create a parallel solver. Before launching the scan, confirm or add the following capabilities through the current WORLD, recording, persistence, and analysis interfaces:

- A physical external-HV route in the detector geometry, including the electrode connection, feed material, dimensions, conductivity, permittivity, and source terminal. The route geometry must remain identical across the scan.
- **Required implementation:** a reproducible source schedule in the canonical transient path that holds the chosen voltage through equilibration and changes it at a defined `t0`. The source change must not rebuild the WORLD or erase the internal state.
- A uniform flux operating coordinate and an explicit switch schedule for the three protocols above.
- A way to establish equilibrium, switch the source, and continue the same transient. If equilibrium is prepared in a separate run, the saved state must be restartable without losing potentials or charge.
- Full potential-history recording requested before execution, plus the timestep resolution and total duration needed by the proposed analysis. Analysis must consume persisted results and must not advance or rerun simulation physics.
- Adequate post-switch diagnostics, especially source-terminal current/reaction and effective gas-gap fields, to distinguish feed discharge from detector-stack redistribution and to check charge/current balance.

The completed external geometric HV-feed comparison is archived in [`DONE/completed_studies/TRAPEZOID_EXTERNAL_HV_FEED_STUDY.md`](../studies/2026_10_13_STUDY_TRAPEZOID_EXTERNAL_HV_FEED_STUDY.md). Demand-driven voltage-history recording is documented in [`SIMULATION_ANALYSIS_ARCHITECTURE.md`](../model_reference/2026_10_13_MODEL_SIMULATION_ANALYSIS_ARCHITECTURE.md). Audit those implementations against the requirements above before adding code; reuse their canonical interfaces where possible.

### Scan design

Define a two-dimensional operating grid

\[
\{(V_{\rm gap}^{(i)},\Phi^{(j)})\},
\]

with a uniform irradiation profile. Choose the ranges from the detector operating conditions of interest and include enough points to reveal nonlinear changes in the equilibrium state or in the transient. At each point preserve the same post-switch protocol and geometry. Start with a modest grid to validate the workflow, then refine around any sharp changes.

The proposed “HV–flux plane of relaxation modes” needs two related but different products:

1. **Intrinsic passive modes.** For fixed geometry, materials, and post-switch boundary conditions, calculate the generalized EQS modes
   \[
   \mathbf G\mathbf v_k=\lambda_k\mathbf C\mathbf v_k,
   \qquad \tau_k=1/\lambda_k.
   \]
   With constant `G` and `C`, these passive time constants are properties of the geometry/material/boundary system. They do not in general vary with the initial HV or flux. The operating point changes the initial state and therefore the amplitude with which each mode is excited.
2. **Observed operating-point transients.** From each nonlinear shutdown run, report modal amplitudes or fitted effective time constants for selected observables, such as terminal voltage, internal plate potentials, mean/effective gap field, and spatial field modes. These can vary over the HV–flux plane because the pre-switch state and, for an HV-only trip, the field-dependent deposition source during turnoff vary with operating point.

This distinction prevents a fixed passive eigenvalue from being mistaken for an operating-point-dependent material time constant. If the post-switch dynamics remain nonlinear, characterize the measured transient as an effective response and state the fitting interval/model.

### Analysis plan

For every operating point and shutdown protocol:

- Plot selected node and terminal `V(t)` traces relative to their pre-switch values; include effective-field and source-current traces as companion observables.
- Quantify settling and decay using stated tolerances and time windows. Preserve sign and spatial location so cancellation in a global mean does not hide local relaxation.
- Compare the transient against the passive generalized eigenmodes for the same geometry and post-switch boundary conditions. Project the saved initial perturbation onto those modes where the solver representation permits it.
- Fit a sum of decaying modes only when the signal and time window support it; report uncertainty, residuals, and sensitivity to the selected fit interval.
- Build HV–flux maps of mode amplitudes, effective fitted time constants, and residual/fit quality. Plot the intrinsic `tau_k` spectrum separately because it may be constant across the operating-point plane.
- Use Fourier analysis as a secondary description if useful. A shutdown is a nonperiodic decay, so FFT peaks alone should not be treated as relaxation-time estimates; exponential/eigenmode analysis is the primary method for this RC/EQS model.

### Relaxation timescales and material response

The relaxation calculation is also a timescale test for the physical process represented by the detector model. For each significant mode, report its decay time `tau_k` and associated frequency scale

\[
f_k=\frac{1}{2\pi\tau_k}.
\]

Use the modes that materially contribute to the measured detector observables to define the frequency band relevant to recovery. Then compare that band with broadband measurements of the electrode material's complex electrical response, including the frequency dependence of conductivity and permittivity (or equivalently complex admittivity/permittivity), at appropriate temperature and material conditions.

The constant-`G`, constant-`C` simulation can predict the relaxation spectrum implied by its entered DC/effective material properties. It cannot, by itself, establish that real `sigma` and `epsilon` are constant across that spectrum. That requires measured material data. If the measured response changes appreciably over the dynamically relevant band, the comparison would motivate a later dispersive constitutive model, for example a frequency-dependent admittivity or an equivalent time-domain material-memory model. If the measured properties are effectively constant over that band, the existing nondispersive material approximation is supported for this process.

This is the follow-up raised in the discussion after Pecharromán's talk at the DRD1 Materials Workshop. The repository already records that discussion in `conversation_archive/2026-11-02_DRD1_MATERIAL_RESPONSE_AND_EQS.md`; the present shutdown study supplies the detector-specific timescale range needed to make the material comparison concrete.

### Requested data products

- The resolved scan plan and full geometry/material/source provenance for every point.
- The equilibrium state immediately before `t0` and the full post-switch `V(x,z,t)` history.
- Post-switch source-terminal and boundary currents/reactions, effective-field observables, accepted timestep history, and solver residuals.
- The intrinsic passive eigenvalue/time-constant spectrum for the selected geometry and each distinct post-switch boundary protocol.
- Per-point transient plots and the HV–flux maps of modal amplitudes/effective decay metrics, with fitting and convergence information.

### Execution stages and decision criteria

1. **Capability audit:** verify the external-feed geometry, source boundary implementation, state continuity at a source change, history recording, and restart/persistence requirements. Record any missing capability before implementing it.
2. **Single-point controls:** run one low and one high operating point for all applicable shutdown protocols. Check equilibrium before `t0`, no state reset at `t0`, current balance, time-step convergence, and long-time endpoint stability.
3. **Relaxation analysis:** compare passive eigenmodes with the observed transients. Decide whether a small set of modes explains the selected observables over useful time ranges.
4. **HV–flux campaign:** only after the controls pass, run the planned two-dimensional grid and produce the mode/amplitude maps.
5. **Interpretation:** compare the timescales with the physical operating cycle or available electrode-material spectroscopy. Do not infer frequency-dependent material properties from a geometry-dependent RC relaxation spectrum alone.
6. **Material-response decision:** compare the significant simulated mode frequencies with measured `epsilon(f)`/`sigma(f)` data. Recommend a dispersive constitutive extension only if the measured variation over the relevant band is large enough to affect the predicted detector response.

### Scope and interpretation

The transient solve and its recording are simulation work. Once complete, mode extraction, fitting, Fourier transforms, and HV–flux comparisons are analysis of the persisted `V(t)` and related histories; they do not require rerunning the detector physics. This follows the repository rule that simulation advances physics while analysis consumes stored results.

The study measures the response of the configured EQS detector and external-feed model. It does not by itself model a real power supply's switching electronics, microscopic avalanche pulses, readout-signal induction, or frequency-dependent electrode constitutive laws. Those require separately specified model extensions and validation.
