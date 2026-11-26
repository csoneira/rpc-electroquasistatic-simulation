# 2. Physical model

## 2.1 Scope and assumptions

The model follows the slow electrical state of resistive detector materials and gas gaps. It retains conduction and displacement current while neglecting electromagnetic-wave propagation and magnetic induction. The potential is the scalar field \(V\), the electric field is \(\mathbf E=-\nabla V\), and the incident particle flux is denoted by \(\Phi\). Avalanche development is represented by a mean charge-transfer closure rather than resolved particle-by-particle.

In a linear, stationary material region,

\[
\mathbf J_{\mathrm{passive}}=\sigma\mathbf E+\epsilon\,\partial_t\mathbf E,
\qquad \mathbf E=-\nabla V.
\]

Charge continuity gives \(\nabla\cdot\mathbf J=0\) away from imposed source terms. Material interfaces obey potential continuity and normal-current continuity unless the model applies an explicit interface deposition source. Insulating exterior boundaries have zero normal current; prescribed-voltage terminals impose a Dirichlet condition. These statements are the continuum basis for the network form derived in [the tutorial](04_TUTORIAL_FROM_MAXWELL_TO_RPC.md).

The semi-discrete system is

\[
\boxed{\mathbf C\dot{\mathbf V}+\mathbf G\mathbf V=\mathbf I_{\mathrm{dep}}(\mathbf V,t)}.
\]

Here \(\mathbf C\) and \(\mathbf G\) represent passive dielectric and conductive couplings among spatial degrees of freedom; \(\mathbf I_{\mathrm{dep}}\) is a source projected from physical receiving interfaces onto electrical unknowns. Floating internal plates are unknowns in this system, not artificially fixed-voltage boundaries.

For homogeneous material, \(\tau_M=\epsilon/\sigma\) is a characteristic Maxwell relaxation time. A heterogeneous finite stack instead has multiple modes. For a passive system with positive definite capacitance on free degrees of freedom, decay modes satisfy \(\mathbf G\phi_k=\lambda_k\mathbf C\phi_k\), with \(\tau_k=1/\lambda_k\) when \(\lambda_k>0\). This is why the relaxation of a full RPC is generally not described by one RC constant.

## 2.2 Physical geometry and materials

The modeled domain is a spatial assembly of regions. It includes the detector stack and its environment, such as gas, resistive plates, electrodes, spacers, feed conductors, insulation, and surrounding fill. Geometry determines where material properties and boundary/contact conditions apply; it is not merely a plot layer.

Each material region supplies electrical properties required by the chosen formulation, principally conductivity \(\sigma\) and permittivity \(\epsilon=\epsilon_0\epsilon_r\). Where enabled, anisotropic conductivity is tensor-valued; a tensor must be oriented in the physical coordinate basis and transformed consistently into the discretized equations. Zero and very small values are distinct: setting \(\sigma=0\) removes conductive relaxation through that material, while a small positive value gives a long but finite relaxation time. Such substitutions change the physical model and must be recorded as approximations, not treated as visualization-only settings.

Environmental state is separate from the electrical material model. A region may carry phase, gas identity/composition, pressure, temperature, sealing state, relative humidity, gas-flow rate, and provenance; unknown values remain explicitly unknown. Pressure is not inferred from a passive material label such as “dry air,” and solid regions do not receive a gas pressure. For known gas pressure \(p\) and temperature \(T\), number density \(N=p/(k_BT)\) can be derived for a future \(E/N\)-based gas closure. Such dependencies must be explicit in the selected charge model.

Spacer shapes (lines, disks/buttons, trapezoids or other configured forms), conductive inserts, electrode patterns, number of gaps, chamber closure, and HV-feed architecture are structural choices. If a proposed setup changes this topology, define a separate physical setup. If it changes only a declared dimension, such as gap width or plate thickness, one parameterized setup can be reused across fixed experiments.

The electrical idealization of a 2D slice matters. A 2D \(x\)-\(z\) simulation represents a translationally invariant section with a configured out-of-plane depth for extensive quantities such as area and current. It is not a finite 3D spacer array. A 2D model may be constructed as a selected plane cut from a 3D geometry; the plane orientation and offset must be stated. Its use as a cut only transfers the geometry/material intersection into 2D; it does not recover the omitted-direction current paths.

## 2.3 Irradiation and the deposited-charge closure

The incident irradiation field is an independently specified quantity \(\Phi(\mathbf r,t)\), expressed as particle rate per area. It may vary in space and time; constant and top-hat schedules are useful idealizations. A spatially localized 2D source is a stripe through the omitted direction, not a finite spot.

The standard mean-source closure is

\[
 j_{\mathrm{dep}}(\mathbf r,t)=\Phi(\mathbf r,t)\,q_{\mathrm{dep}}(E_{\mathrm{eff}},P,g),
\]

where \(q_{\mathrm{dep}}\) is mean charge transferred per incident event under the selected convention, \(P\) is gas pressure, and \(g\) is gap width. In a local closure, effective field is evaluated in each active gap region and equal and opposite source currents are assigned to its two gas-facing interfaces. Such a closure does not resolve avalanche tracks, event fluctuations, gas space charge, or the readout signal. A charge measured only among triggered events is conditional; it cannot be used as the unconditional per-incident-particle expectation without the occurrence probability.

Charge closures should use a uniform mathematical convention. A table can represent \(q(E,P,g)\), including a constant closure whose interpolation and extrapolation remain constant. The Lippmann–Riegler source includes pressure and gap dependencies. ALICE 250-\(\mu\)m and Abbrescia-derived inputs carry distinct provenance and assumptions. Digitization, smoothing, reconstruction, and physical interpretation are upstream scientific work; a simulation should consume a finalized, documented closure without silently regenerating it. See Volume 7 for data-provenance principles.

Spatial and temporal irradiation are separate inputs. A reference rate \(\Phi_{\rm ref}(t)\) may be constant or follow an operation schedule. In a 2D \(x\)-\(z\) model, a profile that varies with \(x\) remains invariant in omitted \(y\); it is a stripe, not a finite beam spot. A normalization may preserve either domain-integrated rate or peak rate as the shape changes. These conventions must be stated when comparing shaped beams. Deposited current can still change if the profile overlaps spacer-blocked columns.

Charge mapping can be expressed more generally as a sparse source-to-receiver operator. For event-rate vector \(\dot{\mathbf N}\), the surface charge-density rate is \(\mathbf j_{\mathrm{dep}}=\mathbf K\dot{\mathbf N}\). Receiver areas and the receiver-to-node map then give

\[
\mathbf I_{\mathrm{dep}}=\mathbf P\mathbf A_R\mathbf K\dot{\mathbf N}.
\]

The source/receiver separation is a designed extensibility boundary: it can represent charge transferred between source states and physical receiving surfaces. It is more general than the present local closure. In a discretized microscopic response, source index \(i\) identifies an incident-particle phase-space bin and receiving index \(j\) identifies a physical material-surface patch. With species \(\alpha\),

\[
K^{(\alpha)}_{ji}
=\frac{\langle Q^{(\alpha)}_{j}\rangle_i}{A_j}
\quad [\mathrm{C\,m^{-2}\,particle^{-1}}],
\]

where the expectation is per incident particle whose entry point is sampled within source bin \(i\). If \(\Phi_i\) is the incident flux and \(A_i\) the physical source area, then

\[
I^{(\alpha)}_j
=A_j\sum_i \Phi_i A_i K^{(\alpha)}_{ji}.
\]

Signed electron, positive-ion, and (where relevant) negative-ion contributions are summed only after their destinations have been accounted for. An event’s collected deposited charge is not the same quantity as Ramo-induced readout charge. A microscopic response generator should follow one incident particle and its correlated primary clusters together, under a frozen macroscopic background field, through the relevant transport and collection stage. The resulting ensemble-averaged response is then applied to many incident events in a slow EQS step. Whether independent-event averaging is adequate must be checked against ion-clearing and inter-event timescales; if events overlap in the gas, the closure needs additional state or temporal dependence.

The receiver map must preserve physical charge destinations. Charge intercepted by a dielectric spacer must not be silently reassigned to nearby glass. Mapping a surface charge to nearby electrical degrees of freedom is an approximation unless the receiving surface has its own state. Gaussian or Monte Carlo-like spreading rules are transport surrogates when they are not generated and validated by microscopic transport; their spread parameters are not measured transport constants. The zero-spread limit recovers a local equal-and-opposite two-plate map.

The source/receiver separation is an extensibility boundary. A microscopic response table or surrogate may depend on background field, pressure, gap, gas mixture, or geometry; if it varies with the evolving potential, its derivative must enter the implicit nonlinear solve consistently. Source and receiver meshes need not be identical: source sampling can be refined near rapid response changes, while receiver patches follow physical collection surfaces. Matrix columns must be checked for signed charge balance, and remapping/interpolation must preserve each column’s integrated charge. This architecture makes it possible to combine microscopic deposition results with macroscopic EQS evolution, but complete coupling requires separate demonstration and validation.

For passive validation, disable avalanches by setting \(\mathbf I_{\mathrm{dep}}=0\). The gas and other materials remain in the passive material model. A delayed HV step then tests the distributed passive charging/relaxation response without a charge closure.

## 2.4 HV source, feed, and detector voltage

The commanded supply voltage and detector-electrode voltage are different physical quantities. A real supply set to a finite voltage with its output disconnected can hold that voltage between its own terminals while delivering essentially no steady current. The disconnected detector does not automatically acquire the source voltage; opening a switch does not erase charge already on the detector. Small parasitic capacitive coupling can produce a transient.

In a source-feed abstraction, voltage is prescribed at source terminals and a finite-conductivity path connects those terminals to the electrode regions. Insulation is part of the physical geometry. The supply's internal regulation, output capacitance, current limiting, protection resistor, switch dynamics and lead impedance are not inferred; include them as explicit circuit elements if those effects matter. An isolated prescribed terminal is not evidence of a connected circuit, and an open circuit is not a mechanism for a divergent voltage.

Directly prescribing potential at the detector electrodes is a distinct ideal-boundary experiment. It is useful for passive model checks, but it does not represent the charging transient through an external source and finite feed. Source-fed calculations require mesh checks that verify a continuous conductor path, intended terminal/contact placement, separate polarities, and resolved insulating regions. In 2D, the feed is a translationally invariant cross-section; finite-width 3D connections need true 3D treatment.

## 2.5 What the model does not claim

The model described here does not itself provide self-consistent gas avalanche transport, event-level charge statistics, arbitrary microscopic-response coupling, a complete spacer-surface charge state, induced readout signals, or electromechanical feedback. A 2D solution omits transverse current paths; a 3D claim for a finite structure requires adequate resolution, convergence, and validation for that case. These boundaries are essential to interpreting any result.
