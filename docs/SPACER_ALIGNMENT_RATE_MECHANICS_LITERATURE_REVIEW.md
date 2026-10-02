I found a substantial body of prior work, including several papers and RPC-workshop contributions that are much closer to your project than I initially expected. The most important conclusion is that **each major ingredient of your study has precedent, but I did not find a published work that combines them in the way your present model does**: deliberate inter-gap spacer alignment/staggering, spatially resolved time-dependent resistive field redistribution under irradiation, and electrode mechanics/deformation in the same MRPC design problem.

There is also an unusually relevant statement from the **RPC2012 community itself**. González-Díaz and Sharma argued that a detailed treatment near spacers and of multi-gap field equilibration ultimately requires an electrodynamic, possibly quasi-static, simulation in which the conductivities of gas, coatings, resistive plates and spacers are all part of the model. ([cds.cern.ch](https://cds.cern.ch/record/1456015/files/arXiv%3A1206.2735.pdf)) That is remarkably close to the direction your solver has now taken.

## The closest literature to your project

| Work | What it studies | Relation to your work | Main limitation relative to your model |
|---|---|---|---|
| **Akindinov et al., NIM A 532 (2004), ALICE MRPC prototypes** | Standard, **non-staggered zigzag and staggered zigzag fishing-line routing** | **Very direct precedent for staggering spacers in an MRPC** | Experimental performance study, not a field/rate simulation |
| **Classic L3/CMS double-gap RPC studies** | Spacer grids displaced between the two gas gaps | Direct precedent for deliberately avoiding coincident spacer dead zones | Two-gap wide-gap RPC, not multigap glass MRPC |
| **Mao et al., JINST 16 P12022 (2021)** | “Shifted” vs conventional aligned spacer configurations, COMSOL flow + deformation + electric field | **Closest multiphysics spacer-layout paper** | Large single-gap glass RPC; shift is an in-plane spacer lattice, not successive MRPC-gap staggering |
| **Jash et al., JINST 2015/2016, RPC2016** | Spacer/corner electric-field distortion, signal and timing response | Direct precedent for your local (E)-field maps | Static electrostatics; resistive plates treated as dielectric in 2016 work |
| **Das et al., JINST 17 P09041 (2022), TIPP2021** | Full-current-conservation FEM including electrode/spacer resistivity | Very close to your recent finite-(sigma) extension | Static/dark-current problem, not irradiation-driven transient MRPC |
| **Abbrescia, NIM A 533 (2004)** | Dynamic electrode discharge/recharge under rate | Foundational ancestor of your rate-dependent transient model | Local lumped model rather than spatial 2D spacer geometry |
| **Lippmann, Riegler et al., RPC2005/2006** | Quasi-static Maxwell solution for time-dependent fields after deposited charge | **Very close theoretical ancestor of your EQS formulation** | Idealized planar RPC, no spacer geometry/multigap stack |
| **Liu et al., JINST 16 P11010 (2021)** | MRPC field establishment/recovery vs counting rate, efficiency and timing | Closest modern high-rate MRPC simulation | No spatially resolved spacer-topology problem |
| **RPC2016 mosaic high-rate MRPC** | Low-resistive glass + fishing-line separator + field simulation | Bridges spacer electrostatics and high rate | Static field study |
| **RPC2022 Mylar-spacer MRPC** | Fishing-line dark current/aging; alternate spacer geometry | Very relevant spacer/high-rate evidence | Focus on aging and gas exchange |
| **RPC2024 / Sun et al. NIM A 1081 (2026)** | Fishline vs pad spacer, static (E), CFD, noise/dark current, irradiation | Modern direct evidence that spacer geometry matters strongly | No inter-gap alignment study, no transient EQS |
| **RPC2024 / Yao et al. 2025** | Fishline vs thermal-bonding spacers under high irradiation | Modern spacer/high-rate/aging comparison | Again spacer shape rather than relative gap-to-gap positions |

I will go through the important ones in detail.

---

# 1. The most direct precedent: ALICE explicitly tested staggered fishing lines

This is the paper I would place at the top of your bibliography:

**A.V. Akindinov et al., “Results from a large sample of MRPC-strip prototypes for the ALICE TOF detector,” NIM A 532 (2004) 611–621, DOI 10.1016/j.nima.2004.05.125.** ([fisica.unisa.it](https://www.fisica.unisa.it/antonio.dibartolomeo/Pubblicazioni/Alice/LargeSamplePrototypesMRPC.pdf))

They built MRPC prototypes with three different fishing-line arrangements:

- standard;
- **non-staggered zigzag, Z1**;
- **staggered zigzag, Z2**.

This is not merely terminology from a later interpretation. Figure 12 of the paper explicitly labels the layouts “non-staggered zigzag” and “staggered zigzag.” ([fisica.unisa.it](https://www.fisica.unisa.it/antonio.dibartolomeo/Pubblicazioni/Alice/LargeSamplePrototypesMRPC.pdf))

The particularly interesting part is the motivation. In the non-staggered Z1 configuration, the active area of a pad could be crossed **ten times by fishing lines in the same position**. They were explicitly worried that this geometrical correlation would produce an inefficiency. For Z2, they shifted the fishing-line routing by **2.5 cm between the two MRPC stacks**. ([fisica.unisa.it](https://www.fisica.unisa.it/antonio.dibartolomeo/Pubblicazioni/Alice/LargeSamplePrototypesMRPC.pdf))

Experimentally, the overall efficiency and time resolution versus high voltage were not appreciably different among the configurations. But when they performed local longitudinal scans, they found a small efficiency loss when the beam crossed the coincident line positions in Z1. That loss was absent in the staggered Z2 configuration and in the standard configuration. They estimated the integrated efficiency loss at about 1%, consistent with the geometric dead fraction of a 250-µm line crossing a 2.5-cm pad. ([fisica.unisa.it](https://www.fisica.unisa.it/antonio.dibartolomeo/Pubblicazioni/Alice/LargeSamplePrototypesMRPC.pdf))

This is **very close to your central idea**.

It is not identical, because their 2.5-cm staggering was principally between the two MRPC stacks rather than your more general arrangement

[
x_{mathrm{spacer},1}
eq x_{mathrm{spacer},2}
eq x_{mathrm{spacer},3}
]

among successive gas gaps.

But the physical question is plainly the same family of question:

[
oxed{	ext{Does spatial correlation of spacer perturbations through an MRPC stack matter?}}
]

Their experimental answer was: **yes, locally it can**.

Your contribution goes considerably further because you are asking what happens to the **electric-field solution itself**, including rate-induced resistive redistribution, rather than measuring only geometrical efficiency loss.

---

# 2. Spacer staggering is even older in double-gap RPCs

There is a second, older precedent from L3/CMS-style double-gap RPC technology.

In classic double-gap chambers, cylindrical spacers were placed on a regular grid, but the spacer grids of the two gaps were deliberately **staggered by 5 cm**. The reason was simple: when a particle crosses a spacer in one gas gap, the second gap should still contribute signal. ([dial.uclouvain.be](https://dial.uclouvain.be/pr/boreal/object/boreal%3A154595/datastream/PDF_01/view))

The local beam studies are instructive. The physical spacer grid occupied only about **1.3% of the area**, but degraded performance was detectable over an area approaching 10%, and the average avalanche charge close to a spacer was approximately half that far from it. ([dial.uclouvain.be](https://dial.uclouvain.be/pr/boreal/object/boreal%3A154595/datastream/PDF_01/view))

The L3 system similarly used two single-gap units with the spacer patterns staggered by 5 cm so that they did not overlap. ([citeseerx.ist.psu.edu](https://citeseerx.ist.psu.edu/document?doi=f34e957c59e668193254987d1173a87b12ab2598&repid=rep1&type=pdf))

This tells us two things relevant to your simulation.

First, avoiding spacer alignment is not an arbitrary new geometrical idea. It has a clear historical detector-physics rationale.

Second, the **region influenced by a spacer can be much larger than its purely geometrical cross-section**. That makes your calculation of

[
E(x,z),qquad
E_{m gap}(x),qquad
mathbf J(x,z)
]

particularly worthwhile. A binary “spacer / no spacer” active-area calculation does not capture the full affected region.

---

# 3. But there is an opposing mechanical argument for alignment

This was one of the most interesting findings of the review.

Some CMS barrel construction documentation describes the two gaps as having **overlapping spacers specifically to avoid gap deformation**. It also describes the chamber as a self-supporting structure applying gentle pressure to keep the layers in contact. ([slideserve.com](https://www.slideserve.com/dextra/production-and-test-of-150-barrel-rpc-chambers-of-the-cms-experiment-at-lhc-collider))

I would treat that particular evidence cautiously because the explicit wording comes from a production/conference presentation rather than the cleanest peer-reviewed derivation. Nevertheless, it exposes a genuine engineering conflict:

[
oxed{	ext{electrical/efficiency argument}ightarrow	ext{stagger spacers}}
]

whereas

[
oxed{	ext{mechanical support argument}ightarrow	ext{align support points}}
]

can sometimes arise.

This is potentially **extremely important for your future study**.

If spacers are aligned through the stack, one can imagine something close to a mechanical support column:

```text id="9mtvim"
glass
  ●
glass
  ●
glass
  ●
glass
```

whereas a staggered arrangement gives something more like

```text id="itni7m"
glass
 ●
glass
          ●
glass
                   ●
glass
```

For a floating thin glass sheet, those are very different support conditions.

Therefore your eventual design optimization may not have a trivially monotonic answer. Staggering may reduce correlation of electric-field/dead-zone perturbations while increasing unsupported spans or bending of some plates.

That is not speculation without context: there is a published RPC study aimed precisely at the spacer/mechanics compromise.

---

# 4. Mao et al. is the paper you should study very carefully

**L. Mao et al., “Performance study of large-area glass resistive plate chambers with different spacer configurations,” JINST 16 (2021) P12022.** ([arxiv.org](https://arxiv.org/abs/2108.12843))

This is probably the **closest overall methodological precedent** to the future mechanical part of your project.

The authors proposed a new **“shifted” spacer configuration** and explicitly compared it with a classical aligned spacer configuration using **COMSOL Multiphysics**. They investigated:

- gas flow;
- electrode deformation;
- electric field.

That wording appears explicitly in their presentations describing the work. ([indico-tdli.sjtu.edu.cn](https://indico-tdli.sjtu.edu.cn/event/769/contributions/3311/))

Their optimized layout used 76 spacers instead of 100, reducing the spacer count by 24%, while retaining broadly similar electrode-deformation uniformity and improving gas-flow characteristics. They subsequently built (1	imes1 {m m^2}) glass RPC prototypes, both achieving muon efficiencies above 95%. ([arxiv.org](https://arxiv.org/abs/2108.12843))

The reported deformation comparison is particularly useful:

| Quantity | Reference spacers | Shifted spacers |
|---|---:|---:|
| Mean gas-gap thickness | 1.193 mm | 1.189 mm |
| RMS deformation | 0.003 mm | 0.005 mm |
| (sigma_d/ar d) | 0.25% | 0.42% |

Those numbers come from their CALOR2022 presentation. ([indico.ihep.ac.cn](https://indico.ihep.ac.cn/event/16509/contributions/48358/attachments/22961/26045/20220525-SDHCAL.pdf))

This paper should not be described as having solved your precise problem. Their “shift” is principally a **two-dimensional support-lattice optimization in a large-area glass RPC**, not the inter-gap stagger sequence you are studying inside an MRPC.

Nevertheless, it establishes that

[
oxed{
	ext{spacer layout}
longrightarrow
{	ext{gas flow},	ext{mechanical deformation},	ext{electric field},	ext{dead area}}
}
]

is already recognized as a coupled RPC design problem.

Your next mechanical calculation would therefore sit in a legitimate existing line of detector R&D rather than being an exotic side question.

---

# 5. Static electric-field distortion around spacers is well established

The INO simulation program contains several directly relevant papers.

Abhik Jash and collaborators modeled the electric field around button spacers, edge spacers and chamber corners using FEM/COMSOL and neBEM/Garfield methods. Their RPC2016 paper then propagated these field distortions into signal and timing calculations. ([arxiv.org](https://arxiv.org/abs/1605.02154))

Their RPC2016 work is especially useful because the authors explicitly acknowledge a limitation that your model addresses. They state that a treatment including the **time dependence of the electric field due to the finite bulk resistivity of the RPC plate** would be needed for a more extensive simulation; their own calculation assumed a static multi-dielectric electrostatic configuration. ([researchgate.net](https://www.researchgate.net/publication/302576072_Numerical_study_on_the_effect_of_design_parameters_and_spacers_on_RPC_signal_and_timing_properties))

So the progression is almost:

[
	ext{Jash et al.}:
quad

ablacdot(epsilon
abla V)=0
]

around detailed spacer geometry,

whereas your present model tackles

[
oxed{

ablacdot
left(
sigma
abla V+
epsilon
abladot V
ight)
=
	ext{rate-loading source}
}
]

on the complete stack.

That is a genuine extension in physical content.

---

# 6. Your finite spacer conductivity extension has a very close precedent

The recent work by **Subhendu Das, Jaydeep Datta, Nayana Majumdar and Supratik Mukhopadhyay** is important here.

Their TIPP2021 contribution and subsequent JINST paper formulate an RPC using the **law of full current conservation** and FEM, including the electrical properties of both electrodes and spacers. ([indico.cern.ch](https://indico.cern.ch/event/981823/contributions/4295493/))

This is remarkably compatible with the logic of the branch we just implemented.

They found that dark current can preferentially pass through button and side spacers when spacer resistivity is appreciably below the effective gas resistivity, and identify the ratio of spacer to electrode resistivity as an important control parameter for potential distribution. ([researchgate.net](https://www.researchgate.net/publication/360232968_Studies_on_Electrical_Properties_of_Resistive_Plate_Chamber_RPC))

That means your recent decision to replace

[
sigma_{m spacer}=0
]

with a finite

[
sigma_{m spacer}>0
]

is not merely a numerical embellishment. It is supported by an existing RPC modeling tradition based on current conservation.

Their quantitative material parameters should **not** simply be transplanted into your model because geometry, polymers, humidity and gas conditions differ. But conceptually the correspondence is strong.

Indeed, it also helps explain why the very small conductivity we selected produced almost no change: their simulations emphasize that current redistribution depends strongly on the relative material resistivities.

---

# 7. The high-rate part of your calculation has a long theoretical lineage

Your equation

[
mathbf Cdot{mathbf V}
+
mathbf Gmathbf V
=
mathbf I_{m avalanche}(mathbf V)
]

belongs to an established line of RPC rate-effect theory, although your spatial geometry is more detailed.

One early model is Carboni et al., **“A model for RPC detectors operating at high rate,” NIM A 498 (2003) 135–142**. They describe current saturation at high flux and show the central role of bulk electrode resistivity in rate capability. ([research.unipd.it](https://research.unipd.it/handle/11577/2525088))

Abbrescia's **“The dynamic behaviour of Resistive Plate Chambers”** then explicitly moved beyond static modeling by coupling electrode discharge/recharge to avalanche processes as incident rate becomes significant. ([researchgate.net](https://www.researchgate.net/publication/237403120_The_dynamic_behaviour_of_Resistive_Plate_Chambers?utm_source=chatgpt.com))

Even closer mathematically is Lippmann, Riegler and collaborators' RPC2005/2006 work. They derive the exact time-dependent field generated by deposited charge on resistive electrodes in the **quasi-static Maxwell approximation**, finding a continuous spectrum of recovery times rather than one simple RC constant, and use the result in Monte Carlo rate simulations. ([sciencedirect.com](https://www.sciencedirect.com/science/article/abs/pii/S0920563206004385))

That is conceptually very close to your model. The important difference is geometry:

[
	ext{Lippmann/Riegler: analytic ideal planar geometry}
]

versus

[
	ext{your model: numerical heterogeneous }x-z	ext{ stack with explicit spacers}.
]

---

# 8. There is already a modern MRPC high-rate simulation

You definitely need to cite:

**J. Liu et al., “Simulation of MRPC performance under different counting rates,” JINST 16 (2021) P11010.** ([researchgate.net](https://www.researchgate.net/publication/356142009_Simulation_of_MRPC_performance_under_different_counting_rates))

They simulate particle interactions with Geant4, avalanche multiplication including space charge, induced signals and electronics, and incorporate a model for the **establishment and recovery of the internal MRPC electric field at high counting rate**. They calculate efficiency and timing as functions of rate and detector structure and compare with measurements. ([researchgate.net](https://www.researchgate.net/publication/356142009_Simulation_of_MRPC_performance_under_different_counting_rates))

Their low-resistivity-glass MRPC calculations/measurements reach roughly 90% efficiency with 60–80 ps timing at fluxes approaching (70 {m kHz/cm^2}). ([researchgate.net](https://www.researchgate.net/publication/356142009_Simulation_of_MRPC_performance_under_different_counting_rates))

This is probably your most important modern reference for the statement:

> A self-consistent recovery of the MRPC internal field is necessary to model high-rate performance.

But their principal objective is efficiency/time resolution versus flux. It is not a spatial study of spacer alignment.

So again, the two research lines nearly touch but do not actually merge.

---

# 9. RPC2016 already connected high-rate MRPCs and separator field simulations

At RPC2016 there was a contribution titled **“Performance study of mosaic high rate MRPC.”**

The prototype used low-resistivity glass and a 0.5-mm fishing-line separator. They carried out an electric-field simulation and reported that roughly 0.1% of the detector area was affected by the separator and that even this region retained substantial efficiency. ([indico.ugent.be](https://indico.ugent.be/event/1/timetable/?view=standard_numbered_inline_minutes))

This is directly relevant because it combines:

[
	ext{high-rate MRPC design}
+
	ext{explicit spacer geometry}
+
	ext{electric-field calculation}.
]

But again the field calculation is essentially a static spacer-local analysis, not the coupled time-dependent field-sag problem you are doing.

---

# 10. Spacer physics has become a major high-rate MRPC issue recently

The RPC2022 and RPC2024 programs show a clear shift in attention toward spacers.

At **RPC2022**, Botan Wang presented a sealed MRPC using Mylar spacers. Their motivation was experimental evidence that fishing-line spacers were sources of increasing dark current and noise under irradiation. The Mylar-spacer prototype showed improved luminosity tolerance, with cosmic measurements around 95% efficiency and 80 ps timing. ([indico.cern.ch](https://indico.cern.ch/event/1123140/timetable/?view=nicecompact))

At **RPC2024**, Kai Sun presented a systematic pad-versus-fishing-line study. The RPC2024 contribution reports noise concentrated at spacer positions and a dramatically lower noise rate for pad-spacer detectors under comparable conditions. ([indico.global](https://indico.global/event/6191/contributions/51158/))

That work has now appeared as:

**K. Sun et al., “Noise and performance study of sealed MRPC detectors with different spacers,” NIM A 1081 (2026) 170902.** ([sciencedirect.com](https://www.sciencedirect.com/science/article/pii/S0168900225007041?dgcid=rss_sd_all))

It combines:

[
	ext{static electric-field simulation}
+
	ext{CFD}
+
	ext{irradiation}
+
	ext{dark current/noise}
+
	ext{efficiency/timing}.
]

The authors report stronger local electric fields around fishing-line spacers than around the pad-spacer design and relate spacer geometry to electrical creepage, dark current and aging. ([sciencedirect.com](https://www.sciencedirect.com/science/article/pii/S0168900225007041?dgcid=rss_sd_all))

This is an important paper for you because it confirms experimentally that the apparently small local region around a spacer can become a **high-rate stability problem**, not merely a small acceptance loss.

---

# 11. RPC2024 also produced a new anti-aging spacer architecture

Another highly relevant RPC2024 contribution is Ming Yao et al.'s **thermal-bonding-spacer MRPC**.

The motivation given at the workshop was that CBM-TOF MRPCs can experience fluxes from hundreds of Hz/cm² up to around (25~{m kHz/cm^2}), and that conventional fishing-line regions suffer from strong electric fields and inadequate local gas exchange, contributing to aging. ([indico.cern.ch](https://indico.cern.ch/event/1354736/contributions/contributions.pdf))

They replaced fishing lines with cylindrical thermal-bonding spacers and subsequently published the detector and microscopic aging studies in NIM A in 2025. Electric-field calculations were used as part of the interpretation. ([inspirehep.net](https://inspirehep.net/literature/2934860))

Again, what is being optimized is **spacer geometry/material**, not staggered placement. But it demonstrates that spacer-local electrostatics is becoming a first-order high-rate MRPC design concern.

---

# 12. The 2026 high-rate MRPC review essentially validates your choice of research axes

The new review by Kai Sun, Shihao Zhang and Yi Wang,

**“High rate MRPC technology for TOF systems and beyond,” Frontiers in Detector Science and Technology 4 (2026)**,

is useful as the contemporary overview. It organizes the high-rate problem into three major directions:

- resistive-electrode optimization and voltage drop / field recovery;
- gas-flow/aging optimization;
- spacer-related local-field/noise/dark-current optimization. ([frontiersin.org](https://www.frontiersin.org/journals/detector-science-and-technology/articles/10.3389/fdest.2026.1826588/full))

That decomposition is almost precisely the parameter space you are beginning to connect.

Of particular relevance to your proposed mechanics study, the review states that the low-resistivity glass used in high-rate MRPCs has mechanical limitations and that adequate spacer support is needed to prevent glass deformation and maintain uniform gas gaps. At the same time, spacer structures reduce active area and introduce local field distortions. ([researchgate.net](https://www.researchgate.net/publication/406941259_High_rate_MRPC_technology_for_TOF_systems_and_beyond/download))

So the mechanical/electrical conflict you are interested in is explicitly recognized in the current MRPC literature.

---

# 13. The RPC2012 “manifesto” deserves special emphasis

This may actually be the most useful citation for explaining *why your particular simulation is worth doing*.

The RPC2012 community review states, in its simulation section, that when one wants to understand behavior near

> “counter edges, spacers, ... connections”

and the general dynamic response, one ultimately needs 3D simulation. It then argues that a proper description of **multi-gap field equilibration** should use an electrodynamic, possibly quasi-static, calculation without making idealizing assumptions about the conductivities of gas, HV coating, resistive plates or spacers. ([cds.cern.ch](https://cds.cern.ch/record/1456015/files/arXiv%3A1206.2735.pdf))

That is almost a research program for what you are doing.

Your current code is still 2D rather than full 3D and your avalanche response remains a macroscopic closure. But conceptually:

[
	ext{gas }epsilon,sigma
]

[
	ext{spacer }epsilon,sigma
]

[
	ext{glass }epsilon,sigma
]

[
+	ext{ floating internal electrodes}
]

[
+	ext{ rate-dependent charge injection}
]

[
+	ext{ complete multigap EQS evolution}
]

is a significant realization of precisely that proposed direction.

---

# Where I think your work genuinely sits in the literature

After searching RPC conference proceedings, JINST, NIM A, arXiv/INSPIRE and current high-rate MRPC literature, I would describe the research landscape as four largely separate traditions.

**Spacer topology.** ALICE, L3 and CMS already establish experimentally that the relative placement of spacers between gaps matters. In particular, ALICE provides a direct MRPC precedent for staggered versus non-staggered fishing-line routing. ([fisica.unisa.it](https://www.fisica.unisa.it/antonio.dibartolomeo/Pubblicazioni/Alice/LargeSamplePrototypesMRPC.pdf))

**Spacer electrostatics.** Jash et al., the mosaic-MRPC work, and the recent pad/TBS literature establish that spacer shape and dielectric geometry distort the local field and can affect efficiency, timing, noise and aging. ([arxiv.org](https://arxiv.org/abs/1605.02154))

**High-rate field dynamics.** Carboni, Abbrescia, Lippmann/Riegler and Liu et al. establish the relationship among event rate, deposited avalanche charge, electrode resistivity, voltage sag and field recovery. ([research.unipd.it](https://research.unipd.it/handle/11577/2525088))

**Structural mechanics.** Mao et al. show that spacer patterns can and should be optimized simultaneously for electrode deformation, gas flow, field and inactive area. ([indico-tdli.sjtu.edu.cn](https://indico-tdli.sjtu.edu.cn/event/769/contributions/3311/))

What I **did not find** is a published study that puts those four things together and asks:

[
oxed{
egin{aligned}
&	ext{given an MRPC stack,}\
&	ext{should spacers in successive gaps be vertically aligned}\
&	ext{or deliberately decorrelated/staggered,}\
&	ext{once both high-rate EQS field redistribution}\
&	ext{and mechanical deformation are included?}
end{aligned}
}
]

That is the research gap I would focus on.

I would not claim yet that nobody has ever performed such a calculation internally. The RPC community has decades of unpublished design studies, internal notes and conference slides. But from the published and publicly indexed material I could locate, **the exact coupled problem appears largely open**.

---

# What your present model adds relative to these papers

Your current calculation already occupies an interesting intermediate level between the existing models.

Compared with the ALICE/L3 spacer studies, you resolve the **field mechanism** behind spatial correlation rather than only measuring the resulting dead zone.

Compared with Jash and the recent fishline/pad simulations, your field is **dynamic and resistive**, not purely electrostatic.

Compared with Carboni/Abbrescia/Lippmann/Liu, you explicitly resolve the **heterogeneous spacer geometry and lateral current redistribution**.

Compared with Mao, your spacer shift occurs **between successive gaps of a genuinely multigap stack**, and your electrical solution includes floating internal glass electrodes and rate loading.

And since the finite-(sigma) branch we just tested, you also no longer need to classify gas and spacer as mathematically perfect insulators, which puts the passive EQS formulation particularly close to the direction suggested at RPC2012. ([cds.cern.ch](https://cds.cern.ch/record/1456015/files/arXiv%3A1206.2735.pdf))

---

# The mechanical extension I would build next

The literature changes my view slightly on what the next model should be.

I would **not** begin with a fully simultaneous nonlinear electro-mechanical PDE solver. A scientifically clean first mechanical study would be a one-way or iteratively coupled calculation:

[
	ext{spacer arrangement}
ightarrow
	ext{glass deflection}
ightarrow
d_{m gap}(x,y)
ightarrow
	ext{EQS field solution}
ightarrow
E_{m gap}(x,y,t).
]

The mechanical model should include the glass elastic modulus and Poisson ratio, actual plate dimensions/thickness, frame or edge constraints, spacer contact regions, assembly/contact pressure, gas pressure differential if relevant, and later Maxwell traction if it proves non-negligible.

For a thin glass electrode the flexural rigidity scales as

[
D=rac{Et^3}{12(1-
u^2)},
]

and plate deflections scale very strongly with unsupported span. Consequently, moving a support from directly opposite another support to a staggered location can have a much larger mechanical effect than its small geometrical displacement might initially suggest.

This becomes especially important for an **internal glass plate**, because it is bounded by two gas gaps. With aligned spacers it may be effectively supported at the same (x,y) coordinates from both sides. With staggered spacers, the two faces can have different contact/support locations.

That is precisely where a purely electrical argument of “stagger everything” could cease to be optimal.

Eventually the coupled problem could include electrostatic pressure. Locally, the Maxwell normal traction scale is roughly

[
p_{m el}simrac12epsilon E_n^2.
]

For a perfectly symmetric interior plate, pressure contributions from its two faces may largely cancel. But high-rate voltage sag, staggered spacer geometry and plate deformation can break that symmetry. Whether this term is actually important compared with mechanical assembly or gas loads should be **calculated rather than assumed**.

For mechanics I also think you will eventually need **3D (x-y-z)** rather than only your current (x-z) cross-section. A disk spacer or a line support is fundamentally a plate-support problem in two in-plane dimensions. Your present 2D EQS solver remains extremely valuable for screening geometries; the structural model could initially be separate and feed a deformed gap profile back into it.

---

# The publication niche I see

A defensible way to frame a future paper would be something like:

> **Spacer topology in multigap resistive plate chambers: coupled consequences for local fields, rate-induced field redistribution and mechanical gap stability.**

The intellectual hook would not be “we invented staggered spacers.” That would be false given ALICE and L3.

The stronger and, I think, more interesting question is:

[
oxed{	ext{Why should the spacers be aligned or staggered?}}
]

and answering it quantitatively in terms of competing observables:

[
Delta E/E_0,
quad
E_{max},
quad
J_x,J_z,
quad
	ext{rate-induced sag},
quad
	ext{dead-area correlation},
quad
Delta d_{m gap},
quad
sigma(d_{m gap}),
quad
	ext{glass stress}.
]

The literature already supplies evidence that **both sides of the tradeoff are real**. ALICE/L3 show the benefit of decorrelating spacer dead zones; CMS construction experience and Mao et al. show that support topology matters mechanically; modern CBM work demonstrates that the spacer region itself can become a limiting high-rate/aging structure. ([fisica.unisa.it](https://www.fisica.unisa.it/antonio.dibartolomeo/Pubblicazioni/Alice/LargeSamplePrototypesMRPC.pdf))

That makes the problem considerably stronger scientifically than a simple “staggered produces a prettier field map” study.

For immediate reading, I would prioritize Akindinov 2004, Mao 2021, the RPC2012 manifesto, Lippmann/Riegler 2006, Liu 2021, Jash RPC2016, Das 2022, and the Sun 2026 high-rate MRPC review. Those eight papers essentially define the different axes of the problem. [ALICE MRPC spacer-layout paper](https://www.fisica.unisa.it/antonio.dibartolomeo/Pubblicazioni/Alice/LargeSamplePrototypesMRPC.pdf?utm_source=chatgpt.com) [Mao et al. spacer-configuration study](https://arxiv.org/abs/2108.12843?utm_source=chatgpt.com) [RPC2012 simulation manifesto](https://arxiv.org/abs/1206.2735?utm_source=chatgpt.com) [Jash et al. RPC2016 spacer simulation](https://arxiv.org/abs/1605.02154?utm_source=chatgpt.com) [Das et al. electrical-properties model](https://arxiv.org/abs/2204.12986?utm_source=chatgpt.com) [2026 high-rate MRPC review](https://www.frontiersin.org/journals/detector-science-and-technology/articles/10.3389/fdest.2026.1826588/full?utm_source=chatgpt.com)

The literature review therefore changes the assessment significantly: **there is strong prior art for spacer staggering and for each component model, but there still appears to be a meaningful, publishable gap at their intersection, particularly the competition between inter-gap spacer correlation, transient high-rate EQS response, and structural deformation of thin glass electrodes.**