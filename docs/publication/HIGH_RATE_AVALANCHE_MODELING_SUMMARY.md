# High-rate RPC/MRPC modelling: literature synthesis, critique, and relation to the present EQS model

## Purpose

This note summarizes the discussion and literature analysis carried out around the high-rate part of the MRPC model, with special emphasis on the unresolved avalanche closure

\[
E \longrightarrow Q(E)
\]

or, more generally,

\[
E \longrightarrow P(Q\mid E).
\]

The central conclusion is that the literature separates rather naturally into two problems:

1. **the slow electrodynamic response of the detector under repeated irradiation**, i.e. how deposited avalanche charge changes the gap field and how that field recovers through resistive electrodes; and
2. **the fast microscopic avalanche problem**, i.e. how the instantaneous local field determines primary ionization, avalanche multiplication, space-charge saturation, deposited charge, induced signal, efficiency, and timing.

The present project already has a comparatively general treatment of the first problem through a spatially distributed electroquasistatic solver. The principal unresolved physical closure is therefore the second problem: obtaining a defensible \(Q(E)\), or preferably \(P(Q\mid E)\), without relying on an arbitrary phenomenological cap.

This distinction is the key to interpreting the existing literature and to positioning the present work.

---

## Key references

The five references identified as essential to the high-rate discussion are:

1. **G. Carboni et al.**, “A model for RPC detectors operating at high rate,” *Nuclear Instruments and Methods in Physics Research A* **498** (2003) 135–142.  
   DOI: https://doi.org/10.1016/S0168-9002(02)02082-X

2. **M. Abbrescia**, “The dynamic behaviour of Resistive Plate Chambers,” *Nuclear Instruments and Methods in Physics Research A* **533** (2004) 7–10.  
   DOI: https://doi.org/10.1016/j.nima.2004.06.119

3. **D. González-Díaz, P. Fonte, J.A. Garzón, A. Mangiarotti**, “An analytical description of rate effects in timing RPCs,” *Nuclear Physics B - Proceedings Supplements* **158** (2006) 111–117.  
   DOI: https://doi.org/10.1016/j.nuclphysbps.2006.07.026

4. **C. Lippmann, W. Riegler, A. Kalweit**, “Rate effects in resistive plate chambers,” *Nuclear Physics B - Proceedings Supplements* **158** (2006) 127–130.  
   DOI: https://doi.org/10.1016/j.nuclphysbps.2006.07.037

5. **J. Liu, Y. Yu, Y. Wang, D. Han, Y. Li**, “Simulation of MRPC performance under different counting rates,” *Journal of Instrumentation* **16** (2021) P11010.  
   DOI: https://doi.org/10.1088/1748-0221/16/11/P11010

A sixth reference is indispensable for understanding what Liu actually does inside the avalanche box:

6. **F. Wang et al.**, “A standalone simulation framework of the MRPC detector read out in waveforms,” *Journal of Instrumentation* **13** (2018) P09007.  
   arXiv: https://arxiv.org/abs/1805.02387

The detailed earlier Riegler/Lippmann avalanche-space-charge papers are also important because they address the microscopic saturation problem more self-consistently than Liu/Wang.

---

# 1. The common physical structure

At high rate, there are two nested feedback loops.

## 1.1 Fast feedback: avalanche space charge

Within a single avalanche, on nanosecond timescales,

\[
E_{\rm gap}
\rightarrow
\alpha(E),\eta(E),v_d(E),D(E)
\rightarrow
\text{avalanche growth}
\rightarrow
\rho_{\rm avalanche}
\rightarrow
E_{\rm space\ charge}
\rightarrow
E_{\rm local}.
\]

A physically self-consistent avalanche calculation should therefore evolve

\[
\mathbf E_{\rm total}
=
\mathbf E_{\rm applied}
+
\mathbf E_{\rm space\ charge}
\]

and recalculate the transport and multiplication coefficients from the modified local field.

This loop controls the avalanche charge distribution

\[
P(Q\mid E).
\]

## 1.2 Slow feedback: resistive-electrode charging and field recovery

Between successive irradiation events,

\[
Q_i
\rightarrow
\text{electrode/interface charging}
\rightarrow
E_{\rm gap}(t)
\rightarrow
\text{resistive recovery}
\rightarrow
E_{\rm gap}(t+\Delta t).
\]

This loop determines the field seen by subsequent avalanches.

The two loops are related but physically distinct. A complete high-rate model requires both.

---

# 2. Carboni: the stationary/DC baseline

Carboni gives the cleanest macroscopic starting point.

For a particle flux \(\Phi\), average avalanche charge \(Q\), and illuminated area \(S\),

\[
I=\Phi S Q.
\]

The resistive electrodes then produce a voltage drop

\[
V_{\rm gap}=V_0-RI.
\]

Thus,

\[
V_{\rm gap}
=
V_0-R\Phi S Q(V_{\rm gap}).
\]

This already contains a self-consistent nonlinear closure:

\[
V_{\rm gap}
\rightarrow
Q(V_{\rm gap})
\rightarrow
I
\rightarrow
V_{\rm gap}.
\]

At sufficiently high rate, \(V_{\rm gap}\) approaches the avalanche threshold \(V_T\), so the current saturates approximately as

\[
I_{\max}\simeq\frac{V_0-V_T}{R}.
\]

The model is conceptually illuminating, but it is fundamentally an average stationary model. It contains neither local field history nor spatial redistribution nor event-by-event charge fluctuations.

Its crucial unresolved ingredient is already the same one that appears in the present project:

\[
\boxed{Q(E)}.
\]

---

# 3. Abbrescia: event-by-event dynamics, but a local single-cell RC model

Abbrescia makes an important transition from the stationary Carboni picture to a genuinely time-dependent event-history model.

The region around one avalanche is represented by a local equivalent cell. The gas-gap capacitance is partially discharged by an avalanche, reducing the local gap voltage. It then recharges exponentially toward the externally applied voltage with an electrode time constant.

Schematically,

\[
Q_i
\rightarrow
\Delta V_i
\rightarrow
V_{\rm gap}(t)
\rightarrow
E(t).
\]

The next avalanche is simulated using the field actually present at its arrival time. Therefore, if the second particle arrives before full recovery,

\[
E_{i+1}<E_0,
\]

and its avalanche is smaller.

This is not a DC approximation. It is a **dynamic lumped-element approximation**.

The important limitation is spatial. Abbrescia explicitly calls it a **single-cell model**. Only a local electrode region is allowed to discharge and recharge; currents outside that cell are neglected. The paper itself proposes a future multicell resistor network as the natural extension.

This is particularly relevant historically because the present EQS solver can be interpreted as a much more general distributed realization of the idea that Abbrescia only implemented locally.

---

# 4. González-Díaz et al.: analytical statistics of dynamic field fluctuations

González-Díaz et al. develop the dynamic RC picture further by focusing on field fluctuations, timing, charging-up time, and the statistical effect of avalanche-charge spectra.

The model represents the avalanche current as a sequence of instantaneous charge shots,

\[
I(t)
=
\sum_k q_k\,\delta(t-t_k),
\]

acting on an equivalent RPC RC circuit.

The voltage perturbation is then built as a sum of exponentially relaxing contributions. The paper studies:

- the mean voltage drop;
- the RMS field/voltage fluctuations;
- the influence of the charge distribution \(P(q)\);
- the effective area influenced by one avalanche;
- timing degradation from field fluctuations;
- the charging-up or stabilization time after irradiation begins.

This is more sophisticated statistically than Carboni and more analytical than Abbrescia, but it does **not** constitute a more complete spatial Maxwell treatment. The detector response is still represented by an effective RC model with a characteristic relaxation time.

One important conceptual lesson from this work is that under finite rate one should not necessarily think only about a single deterministic field \(E(\Phi)\), but potentially about a distribution

\[
P(E\mid\Phi).
\]

Because avalanche multiplication is nonlinear,

\[
\langle Q(E)\rangle
\neq
Q(\langle E\rangle)
\]

in general.

That issue is absent from a pure continuum mean-field source and would matter if event-to-event fluctuations, efficiency, or timing are later included.

---

# 5. Lippmann, Riegler, Kalweit: the strongest slow-field electrodynamics among the five

The Lippmann rate-effects work makes a qualitative step beyond the single-\(\tau\) RC picture.

Instead of assigning one local capacitor and one relaxation time to a deposited avalanche charge, they derive the time-dependent field response of a charge deposited on the surface of a resistive RPC electrode from the quasi-static Maxwell equations.

The physical problem is three-dimensional, but the planar geometry and point-source symmetry reduce the Green function to an axisymmetric representation,

\[
(r,z),
\qquad
r=\sqrt{x^2+y^2}.
\]

For one deposited charge \(Q_i\) at position \(\mathbf r_i\) and time \(t_i\), the field response is of the form

\[
\Delta E_z
=
Q_i
G(r,z,t-t_i).
\]

A stochastic irradiation history is then handled by superposition:

\[
E_z(\mathbf r,t)
=
E_0
+
\sum_i
Q_i G(\mathbf r-\mathbf r_i,z,t-t_i).
\]

Thus the local field used for a new event depends on the complete residual history of earlier deposits.

A major strength is that the response is not represented by a single exponential. Different spatial modes have different relaxation times, producing a continuous spectrum of recovery times.

In this sense, among the five essential references, Lippmann gives the most complete treatment of

\[
\boxed{
\text{deposited avalanche charge}
\rightarrow
\text{spatial and temporal detector-field response}.
}
\]

## 5.1 What “fading” means in the Lippmann construction

A localized surface charge is introduced at \(t=0\). The finite bulk conductivity produces current,

\[
\mathbf J=\sigma\mathbf E,
\]

which changes the charge distribution and the associated field response.

The mathematical solution can be interpreted as a localized perturbation whose amplitude decays while its surface distribution broadens. Different spatial Fourier/Bessel modes relax with different characteristic times.

The Monte Carlo does not explicitly transport individual carriers through the glass. Instead, the continuum Maxwell+Ohm problem is solved analytically once, producing a Green-function response that is evaluated repeatedly for every previous deposit.

## 5.2 The user's criticism of this construction

Two aspects were identified as conceptually unsatisfactory for a general numerical formulation.

First, the treatment gives special status to a discrete point surface charge and then describes its subsequent evolution through continuum conduction. Although mathematically legitimate in a linear Green-function framework, the bookkeeping appears hybrid:

\[
\text{punctual deposited charges}
+
\text{continuous conduction currents}.
\]

Second, the language of a point charge “fading” or “spreading” can obscure the more direct local conservation statement that an avalanche is fundamentally a current pulse entering an interface and that the subsequent evolution should follow from one current-conservation equation.

This is **not an argument that Lippmann is physically inconsistent**. In a planar linear problem, the Green-function construction is valid and elegant. The criticism is primarily one of formulation, generality, and extensibility.

For arbitrary heterogeneous geometries containing gas, glass, conducting spacers, disk/fishing-line spacers, staggered layouts, and floating internal electrodes, the analytic Green-function advantage largely disappears.

---

# 6. The central limitation of the Lippmann rate Monte Carlo: \(Q(E)\) remains external

The rate-effects Monte Carlo does **not** rerun a full microscopic avalanche calculation for every event.

Instead, for the local instantaneous field/HV, it uses a precomputed mean avalanche-charge relation,

\[
\langle Q\rangle(E),
\]

and samples an event charge around that mean. In the implementation discussed in the associated presentation, a simple box distribution is used,

\[
Q_i\sim U(0,2\langle Q\rangle).
\]

The rate loop is therefore approximately

\[
E_i
\rightarrow
\langle Q\rangle(E_i)
\rightarrow
Q_i
\rightarrow
\text{surface deposit}
\rightarrow
\text{Maxwell response}
\rightarrow
E_{i+1}.
\]

Thus, despite the sophistication of the slow-field solver, the fundamental avalanche closure remains

\[
\boxed{Q(E)}.
\]

This is the same unresolved closure that appears in the present model.

---

# 7. Liu 2021: more complete detector simulation, but simpler slow-field recovery

Liu et al. build on the earlier MRPC Monte Carlo developed by Wang et al.

Their detector simulation includes:

- Geant4 particle interactions;
- primary ionization;
- electron transport;
- avalanche multiplication;
- space-charge-related saturation;
- induced signal generation;
- amplification and shaping;
- thresholding for efficiency and timing.

This makes Liu substantially more complete as an **end-to-end detector simulation** than Carboni, Abbrescia, González-Díaz, or the 2006 Lippmann rate paper.

However, the slow field-recovery model is comparatively simple.

Liu uses

\[
I=\Phi S Q,
\]

followed by a resistive voltage drop,

\[
V_{\rm eff}=V_0-RI,
\]

and a local RC model for discharge and exponential recharge of the gap capacitance. Different gaps receive different effective resistances/time constants according to their position in the MRPC stack.

Therefore, Liu is stronger on the avalanche/signal side but weaker on the spatial electrodynamic recovery side than Lippmann.

---

# 8. How Liu/Wang actually obtains \(Q(E)\)

This was a central point of the discussion.

Unlike Lippmann's rate Monte Carlo, Liu does not simply look up a precomputed mean \(Q(E)\) for each event. The event charge is generated by the avalanche Monte Carlo.

For a given instantaneous gap field \(E\), the simulation obtains the gas transport/multiplication quantities, including

\[
\alpha(E),
\qquad
\eta(E),
\qquad
v_d(E),
\]

from gas-transport calculations.

Primary ionization is generated from the particle energy deposition. The avalanche is then evolved stochastically through ionization and attachment.

At the unsaturated level, the mean multiplication law is

\[
\frac{d\bar n}{dx}
=
[\alpha(E)-\eta(E)]\bar n,
\]

while the actual simulation samples stochastic multiplication.

Thus the code produces an event-dependent avalanche charge and therefore, implicitly,

\[
P(Q\mid E).
\]

Liu then feeds that event charge back into the RC gap-voltage evolution. The paper explicitly shows sequences in which a large avalanche lowers the effective field, the next event sees a lower Townsend coefficient and generates a smaller avalanche, and the field then recovers until a larger avalanche can occur again.

---

# 9. Critical limitation of Liu/Wang: their “space-charge effect” is essentially an imposed saturation cap

This is the major criticism reached in the discussion.

A truly self-consistent avalanche-space-charge calculation would evolve

\[
\rho_{\rm avalanche}(\mathbf r,t)
\]

and calculate

\[
\mathbf E_{\rm SC}(\mathbf r,t)
\]

during the avalanche. At each time step,

\[
\mathbf E_{\rm total}
=
\mathbf E_{\rm gap}
+
\mathbf E_{\rm SC}
\]

would be recomputed, and therefore

\[
\alpha,
\eta,
v_d,
D
\]

would be reevaluated using the modified local field.

That feedback loop is what physically causes avalanche saturation:

\[
N\uparrow
\Rightarrow
E_{\rm SC}\uparrow
\Rightarrow
E_{\rm core}\downarrow
\Rightarrow
\alpha-\eta\downarrow
\Rightarrow
\text{growth saturates}.
\]

The Wang/Liu implementation does not perform this full self-consistent field recalculation.

Instead, once the avalanche becomes large enough that space charge should matter, the simulation imposes an approximate upper cluster size of order

\[
N_{\rm sat}\sim10^6
\]

electrons, motivated by the estimate that such a charge cloud would generate a field comparable to the applied gap field.

Schematically,

\[
N_{\rm final}
\approx
\min(N_{\rm stochastic},N_{\rm sat}(E)).
\]

Therefore the model contains stochastic primary-ionization and Townsend fluctuations, but the actual **saturation scale is phenomenological**.

This means that, specifically for the quantity most relevant to the present project,

\[
\boxed{Q(E)},
\]

Liu/Wang does not solve the hard space-charge problem from first principles.

The hierarchy discussed was therefore:

\[
\text{simple fitted/capped }Q(E)
\]

\[
\lesssim
\]

\[
\text{Wang/Liu stochastic avalanche + imposed saturation}
\]

\[
\ll
\]

\[
\text{self-consistent avalanche-space-charge calculation}.
\]

The stochastic Wang/Liu calculation is still richer than a deterministic phenomenological curve because it generates a nontrivial event distribution \(P(Q\mid E)\), but its mean saturation scale is ultimately controlled by an imposed cap.

---

# 10. Relation to the present MRPC EQS model

The present model solves the slow electrodynamics as

\[
\nabla\cdot
\left[
\sigma(\mathbf r)\nabla V
+
\epsilon(\mathbf r)\nabla\dot V
\right]
=
\text{internal avalanche source},
\]

which after discretization gives

\[
\boxed{
\mathbf C\dot{\mathbf V}
+
\mathbf G\mathbf V
=
\mathbf I_{\rm av}(\mathbf V).
}
\]

The avalanche source is currently written in mean-field form as

\[
\boxed{
j_{\rm av}(x,t)
=
\Phi\,\bar q_{\rm dep}(E_{\rm eff}(x,t)).
}
\]

The source is applied at the gas-facing glass interfaces. The same EQS system then determines charge storage, voltage evolution, bulk conduction through finite material conductivity, lateral current redistribution, floating-electrode response, and field recovery.

This is important conceptually: the present model already performs the part for which Lippmann needed a precomputed Green function.

---

# 11. Why the current-source formulation is particularly clean

The user's preferred interpretation is to formulate the avalanche deposit as a current from the beginning.

A single avalanche could be represented formally as

\[
j_{\rm av}(\mathbf r,t)
=
Q_i
f(\mathbf r-\mathbf r_i)
\delta(t-t_i),
\]

with

\[
\int f(\mathbf r)\,dA=1.
\]

Its deposited charge is simply

\[
\int j_{\rm av}\,dt
=
Q_i f(\mathbf r-\mathbf r_i).
\]

The continuum high-rate limit is then

\[
j_{\rm av}(\mathbf r,t)
=
\Phi(\mathbf r)
\bar Q(E).
\]

Thus the stochastic and continuum formulations are two limits of **the same current source**, rather than two different conceptual objects.

The detector response remains

\[
\nabla\cdot
\left(
\sigma\nabla V
+
\epsilon\nabla\dot V
\right)
=
\text{source},
\]

or

\[
\mathbf C\dot{\mathbf V}
+
\mathbf G\mathbf V
=
\mathbf I_{\rm av}.
\]

The capacitive term already represents charge storage, while the conductive term represents relaxation and redistribution. An explicit surface-charge state variable is not required unless one later wants explicit surface-charge plots, surface conduction laws, trapping/detrapping, or nonlinear interface physics.

This avoids the conceptual sequence

\[
\text{point charge}
\rightarrow
\text{special spreading/fading law}
\rightarrow
\text{field},
\]

and instead uses a single conservation-based electrodynamic framework.

---

# 12. Comparison of slow-field formulations

The high-rate models can therefore be organized as follows.

| Model | Avalanche/rate source | Slow field response | Spatial resolution |
|---|---|---|---|
| Carboni | average \(Q(E)\) | stationary \(IR\) drop | none |
| Abbrescia | event avalanche | local RC discharge/recharge | one effective cell |
| González-Díaz | stochastic charge shots | analytical RC statistics | effective influenced area |
| Lippmann | sampled event \(Q\) from precomputed \(Q(E)\) | quasi-static Maxwell Green function | 3D physics reduced to axisymmetric point-source response |
| Liu/Wang | stochastic avalanche MC with imposed saturation cap | local MRPC RC network | gap-by-gap, not a spatial Maxwell recovery |
| **Present model** | continuum \(j=\Phi\bar Q(E)\) | distributed EQS \(C\dot V+GV=I\) | explicit heterogeneous 2D \(x-z\) geometry |

This makes the present architecture particularly strong for the **slow mean-field problem**.

It naturally supports:

- finite glass conductivity;
- finite gas and spacer conductivity;
- dielectric heterogeneity;
- floating internal electrodes;
- local lateral current redistribution;
- aligned/staggered spacers;
- disk/fishing-line spacer geometry;
- spatially resolved field maps;
- arbitrary non-planar material layouts within the 2D formulation.

No analytic planar Green function is required.

---

# 13. What the present model does not yet do

The strongest remaining uncertainty is the source closure

\[
\boxed{
E_{\rm gap}
\rightarrow
\bar Q_{\rm dep}(E_{\rm gap}).
}
\]

More fundamentally, the physically complete object is

\[
\boxed{
P(Q_{\rm dep}\mid E_{\rm gap}).
}
\]

A microscopic avalanche model would ideally determine this distribution from:

\[
E
\rightarrow
\alpha(E),\eta(E),v_d(E),D(E)
\]

plus

- primary-cluster statistics;
- stochastic multiplication;
- attachment;
- longitudinal and transverse diffusion;
- avalanche space charge;
- possible electrode/gap boundary effects.

For the **mean high-rate field redistribution problem**, the continuum solver may need only

\[
\bar Q(E)
=
\int Q\,P(Q\mid E)\,dQ.
\]

For efficiency and timing, however, the full distribution or at least additional conditional observables would be required.

A second, finer-level uncertainty is **where the avalanche charge actually arrives on the interfaces** near strongly distorted spacer fields. The present same-\(x\) interface deposition is a macroscopic closure and does not track microscopic carrier drift along distorted field lines.

---

# 14. Potentially cleaner synthesis than the existing literature

The most promising architecture emerging from the comparison is:

\[
\boxed{
\text{microscopic avalanche model}
\rightarrow
P(Q\mid E)
\rightarrow
\bar Q(E)
\rightarrow
\text{distributed EQS solver}.
}
\]

The expensive microscopic calculation does not need to be embedded inside every long-timescale EQS time step.

Instead, one can precompute a physically grounded avalanche response over the relevant field range:

\[
E_1,E_2,\ldots,E_n
\longrightarrow
P(Q\mid E_1),P(Q\mid E_2),\ldots,P(Q\mid E_n),
\]

and use

\[
\bar Q(E)
\]

as the continuum closure.

This follows the same useful separation of scales exploited by Lippmann, while replacing:

- Lippmann's point-charge/Green-function slow-field treatment with a general distributed EQS solver; and
- a crude phenomenological avalanche-charge relation with a more physical microscopic calculation.

If event-to-event fluctuations later become necessary, the same EQS solver could accept stochastic current pulses,

\[
j_{\rm av}(\mathbf r,t)
=
\sum_i
Q_i f_i(\mathbf r-\mathbf r_i)\delta(t-t_i),
\]

with

\[
Q_i\sim P(Q\mid E_i).
\]

Thus the deterministic mean-field and stochastic event-by-event versions would remain within the same governing electrodynamic formulation.

---

# 15. Publication-oriented interpretation

A potentially strong introduction to a future publication is not that existing high-rate RPC models are absent. On the contrary, there is a long and sophisticated lineage.

The literature progressively addresses:

\[
\text{mean resistive voltage drop}
\rightarrow
\text{local dynamic recharge}
\rightarrow
\text{statistical field fluctuations}
\rightarrow
\text{spatial Maxwell relaxation}
\]

on the slow-response side, while a separate line of work addresses

\[
\text{primary ionization}
\rightarrow
\text{stochastic avalanche multiplication}
\rightarrow
\text{space-charge saturation}
\rightarrow
\text{signal formation}
\]

on the microscopic side.

The important observation is that these two developments remain only partially unified.

- Carboni gives an elegant stationary closure but no transient spatial field.
- Abbrescia gives event-by-event dynamics but only a local single-cell RC response.
- González-Díaz gives a powerful statistical description but retains an effective RC electrodynamics.
- Lippmann gives the most sophisticated spatial slow-field response of these key references, but still requires an externally supplied \(Q(E)\).
- Liu/Wang couples a much richer avalanche and signal simulation to high-rate field recovery, but the recovery model is an RC network and the avalanche-space-charge saturation is still imposed through an approximate cap rather than generated by a fully self-consistent recalculation of the avalanche field.

The present model occupies a complementary position. Its distributed EQS formulation is already capable of treating spatially heterogeneous resistive/dielectric structures, finite conductivities, floating glass electrodes, and explicit spacer geometry under sustained rate loading. Its principal unresolved physical ingredient is therefore much more sharply identified than before:

\[
\boxed{\text{derive a physically defensible }Q(E)\text{ or }P(Q\mid E).}
\]

This suggests a natural research program:

\[
\boxed{
\text{self-consistent microscopic avalanche physics}
+
\text{clean current-source coupling}
+
\text{distributed heterogeneous EQS recovery}.
}
\]

That combination could provide a conceptually cleaner and geometrically more general framework than the historical planar Green-function or local-RC approaches, while preserving the useful separation of fast avalanche and slow detector timescales.

This should be presented as a **potential methodological advantage**, not as a claim that the earlier models are physically invalid. Lippmann's Green-function solution is mathematically sound for its intended linear planar geometry; the criticism is that it is less natural as the basis of a general heterogeneous numerical formulation. Likewise, Liu/Wang's saturation prescription is computationally useful and reproduces experimental observables, but it should not be confused with a fully self-consistent avalanche-space-charge calculation.

---

# 16. Immediate next question

The next technical task should be to inspect the detailed Riegler/Lippmann avalanche-space-charge work and determine exactly how they calculate

\[
E_{\rm SC}(\mathbf r,t)
\]

during the avalanche, how they update the local Townsend/attachment coefficients, what approximations they use for the charge-cloud geometry and diffusion, and what output they provide for

\[
P(Q\mid E).
\]

That is the most direct path toward replacing the present phenomenological avalanche closure without weakening the cleaner slow-field EQS formulation already implemented in this repository.

---

# 17. Critical timescale correction: the microscopic event includes ions, not only electrons

A later point in the discussion substantially strengthens and corrects the original fast/slow separation.

It is not sufficient to compare the nanosecond electron-avalanche time with the millisecond-to-second resistive-glass relaxation time. The avalanche also creates positive ions and, in an electronegative mixture, negative ions. These species can remain in the gas after the electron avalanche itself has ended and can therefore provide the longest-lived microscopic space-charge memory.

For a \(250~\mu\mathrm{m}\)-gap MRPC with a \(90/5/5\) \(\mathrm{C_2F_4H_2}/\mathrm{SF_6}/i\mathrm{C_4H_{10}}\) mixture, Akindinov et al. infer a positive-ion drift time of approximately

\[
\boxed{\tau_i\simeq1.2~\mu\mathrm{s}}.
\]

Reference: A.N. Akindinov et al., *Space charge limited avalanche growth in multigap resistive plate chambers*, DOI 10.1140/epjcd/s2004-04-031-9. Open copy: https://www.fisica.unisa.it/antonio.dibartolomeo/Pubblicazioni/Alice/spacecharge.pdf

Using the repository glass parameters,

\[
\tau_{M,\mathrm{lowR}}\simeq13~\mathrm{ms},
\qquad
\tau_{M,\mathrm{float}}\simeq0.806~\mathrm{s},
\]

so even the ionic clearing time is still much shorter than the slow EQS relaxation:

\[
\tau_i/\tau_{M,\mathrm{lowR}}\sim9\times10^{-5},
\qquad
\tau_i/\tau_{M,\mathrm{float}}\sim1.5\times10^{-6}.
\]

For a local Poisson arrival model with \(A_{\rm eff}=0.25~\mathrm{mm^2}\),

\[
P_{\rm overlap}=1-\exp(-\Phi A_{\rm eff}\tau),
\]

and at \(100~\mathrm{kHz/cm^2}\),

\[
P_e(\tau=10~\mathrm{ns})\simeq0.00025\%,
\]

whereas

\[
\boxed{
P_i(\tau=1.2~\mu\mathrm{s})
\simeq0.030\%.
}
\]

Thus ions increase the local inter-event overlap probability by about two orders of magnitude relative to an electron-only estimate, but the absolute probability remains small. The \(1\%\) overlap threshold in this toy model occurs only at approximately

\[
\boxed{3.35~\mathrm{MHz/cm^2}}
\]

for the positive-ion window.

The correct multiscale hierarchy is therefore

\[
\boxed{
\tau_e
\sim10^{-8}\ \mathrm{s}
<
\tau_i
\sim10^{-6}\ \mathrm{s}
\ll
\Delta t_{\rm local}
\sim4\times10^{-3}\ \mathrm{s}
<
\tau_{\rm glass}
\sim10^{-2}-1\ \mathrm{s}.
}
\]

This changes the definition of the microscopic calculation. A microscopic event should not terminate when the electron avalanche has finished. It should evolve the relevant electron, positive-ion, and negative-ion populations until their physically relevant surface deposition is determined. Only then should the resulting species-resolved interface charge/current be passed to the slow EQS solver.

This point is important for the publication because it prevents an incomplete electron-only argument while preserving the intended operator splitting. The working hypothesis becomes:

\[
\boxed{
\text{successive incident particles can be treated as independent microscopic events}
}
\]

over the target rate range, while all coupled charge components generated by a **single** incident particle are evolved together inside that event.

The arbitrary effective interaction area in the toy overlap estimate should eventually be replaced by a microscopic field-based measure such as the area over which the residual ion field exceeds a chosen fractional perturbation threshold.

---

# 18. Preferred deposition-matrix normalization and mesh roles

The preferred generalization of the local \(q(E)\) closure is a species-resolved deposition matrix defined in terms of **surface-charge density deposited per incident particle**.

For a particle entering at an exact position \(x_0\), define the continuum deposition kernel

\[
\kappa^{(\alpha)}(s\mid x_0;\mathbf E_{\rm bg})
=
\left\langle
\frac{dQ_{\rm dep}^{(\alpha)}}{dA_s}(s)
\;\middle|\;
\text{one incident particle at }x_0
\right\rangle .
\]

The natural units are

\[
\boxed{
[\kappa]
=
\mathrm{C\,m^{-2}\,particle^{-1}}.
}
\]

For finite source column \(i\) with area \(A_i\) and receiving surface bin \(j\) with area \(A_j^{\rm surf}\), define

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

Thus

\[
\boxed{
[K^{(\alpha)}_{ji}]
=
\mathrm{C\,m^{-2}\,particle^{-1}}.
}
\]

This normalization removes the arbitrary receiving-bin area from the physical value of \(K\), making deposition patterns much easier to compare across different receiving meshes.

The source-bin area plays a different role. A finite source column is an intentional spatial coarse-graining of the incident-particle position. The factor \(1/A_i\) above only forms the conditional average over entry positions within that source bin; \(K\) should not be further normalized into a quantity "per source area."

If the incident flux in source bin \(i\) is \(\Phi_i\), its particle rate is

\[
\boxed{
R_i=\Phi_i A_i.
}
\]

The mean deposited current density in receiving bin \(j\) is then

\[
\boxed{
j_j^{(\alpha)}
=
\sum_i
\Phi_i A_i K^{(\alpha)}_{ji}.
}
\]

For direct assembly into the discretized EQS system, the total receiving-bin current is

\[
\boxed{
I_j^{(\alpha)}
=
A_j^{\rm surf}
\sum_i
\Phi_i A_i K^{(\alpha)}_{ji},
}
\]

followed by projection of these surface-bin currents onto the nodal load vector,

\[
\mathbf C\dot{\mathbf V}
+
\mathbf G\mathbf V
=
\mathbf I_{\rm dep}.
\]

A separate numerical \(j\)-field is therefore not mandatory if the coupling is already discretized consistently. The continuum current density remains useful as the clean physical interpretation of the source.

The source and receiver discretizations should not be treated symmetrically:

\[
\boxed{
A_i:
\text{controls how many particles enter a source bin and how finely incident position is resolved},
}
\]

whereas

\[
\boxed{
A_j^{\rm surf}:
\text{converts total received charge into receiving-surface density}.
}
\]

If source bin \(i\) is refined into \(i_1\) and \(i_2\), with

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

The individual conditional kernels need not be equal after refinement, because the finer source bins resolve different incident positions. The quantity that should converge is the **flux-weighted deposited current**.

This directly supports an adaptive source mesh: fine incident columns near spacers, where \(K\) varies rapidly with entry position, and coarse columns farther away, where the response is close to translationally invariant.

In the local zero-spread limit,

\[
K_{ji}
\rightarrow
\frac{q_{\rm dep}(E_i)}{A_j^{\rm surf}}\delta_{ji}
\]

under the corresponding cell-based convention, recovering the existing local deposition model after multiplication by the receiving area during current assembly.

For the physical three-dimensional detector, \(K\) is naturally expressed in \(\mathrm{C/m^2/particle}\). A 2D implementation may internally use quantities per unit out-of-plane depth, such as \(\mathrm{C/m}\); this should be treated as a numerical extrusion convention rather than as a different physical definition of the deposition kernel.
