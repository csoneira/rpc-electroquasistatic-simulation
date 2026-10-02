# Verbatim conversation transcript: high-rate and avalanche modelling

> Scope: verbatim user/assistant transcript of the high-rate/avalanche-model discussion, beginning when the discussion explicitly moved to points 7 and 8 of the literature review and ending with the request that created this file. Tool calls, hidden system/developer instructions, and non-conversational execution metadata are not included.

---

## User

let's get deeper into the points 7. The high-rate part of your calculation has a long theoretical lineage and 8. There is already a modern MRPC high-rate simulation. This part is espcially interesting for me becuase it brigdes the gap that i have more problems with right now, which is the actual modelization of the avalanche

## Assistant

I’ll trace the avalanche-model lineage in detail rather than just citing the papers: first the older rate-effect models, then Liu et al.’s modern MRPC chain, and finally map each modeling layer onto your present \(q_{\rm dep}(E)\) closure so we can see exactly what can be replaced by microscopic physics.

## User

FIrst i want to understand how they do it. So to do that, you put the references in order, with a link to a proper page in which i can find the work (resarchgate doesnt work for that) and then you can explain and go deeper. Only then you compare with my case. Note that i will take a look to the articles, so when you explain you take into account i checked them at least

## Assistant

Yes. I would read these in a very specific order, because there are really **two different problems that eventually get coupled**:

\[
\text{single-particle avalanche physics}
\]

and

\[
\text{slow modification/recovery of the RPC field under repeated avalanches}.
\]

If those are mixed together too early, the literature becomes confusing.

## Reading order

1. **W. Riegler, C. Lippmann, R. Veenhof — “Detector physics and simulation of resistive plate chambers,” NIM A 500 (2003) 144–162.** This is the foundational paper for the microscopic RPC simulation chain: primary ionization → avalanche statistics → induced signal → electronics. Start here. ([sciencedirect.com](https://www.sciencedirect.com/science/article/abs/pii/S0168900203003371?utm_source=chatgpt.com))  
   [Publisher page — Riegler, Lippmann & Veenhof 2003](https://doi.org/10.1016/S0168-9002(03)00337-1?utm_source=chatgpt.com)

2. **C. Lippmann, W. Riegler — “Simulation of Space Charge Effects in Resistive Plate Chambers,” IEEE TNS 50 (2003) 797–802**, followed by their longer **“Space charge effects in Resistive Plate Chambers,” NIM A 517 (2004) 54–76**. These are crucial if your question is “what actually stops an avalanche from growing exponentially?” The IEEE paper is openly available from GSI and explicitly calculates the avalanche's own electric field dynamically. ([web-docs.gsi.de](https://web-docs.gsi.de/~lippmann/files/paper/TNS-00029-2002.pdf))  
   [Open GSI PDF — Lippmann & Riegler space-charge simulation](https://web-docs.gsi.de/~lippmann/files/paper/TNS-00029-2002.pdf?utm_source=chatgpt.com)  
   [Publisher page — extended NIM A treatment](https://doi.org/10.1016/j.nima.2003.08.174?utm_source=chatgpt.com)

3. **G. Carboni et al. — “A model for RPC detectors operating at high rate,” NIM A 498 (2003) 135–142.** This is not a detailed avalanche Monte Carlo; it is the cleanest starting point for understanding how average avalanche charge becomes rate-dependent field loss through the resistive electrodes. The University of Padua hosts the open author preprint. ([research.unipd.it](https://research.unipd.it/handle/11577/2525088))  
   [University of Padua record + open preprint](https://research.unipd.it/handle/11577/2525088?utm_source=chatgpt.com)

4. **M. Abbrescia — “The dynamic behaviour of Resistive Plate Chambers,” NIM A 533 (2004) 7–10.** This is the conceptual transition from Carboni's stationary average-current picture to individual avalanches discharging a local RPC region and the electrode subsequently recharging. The paper explicitly couples electrode discharge/recharge to avalanche simulation. ([researchgate.net](https://www.researchgate.net/publication/237403120_The_dynamic_behaviour_of_Resistive_Plate_Chambers?utm_source=chatgpt.com))  
   [Publisher/DOI page — Abbrescia 2004](https://doi.org/10.1016/j.nima.2004.06.119?utm_source=chatgpt.com)

5. **D. González-Díaz, P. Fonte, J.A. Garzón, A. Mangiarotti — “An analytical description of rate effects in timing RPCs,” Nucl. Phys. B Proc. Suppl. 158 (2006) 111–117.** Read this once the distinction between avalanche charge and electrode recovery is clear. It introduces the field fluctuations statistically and relates the charging-up dynamics to the electrode relaxation timescale. ([inspirehep.net](https://inspirehep.net/literature/1711567?utm_source=chatgpt.com))  
   [Publisher/DOI page — González-Díaz et al. 2006](https://doi.org/10.1016/j.nuclphysbps.2006.07.026?utm_source=chatgpt.com)

6. **C. Lippmann, W. Riegler et al. — “Rate effects in resistive plate chambers,” Nucl. Phys. B Proc. Suppl. 158 (2006) 127–130.** This is especially relevant to your solver because they replace the single-RC-cell picture with the quasi-static Maxwell solution for the time-dependent field of charge deposited on a resistive plate. They obtain a continuous distribution of relaxation times. ([sciencedirect.com](https://www.sciencedirect.com/science/article/abs/pii/S0920563206004385?utm_source=chatgpt.com))  
   [Publisher page — Rate effects in RPCs](https://doi.org/10.1016/j.nuclphysbps.2006.07.037?utm_source=chatgpt.com)  
   There is also a useful author presentation with the derivation and figures: [GSI presentation — Rate Effects in Resistive Plate Chambers](https://web-docs.gsi.de/~lippmann/files/presentations/gsi-2005.pdf?utm_source=chatgpt.com)

7. **F. Wang et al. — “A standalone simulation framework of the MRPC detector read out in waveforms,” JINST 13 (2018) P09007 / arXiv:1805.02387.** For you, I would call this the most important paper to understand **before** Liu 2021, because it gives the avalanche implementation of the same Tsinghua group in enough detail that we can inspect the equations directly. ([arxiv.org](https://arxiv.org/html/1805.02387v3))  
   [Full open paper on arXiv](https://arxiv.org/html/1805.02387v3?utm_source=chatgpt.com)

8. **J. Liu, Y. Yu, Y. Wang, D. Han, Y. Li — “Simulation of MRPC performance under different counting rates,” JINST 16 (2021) P11010.** This is where the modern MRPC event simulation is combined with establishment/recovery of the internal electric field under rate. The Tsinghua publication list confirms the work; the definitive article is the JINST DOI page. ([ep.tsinghua.edu.cn](https://www.ep.tsinghua.edu.cn/en/info/1006/1177.htm?utm_source=chatgpt.com))  
   [JINST / DOI — Liu et al. 2021](https://doi.org/10.1088/1748-0221/16/11/P11010?utm_source=chatgpt.com)

That sequence matters. Papers 1–2 answer **“what is one avalanche?”** Papers 3–6 answer **“what do many avalanches do to the detector field?”** Papers 7–8 join the two at the MRPC performance level.

---

# Part I — How they actually model one avalanche

The fundamental object is not initially a current density \(j\). It is an **individual ionizing particle and an individual stochastic avalanche**.

That distinction is central.

## Primary ionization

Take the Wang 2018 implementation because it is especially explicit.

Their Geant4 model propagates the incoming particle through the MRPC geometry. For a thin \(0.25\) mm gas gap, they prefer Geant4's **PAI model** for energy deposition rather than the ordinary EM-standard treatment. The deposited energy is converted into primary electron-ion pairs using an average energy of about \(20\) eV per pair. ([arxiv.org](https://arxiv.org/html/1805.02387v3))

Conceptually:

\[
\text{particle}
\rightarrow
E_{\rm dep}
\rightarrow
N_{\rm primary}.
\]

The older Riegler/Lippmann framework is somewhat more detailed in the gas-ionization description. Its avalanche input includes the mean primary-cluster spacing and the probability distribution for the number of electrons in each cluster, together with gas transport parameters. ([web-docs.gsi.de](https://web-docs.gsi.de/~lippmann/files/paper/TNS-00029-2002.pdf))

So you should distinguish:

\[
\text{number of primary clusters}
\]

from

\[
\text{number of electrons within each cluster}.
\]

This matters enormously for timing RPCs because an electron created close to the cathode can traverse a much larger multiplication distance than one created near the anode.

---

# Townsend avalanche multiplication

Now we get to the core.

The average avalanche equation is

\[
\frac{d\bar n}{dx}
=
(\alpha-\eta)\bar n,
\]

where

\[
\alpha=\text{Townsend ionization coefficient}
\]

and

\[
\eta=\text{attachment coefficient}.
\]

Therefore, if the field is constant,

\[
\bar n(x)
=
n_0 e^{(\alpha-\eta)x}.
\]

Wang et al. obtain \(\alpha(E)\) and \(\eta(E)\) from **Magboltz**. ([arxiv.org](https://arxiv.org/html/1805.02387v3))

But an important point when you read their Eq. (1):

**they do not simply integrate that deterministic exponential and call that the avalanche.**

They then use a stochastic birth/death process.

If the avalanche currently contains \(n\) electrons, over an infinitesimal path \(dx\),

\[
n\alpha\,dx
\]

is related to the probability for ionizing multiplication, while

\[
n\eta\,dx
\]

is related to attachment.

Their Eq. (2) evolves the probability

\[
P(n,x)
\]

that an avalanche contains exactly \(n\) electrons after travelling distance \(x\). The MRPC gap is divided into small steps and the multiplication is sampled step by step. ([arxiv.org](https://arxiv.org/html/1805.02387v3))

That is substantially richer than saying

\[
N=e^{\alpha_{\rm eff}d}.
\]

It generates an **avalanche-size distribution**.

And this is exactly why two particles seeing the same macroscopic field do not necessarily produce identical avalanche charge.

---

# Where the gas physics enters

The key functions are really

\[
\alpha(E,p,T,\text{mixture}),
\]

\[
\eta(E,p,T,\text{mixture}),
\]

\[
v_d(E,p,T,\text{mixture}),
\]

plus diffusion coefficients.

In the Lippmann/Riegler implementation the primary-cluster properties and these transport coefficients are supplied using **HEED, Magboltz and IMONTE**. They explicitly state that the field and pressure dependence are included. ([web-docs.gsi.de](https://web-docs.gsi.de/~lippmann/files/paper/TNS-00029-2002.pdf))

This is worth remembering given your question yesterday about pressure.

Pressure enters the avalanche problem mainly through quantities related to the reduced field,

\[
E/N
\quad\text{or approximately}\quad
E/p,
\]

rather than simply as a mechanical pressure parameter.

So pressure will eventually have **two conceptually independent effects** in a more complete model:

\[
p\rightarrow \text{glass deformation}
\]

and

\[
p\rightarrow \alpha,\eta,v_d,D.
\]

We can return to that later.

---

# The crucial problem: exponential Townsend growth cannot continue forever

This is where the old papers become especially important.

Suppose

\[
\alpha_{\rm eff}=\alpha-\eta >0.
\]

Then pure Townsend multiplication predicts

\[
N(x)\propto e^{\alpha_{\rm eff}x}.
\]

At RPC fields around \(100\ \mathrm{kV/cm}\), the resulting multiplication can become enormous.

But real timing RPCs have avalanche charges of order pC, not the absurd charges a naive unlimited exponential can predict.

Lippmann and Riegler show this dramatically: their uniform-field simulation could reproduce timing and efficiency while getting the avalanche charge catastrophically wrong unless space charge was included. ([web-docs.gsi.de](https://web-docs.gsi.de/~lippmann/files/paper/TNS-00029-2002.pdf))

That is a major lesson:

\[
\boxed{
\text{getting efficiency/timing approximately right does not prove that your avalanche-charge model is right.}
}
\]

For your problem, that sentence is extremely important because **rate loading depends directly on the charge**.

---

# Two ways the literature handles avalanche saturation

There is a crude method and a much better method.

### The crude method: impose a maximum avalanche size

Wang 2018 uses this.

They estimate that when an avalanche reaches roughly

\[
N\sim10^6
\]

electrons, the field generated by the electron cloud becomes comparable to the external field. They therefore cap the avalanche cluster at around \(10^6\) electrons, with some field dependence in the exact value. ([arxiv.org](https://arxiv.org/html/1805.02387v3))

Thus schematically:

\[
N_{\rm raw}
=
\text{stochastic Townsend multiplication}
\]

then

\[
N_{\rm avalanche}
\approx
\min(N_{\rm raw},N_{\rm sat}).
\]

This is phenomenological.

But it is already considerably better than unlimited exponential multiplication.

And for an engineering Monte Carlo it can be very useful.

---

# The more physical method: calculate the avalanche's own field

This is what Lippmann and Riegler do.

They calculate

\[
\mathbf E_{\rm total}
=
\mathbf E_{\rm applied}
+
\mathbf E_{\rm space\,charge}.
\]

After each avalanche time step, they recompute the electric field created by the avalanche charge. Their longitudinal avalanche is divided into cells; the transverse charge distribution is approximated using Gaussian disks whose width comes from transverse diffusion. ([web-docs.gsi.de](https://web-docs.gsi.de/~lippmann/files/paper/TNS-00029-2002.pdf))

Then, critically,

\[
\alpha,
\eta,
v_d
\]

are reevaluated from the **local modified electric field**.

So the loop becomes

\[
N
\rightarrow
\rho_{\rm avalanche}
\rightarrow
\mathbf E_{\rm SC}
\rightarrow
E_{\rm local}
\rightarrow
\alpha(E),\eta(E),v(E)
\rightarrow
N.
\]

This is genuinely self-consistent avalanche saturation.

Their simulation shows that the field in the middle of the avalanche becomes strongly reduced while the head and tail can experience enhanced fields. In one illustrated evolution, the central field falls to roughly half the applied value while the field near the avalanche tip becomes more than twice the applied value. ([web-docs.gsi.de](https://web-docs.gsi.de/~lippmann/files/paper/TNS-00029-2002.pdf))

That immediately changes the effective Townsend coefficient:

\[
\alpha_{\rm eff}(E)
=
\alpha(E)-\eta(E).
\]

As the central field decreases,

\[
\alpha_{\rm eff}\downarrow.
\]

It can even become negative, at which point attachment dominates:

\[
\eta>\alpha.
\]

The avalanche therefore suppresses its own multiplication. ([web-docs.gsi.de](https://web-docs.gsi.de/~lippmann/files/paper/TNS-00029-2002.pdf))

That is the physical meaning of **space-charge saturation**.

It is not that nature knows some magic number

\[
N_{\rm sat}=10^6.
\]

Rather,

\[
N\uparrow
\Rightarrow
E_{\rm SC}\uparrow
\Rightarrow
E_{\rm avalanche\,core}\downarrow
\Rightarrow
\alpha-\eta\downarrow
\Rightarrow
\text{multiplication stops}.
\]

The fixed \(N_{\rm sat}\) approximation is simply a compact surrogate for that mechanism.

---

# Signal formation is a different calculation again

Once the electrons move, their motion induces a current on the readout electrode.

Wang uses the Ramo expression

\[
i(t)
=
\frac{\mathbf E_W\cdot\mathbf v}{V_W}
eN(t).
\]

Here \(\mathbf E_W\) is the weighting field, **not the physical avalanche field**. ([arxiv.org](https://arxiv.org/html/1805.02387v3))

This distinction is easy to lose:

\[
\mathbf E_{\rm physical}
\]

determines avalanche multiplication and drift,

while

\[
\mathbf E_W
\]

determines signal induction.

They then convolve the induced current with an electronics response of the form

\[
f(t)
=
A\left(e^{-t/\tau_1}-e^{-t/\tau_2}\right),
\]

add electronics noise, apply a threshold, and calculate detection efficiency and timing. ([arxiv.org](https://arxiv.org/html/1805.02387v3))

So the complete 2018 chain is essentially

\[
\boxed{
\begin{aligned}
\text{particle}
&\rightarrow \text{energy deposition}\\
&\rightarrow \text{primary electrons}\\
&\rightarrow \text{stochastic avalanche}\\
&\rightarrow \text{space-charge saturation}\\
&\rightarrow N(t)\\
&\rightarrow i_{\rm induced}(t)\\
&\rightarrow \text{electronics waveform}\\
&\rightarrow \text{threshold crossing/time}.
\end{aligned}
}
\]

That paper is worth reading very carefully because almost every step is explicit. ([arxiv.org](https://arxiv.org/html/1805.02387v3))

---

# Part II — Now introduce rate

This is a completely different timescale.

One avalanche develops over roughly nanoseconds.

The resistive electrode field can recover over timescales many orders of magnitude longer.

Therefore there are really two feedback loops.

The **fast feedback** is inside an avalanche:

\[
\text{avalanche charge}
\leftrightarrow
\text{avalanche space-charge field}.
\]

The **slow feedback** is between successive avalanches:

\[
\text{deposited charge}
\leftrightarrow
\text{RPC electrode/gap field}.
\]

That separation is the conceptual bridge you were looking for.

---

# Carboni: the simplest high-rate closure

Carboni's paper is extremely useful because it strips the problem down to its essence.

They write the avalanche charge as

\[
q=Gq_i,
\]

and therefore for a flux \(\Phi\),

\[
I=\Phi q=\Phi Gq_i.
\]

Then the resistive electrode produces a voltage drop:

\[
\boxed{
V_{\rm gap}=V_0-IR.
}
\]

For flat electrodes they use

\[
R=2\rho\frac{d}{S}.
\]

These equations are explicit in Sect. 2 of the open preprint. ([research.unipd.it](https://www.research.unipd.it/retrieve/3d61a758-e9cd-44a8-a6d3-daee520233cb/lhcb-2002-069.pdf))

Now notice the feedback:

\[
V_{\rm gap}
\rightarrow G(V_{\rm gap})
\rightarrow q(V_{\rm gap})
\rightarrow I=\Phi q
\rightarrow IR
\rightarrow V_{\rm gap}.
\]

That is already a self-consistent rate equation.

But the avalanche itself is not microscopically simulated.

Instead they observe/assume that space-charge saturation produces approximately

\[
q\propto V_{\rm gap}-V_T
\]

above a threshold \(V_T\), and model the low-rate current accordingly. ([research.unipd.it](https://www.research.unipd.it/retrieve/3d61a758-e9cd-44a8-a6d3-daee520233cb/lhcb-2002-069.pdf))

So Carboni is a **macroscopic avalanche-charge closure**.

That is important when you compare models.

They are not calculating every electron.

They are saying:

> Give me the relationship \(q(V_{\rm gap})\), and I can calculate the rate-induced voltage loss.

---

# And Carboni already contains the core of your present conceptual equation

Their system is essentially

\[
I=\Phi q(V_{\rm gap})
\]

plus

\[
V_{\rm gap}=V_0-RI.
\]

Substitution gives

\[
V_{\rm gap}
=
V_0-R\Phi q(V_{\rm gap}).
\]

That is the stationary zero-dimensional ancestor of what you are doing.

At very high flux they show that \(V_{\rm gap}\) approaches the avalanche threshold \(V_T\), and consequently the current saturates at approximately

\[
I_{\max}
=
\frac{V_0-V_T}{R}.
\]

([research.unipd.it](https://www.research.unipd.it/retrieve/3d61a758-e9cd-44a8-a6d3-daee520233cb/lhcb-2002-069.pdf))

Very simple. Very illuminating.

But no local spatial field, no transient relaxation, no spacer, no event-level avalanche statistics.

---

# Abbrescia: now individual avalanches matter

Abbrescia's 2004 paper makes the next conceptual move: rather than treating irradiation as only a continuous DC current, it couples the **discharging and recharging of the electrode** to avalanche events. The paper presents this explicitly as an extension of static RPC simulations to non-negligible particle rate. ([researchgate.net](https://www.researchgate.net/publication/237403120_The_dynamic_behaviour_of_Resistive_Plate_Chambers?utm_source=chatgpt.com))

Lippmann et al. later summarize Abbrescia's construction particularly clearly: an avalanche partially discharges a small local capacitor; that capacitor subsequently recharges with the characteristic RPC time constant. ([sciencedirect.com](https://www.sciencedirect.com/science/article/abs/pii/S0920563206004385?utm_source=chatgpt.com))

So think:

\[
\text{event }1
\rightarrow q_1
\rightarrow V_{\rm gap}\downarrow.
\]

Then during the interval before event 2,

\[
V_{\rm gap}(t)\rightarrow V_{\rm nominal}.
\]

Event 2 therefore sees

\[
E_2\neq E_1,
\]

and its avalanche charge is different:

\[
q_2=q(E_2).
\]

Now the rate effect is no longer merely an average Ohmic drop. It arises from the **history of stochastic avalanche arrivals**.

That is much closer physically to what happens.

---

# González-Díaz: treat those field fluctuations statistically

González-Díaz et al. make this picture analytically tractable.

Their 2006 framework explicitly includes fluctuations of the gas field under irradiation and compares the analytical description with an equivalent Monte Carlo and timing-RPC data. They find that the charging-up process occurs on a scale related to the relaxation time, with its behavior varying with primary rate. ([inspirehep.net](https://inspirehep.net/literature/1711567?utm_source=chatgpt.com))

The central conceptual point is that under finite rate you should not necessarily imagine one deterministic field

\[
E(\Phi).
\]

Locally you have something more like

\[
P(E|\Phi).
\]

And since avalanche gain is nonlinear,

\[
\langle q(E)\rangle
\neq
q(\langle E\rangle)
\]

in general.

That distinction can become important near threshold.

---

# Lippmann/Riegler 2006: replace the arbitrary local RC with Maxwell

This paper gets particularly close to the philosophy of your electrical solver.

They point out that treating the affected RPC region as one capacitor with one recharge time is an approximation.

Instead they solve, in the quasi-static approximation, the **time-dependent electric field produced by a point charge deposited at the surface of a resistive plate**.

The result does not behave as one simple exponential with one time constant. The deposited charge relaxes with a continuous spectrum of timescales associated with the spatial modes of the resistive/dielectric structure. ([sciencedirect.com](https://www.sciencedirect.com/science/article/abs/pii/S0920563206004385?utm_source=chatgpt.com))

This is conceptually a big jump:

\[
\text{local }RC
\]

becomes

\[
\text{distributed electrodynamics of resistive dielectric plates}.
\]

The avalanche itself can still be represented as a charge-deposition event.

What has become sophisticated is the response of the detector **after** the avalanche.

Keep that separation in mind.

---

# Part III — Wang 2018 is the bridge to Liu 2021

This is why I strongly recommend reading Wang 2018 immediately before Liu 2021.

The 2018 paper gives you a transparent MRPC single-event engine:

\[
\text{Geant4 PAI}
\rightarrow
E_{\rm dep}
\rightarrow
N_{\rm primary}
\]

then

\[
\text{Magboltz } \alpha(E),\eta(E)
\]

then stochastic avalanche multiplication,

then a space-charge saturation approximation,

then

\[
\text{Ramo current}
\rightarrow
\text{electronics}
\rightarrow
\text{efficiency and timing}.
\]

They test this framework against a real eight-gap MRPC and obtain good agreement over field scans and two gas mixtures. ([arxiv.org](https://arxiv.org/html/1805.02387v3))

That is already an almost complete **low-rate MRPC detector Monte Carlo**.

What is missing is sustained irradiation changing the internal field before the next event.

---

# What Liu 2021 adds

For Liu et al. 2021, I want to be precise about what I can verify versus what I cannot.

The paper's published description states that the simulation includes particle interactions with Geant4, avalanche multiplication including space-charge effects, induction-signal generation, amplification and shaping, and then **a model describing establishment and recovery of the internal MRPC electric field under high rate**. It uses that coupled simulation to predict efficiency and time resolution as a function of rate and structure. The Tsinghua group lists the publication as part of the same MRPC simulation program. ([ep.tsinghua.edu.cn](https://www.ep.tsinghua.edu.cn/en/info/1006/1177.htm?utm_source=chatgpt.com))

I do **not** currently have a clean openly indexed full-text copy of the 2021 JINST paper from which I am willing to invent or paraphrase its exact field-recovery equations. The proper article is the DOI link above. Since you are going to open it yourself, this is actually ideal: once you have it in front of you, we can go equation by equation without guessing.

But conceptually, what has been added is clear:

\[
\boxed{
\text{field seen by event }n
\rightarrow
\text{avalanche }n
\rightarrow
q_n
\rightarrow
\text{field perturbation}
\rightarrow
\text{recovery}
\rightarrow
\text{field seen by event }n+1.
}
\]

And the single-event avalanche machinery already documented by this group in Wang 2018 tells us what sits inside the “avalanche” box.

---

# The two different meanings of “space charge”

There is a subtle nomenclature issue here that I want you to watch carefully while reading these articles.

There is **space charge inside one avalanche**:

\[
\rho_{\rm av}(x,t)
\rightarrow
E_{\rm av}(x,t)
\]

which saturates the multiplication on nanosecond scales.

And there is **charge deposited on or transported into the resistive electrodes**, which changes the macroscopic gap voltage experienced by later avalanches.

These are not the same phenomenon.

The first controls

\[
q_{\rm avalanche}.
\]

The second controls

\[
E_{\rm gap}(t)
\]

under rate.

A realistic high-rate MRPC simulation needs both.

Schematically:

\[
E_{\rm gap}
\]

determines the microscopic avalanche,

\[
E_{\rm gap}
\rightarrow
\alpha,\eta
\rightarrow
\text{avalanche}
\rightarrow q,
\]

while the resulting \(q\) modifies the longer-timescale gap field,

\[
q
\rightarrow
\text{electrode charging}
\rightarrow
E_{\rm gap}.
\]

So there are **nested feedback loops**.

That, in my view, is the central intellectual structure of this entire literature.

---

# Only now: comparison with your present model

Your present model has already done something relatively sophisticated on the **slow side** of this separation.

You solve

\[
\boxed{
\mathbf C\dot{\mathbf V}
+
\mathbf G\mathbf V
=
\mathbf I_{\rm load}(\mathbf V)
}
\]

on a spatially resolved \(x-z\) resistive/dielectric geometry.

The event-rate source is

\[
j(x,t)
=
\Phi\,
\bar q_{\rm dep}
\left(E_{\rm eff}(x,t)\right).
\]

Therefore your current structure is essentially

\[
E_{\rm gap}(x,t)
\rightarrow
\bar q_{\rm dep}(E)
\rightarrow
j
\rightarrow
\text{distributed EQS charging}
\rightarrow
E_{\rm gap}(x,t).
\]

This is already much more spatially sophisticated than Carboni's

\[
V_{\rm gap}=V_0-RI
\]

or a single Abbrescia-style local RC cell.

Where your model is presently weak is specifically the box

\[
\boxed{
E
\longrightarrow
\bar q_{\rm dep}(E).
}
\]

Right now that box is a phenomenological closure.

Everything we have just discussed says that, microscopically, that box should really contain something like

\[
E
\rightarrow
\{\alpha(E),\eta(E),v(E),D(E)\}
\]

plus

\[
\text{primary ionization}
\]

plus stochastic branching,

plus avalanche space charge,

which finally gives a distribution

\[
\boxed{
P(q_{\rm dep}|E).
}
\]

And only after averaging over that distribution do you obtain the quantity needed by your macroscopic solver:

\[
\boxed{
\bar q_{\rm dep}(E)
=
\int q\,P(q|E)\,dq.
}
\]

Then your existing equation

\[
j=\Phi\bar q_{\rm dep}(E)
\]

becomes extremely defensible.

This is why I would **not** replace your present EQS solver with an event-by-event Garfield simulation.

They solve different scales of the problem.

A natural architecture is:

\[
\boxed{
\text{microscopic avalanche MC}
\quad\longrightarrow\quad
\bar q_{\rm dep}(E)
\quad\longrightarrow\quad
\text{your distributed 2D EQS solver}.
}
\]

For mean rate-induced field redistribution, that may be all you need.

If later you want efficiency and time resolution, then the mean alone is insufficient. You would retain something closer to

\[
P(q,t_{\rm threshold}|E)
\]

or simulate events from the microscopic distribution.

But for **the problem you are currently solving — field redistribution around spacers under flux — the most immediate missing physics is not a full event simulation inside every EQS timestep. It is a physically justified \(q_{\rm dep}(E)\).**

That is exactly where these papers can help us.

When you have looked through them, I suggest we start with **Riegler/Lippmann 2003–04 and Wang 2018**, specifically their avalanche equations. Then we can reconstruct the avalanche algorithm ourselves on paper, step by step, before touching your code. After that, Liu 2021 will be much easier to read because we will know exactly which part of its machinery is genuinely new.

---

## User

**the D. González-Díaz, P. Fonte, J.A. Garzón, A. Mangiarotti — “An analytical description of rate effects in timing RPCs,” Nucl. Phys. B Proc. Suppl. 158 (2006) 111–117. is not correctly linked**

## Assistant

You’re right. The previous link was wrong.

The correct bibliographic entry is:

**D. González-Díaz, P. Fonte, J.A. Garzón, A. Mangiarotti, “An analytical description of rate effects in timing RPCs,” Nuclear Physics B - Proceedings Supplements 158 (2006) 111–117.** ([researchgate.net](https://www.researchgate.net/publication/243354782_An_analytical_description_of_rate_effects_in_timing_RPCs?utm_source=chatgpt.com))

Correct DOI:

**10.1016/j.nuclphysbps.2006.07.026** ([researchgate.net](https://www.researchgate.net/publication/243354782_An_analytical_description_of_rate_effects_in_timing_RPCs?utm_source=chatgpt.com))

And the proper ScienceDirect article identifier is:

**PII: S092056320600435X**

[ScienceDirect article page](https://www.sciencedirect.com/science/article/pii/S092056320600435X?utm_source=chatgpt.com)

[DOI resolver](https://doi.org/10.1016/j.nuclphysbps.2006.07.026?utm_source=chatgpt.com)

There is also independent confirmation of this exact citation and PII in a later RPC thesis bibliography. ([amsdottorato.unibo.it](https://amsdottorato.unibo.it/id/eprint/8538/1/Carnesecchi_PhD2018.pdf?utm_source=chatgpt.com))

The incorrect part in my earlier answer was the INSPIRE link: it pointed to a **different later paper that merely cites González-Díaz et al.**, not to the 2006 paper itself.

---

## User

in At very high flux they show that \(V_{\rm gap}\) approaches the avalanche threshold \(V_T\), and consequently the current saturates at approximately
I_{\max}
=
\frac{V_0-V_T}{R}.
\] :chatgpt-content-reference{index="33"}


Very simple. Very illuminating.

But no local spatial field, no transient relaxation, no spacer, no event-level avalanche statistics.

---

# Abbrescia: now individual avalanches matter

Abbrescia's 2004 paper makes the next conceptual move: rather than treating irradiation as only a continuous DC current, it couples the **discharging and recharging of the electrode** to avalanche events. The paper presents this explicitly as an extension of static RPC simulations to non-negligible particle rate. :chatgpt-content-reference{index="34"}

Lippmann et al. later summarize Abbrescia's construction particularly clearly: an avalanche partially discharges a small local capacitor; that capacitor subsequently recharges with the characteristic RPC time constant. :chatgpt-content-reference{index="35"}

So think:

\[
\text{event }1
\rightarrow q_1
\rightarrow V_{\rm gap}\downarrow.
Then during the interval before event 2; the response didnt render properly. Render it again from there, please

## Assistant

At very high flux they show that \(V_{\rm gap}\) approaches the avalanche threshold \(V_T\), and consequently the current saturates at approximately

\[
I_{\max}
=
\frac{V_0-V_T}{R}.
\]

Very simple. Very illuminating.

But there is still **no local spatial field, no transient relaxation, no spacer geometry, and no event-level avalanche statistics**.

---

# Abbrescia: now individual avalanches matter

Abbrescia's 2004 paper makes the next conceptual move: instead of treating irradiation only as a continuous DC current, it couples the **discharging and recharging of the electrode** to individual avalanche events.

The intuitive picture is that an avalanche deposits charge and locally reduces the effective gap voltage.

So:

\[
\text{event }1
\rightarrow
q_1
\rightarrow
V_{\rm gap}\downarrow.
\]

Then, during the interval before event 2, the resistive electrode recharges:

\[
V_{\rm gap}(t)
\rightarrow
V_{\rm nominal}.
\]

If the second particle arrives before complete recovery, it sees a different field:

\[
E_2 < E_1,
\]

and therefore produces a different avalanche:

\[
q_2=q(E_2).
\]

The resulting chain is

\[
E_n
\rightarrow
q_n
\rightarrow
\Delta V_n
\rightarrow
\text{recovery}
\rightarrow
E_{n+1}.
\]

This is a much more physical picture of rate effects than simply imposing a stationary current.

The rate dependence now comes from the **history of individual avalanche arrivals**.

For very low rate,

\[
\Delta t_{\rm events}
\gg
\tau_{\rm recovery},
\]

so each event essentially sees the nominal field.

At increasing rate,

\[
\Delta t_{\rm events}
\lesssim
\tau_{\rm recovery},
\]

and successive avalanches begin to occur before the detector has fully recharged.

That creates a feedback loop:

\[
E\downarrow
\Rightarrow
q(E)\downarrow
\Rightarrow
\text{smaller subsequent voltage drop}.
\]

So the detector tends toward a rate-dependent dynamical regime rather than simply collapsing indefinitely.

---

# González-Díaz et al.: treat the field fluctuations statistically

The González-Díaz/Fonte/Garzón/Mangiarotti paper takes this idea and develops an analytical description of the field fluctuations produced by repeated avalanches.

The important conceptual step is that, under finite irradiation rate, the local gap field is not necessarily one deterministic number

\[
E(\Phi).
\]

Instead, because avalanche arrivals and avalanche charges fluctuate, one should think in terms of a distribution

\[
P(E\mid \Phi).
\]

That matters because avalanche multiplication is highly nonlinear.

In general,

\[
\boxed{
\left\langle q(E)\right\rangle
\neq
q\!\left(\left\langle E\right\rangle\right)
}
\]

and similarly

\[
\left\langle G(E)\right\rangle
\neq
G\!\left(\left\langle E\right\rangle\right).
\]

Near the operational threshold this can be particularly important.

Suppose the field fluctuates around a mean value. Some events encounter

\[
E>E_{\rm mean},
\]

and produce relatively large avalanches, while others encounter

\[
E<E_{\rm mean},
\]

and may produce very small or even undetectable avalanches.

So a model that uses only the average field can miss part of the efficiency and charge distribution.

This paper is therefore an important conceptual bridge between a deterministic average-current model and a fully event-by-event Monte Carlo.

---

# Lippmann/Riegler: replace the arbitrary local RC with Maxwell

The next improvement is especially relevant to what you are doing.

A local capacitor model assumes something like

\[
V(t)-V_0
\propto
e^{-t/\tau},
\]

with one characteristic recovery time.

But a real RPC is a spatially distributed resistive/dielectric system.

Lippmann and Riegler therefore calculate the **time-dependent electric field produced by charge deposited on a resistive electrode** using the quasi-static Maxwell equations.

Instead of one effective resistor and one capacitor, the detector has many spatial modes.

Schematically,

\[
\text{deposited surface charge}
\rightarrow
\text{current redistribution inside resistive plates}
\rightarrow
V(x,t)
\rightarrow
E(x,t).
\]

The relaxation is consequently not characterized by one unique exponential time constant.

Rather, the response contains a distribution of spatial relaxation modes:

\[
V(x,t)
=
\sum_k
A_k(x)e^{-t/\tau_k}.
\]

This is a major conceptual advance.

The avalanche can still be represented as a localized charge-deposition event, but the detector response after that event is determined by the electrodynamics of the complete resistive structure.

That is much closer to the philosophy of your current solver.

---

# Wang 2018: microscopic MRPC avalanche simulation

Now switch scales.

The Wang et al. paper is primarily concerned with what happens **inside one MRPC event**.

Its chain is approximately

\[
\text{incident particle}
\rightarrow
\text{energy deposition}
\rightarrow
\text{primary electrons}
\rightarrow
\text{avalanche multiplication}
\rightarrow
\text{induced signal}
\rightarrow
\text{electronics}.
\]

For the primary ionization, Geant4 provides the deposited energy. The deposited energy is converted into primary electron-ion pairs.

The avalanche then grows according to the field-dependent gas transport coefficients

\[
\alpha(E),
\qquad
\eta(E),
\qquad
v_d(E),
\]

obtained from Magboltz.

The mean multiplication law is

\[
\frac{d\bar n}{dx}
=
[\alpha(E)-\eta(E)]\bar n,
\]

so in uniform field,

\[
\bar n(x)
=
n_0
\exp\left[
(\alpha-\eta)x
\right].
\]

But the actual simulation is stochastic rather than simply using this average exponential.

For an avalanche containing \(n\) electrons, in a small distance \(dx\),

\[
P_{\rm ionization}
\sim
n\alpha\,dx,
\]

while

\[
P_{\rm attachment}
\sim
n\eta\,dx.
\]

Therefore the electron population evolves as a stochastic birth/death process.

This produces a distribution

\[
P(N_{\rm avalanche}),
\]

rather than one deterministic avalanche size.

---

# Avalanche saturation

Pure Townsend multiplication cannot continue indefinitely.

If

\[
\alpha-\eta>0,
\]

then formally

\[
N(x)
\propto
e^{(\alpha-\eta)x}.
\]

Without any saturation mechanism, the predicted avalanche charge becomes unrealistically large.

There are two principal approaches in the literature.

## Phenomenological saturation

The simpler solution is to impose an approximate upper avalanche size:

\[
N_{\rm avalanche}
\lesssim
N_{\rm sat}.
\]

Wang et al. use a value of order

\[
N_{\rm sat}\sim10^6
\]

electrons, motivated by the point where the avalanche's own electric field becomes comparable to the applied field.

So one can think schematically of

\[
N_{\rm final}
=
\min
\left(
N_{\rm stochastic},
N_{\rm sat}
\right).
\]

This is computationally cheap but phenomenological.

---

# Lippmann/Riegler: self-consistent space-charge saturation

The more physical calculation explicitly includes the electric field generated by the avalanche itself:

\[
\mathbf E_{\rm total}
=
\mathbf E_{\rm applied}
+
\mathbf E_{\rm space\,charge}.
\]

The avalanche charge distribution creates its own field.

That modified local field changes

\[
\alpha(E),
\qquad
\eta(E),
\qquad
v_d(E).
\]

Therefore the feedback loop is

\[
N
\rightarrow
\rho_{\rm avalanche}
\rightarrow
\mathbf E_{\rm SC}
\rightarrow
E_{\rm local}
\rightarrow
\alpha(E),\eta(E)
\rightarrow
N.
\]

As the avalanche grows,

\[
N\uparrow
\]

causes the space-charge field to increase,

\[
E_{\rm SC}\uparrow,
\]

which reduces the field in part of the avalanche,

\[
E_{\rm core}\downarrow,
\]

so that

\[
\alpha(E)-\eta(E)\downarrow.
\]

Eventually the effective multiplication becomes very weak or attachment can dominate:

\[
\eta>\alpha.
\]

The avalanche therefore suppresses its own growth.

That is the physical origin of saturation.

---

# Signal induction is a separate problem

After calculating the actual moving avalanche charge, the induced current on the readout is computed using the weighting field.

The Ramo relation is essentially

\[
i(t)
=
q\,
\mathbf v(t)\cdot
\mathbf E_W,
\]

up to the chosen weighting-potential normalization.

Crucially,

\[
\mathbf E_W
\]

is **not** the electric field that drives the avalanche.

There are two different fields:

\[
\mathbf E_{\rm physical}
\]

controls multiplication and drift, while

\[
\mathbf E_W
\]

controls signal induction.

Then the current is passed through an electronics model:

\[
i(t)
\rightarrow
V_{\rm electronics}(t)
\rightarrow
\text{threshold crossing}
\rightarrow
t_{\rm measured}.
\]

This is how the microscopic avalanche simulation ultimately produces efficiency and timing resolution.

---

# Liu 2021: connect microscopic avalanche physics with rate-dependent field recovery

This is where the two sides of the literature finally meet.

At the single-event level:

\[
E_{\rm gap}
\rightarrow
\alpha,\eta,v_d
\rightarrow
\text{primary avalanche}
\rightarrow
q_{\rm avalanche}.
\]

But at finite particle rate, that avalanche charge modifies the detector state.

So event \(n\) gives

\[
q_n,
\]

which changes the internal field:

\[
q_n
\rightarrow
E_{\rm gap}(t).
\]

Then event \(n+1\) sees the resulting field:

\[
E_{n+1}
=
E_{\rm gap}(t_{n+1}).
\]

Its avalanche distribution therefore differs:

\[
P(q_{n+1}\mid E_{n+1})
\neq
P(q_n\mid E_n).
\]

The complete structure is

\[
\boxed{
E_n
\rightarrow
\text{microscopic avalanche}
\rightarrow
q_n
\rightarrow
\text{electrode charging}
\rightarrow
\text{field recovery}
\rightarrow
E_{n+1}.
}
\]

This is the conceptual bridge between microscopic avalanche simulation and macroscopic high-rate behavior.

---

# Two different kinds of “space charge”

This distinction is essential when reading these papers.

### 1. Avalanche space charge

During one avalanche:

\[
\rho_{\rm avalanche}
\rightarrow
\mathbf E_{\rm SC}.
\]

Timescale:

\[
\text{nanoseconds}.
\]

Its role is principally to limit avalanche multiplication.

It determines

\[
q_{\rm avalanche}.
\]

### 2. Deposited charge / resistive-electrode charging

After the avalanche:

\[
q_{\rm deposited}
\rightarrow
V_{\rm electrode}
\rightarrow
E_{\rm gap}.
\]

Timescale:

\[
\mu{\rm s}
\rightarrow
{\rm ms}
\rightarrow
{\rm s},
\]

or considerably longer depending on the resistivity and geometry.

Its role is to determine the field seen by subsequent particles.

These are two nested feedback loops:

\[
\boxed{
\text{fast avalanche feedback}
}
\]

inside

\[
\boxed{
\text{slow detector-recovery feedback}.
}
\]

---

# Only now: connection with your current model

Your current solver already has a sophisticated representation of the **slow feedback loop**.

You solve

\[
\boxed{
\mathbf C\dot{\mathbf V}
+
\mathbf G\mathbf V
=
\mathbf I_{\rm load}(\mathbf V).
}
\]

The effective field determines the deposited charge closure:

\[
E_{\rm eff}(x,t)
\rightarrow
q_{\rm dep}(E_{\rm eff}),
\]

and therefore

\[
j(x,t)
=
\Phi
q_{\rm dep}
\left(E_{\rm eff}(x,t)\right).
\]

That current then changes the potential distribution:

\[
j
\rightarrow
V(x,z,t)
\rightarrow
E_{\rm eff}(x,t).
\]

So your macroscopic feedback loop is already

\[
\boxed{
E
\rightarrow
q_{\rm dep}(E)
\rightarrow
j
\rightarrow
\text{distributed EQS response}
\rightarrow
E.
}
\]

The comparatively weak part is the mapping

\[
\boxed{
E
\rightarrow
q_{\rm dep}(E).
}
\]

At present this is phenomenological.

The microscopic literature tells us what should ultimately live inside that box:

\[
E
\rightarrow
\alpha(E),\eta(E),v_d(E),D(E)
\]

plus

\[
\text{primary ionization statistics}
\]

plus

\[
\text{stochastic avalanche multiplication}
\]

plus

\[
\text{avalanche space charge}.
\]

Together, these generate a charge distribution

\[
P(q_{\rm dep}\mid E).
\]

The quantity required by your present continuum solver is then

\[
\boxed{
\overline{q}_{\rm dep}(E)
=
\int
q\,
P(q\mid E)\,dq.
}
\]

and therefore

\[
\boxed{
j
=
\Phi
\overline q_{\rm dep}(E).
}
\]

That is why I think the clean route is **not** to replace your EQS solver with an event-by-event microscopic simulation.

Instead:

\[
\boxed{
\text{microscopic avalanche simulation}
\rightarrow
P(q|E)
\rightarrow
\overline q(E)
\rightarrow
\text{your EQS solver}.
}
\]

For the high-rate field-distribution problem you are currently studying, that gives a very natural separation of scales.

If later you want timing and detection efficiency as well, then retaining only the mean

\[
\overline q(E)
\]

will no longer be enough; you would need more of the distribution

\[
P(q,t_{\rm threshold}\mid E).
\]

But for the present purpose—**predicting the slow field redistribution produced by irradiation**—a physically derived

\[
\overline q_{\rm dep}(E)
\]

is the central missing ingredient.

---

## User

A model for RPC detectors operating at high rate; The dynamic behaviour of Resistive Plate Chambers; An analytical description of rate effects in timing RPCs, Rate effects in Resistive Plate Chambers, and Simulation of MRPC performance under different counting
rates are CRUCIAL. Give me a bib file with those references

## Assistant

Done. I verified the metadata, including the corrected González-Díaz paper and the Lippmann–Riegler–Kalweit authorship. ([research.manchester.ac.uk](https://research.manchester.ac.uk/en/publications/a-model-for-rpc-detectors-operating-at-high-rate/?utm_source=chatgpt.com))

[Download the BibTeX file](sandbox:/mnt/data/rpc_high_rate_crucial_references.bib)

---

## User

one quick doubt before getting more in depth. In the lippman work, the montecarlo is based on what is the field that an electron sees in the gap considering a randomly distributed number of charges in the surface of the glass electrode, right?

## Assistant

Almost, but with one important correction.

In the **Lippmann–Riegler–Kalweit rate-effect Monte Carlo**, they do indeed construct the **instantaneous gas-gap field at a new avalanche position from the superposition of the fields generated by previously deposited avalanche charges on the resistive-electrode surfaces**. Those charges are produced at random positions and times according to the irradiation process. ([sciencedirect.com](https://www.sciencedirect.com/science/article/abs/pii/S0920563206004385?utm_source=chatgpt.com))

So schematically, for a new event at position \(\mathbf r\) and time \(t\),

\[
E_{\rm gap}(\mathbf r,t)
=
E_0
+
\sum_i
\Delta E_i(\mathbf r-\mathbf r_i,t-t_i),
\]

where each previous avalanche \(i\) deposited a surface charge at \(\mathbf r_i\) and time \(t_i\), and \(\Delta E_i\) is given by their analytic quasi-static solution for the time-dependent field of a point charge on the resistive plate. ([sciencedirect.com](https://www.sciencedirect.com/science/article/abs/pii/S0920563206004385?utm_source=chatgpt.com))

The subtle correction is: they are not literally tracking a microscopic electron through a granular random landscape of individual surface charges in the same sense as their **avalanche space-charge Monte Carlo**. In the rate-effect paper, the key quantity is the **macroscopic local gap field seen by a newly arriving avalanche**, obtained by superposition of the residual perturbations from previous deposited charges.

So the Monte Carlo is more like:

\[
\text{random event position/time}
\]

\[
\Downarrow
\]

\[
\text{evaluate local }E_{\rm gap}
=
E_0+\sum_i \Delta E_i
\]

\[
\Downarrow
\]

\[
\text{generate avalanche charge }q(E_{\rm gap})
\]

\[
\Downarrow
\]

\[
\text{deposit new }\pm q\text{ on electrode surfaces}
\]

\[
\Downarrow
\]

\[
\text{that charge contributes to the field of future events.}
\]

And the clever part is that each deposited charge does **not** simply decay as

\[
q(t)=q_0e^{-t/\tau}.
\]

Their exact quasi-static solution gives a spatially dependent field perturbation with a **continuous distribution of relaxation times**. That is one of the main advances over Abbrescia's local single-\(RC\) cell model. ([sciencedirect.com](https://www.sciencedirect.com/science/article/abs/pii/S0920563206004385?utm_source=chatgpt.com))

So your intuition is basically right:

\[
\boxed{
\text{the local field for a new avalanche is determined by the random history of previous surface-charge deposits.}
}
\]

But I would phrase it as **“the avalanche sees the superposed macroscopic field produced by the stochastic surface-charge history”**, rather than “each electron sees randomly distributed individual charges.”

That distinction will matter a lot when we compare it to your continuum source \(j=\Phi q(E)\).

---

## User

but my model already kinda accounts for this, because i am introducing a current in the surface

## Assistant

Yes — **that is essentially what your model is already doing, but in the continuum/mean-field limit rather than event by event.**

In Lippmann's Monte Carlo, you can think of the source as a sequence of discrete deposits:

\[
q_1\delta(\mathbf r-\mathbf r_1)\delta(t-t_1),
\quad
q_2\delta(\mathbf r-\mathbf r_2)\delta(t-t_2),
\quad \ldots
\]

Each one perturbs the field, and all previous perturbations are superposed when the next avalanche arrives.

Your model replaces that stochastic sequence by its average surface current density:

\[
\boxed{
j(x,t)=\Phi\,\bar q_{\rm dep}(E(x,t))
}
\]

and injects that current at the gas/glass interfaces.

So instead of

\[
\sum_i q_i\,\delta(x-x_i)\delta(t-t_i),
\]

you effectively use something like

\[
\left\langle
\sum_i q_i\,\delta(x-x_i)\delta(t-t_i)
\right\rangle
\longrightarrow
j(x,t).
\]

Then your equation

\[
\mathbf C\dot{\mathbf V}
+
\mathbf G\mathbf V
=
\mathbf I_{\rm load}
\]

evolves the resulting potentials and fields.

There is an important subtlety: you do **not** explicitly store a separate surface-charge variable \(\sigma_s(x,t)\). But the electrical effect of accumulated charge is already encoded implicitly through the capacitive term

\[
\mathbf C\dot{\mathbf V}.
\]

In other words,

\[
\text{surface current injection}
\rightarrow
\text{charge accumulation}
\rightarrow
V(x,z,t)
\rightarrow
E(x,z,t).
\]

So from the point of view of the **slow high-rate field redistribution**, your model is already very close in spirit to Lippmann.

The main thing you lose by using the continuum source is the stochastic structure:

\[
\boxed{
\text{Lippmann: } \{x_i,t_i,q_i\}
\qquad
\text{vs.}
\qquad
\text{your model: } \Phi\,\langle q(E)\rangle
}
\]

That means you do not currently get local event-to-event field fluctuations,

\[
P(E|\Phi),
\]

or correlations such as a new avalanche landing very close to a recent one.

But if your purpose is the **mean field distortion at sustained flux**, then your current formulation is basically the deterministic ensemble-average counterpart of that Monte Carlo picture.

And this is why I think your weakest remaining ingredient is not the recovery/current-redistribution side. It is much more specifically:

\[
\boxed{
E \rightarrow \bar q_{\rm dep}(E)
}
\]

because Lippmann-like field history is already represented, in averaged form, by your EQS solver.

---

## User

but how does lippman calculate the q(E)? they do a montecarlo of every avalanche?

## Assistant

No — and this is the important point.

In the **2006 Lippmann–Riegler–Kalweit rate-effects Monte Carlo**, they are **not rerunning the detailed microscopic avalanche Monte Carlo for every irradiation event**.

Instead, they separate the calculation into two layers.

The rate Monte Carlo determines the local field from the history of deposited charges:

\[
E_{\rm local}(t)
=
E_0+\sum_i \Delta E_i(t,\mathbf r_i).
\]

Then they need to assign an avalanche charge corresponding to that local field. For this, they use a **pre-existing simulated relation between average total avalanche charge and applied HV / field**. Their presentation says explicitly:

> “For the average total signal charge as a function of the HV we use simulated data.”

They then assume a simple **box-shaped charge distribution from \(0\) to \(2\langle Q\rangle\)** around that field-dependent mean. ([web-docs.gsi.de](https://web-docs.gsi.de/~lippmann/files/presentations/gsi-2005.pdf))

So schematically their rate code is closer to:

\[
E_{\rm local}
\longrightarrow
\langle Q\rangle(E_{\rm local})
\]

followed by sampling

\[
Q \sim P(Q\mid E_{\rm local}),
\]

where in that implementation \(P\) is taken as a simple uniform distribution,

\[
Q\in[0,\,2\langle Q\rangle].
\]

Then that sampled \(Q\) is deposited on the resistive surface and contributes to the field seen by future events. ([web-docs.gsi.de](https://web-docs.gsi.de/~lippmann/files/presentations/gsi-2005.pdf))

So the loop is:

\[
\boxed{
E_{\rm local}
\rightarrow
\text{lookup/precomputed }\langle Q\rangle(E)
\rightarrow
\text{sample }Q
\rightarrow
\text{deposit }Q
\rightarrow
E_{\rm future}.
}
\]

The **detailed avalanche Monte Carlo exists separately** in their earlier work. There they explicitly simulate primary clusters, electron multiplication, diffusion and the avalanche's own space-charge field. That microscopic calculation reproduces charge spectra and avalanche saturation. ([cds.cern.ch](https://cds.cern.ch/record/725896/files/cer-002439467.pdf?utm_source=chatgpt.com))

So conceptually they do something very close to what I think is natural for your project:

\[
\boxed{
\text{microscopic avalanche simulation}
\rightarrow
Q(E)
}
\]

and then use that result inside a much cheaper long-timescale rate calculation.

The difference is that Lippmann keeps some event-to-event stochasticity by drawing individual \(Q_i\), whereas your present source uses essentially the ensemble mean:

\[
j=\Phi\,\bar q(E).
\]

That is why their architecture is particularly relevant to you: **you probably do not need to simulate every avalanche inside your EQS timestep either.** You can calculate a physically grounded \(\bar q(E)\) separately and feed it into the continuum solver.

---

## User

oh ok so indeed they use a q vs HV EVENT BY EVENT; but the q vs HV relation is precomputed?

## Assistant

Exactly.

In the **rate-effects Monte Carlo**, the event-by-event part uses a **precomputed mean charge-vs-HV relation**:

\[
\langle Q\rangle=\langle Q\rangle(V_{\rm gap})
\]

or equivalently

\[
\langle Q\rangle=\langle Q\rangle(E_{\rm gap}).
\]

That relation is not recomputed microscopically during every rate-MC event. Lippmann’s presentation states explicitly:

> “For the average total signal charge as a function of the HV we use simulated data.”

Then, for each event, they sample an actual charge from a simple box distribution:

\[
Q \sim U\!\left(0,\,2\langle Q\rangle\right).
\]

So the runtime loop is:

\[
E_{\rm local}
\rightarrow
\langle Q\rangle(E_{\rm local})
\rightarrow
Q_i\ \text{sampled event by event}
\rightarrow
\text{deposit }Q_i
\rightarrow
\text{update field for future events}.
\]

The expensive microscopic avalanche physics had already been studied in their earlier detailed avalanche simulations, including space charge. The rate simulation then uses that result as a lookup/parameterization rather than rerunning the full avalanche every time. ([web-docs.gsi.de](https://web-docs.gsi.de/~lippmann/files/presentations/rpc-2005.pdf?utm_source=chatgpt.com))

So yes: **event-by-event \(Q\), but from a precomputed \(Q\)-versus-field/HV relation.** That architecture is very close to what would make sense for your model.

---

## User

but they update E(t) event by event as well?

## Assistant

Yes. In the **rate-effects Monte Carlo**, they update the field with time as the event history evolves. ([web-docs.gsi.de](https://web-docs.gsi.de/~lippmann/files/paper/NPhysB-2006-158-127.pdf?utm_source=chatgpt.com))

The algorithm is essentially:

\[
\boxed{
E_{\rm tot}(t)
=
E_0+\sum_i E_{z,i}(r,z,t-t_i)
}
\]

where each previous event \(i\) left a deposited charge \(Q_i\) on the resistive surface at some position and time \(t_i\). The field contribution of every such deposited charge evolves with time according to their analytic quasi-static solution. ([web-docs.gsi.de](https://web-docs.gsi.de/~lippmann/files/paper/NPhysB-2006-158-127.pdf?utm_source=chatgpt.com))

Their presentation describes the Monte Carlo very explicitly:

- At each time step \(\Delta t\), they generate a number of new charge deposits according to the rate \(R\), area \(A\), and \(\Delta t\).
- Those charges are distributed randomly on the resistive surface.
- They calculate the \(z\)-component of the field from **all charges still contributing** and add it to the applied field:
  \[
  E_{\rm tot}=E_0+\sum E_z.
  \]
- Old charges are kept in the simulation until their field contribution becomes negligible. ([web-docs.gsi.de](https://web-docs.gsi.de/~lippmann/files/presentations/rpc-2005.pdf?utm_source=chatgpt.com))

So yes: **the detector field is dynamically updated as the stochastic sequence of events accumulates and relaxes.**

But one nuance: in that implementation the basic Monte Carlo step is a **time step**, not necessarily “solve exactly after each individual avalanche and then advance to the next one.” Within each \(\Delta t\), they generate the appropriate number of new deposits from the Poisson/rate process. Conceptually, though, it is event-history based.

So the full logic is:

\[
E(t)
\rightarrow
\langle Q\rangle(E)
\rightarrow
Q_i
\rightarrow
\text{deposit }Q_i
\rightarrow
E(t+\Delta t)
\rightarrow \cdots
\]

and this is why the comparison to your model is so close:

\[
\text{Lippmann: discrete stochastic charges}
\]

versus

\[
\text{yours: continuous mean current }j=\Phi\bar q(E).
\]

The field-recovery physics is conceptually very similar; what differs most is **discrete-event fluctuations versus continuum averaging**.

---

## User

the maxwell equations are used then for the spread of the charges in the surface?

## Assistant

Yes, essentially — but more precisely, Maxwell’s equations are used to calculate the **time-dependent electric-field response produced by a deposited surface charge as current flows through the resistive plate**, rather than to impose a separate “surface diffusion” law by hand.

Their starting point is a point charge \(Q\) placed at the gas/resistive-electrode interface. That charge creates an electric field inside the resistive material. Because the plate has finite conductivity,

\[
\mathbf J=\sigma \mathbf E,
\]

current then flows in the plate, so the original surface-charge perturbation relaxes and its associated field in the gas changes with time. Lippmann et al. explicitly state that this is obtained in the **quasi-static approximation of Maxwell’s equations**. ([web-docs.gsi.de](https://web-docs.gsi.de/~lippmann/files/paper/NPhysB-2006-158-127.pdf?utm_source=chatgpt.com))

The useful mental picture is therefore

\[
Q_{\rm deposited}
\rightarrow
\mathbf E_{\rm plate}
\rightarrow
\mathbf J=\sigma\mathbf E
\rightarrow
\text{redistribution/neutralization of charge}
\rightarrow
\mathbf E_{\rm gas}(r,t).
\]

So yes, the field perturbation from a deposited charge effectively **spreads laterally and decays with time**, because conduction currents redistribute charge in the resistive electrode. But they do not simulate individual charge carriers crawling over the glass surface. They solve the macroscopic electromagnetic response.

Mathematically, their trick is particularly elegant: starting from the electrostatic solution for a dielectric with permittivity \(\epsilon\), the quasi-static conductive solution can be obtained in Laplace space by replacing

\[
\epsilon
\quad\longrightarrow\quad
\epsilon+\frac{\sigma}{s},
\]

and then performing the inverse Laplace transform. ([web-docs.gsi.de](https://web-docs.gsi.de/~lippmann/files/presentations/rpc-2005.pdf?utm_source=chatgpt.com))

That gives them a Green-function-like response

\[
\Delta E_z(r,z,t;Q)
\]

for **one deposited point charge**. Then the Monte Carlo just superposes many such responses:

\[
E_z(\mathbf r,t)
=
E_0+
\sum_i
\Delta E_z(\mathbf r-\mathbf r_i,t-t_i;Q_i).
\]

This is why their method is so close conceptually to yours. They calculate the field evolution caused by **discrete surface-current/charge injections using a Maxwell-derived response function**; you solve the corresponding **distributed EQS PDE/network directly under a continuous surface current density**. ([web-docs.gsi.de](https://web-docs.gsi.de/~lippmann/files/paper/NPhysB-2006-158-127.pdf?utm_source=chatgpt.com))

So I would phrase it as:

\[
\boxed{\text{Maxwell equations determine how each deposited surface-charge perturbation redistributes and relaxes through the resistive structure.}}
\]

Not merely “how charge spreads along the surface,” because part of the physics is conduction **through the bulk resistive electrode** as well.

---

## User

what number of dimensions they consider for the maxwell?

## Assistant

Physically, their Maxwell solution is **3D**, but because the geometry is an infinite planar RPC and the source is a point charge, it has **cylindrical symmetry** around that charge.

So they reduce the spatial dependence from

\[
(x,y,z)
\]

to

\[
(r,z),
\qquad
r=\sqrt{x^2+y^2}.
\]

The field from one deposited charge is therefore written as

\[
E_z^{\rm dyn}(r,z,t),
\]

with no azimuthal dependence. The paper explicitly places a point charge at \(r=0,z=0\), derives the field as a function of radial distance \(r\), depth \(z\), and time, and then uses that solution in the Monte Carlo. ([web-docs.gsi.de](https://web-docs.gsi.de/~lippmann/files/paper/NPhysB-2006-158-127.pdf))

So I would describe it as:

\[
\boxed{\text{3D physics solved analytically in a 2D axisymmetric }(r,z)\text{ representation}.}
\]

Then in the Monte Carlo they distribute avalanche deposits randomly over a **2D detector surface**—they use a \(3\times3\ {\rm cm^2}\) area—and for each deposited charge compute its radial distance \(r_n\) from the observation point. The total field is

\[
E_z^{\rm MC}(t)
=
\sum_n
Q_n\,
E_z^{\rm dyn}(r_n,z_0,t-t_n).
\]

So the random event positions are genuinely two-dimensional on the electrode plane, even though the Green function only needs the scalar radial distance \(r_n\) because of symmetry. ([web-docs.gsi.de](https://web-docs.gsi.de/~lippmann/files/paper/NPhysB-2006-158-127.pdf))

This is one significant difference from your present solver: yours is a genuine **Cartesian 2D \(x-z\)** model, implicitly assuming translational invariance in \(y\). Lippmann's point-charge response instead retains the lateral spreading corresponding to a real **2D electrode surface** through the radial coordinate \(r\).

---

## User

but can the charges in their model enter inside the glass or are only ditributed in the surface?

## Assistant

In their model, the **avalanche charge is deposited on the gas–resistive-plate interface**, and they do **not** then treat that deposited charge as a population of carriers physically diffusing into the glass.

What happens instead is:

\[
Q_{\rm surface}
\rightarrow
\mathbf E_{\rm glass}
\rightarrow
\mathbf J_{\rm glass}=\sigma \mathbf E
\rightarrow
\text{bulk conduction}
\rightarrow
Q_{\rm surface}\ \text{is progressively neutralized/relaxed}.
\]

They explicitly start from a point charge \(Q\) sitting at the surface \(z=0\) of the resistive plate. That charge creates a field inside the resistive material; because the material has finite conductivity, charges flow in the bulk and progressively “destroy” the deposited surface charge, changing the gas-gap field with time. ([web-docs.gsi.de](https://web-docs.gsi.de/~lippmann/files/paper/NPhysB-2006-158-127.pdf?utm_source=chatgpt.com))

So there are two different things:

- **Source charge:** placed on the surface.
- **Relaxation current:** flows through the **bulk** resistive plate.

They are not modeling something like

\[
Q_{\rm surface}\rightarrow \rho_q(x,y,z,t)
\]

with an explicit volumetric charge-cloud transport equation inside the glass.

Instead, the glass response is continuum Ohmic conduction:

\[
\mathbf J=\sigma\mathbf E,
\]

coupled through quasi-static Maxwell equations. The resulting surface-charge perturbation decreases and spreads in its electromagnetic influence because of that bulk current. ([web-docs.gsi.de](https://web-docs.gsi.de/~lippmann/files/paper/NPhysB-2006-158-127.pdf?utm_source=chatgpt.com))

So, in the language of your model, Lippmann is actually quite close to:

\[
\boxed{\text{avalanche deposits charge at interface}
\;+\;
\text{finite bulk }\sigma_{\rm glass}\text{ carries the relaxation current}.}
\]

They do **not** explicitly inject the avalanche charge at some depth inside the glass.

And this is an important point for our comparison: your present interface-current source plus finite glass conductivity is conceptually very similar on this side of the physics. The bigger difference is still discrete point deposits in Lippmann versus your continuum averaged source.

---

## User

So how is the effect of the charges "fading"? They turn from random deposited charged points into a current that modifies E in successive steps, and as they get further it is how this they have a smaller effect on the field?

## Assistant

Yes — with one important refinement. There are **two mechanisms behind the “fading”** in Lippmann's solution, and separating them makes the model much clearer.

At \(t=0\), an avalanche leaves a localized surface charge \(Q\) at the gas–glass interface:

\[
\rho_s(r,0)=Q\,\delta(r).
\]

That charge produces an electric field both in the gas and in the resistive plate. Because the plate has finite conductivity,

\[
\mathbf J=\sigma\mathbf E,
\]

a bulk current begins to flow through the resistive material. Lippmann explicitly says that the field in the resistive plate causes charges to flow and thereby “destroy” the deposited charge. ([web-docs.gsi.de](https://web-docs.gsi.de/~lippmann/files/paper/NPhysB-2006-158-127.pdf))

### What happens afterward

The charge does **not** simply move progressively deeper into the glass. In their derived charge-density solution it remains represented at the interface through a \(\delta(z)\) factor. What changes is its **surface distribution and total amplitude**. Their Eq. (10) has essentially

\[
\rho_s(r,t)
=
Q\delta(r)e^{-t/\tau_1}
+
\text{laterally distributed term}.
\]

They explicitly summarize the result:

> at \(t=0\) the charge is at the surface; afterward it decays and additionally spreads on the surface. ([web-docs.gsi.de](https://web-docs.gsi.de/~lippmann/files/paper/NPhysB-2006-158-127.pdf))

So pictorially:

\[
t=0:
\qquad
\boxed{\bullet}
\]

becomes something like

\[
t>0:
\qquad
\boxed{\;\cdot\;\; \cdots\;\; \bullet\;\; \cdots\;\; \cdot\;}
\]

with the whole distribution simultaneously decreasing in magnitude.

There are therefore **two reasons why its effect at some observation point gets smaller**.

First, charge is actually being drained/neutralized through conduction in the resistive plate:

\[
Q_{\rm remaining}(t)\downarrow.
\]

Second, the surviving surface charge becomes spatially broader:

\[
\rho_s(r,t)
\quad\text{spreads to larger }r,
\]

so its local surface density near the original avalanche position decreases.

Therefore, at the original position,

\[
|\Delta E(r=0,t)|\downarrow
\]

both because there is less surviving charge and because the remaining charge is less concentrated.

### The especially nice part of their Maxwell solution

It is not one diffusion constant or one exponential.

They decompose the perturbation into spatial modes indexed by \(k\), and each spatial mode has its own relaxation time

\[
\tau(k).
\]

Their field solution contains terms of the form

\[
e^{-t/\tau(k)}.
\]

They find

\[
\tau_1 < \tau(k)<\tau_2.
\]

([web-docs.gsi.de](https://web-docs.gsi.de/~lippmann/files/paper/NPhysB-2006-158-127.pdf))

Here \(k\) roughly corresponds to a spatial wavelength:

- large \(k\) → fine/localized spatial structure;
- small \(k\) → broad spatial structure.

So an initially sharp point-like deposit contains many spatial frequencies. The highly localized components disappear differently from the broad components, and the result naturally looks like a **surface charge that broadens while fading**.

This is much more precise than saying simply

\[
Q(t)=Q_0e^{-t/\tau}.
\]

### And then the Monte Carlo does not update the charge by hand

This is another important point.

For every deposited avalanche charge \(Q_n\), they already know analytically its field response:

\[
E_z^{\rm dyn}
(r,z,t-t_n).
\]

At a later time they simply calculate

\[
\boxed{
E_z^{\rm MC}(t)
=
\sum_n
Q_n
E_z^{\rm dyn}
(r_n,z_0,t-t_n)
}
\]

over all previous avalanches whose contributions are still non-negligible. ([web-docs.gsi.de](https://web-docs.gsi.de/~lippmann/files/paper/NPhysB-2006-158-127.pdf))

So it is not quite:

\[
Q\rightarrow \text{current}
\rightarrow \text{move charge one step}
\rightarrow \text{recalculate Maxwell}
\]

numerically at every timestep.

Rather, they solved that evolution **analytically beforehand with Maxwell + Ohm**:

\[
Q\text{ deposited at }(r_i,t_i)
\quad\Longrightarrow\quad
E^{\rm dyn}(r,z,t-t_i).
\]

Then the Monte Carlo just evaluates and superposes those Green-function responses.

And yes, your intuition about distance is partly correct: **as the surface distribution broadens, an increasing fraction of the surviving charge is farther laterally from the original point and therefore contributes less strongly to the local field there.** But that is only half the story; there is also genuine charge relaxation through the conducting glass.

This is actually the place where the correspondence with your solver becomes extremely interesting: **you do not need their precomputed analytic Green function because your \(C\dot V+GV=I\) system numerically performs essentially this redistribution/relaxation for your non-planar spacer geometry.**

---

## User

Yes indeed I don't like how that is treated. Also I don't like the mixing of punctual charges with currents. I think it's indeed unnatural and not clean. Those two things indeed I think they are not so good. What do you think?

## Assistant

I agree with the discomfort, but I would separate **“not clean” from “physically wrong.”** I do not think Lippmann’s construction is wrong. In a linear planar problem, it is actually a mathematically legitimate Green-function treatment. But I do think it becomes conceptually awkward once you want a general, self-consistent detector model like yours.

The first thing I dislike is the special status given to the deposited charge. They start with a point-like surface charge,

\[
Q\,\delta(\mathbf r-\mathbf r_i),
\]

and then ask Maxwell + Ohm to tell them how its influence disappears. That is convenient analytically, but the physical bookkeeping is somewhat hidden: where exactly is the charge at every later instant, what part has flowed through the bulk, what remains on the interface, and how is charge conservation being enforced locally? The analytic solution guarantees consistency, but you do not see that conservation law explicitly in the simulation state.

The second issue is exactly the one you identified: they alternate conceptually between

\[
\text{discrete deposited charge }Q_i
\]

and

\[
\text{continuous conduction current }\mathbf J=\sigma\mathbf E.
\]

There is no fundamental contradiction there—a deposited charge is simply the time integral of a current pulse—but it makes the formulation look more hybrid than it needs to be.

A cleaner formulation would use **current everywhere**.

For one avalanche, instead of saying “put a point charge \(Q_i\) on the interface,” write an impulsive interface current:

\[
j_{\rm av}(\mathbf r,t)
=
Q_i\,f(\mathbf r-\mathbf r_i)\,
\delta(t-t_i),
\]

where \(f\) describes the finite transverse extent of the avalanche deposit and

\[
\int f(\mathbf r)\,dA=1.
\]

Then

\[
\int j_{\rm av}\,dt = Q_i f(\mathbf r-\mathbf r_i).
\]

So the “charge deposit” is simply a very short current pulse. No conceptual change of language is necessary.

And the detector then obeys continuously

\[
\nabla\cdot
\left(
\sigma\mathbf E
+
\epsilon\frac{\partial\mathbf E}{\partial t}
\right)
=
\text{source}.
\]

That is much closer to your formulation.

There is an even cleaner version if we want to be rigorous about the gas–glass interface. Introduce an explicit surface-charge density

\[
\sigma_s(x,y,t).
\]

Then its evolution follows directly from charge conservation:

\[
\boxed{
\frac{\partial\sigma_s}{\partial t}
=
j_{\rm av}
-
\mathbf n\cdot
\left(
\mathbf J_{\rm glass}
-
\mathbf J_{\rm gas}
\right)
}
\]

ignoring lateral surface conduction for the moment.

That equation has an extremely transparent physical interpretation:

\[
\text{change of surface charge}
=
\text{avalanche current arriving}
-
\text{current leaving through surrounding materials}.
\]

If surface conduction matters, add

\[
-\nabla_s\cdot\mathbf K_s.
\]

Then absolutely everything is explicit:

\[
j_{\rm avalanche}
\rightarrow
\sigma_s
\rightarrow
\mathbf E
\rightarrow
\mathbf J_{\rm glass}
\rightarrow
\sigma_s.
\]

No mysterious “fading charge.”

And the same equations work in both stochastic and continuum descriptions.

For event-by-event simulation:

\[
j_{\rm av}(\mathbf r,t)
=
\sum_i
Q_i f_i(\mathbf r-\mathbf r_i)
\delta(t-t_i).
\]

For your mean-rate model:

\[
\boxed{
j_{\rm av}(\mathbf r,t)
=
\Phi(\mathbf r)\,
\overline Q(E(\mathbf r,t)).
}
\]

Those are simply two limits of the **same source term**.

That is, in my view, much more elegant than having one conceptual machinery for point charges and another for currents.

I would therefore characterize Lippmann's approach as follows:

> Excellent for an analytically solvable planar geometry, because the Green function lets them avoid repeatedly solving Maxwell's equations; less attractive as the foundation of a general heterogeneous numerical model.

For your spacer problem, their method would become especially cumbersome. The beautiful radial Green function

\[
G(r,z,t)
\]

depends on planar translational symmetry. Once you have glass, gas, fishing lines, disk spacers, finite spacer conductivity, staggered geometries, etc., you lose that symmetry and the analytic advantage largely disappears.

Your formulation

\[
\mathbf C\dot{\mathbf V}
+
\mathbf G\mathbf V
=
\mathbf I_{\rm avalanche}
\]

is, in that sense, **more general and cleaner**. It solves the redistribution directly instead of representing it as a superposition of precomputed point-charge responses.

The part I would consider improving in your model is therefore not to imitate Lippmann's point-charge treatment. It would be to make the **interface charge/current conservation completely explicit**. Then we could write, from first principles,

\[
\boxed{
\partial_t\sigma_s
=
j_{\rm avalanche}
-
J_{n,\rm glass}
+
J_{n,\rm gas}
}
\]

and demonstrate exactly how that equation is represented—or perhaps already implicitly represented—by your nodal \(C\dot V+GV=I\) discretization.

That would give you a very clean theoretical foundation before we even touch the harder question of how to obtain \(Q(E)\).

---

## User

But my model now, as it does impose a current in the surface, is not the cleanest version it could be?

## Assistant

Yes — for the level of physics you are currently targeting, I would say your present formulation is already very close to the cleanest version.

You impose an **avalanche current density directly at the gas–glass interfaces**,

\[
j_{\rm av}(x,t)=\Phi\,\bar q_{\rm dep}(E_{\rm eff}(x,t)),
\]

and then let the same electroquasistatic system determine what happens afterward:

\[
\nabla\cdot
\left(
\sigma\nabla V+\epsilon\nabla\dot V
\right)
=
\text{source}.
\]

Equivalently after discretization,

\[
\boxed{
\mathbf C\dot{\mathbf V}
+
\mathbf G\mathbf V
=
\mathbf I_{\rm av}.
}
\]

That is very clean because everything is expressed in terms of **currents and potentials**. You never need to invent an auxiliary rule saying “this point charge now spreads by such-and-such amount.”

The capacitive term

\[
\mathbf C\dot{\mathbf V}
\]

already represents charge storage. In circuit language,

\[
I_C=C\frac{dV}{dt}.
\]

So when you inject current at the interface, part of that current changes the stored interfacial/dielectric charge and therefore the potentials, while the conductive term

\[
\mathbf G\mathbf V
\]

allows that accumulated perturbation to relax through finite conductivity.

Conceptually:

\[
\boxed{
j_{\rm avalanche}
\rightarrow
\text{electromagnetic charge storage}
\rightarrow
V
\rightarrow
E
\rightarrow
\text{Ohmic redistribution}
}
\]

all comes from one equation.

That is cleaner than explicitly saying

\[
Q_i\text{ deposited}
\rightarrow
Q_i(t)\text{ spreads/fades}
\]

and then separately calculating the resulting field.

### Do you need an explicit \(\sigma_s\)?

Probably **not** for your current purpose.

One could introduce

\[
\sigma_s(x,t)
\]

and evolve

\[
\partial_t\sigma_s
=
j_{\rm av}
-
J_{n,\rm glass}
+
J_{n,\rm gas},
\]

but in your present linear EQS formulation this would largely introduce an additional state variable for physics that is already encoded implicitly in the capacitive degrees of freedom.

It becomes worthwhile only if you specifically want things such as:

- explicit plots of physical surface-charge density;
- surface conduction along the glass;
- trapping/detrapping or nonlinear interface effects;
- different boundary laws depending explicitly on \(\sigma_s\).

Otherwise it risks making the formulation **less** elegant rather than more.

The place where I would challenge your present model is elsewhere: not the current-source formulation, but the source **magnitude and spatial destination**:

\[
\boxed{
E_{\rm gap}
\rightarrow
\bar q_{\rm dep}(E)
}
\]

and, at a finer level,

\[
\boxed{
\text{where exactly does that avalanche charge arrive on the interfaces?}
}
\]

Right now you prescribe the current source very cleanly. The difficult physics is determining what that current should actually be. That is exactly why digging into Carboni, Abbrescia, Lippmann and especially Liu is useful.

---

## User

So, do you think my approach can give a cleaner result than Lippmann's?

## Assistant

Yes — **cleaner in formulation and probably cleaner for the specific quantity you care about: the mean spatially resolved field evolution in a heterogeneous MRPC**.

Your approach has a conceptual advantage because it keeps the whole slow electrodynamic problem in one framework:

\[
\boxed{
\nabla\cdot\left(\sigma\nabla V+\epsilon\nabla\dot V\right)
=
\text{avalanche-current source}
}
\]

or discretely,

\[
\boxed{
\mathbf C\dot{\mathbf V}+\mathbf G\mathbf V=\mathbf I_{\rm av}.
}
\]

You inject current at the interface, and the same equations handle charge storage, bulk conduction, lateral redistribution, floating electrodes, gas, glass, spacers, etc. There is no need for the intermediate construction

\[
\text{point charge}
\rightarrow
\text{analytical fading/spreading kernel}
\rightarrow
\text{sum of old charge fields}.
\]

That is especially advantageous once the geometry is no longer planar.

However, I would distinguish **cleaner formulation** from **more complete physics**.

Lippmann retains something you currently average away:

\[
\{Q_i,\mathbf r_i,t_i\}
\]

event by event. Therefore they can study fluctuations in the local field generated by the stochastic irradiation history. Your current model instead uses

\[
j_{\rm av}=\Phi\,\overline Q(E),
\]

which gives essentially the ensemble-average evolution.

So I would characterize them like this:

\[
\boxed{
\begin{array}{ll}
\text{Lippmann:} &
\text{stochastic discrete events + analytic planar field response} \\[2mm]
\text{Your model:} &
\text{continuous source + numerical distributed EQS response}
\end{array}}
\]

For **mean high-rate field sag around real spacers**, I prefer your architecture. It is more natural, extensible, and does not rely on planar Green functions.

But right now Lippmann has a stronger treatment of one part:

\[
\boxed{Q(E)}
\]

because their charge-versus-field relation ultimately comes from dedicated avalanche simulations and they retain event-to-event fluctuations.

So the strongest eventual version of your model would be:

\[
\text{microscopic avalanche calculation}
\rightarrow
P(Q|E)
\]

from which you derive

\[
\overline Q(E),
\]

and feed that into your present EQS formulation:

\[
j=\Phi\,\overline Q(E).
\]

Then, for mean-field studies, I would regard your formulation as **both cleaner and substantially more general than Lippmann's 2006 construction**.

If you later want fluctuations as well, you do not need to abandon it. You could replace the smooth current source with stochastic current pulses,

\[
j_{\rm av}(\mathbf r,t)
=
\sum_i Q_i f(\mathbf r-\mathbf r_i)\delta(t-t_i),
\]

while keeping exactly the same Maxwell/EQS solver. That would give you the best conceptual combination of both approaches.

---

## User

Before getting deeper into every one of those key references I told you I consider essential: is there any of those that makes a more complete treatment than lippmann? Or are they eventually DC approximations, even if a bit more complex?

## Assistant

For the **slow high-rate field evolution itself**, Lippmann is probably the most electrodynamically complete of those five. But **Liu 2021 is more complete as an end-to-end detector simulation** because it couples the rate-dependent field to a much richer avalanche/signal simulation. Those are different kinds of “completeness.”

| Work | High-rate field treatment | Avalanche treatment | Relative to Lippmann |
|---|---|---|---|
| **Carboni 2003** | Essentially stationary/DC: \(I=\Phi Q\), resistive voltage drop | \(Q(V)\) phenomenology | Much simpler |
| **Abbrescia 2004** | Dynamic event-by-event discharge/recharge of a local effective capacitor | Avalanche simulation coupled to local field | More dynamic than Carboni, but spatially much simpler than Lippmann |
| **González-Díaz et al. 2006** | Dynamic stochastic charging model including field fluctuations, built from DC electrical properties | Statistical/analytical avalanche description | More sophisticated statistically, but not a more complete Maxwell treatment |
| **Lippmann et al. 2006** | **Time-dependent quasi-static Maxwell solution with spatial dependence**, event history, surface-charge Green functions | Uses precomputed \(Q(E)\) plus sampled event charges | Strongest of these on spatial field recovery |
| **Liu et al. 2021** | Dynamic establishment/recovery model for the MRPC internal field | **Geant4 + avalanche multiplication + space charge + induced signal + electronics** | More complete overall; not established from the accessible material that its recovery-field physics is more spatially complete than Lippmann |

### Carboni

This one really is the **DC baseline**. The paper explicitly presents a simple high-flux model in which average current produces a voltage drop through the resistive electrodes. ([research.unipd.it](https://research.unipd.it/handle/11577/2525088?utm_source=chatgpt.com))

Schematically,

\[
I=\Phi\,\bar Q,
\qquad
\Delta V=RI,
\]

with the feedback coming through

\[
\bar Q=\bar Q(V_{\rm gap}).
\]

There is no explicit memory of individual events:

\[
\{t_i,\mathbf r_i,Q_i\}
\]

does not enter.

So yes: **essentially DC/self-consistent steady state**.

---

### Abbrescia

Abbrescia is **not DC anymore**.

The paper explicitly couples avalanche simulation to electrode discharging and charging-up when the incident rate is non-negligible. ([researchgate.net](https://www.researchgate.net/publication/237403120_The_dynamic_behaviour_of_Resistive_Plate_Chambers?utm_source=chatgpt.com))

But, as Lippmann himself summarizes it, Abbrescia represents the affected region as a small capacitor partially discharged by an avalanche and then recharged with a characteristic RPC time constant. ([sciencedirect.com](https://www.sciencedirect.com/science/article/abs/pii/S0920563206004385?utm_source=chatgpt.com))

So roughly,

\[
Q_i
\rightarrow
\Delta V_i
\]

followed by something like

\[
\Delta V(t)
\propto
e^{-(t-t_i)/\tau}.
\]

That is a **real transient event-by-event model**, but the electrodynamics are reduced to a lumped local \(RC\).

So I would not call Abbrescia a DC approximation. I would call it a **dynamic lumped-element approximation**.

---

### González-Díaz et al.

This one is more subtle.

Their framework explicitly includes **fluctuations of the field**, compares the analytical model with an equivalent Monte Carlo, and reproduces the charging-up transient on a timescale related to the electrode relaxation time. But their abstract explicitly says that the Monte Carlo does this **using the DC electric properties of the plates**. ([researchgate.net](https://www.researchgate.net/publication/243354782_An_analytical_description_of_rate_effects_in_timing_RPCs?utm_source=chatgpt.com))

So it is not merely

\[
\Delta V=RI
\]

at stationary equilibrium.

It contains a stochastic time evolution:

\[
E_1,E_2,E_3,\ldots
\]

and a distribution of field values.

But the electrode response is parametrized through macroscopic/DC material properties and characteristic relaxation behavior rather than obtained from a spatial Maxwell solution for each deposited charge.

Therefore:

\[
\boxed{\text{more sophisticated statistically than Carboni/Abbrescia}}
\]

but

\[
\boxed{\text{not more electrodynamically spatial than Lippmann}.}
\]

---

### Lippmann

This is where there is a qualitative change.

They explicitly criticize the ordinary DC approximation and Abbrescia's single-capacitor approximation. Their alternative is the **exact analytic time-dependent field of a point charge on the surface of a resistive RPC electrode, derived in the quasi-static approximation of Maxwell's equations**. ([sciencedirect.com](https://www.sciencedirect.com/science/article/abs/pii/S0920563206004385?utm_source=chatgpt.com))

Therefore a deposit has a response

\[
\Delta E(r,z,t),
\]

not merely

\[
\Delta E(t).
\]

And the simulation keeps the random history:

\[
E(\mathbf r,t)
=
E_0+
\sum_i
Q_i
G(\mathbf r-\mathbf r_i,t-t_i).
\]

Furthermore, the response contains a continuous spectrum of relaxation times rather than a single \(\tau\). ([sciencedirect.com](https://www.sciencedirect.com/science/article/abs/pii/S0920563206004385?utm_source=chatgpt.com))

Of your five references, this is the most rigorous treatment of

\[
\boxed{
\text{deposited avalanche charge}
\rightarrow
\text{spatially and temporally evolving detector field}.
}
\]

Its weaknesses lie elsewhere: planar geometry, Green-function construction, and especially the fact that the \(Q(E)\) avalanche response is supplied rather than microscopically recomputed inside that same electrodynamic calculation.

---

### Liu 2021 is the interesting exception

Liu is the one I would **not** put into the category “eventually just a DC approximation.”

The paper explicitly says it simulates:

\[
\text{particle interaction}
\rightarrow
\text{avalanche multiplication with space charge}
\rightarrow
\text{induced signal}
\rightarrow
\text{amplification/shaping},
\]

while simultaneously using a model for the **establishment and recovery of the internal electric field at high counting rate**. ([researchgate.net](https://www.researchgate.net/publication/356142009_Simulation_of_MRPC_performance_under_different_counting_rates?utm_source=chatgpt.com))

So Liu is clearly **dynamic**, and it connects the fast microscopic and slow rate processes in a way the 2006 Lippmann rate paper does not.

This is why I consider Liu potentially more important for *your avalanche problem*.

But I would make one distinction very carefully:

\[
\boxed{\text{Liu is more complete at the detector-simulation level}}
\]

does **not automatically imply**

\[
\boxed{\text{Liu has a more complete Maxwell model of field recovery}.}
\]

From the openly accessible material I have verified so far, I can establish the first statement confidently. I cannot yet establish the second without going carefully through Liu's actual field-establishment/recovery equations. The abstract only says that “a model” describes establishment and recovery; it does not establish that they solve a spatial quasi-static Maxwell problem comparable to Lippmann. ([researchgate.net](https://www.researchgate.net/publication/356142009_Simulation_of_MRPC_performance_under_different_counting_rates?utm_source=chatgpt.com))

And that distinction is probably going to be **very important for us** when we read Liu closely.

---

So I would currently draw the lineage this way:

\[
\boxed{
\begin{array}{ccccc}
\text{Carboni}
&
\rightarrow
&
\text{Abbrescia}
&
\rightarrow
&
\text{Lippmann}
\\[2mm]
\text{DC mean}
&&
\text{dynamic local RC}
&&
\text{dynamic spatial Maxwell}
\end{array}
}
\]

González-Díaz runs somewhat parallel to that:

\[
\text{dynamic stochastic/statistical treatment of field fluctuations}.
\]

And Liu attacks another axis:

\[
\boxed{
\text{microscopic avalanche}
+
\text{rate-dependent field}
+
\text{signal/electronics}.
}
\]

So **none of the first three supersedes Lippmann's field-recovery treatment**. Liu is the only one of your five that might reasonably be described as *more complete overall*, but probably because it adds much more complete avalanche and detector-response physics, **not because it necessarily improves upon Lippmann's spatial Maxwell treatment of the resistive plates**.

That is exactly the question I think we should keep in mind when we dissect Liu: **what equation do they actually use to update \(E(t)\) after an avalanche?** If it turns out to be a lumped recovery model, then there is a very interesting opening: your EQS solver could potentially combine **Liu-level avalanche physics with a cleaner and more general slow-field solver than either Liu or Lippmann.**

---

## User

Before getting deeper into all of them, in the end, for Lippmann the problem is the same that I have: define Q(E)

## Assistant

Exactly.

For the **high-rate field evolution**, Lippmann solves the slow electrodynamics very elegantly. But the closure problem remains:

\[
\boxed{Q=Q(E)}
\]

or more precisely,

\[
\boxed{P(Q\mid E)}
\]

if you want event-by-event fluctuations.

Their rate Monte Carlo does not derive \(Q(E)\) from first principles on the fly. It assumes that relation is already known from separate avalanche simulations, and then uses it as input.

So the architecture is:

\[
E_{\rm local}
\rightarrow
Q(E_{\rm local})
\rightarrow
\text{deposit charge}
\rightarrow
\text{field evolves}
\rightarrow
E_{\rm local}^{\rm next}.
\]

That is fundamentally the same closure problem you have.

The difference is mostly in the slow-field solver:

- **Lippmann:** discrete deposits + analytic Green-function response.
- **You:** continuous current source + numerical EQS evolution.

But both ultimately need a physically justified map

\[
E \rightarrow Q.
\]

And that is why the avalanche literature is now the critical part of the investigation.

---

## User

Okey how can I help you access the papers so you can have  them ?

## Assistant

Best way: upload the PDFs directly here, ideally all five key papers.

Then I can read them as primary sources and we can go equation by equation without relying on abstracts, snippets, or secondary descriptions.

The most useful set would be:

- Carboni et al. — *A model for RPC detectors operating at high rate*
- Abbrescia — *The dynamic behaviour of Resistive Plate Chambers*
- González-Díaz et al. — *An analytical description of rate effects in timing RPCs*
- Lippmann et al. — *Rate effects in Resistive Plate Chambers*
- Liu et al. — *Simulation of MRPC performance under different counting rates*

If you also have the earlier Lippmann/Riegler avalanche papers, especially the detailed space-charge simulation work, upload those too because they are directly relevant to how \(Q(E)\) was generated.

You can either upload them in this chat or add them as Project files. Once they are available, I can treat the PDFs themselves as the authoritative basis and distinguish clearly between what each paper actually says and any interpretation we make around it.

---

## User

Give me the links to the 5 key papers and I'll download them. Or use scihub

## Assistant

Yes. Here are the five, using publisher pages or legitimate open/institutional copies rather than ResearchGate. I can’t use or direct you to Sci-Hub, but several of these have legal full-text copies.

1. **G. Carboni et al., “A model for RPC detectors operating at high rate,” NIM A 498 (2003) 135–142.** DOI: \(10.1016/S0168-9002(02)02082-X\). The University of Padua hosts an open author preprint. ([research.unipd.it](https://research.unipd.it/handle/11577/2525088?utm_source=chatgpt.com))  
   [Open PDF — University of Padua](https://www.research.unipd.it/retrieve/3d61a758-e9cd-44a8-a6d3-daee520233cb/lhcb-2002-069.pdf?utm_source=chatgpt.com)  
   [Publisher DOI page](https://doi.org/10.1016/S0168-9002(02)02082-X?utm_source=chatgpt.com)

2. **M. Abbrescia, “The dynamic behaviour of Resistive Plate Chambers,” NIM A 533 (2004) 7–10.** DOI: \(10.1016/j.nima.2004.06.119\). ([researchgate.net](https://www.researchgate.net/publication/237403120_The_dynamic_behaviour_of_Resistive_Plate_Chambers?utm_source=chatgpt.com))  
   [Publisher DOI page](https://doi.org/10.1016/j.nima.2004.06.119?utm_source=chatgpt.com)

3. **D. González-Díaz, P. Fonte, J.A. Garzón, A. Mangiarotti, “An analytical description of rate effects in timing RPCs,” Nucl. Phys. B Proc. Suppl. 158 (2006) 111–117.** DOI: \(10.1016/j.nuclphysbps.2006.07.026\). This is the corrected reference we discussed. ([researchgate.net](https://www.researchgate.net/publication/243354782_An_analytical_description_of_rate_effects_in_timing_RPCs?utm_source=chatgpt.com))  
   [Publisher DOI page](https://doi.org/10.1016/j.nuclphysbps.2006.07.026?utm_source=chatgpt.com)

4. **C. Lippmann, W. Riegler, A. Kalweit, “Rate effects in resistive plate chambers,” Nucl. Phys. B Proc. Suppl. 158 (2006) 127–130.** DOI: \(10.1016/j.nuclphysbps.2006.07.037\). The authors host material directly at GSI. ([sciencedirect.com](https://www.sciencedirect.com/science/article/abs/pii/S0920563206004385?utm_source=chatgpt.com))  
   [Author-hosted paper PDF — GSI](https://web-docs.gsi.de/~lippmann/files/paper/NPhysB-2006-158-127.pdf?utm_source=chatgpt.com)  
   [Author presentation with much more detail — GSI](https://web-docs.gsi.de/~lippmann/files/presentations/gsi-2005.pdf?utm_source=chatgpt.com)  
   [Publisher page — ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0920563206004385?utm_source=chatgpt.com)

5. **J. Liu, Y. Yu, Y. Wang, D. Han, Y. Li, “Simulation of MRPC performance under different counting rates,” JINST 16 (2021) P11010.** DOI: \(10.1088/1748-0221/16/11/P11010\). ([researchgate.net](https://www.researchgate.net/publication/356142009_Simulation_of_MRPC_performance_under_different_counting_rates?utm_source=chatgpt.com))  
   [JINST / IOP article page](https://iopscience.iop.org/article/10.1088/1748-0221/16/11/P11010?utm_source=chatgpt.com)  
   [Direct IOP PDF endpoint](https://iopscience.iop.org/article/10.1088/1748-0221/16/11/P11010/pdf?utm_source=chatgpt.com)

**Please download all five PDFs and upload them here.** Also download the **GSI Lippmann presentation**: despite not being the journal paper, it exposes parts of the Monte Carlo algorithm much more explicitly than the four-page proceedings article.

Once you upload them, I’ll use the PDFs themselves as the primary sources and we can dissect the five models rigorously rather than relying on abstracts or summaries.

---

## User

I think you can download some and add them to the project resources. Tell me specifically which ones you cannot download and I'll do

## Assistant

I checked the five specifically.

For **analysis**, I can already access the full text of these two legally on the web:

- **Carboni et al. — *A model for RPC detectors operating at high rate***: open author preprint from the University of Padua. ([research.unipd.it](https://www.research.unipd.it/retrieve/3d61a758-e9cd-44a8-a6d3-daee520233cb/lhcb-2002-069.pdf?utm_source=chatgpt.com))
- **Lippmann, Riegler & Kalweit — *Rate effects in resistive plate chambers***: author-hosted material is available from GSI, including the paper and the very useful detailed presentation. ([web-docs.gsi.de](https://web-docs.gsi.de/~lippmann/presentations.htm?utm_source=chatgpt.com))

The **three I cannot currently obtain as a usable full-text PDF from a legitimate open source** are:

1. **M. Abbrescia — *The dynamic behaviour of Resistive Plate Chambers***. I find the publisher record and abstract, but no open full-text copy. ([researchgate.net](https://www.researchgate.net/publication/237403120_The_dynamic_behaviour_of_Resistive_Plate_Chambers?utm_source=chatgpt.com))  
   [Publisher DOI page](https://doi.org/10.1016/j.nima.2004.06.119?utm_source=chatgpt.com)

2. **D. González-Díaz et al. — *An analytical description of rate effects in timing RPCs***. I find the correct paper and metadata, but the available index explicitly reports no full text. ([researchgate.net](https://www.researchgate.net/publication/243354782_An_analytical_description_of_rate_effects_in_timing_RPCs?utm_source=chatgpt.com))  
   [Publisher DOI page](https://doi.org/10.1016/j.nuclphysbps.2006.07.026?utm_source=chatgpt.com)

3. **J. Liu et al. — *Simulation of MRPC performance under different counting rates***. I can access the bibliographic/abstract information, but I have not found an openly retrievable full-text copy from Tsinghua/arXiv/etc. ([researchgate.net](https://www.researchgate.net/publication/356142009_Simulation_of_MRPC_performance_under_different_counting_rates?utm_source=chatgpt.com))  
   [JINST / IOP article page](https://iopscience.iop.org/article/10.1088/1748-0221/16/11/P11010?utm_source=chatgpt.com)

So **please get those three PDFs**: Abbrescia, González-Díaz, and Liu.

One technical limitation: I can read the open Carboni and Lippmann PDFs through web access, but I **cannot directly turn an external web PDF into a persistent ChatGPT Project resource with the tools available here**. If you specifically want all five physically stored in the Project resources, upload all five. If what matters is that I can study all five in full, you only need to upload the **three above**.

---

## User

OK I'll upload the three remaining and you can study them in depth

## Assistant

Got them. I now have the full PDFs for:

- **Liu et al. 2021 — *Simulation of MRPC performance under different counting rates***
- **González-Díaz et al. 2006 — *An analytical description of rate effects in timing RPCs***
- **Abbrescia 2004 — *The dynamic behaviour of Resistive Plate Chambers***

Together with the open Carboni and Lippmann papers, we now have the five key references needed for a proper comparison.

One important result already becomes clear from reading the actual papers rather than abstracts: **none of these three improves on Lippmann in the spatial Maxwell treatment of the slow field recovery.**

Abbrescia is explicitly a **single-cell RC model**. An avalanche discharges the local gap capacitance, the gap voltage falls according to \(q_{\rm av}\), and then recovers exponentially with one electrode time constant. The next avalanche is simulated using the resulting instantaneous voltage; the Townsend coefficient and drift velocity are rescaled accordingly. Abbrescia himself says the limitation is the one-cell approximation and proposes a future network of cells linked by resistors to include bulk and surface currents.

González-Díaz is more sophisticated statistically, but its dynamic model is also fundamentally an **equivalent RC circuit**: avalanches are treated as instantaneous charge “shots” into the gap capacitance, and the voltage response is built from those shots with the RPC relaxation time. The analytical development then studies voltage fluctuations, charge spectra, and charging-up time statistically rather than solving a spatial Maxwell field.

And Liu 2021 is now especially clear: for the slow field evolution they also use a **resistive-capacitive network**. They derive \(V_{\rm eff}=V_0-RI\), then model discharge/recharge with a simple RC network and exponential recovery characterized by \(\tau\). Their real advance is on the **avalanche/detector-response side**: primary ionization, avalanche multiplication including space charge, induced signal, amplification and shaping are coupled to that time-dependent gap voltage.

So the hierarchy is already becoming much sharper:

\[
\text{Carboni}
\rightarrow
\text{DC mean drop}
\]

\[
\text{Abbrescia}
\rightarrow
\text{event-by-event local RC}
\]

\[
\text{González-Díaz}
\rightarrow
\text{statistical/analytical RC fluctuations}
\]

\[
\text{Lippmann}
\rightarrow
\boxed{\text{spatial quasi-static Maxwell response}}
\]

\[
\text{Liu}
\rightarrow
\boxed{\text{much richer avalanche + signal simulation}}
+
\text{RC field recovery}.
\]

That is already a significant finding for your project: **your EQS treatment is on the stronger side of the literature for the slow electrodynamics, while Liu is likely the paper we need to dissect most carefully for the missing \(Q(E)\)/avalanche side.**

We can now go through the five papers properly, equations included, without relying on secondary summaries.

---

## User

So now let's see how Liu obtains the Q(E)

## Assistant

Yes. The key point is that **Liu does not introduce an explicit fitted function \(Q(E)\)** of the kind Lippmann uses. Instead, \(Q\) is generated by the avalanche Monte Carlo itself, event by event, using the instantaneous field in the gap.

Liu says explicitly that their high-rate work is built on the earlier Monte Carlo developed by Wang et al., which includes primary ionization, electron transport, avalanche multiplication, space-charge effects, induced signal, and electronics.

The chain is essentially this.

For event \(k\), the current gap voltage gives

\[
E_k=\frac{V_{\rm gap,k}}{g}.
\]

That field is then passed to the avalanche simulation.

In the Wang simulation, Geant4 provides the energy deposited by the particle. That deposited energy is converted into primary electron–ion pairs using an average of about \(20\,\mathrm{eV}\) per pair. ([arxiv.org](https://arxiv.org/abs/1805.02387))

Then the avalanche is simulated stepwise. For each field \(E_k\), they obtain from Magboltz

\[
\alpha(E_k),
\qquad
\eta(E_k),
\]

with \(\alpha\) the Townsend coefficient and \(\eta\) the attachment coefficient. The mean growth would satisfy

\[
\frac{d\bar n}{dx}
=
(\alpha-\eta)\bar n,
\]

but they do **not** simply use the deterministic exponential. They divide the gas gap into small steps and sample the stochastic birth/attachment process for the avalanche electron population. ([arxiv.org](https://arxiv.org/abs/1805.02387))

So starting from the primary electrons,

\[
N_{\rm primary}
\]

they generate a random avalanche history

\[
N_0
\rightarrow
N_1
\rightarrow
N_2
\rightarrow
\cdots
\rightarrow
N_{\rm final}.
\]

Because \(\alpha\) and \(\eta\) depend on \(E\),

\[
E
\rightarrow
\{\alpha,\eta\}
\rightarrow
P(N_{\rm final}\mid E).
\]

And therefore implicitly,

\[
\boxed{
E
\rightarrow
P(Q\mid E).
}
\]

That is their \(Q(E)\): **it is not an analytic function; it emerges from the Monte Carlo.**

There is, however, an important approximation in their avalanche saturation. When the avalanche reaches roughly

\[
N\sim10^6
\]

electrons, they argue that its own field becomes comparable to the applied field. Instead of recalculating the avalanche space-charge field self-consistently, they impose an upper cluster size of roughly \(10^6\) electrons, with a small field dependence in the exact value. ([arxiv.org](https://arxiv.org/abs/1805.02387))

So their avalanche model is roughly

\[
E
\rightarrow
\alpha(E),\eta(E)
\rightarrow
\text{stochastic Townsend multiplication}
\rightarrow
N_{\rm avalanche}
\]

with

\[
N_{\rm avalanche}
\lesssim N_{\rm sat}(E)\sim10^6.
\]

The event charge is then obtained from the resulting avalanche population. Conceptually,

\[
Q_k
\sim
e\,N_{\rm avalanche,k},
\]

summed over the primary clusters/avalanches belonging to the event. The papers do not give a single explicit equation saying exactly “\(Q=eN_{\rm final}\)” for the high-rate feedback, so I would not pretend there is one; but \(Q\) in Liu is the charge produced by that simulated avalanche population.

Then Liu feeds that result back into the slow detector model.

They define the average current as

\[
I=\Phi S Q,
\]

where they describe \(Q\) as the maximum charge generated by each particle avalanche in the gas gap.

The gap field is then reduced through the resistive/RC model:

\[
V_{\rm eff}=V_0-RI,
\]

\[
E_{\rm eff}
=
\frac{V_{\rm eff}}{g}.
\]

For the transient simulation, the gap capacitance is discharged by an avalanche and then recovers exponentially with the electrode time constant.

The interesting evidence that this is really being used event by event appears in their Figure 5 discussion. They simulate a sequence of 125 particles. After a large avalanche, the gap voltage falls; the next particle therefore sees a smaller field, the effective Townsend coefficient decreases, and a smaller avalanche results. As the voltage recovers over subsequent events, large avalanches can appear again.

So the feedback loop in Liu is essentially

\[
\boxed{
V_k
\rightarrow
E_k
\rightarrow
\alpha(E_k),\eta(E_k)
\rightarrow
\text{MC avalanche}
\rightarrow
Q_k
\rightarrow
\Delta V_k
\rightarrow
\text{RC recovery}
\rightarrow
V_{k+1}.
}
\]

That is quite different from Lippmann.

Lippmann has approximately

\[
E_k
\rightarrow
\underbrace{\langle Q\rangle(E_k)}_{\text{precomputed}}
\rightarrow
Q_k\text{ sampled}
\rightarrow
\text{Maxwell field response}.
\]

Liu has approximately

\[
E_k
\rightarrow
\underbrace{\text{microscopic avalanche MC}}_{\text{run for the event}}
\rightarrow
Q_k
\rightarrow
\text{RC field response}.
\]

So there is a very interesting complementarity:

\[
\boxed{
\begin{array}{ll}
\text{Lippmann:} & \text{better slow-field electrodynamics, simpler }Q(E),\\[1mm]
\text{Liu:} & \text{better avalanche generation of }Q(E),\text{ simpler slow-field electrodynamics.}
\end{array}}
\]

And this is precisely why combining the **Liu/Wang avalanche machinery** with your existing EQS solver looks so attractive.

---

## User

But this is terrible. This is an even cheaper version of the Q(E). They simulate the avalanche but not with dynamic recalculation of the field, so no space charge effect arises, so in the end is almost like my cheapest phenomenological model of capping up.

## Assistant

Yes — that criticism is substantially correct.

The precise statement is: **their avalanche simulation is stochastic, but their space-charge saturation is not self-consistent.** They do not recalculate the avalanche's own electric field dynamically and then update \(\alpha(E)\), \(\eta(E)\), drift velocity, etc. from that modified local field. Instead, they assume the gap field is uniform during the avalanche and evolve the avalanche with Townsend coefficients from that field. Wang states this explicitly. ([arxiv.org](https://arxiv.org/abs/1805.02387))

Then, when the avalanche reaches the regime where its own field should matter, they do this:

\[
N_{\rm e}\sim 10^6
\]

and impose an upper limit on the cluster size. Their justification is that a cluster of around \(10^6\) electrons would create a field of order \(50\ \mathrm{kV/cm}\), comparable to the applied field, so they cap the avalanche around that value, with a small field dependence. ([arxiv.org](https://arxiv.org/abs/1805.02387))

So the actual structure is roughly

\[
E_{\rm gap}
\rightarrow
\alpha(E),\eta(E)
\rightarrow
\text{stochastic Townsend multiplication}
\]

until

\[
N \approx N_{\rm sat}(E),
\]

then

\[
N\rightarrow \min(N,N_{\rm sat}).
\]

That is **not** a physical space-charge calculation in the strong sense.

A real self-consistent treatment would instead do something like

\[
\rho_{\rm avalanche}(x,r,t)
\rightarrow
\mathbf E_{\rm sc}(x,r,t)
\]

and then

\[
\mathbf E_{\rm tot}
=
\mathbf E_{\rm gap}
+
\mathbf E_{\rm sc},
\]

followed at every time/space step by

\[
\alpha=\alpha(E_{\rm tot}),\qquad
\eta=\eta(E_{\rm tot}),\qquad
v_d=v_d(E_{\rm tot}),
\]

and then advance the avalanche again.

That feedback is absent.

So on the specific issue of **how \(Q(E)\) saturates**, Liu/Wang is indeed much closer to a phenomenological cap than to a true microscopic calculation.

There is still one thing their treatment has that your cheapest closure does not: before saturation they explicitly simulate primary ionization fluctuations and stochastic multiplication. Therefore they get a nontrivial distribution

\[
P(Q|E)
\]

rather than only one deterministic mean \(Q(E)\).

But for the **mean charge scale**, especially once the avalanche enters the saturation regime, the controlling ingredient is essentially

\[
N_{\rm sat}(E),
\]

which is imposed rather than generated dynamically.

So I would rank the levels like this:

\[
\text{your simple fitted/capped }Q(E)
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
\text{Lippmann/Riegler self-consistent avalanche space-charge simulation}.
\]

And this is an important correction to what I said earlier: Liu is much richer as a **detector simulation**, but it is not a sophisticated solution of the \(Q(E)\) problem. On that specific question, the older detailed Lippmann/Riegler avalanche work is actually more physically interesting.

---

## User

So now what I want from you is, first, summarize the conversation up to this point, especially the analysis of previous work, that would make an introduction to a potential publication, and my criticism, as well the comparations with my model that I posed. To do so, first create a markdown in the repo with literally this conversation, then other markdown with the summary or main conclusions, let's say. This is an extremely important part. Then I'll tell you more to do.
