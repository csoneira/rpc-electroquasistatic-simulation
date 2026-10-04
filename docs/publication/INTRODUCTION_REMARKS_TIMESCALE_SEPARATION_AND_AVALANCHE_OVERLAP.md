# Introduction remarks: timescale separation and independent-avalanche approximation

> **Publication role:** These notes are explicitly marked as material for the **Introduction / modelling-justification section** of a future publication.  
> They provide a simple, quantitative toy argument for two approximations:
>
> 1. the macroscopic detector/EQS field can be frozen during the development of one avalanche;  
> 2. at experimentally relevant local rates, independent incident-particle avalanches almost never coexist microscopically in the same interaction region.
>
> This is a discussion transcript, not yet polished manuscript prose.

---

## User

This separation of time scales would be justified because avalanches live in ns and the redistribution of charges lives in microseconds or longer. Also we could obtain, ONLY TO JUSITIFY THE APPROACH, a relaxation time value per point of the mesh of glass to justify that indeed the timescales on those points are longer. I haven't read your last message yet so simply take this info, and give me an opinion, but take into account I haven't read you previous response, and I'll read it now.

## Assistant

Yes — I think that is a very strong way to justify the multiscale separation quantitatively, rather than just saying “avalanches are ns and electrodes are slow.”

The basic argument would be

\[
\tau_{\rm avalanche}\sim \mathcal O(\mathrm{ns}),
\]

while the characteristic relaxation of the detector state satisfies

\[
\tau_{\rm EQS}\gg \tau_{\rm avalanche}.
\]

Therefore, during one microscopic avalanche calculation,

\[
\boxed{\mathbf E_{\rm background}(\mathbf r,t)\approx \mathbf E_{\rm background}(\mathbf r,t_n)}
\]

can legitimately be frozen, while the avalanche's own space-charge field remains fully dynamic.

Your idea of obtaining a **relaxation time associated with each glass/interface mesh point** is excellent for demonstrating this. There is one technical nuance: in your distributed EQS system there is generally **not one mathematically unique relaxation time per point**.

After switching the avalanche source off,

\[
\mathbf C\dot{\mathbf V}+\mathbf G\mathbf V=0,
\]

the solution consists of multiple relaxation modes,

\[
\mathbf V(t)
=
\sum_k a_k\boldsymbol\phi_k e^{-t/\tau_k},
\]

with

\[
\mathbf G\boldsymbol\phi_k
=
\lambda_k\mathbf C\boldsymbol\phi_k,
\qquad
\tau_k=\frac{1}{\lambda_k}.
\]

Therefore the voltage/field at one particular mesh point is generally

\[
V_j(t)
=
\sum_k A_{jk}e^{-t/\tau_k},
\]

not a single exponential.

But we can define an **effective local relaxation time** very cleanly. For example, perturb/inject a small charge/current locally, turn the source off, and record

\[
\Delta V_j(t)
\quad\text{or}\quad
\Delta E_j(t).
\]

Then define, say,

\[
\tau_{1/e,j}:
\qquad
|\Delta E_j(\tau_{1/e,j})|
=
\frac{1}{e}|\Delta E_j(0)|,
\]

or a \(90\%\) recovery time,

\[
t_{90,j}:
\qquad
|\Delta E_j(t_{90,j})|
=
0.1|\Delta E_j(0)|.
\]

That would give you an actual **relaxation-time map**

\[
\boxed{\tau_{\rm eff}(x,z)}
\]

or, more relevantly, along each interface,

\[
\boxed{\tau_{\rm eff}(s)}.
\]

Then the justification becomes extremely concrete:

\[
\frac{\tau_{\rm eff}(s)}
{\tau_{\rm avalanche}}
\gg 1
\qquad
\forall s
\]

(or at least everywhere relevant to charge deposition).

We can also compare this with the simple material Maxwell time

\[
\tau_M=\frac{\epsilon}{\sigma}
=\rho\epsilon,
\]

but I would use \(\tau_M\) only as an order-of-magnitude material estimate. The **local numerical relaxation map from the actual \(C,G\) system is much stronger**, because it automatically contains geometry, glass thickness, nearby spacers, floating electrodes, boundary conditions, and lateral redistribution.

So yes: I would absolutely include this as part of the theoretical validation of the future coupling. It would give us a quantitative basis for saying:

\[
\boxed{
\text{solve avalanche with frozen macroscopic field}
\;\longrightarrow\;
\text{average surface deposition}
\;\longrightarrow\;
\text{advance the slow EQS state}.
}
\]

And importantly, it can be demonstrated **using the solver you already have**, without yet implementing the microscopic avalanche module.

---

## User

Can you make a simple estimatjkn using the order of magnitude of the maxwell material time for the glass for the float glass and for the low resistivity glass case just to give me an idea?

## User

After giving a very simple relaxation number estimation (dont run simulatjlns, only compute the maxwell material value and compate to the usual avalanche soread time. Can you please give me as well, for 100 kHz/cm2 incident rate, what is the probability that two avalanches are developing at the same time? Can you make a curve, based on a fixed avalanche time, of the probability of two avalanches at the same time overlapping vs the incident rate? I want to see what is the high rate limit in which the effects of an avalanche affecting other avalanche start being noticeable. This could be a very nice introductory study and "toy model" or "simple calculation" to justify our approach to consider the simulation of independent avalanches that individually only see the charge deposited by the previous avalanche, but don't see that avalanche developing. Go! Be very detailed, but don't overcomplicate the model because it would be for the introduction. This is extremely important for this project.

## Assistant

Yes. This makes a very clean introductory argument because there are actually **two independent scale separations** to demonstrate:

\[
\tau_{\rm avalanche}\ll \tau_{\rm glass}
\]

and

\[
\tau_{\rm avalanche}\ll \Delta t_{\rm arrival}
\]

locally. The first says the macroscopic detector field can be frozen while an avalanche develops. The second says different incident particles almost never have avalanches developing simultaneously in the same local region, so avalanches can be treated sequentially.

For the estimates below I deliberately take a rather conservative fixed avalanche duration

\[
\boxed{\tau_a=10\ {\rm ns}}.
\]

If the physically relevant avalanche-development time is only a few ns, everything becomes even more strongly separated.

## 1. Maxwell relaxation time of the glass

The material Maxwell relaxation time is

\[
\boxed{\tau_M=\frac{\epsilon}{\sigma}=\rho\epsilon_0\epsilon_r.}
\]

Using the values currently in the repository,

\[
\epsilon_r=7,
\]

\[
\rho_{\rm low}=2.1\times10^{10}\ \Omega\,{\rm cm},
\]

\[
\rho_{\rm float}=1.3\times10^{12}\ \Omega\,{\rm cm}.
\]

Remember that

\[
1\ \Omega\,{\rm cm}=10^{-2}\ \Omega\,{\rm m}.
\]

So for the low-resistivity glass,

\[
\rho_{\rm low}=2.1\times10^8\ \Omega{\rm m},
\]

and therefore

\[
\tau_{M,\rm low}
=
(2.1\times10^8)
(8.854\times10^{-12})
(7)
\]

\[
\boxed{\tau_{M,\rm low}\simeq1.30\times10^{-2}\ {\rm s}
=13\ {\rm ms}.}
\]

For the float/high-resistivity glass,

\[
\rho_{\rm float}=1.3\times10^{10}\ \Omega{\rm m},
\]

giving

\[
\boxed{\tau_{M,\rm float}\simeq0.806\ {\rm s}.}
\]

Compare those with \(10\) ns:

\[
\frac{\tau_{M,\rm low}}{\tau_a}
\simeq1.3\times10^6,
\]

\[
\frac{\tau_{M,\rm float}}{\tau_a}
\simeq8.1\times10^7.
\]

So already at the crudest material level,

\[
\boxed{
\tau_{\rm avalanche}
\ll
\tau_{M,\rm low}
\ll
\tau_{M,\rm float}.
}
\]

We are talking about **six to eight orders of magnitude** of separation.

This is not yet the exact local recovery time of the real MRPC; geometry and capacitive coupling give multiple relaxation modes. But as an introductory order-of-magnitude argument, it is extremely strong.

---

# 2. Probability that two independent incident particles produce overlapping avalanches

This needs one spatial assumption.

A rate quoted as

\[
\Phi=100\ {\rm kHz/cm^2}
\]

does not by itself specify whether two avalanches can interact. Two simultaneous avalanches separated by a centimetre are irrelevant to each other's microscopic space-charge field.

So define an effective local interaction area

\[
A_{\rm eff}.
\]

For a useful toy value, Liu uses an avalanche area of

\[
A_{\rm eff}=0.25\ {\rm mm^2}
\]

in the high-rate calculation.

That is

\[
0.25\ {\rm mm^2}
=
2.5\times10^{-3}\ {\rm cm^2}.
\]

I would use this only as a **literature-motivated toy interaction area**, not claim that it is the exact space-charge interaction cross-section.

Assume independent particles arrive according to a Poisson process.

The event rate inside this local area is then

\[
\boxed{\lambda=\Phi A_{\rm eff}.}
\]

For

\[
\Phi=10^5\ {\rm Hz/cm^2},
\]

we obtain

\[
\lambda
=
10^5\times2.5\times10^{-3}
=
250\ {\rm s^{-1}}.
\]

So the mean time between independent particles entering the **same local patch** is

\[
\boxed{
\langle\Delta t\rangle
=
\frac1{\lambda}
=
4\ {\rm ms}.
}
\]

Compare that with

\[
\tau_a=10\ {\rm ns}.
\]

The ratio is

\[
\frac{4\ {\rm ms}}{10\ {\rm ns}}
=
4\times10^5.
\]

Already that tells the whole story.

---

## 3. Exact Poisson overlap probability

Suppose an avalanche begins now.

The probability that the next independent particle arrives before this avalanche has finished is

\[
P_{\rm overlap}
=
P(\Delta t<\tau_a).
\]

For exponentially distributed interarrival times,

\[
\boxed{
P_{\rm overlap}
=
1-\exp(-\lambda\tau_a)
=
1-\exp(-\Phi A_{\rm eff}\tau_a).
}
\]

This is the useful quantity for your proposed sequential simulation.

At

\[
\Phi=100\ {\rm kHz/cm^2},
\]

\[
A_{\rm eff}=0.25\ {\rm mm^2},
\]

and

\[
\tau_a=10\ {\rm ns},
\]

the dimensionless occupancy is

\[
\mu=\Phi A_{\rm eff}\tau_a
=
2.5\times10^{-6}.
\]

Therefore

\[
P_{\rm overlap}
=
1-e^{-2.5\times10^{-6}}
\simeq2.5\times10^{-6}.
\]

Thus

\[
\boxed{
P_{\rm overlap}(100\ {\rm kHz/cm^2})
\simeq0.00025\%.
}
\]

Or equivalently,

\[
\boxed{\approx2.5\ {\rm ppm}.}
\]

That is extraordinarily small.

Approximately one in

\[
\boxed{4\times10^5}
\]

events would encounter another independent event still developing in the same \(0.25\,{\rm mm^2}\) region under this deliberately conservative \(10\) ns assumption.

---

# 4. Even an absurdly conservative 1 cm² calculation is small

As a useful upper reference, suppose we pretend that **every avalanche anywhere within an entire square centimetre could interact**, which is physically far too conservative.

Then

\[
A_{\rm eff}=1\ {\rm cm^2},
\]

so at \(100\ {\rm kHz/cm^2}\)

\[
\lambda=10^5\ {\rm s^{-1}},
\]

and

\[
\langle\Delta t\rangle=10\ \mu{\rm s}.
\]

For a \(10\) ns avalanche,

\[
P_{\rm overlap}
=
1-e^{-10^5\,10^{-8}}
\]

\[
=1-e^{-0.001}
\]

\[
\boxed{\simeq0.100\%.}
\]

So **even anywhere in a full square centimetre**, only about one event in a thousand has another event start within its 10 ns duration.

But most such simultaneous avalanches would be far too distant to have meaningful mutual microscopic space-charge interaction.

That is why the local \(0.25\ {\rm mm^2}\) estimate is the more physically relevant one.

---

# 5. The curve

The toy curve is

\[
\boxed{
P_{\rm overlap}(\Phi)
=
1-\exp[-\Phi A_{\rm eff}\tau_a]
}
\]

for fixed

\[
\tau_a=10\ {\rm ns}.
\]

Two useful reference choices are:

- \(A_{\rm eff}=0.25\ {\rm mm^2}\), a local toy interaction area;
- \(A=1\ {\rm cm^2}\), an intentionally conservative reference.

The important feature is how extremely far to the right the physically local curve sits.

---

# 6. When does simultaneous-avalanche physics actually start to matter?

Invert the equation:

\[
P
=
1-e^{-\Phi A\tau_a}.
\]

Then

\[
\boxed{
\Phi(P)
=
\frac{-\ln(1-P)}
{A_{\rm eff}\tau_a}.
}
\]

For

\[
A_{\rm eff}=0.25\ {\rm mm^2},
\qquad
\tau_a=10\ {\rm ns},
\]

we get:

| Probability that another event overlaps | Required flux |
|---|---:|
| \(1\%\) | \(4.0\times10^8\ {\rm Hz/cm^2}\) |
| \(10\%\) | \(4.2\times10^9\ {\rm Hz/cm^2}\) |
| \(50\%\) | \(2.8\times10^{10}\ {\rm Hz/cm^2}\) |

So the \(1\%\) onset is around

\[
\boxed{400\ {\rm MHz/cm^2}},
\]

whereas the illustrative high-rate point is

\[
100\ {\rm kHz/cm^2}.
\]

Those differ by roughly

\[
\boxed{4\times10^3}
\]

in flux.

And remember: \(10\) ns is already deliberately conservative. Since for small occupancy

\[
P_{\rm overlap}\approx\Phi A_{\rm eff}\tau_a,
\]

if the actual relevant avalanche lifetime were \(2\) ns, every probability above would be five times smaller and the threshold fluxes five times larger.

---

# 7. A robustness test

Even suppose we make both assumptions much more pessimistic:

\[
A_{\rm eff}=1\ {\rm mm^2}
\]

and

\[
\tau_a=100\ {\rm ns}.
\]

Those are respectively four times larger in area and ten times longer in duration than the baseline toy model.

At \(100\ {\rm kHz/cm^2}\),

\[
\mu
=
10^5
\times0.01
\times10^{-7}
=
10^{-4},
\]

so

\[
P_{\rm overlap}\simeq10^{-4}
\]

or

\[
\boxed{0.01\%.}
\]

Even under that very conservative assumption, independent-particle avalanche overlap remains tiny.

---

# 8. There is a second probability one could calculate, but it is less useful

At an arbitrary randomly chosen instant, the number of active avalanches in a region follows a Poisson distribution with mean

\[
\mu=\lambda\tau_a.
\]

Therefore

\[
P(N\ge2)
=
1-e^{-\mu}(1+\mu).
\]

For the local \(0.25\ {\rm mm^2}\) patch at \(100\ {\rm kHz/cm^2}\),

\[
\mu=2.5\times10^{-6},
\]

giving

\[
P(N\ge2)
\simeq3.1\times10^{-12}.
\]

That is an even smaller number.

But this is **not** the main publication argument, because it includes all the time when no avalanche exists at all.

The physically meaningful criterion for the algorithm is

\[
\boxed{
P(\text{another avalanche is active when a new event arrives})
=
1-e^{-\Phi A_{\rm eff}\tau_a}.
}
\]

That directly tests whether the microscopic events can be evolved sequentially.

---

# 9. One crucial distinction

This argument only concerns **avalanches generated by different incident particles**.

It does **not** mean we can simulate the primary clusters generated by one particle independently.

A single traversing particle may create many primary clusters in one gas gap essentially simultaneously. Their avalanche clouds can interact through their common space-charge field.

Those belong inside **one microscopic event simulation**:

\[
\text{one track}
\rightarrow
\{\text{primary clusters}\}
\rightarrow
\text{one coupled microscopic avalanche calculation}.
\]

Likewise, one particle can simultaneously generate activity in several MRPC gaps, but those avalanches live in physically separate gas volumes.

So the approximation we are justifying is:

\[
\boxed{
\text{different incident particles can normally be treated sequentially}
}
\]

not

\[
\text{all primary avalanches inside one event can be treated independently}.
\]

That distinction should appear explicitly in the paper.

---

# 10. Publication takeaway

We now have two large separations.

Microscopic avalanche:

\[
\tau_a\sim10^{-8}\ {\rm s}.
\]

Low-resistivity glass material relaxation:

\[
\tau_M\sim1.3\times10^{-2}\ {\rm s}.
\]

Float glass:

\[
\tau_M\sim8\times10^{-1}\ {\rm s}.
\]

And local inter-event spacing at \(100\ {\rm kHz/cm^2}\):

\[
\langle\Delta t\rangle_{\rm local}\sim4\times10^{-3}\ {\rm s}.
\]

So approximately,

\[
\boxed{
10^{-8}\ {\rm s}
\ll
10^{-3}\!-\!10^{-2}\ {\rm s}
\lesssim
1\ {\rm s}.
}
\]

This directly motivates the microscopic/macroscopic separation, but **not** an EQS update after every avalanche. The mean high-rate architecture is

\[
\boxed{
\begin{array}{c}
\text{freeze macroscopic EQS field}\\
\downarrow\\
\text{simulate many complete, statistically independent microscopic events}\\
\downarrow\\
\text{record species-resolved spatial surface deposition for each event}\\
\downarrow\\
\text{estimate the ensemble-averaged deposition response }K\\
\downarrow\\
\text{convert }K\text{ and the incident flux into a mean deposited-current source}\\
\downarrow\\
\text{advance the slow EQS state once}.
\end{array}
}
\]

The event-independence estimate justifies generating the microscopic samples independently at a frozen background field. It does **not** require the slow solver to resolve the arrival time of each individual avalanche.

At \(100\ {\rm kHz/cm^2}\), the toy-model probability that this ordering fails because two **independent local events** are microscopically alive at the same time is

\[
\boxed{2.5\times10^{-6}.}
\]

This is intended as a simple introductory justification, not as a substitute for the later full microscopic and local-EQS calculations.

---

# Critical extension: the microscopic event must include the ionic tail

> **Important correction to the electron-only toy argument above:** the relevant microscopic time window is not only the nanosecond electron-avalanche development time. The positive and, where relevant, negative ionic components of the avalanche persist much longer in the gas. The scale-separation argument must therefore be checked against the **ion-clearing time** as well. This strengthens rather than invalidates the proposed multiscale treatment for the rate regime considered here.

A direct MRPC measurement by A.N. Akindinov et al., *Space charge limited avalanche growth in multigap resistive plate chambers* (EPJ C direct, DOI 10.1140/epjcd/s2004-04-031-9), studies a 10-gap MRPC with \(250~\mu\mathrm{m}\) gaps and a \(90\%\ \mathrm{C_2F_4H_2}+5\%\ \mathrm{SF_6}+5\%\ i\mathrm{C_4H_{10}}\) mixture. From the slow induced-signal component, the authors infer a total positive-ion drift time of approximately

\[
\boxed{\tau_i \simeq 1.2~\mu\mathrm{s}}.
\]

Open copy: https://www.fisica.unisa.it/antonio.dibartolomeo/Pubblicazioni/Alice/spacecharge.pdf

This is roughly two orders of magnitude longer than the conservative electron-avalanche window used above,

\[
\tau_e \sim 10~\mathrm{ns},
\]

but it is still extremely short compared with the resistive-glass relaxation:

\[
\tau_{M,\mathrm{lowR}}\simeq 13~\mathrm{ms},
\qquad
\tau_{M,\mathrm{float}}\simeq 0.806~\mathrm{s}.
\]

Therefore,

\[
\frac{\tau_i}{\tau_{M,\mathrm{lowR}}}
\sim 9\times10^{-5},
\qquad
\frac{\tau_i}{\tau_{M,\mathrm{float}}}
\sim 1.5\times10^{-6}.
\]

Even if the microscopic event is considered complete only after the relevant ions have been collected, the macroscopic EQS background field is effectively frozen during that event.

## Local inter-event overlap including ions

Using the same deliberately simple Poisson toy model,

\[
P_{\rm overlap}
=
1-\exp(-\Phi A_{\rm eff}\tau),
\]

with

\[
A_{\rm eff}=0.25~\mathrm{mm^2}
=
2.5\times10^{-3}~\mathrm{cm^2},
\]

and

\[
\Phi=100~\mathrm{kHz/cm^2},
\]

the local incident-particle rate is

\[
\lambda=\Phi A_{\rm eff}=250~\mathrm{s^{-1}},
\]

so the mean local inter-event time is

\[
\boxed{\langle\Delta t\rangle=4~\mathrm{ms}}.
\]

For the electron-avalanche window,

\[
P_e
=
1-e^{-\lambda\tau_e}
\simeq
2.5\times10^{-6}
=
0.00025\%.
\]

For the positive-ion clearing window,

\[
P_i
=
1-e^{-\lambda\tau_i}
\simeq
3.0\times10^{-4}
=
0.030\%.
\]

Thus including the ionic tail raises the overlap probability by a factor of roughly

\[
\frac{\tau_i}{\tau_e}\sim 120,
\]

but the absolute probability remains very small at \(100~\mathrm{kHz/cm^2}\):

\[
\boxed{P_i\simeq0.03\%.}
\]

Equivalently, only about one local event in \(3.3\times10^3\) would begin before the positive ions from the previous event have completely cleared, under this intentionally simple interaction-area model.

The corresponding incident fluxes for the ion-overlap probability to reach selected values are approximately:

| Local overlap probability | Positive-ion window (\(1.2~\mu\mathrm{s}\)) | Electron window (\(10~\mathrm{ns}\)) |
|---|---:|---:|
| \(1\%\) | \(3.35~\mathrm{MHz/cm^2}\) | \(402~\mathrm{MHz/cm^2}\) |
| \(10\%\) | \(35.1~\mathrm{MHz/cm^2}\) | \(4.21~\mathrm{GHz/cm^2}\) |
| \(50\%\) | \(231~\mathrm{MHz/cm^2}\) | \(27.7~\mathrm{GHz/cm^2}\) |

This means that the ionic component is the relevant microscopic memory when testing event independence, but the onset of appreciable **inter-particle** microscopic coupling still lies in the multi-\(\mathrm{MHz/cm^2}\) regime for this toy local area, well above the \(100~\mathrm{kHz/cm^2}\) reference regime.

## Revised hierarchy of timescales

The correct introductory hierarchy is therefore not merely

\[
\tau_e \ll \Delta t_{\rm local} \ll \tau_{\rm glass},
\]

but rather

\[
\boxed{
\tau_e
\sim 10^{-8}\ \mathrm{s}
<
\tau_i
\sim 10^{-6}\ \mathrm{s}
\ll
\Delta t_{\rm local}
\sim 4\times10^{-3}\ \mathrm{s}
<
\tau_{\rm glass}
\sim 10^{-2}-1\ \mathrm{s}.
}
\]

This is the key justification for the intended operator splitting:

1. freeze the macroscopic EQS field;
2. simulate **many complete incident-particle events** at that same background field, each including realistic primary clusters, electron avalanche development, dynamic avalanche space charge, electron collection, and the relevant positive/negative ion drift;
3. record the species-resolved charge actually deposited on glass and spacer surfaces for every event;
4. use those events to estimate the ensemble-averaged deposition matrix \(K\);
5. combine \(K\) with the incident flux to obtain the mean macroscopic interface-current source;
6. advance the slow EQS state once over its macroscopic timestep;
7. repeat the microscopic sampling or reuse/interpolate the response as needed for the updated background field.

The important conceptual correction is that the "microscopic event" should last until the relevant avalanche carriers have been collected, not merely until the electron avalanche has ended. The equally important scale-separation point is that the slow EQS solver does **not** need to update after each such event.

## Caveat: interaction area remains a toy parameter

The \(1.2~\mu\mathrm{s}\) positive-ion drift time is directly motivated by an MRPC measurement close to the geometry of interest. The less secure ingredient in the simple Poisson estimate is the assumed interaction area \(A_{\rm eff}\).

At \(100~\mathrm{kHz/cm^2}\) and \(\tau_i=1.2~\mu\mathrm{s}\), an effective area of about

\[
A_{\rm eff}\simeq 8.4~\mathrm{mm^2}
\]

would be required before the overlap probability reaches \(1\%\).

A future microscopic calculation can remove this arbitrary area by evaluating the time-dependent residual ion field itself. One possible diagnostic is

\[
A_\epsilon(t)
=
\operatorname{Area}
\left[
\frac{|\Delta E_{\rm ion}(\mathbf r,t)|}{E_0}>\epsilon
\right],
\]

leading to an interference parameter

\[
\Lambda_\epsilon
=
\Phi
\int_0^\infty A_\epsilon(t)\,dt,
\]

and

\[
P_{\rm interference}=1-e^{-\Lambda_\epsilon}.
\]

The simple constant-area model used here is just the special case \(A_\epsilon(t)=A_{\rm eff}\) for \(0<t<\tau_i\).

## Publication takeaway

This ionic correction is essential to the argument. A justification based only on electron-avalanche times would be incomplete because it would ignore the longest-lived microscopic charge component in the gas.

After including positive-ion drift explicitly, the scale separation still survives by large margins. For the intended \(250~\mu\mathrm{m}\)-gap MRPC and \(100~\mathrm{kHz/cm^2}\)-scale operation, the evidence therefore supports treating different incident particles as sequential microscopic events while retaining the electron and ion dynamics **within** each event.

The conclusion to carry into the manuscript is:

\[
\boxed{
\text{independent incident-particle events are a justified approximation,}
}
\]

provided that each microscopic event includes the full relevant electron/ion evolution before its surface-deposition result is handed to the slow EQS solver.
