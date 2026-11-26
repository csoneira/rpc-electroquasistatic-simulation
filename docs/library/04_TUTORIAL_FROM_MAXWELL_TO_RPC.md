# 4. Tutorial: from Maxwell's equations to the distributed RPC model

This tutorial derives a slow electrical model for resistive plate chambers (RPCs), then explains how geometry, irradiation, and numerical solution fit together. It focuses on physical reasoning rather than software-specific implementation details.

## 4.1 From fields to a potential equation

On time scales long compared with electromagnetic transit across the detector, propagation and radiation can be neglected for the electrical relaxation problem. The electroquasistatic approximation retains the electric field as a scalar-potential gradient,

\[
\mathbf E=-\nabla V,
\]

and retains both conduction and displacement current:

\[
\mathbf J=\sigma\mathbf E+\frac{\partial\mathbf D}{\partial t}
=-\sigma\nabla V-\epsilon\nabla\dot V,
\]

for linear, time-independent, isotropic material properties. Current continuity away from impressed sources is \(\nabla\cdot\mathbf J=0\), giving

\[
\nabla\cdot\left(\sigma\nabla V+\epsilon\nabla\dot V\right)=0.
\]

For anisotropic conduction, replace scalar \(\sigma\) with a conductivity tensor \(\boldsymbol\sigma\); the direction/orientation of that tensor matters. Material discontinuities are permitted, provided interface conditions and fluxes are represented consistently.

The approximation does not discard capacitive physics. Displacement current is precisely what allows dielectric regions and finite-conductivity plates to evolve in time. It discards the inductive wave behavior that would require solving the full electromagnetic field system.

## 4.2 The homogeneous relaxation scale

For a uniform region, the charge-relaxation scale is

\[
\tau_M=\frac{\epsilon}{\sigma}.
\]

This scale is useful for order-of-magnitude intuition. It is not generally the sole transient time of a detector stack. Layers, lateral dimensions, floating plates, contacts, and boundary conditions create coupled modes. In a discretized passive system those modes are eigenvalues of \(\mathbf G\mathbf v=\lambda\mathbf C\mathbf v\), and the corresponding decay times are \(1/\lambda\) for positive \(\lambda\).

## 4.3 From local conservation to matrices

Consider adjacent electrical nodes with potential difference \(V_i-V_j\). A conductive link of conductance \(g_{ij}\) carries current \(g_{ij}(V_i-V_j)\), while a capacitive link \(c_{ij}\) contributes \(c_{ij}(\dot V_i-\dot V_j)\). Their contributions to the current-balance equations are

\[
g_{ij}\begin{bmatrix}1&-1\\-1&1\end{bmatrix}\begin{bmatrix}V_i\\V_j\end{bmatrix},
\quad
c_{ij}\begin{bmatrix}1&-1\\-1&1\end{bmatrix}\begin{bmatrix}\dot V_i\\\dot V_j\end{bmatrix}.
\]

Adding every material link produces sparse matrices \(\mathbf G\) and \(\mathbf C\). Impressed currents are collected in \(\mathbf I\), yielding

\[
\mathbf C\dot{\mathbf V}+\mathbf G\mathbf V=\mathbf I.
\]

This is the distributed counterpart of a network of resistors and capacitors, but the network values arise from a spatial material discretization rather than a manually selected circuit diagram. Geometry and mesh determine which nodes are neighbors and which material coefficients are used.

Prescribed-voltage boundaries are separated from free unknowns. If subscripts (f) and (d) denote free and prescribed degrees of freedom, then

\[
\mathbf C_{ff}\dot{\mathbf V}_f+\mathbf G_{ff}\mathbf V_f
=\mathbf I_f-\mathbf C_{fd}\dot{\mathbf V}_d-\mathbf G_{fd}\mathbf V_d.
\]

The explicit boundary terms matter during a voltage step. Internal floating electrodes remain free unknowns and acquire their potentials from charge redistribution.

## 4.4 What the deposition closure does

The electrical model needs an irradiation current source. A mean local closure writes

\[
j_{\mathrm{dep}}(\mathbf r,t)=\Phi(\mathbf r,t)\,q_{\mathrm{dep}}(E_{\mathrm{eff}},P,g).
\]

The incident rate \(\Phi\) and per-event charge \(q_{\mathrm{dep}}\) have separate roles. The field dependence closes the feedback: irradiation deposits charge, the passive stack redistributes it, the field changes, and the subsequent mean deposited charge changes.

For an event-rate vector and receiver-patch map, a generalization is

\[
\mathbf j_{\mathrm{dep}}=\mathbf K\dot{\mathbf N},\qquad
\mathbf I_{\mathrm{dep}}=\mathbf P\mathbf A_R\mathbf K\dot{\mathbf N}.
\]

This form keeps source states and charge-receiving surfaces explicit. It can in principle accept spatially resolved charge distributions produced by microscopic calculations, while the slow EQS solver handles global electrical relaxation. The external microscopic adapter and a fully validated field-dependent imported-kernel calculation remain future capabilities; the present local \(q(E,P,g)\) closures should not be confused with event-level microphysics.

The sign convention is important. If one event transfers charge from one gas-facing surface to the opposite surface, the two receiver contributions must be equal and opposite for a closed transfer. If some charge is instead collected by a gas volume, a wall, or an outlet, that destination must be represented in the conservation accounting. A missing destination creates a nonconservative source.

## 4.5 Passive and irradiated experiments

Set \(\mathbf I_{\mathrm{dep}}=0\) to study passive energization or relaxation. Apply the high-voltage boundary at a specified time and observe how the distributed network approaches its steady state. This is a useful verification target because it isolates the \(\mathbf C\)-\(\mathbf G\) system from avalanche assumptions.

With irradiation enabled, the source term evolves with the current field. A top-hat schedule is defined by its on/off intervals; a spatial profile shapes the source across the active area. To study a transient that begins from a charged detector, first establish HV and then turn on flux. To study relaxation after irradiation, turn off the flux while maintaining HV; to study discharge, subsequently remove or disconnect the HV boundary according to the modeled circuit.

## 4.6 Discretization and convergence

In finite volume, each cell or node balance is assembled from fluxes through its faces. Across an interface, a face conductance should account for material resistance on both sides; harmonic averaging is a common conservative treatment for a series path. Nonuniform meshes are useful near thin gaps, spacer boundaries, and contacts, but all reported spatial means and percentiles must use physical cell widths/areas. Node-count statistics over-weight refined regions.

Backward Euler over one interval gives

\[
\left(\frac{\mathbf C}{\Delta t}+\mathbf G\right)\mathbf V^{n+1}
-\frac{\mathbf C}{\Delta t}\mathbf V^n
-\mathbf I_{\mathrm{dep}}(\mathbf V^{n+1},t^{n+1})=0.
\]

If \(q\) depends on field, this equation is nonlinear. Newton's method linearizes the residual using its Jacobian, then a sparse linear solver computes the correction. Time-step adaptation controls temporal error and solve robustness, but does not replace a time-convergence study.

Separate error sources should be checked: spatial discretization, time integration, nonlinear/linear solve tolerance, geometry rasterization, material parameters, charge closure, and model form. A small solver residual does not establish that the geometry is resolved or that the physical closure is accurate. A smooth field map does not establish convergence, particularly near idealized sharp contacts.

## 4.7 Dimensionality: what a 2D slice can and cannot say

A 2D \((x,z)\) solution assumes invariance in the omitted \(y\) direction, or equivalently models a cross-section with a specified extrusion depth. It cannot represent finite-width effects in \(y\), such as current flowing around an isolated disk spacer. A 2D model may instead be derived by intersecting a 3D geometry with a plane—for example, \(y=y_0\), \(x=x_0\), or an oblique plane—but the resulting calculation is still 2D and omits transport normal to that plane. A plane cut transfers the intersected shapes and materials; it does not turn a 2D solve into a 3D electrical solution.

A true 3D calculation resolves volumetric current paths. Its mesh must resolve the feature in all directions, including spacers, feeds, contacts, insulation, and finite boundaries. For publication, dimensionality, mesh, convergence, and material/source assignments should be stated with every result.

## 4.8 Verification versus validation

Verification asks whether the equations have been implemented and solved correctly: compare with analytic limits, check residuals, conservation, and grid/time refinement. Validation asks whether the selected equations, inputs, and boundary conditions represent measured behavior. Matching a planar formula that uses the same charge closure is valuable code verification, but it does not independently validate the closure. Fitting one experimental point and predicting a second is more informative than fitting both, but remains conditional on the fitted charge and material parameters.

The distinction between a physical derivation and a particular software realization should be kept explicit: algorithms and implementation details may change while the governing assumptions and conservation laws remain.

## 4.9 Link values from physical dimensions

For a uniform material link joining two cell-centered degrees of freedom, the conductance and capacitance follow directly from the geometry:

\[
g=\frac{\sigma A}{\ell},\qquad c=\frac{\epsilon A}{\ell},
\]

where \(A\) is the face area normal to current flow and \(\ell\) is the center-to-center distance. In a 2D cross-section, \(A\) includes the configured extrusion depth in the omitted direction. This is why a 2D calculation needs an explicit depth interpretation even though the plotted geometry is only a plane.

When a link crosses two material halves in series, the effective link coefficient is not the arithmetic mean of the two coefficients. For conduction,

\[
g_{\mathrm{face}}=
\left(\frac{\ell_1}{\sigma_1 A}
+\frac{\ell_2}{\sigma_2 A}\right)^{-1}.
\]

This is a resistance-in-series construction, equivalent to a distance-weighted harmonic coefficient. It prevents a thin, highly conductive neighbor from erasing the resistance of the less-conductive half. The corresponding dielectric link is assembled using permittivity and the same geometric series-capacitance reasoning. If a conductivity is exactly zero, the conductive link is zero; replacing it by a small positive number adds a real, if slow, conduction path.

In a nonuniform grid, \(\ell\), \(A\), and dual-cell widths vary from face to face. Refinement changes the numerical representation, not the intended physical feature size. A 0.2-mm gap stays 0.2 mm when the local mesh spacing changes.

## 4.10 The distributed-RC limit

A familiar one-dimensional resistive sheet is a limiting reduction of the spatial EQS model. Consider a thin plate of thickness \(t\), conductivity \(\sigma\), capacitively coupled to a reference conductor with capacitance per area \(C_A\). Its lateral sheet conductance per square is \(\sigma t\). Conservation of charge in a strip gives, schematically,

\[
C_A\frac{\partial V}{\partial t}
-\sigma t\frac{\partial^2V}{\partial x^2}
=j_{\mathrm{in}}(x,t)-j_{\mathrm{leak}}(x,t).
\]

Without source or leakage, disturbances relax diffusively with coefficient \(D=\sigma t/C_A\), so a lateral scale \(L\) has a characteristic time of order \(L^2/D\). This is not the same as the local Maxwell time \(\epsilon/\sigma\): it is a geometry-dependent sheet-charging mode. A multigap RPC has several coupled sheets/plates and capacitive links, so the full network contains a family of modes.

This reduction is useful for intuition and for checking limits. It should not be substituted for the heterogeneous EQS model when spacer contacts, patterned electrodes, finite feeds, or cross-gap coupling determine the result.

## 4.11 Time integration and Newton's method

Let \(\mathbf V^n\) be known and choose a timestep \(\Delta t\). Backward Euler approximates \(\dot{\mathbf V}\) at the new state:

\[
\dot{\mathbf V}^{n+1}\approx
\frac{\mathbf V^{n+1}-\mathbf V^n}{\Delta t}.
\]

Substituting into the network balance gives the linear step for a prescribed source, or a nonlinear residual when deposition depends on the new field:

\[
\mathbf R(\mathbf V^{n+1})=
\left(\frac{\mathbf C}{\Delta t}+\mathbf G\right)\mathbf V^{n+1}
-\frac{\mathbf C}{\Delta t}\mathbf V^n
-\mathbf I_{\mathrm{dep}}(\mathbf V^{n+1},t^{n+1})=0.
\]

Newton iteration solves \(\mathbf J_R\delta\mathbf V=-\mathbf R\), updates the state, and checks the nonlinear residual. The Jacobian is

\[
\mathbf J_R=\frac{\mathbf C}{\Delta t}+\mathbf G
-\frac{\partial\mathbf I_{\mathrm{dep}}}{\partial\mathbf V}.
\]

The minus sign follows from defining the residual as passive left-hand side minus source. A code may organize residual signs differently, but the physical equation and Jacobian must agree. A line search can improve robustness when a full Newton correction leaves the meaningful range of the charge closure. It does not change the physical closure or guarantee that the timestep is accurate.

The sparse linear solver is an inner numerical method. Conjugate gradient requires a symmetric positive-definite system; a field-dependent deposition Jacobian can destroy symmetry or definiteness. GMRES handles general nonsymmetric systems but needs a useful preconditioner. Direct factorization remains an important reference and fallback. Tolerance, residual, iteration count, fallback, and solver timing should be recorded.

## 4.12 External source circuit as part of the electrical system

An ideal voltage boundary at the source terminals does not impose the same voltage directly on the detector electrode if a finite feed lies between them. For example, a Thevenin source with voltage \(V_s(t)\), output resistance \(R_s\), a physical series resistor, switch, feed conductor, and detector load obeys current balance across the circuit elements and the distributed detector network. The source-terminal voltage may remain finite while the detector charges through the impedance.

If the output is open, the source can maintain its terminal voltage while delivering negligible steady current. The detector is disconnected and does not magically reach \(V_s\). If it had prior charge, it retains its state except for leakage/parasitic paths. If the switch closes, a charging transient occurs. To model source impedance or a protection resistor, add circuit elements; do not create artificial numerical rules that force detector voltage to a desired level.

Representing conductor and insulation regions does not infer the internal regulation electronics or hidden impedances of a real supply. Those parameters must come from the hardware description when the research question depends on them.

## 4.13 A verification ladder for new setups

For a new geometry or charge closure, verify from simpler to more coupled cases:

1. **Material map:** plot \(\epsilon\), \(\sigma\), contacts and mesh; verify physical dimensions and continuity of each intended conductor.
2. **Passive initial state:** no deposition; check prescribed terminal potentials, floating-plate potentials, global residual and reaction-current balance.
3. **Passive transient:** apply a voltage step and compare final state with a stationary solution; refine time step and mesh around thin layers and interfaces.
4. **Simple source:** apply a prescribed conservative interface current and check the integrated charge transfer and sign convention.
5. **Planar closure:** activate one tabulated \(q(E,P,g)\) curve in a uniform geometry and compare its stationary fixed point with an independent DC calculation using the same table.
6. **Heterogeneous test:** add one spacer or material feature, preserving a matched no-feature control and evaluating area-weighted field statistics.
7. **Full operating schedule:** activate the intended HV and flux histories only after the above checks pass; retain a dark control where it isolates the source-induced change.

At each level distinguish spatial error, time error, nonlinear/linear residual, uncertainty in the material and charge inputs, and model-form error. Checking that a geometry can be constructed is only the first rung; it says nothing about transient accuracy.

## 4.14 The same equation in weak form and finite elements

One conservative nodal discretization can be viewed as a spatial network. A finite-element method is a different discretization of the same physical problem, not a different constitutive law. To see the connection, define

\[
\mathbf F=\sigma\nabla V+\epsilon\nabla\dot V,
\qquad \nabla\cdot\mathbf F=0
\]

in passive bulk material. Multiply by a test function \(w\), integrate over the domain, and integrate by parts:

\[
\int_\Omega \nabla w\cdot
\left(\sigma\nabla V+\epsilon\nabla\dot V\right)\,d\Omega
=\int_{\partial\Omega}w\,\mathbf F\cdot\mathbf n\,d\Gamma.
\]

Boundary terms encode prescribed voltages or currents; internal interface terms encode deposited current when the interface is an impressed source. With nodal basis functions \(N_a\), approximate \(V=\sum_bN_bV_b\) and choose \(w=N_a\). This yields

\[
C_{ab}=\int_\Omega\epsilon\,\nabla N_a\cdot\nabla N_b\,d\Omega,
\qquad
G_{ab}=\int_\Omega\sigma\,\nabla N_a\cdot\nabla N_b\,d\Omega,
\]

and hence \(\mathbf C\dot{\mathbf V}+\mathbf G\mathbf V=\mathbf I_{\rm dep}\), with boundary contributions handled consistently. The weak form needs only first derivatives of the basis functions and naturally accommodates piecewise material coefficients. A conservative finite-volume method instead starts from the integrated current balance of each control volume and constructs face fluxes. Both produce sparse current-balance systems; the matrix equation alone does not identify which discretization was used.

FEM can be attractive for curved, conforming geometry and complicated boundaries. Finite volume makes local current conservation and face-by-face material fluxes especially explicit. Neither is automatically more accurate: geometry representation, interface treatment, mesh quality, quadrature, boundary conditions, and convergence control the result. A numerical method should be identified by its actual assembly and discretization, not by the appearance of its matrices.

## 4.15 Energy, passivity, and the voltage reference

For a passive network with fixed boundary potentials, symmetric positive semidefinite matrices, and no impressed source, the stored capacitive energy on free degrees of freedom is

\[
U=\tfrac12\mathbf V^T\mathbf C\mathbf V.
\]

Using \(\mathbf C\dot{\mathbf V}+\mathbf G\mathbf V=0\),

\[
\frac{dU}{dt}
=\mathbf V^T\mathbf C\dot{\mathbf V}
=-\mathbf V^T\mathbf G\mathbf V\leq0.
\]

This is a useful sign and stability check: passive conduction dissipates energy rather than amplifying it. Time-varying prescribed boundaries can inject or remove energy, so the simple decay identity applies only after boundary work is accounted for or to a source-free problem with fixed boundaries.

An isolated resistor-capacitor graph has no absolute voltage reference: adding the same constant to every node leaves every branch voltage unchanged. Its conductance matrix therefore has a constant-vector null mode. A physical reference is supplied by a grounded/prescribed node or an explicitly modeled connection. A singular solve should not be “fixed” by silently pinning a physically meaningful floating detector node; first determine whether the physical circuit has a reference and whether the model includes it.

For one resistor \(R\) feeding one capacitor \(C\), Kirchhoff’s law gives \(C\dot V+(1/R)V=V_s/R\). A voltage step from zero produces \(V(t)=V_s(1-e^{-t/(RC)})\). A distributed RPC replaces this single time constant with coupled modes determined by the full geometry, materials, and boundary conditions.

## 4.16 Independent numerical checks with another formulation

A second solver can test discretization and implementation only when it represents the same equations and physical problem. A useful independent FEM/commercial-solver comparison would progress through matched cases:

1. homogeneous dielectric capacitor and a voltage step;
2. layered dielectric/conductive stack with an analytical one-dimensional reference;
3. finite-conductivity plate with no irradiation;
4. prescribed interface current with a verified sign and integrated charge;
5. uniform planar geometry with the same deposited-charge closure and stationary DC fixed point;
6. one disk spacer, then a fishing-line section, with the same geometry, materials, contacts, and finite boundaries.

Compare potentials, integrated terminal currents, interface fluxes, and physically weighted field metrics. Refine both meshes and timesteps. A pointwise peak at an ideal sharp corner is a poor convergence target; compare profiles away from the singular idealization or use a finite, physically specified contact geometry. Agreement between two discretizations supports numerical verification. It does not independently validate a charge closure or material input shared by both. A commercial package is another numerical implementation, not an automatic authority about which model is physically correct.

## 4.17 Self-check questions

1. Why does an EQS model retain displacement current but neglect electromagnetic-wave propagation?
2. What physical information is represented by \(\mathbf C\), and what by \(\mathbf G\)?
3. Why does a finite source-to-receiver deposition kernel contain more information than one scalar \(q(E)\) value per gap column?
4. If a spacer intercepts part of an avalanche’s charge, what must happen to that contribution in a conservative model?
5. Why can a lower Newton residual coexist with an inaccurate field near a spacer?
6. What does agreement with a DC calculation using the same \(q(E)\) closure verify, and what does it not verify?

Suggested answers: (1) the approximation retains local electric-field storage and charge relaxation while neglecting inductive propagation; (2) dielectric storage/displacement response and passive Ohmic relaxation, respectively; (3) it resolves where signed charge from each incident source bin is received, including cross-position transport and species; (4) it must be recorded on a physical spacer receiver and mapped into the electrical state or explicitly stored by a future surface-charge state, never reassigned or discarded; (5) it measures algebraic solution of the discretized equations, not mesh adequacy, geometry fidelity, time error, or model-form error; (6) it verifies the numerical EQS stationary limit for that prescribed closure, not the closure’s independent physical validity.
