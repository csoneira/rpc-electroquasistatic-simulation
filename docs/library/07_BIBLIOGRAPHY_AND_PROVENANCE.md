# 7. Bibliography and scientific-data provenance

## 7.1 How to use this volume

This bibliography consolidates the literature used during development. DOI metadata was checked against Crossref on 2026-11-25; arXiv identifiers were checked against the arXiv API. The checks and exceptions are recorded in the [bibliography verification report](08_BIBLIOGRAPHY_VERIFICATION.md). Registry metadata is not a substitute for full-text review: cite each paper only for claims supported by its text.

A cross-check against the archived publication, research, and validation notes found that the current-scope DOI/arXiv references are represented here. The early RD5/CMS-proposed double-gap spacer literature is now identified and included. Exact primary documentation for L3 spacer registration and complete proceedings metadata for some workshop contributions remain unresolved; this ledger is a record of identified project sources, not a claim that the wider literature search is exhaustive.

The literature establishes prior art in electroquasistatic theory, RPC field calculations, spacer-related detector response, rate effects, and multigap avalanche/performance simulation. These are not equivalent to a spatially resolved transient EQS calculation of a heterogeneous multigap stack whose deposited charge feeds back on the evolving field. The project's literature review did not identify a completed study demonstrating that full combination, but this is a bounded review finding, not proof of absolute priority. Moreover, the project itself has not yet produced a scientifically complete, converged multigap irradiation result. The matrix source-to-receiver formulation is an extensible route for combining microscopic deposition calculations with macroscopic EQS evolution; the coupling remains to be demonstrated end to end. See [Evidence and limitations](05_EVIDENCE_AND_LIMITATIONS.md).

## 7.2 Peer-reviewed articles and proceedings

### RPC electrodynamics, rate effects, and avalanche modelling

**W. Riegler, C. Lippmann and R. Veenhof**, “Detector physics and simulation of resistive plate chambers,” *Nuclear Instruments and Methods in Physics Research A* **500** (2003) 144–162. DOI: <https://doi.org/10.1016/S0168-9002(03)00337-1>. Foundational detector/avalanche simulation chain.

**C. Lippmann and W. Riegler**, “Simulation of space charge effects in resistive plate chambers,” *IEEE Transactions on Nuclear Science* **50** (2003) 797–802. DOI: <https://doi.org/10.1109/TNS.2003.814536>. Dynamic avalanche space-charge calculation.

**G. Carboni et al.**, “A model for RPC detectors operating at high rate,” *Nuclear Instruments and Methods in Physics Research A* **498** (2003) 135–142. DOI: <https://doi.org/10.1016/S0168-9002(02)02082-X>. Stationary flux, mean charge, electrode resistance and effective gap voltage.

**M. Abbrescia**, “The dynamic behaviour of Resistive Plate Chambers,” *Nuclear Instruments and Methods in Physics Research A* **533** (2004) 7–10. DOI: <https://doi.org/10.1016/j.nima.2004.06.119>. Local discharge and recharge dynamics.

**C. Lippmann and W. Riegler**, “Space charge effects in Resistive Plate Chambers,” *Nuclear Instruments and Methods in Physics Research A* **517** (2004) 54–76. DOI: <https://doi.org/10.1016/j.nima.2003.08.174>. Avalanche charge-versus-field source used for the Lippmann–Riegler input work.

**A. V. Akindinov et al.**, “Results from a large sample of MRPC-strip prototypes for the ALICE TOF detector,” *Nuclear Instruments and Methods in Physics Research A* **532** (2004) 611–621. DOI: <https://doi.org/10.1016/j.nima.2004.05.125>. Experimental precedent for spacer/fishing-line arrangements in MRPC prototypes.

**A. N. Akindinov et al.**, “Operation of the Multigap Resistive Plate Chamber using a gas mixture free of flammable components,” *Nuclear Instruments and Methods in Physics Research A* **532** (2004) 562–565. DOI: <https://doi.org/10.1016/j.nima.2004.04.249>. Source of the digitized ALICE 250-µm charge curve; mapping ten-gap total charge to one-gap charge by division by ten is a project assumption.

**D. González-Díaz, P. Fonte, J. A. Garzón and A. Mangiarotti**, “An analytical description of rate effects in timing RPCs,” *Nuclear Physics B Proceedings Supplements* **158** (2006) 111–117. DOI: <https://doi.org/10.1016/j.nuclphysbps.2006.07.026>.

**C. Lippmann, W. Riegler and A. Kalweit**, “Rate effects in resistive plate chambers,” *Nuclear Physics B Proceedings Supplements* **158** (2006) 127–130. DOI: <https://doi.org/10.1016/j.nuclphysbps.2006.07.037>. Quasistatic Maxwell treatment and a principal planar comparison.

**A. Akindinov et al.**, “Space charge limited avalanche growth in multigap resistive plate chambers,” *The European Physical Journal C* **34** (Supplement 1) (2004) s325–s331. DOI: <https://doi.org/10.1140/epjcd/s2004-04-031-9>. Direct multigap evidence on space-charge-limited avalanche growth; the project’s archived timescale note also uses its slow signal component when discussing ion drift.

**F. Wang, D. Han, Y. Wang, Y. Yu, Q. Zhang, B. Guo and Y. Li**, “A standalone simulation framework of the MRPC detector read out in waveforms,” *Journal of Instrumentation* **13** (2018) P09007. DOI: <https://doi.org/10.1088/1748-0221/13/09/P09007>; arXiv: <https://arxiv.org/abs/1805.02387>.

**J. Liu, Y. Yu, Y. Wang, D. Han and Y. Li**, “Simulation of MRPC performance under different counting rates,” *Journal of Instrumentation* **16** (2021) P11010. DOI: <https://doi.org/10.1088/1748-0221/16/11/P11010>. Related multigap rate-dependent detector simulation coupling avalanche/readout Monte Carlo to a lumped gap-voltage charge-up model. The model uses rate current \(I=\Phi S Q\), an ohmic glass voltage drop \(V_{\mathrm{glass}}=RI\), and equivalent-RC recovery of gap voltage; it does not solve a spatially heterogeneous 3D EQS potential field.

**D. Stocco and C. M. Franck**, “A semi-analytical approach to modeling performance deterioration in irradiated resistive plate chambers,” *Journal of Physics D: Applied Physics* **58** (2025) 265204. DOI: <https://doi.org/10.1088/1361-6463/ade3e9>. Spatial and stochastic high-rate response.

**D. Stocco, M. Pulver and C. M. Franck**, “Markov modeling of performance deterioration in irradiated resistive plate chambers,” *The European Physical Journal C* **85** (2025) 1381. DOI: <https://doi.org/10.1140/epjc/s10052-025-15105-w>; erratum DOI: <https://doi.org/10.1140/epjc/s10052-025-15172-z>.

### EQS, electrical fields, and spacers

**V. V. Ammosov, V. M. Korablev and V. G. Zaets**, “Electric field and currents in resistive plate chambers,” *Nuclear Instruments and Methods in Physics Research A* **401** (1997) 217–228. DOI: <https://doi.org/10.1016/S0168-9002(97)00800-0>. Important early numerical RPC field/current precedent.

**T. Moers et al.**, “Measurement of the efficiency and time resolution of double-gap resistive plate chambers,” *Nuclear Instruments and Methods in Physics Research A* **345** (1994) 474–481. DOI: <https://doi.org/10.1016/0168-9002(94)90502-9>. Reports a double-gap assembly with the two chambers offset by 5 cm so their spacers do not overlap; it also describes modifying the graphite coating near spacers to reduce local field/noise effects.

**M. Abbrescia et al.**, “Beam test results on double-gap resistive plate chambers proposed for CMS experiment,” *Nuclear Instruments and Methods in Physics Research A* **414** (1998) 135–148. DOI: <https://doi.org/10.1016/S0168-9002(98)00571-3>. Reports 8 mm cylindrical spacers on a 10 cm grid, with the two gaps offset by 5 cm orthogonal to the readout strips, and local efficiency, timing, and signal-charge effects. This is detector-response evidence, not a direct measurement of transient electric-field relaxation.

**M. Abbrescia et al.**, “Local and global performance of double-gap resistive plate chambers operated in avalanche mode,” *Nuclear Instruments and Methods in Physics Research A* **434** (1999) 244–253. DOI: <https://doi.org/10.1016/S0168-9002(99)00534-3>. Examines local and global efficiency and timing in two double-gap chambers; the reported 12 mm spacers on a 10 cm grid overlap when the two RPCs are superimposed. This is a distinct construction/performance case, not a field-relaxation study.

**T. Heubrandtner and B. Schnizer**, “The quasi-static electromagnetic approximation for weakly conducting media,” *Nuclear Instruments and Methods in Physics Research A* **478** (2002) 444–447. DOI: <https://doi.org/10.1016/S0168-9002(01)01799-5>.

**W. Riegler**, “Electric fields, weighting fields, signals and charge diffusion in detectors including resistive materials,” *Journal of Instrumentation* **11** (2016) P11002. DOI: <https://doi.org/10.1088/1748-0221/11/11/P11002>; arXiv: <https://arxiv.org/abs/1602.07949>. Analytical time-dependent fields in multilayer resistive media.

**N. Majumdar, S. Mukhopadhyay and S. Bhattacharya**, “Three-dimensional electrostatic field simulation of a resistive plate chamber,” *Nuclear Instruments and Methods in Physics Research A* **602** (2009) 719–722. DOI: <https://doi.org/10.1016/j.nima.2008.12.098>.

**T. Dey, S. Mukhopadhyay and S. Chattopadhyay**, “Numerical study of effects of electrode parameters and image charge on the electric field configuration of RPCs,” *Journal of Instrumentation* **17** (2022) P04015. DOI: <https://doi.org/10.1088/1748-0221/17/04/P04015>.

**S. Das, J. Datta, N. Majumdar and S. Mukhopadhyay**, “Studies on electrical properties of Resistive Plate Chamber (RPC),” *Journal of Instrumentation* **17** (2022) P09041. DOI: <https://doi.org/10.1088/1748-0221/17/09/P09041>; arXiv: <https://arxiv.org/abs/2204.12986>. Close precedent for heterogeneous 3D passive electrical modelling; reported applications set the particle-current source to zero.

**A. Jash, N. Majumdar, S. Mukhopadhyay and S. Chattopadhyay**, “Numerical studies on electrostatic field configuration of Resistive Plate Chambers for the INO-ICAL experiment,” *Journal of Instrumentation* **10** (2015) P11009. DOI: <https://doi.org/10.1088/1748-0221/10/11/P11009>.

**A. Jash et al.**, “Numerical study on the effect of design parameters and spacers on RPC signal and timing properties,” *Journal of Instrumentation* **11** (2016) C09014. DOI: <https://doi.org/10.1088/1748-0221/11/09/C09014>; arXiv: <https://arxiv.org/abs/1605.02154>.

**L. Mao, F. Lagarde, J. Guo, X. Wang, J. Li, Q. Shen, J. Zhu and H. Yang**, “Performance study of large-area glass resistive plate chambers with different spacer configurations,” *Journal of Instrumentation* **16** (2021) P12022. DOI: <https://doi.org/10.1088/1748-0221/16/12/P12022>; arXiv: <https://arxiv.org/abs/2108.12843>.

**B. Wang et al.**, “Development of a sealed MRPC with mylar spacers for high luminosity TOF systems,” *Nuclear Instruments and Methods in Physics Research A* **1054** (2023) 168454. DOI: <https://doi.org/10.1016/j.nima.2023.168454>.

**M. Yao et al.**, “A novel anti-aging TBS MRPC for CBM-TOF,” *Nuclear Instruments and Methods in Physics Research A* **1080** (2025) 170668. DOI: <https://doi.org/10.1016/j.nima.2025.170668>.

**M. Yao et al.**, “Investigating MRPC aging and developing anti-aging MRPC with thermal bonding spacers,” *Nuclear Instruments and Methods in Physics Research A* **1080** (2025) 170673. DOI: <https://doi.org/10.1016/j.nima.2025.170673>.

**K. Sun et al.**, “Noise and performance study of sealed MRPC detectors with different spacers,” *Nuclear Instruments and Methods in Physics Research A* **1081** (2026) 170902. DOI: <https://doi.org/10.1016/j.nima.2025.170902>.

**K. Sun, S. Zhang and Y. Wang**, “High rate MRPC technology for TOF systems and beyond,” *Frontiers in Detector Science and Technology* **4** (2026). DOI: <https://doi.org/10.3389/fdest.2026.1826588>.

### Detector geometries and prototype references

These sources support the representative construction facts summarized in [Volume 6](06_RESEARCH_PROGRAM.md#source-supported-detector-geometries). Their dimensions refer to the cited prototypes, not every detector associated with the same experiment.

**R. Santonico and R. Cardarelli**, “Development of resistive plate counters,” *Nuclear Instruments and Methods* **187** (1981) 377–380. DOI: <https://doi.org/10.1016/0029-554X(81)90363-3>. Historical single-gap Bakelite RPC.

**M. Petrovici et al.**, “High counting rate, differential, strip read-out, multi gap timing RPC,” *PoS(RPC2012)* (2012) 067. DOI: <https://doi.org/10.22323/1.159.0067>. IFIN-HH multigap prototypes and high-rate performance.

**C. Soneira-Landín et al.**, “miniTRASGO: design and initial results of a compact Resistive Plate Chamber telescope for worldwide cosmic ray monitoring,” *Advances in Space Research* **76**(9) (2025) 5688–5699. DOI: <https://doi.org/10.1016/j.asr.2025.07.096>.

**N. Tomida et al.**, “Prototype TOF-tracker MRPC for timing and position measurement in the J-PARC MARQ experiment,” *Nuclear Instruments and Methods in Physics Research A* **1077** (2025) 170517. DOI: <https://doi.org/10.1016/j.nima.2025.170517>.

**IFIN-HH**, *HPD Courier*, no. 7 (August 2024), report on direct-flow multigap RPC aging studies and polyimide disk spacers. [Report PDF](https://www.nipne.ro/documents/news/hpd_courier_no7_August_2024.pdf). This report supplies a spacer-material/thickness example, but does not by itself establish the active footprint or disk coordinates of a specific detector.

### Surface-resistive electrodes and distributed current evacuation

These papers describe related RPC and resistive-MPGD electrode architectures. They are useful context for proposals that add patterned conductive paths to resistive electrodes, but their detector structures and discharge physics differ; measured rate capability must not be transferred directly to the present RPC model.

**G. Bencivenni et al.**, “Performance of μ-RWELL detector vs resistivity of the resistive stage,” *Nuclear Instruments and Methods in Physics Research A* **886** (2018) 36–39. DOI: <https://doi.org/10.1016/j.nima.2017.12.037>.

**G. Bencivenni et al.**, “The μ-RWELL layouts for high particle rate,” *Journal of Instrumentation* **14** (2019) P05014. DOI: <https://doi.org/10.1088/1748-0221/14/05/P05014>.

**G. Bencivenni et al.**, “The surface Resistive Plate Counter: A new RPC based on resistive MPGD technology,” *Nuclear Instruments and Methods in Physics Research A* **1038** (2022) 166948. DOI: <https://doi.org/10.1016/j.nima.2022.166948>.

**G. Bencivenni et al.**, “The surface Resistive Plate Counter (sRPC): an RPC based on MPGD technology,” *Journal of Instrumentation* **18** (2023) C06026. DOI: <https://doi.org/10.1088/1748-0221/18/06/C06026>.

**G. Bencivenni et al.**, “The state of art of μ-RWELL technology,” *Journal of Instrumentation* **18** (2023) C08014. DOI: <https://doi.org/10.1088/1748-0221/18/08/C08014>.

**G. Bencivenni et al.**, “The micro-RWELL detector for the phase-2 upgrade of the LHCb muon system,” *Nuclear Instruments and Methods in Physics Research A* **1049** (2023) 168075. DOI: <https://doi.org/10.1016/j.nima.2023.168075>.

**A. Oya et al.**, “Development of high-rate capable and ultra-low mass Resistive Plate Chamber with Diamond-Like Carbon,” arXiv:2109.13525 (2021). <https://arxiv.org/abs/2109.13525>.

**K. Yamamoto et al.**, “Development of ultra-low mass and high-rate capable RPC based on Diamond-Like Carbon electrodes for MEG II experiment,” *Nuclear Instruments and Methods in Physics Research A* **1054** (2023) 168450. DOI: <https://doi.org/10.1016/j.nima.2023.168450>; arXiv: <https://arxiv.org/abs/2211.12172>.

**K. Ieki et al.**, “Prototype study of 0.1% X0 and MHz/cm² tolerant Resistive Plate Chamber with Diamond-Like Carbon electrodes,” *Nuclear Instruments and Methods in Physics Research A* **1064** (2024) 169375. DOI: <https://doi.org/10.1016/j.nima.2024.169375>.

**M. Takahashi et al.**, “Radiation hardness studies of RPC based on diamond-like carbon electrodes for MEG II experiment,” *Nuclear Instruments and Methods in Physics Research A* **1066** (2024) 169509. DOI: <https://doi.org/10.1016/j.nima.2024.169509>; arXiv: <https://arxiv.org/abs/2402.19136>.

**M. Takahashi et al.**, “Development of a high-rate capable DLC-RPC based on a current evacuation pattern,” *Journal of Instrumentation* **20** (2025) C06007. DOI: <https://doi.org/10.1088/1748-0221/20/06/C06007>; arXiv: <https://arxiv.org/abs/2501.05128>.

**S. Ban et al.**, “A resistive plate chamber using diamond-like carbon electrodes with current evacuation patterns,” *Frontiers in Detector Science and Technology* **4** (2026). DOI: <https://doi.org/10.3389/fdest.2026.1832657>.

**G. Song et al.**, “Resistive diamond-like carbon coatings for micro-pattern gaseous detectors: a review from USTC,” *Frontiers in Detector Science and Technology* **4** (2026). DOI: <https://doi.org/10.3389/fdest.2026.1769015>.

### Detector-specific charge and high-rate data

**M. Abbrescia et al.**, “High-rate tests on resistive plate chambers operated with eco-friendly gas mixtures,” *The European Physical Journal C* **84** (2024) 300. DOI: <https://doi.org/10.1140/epjc/s10052-024-12545-8>.

**M. Mondal et al.**, “Performance of a prototype bakelite RPC at GIF++ using self-triggered electronics for the CBM experiment at FAIR,” *Nuclear Instruments and Methods in Physics Research A* **1025** (2022) 166042. DOI: <https://doi.org/10.1016/j.nima.2021.166042>. The comparison considered during this project remains unresolved because event-charge interpretation, material inputs, and rate mapping are not sufficiently constrained.

**Z. Liu, M. C. S. Williams, A. Zichichi and R. Zuyeuski**, “A Multigap Resistive Plate Chamber built with thin low-resistive glass: High rate capability with excellent time resolution,” *Nuclear Instruments and Methods in Physics Research A* **928** (2019) 7–12. DOI: <https://doi.org/10.1016/j.nima.2019.03.016>. Relevant experimental comparison for rate response with thin, low-resistivity glass.

**W. Zhu et al.**, “Study on the rate capability of MRPCs assembled with thin glass,” *2013 IEEE Nuclear Science Symposium and Medical Imaging Conference*. DOI: <https://doi.org/10.1109/NSSMIC.2013.6829460>.

**W. Zhu et al.**, “A thin float glass MRPC for the outer region of CBM-TOF wall,” *Nuclear Instruments and Methods in Physics Research A* **735** (2014) 277–282. DOI: <https://doi.org/10.1016/j.nima.2013.09.044>.

## 7.3 Technical and workshop sources

**D. González-Díaz and A. Sharma**, “Current Challenges and Perspectives in Resistive Gaseous Detectors: a manifesto from RPC 2012,” arXiv: <https://arxiv.org/abs/1206.2735>. Motivation for realistic EQS calculations around spacers, edges, and multigap stacks.

Additional RPC2016, RPC2022, and RPC2024 workshop contributions were consulted. Their exact proceedings citations should be verified before use; prefer the peer-reviewed papers listed above when they support the same statement.

## 7.4 Unresolved bibliographic leads

The RD5/CMS-proposed double-gap construction and spacer-registration evidence is now identified in Moers et al. (1994), Abbrescia et al. (1998), and Abbrescia et al. (1999), listed above. These records document both a 5 cm offset arrangement and a later overlapping-spacer arrangement, plus measured local detector-response effects. They do not establish which layout is better for transient electrode charge relaxation. The exact primary source for historical L3 spacer registration remains unresolved; do not infer it from these RD5/CMS papers. Additional Riegler/Lippmann avalanche space-charge publications and some workshop proceedings also remain open leads. No citation metadata should be guessed.

## 7.5 Data classes and provenance

Keep source and result classes distinct:

1. **Experimental measurements:** original measured or digitized values used for comparison, with paper/figure, units, digitization, and transformations documented.
2. **Published simulation results:** results digitized from or otherwise transcribed from published numerical work, distinct from measurements.
3. **Reusable model inputs:** finalized charge closures such as \(q(E,P,g)\). Preparation and digitization are upstream scientific work; the simulation consumes a documented final table uniformly.
4. **Project simulation results:** outputs of model calculations; these are neither experimental measurements nor reusable model inputs.

A paper containing data does not determine its class. For example, digitized Lippmann–Riegler Fig. 3b points are published simulation results, while a processed \(q(E,P,g)\) table is a derived model input. The ALICE ten-gap-to-one-gap division and Abbrescia single-point constant anchor are assumptions/transformations, not direct measurements of one gap's unconditional charge.

For every input or comparison, preserve the original digitized values separately from transformed production values; record the source figure/table, digitization and processing method, pressure/geometry mapping, units, uncertainties, and whether the quantity is conditional or unconditional. Do not calibrate and validate on the same point without labeling the calibration.

Exact file locations and data-loader instructions are operational documentation and are intentionally outside this scientific reference.

## 7.6 Bibliography maintenance

When a source is used to support a scientific claim, include it in the article's final bibliography and update this project ledger. Confirm author list, title, journal, volume, pages/article number, year, DOI, errata, and the exact claim supported. The verification report records registry-level metadata checks and selected full-text checks; it does not replace claim-by-claim review of every cited paper.
