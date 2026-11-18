# Parallel-plate chamber vs Pestov counter: discharge-feedback validation

## Purpose

This validation/application demonstrates a limit that the ordinary stationary rate-loading closure cannot show by itself: **gas-discharge feedback above a breakdown threshold**.

The standard project relation

`j_dep = Phi * q_dep(E)`

is a passive impressed-current closure. If both electrodes are ideal conductors, the local gap field is pinned by the voltage source and that closure alone gives a finite current; it does not create a self-sustaining streamer/spark transition. Therefore this test adds one explicit dynamical discharge-current state.

The comparison is between:

- `parallel_plate_chamber_metal`: an ideal metallic parallel-plate chamber (PPC/PPAC limit), and
- `pestov_counter_resistive`: the same local gap with one high-resistivity plate, representing the Pestov-counter quenching principle.

Historically the Pestov spark counter used a metallic electrode and a high-resistivity glass electrode with volume resistivity of order `1e9-1e10 ohm cm`; narrow gaps around `0.1 mm` were used. The essential mechanism is that charge/current deposited during a discharge produces a local voltage drop on the resistive electrode, reducing the gap field before the discharge can propagate through the entire counter. This is the precursor principle of the RPC.

This study is a **mechanism/limiting-behavior validation**, not a calibrated simulation of a particular historical Pestov gas mixture, streamer charge, or spark current.

## Reduced local model

For a local patch of a resistive detector,

`C_gap dV_gap/dt = (V_HV - V_gap)/R_plate - I_gap`.

For the metallic PPC limit, `V_gap = V_HV` is imposed: the voltage source immediately replenishes charge and there is no resistive local field collapse.

A minimal Townsend-like feedback state is used for the discharge current. Its growth rate changes sign at a chosen feedback threshold:

`Gamma(E) = (E - E_crit) / (DeltaE * tau_feedback)`.

Above threshold the current grows; below threshold it decays. A finite current ceiling is included only as a numerical marker that the metallic chamber has entered a discharge regime. It must **not** be interpreted as a predicted spark-current amplitude.

## Demonstration parameters

- gas gap: `0.1 mm`
- local patch: `1 mm2`
- applied voltage: `1200 V`
- nominal field: `120 kV/cm`
- feedback threshold: `100 kV/cm`
- feedback scale: `10 kV/cm`
- feedback timescale: `5 ns`
- seed current: `1 nA`
- discharge-regime ceiling: `20 mA`
- Pestov-like resistivity: `1e9 ohm cm`
- resistive-plate thickness: `1 mm`
- local resistance: `1e10 ohm`
- local gap capacitance: `8.854e-14 F`
- local recharge time: `8.854e-4 s`

The resistivity is inside the historical Pestov range. The thickness, local patch size, feedback threshold and current-growth law are demonstration parameters rather than historical measurements.

## Result

The two limits separate dramatically after the same seed avalanche.

### Metallic parallel-plate chamber

The gap field remains fixed at `120 kV/cm`, above the selected feedback threshold. The current therefore grows into the modeled discharge regime and approaches the `20 mA` ceiling. There is no intrinsic local field-collapse mechanism in the ideal-conductor limit.

This should be read as **entry into a sustained discharge state**, not as a quantitative prediction that a real PPC spark current equals 20 mA.

### Pestov-like resistive counter

The gap current initially grows in exactly the same direction, but reaches only about `3.25 mA` at `41.6 ns`. The current removes local capacitive charge much faster than the remote HV supply can replenish it through the resistive plate.

The local gap field consequently falls from `120 kV/cm` to about `80.9 kV/cm`, crossing below the `100 kV/cm` feedback threshold. The current then collapses and is effectively zero by `200 ns` in this reduced model.

At the same time the remote HV-source current through the resistive plate stays below about `39 nA` on the selected `1 mm2` patch. The fast discharge is therefore supplied primarily by local field energy, while the resistive electrode prevents the source from sustaining the discharge on the avalanche timescale.

## Interpretation

The test validates the limiting behavior that the expanded EQS framework should have once a dynamical discharge source is included:

`metallic electrode -> field pinned -> positive gas feedback can persist`

whereas

`resistive electrode -> local charge accumulation -> local field drop -> feedback becomes subcritical -> self-quenching`.

This does **not** mean a metallic PPC is always unstable. Metallic parallel-plate avalanche chambers can operate stably below the discharge threshold. The point of this test is the high-gain / above-threshold limit where the resistive electrode provides intrinsic spark protection and localization.

## Archived outputs

- `reference_data/parallel_plate_vs_pestov_current_vs_time.svg`
- `reference_data/parallel_plate_vs_pestov_field_vs_time.svg`
- `reference_data/parallel_plate_vs_pestov_time_evolution_1ns.csv`
- `reference_data/parallel_plate_vs_pestov_feedback_summary.csv`

The generating script is `scripts/validation/run_parallel_plate_breakdown_feedback.py`.

## Literature context

Useful context for the physical mechanism:

- *Gaseous Detectors*, Springer: discussion of the Pestov spark counter and local field reduction by a resistive plate.
- Particle Data Group detector review: Pestov counter as a precursor to RPCs, using a metallic cathode and high-resistivity glass anode.
- P. Fonte et al., *A spark-protected high-rate detector*, Nucl. Instrum. Meth. A 431 (1999) 154-159, DOI `10.1016/S0168-9002(99)00221-1`: metallic parallel geometries permit fully developed sparks, while resistive electrodes quench the discharge earlier and localize it.
