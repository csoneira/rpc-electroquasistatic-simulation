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

The current is an **injection source at the boundary**. It should not be confused with an assumption that the deposited charge instantaneously conducts through the glass. In the EQS equation,

\[
\mathbf C\dot{\mathbf V}
+
\mathbf G\mathbf V
=
\mathbf I_{\rm dep},
\]

the capacitive term represents charge storage and the conductive term represents the subsequent resistive redistribution and relaxation.

## Connection to the deposition matrix

For incident-particle column \(i\), receiving surface cell \(j\), and carrier species \(\alpha\),

\[
\boxed{
K^{(\alpha)}_{ji}
=
\left\langle
Q^{(\alpha)}_j
\mid
\text{incident particle through column }i,
\mathbf E_{\rm bg}
\right\rangle.
}
\]

At a fixed frozen background field, many microscopic events are simulated for each incident column in order to estimate the ensemble-averaged deposition matrix.

The matrix is then converted to current through the incident rate. If \(R_i=\Phi_i A_i\) is the particle rate associated with incident column \(i\),

\[
I_j^{(\alpha)}
=
\sum_i
R_i K^{(\alpha)}_{ji},
\]

and the corresponding surface current density is obtained by division by the receiving surface area.

The slow EQS model therefore never needs to see avalanches "in flight." It receives only their statistically averaged, spatially resolved surface-deposition current.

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
