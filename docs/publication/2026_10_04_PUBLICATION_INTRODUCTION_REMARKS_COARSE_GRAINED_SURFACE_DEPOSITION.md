# Introduction remarks: coarse-grained surface deposition picture

> **Publication role:** This note is intended for the **Introduction / modelling-justification section** of a future publication. It gives an intuitive interpretation of the fast/slow timescale separation and explains why the macroscopic EQS model should be coupled to **charge deposited on material surfaces**, rather than to the internal time evolution of the avalanche.

## The "blink" picture

A useful physical picture is to think of the slow EQS solver as observing the detector at a much slower "frame rate" than the microscopic avalanche dynamics.

A microscopic event contains all of the fast physics,

\[
\text{primary ionization}
\rightarrow
\text{electron avalanche}
\rightarrow
\text{space-charge evolution}
\rightarrow
\text{electron/ion drift}
\rightarrow
\text{surface collection},
\]

but the complete microscopic carrier evolution occurs on approximately nanosecond-to-microsecond timescales, while the resistive/EQS state evolves on millisecond-to-second scales.

Therefore, at the timescale at which the macroscopic model "blinks", the avalanche development itself is effectively invisible. What remains is the species-resolved charge that has arrived on the glass and spacer surfaces.

In that coarse-grained sense,

\[
\boxed{
\text{fast microscopic avalanche dynamics}
\longrightarrow
\text{an effectively instantaneous surface-charge deposition event}
}
\]

for the slow EQS model.

An intuitive formulation is:

> **At the frame rate of the slow EQS model, an avalanche is too fast to be seen developing. The model sees only the charge that has appeared on the surfaces between one macroscopic frame and the next.**

This analogy is physically meaningful only because the **full** microscopic timescale, including the ionic tail, is still much shorter than the relevant EQS relaxation timescale. The ion-timescale analysis is therefore essential to the argument; an electron-only timescale comparison would be incomplete.

## Important caveat

The analogy does **not** mean that the avalanche is physically instantaneous, nor that its internal dynamics can be neglected.

The microscopic calculation must still resolve, as needed,

- realistic primary-ionization clusters from one incident particle;
- electron multiplication and attachment;
- avalanche space charge;
- electron transport;
- positive-ion transport;
- negative-ion transport when relevant;
- collection on glass and spacer surfaces.

The timescale separation means only that this internal microscopic history can be **integrated out before coupling to the slow solver**.

Thus the microscopic and macroscopic models have different responsibilities:

\[
\boxed{
\text{microscopic model: determine where and how much charge is deposited}
}
\]

and

\[
\boxed{
\text{macroscopic EQS model: evolve how that deposited charge accumulates, redistributes and relaxes}.
}
\]

## Current-source interpretation

For one microscopic event \(k\), let \(q_k(s)\) be the signed charge deposited at surface coordinate \(s\). At the coarse-grained level this can be represented as an impulsive boundary-current source,

\[
j_{\rm dep}(s,t)
=
q_k(s)\,\delta(t-t_k).
\]

After averaging many statistically independent microscopic events at the same frozen background field,

\[
\boxed{
\bar j_{\rm dep}(s)
=
\Phi\,\bar q_{\rm dep}(s).
}
\]

This is precisely the physical meaning of using deposited charge per unit time as a current entering the material interface.

The current is an **impressed injection source at the gas/material interface**. It should not be confused with an assumption that the deposited charge instantaneously conducts through the glass. In particular,

\[
\boxed{
j_{\rm dep}\neq \sigma E.
}
\]

The first quantity is the microscopic carrier-deposition source; the second is the passive bulk conduction response. In the EQS equation,

\[
\mathbf C\dot{\mathbf V}
+
\mathbf G\mathbf V
=
\mathbf I_{\rm dep},
\]

the capacitive term represents charge storage and the conductive term represents the subsequent resistive redistribution and relaxation.

## Connection to the deposition matrix

The preferred definition of the deposition matrix should be as a **receiving-surface charge density per incident particle**, not as the total charge accumulated in a particular receiving mesh cell.

Start from the ideal continuum response to one particle entering at an exact position \(x_0\):

\[
\kappa^{(\alpha)}(s\mid x_0;\mathbf E_{\rm bg})
=
\left\langle
\frac{dQ_{\rm dep}^{(\alpha)}}{dA_s}(s)
\;\middle|\;
\text{one incident particle at }x_0
\right\rangle .
\]

Its units are

\[
\boxed{
[\kappa]
=
\mathrm{C\,m^{-2}\,particle^{-1}}.
}
\]

For a finite incident/source column \(i\) of area \(A_i\) and a receiving surface cell \(j\) of area \(A_j^{\rm surf}\), define the discrete matrix as the average over both cells:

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
dA_0 .
}
\]

Therefore,

\[
\boxed{
[K^{(\alpha)}_{ji}]
=
\mathrm{C\,m^{-2}\,particle^{-1}}.
}
\]

The interpretation is:

> \(K^{(\alpha)}_{ji}\) is the mean surface-charge density deposited in receiving cell \(j\), by species \(\alpha\), per one incident particle whose entry point is distributed inside source column \(i\).

This normalization makes \(K\) directly comparable when the **receiving-surface mesh** is refined or changed. The receiving-cell area has been divided out, so \(K\) is not artificially smaller merely because cell \(j\) is smaller.

### The source-column area has a different role

The source-column area \(A_i\) should **not** be divided into \(K\) a second time to create a quantity "per source area." The finite width of source column \(i\) is genuine spatial coarse-graining: a wide source column means that the model has deliberately averaged over uncertainty in the particle entry position within that column.

The factor \(1/A_i\) in the definition above serves only to form this conditional average over possible entry positions. It does not change the physical units of \(K\).

For uniform sampling inside column \(i\), the microscopic Monte Carlo can estimate the same quantity directly by drawing

\[
x_0\sim U(A_i)
\]

and averaging the resulting deposition patterns.

The particle rate associated with source column \(i\) is then

\[
\boxed{
R_i=\Phi_i A_i.
}
\]

The source area therefore re-enters only when converting the per-particle deposition response into a rate.

For species \(\alpha\), the mean deposited current density in receiving cell \(j\) is

\[
\boxed{
j_j^{(\alpha)}
=
\sum_i
\Phi_i A_i K^{(\alpha)}_{ji}.
}
\]

Summing the signed species gives

\[
j_j^{\rm dep}
=
\sum_\alpha j_j^{(\alpha)}.
\]

If the discretized EQS solver works directly with total receiving-bin currents, then

\[
I_j^{(\alpha)}
=
A_j^{\rm surf}
\sum_i
\Phi_i A_i K^{(\alpha)}_{ji},
\]

followed by the usual projection/assembly of those surface-bin currents onto the nodal load vector \(\mathbf I_{\rm dep}\).

Numerically, there is therefore no requirement to construct a separate continuous \(j(s)\) field before assembly. The most direct discrete chain can be

\[
\boxed{
K
\rightarrow
I_j^{\rm dep}
\rightarrow
\mathbf I_{\rm dep}
\rightarrow
\text{EQS solve}.
}
\]

The continuum \(j_{\rm dep}(s)\) remains useful because it gives the clean physical interpretation of the source and provides a mesh-independent quantity for analysis and plotting.

### Mesh-refinement interpretation

If a source bin \(i\) is split into two sub-bins \(i_1\) and \(i_2\),

\[
A_i=A_{i_1}+A_{i_2},
\]

then for uniform flux one expects, up to discretization and Monte Carlo error,

\[
\boxed{
A_i K_{ji}
\approx
A_{i_1}K_{j i_1}
+
A_{i_2}K_{j i_2}.
}
\]

The individual \(K\) values need not be identical, because the smaller bins resolve different incident positions. The physically relevant convergence quantity is the **flux-weighted deposited current**, not equality of the conditional kernels themselves.

This is also the rationale for an adaptive source mesh: use narrow incident columns near spacers, where the deposition response changes rapidly with entry position, and wider columns farther away, where it changes slowly.

### 2D implementation caveat

The physical definition above is written for a real detector surface and therefore uses \(\mathrm{C/m^2}\). In a 2D \(x\)-\(z\) solver, the internal implementation may naturally use quantities per unit out-of-plane depth, for example \(\mathrm{C/m}\). That is only a dimensional-reduction convention. The publication-level \(K\) should remain defined as a physical surface-deposition density per incident particle, with the 2D extrusion convention handled separately in the numerical implementation.

## Why this is preferable to "charge generated per avalanche"

For the slow high-rate field problem, the most directly relevant microscopic output is not the total charge temporarily present inside the avalanche, nor the Ramo-induced readout charge. It is the **real carrier charge that ultimately crosses the gas/material boundary and is deposited on each surface**.

This naturally distinguishes

\[
K^{(e)}_{ji},
\qquad
K^{(+)}_{ji},
\qquad
K^{(-)}_{ji},
\]

and allows charge arriving on spacer surfaces to be handled on exactly the same footing as charge arriving on glass.

The traditional scalar quantity \(Q(E)\) is then recovered only as a reduced/local approximation of this richer deposition picture.

## Publication takeaway

The scale separation suggests a clean coarse-graining:

\[
\boxed{
\text{freeze }\mathbf E_{\rm bg}
\rightarrow
\text{simulate many complete microscopic events}
\rightarrow
\text{estimate surface-deposition matrix }K
\rightarrow
\text{convert }K\text{ to mean current}
\rightarrow
\text{advance slow EQS state}.
}
\]

The key conceptual sentence for the manuscript is:

> **On the timescale resolved by the EQS model, microscopic avalanches are not dynamical objects that need to be followed in time; they enter the macroscopic problem through the charge they have deposited on the material boundaries.**

This statement should always be accompanied by the quantitative electron/ion/EQS timescale comparison that validates the coarse-graining.

For the full derivation from Maxwell's equations through charge conservation, the EQS approximation, strong/weak forms, nodal assembly, and the final \(K\rightarrow\mathbf I_{\rm dep}\) coupling, see [EQS_AND_DEPOSITION_MATRIX_FORMALISM.md](./2026_10_04_PUBLICATION_EQS_AND_DEPOSITION_MATRIX_FORMALISM.md).
