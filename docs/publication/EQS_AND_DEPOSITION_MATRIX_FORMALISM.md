# EQS and deposition-matrix formalism

> **Purpose:** Collect the clean mathematical chain from Maxwell's equations to the discretized nodal EQS system, and then connect that system to the microscopic species-resolved deposition matrix \(K\). This is intended as the canonical formalism note for the high-rate coupling discussed in this project.

## 1. Full Maxwell equations

In differential form,

\[
\boxed{\nabla\cdot\mathbf D=\rho_f}
\]

\[
\boxed{\nabla\cdot\mathbf B=0}
\]

\[
\boxed{\nabla\times\mathbf E=-\frac{\partial\mathbf B}{\partial t}}
\]

\[
\boxed{
\nabla\times\mathbf H
=
\mathbf J_f
+
\frac{\partial\mathbf D}{\partial t}.
}
\]

Here \(\rho_f\) and \(\mathbf J_f\) denote free charge and free current. For the passive materials in the present detector model, the constitutive relations are taken as

\[
\boxed{\mathbf D=\epsilon(\mathbf r)\mathbf E}
\]

and

\[
\boxed{\mathbf J_{\rm cond}=\sigma(\mathbf r)\mathbf E.}
\]

The material parameters are piecewise defined over gas, glass, spacer, and any other modeled material.

## 2. Charge conservation follows from Maxwell

The continuity equation is not inserted as an additional phenomenological assumption. It follows directly from Ampère-Maxwell plus Gauss's law.

Take the divergence of

\[
\nabla\times\mathbf H
=
\mathbf J_f+\frac{\partial\mathbf D}{\partial t}.
\]

Using

\[
\nabla\cdot(\nabla\times\mathbf H)=0,
\]

one obtains

\[
0
=
\nabla\cdot\mathbf J_f
+
\frac{\partial}{\partial t}
(\nabla\cdot\mathbf D).
\]

Gauss's law gives

\[
\nabla\cdot\mathbf D=\rho_f,
\]

therefore

\[
\boxed{
\frac{\partial\rho_f}{\partial t}
+
\nabla\cdot\mathbf J_f
=
0.
}
\]

Integrating over an arbitrary volume \(\Omega\) and applying the divergence theorem gives

\[
\boxed{
\frac{d}{dt}\int_\Omega\rho_f\,d\Omega
=
-
\oint_{\partial\Omega}
\mathbf J_f\cdot\mathbf n\,d\Gamma.
}
\]

Thus an imbalance of current through a region changes the free charge stored in that region.

An equivalent and particularly convenient Maxwell form is obtained by defining

\[
\mathbf J_{\rm tot}
=
\mathbf J_f+\frac{\partial\mathbf D}{\partial t}.
\]

Ampère-Maxwell then implies

\[
\boxed{
\nabla\cdot\mathbf J_{\rm tot}=0.
}
\]

The displacement-current term is therefore the Maxwell representation of changing electric charge/field storage in the current balance.

## 3. Electroquasistatic approximation

The detector is treated in the electroquasistatic regime. Inductive and electromagnetic-wave effects are neglected, so Faraday's law is approximated as

\[
\nabla\times\mathbf E
=
-\frac{\partial\mathbf B}{\partial t}
\simeq 0.
\]

Hence the electric field can be represented by a scalar potential,

\[
\boxed{
\mathbf E=-\nabla V.
}
\]

A crucial point is that **EQS does not mean dropping the displacement current**. The term

\[
\frac{\partial\mathbf D}{\partial t}
\]

is retained. What is neglected is the inductive curl of \(\mathbf E\) associated with \(\partial_t\mathbf B\).

For passive bulk material,

\[
\mathbf J_f=\mathbf J_{\rm cond}
=
\sigma\mathbf E,
\]

and

\[
\frac{\partial\mathbf D}{\partial t}
=
\epsilon\frac{\partial\mathbf E}{\partial t}
\]

for time-independent \(\epsilon\).

Therefore,

\[
\nabla\cdot
\left(
\sigma\mathbf E
+
\epsilon\frac{\partial\mathbf E}{\partial t}
\right)
=0.
\]

Substituting \(\mathbf E=-\nabla V\),

\[
\nabla\cdot
\left(
-\sigma\nabla V
-
\epsilon\nabla\dot V
\right)=0,
\]

so the passive bulk equation can be written as

\[
\boxed{
\nabla\cdot
\left[
\sigma(\mathbf r)\nabla V
+
\epsilon(\mathbf r)\nabla\dot V
\right]
=0.
}
\]

This is the continuum EQS equation used as the physical basis of the slow detector model.

## 4. Boundary conditions and material interfaces

The present detector has prescribed-potential boundaries at the external electrodes,

\[
V=V_{\rm bottom}
\]

and

\[
V=V_{\rm top},
\]

with lateral insulating boundaries represented by vanishing normal EQS current,

\[
\mathbf n\cdot
\left(
\sigma\mathbf E
+
\epsilon\frac{\partial\mathbf E}{\partial t}
\right)=0.
\]

At an ordinary internal interface with no impressed deposition source, the appropriate normal total-current balance is continuous.

When microscopic avalanche carriers deposit charge on an internal gas/material interface, that deposition is an **impressed interface current source**. It is not a modification of the bulk conductivity.

Let

\[
j_{\rm dep}
=
\frac{dQ_{\rm dep}}{dA\,dt}
\]

be the signed deposited current density. If an explicit surface-charge density \(\sigma_s\) were introduced, its local conservation law would be schematically

\[
\boxed{
\frac{\partial\sigma_s}{\partial t}
=
j_{\rm dep}
-
\mathbf n\cdot\mathbf J_{\rm bulk}
-
\nabla_s\cdot\mathbf K_s,
}
\]

where \(\mathbf K_s\) would represent any explicit tangential surface current.

Equivalently, using the Maxwell jump condition

\[
\mathbf n\cdot(\mathbf D_2-\mathbf D_1)=\sigma_s,
\]

the deposition source can be represented as a jump in the normal passive EQS current across the internal interface. The exact sign depends on the chosen interface normal and charge-sign convention; the physical statement is that the arriving microscopic carrier current is the source feeding the macroscopic electrical system.

Therefore,

\[
\boxed{
j_{\rm dep}\neq \sigma E.
}
\]

The two objects have different meanings:

- \(j_{\rm dep}\): externally injected current due to microscopic carrier arrival;
- \(\sigma E\): passive constitutive conduction response of the material.

The slow Maxwell system then decides how injected charge is divided between electric-field storage and subsequent conductive redistribution.

## 5. Strong form and weak form

The pointwise PDE

\[
\nabla\cdot
\left[
\sigma\nabla V
+
\epsilon\nabla\dot V
\right]=0
\]

is the **strong form** in passive bulk regions.

Define

\[
\mathbf F
=
\sigma\nabla V+\epsilon\nabla\dot V.
\]

For a test function \(w\), multiply the PDE by \(w\) and integrate,

\[
\int_\Omega
w\,\nabla\cdot\mathbf F\,d\Omega=0.
\]

Integration by parts gives

\[
\int_\Omega
\nabla w\cdot\mathbf F\,d\Omega
=
\oint_{\partial\Omega}
w\,\mathbf F\cdot\mathbf n\,d\Gamma,
\]

with additional internal-interface contributions when the domain is partitioned by material interfaces carrying impressed deposition current.

This integral statement is called the **weak form** because it requires less pointwise differentiability than the strong form. In particular, after integration by parts the volume integrals contain first spatial derivatives of \(V\), rather than requiring the second-order divergence operator to be well behaved pointwise. This is useful when \(\epsilon\) and \(\sigma\) jump between gas, glass, and spacer.

For an interface carrying deposited current, the corresponding weak-form source contribution has the form

\[
\boxed{
I_{{\rm dep},a}
=
\int_{\Gamma_{\rm dep}}
N_a\,j_{\rm dep}\,d\Gamma
}
\]

up to the chosen sign convention.

Thus the interface current source naturally becomes a current on the right-hand side of the discretized equations.

## 6. From the weak form to a nodal matrix equation

Using nodal basis functions,

\[
\boxed{
V(\mathbf r,t)
\approx
\sum_b N_b(\mathbf r)V_b(t).
}
\]

Then

\[
\nabla V
=
\sum_b\nabla N_b\,V_b,
\]

and

\[
\nabla\dot V
=
\sum_b\nabla N_b\,\dot V_b.
\]

Choosing the test functions \(w=N_a\) gives the Galerkin nodal equations

\[
\sum_b
\left[
\int_\Omega
\epsilon
\nabla N_a\cdot\nabla N_b\,d\Omega
\right]\dot V_b
+
\sum_b
\left[
\int_\Omega
\sigma
\nabla N_a\cdot\nabla N_b\,d\Omega
\right]V_b
=
I_{{\rm dep},a}.
\]

Define

\[
\boxed{
C_{ab}
=
\int_\Omega
\epsilon
\nabla N_a\cdot\nabla N_b\,d\Omega
}
\]

and

\[
\boxed{
G_{ab}
=
\int_\Omega
\sigma
\nabla N_a\cdot\nabla N_b\,d\Omega.
}
\]

The global system is therefore

\[
\boxed{
\mathbf C\dot{\mathbf V}
+
\mathbf G\mathbf V
=
\mathbf I_{\rm dep}.
}
\]

Each row is a discrete current balance for one nodal degree of freedom.

The interpretation is

\[
\boxed{
\underbrace{\mathbf C\dot{\mathbf V}}_{\text{storage / displacement contribution}}
+
\underbrace{\mathbf G\mathbf V}_{\text{bulk conduction / relaxation}}
=
\underbrace{\mathbf I_{\rm dep}}_{\text{microscopic deposited-current source}}.
}
\]

Dimensionally, in a full 3D formulation,

\[
[\mathbf C]={\rm F},
\qquad
[\mathbf G]={\rm S},
\qquad
[\mathbf I_{\rm dep}]={\rm A},
\]

so both terms on the left have units of amperes.

### Prescribed-voltage nodes

The compact equation

\[
\mathbf C\dot{\mathbf V}
+
\mathbf G\mathbf V
=
\mathbf I_{\rm dep}
\]

is most transparent before eliminating prescribed-potential degrees of freedom. In the actual detector, the external electrodes are Dirichlet nodes with known voltage.

If the unknown/free nodes are denoted by \(f\) and prescribed nodes by \(d\), partitioning the matrices gives

\[
\mathbf C_{ff}\dot{\mathbf V}_f
+
\mathbf C_{fd}\dot{\mathbf V}_d
+
\mathbf G_{ff}\mathbf V_f
+
\mathbf G_{fd}\mathbf V_d
=
\mathbf I_{{\rm dep},f}.
\]

Therefore the reduced system solved for the free degrees of freedom is

\[
\boxed{
\mathbf C_{ff}\dot{\mathbf V}_f
+
\mathbf G_{ff}\mathbf V_f
=
\mathbf I_{{\rm dep},f}
-
\mathbf C_{fd}\dot{\mathbf V}_d
-
\mathbf G_{fd}\mathbf V_d.
}
\]

For fixed DC electrode voltages,

\[
\dot{\mathbf V}_d=0,
\]

so the prescribed-HV contribution is a known term on the right-hand side. Thus the familiar compact notation should be understood either as the full constrained nodal balance or as the reduced free-node system with known boundary-voltage terms already incorporated into its right-hand side.

### Implementation caveat

The derivation above is specifically a weak-form/Galerkin route to the nodal equation. The current production implementation is a nodal/distributed-network formulation. If its matrices are assembled directly from link capacitances and conductances rather than from explicit basis-function integrals, it should not automatically be described as a finite-element implementation.

The important point is that both routes produce the same physical algebraic structure,

\[
\mathbf C\dot{\mathbf V}+\mathbf G\mathbf V=\mathbf I_{\rm dep},
\]

with \(\mathbf C\) representing distributed dielectric storage and \(\mathbf G\) distributed Ohmic relaxation.

## 7. Distributed-RC interpretation

For two neighboring degrees of freedom \(a\) and \(b\), a local link can be understood schematically as

\[
I_{ab}^{\rm cond}
=
g_{ab}(V_a-V_b)
\]

and

\[
I_{ab}^{\rm cap}
=
c_{ab}(\dot V_a-\dot V_b).
\]

Kirchhoff current balance at each node gives

\[
\sum_b
g_{ab}(V_a-V_b)
+
\sum_b
c_{ab}(\dot V_a-\dot V_b)
=
I_{{\rm dep},a}.
\]

Assembling all nodes again yields

\[
\mathbf C\dot{\mathbf V}
+
\mathbf G\mathbf V
=
\mathbf I_{\rm dep}.
\]

Thus the continuum EQS PDE and the distributed RC-network interpretation are two representations of the same current-conservation physics.

## 8. Why the microscopic coupling should be through deposited charge

At the slow EQS timescale, one microscopic event contains

\[
\text{primary ionization}
\rightarrow
\text{electron avalanche}
\rightarrow
\text{avalanche space charge}
\rightarrow
\text{electron/ion transport}
\rightarrow
\text{surface collection}.
\]

The complete microscopic event is much faster than the relevant resistive/EQS evolution. The slow model therefore need not follow an avalanche while it is in flight. It needs the real charge that has crossed the gas/material boundaries.

The preferred microscopic outputs are consequently the signed, species-resolved deposits on glass and spacer surfaces,

\[
e^-,
\qquad
{\rm positive\ ions},
\qquad
{\rm negative\ ions}
\]

when relevant.

This is distinct from the total instantaneous charge inside an avalanche and from Ramo/weighting-field induced readout charge.

## 9. Continuum deposition kernel and discrete deposition matrix

For one incident particle entering at an exact position \(x_0\), define the continuum deposition kernel

\[
\boxed{
\kappa^{(\alpha)}(s\mid x_0;\mathbf E_{\rm bg})
=
\left\langle
\frac{dQ_{\rm dep}^{(\alpha)}}{dA_s}(s)
\;\middle|\;
x_0,\mathbf E_{\rm bg}
\right\rangle.
}
\]

Its physical units are

\[
\boxed{
[\kappa]
=
{\rm C\,m^{-2}\,particle^{-1}}.
}
\]

For finite source column \(i\), area \(A_i\), and finite receiving surface bin \(j\), area \(A_j^{\rm surf}\), define

\[
\boxed{
K^{(\alpha)}_{ji}
=
\frac{1}{A_i}
\int_{A_i}
\left[
\frac{1}{A_j^{\rm surf}}
\int_{A_j^{\rm surf}}
\kappa^{(\alpha)}(s\mid x_0;\mathbf E_{\rm bg})\,dA_s
\right]
dA_0.
}
\]

Therefore,

\[
\boxed{
[K^{(\alpha)}_{ji}]
=
{\rm C\,m^{-2}\,particle^{-1}}.
}
\]

The interpretation is:

> \(K^{(\alpha)}_{ji}\) is the mean surface-charge density deposited in receiving bin \(j\), by species \(\alpha\), per one incident particle whose entry point is distributed within source column \(i\).

The receiving-bin area is divided out so that \(K\) is not artificially changed merely by refining the receiver mesh.

The source-bin area has a different role. The factor \(1/A_i\) above forms the average over possible incident positions inside the source bin. The finite width of source column \(i\) is genuine spatial coarse-graining; it should not be normalized away by defining an additional "per source area" quantity.

## 10. From \(K\) to deposited current

If the incident flux in source column \(i\) is

\[
\Phi_i
\]

with units

\[
{\rm particles\,m^{-2}\,s^{-1}},
\]

then its particle rate is

\[
\boxed{
R_i=\Phi_iA_i.
}
\]

The species-resolved deposited current density in receiving bin \(j\) is

\[
\boxed{
j_j^{(\alpha)}
=
\sum_i
\Phi_iA_iK^{(\alpha)}_{ji}.
}
\]

The units are

\[
\frac{\rm particle}{m^2\,s}
\,
m^2
\,
\frac{\rm C}{m^2\,particle}
=
\frac{\rm A}{m^2}.
\]

The total current entering receiving bin \(j\) is

\[
\boxed{
I_j^{(\alpha)}
=
A_j^{\rm surf}
\sum_i
\Phi_iA_iK^{(\alpha)}_{ji}.
}
\]

After summing signed species,

\[
I_j^{\rm dep}
=
\sum_\alpha I_j^{(\alpha)},
\]

the receiving-bin currents are projected/assembled onto the EQS nodal degrees of freedom to form

\[
\boxed{\mathbf I_{\rm dep}}.
\]

### A continuous \(j\) field is not numerically mandatory

If the coupling is already discretized consistently, there is no need to explicitly construct a continuous \(j_{\rm dep}(s)\) array as an intermediate numerical object.

The direct computational chain can be

\[
\boxed{
K
\rightarrow
\{I_j^{\rm dep}\}
\rightarrow
\mathbf I_{\rm dep}
\rightarrow
\mathbf C\dot{\mathbf V}
+
\mathbf G\mathbf V.
}
\]

The continuum current density remains valuable because it gives the clean physical interpretation

\[
j_{\rm dep}=\frac{dQ}{dA\,dt}
\]

and is a natural mesh-independent quantity for analysis.

## 11. Microscopic meaning of one source column

The microscopic unit should be **one incident particle crossing one gas column**, not an artificial collection of independent seed points.

For one event in source column \(i\):

1. Freeze the current macroscopic background field,
   \[
   \mathbf E_{\rm bg}^{\,n}(\mathbf r)=-\nabla V(\mathbf r,t_n).
   \]

2. Generate realistic primary-ionization clusters along the full particle track,
   \[
   \{(x_k,z_k,n_k)\}_{\rm primary}.
   \]

3. Evolve all primary clusters from that incident particle together, including their common avalanche space-charge field,
   \[
   \mathbf E_{\rm micro}
   =
   \mathbf E_{\rm bg}^{\,n}
   +
   \mathbf E_{\rm SC}.
   \]

4. Follow the relevant electron, positive-ion, and negative-ion populations through their physically relevant transport/collection stage.

5. Record the signed charge actually terminating on every glass/spacer receiving surface bin.

6. Repeat many events to estimate the ensemble average defining the corresponding column of \(K\).

The endpoint information required from a microscopic simulation is essentially

\[
(\alpha,q,x_{\rm end},y_{\rm end},z_{\rm end},t_{\rm end},{\rm boundaryID}).
\]

The EQS coupling uses actual carrier deposition, not weighting-field induced signal.

## 12. Slow/fast operator splitting

The intended high-rate architecture is

\[
\boxed{
\text{freeze }\mathbf E
\rightarrow
\text{simulate many complete microscopic events}
\rightarrow
\text{estimate }K[\mathbf E]
\rightarrow
\text{convert }K\text{ to mean deposited current}
\rightarrow
\text{advance EQS}
\rightarrow
\text{new }\mathbf E.
}
\]

The EQS state is **not** updated after each microscopic avalanche in the mean high-rate model.

One slow EQS update represents the accumulated statistical effect of many independent microscopic events evaluated at a frozen background field.

The underlying hypothesis is justified by the hierarchy

\[
\tau_e
<
\tau_i
\ll
\Delta t_{\rm local}
<
\tau_{\rm EQS},
\]

over the target operating regime. The microscopic event must include the ionic tail sufficiently to determine physically relevant surface deposition; the slow field remains frozen during that event.

## 13. Relation to the old local \(q(E)\) closure

The present scalar/local closure is recovered as a limiting approximation of the deposition matrix.

If each incident particle deposits only locally and the spatial/species structure is collapsed,

\[
K_{ji}
\propto
q(E_i)\delta_{ji}.
\]

With the present area-density convention, for matching source/receiver cells this becomes schematically

\[
\boxed{
K_{ji}
\rightarrow
\frac{q_{\rm dep}(E_i)}{A_j^{\rm surf}}\delta_{ji}.
}
\]

Then

\[
I_j^{\rm dep}
=
A_j^{\rm surf}
\Phi_jA_j
\frac{q_{\rm dep}(E_j)}{A_j^{\rm surf}},
\]

which reduces to the familiar local rate-times-charge expression.

Thus

\[
\boxed{
q(E)
\text{ is not discarded; it is the local diagonal limit of }K.
}
\]

The progression is

\[
\boxed{
q(E)\delta_{ji}
\rightarrow
\text{finite-spread toy }K
\rightarrow
\text{microscopic species-resolved }K[\mathbf E].
}
\]

## 14. Source and receiver mesh refinement

The source and receiver discretizations play different roles and need not be identical.

The receiver mesh determines how finely the deposited surface distribution is represented. Because \(K\) is expressed as charge density per incident particle, changing the receiver-bin size should converge toward the same underlying surface-density field.

The source mesh determines how finely dependence on incident position is resolved. A coarse source column intentionally averages over a wider range of entry positions.

If source bin \(i\) is split into \(i_1\) and \(i_2\),

\[
A_i=A_{i_1}+A_{i_2},
\]

then under uniform flux a useful convergence relation is

\[
\boxed{
A_iK_{ji}
\approx
A_{i_1}K_{j i_1}
+
A_{i_2}K_{j i_2},
}
\]

up to Monte Carlo and discretization error.

The individual conditional kernels need not be equal after source refinement. The physically relevant quantity that should converge is the flux-weighted deposited current.

This motivates an adaptive source mesh:

\[
\boxed{
\text{fine near spacers, coarse far from spacers}.
}
\]

Far from spacer perturbations, approximate translational invariance may permit reuse of a bulk kernel,

\[
K^{(\alpha)}_{ji}
\approx
K_{\rm bulk}^{(\alpha)}(x_j-x_i),
\]

while source columns near spacers require explicit microscopic calculation.

## 15. 2D numerical convention

The physical detector-surface definition of \(K\) uses

\[
{\rm C/m^2/particle}.
\]

A 2D \(x\)-\(z\) solver may internally work per unit out-of-plane depth, producing quantities such as \({\rm C/m}\), \({\rm A/m}\), or corresponding per-depth matrix coefficients.

That is a dimensional-reduction convention and should be kept separate from the physical definition of the deposition kernel.

## 16. Final architecture

The full coupled model can be summarized as

\[
\boxed{
\mathbf V^{(n)}
\rightarrow
\mathbf E_{\rm bg}^{(n)}
\rightarrow
K[\mathbf E_{\rm bg}^{(n)}]
\rightarrow
\mathbf I_{\rm dep}^{(n)}
\rightarrow
\mathbf C\dot{\mathbf V}
+
\mathbf G\mathbf V
=
\mathbf I_{\rm dep}^{(n)}
\rightarrow
\mathbf V^{(n+1)}.
}
\]

The division of responsibilities is clean:

\[
\boxed{
\text{Maxwell + passive material properties}
\longrightarrow
\mathbf C,\mathbf G
}
\]

and

\[
\boxed{
\text{microscopic avalanche/transport physics}
\longrightarrow
K
\longrightarrow
\mathbf I_{\rm dep}.
}
\]

This is the central formalism of the proposed high-rate model.
