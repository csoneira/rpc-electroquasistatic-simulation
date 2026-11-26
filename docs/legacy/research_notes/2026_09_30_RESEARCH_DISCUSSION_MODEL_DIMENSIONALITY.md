# Discussion: dimensionality of the electrical-network model

The following exchange is preserved verbatim in a monospaced block so that the
diagrams and formulas keep their original alignment.

<pre>
USER

tutorial says the system is considered is modelled as an "electrical network". the 1d means the "vertical" direction from the first electrode to the last? or means in the directoion paeallel to the glass?

ASSISTANT

The **1D direction is parallel to the glass**, along the coordinate called \(x\). It is not the vertical direction through the detector stack.

The model therefore has two different kinds of structure:

- **Along \(x\), parallel to the glass:** each glass surface is divided into many cells. Neighboring cells are connected electrically, allowing lateral current and charge redistribution. This is the single spatial dimension that is finely discretized.
- **Along \(z\), perpendicular to the glass:** the model contains a discrete stack of nodes and circuit connections: lower and upper faces of four glass plates, separated by three gas gaps. It knows which plate, face, and gap a quantity belongs to, but \(z\) is not treated as a continuous spatial dimension.

Schematically:

```text
                         x → parallel to glass
        ──●──●──●──●──●──●──●──●──   outer glass face
z ↑       │  │  │  │  │  │  │  │
  │     ──●──●──●──●──●──●──●──●──   other glass face
  │       │  │  │  │  │  │  │  │     gas gap / spacer links
  │     ──●──●──●──●──●──●──●──●──
  │       ...
```

At every \(x\) cell, the model contains the entire vertical stack. Consequently, it can calculate:

- the voltage on both faces of every glass plate;
- the vertical field in each gas gap;
- vertical conduction through each glass plate;
- lateral conduction along the glass faces;
- how all these quantities vary with \(x\).

What it cannot calculate is continuous field curvature within an \(x\)-\(z\) plane. For example, each gas gap has only one field value at a given \(x\); it does not have several mesh points through the 0.25 mm gas thickness.

There is also no second glass-parallel coordinate \(y\). A physical circular spacer is consequently represented in the model as a strip occupying an interval of \(x\), effectively extending indefinitely in \(y\).

So the most precise description is:

> A **one-dimensional lateral distributed electrical network with a discrete multilayer stack at every lateral position**.

The current maps follow the same interpretation. Their horizontal variation is calculated along \(x\), while their appearance through the glass thickness is reconstructed from the two face chains and their through-glass connection.


USER

so indeed it is a 2d calculation, even if with a discrete, equivalent circuit, right?

ASSISTANT

Not quite. It is best described as a **1D spatial calculation with a discrete multilayer circuit at every \(x\)**—sometimes called a **quasi-2D** or **1D+stack** model.

It has two coordinates in the output:

- \(x\): genuinely spatially discretized, parallel to the glass.
- \(z\): represented only by discrete circuit layers—two nodes per glass plate and one connection per gas gap.

A genuine 2D calculation would mesh both \(x\) and \(z\), giving many points through every glass plate, gas gap, and spacer. It would solve quantities such as \(V(x,z)\), \(E_x(x,z)\), and \(E_z(x,z)\) continuously throughout that mesh. The present model does not do this.

So:

```text
Current model:       V(x, plate, face)       — 1D + discrete stack
True 2D model:       V(x, z)                 — continuous 2D mesh
True detector:       V(x, y, z)              — 3D, needed for disk spacers
```

The current model can show lateral redistribution and coupling between layers, which gives it a 2D-looking \(x\)-\(z\) representation. But the vertical interiors are circuit elements, not spatially resolved regions.

Calling it a **“reduced-order quasi-2D distributed-RC network”** would be accurate. Calling it simply a “2D field calculation” would imply more spatial resolution than it actually has.


USER

so this means that the electric field calculated along the gap has not truly been calculated along the gap, because it's simply calculated for the full gap as one element, right?

ASSISTANT

Correct. At each lateral position \(x\), every gas gap is represented by **one circuit element across its complete 0.25 mm thickness**.

The model calculates

\[
E_z(x,g)=\frac{V_{\text{upper face}}(x,g)-V_{\text{lower face}}(x,g)}
{d_{\text{gap}}}.
\]

Therefore, this is the **average vertical electric field across the entire gap**, not a spatially resolved field \(E(x,z)\) within the gap.

The present model assumes that, for a given \(x\) and gap:

- the potential varies linearly through the gas or spacer;
- \(E_z\) is uniform through that element’s thickness;
- there is no calculated lateral field \(E_x\) inside the gas;
- fringe-field curvature near spacer boundaries is unresolved;
- any field enhancement or singularity at a spacer–glass–gas corner is unresolved.

The field does genuinely vary:

- laterally with \(x\);
- from one gap to another;
- with time;
- between aligned and staggered layouts.

But it does **not** vary continuously through the thickness of an individual gas gap.

This distinction is especially important near spacers. The plotted “local field” is really:

> the local-in-\(x\), gap-averaged vertical electric field.

It should not be interpreted as the actual microscopic field immediately beside a spacer edge. Obtaining that requires at least a genuine 2D electrostatic mesh in \(x\)-\(z\), and a 3D calculation for quantitative fields around circular disk spacers.


USER

thats why, if i wanted to add a fishing line spacer, which in its profile will look like a circle, this can work with different gas and spacer sizes, taking columns, but independently, so it will not be able to calculate electric field perturbation truly in the diagonal direction, right?

ASSISTANT

Exactly.

In the present model, a fishing line would be represented by selecting lateral columns and assigning each column either:

- gas, or
- spacer dielectric.

You could approximate the circular cross-section using different spacer thicknesses across \(x\), like a staircase:

```text
                 fishing-line cross-section
                        ████
                    ████████████
                  ████████████████
──────────────────────────────────── glass
       gas        spacer columns       gas
```

But every column would still be solved independently across its local vertical element. The model would calculate approximately

\[
E_z(x)=\frac{\Delta V(x)}{d(x)}
\]

for that column, coupled to neighboring columns only through current redistribution in the glass.

It would **not** solve the genuinely two-dimensional electrostatic equation

\[
\nabla\cdot\left(\epsilon\nabla V\right)=0
\]

inside the gas–spacer region. Consequently, it would miss:

- diagonal electric-field components;
- field lines bending around the circular line;
- lateral field \(E_x\) inside the gas;
- charge polarization on the curved spacer surface;
- enhancement near the spacer–glass contact;
- the detailed transition between gas and polymer;
- corner/contact singularities.

A columnized circle could still estimate how much of each lateral position is occupied by dielectric and how the distributed-RC network responds globally. It might be useful as a qualitative effective-medium approximation, but it would not reproduce the true electric-field perturbation around the line.

For the real fishing-line field, you need a genuine 2D \(x\)-\(z\) electrostatic calculation. In that calculation:

\[
V=V(x,z),\qquad
\mathbf E=-\nabla V=
\left(-\frac{\partial V}{\partial x},
-\frac{\partial V}{\partial z}\right),
\]

so the diagonal field direction appears naturally.

Because a fishing line is approximately translationally invariant along its length, a 2D cross-section is actually a good physical model—much better justified than it is for disk spacers. A 3D model would mainly become necessary near the line ends, crossings, bends, or other nonuniformities along its length.
</pre>
