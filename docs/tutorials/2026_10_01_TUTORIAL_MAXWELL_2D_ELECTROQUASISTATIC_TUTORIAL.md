# From Maxwell's Equations to a 2D Electroquasistatic MRPC Solver

## Field theory, finite volumes, finite elements, COMSOL, nonlinear time integration, and the actual Python implementation

> **Part II of a two-part sequence.** Part I is
> `docs/tutorials/2026_10_01_TUTORIAL_RC_CIRCUIT_FORMALIZATION_TUTORIAL.md`, which develops RC elements, nodal analysis, distributed RC networks, the matrix equation `C dV/dt + G V = I(V,t)`, and the nonlinear time-integration machinery used here.

**Level:** upper-undergraduate / beginning graduate physics and applied mathematics  
**Purpose:** to understand, rather than merely use, the final two-dimensional temporal MRPC field model in this repository.

---

# Preface

The central object in the present MRPC simulation is not a circuit diagram and it is not a full electromagnetic-wave calculation. It is a **two-dimensional electroquasistatic field model** of the complete detector stack. The unknown is the electric potential

```math
V(x,z,t),
```

from which the field is reconstructed as

```math
\mathbf E(x,z,t)=-\nabla V(x,z,t).
```

Glass, gas, and polymer spacer are all treated as linear dielectric materials
with finite bulk conductivity in the present macroscopic model. The gas and
spacer conductivities are deliberately small configurable leakage terms, not
models of avalanche transport. Rate loading is coupled separately through the
explicit factorization `j = flux * q_dep(E_eff)`: the incident flux is
prescribed, while the mean deposited charge per event `q_dep(E_eff)` is the
detector-response closure. The resulting interface current is deposited on the
gas-facing surfaces and the nonlinear, time-dependent field problem is solved
on a nonuniform two-dimensional mesh.

This tutorial develops that statement from first principles.

The intended reader has a bachelor's-level background in physics and mathematics: multivariable calculus, ordinary differential equations, linear algebra, and introductory electromagnetism. Part I of this sequence is

```text
docs/tutorials/2026_10_01_TUTORIAL_RC_CIRCUIT_FORMALIZATION_TUTORIAL.md
```

and is an especially useful prerequisite because the final field discretization will lead back to the matrix equation

```math
\mathbf C\dot{\mathbf V}+\mathbf G\mathbf V
=\mathbf I(\mathbf V,t).
```

A major goal of this chapter is to show **why that circuit-looking equation is also a discretized Maxwell equation**.

The tutorial also explains how a package such as COMSOL Multiphysics would formulate the same class of problem with the **finite element method (FEM)**, whereas the present Python solver uses a **nodal finite-volume / distributed-network discretization on an orthogonal nonuniform grid**.

---

# 1. What the present simulation is — and is not

The canonical model in this repository is the full-stack temporal two-dimensional solver implemented primarily in

```text
src/mrpc_sim/model2d_nodal.py
src/mrpc_sim/mesh2d.py
src/mrpc_sim/runner2d_nodal_adaptive.py
```

with the workflow driven by

```text
scripts/run_corners_2d.py
```

The model is:

- two-dimensional in the detector cross section $(x,z)$;
- time dependent;
- electroquasistatic;
- based on one scalar potential degree of freedom per mesh node;
- conservative in the nodal/current-balance sense;
- sparse;
- nonlinear when the selected deposited-charge closure q_dep(E_eff) depends on the gap field;
- solved implicitly in time with Newton iterations and backtracking.

It is **not**:

- a three-dimensional detector simulation;
- a full-wave Maxwell solver;
- a microscopic avalanche simulation;
- a Garfield++/Magboltz transport calculation;
- a finite-element implementation;
- a mechanical contact/deformation model.

The distinction between the **physical model** and the **numerical discretization** will be important throughout this tutorial.

---

# 2. The four Maxwell equations

In macroscopic SI form, Maxwell's equations may be written

```math
\nabla\cdot\mathbf D=\rho_f,
```

```math
\nabla\cdot\mathbf B=0,
```

```math
\nabla\times\mathbf E=-\frac{\partial\mathbf B}{\partial t},
```

```math
\nabla\times\mathbf H
=\mathbf J_f+\frac{\partial\mathbf D}{\partial t}.
```

Here

- $\mathbf E$ is the electric field;
- $\mathbf D$ is the electric displacement;
- $\mathbf B$ is the magnetic flux density;
- $\mathbf H$ is the magnetic field intensity;
- $\rho_f$ is free charge density;
- $\mathbf J_f$ is free/conduction current density.

For linear isotropic media we use, to first approximation,

```math
\mathbf D=\epsilon\mathbf E,
```

with

```math
\epsilon=\epsilon_0\epsilon_r.
```

For an Ohmic material,

```math
\mathbf J_c=\sigma\mathbf E,
```

where $\sigma$ is the conductivity. Equivalently,

```math
\sigma=\frac{1}{\rho},
```

where $\rho$ is the bulk resistivity.

In the present model glass, gas, and spacer all obey this macroscopic Ohmic
bulk law with piecewise constant conductivity. The gas and spacer values are
small configurable leakage conductivities and are kept physically distinct from
the separate avalanche/rate-loading interface source.

---

# 3. Charge conservation is already inside Maxwell's equations

Take the divergence of the Ampère-Maxwell equation:

```math
\nabla\cdot(\nabla\times\mathbf H)
=
\nabla\cdot\mathbf J_f
+
\frac{\partial}{\partial t}(\nabla\cdot\mathbf D).
```

The divergence of a curl is identically zero, so

```math
0=
\nabla\cdot\mathbf J_f
+
\frac{\partial\rho_f}{\partial t}.
```

Therefore

```math
\boxed{
\frac{\partial\rho_f}{\partial t}
+
\nabla\cdot\mathbf J_f=0
}
```

is the local continuity equation.

This equation expresses local charge conservation. It is not an additional empirical rule placed on top of Maxwell's equations; it follows from them.

For the detector model, current conservation is the central organizing principle. The finite-volume discretization will enforce a discrete version of this conservation law at every node.

---

# 4. Conduction current and displacement current

A changing electric field produces a displacement-current contribution

```math
\mathbf J_d=\frac{\partial\mathbf D}{\partial t}.
```

For a linear dielectric with time-independent $\epsilon$,

```math
\mathbf J_d
=
\epsilon\frac{\partial\mathbf E}{\partial t}.
```

The combination

```math
\mathbf J_{\rm tot}
=
\mathbf J_c+\mathbf J_d
```

is especially useful in the electroquasistatic problem.

For the glass,

```math
\mathbf J_{\rm tot}
=
\sigma\mathbf E
+
\epsilon\frac{\partial\mathbf E}{\partial t}.
```

The two terms are the continuum analogues of resistor current and capacitor current.

This is the first deep bridge between circuit theory and field theory:

```math
I_R=G\,\Delta V
```

and

```math
I_C=C\,\frac{d\Delta V}{dt}
```

become, per unit area,

```math
\mathbf J_c=\sigma\mathbf E
```

and

```math
\mathbf J_d=\epsilon\frac{\partial\mathbf E}{\partial t}.
```

---

# 5. Why we do not solve the full electromagnetic-wave problem

Maxwell's equations support wave propagation. In a general electromagnetic simulation, $\mathbf E$ and $\mathbf B$ are dynamically coupled and disturbances propagate at a finite speed.

That is not the regime of interest in the MRPC charging problem.

The detector dimensions are of order centimeters, while the relevant resistive charging and rate-dependent relaxation times extend from milliseconds to seconds or much longer. The electromagnetic transit time across a detector of characteristic size $L$ is approximately

```math
\tau_{\rm EM}\sim\frac{L}{c}.
```

For $L\sim 0.1\ \mathrm m$,

```math
\tau_{\rm EM}\sim 3\times10^{-10}\ \mathrm s.
```

That is many orders of magnitude smaller than the RC evolution times being modeled.

Thus the electromagnetic field can be regarded as adjusting essentially instantaneously on the slow charging timescale. The dominant dynamics are charge redistribution, resistive conduction, dielectric polarization, and the field-dependent avalanche loading.

This motivates a quasistatic approximation.

---

# 6. Electroquasistatics: what is neglected and what is retained

A common conceptual mistake is to say that quasistatics means "drop all time derivatives." That is false.

In the **electroquasistatic (EQS)** approximation, magnetic induction in Faraday's law is neglected to leading order:

```math
\nabla\times\mathbf E\approx 0.
```

This permits the electric field to be represented by a scalar potential:

```math
\boxed{\mathbf E=-\nabla V.}
```

However, the displacement current

```math
\frac{\partial\mathbf D}{\partial t}
```

is retained. Indeed, without it there would be no capacitive dynamics and no distributed RC model.

So the approximation is:

> neglect inductive/wave dynamics, but retain time-dependent electric charging.

This is exactly the regime appropriate to a slowly evolving high-voltage resistive detector.

---

# 7. A useful scale estimate for the EQS approximation

Faraday's law has the characteristic scaling

```math
\frac{E}{L}
\sim
\frac{B}{T},
```

where $L$ is a spatial scale and $T$ a temporal scale.

The magnetic field generated by slow currents is correspondingly small when the evolution time is very long compared with $L/c$. A dimensionless parameter controlling retardation is roughly

```math
\eta\sim\frac{L}{cT}.
```

When

```math
\eta\ll1,
```

propagation and inductive effects are parametrically small on the timescale of interest.

For the MRPC rate problem, this inequality is overwhelmingly satisfied.

This does **not** prove that every magnetic effect is zero. It says that they are outside the accuracy and physical scope of the present macroscopic charging model.

---

# 8. Scalar potential and the 2D field

Because

```math
\nabla\times\mathbf E\approx0,
```

we write

```math
\mathbf E=-\nabla V.
```

In the two-dimensional $(x,z)$ cross section,

```math
\mathbf E
=
E_x\,\hat{\mathbf x}
+
E_z\,\hat{\mathbf z},
```

with

```math
E_x=-\frac{\partial V}{\partial x},
```

```math
E_z=-\frac{\partial V}{\partial z}.
```

The model assumes translational invariance in the omitted out-of-plane direction. Numerically, the present implementation uses a unit out-of-plane depth,

```math
d_y=1\ \mathrm m,
```

so currents are naturally interpreted per meter of detector depth unless converted or normalized otherwise.

This 2D reduction is a physical symmetry/model assumption, not merely a plotting choice.

---

# 9. Deriving the electroquasistatic potential equation

Away from explicit current injection surfaces, total current conservation gives

```math
\nabla\cdot
\left(
\mathbf J_c
+
\frac{\partial\mathbf D}{\partial t}
\right)=0.
```

Use

```math
\mathbf J_c=\sigma\mathbf E,
```

```math
\mathbf D=\epsilon\mathbf E,
```

and

```math
\mathbf E=-\nabla V.
```

Then

```math
\nabla\cdot
\left[
-\sigma\nabla V
-
\epsilon\nabla\left(\frac{\partial V}{\partial t}\right)
\right]
=0.
```

Multiplying by $-1$,

```math
\boxed{
\nabla\cdot
\left[
\sigma\nabla V
+
\epsilon\nabla\dot V
\right]
=0
}
```

for time-independent $\sigma$ and $\epsilon$.

This is the continuum parent equation of the passive part of the current Python model.

If a prescribed bulk current density $\mathbf J_e$ is present, it appears inside the conserved flux. If current is injected on an interface, it appears through the boundary/interface flux condition instead. In the present MRPC implementation the avalanche is represented as **interface current injection**, not as a bulk Ohmic conductivity of the gas.

---

# 10. Static limits contained in the same equation

The EQS equation contains several familiar problems as limits.

## 10.1 Pure electrostatics

If conductivity is zero and the field is stationary,

```math
\sigma=0,
\qquad
\dot V=0,
```

the dynamic current equation alone does not determine the dielectric electrostatic potential; one instead uses Gauss's law,

```math
\nabla\cdot(\epsilon\nabla V)=-\rho_f.
```

In charge-free regions,

```math
\nabla\cdot(\epsilon\nabla V)=0.
```

## 10.2 Steady conduction

At long-time DC equilibrium, the displacement-current term vanishes:

```math
\nabla\cdot(\sigma\nabla V)=0
```

away from current sources.

## 10.3 Transient resistive dielectric

During charging, both terms matter:

```math
\nabla\cdot(\sigma\nabla V)
+
\nabla\cdot(\epsilon\nabla\dot V)=0.
```

That is the regime represented by the glass in the MRPC model.

## 10.4 A subtle point about purely dielectric internal degrees of freedom

It is tempting to set $\dot V=0$ and conclude that capacitance is irrelevant to every aspect of the final state. That is too quick when some internal degrees of freedom are connected only capacitively.

For an ideal dielectric subregion with $\sigma=0$, the stationary current equation contains no conductive term that uniquely fixes every internal dielectric-node voltage. The **dynamical history and conserved charge** can select the final state reached by the capacitive network. In the discrete model, the initial capacitive state and the subsequent evolution therefore matter even though $\mathbf C\dot{\mathbf V}=0$ once equilibrium has actually been reached.

This is the field-theory counterpart of a floating capacitor node in circuit theory: at DC its capacitor current is zero, but its voltage can still encode the charge established during the preceding evolution.

---

# 11. Maxwell relaxation time

For a homogeneous material the characteristic charge-relaxation time is

```math
\boxed{
\tau_M=\frac{\epsilon}{\sigma}=\rho\epsilon.
}
```

This may be derived by combining charge conservation, Gauss's law, and Ohm's law in a homogeneous medium.

It is also exactly what one obtains from a parallel-plate resistor and capacitor occupying the same geometry:

```math
R=\rho\frac{\ell}{A},
```

```math
C=\epsilon\frac{A}{\ell},
```

so

```math
RC=\rho\epsilon.
```

This identity is one reason the circuit and continuum viewpoints fit together so naturally.

---

# 12. Boundary conditions in the detector model

A PDE is not defined by its differential equation alone. Boundary conditions are part of the mathematical problem.

The present full-stack model fixes the outer electrode potentials. In schematic form,

```math
V(x,z_{\rm bottom},t)=0,
```

```math
V(x,z_{\rm top},t)=V_{\rm HV}.
```

With three gaps at $3\ \mathrm{kV}$ per gap,

```math
V_{\rm HV}=9\ \mathrm{kV}.
```

These are **Dirichlet boundary conditions**.

At the lateral edges, the physical intention is electrical insulation / no normal current through the side boundary. In continuum form the natural condition is

```math
\mathbf n\cdot
\left(
\sigma\nabla V
+
\epsilon\nabla\dot V
\right)=0.
```

This is a Neumann-type flux condition for the EQS problem.

---

# 13. Material-interface conditions

The detector contains glass/gas and gas/spacer interfaces. Maxwell's equations impose interface conditions.

For an ordinary interface without an imposed electric dipole sheet, the tangential electric field is continuous:

```math
\mathbf n\times(\mathbf E_2-\mathbf E_1)=0.
```

Because $\mathbf E=-\nabla V$, this is consistent with a continuous scalar potential:

```math
V_1=V_2
```

at the interface.

The normal displacement field obeys

```math
\mathbf n\cdot(\mathbf D_2-\mathbf D_1)=\rho_s,
```

where $\rho_s$ is free surface charge density.

For the total EQS current, in the absence of an imposed sheet source, the normal flux is continuous:

```math
\mathbf n\cdot
\left(
\mathbf J_c+\frac{\partial\mathbf D}{\partial t}
\right)_1
=
\mathbf n\cdot
\left(
\mathbf J_c+\frac{\partial\mathbf D}{\partial t}
\right)_2.
```

The present nodal mesh places every horizontal glass/gap interface on an explicit row of nodes. There is one shared potential degree of freedom on the interface, so potential continuity is built directly into the representation.

---

# 14. Where the rate-loading phenomenology enters

The passive EQS field equation does not by itself determine how much charge one
incident particle transfers across an active gas gap. The present model therefore
separates the rate-loading problem into two steps.

First, the incident flux is prescribed as a constant operating-point input,
$\Phi$. Second, a deposited-charge closure supplies the mean transferred charge
per event,

```math
\bar q_{\rm dep}
=
\bar q_{\rm dep}\!\left(|E_{\rm eff}|\right),
```

where

```math
E_{\rm eff}(x,t)
=
\frac{V_{\rm upper}(x,t)-V_{\rm lower}(x,t)}{d_{\rm gap}}.
```

The mean loading current density then follows from the averaging identity

```math
\boxed{
j(x,t)=
\Phi\,
\bar q_{\rm dep}\!\left(|E_{\rm eff}(x,t)|\right).
}
```

This factorization is important. The field dependence is assigned to
$\bar q_{\rm dep}(E)$, not introduced as an independent empirical $j(E)$ law.

The former normalized-logistic deposited-charge closure has been removed. A
separate sigmoid response remains only in the legacy efficiency-analysis helper;
it is not a simulation charge closure.

```math
\bar q_{\rm dep}(E)
=
q_{\rm ref}\,
f_{\rm sigmoid}(E/E_0).
```

A constant-charge baseline and directly tabulated empirical $q(E)$ curves are
also supported. Changing the deposited-charge closure changes the
detector-response phenomenology without changing the EQS solver.

The resulting current is zeroed in columns blocked by spacer material and is
deposited with equal and opposite signs on the two gas-facing interface rows.

Thus the canonical model is not saying

```math
\mathbf J_{\rm gas}=\sigma_{\rm avalanche}\mathbf E
```

throughout the gas volume. It represents the macroscopic net charge transfer as
an interface source. Within the **rate-loading chain**, the strong
detector-response phenomenology is concentrated in
$\bar q_{\rm dep}(E_{\rm eff})$; $j=\Phi\bar q$ is rate bookkeeping, and the
subsequent voltage/field redistribution is computed by the electroquasistatic
model.

See `docs/model_reference/2026_10_12_MODEL_RATE_LOADING_CLOSURE.md` for the explicit robustness hierarchy.

---

# 15. The full continuum picture

The conceptual field model can therefore be summarized as follows.

Inside passive material domains:

```math
\nabla\cdot
\left[
\sigma(x,z)\nabla V
+
\epsilon(x,z)\nabla\dot V
\right]=0.
```

Material properties are piecewise defined:

```math
\sigma=
\begin{cases}
1/\rho_{\rm glass}, & \text{glass},\\
\sigma_{\rm gas}, & \text{gas},\\
\sigma_{\rm spacer}, & \text{spacer},
\end{cases}
```

and

```math
\epsilon
=
\epsilon_0
\begin{cases}
\epsilon_{r,\rm glass}, & \text{glass},\\
\epsilon_{r,\rm gas}, & \text{gas},\\
\epsilon_{r,\rm spacer}, & \text{spacer}.
\end{cases}
```

The outer electrodes impose Dirichlet potentials. Lateral boundaries are insulating. Avalanche current is imposed at the gas-facing interfaces.

The rest of the simulation problem is now numerical analysis: how do we represent and solve this PDE efficiently and accurately?

---

# 16. Three major spatial-discretization families

For this kind of PDE, three standard approaches are especially relevant:

1. **finite differences (FDM);**
2. **finite volumes (FVM);**
3. **finite elements (FEM).**

All can approximate the same continuum physics. They differ in how they transform the differential equation into a finite-dimensional algebraic system.

The current repository uses a nodal finite-volume/network formulation. COMSOL normally uses FEM for the corresponding AC/DC interfaces.

Understanding the difference is important because it prevents a common confusion:

> a different numerical method does not automatically mean a different physical model.

---

# 17. Finite differences: the shortest route from derivatives to algebra

Suppose, for illustration, that $V(x,z)$ is sampled on a uniform Cartesian grid with spacing $h$.

A second derivative can be approximated by

```math
\frac{\partial^2 V}{\partial x^2}
\approx
\frac{V_{i+1,j}-2V_{i,j}+V_{i-1,j}}{h^2}.
```

Similarly in $z$.

For Laplace's equation,

```math
\nabla^2 V=0,
```

the standard five-point stencil becomes

```math
-4V_{i,j}
+V_{i+1,j}+V_{i-1,j}
+V_{i,j+1}+V_{i,j-1}=0.
```

Finite differences are conceptually direct and excellent on simple structured grids.

Their disadvantages become more evident when geometry is irregular, material interfaces are complicated, or local conservation is central.

---

# 18. Finite volumes: start from conservation

Finite volume methods begin not from a pointwise derivative formula, but from the integral conservation law.

For a control volume $\Omega_i$ surrounding node $i$,

```math
\int_{\Omega_i}
\nabla\cdot\mathbf F\,d\Omega=0,
```

where the passive EQS flux is

```math
\mathbf F
=
\sigma\nabla V
+
\epsilon\nabla\dot V.
```

By the divergence theorem,

```math
\oint_{\partial\Omega_i}
\mathbf F\cdot\mathbf n\,dS=0.
```

Therefore the sum of conductive and displacement-current fluxes through all control-volume faces is zero.

That is simply Kirchhoff's current law written for a small spatial volume.

This is why FVM is so natural for the present problem.

---

# 19. One face between two neighboring nodes

Consider two neighboring nodes $i$ and $j$ separated by distance $\ell_{ij}$. Let the dual face between their control volumes have area $A_{ij}$.

Approximate the normal potential gradient by

```math
\frac{\partial V}{\partial n}
\approx
\frac{V_j-V_i}{\ell_{ij}}.
```

The conductive current through the face is then

```math
I^{(G)}_{ij}
\approx
\sigma_{ij}
\frac{A_{ij}}{\ell_{ij}}
(V_i-V_j).
```

Define the face conductance

```math
G_{ij}
=
\sigma_{ij}\frac{A_{ij}}{\ell_{ij}}.
```

The displacement current is

```math
I^{(C)}_{ij}
\approx
\epsilon_{ij}
\frac{A_{ij}}{\ell_{ij}}
(\dot V_i-\dot V_j).
```

Define

```math
C_{ij}
=
\epsilon_{ij}\frac{A_{ij}}{\ell_{ij}}.
```

Thus one spatial face behaves exactly like a parallel resistor-capacitor connection between neighboring potential nodes.

---

# 20. Local matrix contribution of one link

For a conductive link of value $g$ between nodes $i$ and $j$, the nodal current contribution is

```math
g(V_i-V_j)
```

at node $i$ and its negative at node $j$.

Therefore the global conductance matrix receives

```math
g
\begin{pmatrix}
1 & -1\\
-1 & 1
\end{pmatrix}.
```

Likewise a capacitive link of value $c$ contributes

```math
c
\begin{pmatrix}
1 & -1\\
-1 & 1
\end{pmatrix}
```

to the capacitance matrix.

After every link has been assembled,

```math
\boxed{
\mathbf C\dot{\mathbf V}
+
\mathbf G\mathbf V
=
\mathbf I(\mathbf V,t).
}
```

This is simultaneously

- a nodal RC-network equation;
- a finite-volume discretization of the EQS current-conservation PDE.

That equivalence is the most important structural idea in the whole simulation.

---

# 21. The actual mesh is nonuniform

The canonical model does not use a uniform fine grid over the entire $80\ \mathrm{mm}$ detector width. That would spend most of the computational cost in regions where the solution is smooth.

Instead, `mesh2d.py` constructs a nonuniform orthogonal mesh:

- fine cells near spacer geometric features;
- medium cells in a surrounding transition region;
- coarse cells in the far field;
- layer-conforming cells in $z$ so every glass/gap interface is an exact node row.

The default validated configuration used approximately

```text
x fine     0.025 mm
x medium   0.25  mm
x coarse   2.0   mm
z gas      0.025 mm
z glass    0.07  mm
```

for the standard temporal 2D runs.

The crucial point is that **the physical model does not change between fine and coarse regions**. Only the spatial resolution changes.

---

# 22. Geometry-conforming interfaces in the z direction

The $z$ mesh is generated one material layer at a time.

For each glass plate and gas gap, the interval is subdivided independently, with the layer endpoint inserted exactly into the global node array.

Thus a glass/gas boundary is not hidden inside a numerical cell. It is an explicit node row.

This gives two advantages:

1. the same potential degree of freedom belongs to both sides of the interface;
2. avalanche current can be deposited exactly on the intended gas-facing rows.

This is a strong design choice in the current implementation.

---

# 23. How the actual code builds horizontal links

Consider two neighboring nodes in the $x$ direction on node row $j$.

In `model2d_nodal.py`, the link may have one element strip above it, one below it, or both. The code integrates the local permittivity and conductivity over the half-heights adjacent to the nodal link.

Schematically,

```math
C_x
=
\frac{d_y}{\Delta x}
\sum_k
\epsilon_k h_k,
```

```math
G_x
=
\frac{d_y}{\Delta x}
\sum_k
\sigma_k h_k,
```

where $h_k$ are the adjacent half-cell heights contributing to the dual face.

The corresponding Python structure is essentially

```python
c_int += EPS0 * epsr_elem[je, i] * height
g_int += sigma_elem[je, i] * height

C_link = c_int * depth / dx[i]
G_link = g_int * depth / dx[i]
```

This is a geometric integral over the dual face, not a generic constant stencil.

---

# 24. How the code builds vertical links

For neighboring nodes in the $z$ direction,

```math
C_z
=
\frac{d_y}{\Delta z}
\sum_k
\epsilon_k w_k,
```

```math
G_z
=
\frac{d_y}{\Delta z}
\sum_k
\sigma_k w_k,
```

where $w_k$ are the adjacent half-cell widths in $x$.

The implementation mirrors the horizontal case.

Because the horizontal material interfaces are explicit node rows, each vertical node-to-node segment lies inside the corresponding layer interval. This makes the material assignment particularly transparent in the layered stack.

---

# 25. What “nodal finite volume” means here

There are several variants of FVM. The present implementation is best thought of as a **node-centered orthogonal finite-volume / network discretization**.

The primary unknowns live at nodes. Around each node one may imagine a dual control volume. Fluxes through the dual faces are represented by two-point potential differences.

On an orthogonal Cartesian mesh this construction is especially simple and yields a graph-Laplacian matrix structure.

It is not a general unstructured finite-volume package. It is a specialized discretization designed for this layered two-dimensional geometry.

---

# 26. Material representation of the fishing line

The fishing line has a circular cross section in the $(x,z)$ plane. The code classifies each rectangular primal element by its center:

```math
(x-x_c)^2+(z-z_c)^2\le r^2.
```

Elements satisfying this condition are assigned spacer material properties.

Therefore the circular boundary is represented on the Cartesian material grid as a pixelated/stair-stepped approximation whose fidelity improves under mesh refinement.

This is one place where a geometry-conforming finite-element mesh can have an important advantage.

---

# 27. Fixed and free degrees of freedom

Let the complete nodal voltage vector be partitioned into free and fixed components:

```math
\mathbf V
=
\begin{pmatrix}
\mathbf V_f\\
\mathbf V_b
\end{pmatrix},
```

where $\mathbf V_b$ contains the prescribed bottom and top electrode voltages.

The matrices are partitioned accordingly:

```math
\mathbf C
=
\begin{pmatrix}
\mathbf C_{ff} & \mathbf C_{fb}\\
\mathbf C_{bf} & \mathbf C_{bb}
\end{pmatrix},
```

and similarly for $\mathbf G$.

The numerical solve is performed only for $\mathbf V_f$. This eliminates the Dirichlet degrees of freedom from the unknown vector while retaining their contributions to the right-hand side.

---

# 28. The capacitive initial state

The code initializes the detector after the HV step by solving

```math
\mathbf C_{ff}\mathbf V_f
+
\mathbf C_{fb}\mathbf V_b=0.
```

Thus

```math
\boxed{
\mathbf V_f
=-\mathbf C_{ff}^{-1}\mathbf C_{fb}\mathbf V_b.
}
```

This is the discrete capacitive-divider state associated with the imposed electrode potentials and zero initial free nodal charge on the unconstrained nodes, under the conventions of the assembled capacitance matrix.

It is important that the initial condition is not an arbitrary linear voltage interpolation hard-coded by hand. It follows from the assembled dielectric network.

---

# 29. Effective gap field used by the avalanche law

For each gas gap and each $x$ node, the code identifies the lower and upper interface rows and evaluates

```math
E_{\rm eff}(x)
=
\frac{V_{\rm upper}(x)-V_{\rm lower}(x)}{d_{\rm gap}}.
```

This is not the local pointwise value of $|\mathbf E(x,z)|$ inside the gas. It is an **effective vertical gap field** derived from the potential difference across the entire gap.

That distinction is essential when interpreting the model.

The nonlinear current source uses $E_{\rm eff}$, whereas local field maps used for visualization are reconstructed from spatial derivatives of $V$.

---

# 30. The deposited-charge closure q(E)

The rate-loading phenomenology is implemented in
`src/mrpc_sim/rate_loading.py`.

Let

```math
u=\frac{|E_{\rm eff}|}{E_0}.
```

The solver first evaluates a mean deposited charge per event,

```math
q_{\rm dep}=q_{\rm dep}(u),
```

and only then constructs the current density through

```math
j=\Phi q_{\rm dep}.
```

The default historical option uses a logistic factor

```math
L(u)=
\frac{1}{1+\exp[-(u-u_{50})/w]},
```

normalized so that the factor is unity at the nominal field and clipped to
$[0,1]$:

```math
q_{\rm dep}(u)=q_{\rm ref}f(u).
```

This sigmoid is therefore one optional model for deposited charge, not a
first-principles current law. The code also provides a constant-charge baseline
and a tabulated empirical charge model. New charge closures can be added without
changing the electroquasistatic solver.

---

# 31. Discrete current deposition

At a given $x$ node, the current density is converted to a current using the nodal dual width $w_x$ and unit depth:

```math
I_i
=
j_i\,w_{x,i}\,d_y.
```

The code stores $j_0$ in $\mathrm{A/cm^2}$, so it multiplies by $10^4$ to convert to $\mathrm{A/m^2}$.

The source is then added as

```math
+I_i
```

on one gas-facing interface node and

```math
-I_i
```

on the opposite interface node.

Therefore each local avalanche source is charge-conserving at the discrete source level: whatever current leaves one interface enters the other.

---

# 32. Why the spacer columns suppress the source

The code marks $x$ positions whose vertical gap column intersects the spacer.

For those columns,

```math
j=0.
```

This represents the absence of an active gas avalanche path through the blocked column in the simplified vertical-track/current model.

For the disk, blocked columns span the configured $2\ \mathrm{mm}$ lateral width. For the circular fishing line, the blocked interval is based on the line radius around the center.

This is another phenomenological modeling choice that should be distinguished from the electroquasistatic field equation itself.

---

# 33. The semi-discrete nonlinear ODE system

After spatial discretization and boundary elimination, the free-node equations have the form

```math
\boxed{
\mathbf C_{ff}\dot{\mathbf V}_f
+
\mathbf G_{ff}\mathbf V_f
+
\mathbf G_{fb}\mathbf V_b
=
\mathbf I_f(\mathbf V).
}
```

This is now a finite-dimensional system of nonlinear ordinary differential equations, or more precisely a differential-algebraic-looking network system whose fixed-voltage variables have already been eliminated.

The difficult PDE has become a sparse nonlinear time-integration problem.

---

# 34. Backward Euler time integration

For one time step from $t_n$ to $t_{n+1}=t_n+\Delta t$, backward Euler approximates

```math
\dot{\mathbf V}^{n+1}
\approx
\frac{\mathbf V^{n+1}-\mathbf V^n}{\Delta t}.
```

Substituting into the nodal equation gives

```math
\frac{\mathbf C}{\Delta t}
(\mathbf V^{n+1}-\mathbf V^n)
+
\mathbf G\mathbf V^{n+1}
-
\mathbf I(\mathbf V^{n+1})
=0.
```

Backward Euler is first-order accurate in time but strongly stable for stiff dissipative RC systems. That robustness is valuable because distributed RC networks contain many relaxation timescales.

---

# 35. The nonlinear residual solved at each time step

For the free nodes, define

```math
\mathbf F(\mathbf V_f)
=
\left(
\frac{\mathbf C_{ff}}{\Delta t}
+
\mathbf G_{ff}
\right)
\mathbf V_f
-
\frac{\mathbf C_{ff}}{\Delta t}
\mathbf V_f^n
+
\mathbf G_{fb}\mathbf V_b
-
\mathbf I_f(\mathbf V).
```

The new-time solution satisfies

```math
\boxed{\mathbf F(\mathbf V_f^{n+1})=0.}
```

When the selected q_dep(E_eff) closure is field dependent, the loading current depends on the voltages and this is a nonlinear algebraic system. With the constant-charge closure, the loading source is field independent and this particular nonlinearity disappears.

---

# 36. Newton's method

Newton's method linearizes the residual around the current iterate $\mathbf V^{(k)}$:

```math
\mathbf J_F
\,\Delta\mathbf V
=
-\mathbf F.
```

Then

```math
\mathbf V^{(k+1)}
=
\mathbf V^{(k)}+\Delta\mathbf V.
```

The Jacobian is

```math
\mathbf J_F
=
\frac{\mathbf C_{ff}}{\Delta t}
+
\mathbf G_{ff}
-
\frac{\partial\mathbf I_f}{\partial\mathbf V_f}.
```

The code computes the source derivative analytically from the derivative of the selected q_dep(E_eff) closure. For the constant-charge model this derivative is zero; for the historical sigmoid or a tabulated model it is provided by the charge-closure layer.

This is better than a finite-difference numerical Jacobian because it is faster, sparser, and less sensitive to perturbation-size choices.

---

# 37. A sign detail in the implementation

In `model2d_nodal.py`, `_source_jac(V)` is assembled with a positive Laplacian-like pattern. It corresponds to

```math
-\frac{\partial\mathbf I}{\partial\mathbf V}
```

under the source sign convention used by `source_vector`.

Therefore the code forms

```python
J = base + self._source_jac(V)
```

with

```python
base = self.Cff / dt + self.Gff
```

which is consistent with

```math
\mathbf J_F
=
\frac{\mathbf C}{\Delta t}
+
\mathbf G
-
\frac{\partial\mathbf I}{\partial\mathbf V}.
```

This is a good example of why one must understand sign conventions before judging numerical code from one line in isolation.

---

# 38. Backtracking line search

A full Newton step can overshoot when the nonlinear source changes sharply.

The implementation therefore tries

```math
\mathbf V_{\rm trial}
=
\mathbf V
+
\lambda\Delta\mathbf V,
```

starting with

```math
\lambda=1.
```

If the residual does not decrease sufficiently, $\lambda$ is repeatedly halved.

This is a simple backtracking line search. It does not change the physical model. It only improves the robustness of the nonlinear solve.

---

# 39. Sparse linear algebra

Each node couples only to a small number of neighboring nodes. Therefore the matrices are sparse.

The implementation assembles matrices in SciPy's LIL format, which is convenient for incremental insertion, then converts them to CSC format for sparse algebra:

```python
return csc_matrix(C), csc_matrix(G)
```

The Newton correction is obtained with

```python
delta = spsolve(J, -F)
```

A dense matrix representation would waste both memory and CPU time because almost every entry is zero.

Sparse structure is one of the main reasons a full two-dimensional model with thousands of unknowns remains computationally practical.

---

# 40. Adaptive time stepping

The physical equation is the same throughout the run, but the useful numerical time step changes dramatically.

At early times, the field may evolve rapidly. Near equilibrium, it evolves slowly.

The adaptive runner monitors

```math
\eta
=
\max
\frac{|E_{\rm eff}^{n+1}-E_{\rm eff}^{n}|}{E_0}.
```

If $\eta$ is too large, the attempted step is rejected and $\Delta t$ is reduced. If $\eta$ is very small, future steps may grow.

Thus the algorithm spends temporal resolution where it is needed without changing the governing physics.

---

# 41. Reconstructing the local electric field

Once the potential has been solved, the code computes element-centered field components from finite differences.

For example, the horizontal field in an element is formed by averaging the potential difference across its lower and upper edges:

```math
E_x
\approx
-\frac{1}{2}
\left[
\frac{V_{j,i+1}-V_{j,i}}{\Delta x_i}
+
\frac{V_{j+1,i+1}-V_{j+1,i}}{\Delta x_i}
\right].
```

Similarly,

```math
E_z
\approx
-\frac{1}{2}
\left[
\frac{V_{j+1,i}-V_{j,i}}{\Delta z_j}
+
\frac{V_{j+1,i+1}-V_{j,i+1}}{\Delta z_j}
\right].
```

Then

```math
|\mathbf E|=\sqrt{E_x^2+E_z^2}.
```

This postprocessed local field is distinct from the whole-gap effective field used by the deposited-charge closure and interface loading source.

---

# 42. Conservation diagnostics

A physically credible numerical model should not be judged only by visually attractive field maps.

The workflow computes diagnostics such as the free-node DC residual at equilibrium,

```math
\mathbf r
=
\mathbf G_{ff}\mathbf V_f
+
\mathbf G_{fb}\mathbf V_b
-
\mathbf I_f,
```

as well as

- external electrode current balance;
- current consistency across gaps;
- late-time field change;
- mesh convergence;
- time-step convergence.

These checks test whether the numerical solution satisfies the mathematical conservation laws it is supposed to represent.

---

# 43. Why raw peak field can fail to converge

The ideal fishing line is a circle tangent to the glass. That creates a mathematically sharp dielectric/contact geometry.

Near sharp corners, cusps, or idealized contacts, electrostatic fields may exhibit singular or near-singular behavior. As the mesh is refined, the numerical sampling point can approach the singular location more closely, causing the reported maximum field to increase rather than converge.

This does not necessarily indicate solver failure.

A more meaningful quantity may be

- a percentile such as P99;
- a field sampled a fixed physical distance from the contact;
- an average over a finite sensor volume;
- a solution with a physically motivated rounding/contact patch.

The validated runs show precisely this behavior: global effective-field statistics converge well while the raw tangent-contact maximum remains mesh sensitive.

---

# 44. Enter finite elements

The finite element method starts from the same continuum PDE but uses a different mathematical route.

Consider the passive EQS equation

```math
\nabla\cdot
\left(
\sigma\nabla V
+
\epsilon\nabla\dot V
\right)=0.
```

The **strong form** asks this differential equation to hold pointwise wherever the solution is sufficiently differentiable.

FEM instead works with a **weak form**.

---

# 45. Deriving the weak form

Multiply the strong equation by a test function $w$ and integrate over the domain $\Omega$:

```math
\int_\Omega
w\,
\nabla\cdot
\left(
\sigma\nabla V
+
\epsilon\nabla\dot V
\right)
\,d\Omega
=0.
```

Apply integration by parts / the divergence theorem:

```math
-\int_\Omega
\nabla w\cdot
\left(
\sigma\nabla V
+
\epsilon\nabla\dot V
\right)
\,d\Omega
+
\int_{\partial\Omega}
w\,
\mathbf n\cdot
\left(
\sigma\nabla V
+
\epsilon\nabla\dot V
\right)
\,d\Gamma
=0.
```

Rearranging the sign convention,

```math
\int_\Omega
\sigma\,\nabla w\cdot\nabla V\,d\Omega
+
\int_\Omega
\epsilon\,\nabla w\cdot\nabla\dot V\,d\Omega
=
\text{boundary/source terms}.
```

This is the central weak statement.

Notice that only first derivatives of $V$ are needed. That reduced differentiability requirement is one reason FEM handles piecewise materials and irregular geometries so effectively.

---

# 46. Finite-element shape functions

Partition the domain into elements, for example triangles.

Inside the mesh, approximate the potential by

```math
V_h(x,z,t)
=
\sum_{a=1}^{N}
N_a(x,z)V_a(t),
```

where

- $N_a$ are shape functions;
- $V_a$ are nodal degrees of freedom.

For standard Galerkin FEM, choose test functions from the same space:

```math
w=N_b.
```

Substitution into the weak form gives

```math
\sum_a
\left[
\int_\Omega
\epsilon\,
\nabla N_b\cdot\nabla N_a\,d\Omega
\right]
\dot V_a
+
\sum_a
\left[
\int_\Omega
\sigma\,
\nabla N_b\cdot\nabla N_a\,d\Omega
\right]
V_a
=
I_b.
```

Define

```math
C_{ba}
=
\int_\Omega
\epsilon\,
\nabla N_b\cdot\nabla N_a\,d\Omega,
```

```math
G_{ba}
=
\int_\Omega
\sigma\,
\nabla N_b\cdot\nabla N_a\,d\Omega.
```

Then once again

```math
\boxed{
\mathbf C\dot{\mathbf V}
+
\mathbf G\mathbf V
=
\mathbf I.
}
```

The same matrix structure has emerged from a different spatial discretization.

---

# 47. Why this is such an important result

Our nodal FVM/network model produces $\mathbf C$ and $\mathbf G$ from local face conductances and capacitances.

FEM produces analogous matrices from integrals of shape-function gradients.

The matrices are not numerically identical on a finite mesh, but they approximate the same continuum operators.

Therefore the relationship is

```text
same Maxwell/EQS physics
        |
        +---- finite volume/network ---> C, G matrices
        |
        +---- finite elements ---------> C, G matrices
```

This is why an FEM package such as COMSOL can serve as an independent numerical cross-check of the Python model.

---

# 48. Linear triangular finite elements

For a first-order triangular element with vertices $1,2,3$, the potential is approximated as

```math
V_h=N_1V_1+N_2V_2+N_3V_3,
```

where each $N_a$ is linear in $x$ and $z$.

Therefore $\nabla N_a$ is constant inside that triangle, and so the local conductance matrix for homogeneous $\sigma$ is

```math
G_{ab}^{(e)}
=
\sigma_e
\int_{\Omega_e}
\nabla N_a\cdot\nabla N_b\,d\Omega.
```

Since the gradients are constant,

```math
G_{ab}^{(e)}
=
\sigma_e
A_e
\nabla N_a\cdot\nabla N_b.
```

The element matrix is then assembled into the global sparse matrix by adding contributions to the global degrees of freedom shared by neighboring elements.

This element-assembly idea is the FEM analogue of adding every local RC link into the global matrices in the present solver.

---

# 49. Geometry is where FEM becomes especially attractive

A circular fishing line on a Cartesian material grid is represented approximately by rectangular cells.

An unstructured FEM mesh can place element edges directly on the circular boundary and refine strongly near the contact region while keeping much larger elements far away.

That gives FEM two major geometric advantages:

- curved boundaries can be represented much more faithfully;
- local refinement need not remain aligned with global Cartesian rows and columns.

However, FEM does not eliminate a genuine physical singularity. If the ideal tangent-contact geometry has a singular field, an FEM solution may also show an increasing raw maximum under mesh refinement.

A better mesh resolves the mathematics more accurately; it does not regularize an unphysical idealization by itself.

---

# 50. Finite volume versus finite element: conceptual comparison

| Feature | Present Python solver | Typical COMSOL AC/DC solve |
|---|---|---|
| Governing physics | electroquasistatic current conservation | electroquasistatic current conservation |
| Primary unknown | scalar $V$ | scalar $V$ in the usual V formulation |
| Geometry | nonuniform Cartesian $x$-$z$ mesh | geometry-conforming elements |
| Spatial method | nodal FVM / network | FEM for most AC/DC interfaces |
| Core principle | flux conservation over control volumes | weak/variational form |
| Local building block | face/link coefficient $\sigma A/\ell$, $\epsilon A/\ell$ | element integrals of $\nabla N_a\cdot\nabla N_b$ |
| Matrix structure | sparse $\mathbf C$, $\mathbf G$ | sparse FEM matrices |
| Time dependence | backward Euler | implicit time-dependent solver machinery |
| Nonlinearity | Newton + backtracking | nonlinear Newton-type solver framework |
| Irregular curved geometry | approximate on Cartesian cells | natural with conforming mesh |
| Local conservation transparency | very explicit | weaker/directly variational unless special formulations |

Neither method is intrinsically "more physical." Accuracy depends on the continuum model, discretization quality, convergence, and implementation.

---

# 51. How COMSOL would approach this class of problem

COMSOL's AC/DC Module documentation states that the majority of its AC/DC interfaces formulate Maxwell-based differential equations and solve them with the finite element method. The **Electric Currents** interface solves a current-conservation problem for the scalar electric potential and, in time-dependent studies, includes both conduction and capacitive/displacement-current effects.

That makes it the closest standard COMSOL starting point to the passive part of the present temporal model.

A faithful reproduction would nevertheless require care because the MRPC model contains custom physics:

- nearly/ideally insulating gas and spacer domains;
- finite-conductivity glass;
- a field-dependent avalanche law;
- equal-and-opposite interface current deposition;
- source suppression in spacer-blocked columns;
- a specific capacitive initial condition.

The correct COMSOL setup is therefore not merely "draw the detector and click solve." The custom source law and initialization must match the Python model if the comparison is intended as a numerical validation.

---

# 52. A plausible COMSOL model construction

A careful COMSOL cross-check would proceed approximately as follows.

## Geometry

Create a 2D planar cross section containing

- four glass plates;
- three gas gaps;
- either disk spacer sections or circular fishing-line sections.

Use the same dimensions as the Python model.

## Materials

Assign the same $\epsilon_r$ values and

```math
\sigma_{\rm glass}=\frac{1}{\rho_{\rm glass}}.
```

For the gas and spacer, reproduce the intended dielectric behavior and zero bulk conduction of the Python model.

## Boundary potentials

Set

```math
V_{\rm bottom}=0,
```

```math
V_{\rm top}=9\ \mathrm{kV}.
```

## Lateral boundaries

Use electric insulation / zero normal current.

## Avalanche source

Implement the same nonlinear current density on the corresponding gas-facing interfaces. The source on one interface must be the negative of the source on the opposite interface.

Because the current depends on the voltage difference across an entire gap at the same lateral coordinate, a COMSOL implementation may require boundary mappings, coupling operators, auxiliary variables, or explicit weak/boundary contributions.

## Time dependence

Use a time-dependent study and ensure the initial field is equivalent to the capacitive initial state used by the Python solver.

## Mesh

Use strong refinement around the spacer, particularly near the fishing-line/glass tangency, and perform systematic mesh convergence.

---

# 53. COMSOL's weak formulation and the present equations

COMSOL documents that its equation-based models are converted to weak form and that the weak form is especially suitable for FEM. For electric currents, the weak formulation is based on current conservation and the scalar electric potential.

Thus the mathematical bridge is direct:

```math
\text{current conservation}
\rightarrow
\text{weak form}
\rightarrow
\text{finite-element matrices}
\rightarrow
\text{sparse nonlinear time solve}.
```

The present Python path is instead

```math
\text{current conservation}
\rightarrow
\text{control-volume flux balance}
\rightarrow
\text{RC-link matrices}
\rightarrow
\text{sparse nonlinear time solve}.
```

The difference is mostly in the spatial-discretization stage.

---

# 54. Why COMSOL would be an excellent independent validation

Suppose both models use

- identical geometry;
- identical material properties;
- identical boundary conditions;
- identical deposited-charge closure q_dep(E_eff) and incident flux;
- identical source suppression;
- equivalent initial conditions.

Then the dominant methodological difference would be

```text
Python: node-centered orthogonal FVM/network
COMSOL: geometry-conforming FEM
```

If both methods converge to the same global/effective fields and current balances under mesh refinement, that would be strong evidence that the physical model has been implemented correctly.

Disagreement could then be investigated systematically:

1. continuum-model mismatch;
2. boundary-condition mismatch;
3. avalanche-source mismatch;
4. initial-condition mismatch;
5. discretization error;
6. convergence tolerance;
7. geometry representation.

That is much more informative than simply comparing two plots.

---

# 55. What FEM would likely improve first

For the present detector geometry, FEM would be expected to help most with

- the circular fishing-line boundary;
- local refinement near contact;
- curved equipotentials around the line;
- geometric accuracy without globally tiny Cartesian cells.

By contrast, the present FVM/network implementation has major advantages in

- conceptual transparency;
- direct relation to RC circuitry;
- explicit local current conservation;
- easy inspection of matrix entries;
- reproducible custom nonlinear source coupling;
- relatively small code base.

The two methods are therefore complementary, not adversarial.

---

# 56. Coding the algorithm: architecture before syntax

A robust numerical code should mirror the mathematical decomposition.

The current implementation can be understood as six layers:

```text
1. configuration and geometry
2. mesh generation
3. material assignment
4. passive matrix assembly
5. nonlinear source + implicit time integration
6. diagnostics and output
```

The most important files map almost exactly onto these layers.

---

# 57. Code map: `mesh2d.py`

`src/mrpc_sim/mesh2d.py` is responsible for the spatial coordinates.

The main functions are

```python
build_temporal_2d_x_mesh(...)
build_temporal_2d_z_mesh(...)
```

The $x$ mesh identifies geometric features such as disk edges or fishing-line center/radius locations, then creates fine, medium, and coarse intervals according to distance from those features.

The $z$ mesh subdivides each glass and gas layer separately so the exact interfaces remain in the node list.

A key design principle is stated directly in the source: the same two-dimensional equation is solved over the entire domain; cost savings come from coarsening regions far from spacer features.

---

# 58. Code map: model initialization

The class

```python
RPC2DNodalTemporal
```

stores

- node coordinates;
- mesh spacings;
- material constants;
- geometry;
- spacer centers;
- element classifications;
- sparse matrices;
- boundary partitions.

Its initialization sequence is

```python
self._build_elements()
self._identify_interface_rows()
self._build_dual_widths()
self.C, self.G = self._build_matrices()
self._setup_fixed()
```

That order is mathematically meaningful:

1. know what material each element contains;
2. know where the physical interfaces are;
3. know the dual geometric measures;
4. assemble the discrete operators;
5. impose the fixed-potential partition.

---

# 59. Code map: material classification

`_build_elements()` creates arrays such as

```python
region_elem
gap_index_elem
epsr_elem
sigma_elem
```

at primal-element locations.

For glass,

```python
sigma_glass = 1.0 / self.rho
```

is assigned.

Gas begins with the configured gas permittivity and bulk conductivity. Elements
inside the spacer geometry are reclassified as spacer and assigned both spacer
permittivity and spacer bulk conductivity.

This is where the geometric/material model enters the PDE coefficients.

---

# 60. Code map: interface identification

`_identify_interface_rows()` reconstructs the exact $z$ positions of the lower and upper surface of each gas gap.

It then verifies that the $z$ mesh actually contains those positions:

```python
if abs(self.z[lo] - cursor) > 1e-10:
    raise ValueError("z mesh missing lower gap interface")
```

This is a valuable numerical guard. If the mesh failed to conform to the material interface, the source-deposition logic would silently become physically inconsistent.

The function also builds the `blocked_columns` mask used by the avalanche model.

---

# 61. Code map: matrix assembly

`_build_matrices()` loops over every horizontal and vertical neighboring node pair.

For each pair it computes an integrated local capacitance coefficient and conductance coefficient, then calls

```python
_add(matrix, a, b, value)
```

which performs

```python
matrix[a, a] += value
matrix[b, b] += value
matrix[a, b] -= value
matrix[b, a] -= value
```

This four-entry pattern is the algebraic fingerprint of a conservative two-node link.

If you understand this routine, you understand the passive core of the spatial discretization.

---

# 62. Code map: boundary elimination

`_setup_fixed()` marks all bottom and top row nodes as fixed.

It constructs

```python
fixed_idx
free_idx
fixed_V
```

and then extracts

```python
Cff, Cfb, Gff, Gfb
```

from the full sparse matrices.

This is standard block-matrix elimination for Dirichlet boundary conditions.

No penalty method is used; the fixed values are imposed exactly through the partition.

---

# 63. Code map: the nonlinear source

`source_vector(V)` performs the following steps:

```text
V
 -> gap effective fields E_eff
 -> deposited charge q_dep(E_eff)
 -> j = flux * q_dep
 -> zero blocked columns
 -> convert current density to nodal current
 -> +I on lower interface
 -> -I on upper interface
```

In mathematical form,

```math
\mathbf V
\mapsto
\mathbf E_{\rm eff}
\mapsto
\mathbf j
\mapsto
\mathbf I(\mathbf V).
```

This function is the main coupling between detector-rate phenomenology and the passive electroquasistatic field solver. The phenomenological part is q_dep(E_eff); multiplication by the prescribed flux is not an additional response model.

---

# 64. Code map: the source Jacobian

`_source_jac(V)` differentiates the deposited-charge closure, and therefore `j = flux*q_dep`, with respect to the effective gap field and then with respect to the two interface voltages.

For one $x$ position in one gap,

```math
E_{\rm eff}
=
\frac{V_h-V_l}{d}.
```

Therefore

```math
\frac{\partial E_{\rm eff}}{\partial V_h}
=\frac{1}{d},
```

```math
\frac{\partial E_{\rm eff}}{\partial V_l}
=-\frac{1}{d}.
```

The local derivative naturally produces another two-node Laplacian pattern.

This analytic Jacobian is what makes Newton convergence efficient.

---

# 65. Code map: one implicit time step

`implicit_step(Vold, dt)` implements the nonlinear backward-Euler solve.

The linear passive part is precombined as

```python
base = self.Cff / dt + self.Gff
```

and the previous-time/boundary contribution as

```python
rhs_const = (
    self.Cff @ vf_old
) / dt - self.Gfb @ self.fixed_V
```

At each Newton iteration,

```python
F = base @ vf - rhs_const - I[self.free_idx]
```

is evaluated.

Then the Jacobian is assembled, the sparse Newton system is solved, and backtracking selects an acceptable update.

This routine is the numerical heart of the temporal solver.

---

# 66. Code map: adaptive runner

`runner2d_nodal_adaptive.py` wraps the one-step solver in a simulation loop.

Its logic is roughly

```python
V = initial_state()
t = 0

while t < end_time:
    try step with dt
    if Newton fails:
        reduce dt and retry

    compute effective-field change

    if change too large:
        reduce dt and retry
    else:
        accept step

    if change very small:
        grow future dt
```

Snapshots and diagnostic history are saved along the way.

Again, adaptive time stepping changes numerical resolution, not the physical equations.

---

# 67. A compact implementation from scratch

A stripped-down educational implementation would have the following structure.

```python
# 1. build x,z nodes
x = build_x_mesh(...)
z = build_z_mesh(...)

# 2. classify elements
material = classify_elements(x, z, geometry)

# 3. assign epsilon and sigma
eps, sigma = material_properties(material)

# 4. assemble sparse matrices
C, G = assemble_links(x, z, eps, sigma)

# 5. impose Dirichlet boundaries
free, fixed, Vfixed = partition_boundaries(...)

# 6. initial capacitive state
Vfree = solve(Cff, -Cfb @ Vfixed)
V = combine(Vfree, Vfixed)

# 7. time loop
while t < t_end:
    Vnew = nonlinear_backward_euler(V, dt)
    dt = adapt_dt(V, Vnew, dt)
    V = Vnew
    t += dt

# 8. postprocess
Ex, Ez = gradient(V)
```

The production code contains more bookkeeping and validation, but the mathematical skeleton is this compact.

---

# 68. Educational pseudocode for finite-volume assembly

For each horizontal node link:

```python
for j in node_rows:
    for i in range(nx - 1):
        face_eps_integral = 0
        face_sigma_integral = 0

        for adjacent_half_element in dual_face_parts:
            face_eps_integral += eps * half_height
            face_sigma_integral += sigma * half_height

        c = face_eps_integral * depth / dx[i]
        g = face_sigma_integral * depth / dx[i]

        add_link(C, node(j,i), node(j,i+1), c)
        add_link(G, node(j,i), node(j,i+1), g)
```

and similarly for vertical links.

The algorithm is simply a systematic implementation of integrated flux coefficients.

---

# 69. Educational pseudocode for Newton's method

```python
V = V_old.copy()

for k in range(max_newton):
    I = source_vector(V)

    F = (
        C @ (V - V_old) / dt
        + G @ V
        - I
    )

    J = (
        C / dt
        + G
        - source_derivative(V)
    )

    delta = sparse_solve(J, -F)

    lam = 1.0
    while residual(V + lam*delta) > residual(V):
        lam *= 0.5

    V += lam * delta

    if max_abs(lam*delta) < tolerance:
        return V
```

This pseudocode is worth understanding line by line. It connects calculus, sparse linear algebra, nonlinear equations, and time integration in one place.

---

# 70. Numerical error has several independent sources

A simulation result can be wrong even when the code runs without exceptions.

Important error categories are:

## Spatial discretization error

The mesh may be too coarse to resolve the field.

## Temporal discretization error

The time step may be too large.

## Nonlinear-solver error

Newton iterations may be stopped too early.

## Linear-solver error

An iterative sparse solver, if used, may be insufficiently converged.

## Geometry error

The discretized spacer shape may differ significantly from the intended physical geometry.

## Model-form error

The governing physical assumptions themselves may be incomplete: for example, the phenomenological avalanche law or ideal tangent contact.

These error sources must not be conflated.

---

# 71. Spatial convergence

A spatial-convergence study should compare physically meaningful observables as the mesh is refined.

For the validated high-resistivity, high-rate aligned fishing-line case, the recorded results were approximately:

| mesh | unknowns | mean effective field [kV/cm] | median [kV/cm] | gas P99 [kV/cm] | raw max [kV/cm] |
|---|---:|---:|---:|---:|---:|
| coarse | 1,260 | 96.6781 | 96.2182 | 130.1 | 130.3 |
| default | 3,927 | 96.6293 | 96.2182 | 169.4 | 179.4 |
| fine | 15,049 | 96.6258 | 96.2182 | 172.7 | 227.1 |

The global mean and median are converged extremely well. The local high-field tail is much more sensitive, and the raw maximum is not converged because of the tangent-contact idealization.

This is exactly the sort of distinction a good numerical physicist must make.

---

# 72. Time-step convergence

A separate convergence test tightened the allowed per-step field-change threshold from 2% to 1% to 0.5%.

The final mean, median, and P99 fields remained unchanged at the displayed precision while the number of accepted steps increased substantially.

This indicates that the final equilibrium quantities are not artifacts of the chosen adaptive time-step criterion.

Spatial and temporal convergence test different numerical approximations and should therefore be performed separately.

---

# 73. Conservation validation

The full validation matrix also checks

- nodal DC residual;
- external-electrode current balance;
- gap-current spread;
- final accepted-step field change.

The reported worst values are small compared with the physical current scales used in the study.

Conservation tests are particularly powerful for FVM/network formulations because conservation is one of the method's defining mathematical properties.

---

# 74. The role of the old 1D model

The older distributed-RC model remains scientifically useful as

- a fast regression model;
- a mechanism-level reference;
- a parameter-scan tool;
- an independent reduced-order comparison.

But it is not the canonical global detector model anymore.

The current primary model resolves one continuous nodal $V(x,z,t)$ field throughout the complete stack.

This distinction matters when interpreting statements about lateral redistribution and spacer geometry.

---

# 75. Why the 2D model can differ from the 1D reference

The 1D reduced model represents lateral variation plus a discrete stack of electrical faces. The full 2D model permits continuous potential variation and current redistribution through the actual glass volume in both $x$ and $z$.

Therefore agreement is expected in regimes where the reduced assumptions are accurate, but exact equality is not required.

In particular, staggered high-rate configurations can show larger differences because two-dimensional lateral/vertical redistribution is part of the physics represented by the full model.

A reduced model is most useful when its domain of validity is understood, not when it is forced to reproduce a higher-dimensional model by tuning.

---

# 76. What would change in a full microscopic detector simulation?

A microscopic avalanche simulation would require additional equations or stochastic processes for quantities such as

- electron drift velocity;
- diffusion;
- Townsend ionization;
- attachment;
- ion motion;
- space charge;
- induced signals on readout electrodes;
- gas-mixture-dependent transport coefficients.

The current model replaces this microscopic complexity with the macroscopic deposited-charge closure q_dep(E_eff), followed by the identity j = flux*q_dep.

Therefore the present simulation should be described as a **macroscopic electroquasistatic rate/field model**, not a microscopic detector simulation.

---

# 77. What would change in a full-wave Maxwell simulation?

A full electromagnetic simulation would generally need vector fields or vector/scalar potentials and would retain Faraday induction and wave propagation.

The numerical problem would involve electromagnetic modes, propagation, reflections, radiation, and potentially skin effects.

Those phenomena operate on timescales far removed from the resistive charging evolution studied here and would add enormous complexity without addressing the principal scientific question.

The EQS approximation is therefore a modeling decision based on scale separation.

---

# 78. What would change in 3D?

A 3D model would solve

```math
V(x,y,z,t)
```

rather than $V(x,z,t)$.

It could represent

- finite spacer length;
- edge effects in the omitted direction;
- nonuniform irradiation along the detector depth;
- realistic discrete support topology;
- truly three-dimensional contact geometry.

The computational cost would grow dramatically, especially near small spacer-contact features.

The present 2D model therefore represents a translationally invariant cross-sectional approximation with unit depth.

---

# 79. A mathematical view: operator form

The continuum equation may be written abstractly as

```math
\mathcal C\dot V+\mathcal G V=S(V),
```

where

```math
\mathcal C V
=-\nabla\cdot(\epsilon\nabla V),
```

and

```math
\mathcal G V
=-\nabla\cdot(\sigma\nabla V),
```

up to boundary/source sign conventions.

Discretization replaces these infinite-dimensional differential operators by sparse matrices:

```math
\mathcal C\rightarrow\mathbf C,
```

```math
\mathcal G\rightarrow\mathbf G.
```

This operator viewpoint is useful because FDM, FVM, and FEM can all be understood as different approximations to the same operators.

---

# 80. A variational/energy viewpoint

For a passive electrostatic system, the field energy is

```math
U_E
=
\frac12
\int_\Omega
\epsilon|\nabla V|^2\,d\Omega.
```

For conduction, the instantaneous Joule dissipation is

```math
P_J
=
\int_\Omega
\sigma|\nabla V|^2\,d\Omega.
```

In the discrete system these become quadratic forms analogous to

```math
U_E
\sim
\frac12\mathbf V^T\mathbf C\mathbf V,
```

```math
P_J
\sim
\mathbf V^T\mathbf G\mathbf V.
```

This gives another interpretation of the two matrices:

- $\mathbf C$ encodes electric-field storage;
- $\mathbf G$ encodes passive dissipation.

The nonlinear avalanche source injects/extracts current according to the detector-rate model and therefore modifies the relaxation dynamics.

---

# 81. Function spaces and why the weak form tolerates material jumps

In a classical strong solution, second spatial derivatives may need to exist pointwise. Piecewise material coefficients make such smoothness awkward at interfaces.

The weak formulation requires less regularity. Roughly, the scalar potential belongs to the Sobolev space

```math
H^1(\Omega),
```

meaning that the function and its first weak derivatives are square-integrable.

A continuous potential can therefore have a gradient that changes abruptly across a dielectric interface. That is physically expected because the electric field changes when $\epsilon$ changes.

This mathematical flexibility is one reason FEM is so natural for heterogeneous field problems.

---

# 82. Why finite volume also handles discontinuous materials naturally

FVM does not require differentiating a discontinuous coefficient field pointwise across an interface. Instead, it balances integrated fluxes through faces.

The material coefficients enter local face fluxes.

On an interface-conforming orthogonal mesh, this produces a direct discrete analogue of flux continuity.

Thus FEM and FVM arrive at robust heterogeneous-material treatments through different mathematical languages:

- FEM: weak derivatives and variational integrals;
- FVM: integrated conservation and face fluxes.

---

# 83. When harmonic averaging matters

For a face separating two cells in series along the flux direction, the physically correct effective coefficient is often related to a harmonic average. This is because resistances add in series.

For example, two half-thickness dielectric/conductive layers along a normal direction produce an effective coefficient governed by

```math
\frac{\ell}{k_{\rm eff}}
=
\frac{\ell_1}{k_1}
+
\frac{\ell_2}{k_2},
```

which is a weighted harmonic construction.

However, the canonical temporal code is arranged so the principal horizontal layer interfaces coincide with node rows, and its link coefficients are formed by integrating contributions over the dual face geometry. One should therefore describe the actual code as it is written rather than generically claiming that every link uses harmonic averaging.

The separate local static refinement code does use harmonic-link treatment in its own discretization; that is a distinct solver.

---

# 84. Numerical conditioning and scale disparity

The model combines

- very small capacitances;
- very large glass resistivities;
- millimeter-to-micrometer spatial scales;
- currents that may span many orders of magnitude.

This creates linear systems with disparate numerical scales.

Good practice includes

- consistent SI units internally;
- sparse matrix formats;
- careful residual normalization;
- convergence tests;
- avoiding unnecessary subtraction of nearly equal large quantities;
- possibly scaling variables if conditioning becomes problematic.

The present validation indicates adequate numerical behavior for the explored parameter range, but conditioning should always be reconsidered when the model is extended.

---

# 85. Units: a practical source of bugs

The code uses SI units internally but accepts several detector parameters in conventional units.

Important conversions include

```math
1\ \mathrm{mm}=10^{-3}\ \mathrm m,
```

```math
1\ \Omega\,\mathrm{cm}=10^{-2}\ \Omega\,\mathrm m,
```

```math
1\ \mathrm{A/cm^2}=10^4\ \mathrm{A/m^2},
```

```math
1\ \mathrm{kV/cm}=10^5\ \mathrm{V/m}.
```

The runner converts the configured glass resistivity from $\Omega\,\mathrm{cm}$ to $\Omega\,\mathrm m$ before constructing the model.

The source vector converts current density from $\mathrm{A/cm^2}$ to $\mathrm{A/m^2}$.

A unit error in either location could change the physical result by factors of $10^2$ to $10^4$ while leaving the code numerically stable. Dimensional checking is therefore part of verification.

---

# 86. A step-by-step derivation from Maxwell to the exact code structure

The entire chain can now be written compactly.

## Step 1: electroquasistatic field

```math
\mathbf E=-\nabla V.
```

## Step 2: passive total current

```math
\mathbf J_{\rm pass}
=
\sigma\mathbf E
+
\epsilon\frac{\partial\mathbf E}{\partial t}.
```

## Step 3: current conservation

```math
\nabla\cdot\mathbf J_{\rm pass}=0
```

away from sources.

## Step 4: substitute the potential

```math
\nabla\cdot
\left(
\sigma\nabla V
+
\epsilon\nabla\dot V
\right)=0.
```

## Step 5: integrate over nodal control volumes

```math
\sum_f
\left[
G_f(V_i-V_j)
+
C_f(\dot V_i-\dot V_j)
\right]
=I_i.
```

## Step 6: assemble all nodes

```math
\mathbf C\dot{\mathbf V}
+
\mathbf G\mathbf V
=
\mathbf I(\mathbf V).
```

## Step 7: backward Euler

```math
\frac{\mathbf C}{\Delta t}
(\mathbf V^{n+1}-\mathbf V^n)
+
\mathbf G\mathbf V^{n+1}
-
\mathbf I(\mathbf V^{n+1})=0.
```

## Step 8: Newton linearization

```math
\left[
\frac{\mathbf C}{\Delta t}
+
\mathbf G
-
\frac{\partial\mathbf I}{\partial\mathbf V}
\right]
\Delta\mathbf V
=
-\mathbf F.
```

## Step 9: sparse solve and backtracking

Solve for $\Delta\mathbf V$, choose an acceptable step length, update the iterate, and repeat.

That is the mathematical algorithm implemented by the canonical solver.

---

# 87. If we rewrote the model with FEM, what code would change?

The major replacement would be the spatial assembly.

Instead of explicitly looping over orthogonal node links and evaluating

```math
\sigma A/\ell
```

and

```math
\epsilon A/\ell,
```

we would

1. generate an unstructured mesh;
2. define finite-element basis functions;
3. integrate element matrices;
4. assemble those element matrices globally.

The nonlinear avalanche source, time integration, Newton method, and convergence logic could remain conceptually very similar.

This separation is useful: **FEM is not an entirely different simulation from beginning to end. It is chiefly a different spatial discretization of the field operators.**

---

# 88. If we moved the model into COMSOL, what physics must remain identical?

For a scientifically meaningful code-to-COMSOL comparison, do not merely reproduce the detector geometry. Reproduce the model assumptions.

The following must match:

- $\epsilon_r$ in each domain;
- glass $\rho$ or $\sigma$;
- zero/assumed gas and spacer bulk conductivity;
- exact applied voltages;
- out-of-plane thickness normalization;
- lateral insulation;
- spacer geometry;
- aligned/staggered positions;
- incident flux $\Phi$;
- deposited-charge closure $q_{\rm dep}(E_{\rm eff})$;
- definition of $E_{\rm eff}$;
- blocked-column source rule;
- equal/opposite interface injection;
- capacitive initial condition;
- simulation end time.

Otherwise a disagreement may simply reflect different physical problems.

---

# 89. A proposed COMSOL verification ladder

A careful verification program should increase complexity gradually.

## Test A — homogeneous dielectric capacitor

Compare the analytic uniform field.

## Test B — layered dielectric stack

Compare series-capacitor voltage division.

## Test C — resistive glass without avalanche source

Compare passive RC relaxation.

## Test D — simple prescribed interface current

Check current balance and steady voltage drop.

## Test E — deposited-charge loading closure in a uniform geometry

Compare a prescribed constant-q case first, then a field-dependent q_dep(E)
case, checking the equilibrium effective field and transient.

## Test F — disk spacer

Compare full 2D maps and global statistics.

## Test G — fishing line

Compare local field structure and mesh dependence near contact.

This staged ladder would isolate disagreements much more effectively than starting with the hardest geometry.

---

# 90. A note on COMSOL interface choice

COMSOL distinguishes several electric-field interfaces. Its documentation describes the **Electric Currents** interface as solving current conservation for the scalar potential in conducting media and supporting time-dependent formulations in which capacitive/displacement effects are included. The **Electrostatics** interface instead centers on Gauss's law and prescribed/transported charge.

For the present mixed conductive-capacitive rate problem, Electric Currents is the natural first built-in interface to investigate, but an exact reproduction of the zero-conductivity dielectric regions and custom nonlinear interface source may require careful settings or weak-form additions.

The correct validation target is the **equations**, not the software menu name.

---

# 91. Why a commercial solver is not automatically more correct

COMSOL provides sophisticated meshing, nonlinear solvers, adaptive methods, and mature FEM infrastructure. Those are real advantages.

But software sophistication does not remove the need to specify the correct physics.

A beautifully converged solution of the wrong source law is still the wrong model.

Conversely, a compact custom code can be scientifically strong when

- the equations are explicit;
- the discretization is conservative;
- the implementation is tested;
- convergence is demonstrated;
- limitations are stated.

The best use of COMSOL here would be as an **independent method and implementation**, not as an authority whose answer must be accepted automatically.

---

# 92. Verification versus validation

The terms are worth separating.

**Verification** asks:

> Are we solving the equations correctly?

Examples:

- convergence with mesh refinement;
- convergence with time-step refinement;
- current conservation;
- comparison with analytic solutions;
- comparison with an independent FEM implementation of the same equations.

**Validation** asks:

> Are these equations an adequate model of the real detector?

Examples:

- comparison with measured rate capability;
- measured local field/efficiency trends;
- realistic avalanche charge model;
- realistic contact geometry;
- experimentally justified material properties.

The current project has made substantial progress in numerical verification. Physical validation is a separate and continuing task.

---

# 93. What is currently the weakest physical link?

The present numerical field solver is more sophisticated than the avalanche closure and the ideal contact model.

The most obvious physical limitations include

- phenomenological rather than transport-derived deposited charge q_dep(E_eff);
- no explicit electron/ion transport;
- no surface conduction model;
- zero gas/spacer bulk conductivity;
- idealized tangent fishing-line contact;
- no mechanical deformation.

This observation guides future work: once the field solver is numerically converged, improving mesh resolution indefinitely may be less scientifically valuable than improving the physical source/contact model.

---

# 94. Reading the current code as mathematics

When reading `model2d_nodal.py`, try to translate every block into an equation.

For example:

```python
self._add(C, a, b, c)
```

means

```math
\Delta\mathbf C
=
c
\begin{pmatrix}
1&-1\\
-1&1
\end{pmatrix}
```

on the degrees of freedom $a,b$.

The line

```python
E = (grid[hi] - grid[lo]) / self.gap
```

means

```math
E_{\rm eff}
=
\frac{V_h-V_l}{d}.
```

The line

```python
base = self.Cff / dt + self.Gff
```

means

```math
\mathbf A
=
\frac{\mathbf C_{ff}}{\Delta t}
+
\mathbf G_{ff}.
```

This translation habit turns source code from a collection of programming details into an executable mathematical document.

---

# 95. Exercises

## Exercise 1 — derive the EQS potential equation

Starting from

```math
\nabla\cdot
\left(
\mathbf J_c+\frac{\partial\mathbf D}{\partial t}
\right)=0,
```

with

```math
\mathbf J_c=\sigma\mathbf E,
\qquad
\mathbf D=\epsilon\mathbf E,
\qquad
\mathbf E=-\nabla V,
```

derive the PDE for $V$.

### Solution

Substitute the constitutive laws:

```math
\nabla\cdot
\left(
\sigma\mathbf E
+
\epsilon\frac{\partial\mathbf E}{\partial t}
\right)=0.
```

Then $\mathbf E=-\nabla V$ gives

```math
\nabla\cdot
\left(
-\sigma\nabla V
-
\epsilon\nabla\dot V
\right)=0.
```

Multiplying by $-1$,

```math
\boxed{
\nabla\cdot
\left(
\sigma\nabla V
+
\epsilon\nabla\dot V
\right)=0.
}
```

---

## Exercise 2 — one finite-volume face

Two nodes are separated by $0.1\ \mathrm{mm}$. Their dual face has area $0.5\ \mathrm{mm}\times1\ \mathrm m$. The material has conductivity $10^{-10}\ \mathrm{S/m}$.

Find the branch conductance.

### Solution

Convert to SI:

```math
\ell=10^{-4}\ \mathrm m,
```

```math
A=5\times10^{-4}\ \mathrm{m^2}.
```

Then

```math
G
=
\sigma\frac{A}{\ell}
=
10^{-10}
\frac{5\times10^{-4}}{10^{-4}}
=
5\times10^{-10}\ \mathrm S.
```

---

## Exercise 3 — local link matrix

Write the conductance-matrix contribution of the branch in Exercise 2 between global nodes 7 and 12.

### Solution

Add

```math
+g
```

to entries $(7,7)$ and $(12,12)$, and

```math
-g
```

to entries $(7,12)$ and $(12,7)$.

---

## Exercise 4 — weak form

Starting from

```math
\nabla\cdot(\sigma\nabla V)=0,
```

derive the homogeneous weak form for a test function $w$ with zero value on the Dirichlet boundary.

### Solution

Multiply by $w$ and integrate:

```math
\int_\Omega
w\nabla\cdot(\sigma\nabla V)\,d\Omega=0.
```

Integrating by parts,

```math
-\int_\Omega
\sigma\nabla w\cdot\nabla V\,d\Omega
+
\int_{\partial\Omega}
w\sigma\nabla V\cdot\mathbf n\,d\Gamma=0.
```

If the natural boundary flux is zero and $w=0$ on the Dirichlet boundary, the boundary term vanishes:

```math
\boxed{
\int_\Omega
\sigma\nabla w\cdot\nabla V\,d\Omega=0.
}
```

---

## Exercise 5 — backward Euler

For the scalar nonlinear equation

```math
C\dot V+GV=I(V),
```

write the backward-Euler residual.

### Solution

```math
F(V^{n+1})
=
\frac{C}{\Delta t}(V^{n+1}-V^n)
+
GV^{n+1}
-
I(V^{n+1}).
```

The new value satisfies $F=0$.

---

## Exercise 6 — Newton Jacobian

Differentiate the residual in Exercise 5.

### Solution

```math
\boxed{
J_F
=
\frac{C}{\Delta t}
+G
-\frac{dI}{dV}.
}
```

---

## Exercise 7 — why the FEM and FVM matrices resemble each other

Explain conceptually why both methods lead to sparse symmetric Laplacian-like matrices for the passive linear problem.

### Solution

Both discretize a divergence of a gradient flux. Local interactions couple nearby degrees of freedom through potential differences/gradient terms. Conservation and the quadratic energy structure produce positive diagonal and negative neighbor coupling patterns. FEM obtains these through shape-function-gradient integrals; FVM obtains them through face fluxes.

---

## Exercise 8 — identify model-form error

Suppose the mesh-converged raw field maximum changes drastically when a finite $10\ \mu\mathrm m$ contact patch is introduced between fishing line and glass. Is the original discrepancy primarily a numerical error or model-form error?

### Solution

If both geometries are numerically converged, the difference reflects the geometric/physical model itself. The ideal tangent contact and finite contact patch are different continuum problems. That is model-form sensitivity, not merely discretization error.

---

# 96. Conceptual questions for self-testing

1. Why can we neglect Faraday induction but retain displacement current?
2. What physical quantity does $\mathbf C\dot{\mathbf V}$ represent?
3. Why is the avalanche source not equivalent to a bulk gas conductivity in the present code?
4. What exactly is two-dimensional about the model?
5. Why are explicit interface rows useful?
6. Why does each passive link add the same sign pattern to $\mathbf C$ and $\mathbf G$?
7. What is the difference between $E_{\rm eff}$ and the local $|\mathbf E|$ map?
8. Why is backward Euler useful for a distributed RC network?
9. Why does Newton's method need the source Jacobian?
10. Why can FEM represent the fishing-line circle more naturally than a Cartesian FVM mesh?
11. Why does that not guarantee convergence of the raw tangent-contact peak?
12. What would have to match for COMSOL to be a valid independent verification?
13. What is the difference between verification and validation?
14. Which part of the current simulation is most directly derived from Maxwell's equations, and which part is phenomenological?
15. Why is the old 1D model still useful even though the 2D model is canonical?

---

# 97. Answers to the conceptual questions

1. EQS assumes magnetic-induction effects are negligible on the slow timescale, but electric charging remains time dependent; displacement current is exactly that capacitive charging term.
2. It is the discrete displacement-current contribution associated with changing electric potential and stored field energy.
3. The code computes a field-dependent whole-gap current and deposits it on interface nodes; it does not assign a local Ohmic $\sigma(E)$ to every gas element.
4. $V$ varies in $x$ and $z$ while the omitted direction is assumed translationally invariant with unit depth.
5. They guarantee exact nodal potential continuity at the intended material boundary and allow current injection on the exact gas-facing rows.
6. Both resistor and capacitor currents depend on a difference between two node quantities, $V_i-V_j$ or $\dot V_i-\dot V_j$.
7. $E_{\rm eff}$ is the voltage difference across a complete gas gap divided by gap thickness; local $|\mathbf E|$ is reconstructed from spatial derivatives inside elements.
8. The system is stiff and dissipative; backward Euler remains robust for large separations of relaxation timescales.
9. The current depends on voltage, so the implicit equation is nonlinear. The Jacobian gives the local linearization required for Newton updates.
10. An unstructured mesh can place element edges on the curved boundary rather than approximating it by rectangular material cells.
11. A genuine geometric singularity is part of the continuum solution and can appear in any accurate numerical method.
12. Geometry, materials, boundary conditions, source law, initial condition, dimensional normalization, and convergence criteria must represent the same mathematical problem.
13. Verification asks whether the equations are solved correctly; validation asks whether those equations represent the real detector adequately.
14. The passive EQS operator and conservation law come directly from Maxwell/constitutive physics; the avalanche-current closure is phenomenological.
15. It is faster, easier to scan, useful for regression, and helps isolate mechanisms even though it omits continuous 2D redistribution.

---

# 98. Glossary

**Backward Euler**  
First-order implicit time-integration scheme evaluating the right-hand side at the new time.

**Dirichlet boundary condition**  
A prescribed value of the field variable, here electric potential.

**Displacement current**  
The Maxwell term $\partial\mathbf D/\partial t$ associated with time-varying electric field.

**Electroquasistatic approximation**  
Approximation in which inductive/wave effects are neglected while time-dependent electric charging and displacement current are retained.

**Finite difference method (FDM)**  
Method that replaces derivatives by algebraic difference formulas at grid points.

**Finite element method (FEM)**  
Method based on a weak/variational form and piecewise basis functions on elements.

**Finite volume method (FVM)**  
Method based on integral conservation over control volumes and numerical fluxes through their faces.

**Galerkin method**  
Finite-element choice in which the test functions are taken from the same function space as the trial/basis functions.

**Jacobian**  
Matrix of first derivatives of a nonlinear residual with respect to unknowns.

**Neumann boundary condition**  
A prescribed normal flux or derivative-type boundary condition.

**Node-centered finite volume**  
FVM in which unknowns are stored at nodes and control volumes are constructed around those nodes.

**Shape function**  
Local basis function used to interpolate a finite-element field inside elements.

**Sparse matrix**  
Matrix containing predominantly zero entries, typical of local PDE discretizations.

**Strong form**  
Pointwise differential form of a PDE.

**Weak form**  
Integral/test-function form of a PDE, usually obtained by multiplying by a test function and integrating by parts.

---

# 99. Repository reading guide

After studying the theory, read the source files in this order.

## 1. `src/mrpc_sim/mesh2d.py`

Understand how the nonuniform mesh is constructed and why interfaces are exact node rows.

## 2. `src/mrpc_sim/model2d_nodal.py`

Read in this order:

```text
_build_elements
_identify_interface_rows
_build_dual_widths
_build_matrices
_setup_fixed
initial_state
gap_effective_fields
source_vector
_source_jac
implicit_step
field_elements
```

Translate each block into equations as you read.

## 3. `src/mrpc_sim/physics.py`

Study the phenomenological avalanche charge/current functions and distinguish them from the Maxwell-derived passive solver.

## 4. `src/mrpc_sim/runner2d_nodal_adaptive.py`

Study adaptive time stepping and simulation orchestration.

## 5. `scripts/run_corners_2d.py`

Study conservation diagnostics, saved outputs, and summary quantities.

## 6. Validation documents

```text
docs/model_reference/2026_10_13_MODEL_TRANSIENT_2D.md
docs/validation/2026_09_30_VALIDATION_TEMPORAL_2D_VALIDATION.md
```

Compare the theoretical numerical requirements with the tests that were actually performed.

---

# 100. Further reading

The following references are useful next steps.

## Electromagnetism

- J. D. Jackson, *Classical Electrodynamics*, for a rigorous field-theory treatment.
- D. J. Griffiths, *Introduction to Electrodynamics*, for a more accessible review of Maxwell equations, boundary conditions, and electrostatics.

## Finite elements

- J. N. Reddy, *An Introduction to the Finite Element Method*.
- O. C. Zienkiewicz, R. L. Taylor, and J. Z. Zhu, *The Finite Element Method*.

## Finite volumes

- R. Eymard, T. Gallouët, and R. Herbin, *Finite Volume Methods*.
- H. K. Versteeg and W. Malalasekera, *An Introduction to Computational Fluid Dynamics: The Finite Volume Method*; although written for CFD, its conservation and flux-discretization ideas are broadly applicable.

## COMSOL documentation

The COMSOL AC/DC Module documentation is useful for comparing the present solver with a production FEM framework. In particular, consult the current documentation sections titled:

- *Introduction to the AC/DC Module*;
- *The Electric Currents Interface*;
- *Theory for the Electric Currents Interface*;
- *Dynamic Electric Currents Equations*;
- *Introduction to the Weak Form*;
- *Modeling with PDEs: Using the Weak Form for Scalar Equations*.

As of COMSOL 6.4, the official documentation states that the majority of AC/DC interfaces are solved by the finite element method, and that the Electric Currents interface uses the scalar electric potential and includes capacitive effects in time-dependent formulations.

---

# 101. Final perspective

The final MRPC simulation can be understood as one continuous chain of ideas rather than a collection of unrelated techniques.

Start with Maxwell:

```math
\nabla\times\mathbf E
=-\frac{\partial\mathbf B}{\partial t},
```

```math
\nabla\times\mathbf H
=
\mathbf J
+
\frac{\partial\mathbf D}{\partial t}.
```

Move to the slow electric regime:

```math
\nabla\times\mathbf E\approx0,
```

so

```math
\mathbf E=-\nabla V.
```

Use conduction and displacement current:

```math
\mathbf J_{\rm tot}
=
\sigma\mathbf E
+
\epsilon\frac{\partial\mathbf E}{\partial t}.
```

Enforce current conservation:

```math
\nabla\cdot\mathbf J_{\rm tot}=0.
```

Obtain the electroquasistatic potential PDE:

```math
\nabla\cdot
\left(
\sigma\nabla V
+
\epsilon\nabla\dot V
\right)=0.
```

Discretize the spatial fluxes:

```math
G_f=\sigma_f\frac{A_f}{\ell_f},
```

```math
C_f=\epsilon_f\frac{A_f}{\ell_f}.
```

Assemble them:

```math
\mathbf C\dot{\mathbf V}
+
\mathbf G\mathbf V
=
\mathbf I(\mathbf V).
```

Advance in time with backward Euler and solve the nonlinear equation with Newton's method.

That is the current Python path.

A COMSOL path begins with the same Maxwell/EQS equation, converts it to a weak form, approximates the potential with finite-element shape functions, and assembles corresponding sparse matrices. It is a different numerical language for essentially the same passive continuum physics.

The intellectually important point is therefore not merely that "the code uses finite volume" or "COMSOL uses finite elements." It is that both are approximations to a clearly stated field-theory problem, and every numerical result should ultimately be interpreted through that chain:

```text
physical assumptions
    -> Maxwell/EQS equations
        -> boundary and source model
            -> spatial discretization
                -> nonlinear time integration
                    -> convergence/verification
                        -> physical interpretation
```

Once that chain is understood, the simulation is no longer a black box. It becomes a sequence of explicit approximations that can be derived, inspected, tested, improved, and independently reproduced.
