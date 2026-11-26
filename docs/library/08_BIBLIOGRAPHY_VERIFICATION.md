# Bibliography verification report

**Audit date:** 2026-11-25
**Audited ledger:** [`07_BIBLIOGRAPHY_AND_PROVENANCE.md`](07_BIBLIOGRAPHY_AND_PROVENANCE.md)
**Purpose:** make the bibliography's identifiers and registered citation metadata independently checkable, identify corrections, and record what the sources do and do not substantiate.

## Results

- All **53 unique DOI links** in the bibliography ledger resolved to a Crossref record. This total includes the erratum DOI for the Stocco et al. paper, the historical RD5/CMS-proposed double-gap references, and four detector-geometry references added during this content audit.
- The **52 displayed article/proceedings titles** linked to DOI records were compared against Crossref after normalizing punctuation, Unicode, and MathML markup. Journal/container, year, volume, issue when available, and page or article locator were checked against Crossref metadata for all 53 DOI records. The PoS(RPC2012) paper’s displayed title follows the paper PDF and includes “timing,” which is omitted in the Crossref title. The LHCb micro-RWELL title was corrected from “muon detector” to the registered/publisher title “muon system.”
- All **10 unique arXiv identifiers** in the ledger returned an arXiv API record. Their registered titles were checked; the identifiers are listed below.
- Crossref's JINST pagination can encode an article number as a repeated page range (for example, `P09007-P09007`). This is the same article locator, not a citation error. Some recent publisher records expose article numbers without page ranges; the ledger uses the article number.
- First-author attribution was compared with Crossref for the DOI-backed article entries where Crossref supplies an author list. One exception is the 2013 IEEE NSS/MIC proceedings item, whose Crossref record has no author field. The ledger currently says “W. Zhu et al.”, consistent with several secondary citations, but the official IEEE author/byline record was not accessible in this audit; verify that byline from the proceedings PDF before using the citation in the article. For the 2014 thin-float-glass paper, Crossref's given/family parsing is reversed relative to the publisher display “Zhu Weiping”; the bibliography form “W. Zhu” follows the publisher's author rendering.
- The bibliography metadata check does **not** establish that every scientific statement attached to each citation is correct. Selected historical spacer claims were checked against the papers' full text and are summarized in the “Claim-level checks” section. Other paper descriptions remain subject to claim-by-claim full-text review before submission.

## Reproducible metadata checks

The audit used the public Crossref REST endpoint `https://api.crossref.org/works/{doi}` for each DOI and the arXiv Atom API `https://export.arxiv.org/api/query?id_list=...` for the arXiv identifiers. It also checked that DOI/arXiv identifiers were unique within the ledger and that the bibliography section contains no known unresolved placeholder citation. Crossref is a registration metadata source; where a publisher or institutional full text was accessible, that source was used to check the actual paper text and construction details.

### DOI registry records

| DOI | Registered title | Container | Volume, issue (year), locator |
|---|---|---|---|
| [10.1016/S0168-9002(03)00337-1](https://doi.org/10.1016/S0168-9002(03)00337-1) | Detector physics and simulation of resistive plate chambers | Nucl. Instrum. Methods Phys. Res. A | 500(1-3) (2003), 144-162 |
| [10.1109/TNS.2003.814536](https://doi.org/10.1109/TNS.2003.814536) | Simulation of space charge effects in resistive plate chambers | IEEE Trans. Nucl. Sci. | 50(4) (2003), 797-802 |
| [10.1016/S0168-9002(02)02082-X](https://doi.org/10.1016/S0168-9002(02)02082-X) | A model for RPC detectors operating at high rate | Nucl. Instrum. Methods Phys. Res. A | 498(1-3) (2003), 135-142 |
| [10.1016/j.nima.2004.06.119](https://doi.org/10.1016/j.nima.2004.06.119) | The dynamic behaviour of Resistive Plate Chambers | Nucl. Instrum. Methods Phys. Res. A | 533(1-2) (2004), 7-10 |
| [10.1016/j.nima.2003.08.174](https://doi.org/10.1016/j.nima.2003.08.174) | Space charge effects in Resistive Plate Chambers | Nucl. Instrum. Methods Phys. Res. A | 517(1-3) (2004), 54-76 |
| [10.1016/j.nima.2004.05.125](https://doi.org/10.1016/j.nima.2004.05.125) | Results from a large sample of MRPC-strip prototypes for the ALICE TOF detector | Nucl. Instrum. Methods Phys. Res. A | 532(3) (2004), 611-621 |
| [10.1016/j.nima.2004.04.249](https://doi.org/10.1016/j.nima.2004.04.249) | Operation of the Multigap Resistive Plate Chamber using a gas mixture free of flammable components | Nucl. Instrum. Methods Phys. Res. A | 532(3) (2004), 562-565 |
| [10.1016/j.nuclphysbps.2006.07.026](https://doi.org/10.1016/j.nuclphysbps.2006.07.026) | An analytical description of rate effects in timing RPCs | Nucl. Phys. B Proc. Suppl. | 158 (2006), 111-117 |
| [10.1016/j.nuclphysbps.2006.07.037](https://doi.org/10.1016/j.nuclphysbps.2006.07.037) | Rate effects in resistive plate chambers | Nucl. Phys. B Proc. Suppl. | 158 (2006), 127-130 |
| [10.1140/epjcd/s2004-04-031-9](https://doi.org/10.1140/epjcd/s2004-04-031-9) | Space charge limited avalanche growth in multigap resistive plate chambers | Eur. Phys. J. C | 34(S1) (2004), s325-s331 |
| [10.1088/1748-0221/13/09/P09007](https://doi.org/10.1088/1748-0221/13/09/P09007) | A standalone simulation framework of the MRPC detector read out in waveforms | JINST | 13(09) (2018), P09007-P09007 |
| [10.1088/1748-0221/16/11/P11010](https://doi.org/10.1088/1748-0221/16/11/P11010) | Simulation of MRPC performance under different counting rates | JINST | 16(11) (2021), P11010 |
| [10.1088/1361-6463/ade3e9](https://doi.org/10.1088/1361-6463/ade3e9) | A semi-analytical approach to modeling performance deterioration in irradiated resistive plate chambers | J. Phys. D: Appl. Phys. | 58(26) (2025), 265204 |
| [10.1140/epjc/s10052-025-15105-w](https://doi.org/10.1140/epjc/s10052-025-15105-w) | Markov modeling of performance deterioration in irradiated resistive plate chambers | Eur. Phys. J. C | 85(12) (2025), 1381 |
| [10.1140/epjc/s10052-025-15172-z](https://doi.org/10.1140/epjc/s10052-025-15172-z) | Publisher Erratum to: Markov modeling of performance deterioration in irradiated resistive plate chambers | Eur. Phys. J. C | 85(12) (2025), 1436 |
| [10.1016/S0168-9002(97)00800-0](https://doi.org/10.1016/S0168-9002(97)00800-0) | Electric field and currents in resistive plate chambers | Nucl. Instrum. Methods Phys. Res. A | 401(2-3) (1997), 217-228 |
| [10.1016/0168-9002(94)90502-9](https://doi.org/10.1016/0168-9002(94)90502-9) | Measurement of the efficiency and time resolution of double-gap resistive plate chambers | Nucl. Instrum. Methods Phys. Res. A | 345(3) (1994), 474-481 |
| [10.1016/S0168-9002(98)00571-3](https://doi.org/10.1016/S0168-9002(98)00571-3) | Beam test results on double-gap resistive plate chambers proposed for CMS experiment | Nucl. Instrum. Methods Phys. Res. A | 414(2-3) (1998), 135-148 |
| [10.1016/S0168-9002(99)00534-3](https://doi.org/10.1016/S0168-9002(99)00534-3) | Local and global performance of double-gap resistive plate chambers operated in avalanche mode | Nucl. Instrum. Methods Phys. Res. A | 434(2-3) (1999), 244-253 |
| [10.1016/S0168-9002(01)01799-5](https://doi.org/10.1016/S0168-9002(01)01799-5) | The quasi-static electromagnetic approximation for weakly conducting media | Nucl. Instrum. Methods Phys. Res. A | 478(1-2) (2002), 444-447 |
| [10.1088/1748-0221/11/11/P11002](https://doi.org/10.1088/1748-0221/11/11/P11002) | Electric fields, weighting fields, signals and charge diffusion in detectors including resistive materials | JINST | 11(11) (2016), P11002-P11002 |
| [10.1016/j.nima.2008.12.098](https://doi.org/10.1016/j.nima.2008.12.098) | Three-dimensional electrostatic field simulation of a resistive plate chamber | Nucl. Instrum. Methods Phys. Res. A | 602(3) (2009), 719-722 |
| [10.1088/1748-0221/17/04/P04015](https://doi.org/10.1088/1748-0221/17/04/P04015) | Numerical study of effects of electrode parameters and image charge on the electric field configuration of RPCs | JINST | 17(04) (2022), P04015 |
| [10.1088/1748-0221/17/09/P09041](https://doi.org/10.1088/1748-0221/17/09/P09041) | Studies on electrical properties of Resistive Plate Chamber (RPC) | JINST | 17(09) (2022), P09041 |
| [10.1088/1748-0221/10/11/P11009](https://doi.org/10.1088/1748-0221/10/11/P11009) | Numerical studies on electrostatic field configuration of Resistive Plate Chambers for the INO-ICAL experiment | JINST | 10(11) (2015), P11009-P11009 |
| [10.1088/1748-0221/11/09/C09014](https://doi.org/10.1088/1748-0221/11/09/C09014) | Numerical study on the effect of design parameters and spacers on RPC signal and timing properties | JINST | 11(09) (2016), C09014-C09014 |
| [10.1088/1748-0221/16/12/P12022](https://doi.org/10.1088/1748-0221/16/12/P12022) | Performance study of large-area glass resistive plate chambers with different spacer configurations | JINST | 16(12) (2021), P12022 |
| [10.1016/j.nima.2023.168454](https://doi.org/10.1016/j.nima.2023.168454) | Development of a sealed MRPC with mylar spacers for high luminosity TOF systems | Nucl. Instrum. Methods Phys. Res. A | 1054 (2023), 168454 |
| [10.1016/j.nima.2025.170668](https://doi.org/10.1016/j.nima.2025.170668) | A novel anti-aging TBS MRPC for CBM-TOF | Nucl. Instrum. Methods Phys. Res. A | 1080 (2025), 170668 |
| [10.1016/j.nima.2025.170673](https://doi.org/10.1016/j.nima.2025.170673) | Investigating MRPC aging and developing anti-aging MRPC with thermal bonding spacers | Nucl. Instrum. Methods Phys. Res. A | 1080 (2025), 170673 |
| [10.1016/j.nima.2025.170902](https://doi.org/10.1016/j.nima.2025.170902) | Noise and performance study of sealed MRPC detectors with different spacers | Nucl. Instrum. Methods Phys. Res. A | 1081 (2026), 170902 |
| [10.3389/fdest.2026.1826588](https://doi.org/10.3389/fdest.2026.1826588) | High rate MRPC technology for TOF systems and beyond | Frontiers in Detector Science and Technology | 4 (2026), 1826588 |
| [10.1016/j.nima.2017.12.037](https://doi.org/10.1016/j.nima.2017.12.037) | Performance of μ-RWELL detector vs resistivity of the resistive stage | Nucl. Instrum. Methods Phys. Res. A | 886 (2018), 36-39 |
| [10.1088/1748-0221/14/05/P05014](https://doi.org/10.1088/1748-0221/14/05/P05014) | The μ-RWELL layouts for high particle rate | JINST | 14(05) (2019), P05014-P05014 |
| [10.1016/j.nima.2022.166948](https://doi.org/10.1016/j.nima.2022.166948) | The surface Resistive Plate Counter: A new RPC based on resistive MPGD technology | Nucl. Instrum. Methods Phys. Res. A | 1038 (2022), 166948 |
| [10.1088/1748-0221/18/06/C06026](https://doi.org/10.1088/1748-0221/18/06/C06026) | The surface Resistive Plate Counter (sRPC): an RPC based on MPGD technology | JINST | 18(06) (2023), C06026 |
| [10.1088/1748-0221/18/08/C08014](https://doi.org/10.1088/1748-0221/18/08/C08014) | The state of art of μ-RWELL technology | JINST | 18(08) (2023), C08014 |
| [10.1016/j.nima.2023.168075](https://doi.org/10.1016/j.nima.2023.168075) | The micro-RWELL detector for the phase-2 upgrade of the LHCb muon system | Nucl. Instrum. Methods Phys. Res. A | 1049 (2023), 168075 |
| [10.1016/j.nima.2023.168450](https://doi.org/10.1016/j.nima.2023.168450) | Development of ultra-low mass and high-rate capable RPC based on Diamond-Like Carbon electrodes for MEG II experiment | Nucl. Instrum. Methods Phys. Res. A | 1054 (2023), 168450 |
| [10.1016/j.nima.2024.169375](https://doi.org/10.1016/j.nima.2024.169375) | Prototype study of 0.1%X₀ and MHz/cm2 tolerant Resistive Plate Chamber with Diamond-Like Carbon electrodes | Nucl. Instrum. Methods Phys. Res. A | 1064 (2024), 169375 |
| [10.1016/j.nima.2024.169509](https://doi.org/10.1016/j.nima.2024.169509) | Radiation hardness studies of RPC based on diamond-like carbon electrodes for MEG II experiment | Nucl. Instrum. Methods Phys. Res. A | 1066 (2024), 169509 |
| [10.1088/1748-0221/20/06/C06007](https://doi.org/10.1088/1748-0221/20/06/C06007) | Development of a high-rate capable DLC-RPC based on a current evacuation pattern | JINST | 20(06) (2025), C06007 |
| [10.3389/fdest.2026.1832657](https://doi.org/10.3389/fdest.2026.1832657) | A resistive plate chamber using diamond-like carbon electrodes with current evacuation patterns | Frontiers in Detector Science and Technology | 4 (2026), 1832657 |
| [10.3389/fdest.2026.1769015](https://doi.org/10.3389/fdest.2026.1769015) | Resistive diamond-like carbon coatings for micro-pattern gaseous detectors: a review from USTC | Frontiers in Detector Science and Technology | 4 (2026), 1769015 |
| [10.1140/epjc/s10052-024-12545-8](https://doi.org/10.1140/epjc/s10052-024-12545-8) | High-rate tests on resistive plate chambers operated with eco-friendly gas mixtures | Eur. Phys. J. C | 84(3) (2024), 300 |
| [10.1016/j.nima.2021.166042](https://doi.org/10.1016/j.nima.2021.166042) | Performance of a prototype bakelite RPC at GIF++ using self-triggered electronics for the CBM experiment at FAIR | Nucl. Instrum. Methods Phys. Res. A | 1025 (2022), 166042 |
| [10.1016/j.nima.2019.03.016](https://doi.org/10.1016/j.nima.2019.03.016) | A Multigap Resistive Plate Chamber built with thin low-resistive glass:High rate capability with excellent time resolution | Nucl. Instrum. Methods Phys. Res. A | 928 (2019), 7-12 |
| [10.1109/NSSMIC.2013.6829460](https://doi.org/10.1109/NSSMIC.2013.6829460) | Study on the rate capability of MRPCs assembled with thin glass | 2013 IEEE Nuclear Science Symposium and Medical Imaging Conference (2013 NSS/MIC) |  (2013), 1-5 |
| [10.1016/j.nima.2013.09.044](https://doi.org/10.1016/j.nima.2013.09.044) | A thin float glass MRPC for the outer region of CBM-TOF wall | Nucl. Instrum. Methods Phys. Res. A | 735 (2014), 277-282 |
| [10.1016/0029-554X(81)90363-3](https://doi.org/10.1016/0029-554X(81)90363-3) | Development of resistive plate counters | Nucl. Instrum. Methods Phys. Res. | 187(2-3) (1981), 377-380 |
| [10.22323/1.159.0067](https://doi.org/10.22323/1.159.0067) | High counting rate differential strip read-out multi gap RPC | Proceedings of XI Workshop on Resistive Plate Chambers and Related Detectors — PoS(RPC2012) | (2012), 067 |
| [10.1016/j.asr.2025.07.096](https://doi.org/10.1016/j.asr.2025.07.096) | miniTRASGO: design and initial results of a compact Resistive Plate Chamber telescope for worldwide cosmic ray monitoring | Adv. Space Res. | 76(9) (2025), 5688-5699 |
| [10.1016/j.nima.2025.170517](https://doi.org/10.1016/j.nima.2025.170517) | Prototype TOF-tracker MRPC for timing and position measurement in the J-PARC MARQ experiment | Nucl. Instrum. Methods Phys. Res. A | 1077 (2025), 170517 |

### arXiv records

| arXiv identifier | Registered title | Record |
|---|---|---|
| [2402.19136v3](https://arxiv.org/abs/2402.19136v3) | Radiation Hardness Studies of RPC Based on Diamond-Like Carbon Electrodes for MEG II Experiment | Present and title-confirmed |
| [1605.02154v3](https://arxiv.org/abs/1605.02154v3) | Numerical study on the effect of design parameters and spacers on RPC signal and timing properties | Present and title-confirmed |
| [1206.2735v2](https://arxiv.org/abs/1206.2735v2) | Current Challenges and Perspectives in Resistive Gaseous Detectors: a manifesto from RPC 2012 | Present and title-confirmed |
| [2204.12986v2](https://arxiv.org/abs/2204.12986v2) | Studies on Electrical Properties of Resistive Plate Chamber (RPC) | Present and title-confirmed |
| [2211.12172v2](https://arxiv.org/abs/2211.12172v2) | Development of ultra-low mass and high-rate capable RPC based on Diamond-Like Carbon electrodes for MEG II experiment | Present and title-confirmed |
| [1805.02387v3](https://arxiv.org/abs/1805.02387v3) | A standalone simulation framework of the MRPC detector read out in waveforms | Present and title-confirmed |
| [2109.13525v1](https://arxiv.org/abs/2109.13525v1) | Development of high-rate capable and ultra-low mass Resistive Plate Chamber with Diamond-Like Carbon | Present and title-confirmed |
| [2108.12843v4](https://arxiv.org/abs/2108.12843v4) | Performance study of large-area glass resistive plate chambers with different spacer configurations | Present and title-confirmed |
| [1602.07949v1](https://arxiv.org/abs/1602.07949v1) | Electric fields, weighting fields, signals and charge diffusion in detectors including resistive materials | Present and title-confirmed |
| [2501.05128v5](https://arxiv.org/abs/2501.05128v5) | Development of a high-rate capable DLC-RPC based on a current evacuation pattern | Present and title-confirmed |

## Claim-level checks: early double-gap spacer literature

The following checks used available full texts, not just citation metadata.

- **Moers et al. (1994)**, DOI [10.1016/0168-9002(94)90502-9](https://doi.org/10.1016/0168-9002(94)90502-9), [CERN-hosted full text](https://cds.cern.ch/record/258074/files/P00020631.pdf): the paper says the two chambers are offset by 5 cm so their spacers do not overlap. It also describes removing graphite coating from a small region near spacers to reduce the local gas field/noise. This supports a historical construction/response statement, not a simulated EQS transient claim.
- **Abbrescia et al. (1998)**, DOI [10.1016/S0168-9002(98)00571-3](https://doi.org/10.1016/S0168-9002(98)00571-3), [UCLouvain-hosted full text](https://dial.uclouvain.be/pr/boreal/object/boreal%3A154595/datastream/PDF_01/view): the paper reports 8 mm cylindrical spacers on a 10 cm pitch and a 5 cm offset between the two gaps, orthogonal to readout strips. It discusses local inefficiency, timing, and signal-charge changes near spacers. The reported affected response area is larger than the physical spacer footprint. This is indirect detector-response evidence; it is not a direct field-map or electrode-relaxation measurement.
- **Abbrescia et al. (1999)**, DOI [10.1016/S0168-9002(99)00534-3](https://doi.org/10.1016/S0168-9002(99)00534-3): the available article text reports 12 mm spacers on a 10 cm grid that overlap when the chambers are superimposed and studies local/global efficiency and timing. It is a separate construction and should not be combined with the staggered 1994/1998 arrangement as though all were one CMS design. The metadata were checked against Crossref; the textual check used the accessible article copy, rather than a publisher-hosted full text.

**Scope limitation:** these sources establish that spacer placement has been studied through detector performance, and they document multiple double-gap arrangements. They do not prove the present project's hypothesis about staggered spacers perturbing electrode charge relaxation under high-rate irradiation. That hypothesis still requires the controlled numerical and/or experimental tests specified in [Evidence and limitations](05_EVIDENCE_AND_LIMITATIONS.md).

## Corrections made during this audit

1. Corrected the LHCb Phase-2 μ-RWELL article title to “...LHCb muon **system**,” matching DOI registration and publisher metadata.
2. Added Moers et al. (1994), Abbrescia et al. (1998), and Abbrescia et al. (1999) to the maintained bibliography, with scoped source descriptions.
3. Replaced the blanket “L3/CMS spacer sources unresolved” note: the RD5/CMS-proposed sources are now identified, while exact primary documentation for L3 spacer registration remains unresolved.
4. Added the relevant empirical limitations and the distinction between spacer-related detector response and direct EQS field-relaxation evidence to the evidence volume.

## Remaining exceptions and limits

- Exact primary-source documentation for the historic **L3 spacer-registration geometry** was not recovered in this audit. Do not cite the CMS/RD5 papers as evidence for an L3 layout.
- The official author byline for the IEEE thin-glass conference paper needs primary-source confirmation, as described above. The DOI record lacks author metadata, and the proceedings program identifies its session contributors rather than conclusively establishing the published author order.
- Some RPC workshop proceedings (RPC2016, RPC2022, RPC2024) remain incomplete bibliographic leads and are not promoted as complete references in this book.
- Full texts were not read cover-to-cover for every entry. Registry metadata is verified, but descriptions such as “close precedent,” “source of digitized data,” and claims about a paper's modelling assumptions should receive paper-specific review before they appear in the article.
- This report checks the bibliography in this book. Any manuscript must still curate its own references and verify each source against the exact claim it supports.
- A successful metadata audit cannot guarantee that a manuscript will pass peer review. It does remove common bibliographic defects and makes the remaining scientific-source limitations explicit.

## Repeatable acceptance checks

A future bibliography update passes this audit standard when all of the following hold:

1. Every DOI resolves and its Crossref title, container, year, volume, issue, and locator agree with the displayed citation (allowing article-number pagination conventions).
2. Every arXiv ID resolves and its registered title agrees.
3. DOI and arXiv identifiers are unique unless a deliberate version/correction relation is documented.
4. Errata are linked to the corrected work and not mistaken for a second independent study.
5. Every source annotation is supported by the cited paper, with full-text checks for claims central to novelty, validation, or historical geometry.
6. Local links in the library resolve, and no claim is promoted from a historical note without provenance and evidence-status review.
