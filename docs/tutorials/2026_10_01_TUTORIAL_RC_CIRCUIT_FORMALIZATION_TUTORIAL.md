# RC Circuitry Formalization: From Lumped Elements to Distributed Electroquasistatic Detector Models

*A textbook-level tutorial with explicit connections to the MRPC spacer-field simulation project*

> **Part I of a two-part sequence.** This tutorial develops the RC/network formalism. The natural continuation is
> `docs/tutorials/2026_10_01_TUTORIAL_MAXWELL_2D_ELECTROQUASISTATIC_TUTORIAL.md`, which develops the Maxwell/EQS field theory, finite-volume and finite-element discretizations, COMSOL comparison, and the detailed implementation of the canonical 2D solver.

---

## Preface

This tutorial develops the mathematical formalism behind resistor-capacitor (RC) circuitry from first principles and then extends it to distributed, spatially resolved detector models. The goal is not merely to review elementary RC circuits, but to build a rigorous bridge from familiar circuit diagrams to the matrix equations used in numerical simulation.

The division of labor between the two tutorials is deliberate. This first volume explains **why a spatial detector can be represented as a distributed RC network and how that network is solved in time**. The second volume starts from Maxwell's equations and explains **why the same matrix equation emerges from a two-dimensional electroquasistatic field problem**, how finite volumes and finite elements discretize that problem, how COMSOL would approach it, and how the present Python implementation realizes the mathematics.

The progression is:

1. ideal resistors and capacitors;
2. Kirchhoff's laws and nodal analysis;
3. first-order RC transients and time constants;
4. multi-node RC networks;
5. conductance and capacitance matrices;
6. graph/incidence-matrix formulation;
7. distributed RC networks derived from geometry;
8. implicit time integration;
9. nonlinear current sources and Newton's method;
10. floating nodes and fixed-potential boundaries;
11. a concise preview of the continuum electroquasistatic equation;
12. a first finite-volume interpretation of a spatial RC network;
13. the specific interpretation used in the MRPC simulation project.

The emphasis is on formalization: how a physical statement such as “this glass volume conducts weakly, stores charge capacitively, and is coupled to neighboring cells” becomes a system of equations that a computer can solve.

The field-theory sections near the end are intentionally a **bridge rather than a second full derivation**. When a question starts to become primarily about Maxwell's equations, dielectric-interface conditions, finite-volume versus finite-element discretization, COMSOL, mesh convergence, or the exact 2D Python implementation, continue with Part II rather than trying to extract all of that material from this volume alone.

---

# 1. What an RC model actually represents

An RC model describes a system in which two physical mechanisms coexist:

- **conduction**, represented by resistors or conductances;
- **electrostatic energy storage**, represented by capacitors.

A purely resistive circuit has no memory: once all voltage sources are specified, the current distribution is determined instantaneously by Ohm's law and Kirchhoff's laws.

A circuit containing capacitors has memory because the capacitor current depends on the time derivative of voltage. Its state cannot be described only by the instantaneous sources; it also depends on previously stored charge.

This distinction is the starting point of all transient RC modeling.

For a general network, the mathematical structure is typically

```math
\mathbf C\,\dot{\mathbf V}
+
\mathbf G\,\mathbf V
=
\mathbf I(\mathbf V,t),
```

where

- $\mathbf V$ is the vector of node potentials;
- $\mathbf C$ is the capacitance matrix;
- $\mathbf G$ is the conductance matrix;
- $\mathbf I$ contains externally imposed and possibly nonlinear current injections.

A large part of this tutorial is devoted to understanding why this equation has exactly this form.

---

# 2. The resistor

## 2.1 Ohm's law

For an ideal resistor connecting two nodes with potentials $V_1$ and $V_2$, the voltage difference is

```math
\Delta V = V_1-V_2.
```

If current is defined positive from node 1 to node 2,

```math
I = \frac{V_1-V_2}{R}.
```

Defining the conductance

```math
G \equiv \frac{1}{R},
```

gives

```math
I = G(V_1-V_2).
```

Conductance is usually more convenient than resistance in matrix formulations because conductances add directly into nodal equations.

The SI units are

```math
[R]=\Omega,
\qquad
[G]=\mathrm S=\Omega^{-1}.
```

## 2.2 Resistance from bulk material properties

For a homogeneous slab of material of length $\ell$, cross-sectional area $A$, and resistivity $\rho$,

```math
R = \rho\frac{\ell}{A}.
```

The conductivity is

```math
\sigma = \frac{1}{\rho},
```

so the conductance is

```math
G = \sigma\frac{A}{\ell}.
```

This formula is fundamental for distributed detector models. Every “resistor” in a mesh can be derived from a small piece of material rather than chosen arbitrarily.

---

# 3. The capacitor

## 3.1 Charge-voltage relation

For an ideal capacitor,

```math
Q=C\Delta V.
```

If $C$ is constant in time,

```math
I = \frac{dQ}{dt}
  = C\frac{d\Delta V}{dt}.
```

For a capacitor between nodes 1 and 2,

```math
I_{1\rightarrow 2}
=
C\frac{d}{dt}(V_1-V_2).
```

The SI unit of capacitance is the farad:

```math
[C]=\mathrm F.
```

## 3.2 Parallel-plate capacitance

For two approximately parallel conducting surfaces separated by a dielectric of thickness $\ell$, relative permittivity $\epsilon_r$, and area $A$,

```math
C = \epsilon_0\epsilon_r\frac{A}{\ell}.
```

This is structurally analogous to the conductance formula

```math
G = \sigma\frac{A}{\ell}.
```

That parallel structure is not accidental. It is the reason resistive and capacitive parts of an electroquasistatic discretization can be assembled in nearly identical ways.

---

# 4. Kirchhoff's current law

Kirchhoff's current law (KCL) states that charge cannot disappear from an ideal circuit node.

If currents flowing *out of* node $i$ are taken as positive,

```math
\sum_k I_{i\rightarrow k} = I_i^{\mathrm{ext}},
```

where $I_i^{\mathrm{ext}}$ is the net externally supplied current leaving the node according to the chosen sign convention.

Alternatively, if external current injection into the node is taken as positive,

```math
\sum_k I_{i\rightarrow k}-I_i^{\mathrm{inj}}=0.
```

Both conventions are valid. What matters is that the convention is used consistently.

For numerical implementations, KCL is usually the central equation. Kirchhoff's voltage law is then enforced implicitly because each branch voltage is constructed from node-potential differences.

---

# 5. The simplest RC transient

Consider a voltage source $V_s$, a resistor $R$, and a capacitor $C$ in series. Let $V_C(t)$ be the capacitor voltage.

KCL gives

```math
\frac{V_s-V_C}{R}
=
C\frac{dV_C}{dt}.
```

Rearranging,

```math
RC\frac{dV_C}{dt}+V_C=V_s.
```

Define the time constant

```math
\tau=RC.
```

Then

```math
\tau\frac{dV_C}{dt}+V_C=V_s.
```

For constant $V_s$ and initial voltage $V_C(0)=V_0$,

```math
V_C(t)=V_s+(V_0-V_s)e^{-t/\tau}.
```

The exponential behavior is the prototype for all linear RC relaxation.

At

```math
t=\tau,
```

the deviation from equilibrium has decreased to

```math
e^{-1}\approx 0.368
```

of its original value.

At approximately $5\tau$, less than 1% remains.

---

# 6. Why multi-node RC networks are more interesting

For one capacitor and one resistor there is only one dynamic degree of freedom. In a spatially distributed detector there may be thousands.

Each location can have its own potential, and neighboring locations exchange charge. Consequently there is no single time constant. Instead, the system possesses many relaxation modes.

For a linear network, one can write

```math
\mathbf C\dot{\mathbf V}+\mathbf G\mathbf V=\mathbf I.
```

Ignoring external forcing for the moment,

```math
\mathbf C\dot{\mathbf V}+\mathbf G\mathbf V=0.
```

If $\mathbf C$ is invertible on the dynamic subspace,

```math
\dot{\mathbf V}
=-\mathbf C^{-1}\mathbf G\mathbf V.
```

The decay rates are associated with eigenvalues of

```math
\mathbf C^{-1}\mathbf G.
```

Thus a large RC network contains a spectrum of time constants rather than one universal $RC$.

---

# 7. Nodal analysis for a resistor network

Suppose node $i$ is connected to several neighboring nodes $j$ by conductances $G_{ij}$.

The current from $i$ to $j$ is

```math
I_{ij}=G_{ij}(V_i-V_j).
```

KCL at node $i$ gives

```math
\sum_j G_{ij}(V_i-V_j)=I_i.
```

Expanding,

```math
\left(\sum_j G_{ij}\right)V_i
-
\sum_j G_{ij}V_j
=I_i.
```

This has the matrix form

```math
\mathbf G\mathbf V=\mathbf I.
```

The matrix entries are

```math
G_{ii}=\sum_{j\neq i}G_{ij},
```

and

```math
G_{ij}=-G_{ij}^{\text{branch}}
\qquad(i\neq j).
```

The diagonal is therefore positive and the off-diagonal branch entries are negative.

This is a graph Laplacian structure.

---

# 8. Adding capacitors: the nodal dynamic equation

Now suppose the same pair of nodes is also coupled capacitively.

The capacitor current from node $i$ to node $j$ is

```math
I_{ij}^{(C)}
=
C_{ij}(\dot V_i-\dot V_j).
```

KCL becomes

```math
\sum_j C_{ij}(\dot V_i-\dot V_j)
+
\sum_j G_{ij}(V_i-V_j)
=
I_i.
```

After assembly,

```math
\boxed{
\mathbf C\dot{\mathbf V}
+
\mathbf G\mathbf V
=
\mathbf I
}
```

This is the standard linear nodal RC equation.

The capacitance matrix has the same Laplacian-like structure as the conductance matrix when the capacitors are only between circuit nodes.

---

# 9. How one branch contributes to a matrix

Consider one branch between nodes $i$ and $j$ with conductance $g$.

The branch contributes

```math
g(V_i-V_j)
```

to the current leaving node $i$, and

```math
g(V_j-V_i)
```

to the current leaving node $j$.

Therefore its contribution to the conductance matrix is

```math
\mathbf G^{(ij)}
=
\begin{bmatrix}
\ddots &        &        &        \\
       & +g     & -g     &        \\
       & -g     & +g     &        \\
       &        &        & \ddots
\end{bmatrix}.
```

The exact same pattern is used for a capacitor, replacing $g$ by $c$:

```math
\mathbf C^{(ij)}
=
\begin{bmatrix}
\ddots &        &        &        \\
       & +c     & -c     &        \\
       & -c     & +c     &        \\
       &        &        & \ddots
\end{bmatrix}.
```

This simple assembly rule is one of the most useful facts in numerical circuit modeling.

In code, it often appears as something like

```python
def add_link(M, i, j, value):
    M[i, i] += value
    M[j, j] += value
    M[i, j] -= value
    M[j, i] -= value
```

The routine is physically meaningful: it is KCL encoded as matrix assembly.

---

# 10. The graph-incidence formulation

The same construction can be expressed more compactly using graph theory.

Suppose a network has

- $N$ nodes;
- $M$ branches.

Define an oriented incidence matrix $\mathbf B\in\mathbb R^{M\times N}$. For each branch $k$ connecting nodes $i$ and $j$, choose an arbitrary orientation, for example from $i$ to $j$. Then row $k$ contains

```math
B_{ki}=+1,
\qquad
B_{kj}=-1.
```

The vector of branch voltage differences is

```math
\mathbf v_b=\mathbf B\mathbf V.
```

If the branch conductances are stored in a diagonal matrix

```math
\mathbf D_G=\operatorname{diag}(g_1,g_2,\ldots,g_M),
```

then branch currents are

```math
\mathbf i_b=\mathbf D_G\mathbf B\mathbf V.
```

KCL maps branch currents back to nodes:

```math
\mathbf I=\mathbf B^T\mathbf i_b.
```

Therefore

```math
\boxed{
\mathbf G=\mathbf B^T\mathbf D_G\mathbf B
}
```

Similarly,

```math
\boxed{
\mathbf C=\mathbf B^T\mathbf D_C\mathbf B
}
```

for branch capacitances.

This immediately explains why $\mathbf G$ and $\mathbf C$ are symmetric for reciprocal passive networks and why they have Laplacian structure.

---

# 11. Energy and dissipation

The matrix formulation has a useful physical interpretation.

## 11.1 Capacitive energy

For a passive capacitor network,

```math
U=\frac12\mathbf V^T\mathbf C\mathbf V.
```

This is the electrostatic energy stored in the capacitive degrees of freedom.

## 11.2 Resistive power dissipation

The instantaneous power dissipated in the resistor network is

```math
P=\mathbf V^T\mathbf G\mathbf V.
```

For a passive network,

```math
P\ge 0.
```

This positivity is one reason symmetric positive-semidefinite conductance matrices are so numerically well behaved.

---

# 12. Fixed-potential nodes and floating nodes

A realistic detector model typically contains both.

## 12.1 Fixed nodes

A node connected to an ideal voltage source has prescribed potential:

```math
V_i=V_i^{\mathrm{fixed}}.
```

These are Dirichlet conditions in PDE language.

## 12.2 Floating nodes

A floating conductor is not assigned a voltage directly. Its potential is determined by KCL, stored charge, and coupling to the rest of the system.

This distinction is crucial.

An internal glass plate in an MRPC is not generally an ideal voltage source. Assigning a fixed voltage to every internal interface would suppress the very charge redistribution that an RC model is intended to study.

## 12.3 Matrix partition

Partition the node vector into free and fixed components:

```math
\mathbf V=
\begin{bmatrix}
\mathbf V_f\\
\mathbf V_b
\end{bmatrix},
```

where $b$ denotes boundary/fixed nodes.

Then

```math
\mathbf G=
\begin{bmatrix}
\mathbf G_{ff} & \mathbf G_{fb}\\
\mathbf G_{bf} & \mathbf G_{bb}
\end{bmatrix},
```

and similarly for $\mathbf C$.

For constant boundary voltages,

```math
\dot{\mathbf V}_b=0.
```

The free-node equation becomes

```math
\boxed{
\mathbf C_{ff}\dot{\mathbf V}_f
+
\mathbf G_{ff}\mathbf V_f
+
\mathbf G_{fb}\mathbf V_b
=
\mathbf I_f
}
```

If the boundary voltages vary in time, an additional term appears:

```math
\mathbf C_{fb}\dot{\mathbf V}_b.
```

---

# 13. Initial conditions in capacitive systems

A transient problem requires an initial state.

For capacitive networks, the initial condition is usually not arbitrary. It should correspond to the physical preparation of the system.

For example, if a high-voltage step is applied much faster than resistive relaxation, the immediate response is approximately capacitive. Conductive currents have not yet had time to redistribute charge significantly.

Mathematically, the initial state can be obtained by solving the purely capacitive network with the boundary voltages imposed:

```math
\mathbf C_{ff}\mathbf V_f
+
\mathbf C_{fb}\mathbf V_b=0,
```

or

```math
\boxed{
\mathbf V_f
=-\mathbf C_{ff}^{-1}\mathbf C_{fb}\mathbf V_b
}
```

when the reduced system is nonsingular.

That state is then used as $\mathbf V(t=0)$ for the subsequent RC evolution.

---

# 14. Backward Euler time integration

The linear RC equation is

```math
\mathbf C\dot{\mathbf V}
+
\mathbf G\mathbf V
=
\mathbf I(t).
```

Approximate the time derivative at step $n+1$ with backward Euler:

```math
\dot{\mathbf V}^{n+1}
\approx
\frac{\mathbf V^{n+1}-\mathbf V^n}{\Delta t}.
```

Then

```math
\mathbf C
\frac{\mathbf V^{n+1}-\mathbf V^n}{\Delta t}
+
\mathbf G\mathbf V^{n+1}
=
\mathbf I^{n+1}.
```

Collecting terms gives

```math
\boxed{
\left(
\frac{\mathbf C}{\Delta t}+\mathbf G
\right)
\mathbf V^{n+1}
=
\frac{\mathbf C}{\Delta t}\mathbf V^n
+
\mathbf I^{n+1}
}
```

For a linear network this is one sparse linear solve per time step.

Backward Euler is first-order accurate in time but unconditionally stable for linear passive RC systems. That robustness is often more valuable than higher-order accuracy in stiff detector calculations.

---

# 15. Why explicit time stepping can be problematic

Forward Euler would use

```math
\dot{\mathbf V}^n
\approx
\frac{\mathbf V^{n+1}-\mathbf V^n}{\Delta t}.
```

Then

```math
\mathbf V^{n+1}
=
\mathbf V^n
+
\Delta t\,\mathbf C^{-1}
\left(
\mathbf I^n-\mathbf G\mathbf V^n
\right).
```

The problem is stability. If the system contains a very fast RC mode with time constant $\tau_{\min}$, explicit integration typically requires

```math
\Delta t\ll \tau_{\min}.
```

A finely discretized spatial RC model can contain very short local time constants together with very long global relaxation times. This is a classic stiff system.

Implicit methods allow time steps to be chosen according to the evolution of interest rather than the fastest numerical mode.

---

# 16. Nonlinear current sources

In many detector models, current is not an externally prescribed function of time. It depends on the instantaneous electric field and therefore on the node voltages.

Write

```math
\mathbf I=\mathbf I(\mathbf V).
```

Then the transient equation becomes

```math
\mathbf C\dot{\mathbf V}
+
\mathbf G\mathbf V
-
\mathbf I(\mathbf V)
=0.
```

With backward Euler,

```math
\mathbf F(\mathbf V^{n+1})
=
\frac{\mathbf C}{\Delta t}
(\mathbf V^{n+1}-\mathbf V^n)
+
\mathbf G\mathbf V^{n+1}
-
\mathbf I(\mathbf V^{n+1})
=0.
```

This is no longer a linear system. It is a nonlinear algebraic equation for every time step.

---

# 17. Newton's method for an implicit RC step

Given a nonlinear residual

```math
\mathbf F(\mathbf V)=0,
```

Newton's method forms the Jacobian

```math
\mathbf J
=
\frac{\partial \mathbf F}{\partial \mathbf V}.
```

For the implicit RC equation,

```math
\boxed{
\mathbf J
=
\frac{\mathbf C}{\Delta t}
+
\mathbf G
-
\frac{\partial \mathbf I}{\partial \mathbf V}
}
```

under the convention that $\mathbf I$ is a positive nodal injection on the right-hand side.

The Newton correction solves

```math
\mathbf J\,\Delta\mathbf V
=-\mathbf F.
```

Then

```math
\mathbf V_{k+1}
=
\mathbf V_k+\Delta\mathbf V.
```

Because detector current laws can be strongly nonlinear, a line search or backtracking factor $\lambda$ is often useful:

```math
\mathbf V_{k+1}
=
\mathbf V_k+
\lambda\Delta\mathbf V,
\qquad
0<\lambda\le 1.
```

The step is reduced if the residual fails to decrease.

---

# 18. Example of a field-dependent deposited-charge source

Suppose a gas gap has effective field

```math
E=\frac{V_\mathrm{top}-V_\mathrm{bottom}}{d}.
```

For the MRPC rate-loading model, the incident flux $\Phi$ is prescribed and
the detector-response closure is the mean deposited charge per event,

```math
q_{\rm dep}=q_{\rm dep}(E).
```

The mean current density is then

```math
j(E)=\Phi\,q_{\rm dep}(E).
```

For local active area $A$, the branch current is

```math
I(E)=A\Phi\,q_{\rm dep}(E).
```

Since

```math
E=\frac{\Delta V}{d},
```

the chain rule gives

```math
\frac{dI}{d(\Delta V)}
=
\frac{A\Phi}{d}
\frac{dq_{\rm dep}}{dE}.
```

This derivative is exactly what enters the Newton Jacobian. The field-dependent
phenomenology resides in $q_{\rm dep}(E)$; multiplication by the prescribed
flux does not introduce another response law.

The nonlinear-source Jacobian therefore has the same two-node Laplacian pattern
as a conductance branch, although its sign in the total residual depends on the
chosen current-source convention. This is a useful interpretation: the Newton
linearization behaves locally like an incremental conductance.

---

# 19. Differential conductance

For any nonlinear current-voltage relation

```math
I=I(V),
```

the small-signal or differential conductance is

```math
g_d=\frac{dI}{dV}.
```

Around an operating point $V_0$,

```math
I(V_0+\delta V)
\approx
I(V_0)+g_d\,\delta V.
```

Newton's method repeatedly constructs and solves exactly this local linearization.

Thus nonlinear transient circuit simulation can be understood as a sequence of locally linear RC problems.

---

# 20. From a continuous resistive material to an RC mesh

Now move from circuit theory to spatial modeling.

Take a rectangular piece of weakly conducting dielectric material.

For a small mesh cell, current may flow through it in different directions. Each connection to a neighboring cell can be represented by a conductance obtained from geometry.

For conduction along a direction of length $\ell$, with cross-sectional area $A$,

```math
G=\sigma\frac{A}{\ell}.
```

The corresponding capacitive coupling is

```math
C=\epsilon\frac{A}{\ell},
```

where

```math
\epsilon=\epsilon_0\epsilon_r.
```

Therefore every geometrical connection can contribute both a resistor and a capacitor between neighboring degrees of freedom.

---

# 21. The distributed RC interpretation of a glass plate

Consider a glass plate with

- bulk resistivity $\rho$;
- thickness $t_g$;
- relative permittivity $\epsilon_{r,g}$.

## 21.1 Through-thickness coupling

For a lateral cell of area $A_i$, the conductance between its two faces is

```math
G_{\perp,i}
=
\sigma\frac{A_i}{t_g}.
```

The capacitance is

```math
C_{\perp,i}
=
\epsilon_0\epsilon_{r,g}
\frac{A_i}{t_g}.
```

## 21.2 Lateral coupling

Suppose neighboring cells have center-to-center separation $\Delta x$. If the effective cross section for lateral flow is $A_\parallel$,

```math
G_\parallel
=
\sigma\frac{A_\parallel}{\Delta x},
```

and

```math
C_\parallel
=
\epsilon_0\epsilon_{r,g}
\frac{A_\parallel}{\Delta x}.
```

By repeating this construction over the plate, the continuous material becomes a distributed RC network.

---

# 22. Nonuniform meshes

A nonuniform mesh is often preferable because strong field gradients occur only near particular geometric features.

For neighboring cells with centers $x_i$ and $x_{i+1}$, use the actual distance

```math
\ell_{i,i+1}=x_{i+1}-x_i.
```

For a cell of width $\Delta x_i$ and unit depth, its face area may be

```math
A_i=\Delta x_i\times 1.
```

Every conductance and capacitance must use the corresponding local geometry.

This is more important than it may first appear: using a nonuniform mesh while keeping uniform-mesh electrical coefficients would alter the physical model.

---

# 23. A useful dimensional check

Whenever a mesh coefficient is derived, check the units.

For conductance,

```math
\sigma\frac{A}{\ell}
```

has units

```math
\frac{\mathrm S}{\mathrm m}
\frac{\mathrm m^2}{\mathrm m}
=\mathrm S.
```

For capacitance,

```math
\epsilon\frac{A}{\ell}
```

has units

```math
\frac{\mathrm F}{\mathrm m}
\frac{\mathrm m^2}{\mathrm m}
=\mathrm F.
```

Unit checks catch many discretization errors before a solver is ever run.

---

# 24. The continuum electroquasistatic equation

Circuit networks are not separate from field theory. They can be derived as discretizations of continuum equations.

The electric field is

```math
\mathbf E=-\nabla V.
```

The conduction current density is

```math
\mathbf J_c=\sigma\mathbf E
=-\sigma\nabla V.
```

The displacement current density is

```math
\mathbf J_d
=\frac{\partial \mathbf D}{\partial t}
=
\epsilon\frac{\partial\mathbf E}{\partial t}
=-\epsilon\frac{\partial}{\partial t}\nabla V.
```

Neglecting magnetic-wave propagation and assuming no unresolved volumetric current source, current continuity gives

```math
\nabla\cdot(\mathbf J_c+\mathbf J_d)=0.
```

Substituting the constitutive laws,

```math
\boxed{
\nabla\cdot
\left(
\sigma\nabla V
+
\epsilon\frac{\partial}{\partial t}\nabla V
\right)
=0
}
```

This is the electroquasistatic RC field equation.

It is the continuum analog of

```math
\mathbf G\mathbf V+
\mathbf C\dot{\mathbf V}=0.
```

---

# 25. Why the continuum equation looks like an RC circuit

Consider a small control volume. Current through one face has two contributions:

```math
I
=
I_c+I_d.
```

For a face of area $A$ separated from the neighboring node by distance $\ell$,

```math
I_c
\approx
\sigma\frac{A}{\ell}(V_i-V_j),
```

and

```math
I_d
\approx
\epsilon\frac{A}{\ell}
(\dot V_i-\dot V_j).
```

Define

```math
G_{ij}=\sigma\frac{A}{\ell},
\qquad
C_{ij}=\epsilon\frac{A}{\ell}.
```

Then

```math
I_{ij}
=
G_{ij}(V_i-V_j)
+
C_{ij}(\dot V_i-\dot V_j).
```

That is exactly an RC branch.

So the finite-volume discretization of the electroquasistatic PDE naturally produces an RC network.

---

# 26. Finite-volume interpretation in two dimensions

Suppose the domain is meshed in $x$ and $z$.

At every interior node or control volume, impose current conservation:

```math
\sum_{\text{faces}}
\left(
I_c+I_d
\right)
=I_{\text{source}}.
```

For a face between two neighboring cells,

```math
G_f
\sim
\sigma_f\frac{A_f}{d_f},
```

```math
C_f
\sim
\epsilon_f\frac{A_f}{d_f}.
```

Here

- $A_f$ is the face measure;
- $d_f$ is the node-to-node distance normal to the face;
- $\sigma_f$ and $\epsilon_f$ are effective interface properties.

At material interfaces, a harmonic mean is often appropriate for normal transport coefficients:

```math
k_f
=
\frac{2k_1k_2}{k_1+k_2}.
```

This preserves the correct series behavior across discontinuous materials.

---

# 27. Continuous potential across dielectric interfaces

At a material interface, electrostatic potential remains continuous in the absence of an ideal voltage jump:

```math
V_1=V_2.
```

The normal displacement field satisfies the appropriate surface-charge condition,

```math
\mathbf n\cdot(\mathbf D_2-\mathbf D_1)=\sigma_s.
```

If no explicit free surface charge is imposed,

```math
\mathbf n\cdot\mathbf D_1
=
\mathbf n\cdot\mathbf D_2.
```

A nodal mesh that places one shared potential degree of freedom at the material interface enforces voltage continuity naturally.

This is one of the motivations for the nodal full-stack 2D formulation used in the current MRPC project.

---

# 28. Resistive relaxation time of a homogeneous dielectric

There is a useful material timescale independent of geometry:

```math
\tau_M=\frac{\epsilon}{\sigma}
=\rho\epsilon.
```

This is sometimes called the Maxwell relaxation time.

Using

```math
\epsilon=\epsilon_0\epsilon_r,
```

we obtain

```math
\tau_M=\rho\epsilon_0\epsilon_r.
```

This timescale gives intuition for how rapidly free charge redistributes through a weakly conducting dielectric.

It is not necessarily the only time constant of a finite detector geometry, but it is an important scale.

---

# 29. Example Maxwell relaxation estimate

Suppose glass has

```math
\rho=2.1\times 10^{10}\ \Omega\,\mathrm{cm}.
```

Convert to SI:

```math
1\ \Omega\,\mathrm{cm}=10^{-2}\ \Omega\,\mathrm m,
```

so

```math
\rho=2.1\times10^8\ \Omega\,\mathrm m.
```

For $\epsilon_r=7$,

```math
\epsilon
=7\epsilon_0
\approx
6.20\times10^{-11}\ \mathrm{F/m}.
```

Therefore

```math
\tau_M
\approx
(2.1\times10^8)
(6.20\times10^{-11})
\approx
1.30\times10^{-2}\ \mathrm s.
```

So the material-level relaxation time is of order milliseconds to hundredths of a second for this resistivity.

For much more resistive float glass, the material relaxation time scales linearly with $\rho$.

This illustrates why detector relaxation can differ dramatically between low-resistivity glass and ordinary float glass.

---

# 30. Why detector-scale relaxation can be much longer than $\rho\epsilon$

The Maxwell time is a local material scale, but a full detector may relax more slowly because of

- long lateral conduction paths;
- floating internal electrodes;
- multiple coupled capacitive layers;
- field-dependent deposited charge per event, and therefore field-dependent loading current;
- weak current densities at low particle rate;
- geometry-dependent modes with small eigenvalues.

Therefore one should not assume

```math
t_{\mathrm{equilibrium}}\approx 5\rho\epsilon
```

for a large distributed system.

The actual late-time convergence should be measured from the solved state itself.

---

# 31. One-dimensional distributed RC versus full two-dimensional RC

A one-dimensional distributed model may resolve lateral position $x$ while representing the vertical detector stack by discrete surfaces.

Such a model can be written as a large RC circuit and is computationally efficient.

A full two-dimensional model instead assigns potential degrees of freedom throughout an $x-z$ mesh:

```math
V=V(x,z,t).
```

Both are RC formulations. The difference is the spatial discretization.

The full 2D model can resolve

- curved dielectric boundaries;
- nonzero $E_x$ and $E_z$;
- field bending inside a gas gap;
- continuous conduction paths through glass volumes.

The circuit formalism survives the transition because the finite-volume discretization again produces $\mathbf G$ and $\mathbf C$ matrices.

---

# 32. Mapping the MRPC stack onto RC physics

Consider a multigap RPC with several glass plates and gas gaps.

Physically:

- glass has large but finite resistivity;
- glass also has dielectric permittivity;
- gas is approximately insulating on the macroscopic bulk-conduction timescale;
- polymer spacers are dielectric regions;
- avalanches transfer charge/current between opposing gas-facing surfaces;
- the two outermost surfaces are connected to the HV supply;
- internal plates are electrically floating.

The corresponding macroscopic model contains

1. conductive links through glass;
2. capacitive links through glass;
3. capacitive coupling across gas and spacer regions;
4. nonlinear avalanche-current sources;
5. fixed-potential outer boundaries;
6. floating internal degrees of freedom.

---

# 33. The canonical matrix equation for the detector

The generic detector equation is

```math
\boxed{
\mathbf C\dot{\mathbf V}
+
\mathbf G\mathbf V
=
\mathbf I_{\mathrm{load}}(\mathbf V)
+
\mathbf I_{\mathrm{ext}}
}
```

where

- $\mathbf C$: displacement-current/electrostatic coupling;
- $\mathbf G$: conductive glass coupling;
- $\mathbf I_{\mathrm{load}}$: interface loading current formed from $j=\Phi q_{\rm dep}(E_{\rm eff})$;
- $\mathbf I_{\mathrm{ext}}$: any explicit externally imposed current injection.

Fixed high-voltage nodes are handled as boundary conditions rather than ordinary unknowns.

This equation is the central mathematical object of the simulation.

---

# 34. The full temporal 2D MRPC formulation

The current primary simulation in the project uses a full nodal $x-z$ electroquasistatic model.

The continuum equation is

```math
\nabla\cdot
\left[
\sigma(x,z)\nabla V
+
\epsilon(x,z)
\frac{\partial}{\partial t}\nabla V
\right]
=
S(V),
```

where the avalanche contribution is represented through discrete current injection at gas-facing interfaces rather than as an unresolved arbitrary bulk source.

After finite-volume discretization,

```math
\boxed{
\mathbf C\dot{\mathbf V}
+
\mathbf G\mathbf V
=
\mathbf I_{\mathrm{av}}(\mathbf V)
}
```

on the free nodes, together with fixed-potential outer boundaries.

This is mathematically an RC circuit even though it is spatially two-dimensional.

---

# 35. Why calling it an “RC circuit” is still correct in 2D

A spatial PDE model may look very different from a schematic circuit diagram, but the underlying algebra is the same.

Every finite-volume face behaves like a parallel conductive-capacitive branch:

```math
I_f
=
G_f\Delta V
+
C_f\frac{d\Delta V}{dt}.
```

KCL is then imposed at every nodal control volume.

Therefore a 2D electroquasistatic finite-volume model is a very large distributed RC network generated automatically from geometry and material properties.

This is one of the most important conceptual bridges in the project.

---

# 36. Boundary conditions in the MRPC model

The external electrodes are held at fixed potentials, for example

```math
V_{\mathrm{bottom}}=0,
```

```math
V_{\mathrm{top}}=V_{\mathrm{HV}}.
```

These constraints remove the global voltage-gauge freedom.

The internal plates are not fixed. Their potentials are determined by the dynamic RC equations.

At the lateral edges of the simulated domain, one may use zero-normal-current/zero-normal-gradient conditions when the domain is intended to represent a laterally isolated cross section:

```math
\mathbf n\cdot\nabla V=0.
```

The exact boundary condition must always be interpreted physically, not merely numerically.

---

# 37. Deposited-charge loading as a current source between interfaces

Suppose a gas gap lies between two glass-facing surfaces with potentials

```math
V_\mathrm{lo},
\qquad
V_\mathrm{hi}.
```

Define the effective gap field

```math
E_\mathrm{gap}
=
\frac{V_\mathrm{hi}-V_\mathrm{lo}}{d}.
```

The mean deposited charge per incident event is modeled through the selected
closure

```math
q_{\rm dep}
=
q_{\rm dep}(|E_\mathrm{gap}|).
```

For prescribed incident flux $\Phi$, the loading current density is

```math
j=\Phi q_{\rm dep}(|E_\mathrm{gap}|),
```

and the current associated with local active area $A$ is

```math
I=jA.
```

The historical normalized sigmoid, now removed from the simulation, was one possible choice for
$q_{\rm dep}(E)$; constant and empirical/tabulated closures fit the same
electrical formulation.

Charge conservation requires equal and opposite nodal injections:

```math
+I
```

on one gas-facing surface and

```math
-I
```

on the other.

This ensures that the source transfers charge between surfaces rather than creating net charge from nothing in the circuit model.

---

# 38. Why spacers turn off avalanche current locally

A spacer occupies part of the gas volume. In that region there is no active gas path for an avalanche.

Therefore the avalanche source is disabled where the spacer intersects the relevant local column or cell.

Electrostatically, however, the spacer is still present because its dielectric constant differs from that of the gas:

```math
\epsilon_{r,\mathrm{spacer}}
\neq
\epsilon_{r,\mathrm{gas}}.
```

Thus two effects must be distinguished:

1. dielectric-field redistribution;
2. suppression of gas avalanche current.

Conflating them would mix two physically different mechanisms.

---

# 39. Steady state of a nonlinear RC network

At equilibrium,

```math
\dot{\mathbf V}=0.
```

Therefore

```math
\boxed{
\mathbf G\mathbf V
=
\mathbf I(\mathbf V)
}
```

on the free degrees of freedom, including fixed-boundary contributions as appropriate.

Notice that capacitance disappears from the stationary equation.

Capacitance controls *how the system reaches equilibrium*, not the final DC state, provided all capacitors are ideal and all boundary conditions are time independent.

However, capacitance remains crucial for initial conditions and transient dynamics.

---

# 40. Why equilibrium can still depend on dielectric geometry

The previous statement needs a subtle qualification.

In a simple linear resistor network with fixed geometry and no field-dependent source, the DC solution depends only on conductance.

In the detector, the avalanche source depends on electric field, and the local electric field depends on the electrostatic distribution, which is influenced by dielectric geometry.

Therefore dielectric properties can influence the nonlinear steady state indirectly through

```math
V\rightarrow E\rightarrow I_{\mathrm{av}}(E)\rightarrow V.
```

This is one reason the coupled problem is more interesting than a textbook resistor network.

---

# 41. Sparse matrices

A spatial RC model may contain thousands or millions of nodes, but each node interacts only with nearby neighbors.

Therefore $\mathbf G$ and $\mathbf C$ contain mostly zeros.

Such matrices should be stored in sparse formats such as

- CSR: compressed sparse row;
- CSC: compressed sparse column;
- COO: coordinate format;
- LIL: list-of-lists, useful during assembly.

A common workflow is

1. assemble in LIL or COO;
2. convert to CSR/CSC;
3. solve with a sparse direct or iterative solver.

Using dense matrices would scale very poorly in memory and computation.

---

# 42. Symmetry and consistency checks

For reciprocal passive RC links, one expects

```math
\mathbf G^T=\mathbf G,
\qquad
\mathbf C^T=\mathbf C.
```

Useful checks include

```math
\max|G_{ij}-G_{ji}|\approx 0,
```

and similarly for $\mathbf C$.

One should also verify

- nonnegative diagonal entries;
- nonpositive off-diagonal passive-link entries;
- row sums consistent with boundary treatment;
- positive semidefinite quadratic forms before boundary constraints;
- positive definite reduced systems when sufficient boundary conditions are applied.

---

# 43. Current conservation as a validation test

At a converged equilibrium, every free node should satisfy KCL:

```math
\mathbf r
=
\mathbf G\mathbf V
-
\mathbf I(\mathbf V)
\approx 0.
```

A useful diagnostic is

```math
\frac{\|\mathbf r\|_\infty}
{I_{\mathrm{characteristic}}}.
```

External electrode currents should also balance:

```math
I_{\mathrm{top}}+I_{\mathrm{bottom}}\approx 0
```

for a closed steady system.

In a multigap stack, current through successive horizontal cuts should agree within numerical tolerance at equilibrium.

These tests are stronger than merely checking that a nonlinear solver reports “converged.”

---

# 44. Time-step convergence

A stable implicit method does not guarantee an accurate result for arbitrarily large $\Delta t$.

A proper check is to repeat a representative case with tighter temporal criteria.

For example, compare runs in which the maximum accepted field change per time step is limited to

```math
2\%,\quad 1\%,\quad 0.5\%.
```

If equilibrium observables agree to the required precision while the number of steps changes, that supports temporal convergence.

---

# 45. Spatial mesh convergence

The same principle applies to spatial discretization.

Run a representative case on

- coarse mesh;
- default mesh;
- fine mesh.

Compare robust observables such as

- mean effective field;
- median field;
- percentiles of local field;
- integrated current.

Pointwise extrema near ideal sharp dielectric contacts may fail to converge because the mathematical geometry itself contains a singular or near-singular field structure.

That is not necessarily a numerical bug.

---

# 46. Why raw peak fields require caution

At an idealized tangent contact between a circular dielectric spacer and a glass surface, the local geometry can generate a mesh-sensitive high-field tail.

As the mesh becomes finer, the largest sampled value may continue increasing.

Therefore one should distinguish

- converged bulk/global observables;
- robust local percentiles;
- nonconverged raw maxima at an ideal singular geometry.

A physically meaningful peak may require specifying

- finite contact width;
- rounding radius;
- elastic deformation;
- adhesive layer;
- surface roughness;
- three-dimensional geometry.

---

# 47. Local refinement as post-processing

Suppose the full detector simulation provides a converged equilibrium potential distribution $V_{\mathrm{global}}(x,z)$, but the mesh is too coarse to visualize a small curved boundary.

A local electrostatic patch can be solved at much finer resolution.

Use the global solution on the patch boundary:

```math
V_{\mathrm{patch}}|_{\partial\Omega}
=
V_{\mathrm{global}}|_{\partial\Omega}.
```

Then solve

```math
\nabla\cdot(\epsilon\nabla V)=0
```

inside the patch.

This preserves the global equilibrium state while improving local geometric resolution.

It is a refinement of the equilibrium field, not a replacement time-dependent detector model.

---

# 48. RC analogy for the local patch

The local electrostatic patch has

```math
\sigma=0
```

for the purpose of the reconstruction, so the static equation is purely capacitive/electrostatic:

```math
\nabla\cdot(\epsilon\nabla V)=0.
```

In circuit language, this is analogous to finding the equilibrium voltage distribution of a network of capacitive links subject to fixed boundary potentials.

The time dependence has already been resolved globally before the patch is solved.

---

# 49. A complete two-node worked example

Consider two unknown nodes connected by

- resistor $R$;
- capacitor $C$;

with node 2 also connected to ground through resistor $R_g$. A current source $I_s(t)$ injects current into node 1.

Define

```math
g=\frac1R,
\qquad
g_g=\frac1{R_g}.
```

The conductance matrix is

```math
\mathbf G
=
\begin{bmatrix}
g & -g\\
-g & g+g_g
\end{bmatrix}.
```

If the only capacitor is between nodes 1 and 2,

```math
\mathbf C
=
\begin{bmatrix}
C & -C\\
-C & C
\end{bmatrix}.
```

The current vector is

```math
\mathbf I
=
\begin{bmatrix}
I_s(t)\\
0
\end{bmatrix}.
```

Therefore

```math
\mathbf C\dot{\mathbf V}
+
\mathbf G\mathbf V
=
\mathbf I.
```

Expanded:

```math
C(\dot V_1-\dot V_2)
+g(V_1-V_2)
=I_s,
```

```math
C(\dot V_2-\dot V_1)
+g(V_2-V_1)
+g_gV_2
=0.
```

These equations are simply KCL written at the two nodes.

---

# 50. Backward Euler for the two-node example

At time step $n+1$,

```math
\left(
\frac{\mathbf C}{\Delta t}+\mathbf G
\right)
\mathbf V^{n+1}
=
\frac{\mathbf C}{\Delta t}\mathbf V^n
+
\mathbf I^{n+1}.
```

The effective matrix is

```math
\mathbf A
=
\frac1{\Delta t}
\begin{bmatrix}
C & -C\\
-C & C
\end{bmatrix}
+
\begin{bmatrix}
g & -g\\
-g & g+g_g
\end{bmatrix}.
```

At every time step, solve

```math
\mathbf A\mathbf V^{n+1}
=
\mathbf b.
```

This is exactly what a much larger sparse detector model does, only with thousands of nodes.

---

# 51. A one-cell detector analogy

Consider one glass slab between an outer electrode and a gas-facing surface.

Let the glass slab have

- area $A$;
- thickness $t_g$;
- conductivity $\sigma_g$;
- permittivity $\epsilon_g$.

Then

```math
G_g=\sigma_g\frac{A}{t_g},
```

```math
C_g=\epsilon_g\frac{A}{t_g}.
```

If the gas-facing node has potential $V_s$ and the outer electrode is fixed at $V_H$, then the glass current leaving the surface node toward the electrode is

```math
I_g
=G_g(V_s-V_H)
+C_g(\dot V_s-\dot V_H).
```

If $V_H$ is constant,

```math
I_g
=G_g(V_s-V_H)+C_g\dot V_s.
```

A gas avalanche current connected to that node would then enter the same KCL equation.

This is the local building block of the full detector network.

---

# 52. The meaning of “distributed” in distributed RC

A distributed RC model does not mean merely “many resistors and capacitors.” It means the electrical properties are associated with spatial position.

As mesh spacing tends to zero,

```math
\Delta x,\Delta z\rightarrow 0,
```

the network approaches a continuum field equation.

Thus there is a hierarchy:

```math
\text{single RC}
\rightarrow
\text{multi-node RC network}
\rightarrow
\text{distributed RC mesh}
\rightarrow
\text{electroquasistatic PDE}.
```

The mathematics is continuous across the hierarchy.

---

# 53. Lumped-element validity

A lumped RC representation assumes electromagnetic propagation is effectively instantaneous over the scale of interest.
This is reasonable when the system dimensions are much smaller than the relevant electromagnetic wavelength and when inductive effects are negligible.

For slow detector charging and relaxation phenomena, the electroquasistatic approximation is usually appropriate.

If one needed to model fast wave propagation, impedance matching, signal transmission, or inductive effects, an RC-only model would be insufficient.

---

# 54. RC model versus transmission-line model

A transmission line contains distributed

- resistance $R'$;
- inductance $L'$;
- capacitance $C'$;
- conductance $G'$.

The full telegrapher's equations include inductance and wave propagation.

The detector charging problem considered here neglects $L'$, focusing on slow electroquasistatic redistribution.

Therefore it is better described as a distributed RC/electroquasistatic problem than as a transmission-line problem.

---

# 55. Common sign mistakes

Several sign errors recur in circuit implementations.

## 55.1 Branch voltage orientation

If

```math
\Delta V=V_i-V_j,
```

then current from $i$ to $j$ should be

```math
I_{i\to j}=G\Delta V.
```

Swapping the orientation changes the sign.

## 55.2 Nodal injection convention

Decide whether positive $I_i$ means

- current injected into node $i$, or
- current leaving node $i$.

Document it.

## 55.3 Nonlinear Jacobian

If the residual is

```math
\mathbf F
=\text{passive currents}
-
\mathbf I_{\mathrm{source}}(\mathbf V),
```

then

```math
\mathbf J
=\mathbf J_{\mathrm{passive}}
-
\frac{\partial \mathbf I_{\mathrm{source}}}{\partial\mathbf V}.
```

The derivative's own branch orientation must also be consistent.

---

# 56. Common unit mistakes

Detector simulations frequently mix

- mm and m;
- cm and m;
- $\Omega\,\mathrm{cm}$ and $\Omega\,\mathrm m$;
- A/cm² and A/m²;
- V/m and kV/cm.

Useful conversions are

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

A robust implementation converts all internal calculations to SI and only converts for input/output.

---

# 57. Why a voltage gauge must be fixed

A network containing only voltage differences is invariant under

```math
\mathbf V\rightarrow \mathbf V+V_0\mathbf 1.
```

That means the absolute voltage is undefined unless at least one reference is imposed.

In matrix language, a pure graph Laplacian has a null vector

```math
\mathbf G\mathbf 1=0.
```

Fixing one or more boundary potentials removes this gauge freedom.

In an MRPC, the external electrodes naturally provide the reference potentials.

---

# 58. Why floating conductors are not numerically pathological

A floating conductor can still have a well-defined potential if it is capacitively and/or resistively coupled to fixed parts of the network.

The potential is determined by charge conservation rather than prescribed externally.

Problems arise only if an entire connected component is electrically isolated with no condition that fixes its total charge or reference potential.

Therefore “floating” does not mean “undefined.” It means “dynamically determined.”

---

# 59. Dimensionless interpretation of an RC network

It is sometimes useful to nondimensionalize the equations.

Let

```math
V=V_0\hat V,
\qquad
 t=\tau_0\hat t.
```

Then

```math
\mathbf C\frac{V_0}{\tau_0}
\frac{d\hat{\mathbf V}}{d\hat t}
+
\mathbf G V_0\hat{\mathbf V}
=
\mathbf I_0\hat{\mathbf I}.
```

Dividing by a characteristic conductance-current scale can reveal which combinations of parameters control the dynamics.

For a simple homogeneous RC medium, the natural time scale is often

```math
\tau_0\sim\frac{\epsilon}{\sigma}.
```

For a full detector, geometry introduces additional dimensionless ratios.

---

# 60. Numerical stiffness in spatial RC systems

As mesh spacing decreases, local branch conductances and capacitances change.

Different spatial modes can acquire widely separated time scales. Fine meshes therefore tend to increase stiffness.

This is one reason why

- sparse matrices;
- implicit integration;
- Newton linearization;
- adaptive time stepping

work well together in distributed RC simulations.

---

# 61. Adaptive time stepping

An adaptive solver changes $\Delta t$ according to how rapidly the solution evolves.

A practical detector-specific criterion may monitor the maximum fractional field change:

```math
\eta
=
\max
\frac{|E^{n+1}-E^n|}{E_0}.
```

If

```math
\eta\ll\eta_{\mathrm{target}},
```

increase $\Delta t$.

If

```math
\eta>\eta_{\mathrm{max}},
```

reject the step, reduce $\Delta t$, and retry.

This changes only the numerical resolution in time. It should not change the physical model.

---

# 62. Why “same physics everywhere” matters

A spatially hybrid model can be useful, but it introduces coupling assumptions at the interface between models. This principle becomes especially concrete in Part II, where the full 2D solver is derived as one electroquasistatic problem over the complete stack rather than as a handoff between separate local and global field models.

If computationally feasible, one coherent full-domain formulation has conceptual advantages:

- one governing equation;
- one definition of potential;
- one current-conservation law;
- no artificial model handoff;
- easier interpretation of convergence tests.

The current full temporal 2D detector simulation follows this principle. Spatial efficiency is obtained by using a nonuniform mesh rather than different physical models in different regions.

---

# 63. What the old 1D RC model is still good for

A simpler distributed-RC model remains valuable even after a 2D model exists.

It can provide

- fast parameter scans;
- regression tests;
- sanity checks;
- mechanism-level understanding;
- comparison against historical results.

A reduced model is not “wrong” merely because a higher-dimensional model exists. Its role simply changes.

The important point is to avoid confusing its limitations with the capabilities of the current primary model.

---

# 64. What an RC model does not contain

An RC electroquasistatic model does not automatically include

- microscopic electron drift and diffusion;
- ion transport;
- attachment and detachment;
- induced readout signals from weighting fields;
- electromagnetic wave propagation;
- mechanical deformation;
- dielectric breakdown physics;
- surface chemistry.

These require additional models.

The RC formalism describes macroscopic charge redistribution and field evolution under the assumptions encoded in $\sigma$, $\epsilon$, boundary conditions, and source terms.

---

# 65. A compact bridge from Maxwell to the circuit matrix

The entire chain can be summarized as follows. This section is meant to connect the RC language developed in this volume to the field-theory language of Part II; it is not a substitute for the full Maxwell/EQS derivation there.

Start from

```math
\mathbf E=-\nabla V.
```

Use

```math
\mathbf J_c=\sigma\mathbf E,
\qquad
\mathbf J_d=\epsilon\frac{\partial\mathbf E}{\partial t}.
```

Current conservation gives

```math
\nabla\cdot
\left(
\mathbf J_c+\mathbf J_d
\right)=s.
```

Therefore

```math
\nabla\cdot
\left(
\sigma\nabla V
+
\epsilon\frac{\partial}{\partial t}\nabla V
\right)
=-s.
```

Discretize each control-volume face:

```math
I_f
=G_f(V_i-V_j)
+C_f(\dot V_i-\dot V_j).
```

Apply KCL at every node:

```math
\mathbf C\dot{\mathbf V}
+
\mathbf G\mathbf V
=
\mathbf I.
```

Apply backward Euler:

```math
\frac{\mathbf C}{\Delta t}
(\mathbf V^{n+1}-\mathbf V^n)
+
\mathbf G\mathbf V^{n+1}
-
\mathbf I(\mathbf V^{n+1})
=0.
```

Linearize with Newton:

```math
\left[
\frac{\mathbf C}{\Delta t}
+
\mathbf G
-
\frac{\partial\mathbf I}{\partial\mathbf V}
\right]
\Delta\mathbf V
=-\mathbf F.
```

This compact chain explains why the same matrix equation appears in both circuit theory and field theory. Part II derives every step more carefully, including boundary/interface conditions and the distinction between finite-volume and finite-element formulations.

---

# 66. Implementation preview: from the matrix equation to a solver

A robust implementation can be organized as follows. Here the purpose is to show the algorithmic structure that follows from the RC formalism. Part II then maps these operations directly onto the canonical 2D code, including the nonuniform mesh, dual-face geometry, sparse assembly, nonlinear source Jacobian, backward-Euler residual, Newton solve, backtracking, and adaptive time-step controller.

### Step 1 — Define geometry

Specify material regions, mesh coordinates, thicknesses, and boundary surfaces.

### Step 2 — Assign material properties

For every spatial element, assign

```math
\sigma(x,z),
\qquad
\epsilon_r(x,z).
```

### Step 3 — Assemble passive matrices

For every neighboring pair of degrees of freedom, compute

```math
G_f=\sigma_f\frac{A_f}{d_f},
```

```math
C_f=\epsilon_0\epsilon_{r,f}\frac{A_f}{d_f}.
```

Add each branch to $\mathbf G$ and $\mathbf C$.

### Step 4 — Mark fixed and free nodes

Apply outer HV boundary conditions and construct reduced matrices.

### Step 5 — Construct the initial capacitive state

Solve the capacitive partition problem for the free nodes.

### Step 6 — Define nonlinear source currents

Given $\mathbf V$, evaluate the gap fields and avalanche-current injections.

### Step 7 — Advance implicitly

At each time step, solve the nonlinear backward-Euler residual with Newton/backtracking.

### Step 8 — Validate

Check

- nonlinear residual;
- current conservation;
- electrode balance;
- time-step convergence;
- spatial convergence.

### Step 9 — Post-process

Compute

```math
\mathbf E=-\nabla V,
```

field statistics, current maps, equilibrium diagnostics, and any local refinement required for visualization.

---

# 67. Pseudocode for matrix assembly

```python
G = sparse_zero_matrix(N, N)
C = sparse_zero_matrix(N, N)

for face in internal_faces:
    i, j = face.nodes

    sigma_f = effective_sigma(face)
    eps_f = effective_epsilon(face)
    A = face.area
    d = face.node_distance

    g = sigma_f * A / d
    c = eps_f * A / d

    add_link(G, i, j, g)
    add_link(C, i, j, c)
```

with

```python
def add_link(M, i, j, value):
    M[i, i] += value
    M[j, j] += value
    M[i, j] -= value
    M[j, i] -= value
```

This small routine embodies the entire passive network topology.

---

# 68. Pseudocode for one nonlinear implicit step

```python
V = V_old.copy()

for newton_iteration in range(max_iter):
    I = source_vector(V)

    F = (
        C @ (V - V_old) / dt
        + G @ V
        - I
    )

    Jsource = source_jacobian(V)
    J = C / dt + G - Jsource

    delta = solve(J, -F)

    # Optional backtracking
    lam = 1.0
    while residual(V + lam * delta) > residual(V):
        lam *= 0.5

    V = V + lam * delta

    if max_abs(lam * delta) < tolerance:
        break
```

Boundary-node elimination or partitioning is usually applied so only free nodes are solved.

---

# 69. Interpretation of the capacitance matrix

It is tempting to think of $\mathbf C$ as simply “a list of capacitors.” A more useful view is that it defines how changes in node potentials alter stored charge.

For a linear network,

```math
\mathbf Q=\mathbf C\mathbf V
```

up to conventions associated with reference nodes and matrix reduction.

Then

```math
\dot{\mathbf Q}=\mathbf C\dot{\mathbf V}.
```

Thus the term

```math
\mathbf C\dot{\mathbf V}
```

is a nodal displacement-current vector.

---

# 70. Interpretation of the conductance matrix

Similarly,

```math
\mathbf G\mathbf V
```

is the vector of net passive conductive currents leaving the nodes, again according to the adopted sign convention.

Therefore the RC equation

```math
\mathbf C\dot{\mathbf V}
+
\mathbf G\mathbf V
=
\mathbf I
```

can be read literally as

> displacement current + conductive current = externally/nonlinearly injected current.

That is KCL in matrix form.

---

# 71. Why the matrices depend on geometry but not on voltage in the basic model

For linear isotropic materials with constant $\sigma$ and $\epsilon$, the passive matrices depend only on

- geometry;
- mesh;
- material assignment.

They can therefore be assembled once and reused at every time step.

Only the nonlinear avalanche source and its Jacobian need to be recomputed as the voltage changes.

This separation is computationally efficient.

If conductivity or permittivity themselves depended strongly on field, then $\mathbf G$ and/or $\mathbf C$ would also become nonlinear.

---

# 72. Linearization around equilibrium

Suppose $\mathbf V_*$ is a nonlinear equilibrium satisfying

```math
\mathbf G\mathbf V_*
=
\mathbf I(\mathbf V_*).
```

Let

```math
\mathbf V=\mathbf V_*+\delta\mathbf V.
```

To first order,

```math
\mathbf C\delta\dot{\mathbf V}
+
\left(
\mathbf G
-
\mathbf J_I(\mathbf V_*)
\right)
\delta\mathbf V
=0.
```

The local relaxation modes are therefore governed by the generalized eigenvalue problem associated with

```math
\mathbf G-\mathbf J_I.
```

The nonlinear source can modify the effective relaxation times.

---

# 73. Passive stability intuition

Without active or negative differential-conductance effects, a passive RC system tends to dissipate energy and relax toward equilibrium.

The resistor network removes stored electrostatic energy as Joule heat.

For a linear unforced passive system,

```math
\frac{d}{dt}
\left(
\frac12\mathbf V^T\mathbf C\mathbf V
\right)
=
-\mathbf V^T\mathbf G\mathbf V
\le 0.
```

This relation gives a strong physical interpretation of RC relaxation.

---

# 74. Derivation of the energy-decay relation

Start with

```math
\mathbf C\dot{\mathbf V}
+
\mathbf G\mathbf V=0.
```

Multiply from the left by $\mathbf V^T$:

```math
\mathbf V^T\mathbf C\dot{\mathbf V}
+
\mathbf V^T\mathbf G\mathbf V=0.
```

For symmetric constant $\mathbf C$,

```math
\mathbf V^T\mathbf C\dot{\mathbf V}
=
\frac{d}{dt}
\left(
\frac12\mathbf V^T\mathbf C\mathbf V
\right).
```

Therefore

```math
\boxed{
\frac{dU}{dt}
=-P_R
}
```

with

```math
U=\frac12\mathbf V^T\mathbf C\mathbf V,
```

```math
P_R=\mathbf V^T\mathbf G\mathbf V.
```

This is energy conservation for the passive RC network.

---

# 75. Exercises

## Exercise 1 — Single RC charging

A $10\ \mathrm{k\Omega}$ resistor charges a $2\ \mu\mathrm F$ capacitor from a $5\ \mathrm V$ source.

1. Compute $\tau$.
2. Compute the capacitor voltage after one time constant.
3. Compute the initial current.

### Solution

```math
\tau=RC
=(10^4)(2\times10^{-6})
=2.0\times10^{-2}\ \mathrm s.
```

For $V_C(0)=0$,

```math
V_C(\tau)
=5(1-e^{-1})
\approx 3.16\ \mathrm V.
```

Initial current:

```math
I(0)=\frac{5}{10^4}=0.5\ \mathrm{mA}.
```

---

## Exercise 2 — Conductance from material geometry

A glass slab has

```math
\rho=10^{10}\ \Omega\,\mathrm{cm},
```

thickness $0.5\ \mathrm{mm}$, and area $1\ \mathrm{cm^2}$.

Find its resistance.

### Solution

Convert resistivity:

```math
\rho=10^8\ \Omega\,\mathrm m.
```

Geometry:

```math
\ell=5\times10^{-4}\ \mathrm m,
```

```math
A=10^{-4}\ \mathrm{m^2}.
```

Thus

```math
R=\rho\frac{\ell}{A}
=10^8\frac{5\times10^{-4}}{10^{-4}}
=5\times10^8\ \Omega.
```

---

## Exercise 3 — Capacitance of the same slab

If $\epsilon_r=7$, find the capacitance.

### Solution

```math
C
=\epsilon_0\epsilon_r\frac{A}{\ell}.
```

Therefore

```math
C
=(8.854\times10^{-12})(7)
\frac{10^{-4}}{5\times10^{-4}}
\approx1.24\times10^{-11}\ \mathrm F.
```

So

```math
C\approx12.4\ \mathrm{pF}.
```

---

## Exercise 4 — Maxwell time

Using the previous material parameters, estimate

```math
\tau_M=\rho\epsilon.
```

### Solution

```math
\tau_M
=(10^8)(7\epsilon_0)
\approx6.20\times10^{-3}\ \mathrm s.
```

Notice that

```math
RC
=
\left(
\rho\frac{\ell}{A}
\right)
\left(
\epsilon\frac{A}{\ell}
\right)
=
ho\epsilon.
```

The geometry cancels for this ideal parallel slab.

This is a very important identity.

---

## Exercise 5 — Assemble one branch

A conductance $g$ connects nodes 3 and 7 in a ten-node network.

What entries should be added to $\mathbf G$?

### Solution

```math
G_{33}\mathrel{+}=g,
```

```math
G_{77}\mathrel{+}=g,
```

```math
G_{37}\mathrel{-}=g,
```

```math
G_{73}\mathrel{-}=g.
```

---

## Exercise 6 — Implicit step

Given

```math
C=1\ \mathrm F,
\quad
G=2\ \mathrm S,
\quad
V^n=4\ \mathrm V,
\quad
\Delta t=0.1\ \mathrm s,
```

with no source current, compute the backward-Euler update.

### Solution

```math
\left(\frac C{\Delta t}+G\right)V^{n+1}
=
\frac C{\Delta t}V^n.
```

Thus

```math
(10+2)V^{n+1}=40,
```

```math
V^{n+1}=3.333\ \mathrm V.
```

---

## Exercise 7 — Floating node

A floating node is connected to ground by a capacitor but no resistor. Is its DC voltage uniquely determined?

### Solution

Not by the resistor network alone. At DC the capacitor carries no current, so the final voltage depends on conserved charge or initial conditions unless another conductive path or explicit charge constraint exists.

This illustrates why one must examine the full network topology and boundary conditions when discussing floating nodes.

---

# 76. Conceptual questions

1. Why do resistor and capacitor branches produce matrices with the same sign pattern?
2. Why does capacitance disappear from the steady-state equation?
3. Why can dielectric geometry still influence a nonlinear steady state?
4. Why is a nonuniform mesh physically safe only if local branch coefficients are rescaled with geometry?
5. Why is backward Euler attractive for stiff distributed RC systems?
6. What is the physical meaning of the nonlinear current-source Jacobian?
7. Why are internal detector plates treated as floating rather than fixed-voltage surfaces?
8. Why does a full 2D finite-volume electroquasistatic model still count as an RC network?
9. Why can raw field maxima at ideal contact singularities fail to converge?
10. What physical information is lost if a full 2D detector is reduced to a 1D lateral network?

---

# 77. Answers to the conceptual questions

1. Both depend on differences between two node potentials. One acts on $V_i-V_j$, the other on $\dot V_i-\dot V_j$, so KCL produces the same Laplacian topology.
2. At equilibrium, $\dot{\mathbf V}=0$, so displacement current vanishes.
3. Because the nonlinear source current depends on electric field, and the field depends on dielectric geometry.
4. Because conductance and capacitance are geometric quantities proportional to $A/\ell$. Keeping old coefficients while changing cell sizes changes the modeled material.
5. It remains stable for stiff passive RC modes and allows larger steps during slow relaxation.
6. It is the incremental conductance of the nonlinear source around the current iterate.
7. Because their voltages are not imposed by ideal voltage supplies; they arise from charge redistribution.
8. Each finite-volume face behaves as a conductive-capacitive branch, and KCL is enforced at every node.
9. Because the mathematical geometry may produce a singular or near-singular field, so decreasing cell size samples increasingly large local values.
10. Continuous field bending, local $E_x$, curved dielectric-interface effects, and full-volume lateral redistribution may be lost or approximated.

---

# 78. Glossary

**Capacitance matrix $\mathbf C$**  
Matrix mapping potential-rate differences to displacement currents in a nodal RC formulation.

**Conductance matrix $\mathbf G$**  
Matrix mapping node potentials to passive conductive currents.

**Dirichlet boundary condition**  
A prescribed potential.

**Displacement current**  
Current-like contribution $\partial\mathbf D/\partial t$ associated with changing electric field.

**Distributed RC model**  
An RC model in which electrical degrees of freedom correspond to spatial positions.

**Electroquasistatic approximation**  
Approximation retaining electric-field charging and conduction while neglecting full electromagnetic-wave dynamics.

**Floating node**  
A node whose potential is not externally prescribed but is determined by charge conservation and coupling.

**Incremental conductance**  
Local derivative $dI/dV$ of a nonlinear current law.

**KCL**  
Kirchhoff's current law: net current balance at a node.

**Maxwell relaxation time**  
$\tau_M=\epsilon/\sigma=\rho\epsilon$.

**Newton method**  
Iterative nonlinear solver based on a Jacobian linearization.

**Nodal analysis**  
Circuit formalism in which node potentials are the primary unknowns.

**Sparse matrix**  
Matrix in which most entries are zero; essential for large spatial networks.

**Stiff system**  
Dynamical system containing widely separated timescales.

---

# 79. Project-specific reading map

For the MRPC simulation repository, the following files connect directly to this tutorial.

## Companion Part II: Maxwell, 2D field theory, and numerical discretization

```text
docs/tutorials/2026_10_01_TUTORIAL_MAXWELL_2D_ELECTROQUASISTATIC_TUTORIAL.md
```

Read that tutorial next. It begins where the present volume intentionally becomes concise: Maxwell's equations, the electroquasistatic approximation, the 2D potential PDE, finite volumes, FEM/COMSOL, nonlinear time integration, and the line-by-line connection to the canonical solver.

## Reduced 1D reference RC model

```text
src/mrpc_sim/model.py
```

This contains a lateral distributed-RC network with discrete plate faces.

## Canonical full temporal 2D model
```text
src/mrpc_sim/model2d_nodal.py
src/mrpc_sim/mesh2d.py
src/mrpc_sim/runner2d_nodal_adaptive.py
```

This is the current primary comparative field simulation.

## Full temporal workflow

```text
scripts/run_corners_2d.py
```

## Validation documentation

```text
docs/model_reference/2026_10_13_MODEL_TRANSIENT_2D.md
docs/validation/2026_09_30_VALIDATION_TEMPORAL_2D_VALIDATION.md
```

## High-resolution local equilibrium border refinement

```text
scripts/refine_fishing_line_border.py
configs/core/mesh_profiles/fishing_line_border_refinement.json
```

That local refinement uses the full temporal 2D equilibrium potential as boundary data and re-solves the electrostatic field at much higher local spatial resolution.

---

# 80. Final perspective

The most important conceptual idea is that circuit theory and electroquasistatic field simulation are not competing descriptions here. They are different levels of the same formalism.

A resistor obeys

```math
I=G\Delta V.
```

A capacitor obeys

```math
I=C\frac{d\Delta V}{dt}.
```

A spatial face in a weakly conducting dielectric obeys both:

```math
I
=
\sigma\frac{A}{\ell}\Delta V
+
\epsilon\frac{A}{\ell}
\frac{d\Delta V}{dt}.
```

Assembling every face and enforcing current conservation gives

```math
\boxed{
\mathbf C\dot{\mathbf V}
+
\mathbf G\mathbf V
=
\mathbf I(\mathbf V,t)
}
```

and in the continuum limit this becomes

```math
\boxed{
\nabla\cdot
\left(
\sigma\nabla V
+
\epsilon\frac{\partial}{\partial t}\nabla V
\right)
=0
}
```

apart from explicitly modeled source terms.

That is the formal bridge from elementary RC circuitry to the full two-dimensional, time-dependent electroquasistatic detector model.

---

## Continue with Part II

The continuation now exists as:

```text
docs/tutorials/2026_10_01_TUTORIAL_MAXWELL_2D_ELECTROQUASISTATIC_TUTORIAL.md
```

Read it after this volume. It takes the matrix equation developed here and reconstructs it from Maxwell's equations, derives the two-dimensional electroquasistatic field problem, compares finite differences, finite volumes, and FEM, explains how COMSOL would solve the corresponding problem, and then follows the numerical algorithm into the actual MRPC Python implementation.

The intended conceptual sequence is therefore:

```text
RC elements and KCL
    -> nodal RC networks
    -> C dV/dt + G V = I(V,t)
    -> distributed RC media
    -> Maxwell/EQS field theory
    -> 2D spatial discretization
    -> finite-volume canonical solver
    -> FEM/COMSOL comparison
    -> nonlinear implicit implementation and validation
```

Together, the two tutorials are meant to make the final simulation understandable from both sides: first as a dynamical RC network, and then as a discretized electromagnetic field problem.
