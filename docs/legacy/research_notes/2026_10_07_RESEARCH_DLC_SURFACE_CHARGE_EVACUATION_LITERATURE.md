# DLC surface-charge evacuation in RPCs and related resistive gaseous detectors

## Purpose and scope

This note reviews the literature behind **diamond-like carbon (DLC) resistive electrodes and deliberately shortened current-evacuation paths** in RPCs and related gaseous detectors. The specific question is not merely whether DLC can replace glass, but whether a detector can preserve the discharge-limiting benefits of a resistive electrode while giving the average avalanche charge a much shorter and lower-impedance path to a stiff HV/ground reservoir.

This is directly relevant to rate capability. In a resistive gaseous detector, the same resistivity that quenches a discharge also causes a local voltage drop under sustained irradiation. The modern DLC/current-evacuation line of research attempts to **partially decouple these two requirements geometrically**:

- retain enough local resistance around an avalanche/discharge to limit the fast current;
- reduce the distance over which the much smaller average irradiation current must travel before reaching a conductor tied to the HV system.

The central design idea can therefore be summarized as

```text
full avalanche charge collection
        -> resistive DLC surface
        -> lateral current spreading
        -> nearby evacuation conductor / grounding network
        -> HV or ground reservoir
```

rather than suppressing or deleting part of the avalanche charge. Charge conservation is maintained.

---

## 1. The basic rate-capability problem

For an RPC-like detector under sustained irradiation, the mean local avalanche-current density is

\[
j_{\rm av}(x,y)=\Phi(x,y)\,q_{\rm av},
\]

or, in a field-dependent model,

\[
j_{\rm av}(x,y)=\Phi(x,y)\,q_{\rm dep}(E_{\rm eff}).
\]

In conventional RPCs, deposited charge must be replenished through resistive bulk electrodes. The associated voltage drop lowers the effective gas field and therefore degrades gain, efficiency and timing as the rate increases. Traditional routes to higher rate capability are consequently:

1. lower electrode bulk resistivity;
2. thinner electrodes;
3. smaller avalanche charge;
4. combinations of the above.

DLC surface electrodes introduce a different electrical topology. The important material parameter is a **sheet resistance**

\[
R_\square\quad [\Omega/\square],
\]

and the surface current is approximately

\[
\mathbf K_s=-\frac{1}{R_\square}\nabla_s V.
\]

For a uniformly irradiated one-dimensional strip of resistive sheet bounded by ideal evacuation conductors separated by pitch \(p\), a simple stationary sheet model gives

\[
\frac{d^2V}{dx^2}\sim -j_{\rm av}R_\square.
\]

With equal-potential boundaries at \(x=\pm p/2\), the largest voltage depression scales as

\[
\boxed{\Delta V_{\max}\propto j_{\rm av}R_\square p^2}
\]

(and for the ideal 1D uniform case, \(\Delta V_{\max}=j_{\rm av}R_\square p^2/8\)).

This scaling captures the key engineering point: **rate capability is controlled not only by resistivity but also by the distance to the nearest low-impedance evacuation boundary.** Reducing the evacuation pitch can strongly reduce DC voltage sag without making the entire electrode metallic.

The coefficient above is a simplified derivation for an ideal sheet, not a fitted law from the cited papers. Real layouts are 2D and include finite conductor widths, insulating covers, nonuniform irradiation, multiple electrodes and coupling to the gas/electrode stack.

---

## 2. Where the idea came from: resistive MPGDs

The current-evacuation concept did not originate uniquely in RPCs. A closely related technology was developed in resistive Micro-Pattern Gaseous Detectors (MPGDs), especially the **micro-Resistive WELL (μ-RWELL)**.

### 2.1 DLC as a spark-protection layer

Bencivenni et al. studied μ-RWELL detectors in which a thin DLC film forms a resistive anode. The resistive layer suppresses the transition from streamer to spark and allows high gain, but increasing the resistance also worsens rate capability because avalanche charge takes longer or a longer path to reach ground.

A systematic study of μ-RWELL performance versus resistive-stage resistivity was published in 2018:

- G. Bencivenni et al., *Performance of μ-RWELL detector vs resistivity of the resistive stage*, **NIM A 886 (2018) 36–39**.
- DOI: https://doi.org/10.1016/j.nima.2017.12.037

This establishes the fundamental tradeoff that remains central to DLC-RPC design: the resistive film is useful because it limits discharge current, but that same resistance introduces a rate-dependent potential drop.

### 2.2 Dense current-evacuation geometries

The μ-RWELL program then attacked the problem geometrically rather than simply reducing \(R_\square\). The 2019 high-rate-layout paper explicitly states that edge grounding produces position-dependent and long current paths in large detectors and develops alternative evacuation schemes:

- **Double-Resistive Layer (DRL):** two DLC layers coupled by matrices of conductive vias, with another via network connecting the structure to the underlying ground/readout system;
- **Silver Grid (SG):** a dense conductive grid deposited on or associated with the DLC to shorten the path to ground;
- later **Pattern-Etching-Plating (PEP)** layouts developed the same basic concept with improved manufacturability and reduced inactive regions.

Reference:

- G. Bencivenni et al., *The μ-RWELL layouts for high particle rate*, **JINST 14 (2019) P05014**.
- DOI: https://doi.org/10.1088/1748-0221/14/05/P05014

Later summaries report that high-rate μ-RWELL layouts with dense DLC grounding can operate at fluxes in the MHz/cm² regime, including results exceeding 10 MHz/cm² in appropriate configurations:

- G. Bencivenni et al., *The state of art of μ-RWELL technology*, **JINST 18 (2023) C08014**.
- DOI: https://doi.org/10.1088/1748-0221/18/08/C08014
- G. Bencivenni et al., *The micro-RWELL detector for the phase-2 upgrade of the LHCb muon detector*, **NIM A 1049 (2023) 168075**.
- DOI: https://doi.org/10.1016/j.nima.2023.168075

The most important lesson for RPCs is not the absolute flux number, because μ-RWELL amplification geometry is very different. It is the demonstrated **electrical architecture**: a resistive surface can remain spark-protective while a dense grounding network controls the slow/average voltage drop.

### 2.3 The same problem appears immediately: conductors can trigger discharges

The μ-RWELL literature also provides a warning that closely anticipates the DLC-RPC problem. In the Silver-Grid layout, a conductive grid located near the amplification structure can induce discharges over the surface. The solution was to introduce a local dead/protected region above or around the grid. Later layouts were optimized to reduce the resulting geometrical inefficiency.

This is a general principle:

\[
\boxed{\text{shorter current path improves rate capability}}
\]

but simultaneously

\[
\boxed{\text{a nearby conductor reduces local discharge impedance and can enhance fields}}
\]

so the conductor must be geometrically and dielectrically isolated from the avalanche region.

---

## 3. Transfer of the concept to RPCs: the surface Resistive Plate Counter (sRPC)

Bencivenni and collaborators explicitly transferred resistive-MPGD technology to RPCs in the **surface Resistive Plate Counter (sRPC)**. Instead of relying primarily on volume-resistive glass or bakelite, the electrode is based on DLC sputtered onto thin Apical/polyimide foil.

Key references are:

- G. Bencivenni et al., *The surface Resistive Plate Counter: A new RPC based on resistive MPGD technology*, **NIM A 1038 (2022) 166948**.
- DOI: https://doi.org/10.1016/j.nima.2022.166948
- G. Bencivenni et al., *The surface Resistive Plate Counter (sRPC): an RPC based on MPGD technology*, **JINST 18 (2023) C06026**.
- DOI: https://doi.org/10.1088/1748-0221/18/06/C06026

The 2023 sRPC paper emphasizes that industrial DLC sputtering permits large-area surface-resistive electrodes whose sheet resistance can be tuned over orders of magnitude. The reported technological range extends roughly from \(10\,\mathrm{M\Omega/\square}\) to \(10\,\mathrm{G\Omega/\square}\), depending on fabrication and application.

At RPC2022, the group reported a high-rate version with approximately \(7\,\mathrm{G\Omega/\square}\) and a **1 cm current-evacuation pitch**, obtaining a MIP rate capability of about \(3\,\mathrm{kHz/cm^2}\). They explicitly identified conductive-grid insulation, grid geometry, DLC resistivity and grid pitch as the parameters requiring optimization.

This work is important because it shows that the idea of a surface-resistive RPC plus a deliberately distributed HV/ground network is not an isolated MEG-II concept. It is part of a broader transfer of high-rate resistive-MPGD design principles to RPCs.

---

## 4. The MEG-II DLC-RPC program: pushing to MHz/cm²

A second, more aggressive DLC-RPC development line was pursued for a very low-mass background-tagging detector in MEG II. The target application required a detector in an intense low-momentum muon beam, motivating both extremely low material budget and very high rate capability.

### 4.1 Thin DLC-coated polyimide electrodes

Early work established the basic thin-film RPC concept:

- A. Oya et al., *Development of high-rate capable and ultra-low mass Resistive Plate Chamber with Diamond-Like Carbon*, arXiv:2109.13525 (2021).
- https://arxiv.org/abs/2109.13525

The subsequent prototype program used DLC-coated polyimide films and gas gaps around 0.38 mm. A small prototype demonstrated operation under a 1 MHz/cm² low-momentum muon beam.

- K. Yamamoto et al., *Development of ultra-low mass and high-rate capable RPC based on Diamond-Like Carbon electrodes for MEG II experiment*, **NIM A 1054 (2023) 168450**.
- DOI: https://doi.org/10.1016/j.nima.2023.168450
- arXiv: https://arxiv.org/abs/2211.12172

The same development introduced **segmented HV/current-evacuation patterns at about 1 cm pitch** as a route toward larger detectors and higher rates.

### 4.2 Quantitative high-rate prototype results

The 2024 prototype study reports a 2 cm × 2 cm, 384 μm-gap detector using DLC electrodes. Under a 1 MHz/cm² non-MIP charged-particle beam it achieved approximately:

- 42% MIP efficiency per layer;
- 180 ps timing resolution per layer;
- ultra-low material budget compatible with a multilayer concept below about 0.1% radiation length.

Reference:

- K. Ieki et al., *Prototype study of 0.1% X0 and MHz/cm² tolerant Resistive Plate Chamber with Diamond-Like Carbon electrodes*, **NIM A 1064 (2024) 169375**.
- DOI: https://doi.org/10.1016/j.nima.2024.169375

The later 2026 Frontiers paper reports that this small prototype used DLC sheet resistances of roughly 50–70 MΩ/□. The authors analyze the rate-induced voltage drop using a surface-resistive model and emphasize that bringing the HV boundary closer to every irradiated point reduces the sag.

---

## 5. Current-evacuation strips in the DLC-RPC

The next step was to move from edge-fed small prototypes to large-area-compatible electrodes with **strip-shaped conductive evacuation patterns** embedded on the DLC.

### 5.1 Construction

The 2026 design uses:

- ~50 μm polyimide substrate;
- ~0.1 μm DLC layer;
- a Cr/Cu conductive stack on the DLC;
- conductive strips as narrow as about 0.1 mm;
- an insulating solder-mask cover over the conductor;
- photolithographic spacer pillars defining a ~365–375 μm gap.

The tested low-resistance DLC samples were about 6–15 MΩ/□.

Reference:

- S. Ban et al., *A resistive plate chamber using diamond-like carbon electrodes with current evacuation patterns*, **Frontiers in Detector Science and Technology 4 (2026)**.
- DOI: https://doi.org/10.3389/fdest.2026.1832657
- Full text: https://www.frontiersin.org/journals/detector-science-and-technology/articles/10.3389/fdest.2026.1832657/full

### 5.2 Why the strip helps

The conductive strip imposes a near-fixed-potential boundary much closer to the charge-deposition point than an edge connection. Therefore the average avalanche current traverses fewer resistive squares before reaching the supply.

The design objective is **not** to make the gas-facing electrode metallic everywhere. It is to keep most of the active surface resistive while periodically inserting low-impedance current sinks.

This can be viewed as a spatial impedance engineering problem:

\[
R_\mathrm{eff}(x)\sim R_\square\,N_\square(x),
\]

where \(N_\square\) is an effective number of resistive squares between the deposition point and the nearest evacuation conductor. Reducing pitch reduces \(N_\square\) and therefore the average voltage drop.

---

## 6. Why this does not automatically turn the RPC into a spark chamber

DLC is not a metal. A sheet resistance of order \(10\,\mathrm{M\Omega/\square}\), \(100\,\mathrm{M\Omega/\square}\), or higher still provides substantial local series resistance between an avalanche/discharge and the external supply.

For ordinary irradiation, the mean current is small enough that lateral charge can be evacuated without a large DC voltage sag if the path is short. For a rapidly growing discharge, the instantaneous current demand is much larger. The voltage drop across the resistive path then rises sharply and lowers the local amplification field, which contributes to quenching.

However, the metallic evacuation strip creates a dangerous region because near the strip:

1. the resistive path to the supply becomes short;
2. the local effective series resistance is lower;
3. conductor edges and dielectric interfaces can distort the electric field;
4. surface or pillar-mediated discharge paths can form.

Therefore the literature does **not** show that conductive lines are harmless. Quite the opposite: substantial R&D is devoted to preventing them from becoming discharge initiators.

---

## 7. Insulating covers and the measured stability tradeoff

Takahashi et al. and Ban et al. tested insulating covers over the evacuation conductor specifically to restore discharge-quenching capability near the low-impedance strip.

### 7.1 2025 study

- M. Takahashi et al., *Development of a high-rate capable DLC-RPC based on a current evacuation pattern*, **JINST 20 (2025) C06007**.
- DOI: https://doi.org/10.1088/1748-0221/20/06/C06007
- arXiv: https://arxiv.org/abs/2501.05128

The study compared protection-cover widths and demonstrated that the current-evacuation concept can operate, but also reported sudden discharges after extended operation. Damage created conductive paths around spacing pillars, showing that the limiting mechanism was not simply the sheet resistance of the DLC.

### 7.2 2026 extended study

Ban et al. extended the study to higher local hit rates and cover widths from roughly 0.2 to 1.0 mm. For DLC around 10 MΩ/□:

- 0.2–0.3 mm cover widths sustained the highest tested voltages only for a few minutes under the harsher irradiation conditions;
- cover widths of about 0.4 mm or larger improved short-term stability substantially;
- at the highest operating points, even the wider covers eventually showed sudden discharges after roughly 1–2 h;
- at reduced operating voltage, a 0.6 mm-cover configuration was operated for 72 h without observed discharge before the voltage was raised;
- failure/damage was localized around spacing pillars and insulating-cover edges.

The authors conclude that the final operating configuration is not yet established. The MEG-II application itself was abandoned because of stability concerns, while development continues toward beam-monitoring applications.

This is a critical result: **DLC plus evacuation strips solves an important part of the rate-sag problem, but it introduces a coupled electrostatic/material-stability problem at the strip-cover-spacer geometry.**

---

## 8. Anode-side resistance appears especially important for fast discharges

The 2026 DLC-RPC study compares resistive path lengths on the electron-collection (anode) and ion-collection (cathode) sides. Its measurements suggest that discharge quenching is more sensitive to the anode-side resistance. The authors associate this with the much faster electron transport relevant to the early discharge process, whereas positive ions respond much more slowly.

This observation is useful for detector design because it means that simply specifying one global \(R_\square\) and one grid pitch may be insufficient. The two electrodes can have different roles in stability, and the geometry immediately around the electron-collection side may dominate the onset of destructive discharges.

For simulations, this motivates treating the two surface sheets and their evacuation networks separately rather than forcing a symmetric effective-resistance model.

---

## 9. Radiation hardness and aging are independent constraints

High-rate capability and spark suppression are not the only limitations. The MEG-II DLC-RPC aging study accumulated approximately 54 C/cm² under high-intensity X-ray irradiation and observed:

- degradation of gas gain;
- fluorine-related deposits and insulating material on the DLC electrodes;
- repeated discharges involving spacers.

Reference:

- M. Takahashi et al., *Radiation hardness studies of RPC based on diamond-like carbon electrodes for MEG II experiment*, **NIM A 1066 (2024) 169509**.
- DOI: https://doi.org/10.1016/j.nima.2024.169509
- arXiv: https://arxiv.org/abs/2402.19136

Thus a successful surface-current-evacuation design must satisfy at least four independent criteria:

1. acceptable DC voltage drop under irradiation;
2. sufficient fast discharge impedance/quenching;
3. acceptable local fields at conductor/insulator/spacer edges;
4. radiation/chemical stability of both DLC and dielectric structures.

A geometry that is excellent electrically in a short rate test can still fail after accumulated charge.

---

## 10. DLC is a tunable resistive material, not one fixed electrode technology

A 2026 review of DLC for resistive MPGDs summarizes why it is attractive:

- sheet resistance can be tuned over a wide range through deposition conditions and film thickness;
- large-area coatings can be produced by sputtering;
- DLC is mechanically robust and chemically resistant relative to many alternative resistive films;
- it has already been integrated into μ-RWELL, resistive Micromegas, THGEM/RWELL-derived detectors and other architectures.

Reference:

- G. Song et al., *Resistive diamond-like carbon coatings for micro-pattern gaseous detectors: a review from USTC*, **Frontiers in Detector Science and Technology 4 (2026)**.
- DOI: https://doi.org/10.3389/fdest.2026.1769015
- Full text: https://www.frontiersin.org/journals/detector-science-and-technology/articles/10.3389/fdest.2026.1769015/full

The broader MPGD literature reinforces the same design rule: the optimum detector does not simply minimize resistance. It chooses the **resistive scale and grounding geometry together**.

---

## 11. Closely related design families

The literature can be organized into a common electrical family:

| Technology | Resistive element | How average charge is evacuated | Main stability device/problem |
|---|---|---|---|
| Conventional RPC/MRPC | bulk glass/bakelite | through bulk electrode to HV coating | bulk resistivity limits sparks but causes rate sag |
| Low-resistivity/thin-glass MRPC | thinner/lower-ρ bulk glass | shorter/lower-R bulk path | manufacturing, dark current, aging, mechanical constraints |
| sRPC | DLC surface sheet | lateral flow to HV contacts/grid | surface fields and grounding-grid stability |
| MEG-II DLC-RPC | low-R DLC on thin polyimide | dense strip-shaped evacuation conductors | discharges at strip covers and spacing pillars |
| μ-RWELL SRL | DLC resistive anode | lateral flow to edge ground | rate-dependent potential gradient on large areas |
| μ-RWELL SG/PEP/DRL | DLC plus dense conductive grid/vias | short path to distributed ground | grid-induced discharges/dead zones/manufacturability |
| Resistive Micromegas with DLC | DLC resistive anode | resistive spreading to ground/readout structure | spark robustness vs rate and charge spreading |

The unifying quantity is the effective impedance between an avalanche deposition point and a stiff electrical reservoir, over both fast and slow timescales.

---

## 12. What the literature says about the central engineering tradeoff

The most useful synthesis is:

### For rate capability

We want

\[
R_{\rm eff,slow}\downarrow,
\]

so that

\[
\Delta V_{\rm rate}=I_{\rm average}R_{\rm eff,slow}
\]

stays small.

This favors:

- lower \(R_\square\);
- smaller evacuation pitch;
- more distributed HV/ground connections;
- multiple resistive layers or conductive vias/grids.

### For discharge suppression

We want the instantaneous source to see sufficiently large local impedance:

\[
R_{\rm eff,fast}\uparrow,
\]

and we want to avoid exposed high-field metallic/dielectric edges.

This favors:

- finite DLC resistance around the avalanche point;
- insulation over conductors;
- sufficient distance between active avalanche regions and low-impedance metal;
- smooth geometries without sharp triple-junction fields;
- careful spacer placement and materials.

The design problem is therefore **not** “conductive versus resistive.” It is a spatially distributed, timescale-dependent impedance optimization problem.

---

## 13. Consequences for the present MRPC EQS project

This literature suggests a much stronger and more physical research direction than artificially reducing the ion-side avalanche current.

The canonical source should remain charge-conservative:

\[
+j_{\rm av},\qquad -j_{\rm av}.
\]

The new physics should instead enter as an additional **surface conductance layer** on selected gas-facing interfaces.

For a DLC sheet,

\[
\mathbf K_s=-G_\square\nabla_s V_s,
\qquad
G_\square=\frac{1}{R_\square}.
\]

In the present x-z model, this can be implemented naturally as additional lateral conductances joining neighboring interface nodes. A current-evacuation line can then be represented as a local fixed-potential boundary or a finite-impedance connection to the HV ladder.

This leaves the existing avalanche law unchanged:

\[
j_{\rm av}=\Phi q_{\rm dep}(E_{\rm eff}),
\]

and modifies only the passive charge-redistribution network. That separation is physically clean and compatible with the present EQS architecture.

### Recommended first parameter study

A useful initial scan would vary:

- DLC sheet resistance \(R_\square\);
- evacuation-line pitch \(p\);
- conductor width;
- whether one or both gas-facing surfaces carry DLC;
- finite versus ideal conductor/HV impedance;
- uniform versus localized irradiation.

Representative literature-anchored sheet-resistance regimes span at least:

- ~6–15 MΩ/□ in the 2026 low-resistance DLC-RPC strip studies;
- ~50–70 MΩ/□ in earlier small MEG-II DLC-RPC prototypes;
- ~50–100 MΩ/□ typical of several μ-RWELL implementations;
- GΩ/□ regimes in sRPC studies.

These should not be mixed blindly: each detector architecture has different gas gap, avalanche charge, amplification geometry and grounding pitch.

### Quantities to plot

For each configuration, the most informative EQS observables would be:

1. \(E/E_0\) versus irradiation rate;
2. maximum and spatial RMS surface-voltage depression;
3. lateral DLC current density \(K_x\);
4. total current collected by each evacuation strip;
5. local voltage drop as a function of distance from a strip;
6. comparison against the same detector with only bulk glass conduction;
7. sensitivity to evacuation pitch at fixed \(R_\square\);
8. sensitivity to \(R_\square\) at fixed pitch.

A particularly useful dimensionless comparison is whether two layouts with similar products \(R_\square p^2\) show similar far-from-feature voltage sag in the idealized regime. Deviations would quantify the importance of the full 2D stack, finite strip width, nonuniform deposition and bulk-glass paths.

---

## 14. What the present EQS model cannot establish

The existing macroscopic solver can predict whether DLC/current-evacuation geometry improves **slow field preservation and charge redistribution**. It cannot by itself certify discharge stability.

A discharge-safe design ultimately requires a second analysis layer resolving:

- electric-field enhancement at conductor-cover edges;
- spacer/conductor/insulator triple junctions;
- microscopic avalanche-to-streamer transition;
- surface flashover and dielectric charging;
- damage accumulation and aging.

Therefore a configuration that looks optimal in the rate-capability EQS calculation should be interpreted as a candidate for subsequent local electrostatic/discharge analysis, not as a proven stable detector.

The 2025–2026 DLC-RPC literature is an explicit experimental demonstration of why this separation is necessary: the current-evacuation concept suppresses voltage sag, yet long-term operation can still terminate through highly localized discharge damage.

---

## 15. Main conclusions from the literature

1. **The idea is established and physically sound.** Surface-resistive DLC plus distributed current evacuation is a real detector-development line, not a speculative analogy.
2. **It preserves charge conservation.** Avalanche charge is fully collected and then transported through a designed resistive network.
3. **The key variable is effective distance/impedance to HV or ground, not resistivity alone.** The μ-RWELL, sRPC and DLC-RPC programs all exploit this principle.
4. **Dense evacuation networks can produce very large improvements in rate capability.** This is well demonstrated in resistive MPGDs and supported by RPC prototypes, though absolute rates cannot be transferred directly between architectures.
5. **Metallic evacuation structures create their own discharge problem.** μ-RWELL grid layouts require protected/dead regions, and DLC-RPC strips require insulating covers.
6. **The low-resistance MEG-II-style DLC-RPC is not yet a solved long-term technology.** The 2026 work still reports discharge-driven damage after extended high-field irradiation and explicitly states that the final configuration is not established.
7. **Spacer and cover geometry matter as much as sheet resistance.** Failure is strongly localized around pillars and cover edges.
8. **A macroscopic EQS simulation is well suited to the rate-sag part of the problem.** Surface sheet conductance and evacuation electrodes can be added without altering the charge-conservative avalanche source.
9. **A separate local stability model is needed for sparks.** The same geometry that minimizes slow voltage drop can reduce the local fast discharge impedance.

The most promising simulation direction for this project is therefore to study **charge-conservative DLC surface conduction plus distributed evacuation electrodes**, and to treat discharge stability as a distinct second-stage constraint.

---

## References

1. S. Ban, W. Li, W. Ootani, A. Oya, H. Suzuki, M. Takahashi, K. Yamamoto, *A resistive plate chamber using diamond-like carbon electrodes with current evacuation patterns*, Frontiers in Detector Science and Technology 4 (2026). https://doi.org/10.3389/fdest.2026.1832657
2. M. Takahashi et al., *Development of a high-rate capable DLC-RPC based on a current evacuation pattern*, JINST 20 (2025) C06007. https://doi.org/10.1088/1748-0221/20/06/C06007
3. K. Ieki et al., *Prototype study of 0.1% X0 and MHz/cm² tolerant Resistive Plate Chamber with Diamond-Like Carbon electrodes*, NIM A 1064 (2024) 169375. https://doi.org/10.1016/j.nima.2024.169375
4. K. Yamamoto et al., *Development of ultra-low mass and high-rate capable RPC based on Diamond-Like Carbon electrodes for MEG II experiment*, NIM A 1054 (2023) 168450. https://doi.org/10.1016/j.nima.2023.168450
5. M. Takahashi et al., *Radiation hardness studies of RPC based on diamond-like carbon electrodes for MEG II experiment*, NIM A 1066 (2024) 169509. https://doi.org/10.1016/j.nima.2024.169509
6. G. Bencivenni et al., *The surface Resistive Plate Counter: A new RPC based on resistive MPGD technology*, NIM A 1038 (2022) 166948. https://doi.org/10.1016/j.nima.2022.166948
7. G. Bencivenni et al., *The surface Resistive Plate Counter (sRPC): an RPC based on MPGD technology*, JINST 18 (2023) C06026. https://doi.org/10.1088/1748-0221/18/06/C06026
8. G. Bencivenni et al., *Performance of μ-RWELL detector vs resistivity of the resistive stage*, NIM A 886 (2018) 36–39. https://doi.org/10.1016/j.nima.2017.12.037
9. G. Bencivenni et al., *The μ-RWELL layouts for high particle rate*, JINST 14 (2019) P05014. https://doi.org/10.1088/1748-0221/14/05/P05014
10. G. Bencivenni et al., *The state of art of μ-RWELL technology*, JINST 18 (2023) C08014. https://doi.org/10.1088/1748-0221/18/08/C08014
11. G. Bencivenni et al., *The micro-RWELL detector for the phase-2 upgrade of the LHCb muon detector*, NIM A 1049 (2023) 168075. https://doi.org/10.1016/j.nima.2023.168075
12. G. Song et al., *Resistive diamond-like carbon coatings for micro-pattern gaseous detectors: a review from USTC*, Frontiers in Detector Science and Technology 4 (2026). https://doi.org/10.3389/fdest.2026.1769015
13. K. Sun, S. Zhang, Y. Wang, *High rate MRPC technology for TOF systems and beyond*, Frontiers in Detector Science and Technology 4 (2026). https://doi.org/10.3389/fdest.2026.1826588

## Literature-search note

This review was prepared on 2026-10-07 from peer-reviewed papers, arXiv records, CERN/Indico material and contemporary review articles. Numerical values above are tied to their specific detector geometries and should not be transferred directly into an MRPC model without preserving gas gap, irradiation type, avalanche charge, electrode topology and grounding geometry.
