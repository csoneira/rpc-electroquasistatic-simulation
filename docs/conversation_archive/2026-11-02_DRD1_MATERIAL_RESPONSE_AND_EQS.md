# DRD1 material-response discussion and implications for the EQS model — 2026-11-02

## Highlights

- The current production model already has the correct **distributed electroquasistatic structure** for surface-charge redistribution:
  \[
  C\dot V + GV = I_{\rm dep}(V).
  \]
  Here, `G` comes from conductive response and `C` from dielectric response.
- The model is **not intended to simulate readout-signal induction**. Its purpose is to determine how avalanche-deposited charge on the gas-facing interfaces modifies and redistributes the potentials and gas electric field.
- A physical avalanche deposits charge on an **ns timescale**, even though the present high-rate simulation replaces the stochastic pulse train by an average source scale
  \[
  j_0=\Phi\langle q\rangle.
  \]
- The `frequency` discussed in Carlos Pecharromán's DRD1 Materials Workshop talk is **not the particle flux** in Hz/cm². It is the Fourier frequency associated with temporal variations of electric field, voltage, current, polarization, etc.
- A constant-`G`, constant-`C` EQS model already has a frequency response. For a harmonic component,
  \[
  Y(\omega)=G+i\omega C.
  \]
  The possible missing physics is not “frequency” itself, but **intrinsic material dispersion**, i.e. conductivity/permittivity that depend on timescale or frequency.
- For the present physics question, a more natural object than a terminal impedance is the **charge-relaxation spectrum** obtained from
  \[
  Gv_k=\lambda_kCv_k,\qquad \tau_k=1/\lambda_k.
  \]
- The most useful next step is therefore to determine the relaxation timescales that the present MRPC geometry probes, and then compare them with measured impedance-spectroscopy data for the actual electrode glass. Only if the material properties vary significantly over those relevant timescales is a dispersive constitutive model clearly required.
- If the ns deposition itself must be resolved, the high-frequency material response may matter even though signal induction is still outside the scope of the calculation. If the deposited surface charge is imposed as a known initial/interface charge, the ns deposition process can instead be treated as external input and the EQS solver can focus on the subsequent redistribution.

---

## 1. Context: DRD1 Materials Workshop

This discussion followed the **1st DRD1 Materials Workshop, 30 October 2026**.

Two talks were identified as especially relevant to the present MRPC/CBM work:

1. **Carlos Pecharromán — “Materials Design of Resistive Plates: Consideration of the Time Scales of the Physical Process and Conduction Mechanism”**
   - explicitly discusses high-rate timing RPCs and cites the CBM requirement of order 20 kHz/cm²;
   - emphasizes that electrode response depends on time/frequency scale;
   - advocates broadband impedance characterization;
   - discusses glasses and ceramic composites whose conductivity and capacitance are not necessarily adequately described by one DC resistivity plus one constant permittivity.

2. **Luca Quaglia — “Overview of analytical techniques for RPC material diagnostics”**
   - connects bulk/surface resistivity, surface defects, ageing and detector performance;
   - shows that measured 3D topography of electrode defects can be used as input for electric-field modelling;
   - is directly relevant to the existing spacer-geometry work in this repository.

The Pecharromán talk motivated the more detailed question recorded here: **can the present `G`/`C` EQS formulation represent a material whose electrical response depends on timescale?**

---

## 2. What the current model is actually solving

The current distributed nodal EQS model is

\[
\boxed{C\dot V+GV=I_{\rm dep}(V)}.
\]

At continuum level the corresponding passive equation is

\[
\nabla\cdot\left[
\sigma(\mathbf r)\nabla V
+\epsilon(\mathbf r)\nabla\dot V
\right]=0
\]

away from the impressed deposition interfaces, with

\[
\mathbf E=-\nabla V.
\]

Interpretation:

- `G` is the assembled **conductance matrix**, determined by geometry and conductivity;
- `C` is the assembled **capacitance matrix**, determined by geometry and permittivity;
- `V` is the nodal potential field;
- `I_dep(V)` is the internal gas-facing deposition source, including the field-dependent avalanche closure.

The present model therefore already contains both conductive current and displacement current. It is not a purely static resistor network.

The current production source scale is based on

\[
j_0=\Phi\langle q_{\rm dep}\rangle,
\]

with the local source modified by the field-dependent charge/deposition closure.

---

## 3. What “frequency” means here

The frequency in impedance spectroscopy is the Fourier frequency of **temporal electromagnetic variation**:

\[
V(t),\quad E(t),\quad J(t),\quad I(t),\quad D(t).
\]

For a harmonic component,

\[
V(t)=\Re\{\widetilde V e^{i\omega t}\},
\]

so

\[
\dot V\rightarrow i\omega\widetilde V.
\]

This frequency is conceptually different from the particle flux

\[
\Phi\quad [\mathrm{Hz/cm^2}].
\]

The two quantities happen to contain inverse seconds, but they describe different things:

- `Phi`: statistical arrival rate of particles/avalanches per area;
- `omega` or `f`: temporal Fourier component of voltage/current/field/polarization response.

Therefore it is generally **incorrect** to set

\[
f=\Phi
\]

or, for example, to interpret 10 kHz/cm² irradiation as meaning that the material should simply be evaluated at 10 kHz.

---

## 4. Does the present model already have an impedance/frequency response?

Yes, in the linearized passive sense.

Start from

\[
C\dot V+GV=I(t).
\]

For one harmonic component,

\[
V(t)=\widetilde V e^{i\omega t},
\]

and therefore

\[
(G+i\omega C)\widetilde V=\widetilde I.
\]

The matrix

\[
\boxed{Y(\omega)=G+i\omega C}
\]

is an admittance operator for the discretized system.

Formally,

\[
\widetilde V=Y^{-1}(\omega)\widetilde I.
\]

However, this does **not** mean that the detector has one unique scalar impedance

\[
Z=V/I.
\]

The model is distributed and has many nodes and internal current injections. A scalar terminal impedance can only be defined after specifying a port, for example a perturbation of the HV terminal and the corresponding terminal current. Such a quantity would not necessarily be the physically relevant object for the present surface-charge-redistribution problem.

Also, in the actual nonlinear transient solver one cannot simply replace

\[
\dot V\rightarrow i\omega V
\]

because the simulated `V(t)` is not assumed to be a single sinusoid, and `I_dep(V)` is nonlinear. The harmonic expression is exact only for a linear harmonic problem, or as a small-signal linearization around an operating point.

---

## 5. Relation between impedance, conductance and capacitance

For a simple parallel resistor-capacitor element,

\[
I_R=GV,
\]

\[
I_C=C\frac{dV}{dt}.
\]

Hence

\[
I=GV+C\dot V.
\]

For a harmonic excitation,

\[
I=(G+i\omega C)V.
\]

Therefore

\[
Y(\omega)=G+i\omega C,
\]

and for the scalar two-terminal case,

\[
Z(\omega)=\frac{1}{G+i\omega C}.
\]

Thus **constant `G` and `C` already generate a frequency-dependent impedance**.

The key distinction introduced by Pecharromán is stronger:

\[
G\rightarrow G(\omega),
\qquad
C\rightarrow C(\omega),
\]

or more fundamentally

\[
\sigma\rightarrow\sigma(\omega),
\qquad
\epsilon\rightarrow\epsilon(\omega).
\]

That is intrinsic material dispersion.

---

## 6. Continuum interpretation

The present constitutive law is effectively

\[
\mathbf J_c=\sigma\mathbf E,
\]

\[
\mathbf D=\epsilon\mathbf E,
\]

with material parameters treated as instantaneous constants.

The total EQS current density is therefore

\[
\mathbf J_{\rm EQS}
=\sigma\mathbf E
+\frac{\partial}{\partial t}(\epsilon\mathbf E).
\]

For a harmonic component this becomes

\[
\widetilde{\mathbf J}_{\rm EQS}
=(\sigma+i\omega\epsilon)\widetilde{\mathbf E}.
\]

So the continuum analogue of

\[
Y(\omega)=G+i\omega C
\]

is

\[
\gamma(\omega)=\sigma+i\omega\epsilon,
\]

often called complex admittivity.

A dispersive material generalizes this to something like

\[
\gamma(\omega)=\sigma(\omega)+i\omega\epsilon(\omega).
\]

The EQS approximation itself does not have to be abandoned merely because the material is dispersive. What changes first is the **constitutive law**, not charge conservation or the basic EQS field formulation.

In the time domain, a genuinely dispersive material has memory. Instead of an instantaneous law such as

\[
D(t)=\epsilon E(t),
\]

one has a convolution-type response

\[
D(t)=\int_{-\infty}^{t}\epsilon(t-t')E(t')\,dt'.
\]

Equivalent time-domain formulations can introduce internal polarization/relaxation state variables rather than performing a Fourier-domain solve.

---

## 7. The purpose of this repository is charge redistribution, not signal induction

A crucial clarification from this discussion is that the current EQS solver is **not being used to simulate induced readout signals**.

Its intended chain is

\[
\boxed{
\text{avalanche charge deposited at gas-facing interface}
\rightarrow
\text{electrode charge redistribution}
\rightarrow
V(x,z,t)
\rightarrow
E_{\rm gas}(x,t)
}
\]

The question is therefore how the resistive electrodes recover and how the field is modified under repeated/high-rate charge deposition.

This means that a terminal impedance seen by readout electronics is not the primary quantity of interest.

---

## 8. But the actual charge deposition is still ns-scale

Although the present high-rate model uses an averaged deposition source, the physical avalanche itself deposits charge on a fast, approximately ns timescale.

For a single explicit avalanche pulse, the same EQS structure could be written as

\[
C\dot V+GV=I_{\rm av}(t),
\]

where `I_av(t)` is a short pulse.

Integrating across a sufficiently short deposition interval gives

\[
\int_{t^-}^{t^+}C\dot V\,dt
+
\int_{t^-}^{t^+}GV\,dt
=
\int_{t^-}^{t^+}I_{\rm av}(t)\,dt.
\]

If the conductive redistribution during the pulse is negligible because the pulse is much shorter than the relevant resistive relaxation time,

\[
\boxed{C\Delta V\simeq Q_{\rm dep}.}
\]

After the deposition,

\[
C\dot V+GV=0
\]

for passive relaxation until the next deposition event.

This gives a useful conceptual separation:

### A. Fast deposition

\[
I_{\rm av}(t)\rightarrow Q_{\rm surface}
\]

on ns-like timescales.

### B. Surface-charge redistribution and field recovery

\[
Q_{\rm surface}(t_0)
\rightarrow V(x,z,t)
\rightarrow E_{\rm gas}(x,t).
\]

### C. Sustained high-rate equilibrium

With an averaged source and at steady state,

\[
\dot V=0,
\]

so approximately

\[
GV=I_{\rm dep}(V).
\]

In this regime `G` governs the long-time ability to evacuate deposited charge, while `C` mainly governs how the system approaches the stationary state.

---

## 9. Current high-rate coarse graining

The production high-rate model does not currently simulate a stochastic pulse train such as

```text
pulse      pulse          pulse
  |          |              |
--+----------+--------------+-------- time
```

Instead, it uses the average deposition-current scale

\[
\boxed{j_0=\Phi\langle q\rangle}
\]

with local field-dependent feedback.

This is a deliberate coarse graining intended to predict the mean field under sustained irradiation.

Therefore the present model mainly addresses **event-to-event recovery and long-time field depression**, not the detailed GHz electrical response of each individual avalanche.

However, the fact that the physical deposition is ns-scale means that high-frequency material response can become relevant if the objective is extended from

> assume a known deposited interface charge and calculate redistribution

into

> calculate the immediate interface voltage/charge state produced by the finite-duration avalanche pulse itself.

That extension still does not require modelling signal induction; it only requires resolving the fast material response during deposition.

---

## 10. The more natural quantity for the current problem: relaxation modes

For the present redistribution problem, consider the passive post-deposition equation

\[
C\dot V+GV=0.
\]

Assume one relaxation mode

\[
V(t)=v e^{-\lambda t}.
\]

Then

\[
-GCv? 
\]

More explicitly,

\[
-\lambda Cv+Gv=0,
\]

hence

\[
\boxed{Gv=\lambda Cv.}
\]

This is a generalized eigenvalue problem.

For every mode,

\[
\boxed{\tau_k=\frac{1}{\lambda_k}}
\]

is a characteristic charge-redistribution time.

An associated frequency scale can be defined as

\[
\omega_k\sim\frac{1}{\tau_k},
\]

or

\[
f_k\sim\frac{1}{2\pi\tau_k}.
\]

This associated frequency does **not** mean that a sinusoidal current at `f_k` physically flows during the transient. It means that impedance spectroscopy would probe the same relaxation mechanism around that characteristic frequency scale.

This relaxation spectrum is probably a more useful bridge between the present transient simulation and Pecharromán's broadband impedance measurements than trying to define one scalar detector impedance.

---

## 11. Two different kinds of frequency dependence

It is essential not to conflate these.

### 11.1 Frequency dependence already produced by constant `G` and `C`

Even with

\[
G=\text{constant},\qquad C=\text{constant},
\]

the detector has nontrivial relaxation times and a frequency response because of the coupled distributed RC dynamics.

This part is already present in the repository.

### 11.2 Intrinsic frequency dependence of the electrode material

A real material may additionally have

\[
\sigma=\sigma(\omega),
\qquad
\epsilon=\epsilon(\omega),
\]

because of, for example,

- ionic/electronic conduction mechanisms;
- grain interiors and grain boundaries;
- electrode blocking;
- Maxwell-Wagner polarization;
- interfacial polarization;
- roughness/surface layers;
- thermal activation;
- ageing-induced changes.

This material memory/dispersion is **not currently represented** by one constant `rho` and one constant `epsilon_r`.

---

## 12. Would a dispersive treatment invalidate the EQS derivation?

Not automatically.

The hierarchy should be kept clear:

```text
Maxwell equations
    -> EQS approximation
        -> constitutive material law
            -> spatial discretization
                -> G/C-style dynamical system
```

The current constitutive layer is approximately

\[
J_c=\sigma E,
\qquad
D=\epsilon E.
\]

A dispersive extension changes this layer to a material with memory, or equivalently to a frequency-dependent complex admittivity.

The EQS conservation structure can remain valid while the constitutive model becomes more sophisticated.

Only if one attempts to model sufficiently fast/large-scale electromagnetic propagation, inductive effects, or readout-signal transmission does the validity of the EQS approximation itself need a separate full-wave check.

That is not the primary objective of the current repository.

---

## 13. Possible implementation path

A sensible staged programme would be:

### Stage 1 — quantify the present model's own relaxation spectrum

For each detector/material configuration, solve

\[
Gv_k=\lambda_kCv_k
\]

and inspect

\[
\tau_k=1/\lambda_k.
\]

Useful comparisons:

- float glass;
- low-resistivity glass;
- different plate thicknesses;
- spacer/no-spacer or different spacer geometries;
- different boundary conditions if physically justified.

This requires no new constitutive physics.

### Stage 2 — compare with measured broadband material data

Take impedance-spectroscopy data for the real electrode material and determine whether the effective material response is approximately constant over the frequency range corresponding to the important `tau_k` values.

The decisive question is:

\[
\boxed{
\text{Are }\sigma\text{ and }\epsilon\text{ approximately constant over the timescales that control MRPC field recovery?}
}
\]

If yes, the existing constant-`G`, constant-`C` model is justified for the redistribution problem.

If no, dispersive material physics should be added.

### Stage 3 — add a dispersive constitutive model

Possible approaches:

1. fit measured impedance with a sum of Debye-like/RC relaxation processes;
2. introduce corresponding internal state variables in the transient solver;
3. retain the existing finite-volume geometry and nonlinear deposition source;
4. validate the generalized solver against the measured `Z(omega)`/`Y(omega)` of a material sample before using it in the full detector.

A generic form would be

\[
\epsilon^*(\omega)
=\epsilon_\infty
+\sum_k\frac{\Delta\epsilon_k}{1+i\omega\tau_k}
+\frac{\sigma_{\rm DC}}{i\omega\epsilon_0}.
\]

Equivalent time-domain evolution equations can represent the same material without performing the detector simulation in frequency space.

### Stage 4 — only if needed, resolve individual avalanche deposition

If the immediate ns-scale voltage/charge state after each avalanche matters, replace the averaged source by explicit current pulses or a stochastic/event-driven deposition representation.

Then test whether high-frequency material dispersion changes the post-deposition state enough to affect later recovery and rate capability.

This stage is conceptually separate from signal induction.

---

## 14. Main research question suggested by this discussion

A concrete extension of the present work is:

> **How much does the predicted CBM MRPC field recovery and rate capability change when the resistive electrode is described by its measured dynamic electrical response instead of a single constant bulk resistivity and permittivity?**

The correct first test is not to immediately implement `G(omega)` and `C(omega)`, but to quantify the relaxation timescales already generated by the present distributed `G` and `C` matrices and compare them against actual material spectroscopy.

This creates a direct connection between:

```text
material spectroscopy
    -> constitutive electrode model
        -> distributed EQS charge redistribution
            -> local gas-field recovery
                -> high-rate RPC/MRPC performance
```

---

## 15. Terminology to keep precise in future discussions

- **Particle flux `Phi`**: event rate per unit area, e.g. Hz/cm².
- **Fourier frequency `f`, `omega`**: temporal variation frequency of voltage/current/field/polarization.
- **`G`**: discretized conductive operator/matrix.
- **`C`**: discretized dielectric/capacitive operator/matrix.
- **`Y(omega)=G+i omega C`**: frequency-domain admittance operator for the constant-property linearized model.
- **Terminal `Z(omega)`**: only meaningful after defining a specific excitation/measurement port.
- **Relaxation time `tau_k`**: characteristic decay time of a passive redistribution mode.
- **Intrinsic material dispersion**: frequency/time dependence of the constitutive properties themselves, beyond the distributed RC dynamics already produced by fixed `G` and `C`.
- **Signal induction**: not the current purpose of this EQS solver.
- **Charge deposition**: physically fast, potentially ns-scale; currently coarse-grained into an average source for sustained-rate studies.
- **Charge redistribution**: the central physics target of the current EQS model.

---

## 16. Small correction to avoid propagating a notation error

For the passive relaxation mode,

\[
C\dot V+GV=0,
\qquad
V=v e^{-\lambda t},
\]

therefore

\[
-\lambda Cv+Gv=0,
\]

and hence

\[
\boxed{Gv=\lambda Cv.}
\]

This is the expression to use for any future relaxation-spectrum implementation.
