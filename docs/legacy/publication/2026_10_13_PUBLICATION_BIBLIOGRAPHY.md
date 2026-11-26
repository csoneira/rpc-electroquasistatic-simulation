# Working bibliography for the MRPC high-rate / spacer / EQS project

## Purpose

This file is the **canonical bibliography ledger** for the publication-oriented work in this repository. It consolidates the papers explicitly identified during the high-rate RPC/MRPC, spacer-geometry, field-distortion, finite-conductivity, mechanics, ageing, and microscopic-avalanche literature passes.

The goal is to prevent references from being lost across discussion notes. When a new paper is used in a literature pass, validation argument, or publication-positioning discussion, it should also be added here.

The list is deliberately split by bibliographic status:

- peer-reviewed papers and formal proceedings papers are listed as normal references;
- workshop/conference/technical sources that were important to the reasoning are preserved separately;
- items mentioned in the literature review for which the exact bibliographic record has not yet been pinned down are retained as **TODOs rather than guessed**.

This is a working research bibliography, not yet a journal-style reference section. DOI/arXiv identifiers are included where they were established during the pass.

---

## 1. High-rate RPC/MRPC electrodynamics and avalanche modelling

### Riegler, Lippmann & Veenhof — foundational RPC detector simulation

**W. Riegler, C. Lippmann and R. Veenhof**, “Detector physics and simulation of resistive plate chambers,” *Nuclear Instruments and Methods in Physics Research Section A* **500** (2003) 144–162.  
DOI: https://doi.org/10.1016/S0168-9002(03)00337-1

Project relevance: foundational microscopic RPC simulation chain used in the literature reading order: primary ionisation, avalanche statistics, signal induction and frontend response.

### Lippmann & Riegler — dynamic avalanche space-charge simulation

**C. Lippmann and W. Riegler**, “Simulation of space charge effects in resistive plate chambers,” *IEEE Transactions on Nuclear Science* **50** (2003) 797–802.  
DOI: https://doi.org/10.1109/TNS.2003.814536

Project relevance: explicit dynamic calculation of the avalanche’s own electric field and self-consistent space-charge saturation; the shorter precursor/complement to the extended 2004 NIM A treatment.

### Carboni et al. — stationary high-rate RPC model

**G. Carboni et al.**, “A model for RPC detectors operating at high rate,” *Nuclear Instruments and Methods in Physics Research Section A* **498** (2003) 135–142.  
DOI: https://doi.org/10.1016/S0168-9002(02)02082-X

Project relevance: stationary relation among flux, average avalanche charge, electrode resistance, current, and effective gap voltage; the macroscopic starting point for rate-induced voltage sag and current saturation.

### Abbrescia — dynamic single-cell recharge model

**M. Abbrescia**, “The dynamic behaviour of Resistive Plate Chambers,” *Nuclear Instruments and Methods in Physics Research Section A* **533** (2004) 7–10.  
DOI: https://doi.org/10.1016/j.nima.2004.06.119

Project relevance: event-by-event local discharge/recharge and field recovery; an important predecessor of the distributed EQS interpretation.

### Lippmann & Riegler — extended microscopic avalanche space-charge treatment

**C. Lippmann and W. Riegler**, “Space charge effects in Resistive Plate Chambers,” *Nuclear Instruments and Methods in Physics Research Section A* **517** (2004) 54–76.  
DOI: https://doi.org/10.1016/j.nima.2003.08.174

Project relevance: microscopic charge-vs-field source used for the digitized Fig. 11a reference curves and the present `q(E,gap)` validation/LUT work.

### Akindinov et al. — measured charge versus field in a 250 µm ALICE MRPC

**A. N. Akindinov et al.**, “Operation of the Multigap Resistive Plate Chamber using a gas mixture free of flammable components,” *Nuclear Instruments and Methods in Physics Research Section A* **532** (2004) 562–565.  
DOI: https://doi.org/10.1016/j.nima.2004.04.249

Project relevance: source of the digitized standard-mixture total-charge curve used by the measurement-anchored `alice_250um_empirical` deposited-charge closure. The repository's conversion from measured ten-gap total charge to per-gap `q_dep` by division by ten is an explicit modeling assumption, not a directly reported experimental quantity.

### González-Díaz et al. — analytical rate effects

**D. González-Díaz, P. Fonte, J. A. Garzón and A. Mangiarotti**, “An analytical description of rate effects in timing RPCs,” *Nuclear Physics B - Proceedings Supplements* **158** (2006) 111–117.  
DOI: https://doi.org/10.1016/j.nuclphysbps.2006.07.026

Project relevance: dynamic field fluctuations, equivalent-RC description, avalanche-charge spectra, and rate-dependent timing effects.

### Lippmann, Riegler & Kalweit — quasi-static Maxwell rate effects

**C. Lippmann, W. Riegler and A. Kalweit**, “Rate effects in resistive plate chambers,” *Nuclear Physics B - Proceedings Supplements* **158** (2006) 127–130.  
DOI: https://doi.org/10.1016/j.nuclphysbps.2006.07.037

Project relevance: principal classical high-rate validation target for the present EQS solver; quasi-static Maxwell response to deposited charge and Fig. 3b field-reduction benchmark.

### Wang et al. — standalone MRPC waveform simulation

**F. Wang, D. Han, Y. Wang, Y. Yu, Q. Zhang, B. Guo and Y. Li**, “A standalone simulation framework of the MRPC detector read out in waveforms,” *Journal of Instrumentation* **13** (2018) P09007.  
DOI: https://doi.org/10.1088/1748-0221/13/09/P09007  
arXiv: https://arxiv.org/abs/1805.02387

Project relevance: microscopic/event-level MRPC simulation used to understand the avalanche side of the later Liu high-rate framework.

### Liu et al. — modern MRPC counting-rate simulation

**J. Liu, Y. Yu, Y. Wang, D. Han and Y. Li**, “Simulation of MRPC performance under different counting rates,” *Journal of Instrumentation* **16** (2021) P11010.  
DOI: https://doi.org/10.1088/1748-0221/16/11/P11010

Project relevance: modern end-to-end high-rate MRPC simulation including field establishment/recovery, avalanche production, signals, efficiency, and timing.

### Stocco & Franck — semi-analytical irradiated-RPC model

**D. Stocco and C. M. Franck**, “A semi-analytical approach to modeling performance deterioration in irradiated resistive plate chambers,” *Journal of Physics D: Applied Physics* **58** (2025) 265204.  
DOI: https://doi.org/10.1088/1361-6463/ade3e9

Project relevance: modern stochastic/semi-analytical treatment of irradiation-induced local gap-voltage deterioration, including a spatial two-dimensional extension. It is important prior art for spatial high-rate response and narrows the present project's novelty claim to direct heterogeneous finite-geometry EQS rather than high-rate spatial modeling in general.

### Stocco, Pulver & Franck — Markov high-rate RPC model

**D. Stocco, M. Pulver and C. M. Franck**, “Markov modeling of performance deterioration in irradiated resistive plate chambers,” *The European Physical Journal C* **85** (2025) 1381.  
DOI: https://doi.org/10.1140/epjc/s10052-025-15105-w

Project relevance: piecewise deterministic Markov formulation for irradiated RPCs with arbitrary charge spectra and local deposited charge conditioned on instantaneous gap voltage. This establishes that field/voltage-dependent high-rate feedback is not by itself a novelty of the present project. The publisher corrected the article through an erratum, *Eur. Phys. J. C* **85** (2025) 1436, DOI https://doi.org/10.1140/epjc/s10052-025-15172-z.

---

## 2. Spacer geometry, local electrostatics, and mechanical support

### Akindinov et al. — staggered and non-staggered MRPC fishing lines

**A. V. Akindinov et al.**, “Results from a large sample of MRPC-strip prototypes for the ALICE TOF detector,” *Nuclear Instruments and Methods in Physics Research Section A* **532** (2004) 611–621.  
DOI: https://doi.org/10.1016/j.nima.2004.05.125

Project relevance: the most direct experimental precedent found for comparing correlated/non-staggered and staggered fishing-line arrangements in an MRPC.

### Jash et al. — electrostatic field distortion from geometrical artifacts

**A. Jash, N. Majumdar, S. Mukhopadhyay and S. Chattopadhyay**, “Numerical studies on electrostatic field configuration of Resistive Plate Chambers for the INO-ICAL experiment,” *Journal of Instrumentation* **10** (2015) P11009.  
DOI: https://doi.org/10.1088/1748-0221/10/11/P11009

Project relevance: FEM/BEM treatment of edge, corner and spacer perturbations of the RPC electric field and weighting field.

### Jash et al. — spacer influence on signal and timing

**A. Jash, N. Majumdar, S. Mukhopadhyay, S. Saha and S. Chattopadhyay**, “Numerical study on the effect of design parameters and spacers on RPC signal and timing properties,” *Journal of Instrumentation* **11** (2016) C09014.  
DOI: https://doi.org/10.1088/1748-0221/11/09/C09014  
arXiv: https://arxiv.org/abs/1605.02154

Project relevance: propagation of spacer/corner field distortions into detector response; also explicitly motivates the missing time-dependent finite-resistivity extension that the present EQS work addresses.

### Mao et al. — spacer-layout / deformation / field multiphysics

**L. Mao, F. Lagarde, J. Guo, X. Wang, J. Li, Q. Shen, J. Zhu and H. Yang**, “Performance study of large-area glass resistive plate chambers with different spacer configurations,” *Journal of Instrumentation* **16** (2021) P12022.  
DOI: https://doi.org/10.1088/1748-0221/16/12/P12022  
arXiv: https://arxiv.org/abs/2108.12843

Project relevance: the closest methodological precedent identified for a coupled spacer-layout study including gas flow, electrode deformation, electric field, dead area, and prototype testing.

### Das et al. — finite conductivity of electrodes and spacers

**S. Das, J. Datta, N. Majumdar and S. Mukhopadhyay**, “Studies on electrical properties of Resistive Plate Chamber (RPC),” *Journal of Instrumentation* **17** (2022) P09041.  
DOI: https://doi.org/10.1088/1748-0221/17/09/P09041  
arXiv: https://arxiv.org/abs/2204.12986

Project relevance: FEM/full-current-conservation treatment including the electrical properties of RPC electrodes and spacers; a close precedent for finite spacer conductivity in the EQS model.

---

## 3. High-rate MRPC spacer, ageing, and detector-engineering papers

### Wang et al. — Mylar spacers for high-luminosity MRPCs

**B. Wang, K. Sun, Y. Wang, D. Han, I. Deppner, N. Herrmann, B. Guo, X. Chen, D. Liu and Q. Zhang**, “Development of a sealed MRPC with mylar spacers for high luminosity TOF systems,” *Nuclear Instruments and Methods in Physics Research Section A* **1054** (2023) 168454.  
DOI: https://doi.org/10.1016/j.nima.2023.168454

Project relevance: experimental evidence linking conventional fishing-line regions to dark-current/noise problems and an alternative spacer implementation.

### Yao et al. — anti-ageing thermal-bonding-spacer MRPC

**M. Yao, I. Deppner, K. Wang, W. Li, Y. Zhou, D. Hu et al.**, “A novel anti-aging TBS MRPC for CBM-TOF,” *Nuclear Instruments and Methods in Physics Research Section A* **1080** (2025) 170668.  
DOI: https://doi.org/10.1016/j.nima.2025.170668

Project relevance: thermal-bonding-spacer architecture motivated by high-rate ageing and spacer-local effects in CBM-TOF MRPCs.

### Yao et al. — microscopic ageing study and TBS development

**M. Yao, K. Wang, X. Wang, W. Li, Y. Zhou, D. Hu and Y. Sun**, “Investigating MRPC aging and developing anti-aging MRPC with thermal bonding spacers,” *Nuclear Instruments and Methods in Physics Research Section A* **1080** (2025) 170673.  
DOI: https://doi.org/10.1016/j.nima.2025.170673

Project relevance: complementary ageing investigation connecting spacer design with the physical ageing problem.

### Sun et al. — fishline versus alternative spacer noise/performance

**K. Sun, J. Liu, D. Han, B. Guo, S. Wei and Y. Wang**, “Noise and performance study of sealed MRPC detectors with different spacers,” *Nuclear Instruments and Methods in Physics Research Section A* **1081** (2026) 170902.  
DOI: https://doi.org/10.1016/j.nima.2025.170902

Project relevance: modern direct comparison of spacer geometries combining field simulation, irradiation, noise/dark-current observations, and detector performance. The DOI carries 2025 because of the publication workflow; the volume is the 2026 NIM A volume used in the literature review.

### Sun, Zhang & Wang — contemporary high-rate MRPC review

**K. Sun, S. Zhang and Y. Wang**, “High rate MRPC technology for TOF systems and beyond,” *Frontiers in Detector Science and Technology* **4** (2026).  
DOI: https://doi.org/10.3389/fdest.2026.1826588

Project relevance: contemporary overview tying together low-resistivity electrodes, high-rate field recovery, gas/ageing, spacer-local effects, and mechanical support requirements.

---

## 4. Workshop / review / technical sources that were explicitly used in the literature pass

These sources are important to the scientific argument but should not silently be presented as ordinary peer-reviewed journal papers.

### RPC2012 manifesto

**D. González-Díaz and A. Sharma**, “Current Challenges and Perspectives in Resistive Gaseous Detectors: a manifesto from RPC 2012.”  
arXiv: https://arxiv.org/abs/1206.2735

Project relevance: unusually direct statement that realistic treatment near spacers/edges and of multi-gap field equilibration calls for electrodynamic or quasi-static calculations retaining the conductivities of gas, coatings, resistive plates and spacers.

### RPC2016 mosaic high-rate MRPC contribution

**“Performance study of mosaic high rate MRPC,” RPC2016 contribution.**

Project relevance: low-resistivity-glass high-rate MRPC with fishing-line separator and local electric-field simulation. The exact formal proceedings citation should still be resolved before manuscript submission.

### RPC2022 Mylar-spacer contribution

**B. Wang et al.**, RPC2022 contribution on a sealed MRPC using Mylar spacers.

This workshop contribution is retained because it was explicitly used during the literature pass; the corresponding peer-reviewed 2023 NIM A paper is listed above and should be cited preferentially in a manuscript.

### RPC2024 spacer contributions

The literature pass used the RPC2024 contributions by **Kai Sun et al.** (fishline/pad-spacer comparison) and **Ming Yao et al.** (thermal-bonding-spacer MRPC) as contemporary workshop evidence. Their subsequent peer-reviewed publications are listed above and should be the preferred manuscript citations wherever they cover the same claim.

---

## 5. Bibliographic leads explicitly mentioned but not yet uniquely resolved

These entries are deliberately retained so that the bibliography pass does not lose them. They are **not** to be converted into fabricated citations.

1. **Classic L3/CMS double-gap RPC spacer-staggering studies.** The literature review found historical evidence that the spacer grids of the two gaps were deliberately displaced/staggered so that coincident spacer dead regions were avoided. The exact paper(s) supporting the quoted geometry/performance numbers should be identified and entered here before publication.

2. **CMS construction documentation describing overlapping/aligned spacers for mechanical support.** The current evidence in the literature note is a production/conference presentation rather than a clean peer-reviewed derivation. It is useful evidence for the mechanical tradeoff but should remain qualified until a primary technical/published source is pinned down.

3. **Any additional detailed Riegler/Lippmann avalanche-space-charge papers beyond the verified 2003 IEEE TNS and 2004 NIM A papers above.** The high-rate notes mention a broader lineage; any further paper actually used for a manuscript claim should be promoted here only after its exact record is verified.

---

## 6. Source notes inside this repository

The principal literature discussions feeding this bibliography are:

- [`HIGH_RATE_AVALANCHE_MODELING_CONVERSATION_TRANSCRIPT.md`](../research_notes/2026_10_03_RESEARCH_HIGH_RATE_AVALANCHE_MODELING_CONVERSATION_TRANSCRIPT.md)
- [`HIGH_RATE_AVALANCHE_MODELING_SUMMARY.md`](../research_notes/2026_10_04_RESEARCH_HIGH_RATE_AVALANCHE_MODELING_SUMMARY.md)
- [`SPACER_ALIGNMENT_RATE_MECHANICS_LITERATURE_REVIEW.md`](../research_notes/2026_10_03_RESEARCH_SPACER_ALIGNMENT_RATE_MECHANICS_LITERATURE_REVIEW.md)
- [`LIPPMANN_RIEGLER_FIG11A_REFERENCE.md`](./2026_10_12_PUBLICATION_LIPPMANN_RIEGLER_FIG11A_REFERENCE.md)
- [`PUBLICATION_POSITIONING_VALIDATION_AND_MULTIPHYSICS_ROADMAP.md`](./2026_10_12_VALIDATION_PUBLICATION_POSITIONING_VALIDATION_AND_MULTIPHYSICS_ROADMAP.md)
- [`STOCCO_2025_HIGH_RATE_MODELS.md`](../research_notes/2026_10_13_RESEARCH_STOCCO_2025_HIGH_RATE_MODELS.md)
- [`MULTIPHYSICS_EQS_MECHANICAL_COUPLING.md`](./2026_10_05_PUBLICATION_MULTIPHYSICS_EQS_MECHANICAL_COUPLING.md)
- [`ALICE_250UM_EMPIRICAL_CHARGE.md`](./2026_10_12_PUBLICATION_ALICE_250UM_EMPIRICAL_CHARGE.md)
- [`DEPOSITED_CHARGE_SEMANTICS.md`](./2026_11_17_PUBLICATION_DEPOSITED_CHARGE_SEMANTICS.md)

For validation work, the original literature data and the project’s derived comparisons remain in [`reference_data/`](reference_data/). This bibliography should contain literature records, not numerical outputs or digitized-data files.

## Maintenance rule

**Any paper newly introduced into a publication/literature discussion should be added here in the same commit or follow-up commit.** If its exact citation is uncertain, add it under the unresolved section with enough information to recover it later; do not guess the metadata.