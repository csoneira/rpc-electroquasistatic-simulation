# Real detector simulation targets: spacer registration and rate loading

**Research note date:** 2026-10-16  
**Literature status:** sources checked through 2026-10-16  
**Scope:** RPC/MRPC detector systems for which the repository's macroscopic x-z EQS model can address a real spacer-layout and rate-loading design question.

## Purpose

This note records a literature-driven shortlist of real RPC/MRPC systems that are useful targets for the spacer-field simulator. The central design question is not whether staggering is intrinsically good or bad. It is whether, for a given number of gaps, spacer geometry, glass resistivity, deposited-charge law and local flux, the benefit of avoiding a repeated multi-gap dead column outweighs any additional field nonuniformity and nonlinear resistive loading introduced by distributing spacer perturbations across different transverse positions.

The production simulator is particularly suited to this question because irradiation is represented as a field-dependent internal deposited-current source and the detector stack is solved as one coupled electroquasistatic system. The relevant comparison is therefore between geometries at fixed detector materials, operating field and local flux, not merely between electrostatic spacer shapes.

Evidence tags used below:

- **[P] Published fact:** stated directly in a paper, TDR, proceedings contribution, collaboration document or detector note.
- **[R] Reconstruction:** derived directly from published quantities, for example `V_gap = E_gap d_gap`.
- **[A] Assumption:** required to make a runnable model but not established by the retrieved source.
- **[H] Hypothesis:** a scientific/design question for the simulator to test.

A crucial negative result of the survey is that no modern high-rate MRPC was found for which all of the following are simultaneously documented: intentional gap-to-gap spacer staggering, sufficiently complete spacer geometry, electrode resistivity and detector-local flux. Consequently, this repository should not claim that a current experiment is demonstrably using a harmful staggered layout. The stronger research program is to map the aligned/staggered crossover for real high-rate geometries and determine where current detector designs lie in that phase space.

## Ranked shortlist

| Rank | Detector / system | Application and relevant regime | Spacer information | Cross-gap registration | Classification |
|---|---|---|---|---|---|
| 1 | **CBM-TOF MRPC2** | TOF; approximately 1–5 kHz/cm²; low-resistivity glass around 1e10 ohm cm | Historical 0.25 mm fishing line; later discrete Mylar pads, production documents give approximately 4 mm diameter x 0.25 mm | Not documented in the sources recovered | **Very strong candidate** |
| 2 | **CBM-TOF inner-wall MRPC1a/b/c / MSMGRPC** | Highest-rate CBM TOF region; approximately 5–30 kHz/cm²; glass around 1–1.5e10 ohm cm | Fishing-line history plus ongoing discrete-spacer redesign; spacer-localized aging/noise is experimentally motivated | Not adequately documented | **Very strong candidate** |
| 3 | **CBM MRPC3 / TBS version** | TOF; up to order 1 kHz/cm²; ultra-thin float glass | TBS cylindrical spacers, approximately 2 mm diameter, 0.24 mm thick, regular approximately 19 mm grid; 285 spacers/gap reported | Not documented | **Very strong / strong candidate** |
| 4 | **BM@N TOF700 warm MRPC / related NICA SPD design** | TOF; measured about 1 kHz/cm², design margin into few-kHz/cm²; conventional high-resistivity glass | Fishing-line construction; gap/glass dimensions substantially documented | Not documented | **Interesting candidate** |
| 5 | **SoLID high-rate MRPC** | High-rate timing; demonstrated operation around 15 kHz/cm²; many-gap low-resistivity-glass design | Spacer registration insufficiently documented in retrieved papers | Unknown | **Interesting candidate; critical input missing** |
| 6 | **J-PARC E88 / SAΦRE warm MRPC** | TOF; predicted detector-local maximum about 1 kHz/cm²; heated glass | Recent Mylar / adhesive-spacer R&D documented | Unknown | **Interesting candidate** |
| 7 | **BM@N TOF400** | TOF; local flux expected up to about 1 kHz/cm² | 200 micrometre gas gaps formed with fishing line; thin float-glass multi-stack detector | Unknown | **Interesting candidate** |
| 8 | **U-70 / SPIN warm MRPC1** | TOF; measured local background about 2–3 kHz/cm² per spill | 0.25 mm fishing-line gaps; heated chamber | Unknown | **Interesting candidate** |

Two older systems are useful as validation controls rather than primary high-rate design targets: the ALICE TOF staggered/non-staggered fishing-line prototypes and the legacy CMS double-gap RPC offset/button-spacer construction.

---

## 1. CBM-TOF MRPC2

### Reconstructed model inputs

- **[P]** double-stack `2 x 4` gas gaps;
- **[P]** gas-gap thickness approximately 0.25 mm;
- **[P]** low-resistivity silicate glass, approximately 0.70 mm thick;
- **[P]** bulk resistivity of order `1e10 ohm cm` for the high-rate glass family;
- **[P]** nominal gas field approximately 110 kV/cm;
- **[R]** corresponding voltage per gap approximately 2.75 kV;
- **[P]** detector-local design region approximately 1–5 kHz/cm²;
- **[P]** earlier versions used approximately 0.25 mm fishing line;
- **[P]** discrete-pad development and production documents describe round Mylar pads around 3–4 mm diameter, with a production-readiness document specifying approximately 4 mm diameter and 0.25 mm thickness;
- **[P]** development material reports pad separations of order 5 cm;
- **[A]** exact gap-to-gap pad registration is not established by the retrieved public documentation;
- **[A]** exact temperature associated with the quoted production-batch resistivity is not sufficiently documented for a precision temperature model.

The 3 mm versus 4 mm pad values appearing in different CBM material should be preserved as detector/design evolution rather than silently reconciled. Repository configs should identify the source/version used.

### Why simulate it

**[H] Persistent dead-column mechanism:** if the same pad position is repeated through several gaps, one track coordinate can encounter multiple inactive or strongly distorted gaps. Staggering can raise the minimum number of healthy gaps at that coordinate without changing total spacer area.

**[H] Distributed-loading mechanism:** at finite flux, staggered supports perturb different gas columns in different gaps. Because deposited current depends on local field, the redistributed geometry can alter the nonlinear charging pattern and can broaden the low/high-field area even while eliminating a repeated dead column.

This is the cleanest system in which to determine a crossover between geometric redundancy and rate-loading penalty.

### Recommended scan

```text
rate [kHz/cm2] = 0, 0.1, 0.5, 1, 2, 5, 7, 10
layouts = aligned, half-pitch stagger, alternating 0/p/2,
          four-phase 0/p/4/p/2/3p/4
spacer variants = production pad surrogate, historical fishing line
```

The 1–5 kHz/cm² interval is the principal detector-relevant region. Higher rates are stress/extrapolation points.

---

## 2. CBM inner-wall MRPC1a/b/c / MSMGRPC

This is the strongest high-rate target.

### Versioned geometry requirement

The literature describes detector evolution, so one synthetic averaged geometry should not be created.

**Early inner-zone MSMGRPC configuration:**

- **[P]** `2 x 5` gaps;
- **[P]** approximately 140 micrometre gas gaps in early prototypes;
- **[P]** low-resistivity glass around `1.5e10 ohm cm`;
- **[P/R]** glass thickness in the approximately 0.7 mm family;
- **[P]** relevant local rate region approximately 5–30 kHz/cm²;
- **[P]** fishing-line spacer heritage.

**Later MRPC1 family:**

- **[P]** `2 x 5` architecture retained in CBM summaries;
- **[P]** later descriptions use gas gaps around 200 micrometres;
- **[P]** continuing discrete-spacer development.

Suggested repository configuration names:

```text
cbm_mrpc1_early_140um
cbm_mrpc1_production_200um
cbm_mrpc1_discrete_spacer_current
```

### Experimental motivation

CBM aging studies report deposits/noise preferentially associated with fishing-line spacer regions. Improvements to gas flow reduce general aging but do not remove the importance of the spacer-localized region, motivating discrete-spacer development. This is stronger motivation than a purely hypothetical geometry optimization.

The present simulator does **not** model gas stagnation, polymer chemistry, microscopic streamer inception or explicit surface-aging kinetics. It can, however, test whether the local EQS/rate-loading environment supplies the required electrical localization.

### Recommended scan

```text
rate [kHz/cm2] = 1, 5, 10, 20, 30, 40, 50
spacer = fishing line, discrete pad surrogate
layout = aligned, staggered
```

A particularly useful publication result would be a map of

```text
(rho, flux) -> staggered minus aligned
```

for mean field, low-field area, active-gap count and field extrema. The experiment-relevant question is whether the crossover enters the 5–30 kHz/cm² design region.

---

## 3. CBM MRPC3 / thermal-bonding-spacer design

### Inputs

- **[P]** `2 x 5` gaps;
- **[P]** historical gas gap approximately 0.23 mm;
- **[P/R]** TBS thickness / resulting spacing approximately 0.24 mm;
- **[P]** ultra-thin float glass, historically around 0.28 mm;
- **[P]** operating field approximately 108 kV/cm;
- **[P]** cylindrical thermal-bonding spacer approximately 2 mm diameter and 0.24 mm thick;
- **[P]** regular spacing approximately 19 mm;
- **[P]** approximately 285 spacers per gas gap reported in production material;
- **[P]** MRPC3 is assigned to a substantially lower-flux region than the CBM inner wall, of order <=1 kHz/cm²;
- **[A]** production-batch `rho(T)` was not recovered with enough authority for a single fixed value;
- **[A]** cross-gap registration was not recovered.

### Why simulate it

The dense regular grid gives a large geometric penalty if support locations repeat through all gaps. The use of conventional/float glass makes the `rho * flux` product non-negligible even at lower flux than the low-resistivity CBM counters.

A controlled resistivity scan is preferable to assigning an unsupported exact value:

```text
rho [ohm cm] = 3e11, 1e12, 3e12, 1e13
rate [kHz/cm2] = 0, 0.1, 0.3, 0.5, 1, 2, 5
```

**[H]** This system may display a particularly clear transition from a low-rate geometry-dominated regime, where staggering improves multi-gap coverage, to a resistive-loading-dominated regime, where distributed spacer perturbations penalize mean field and field extrema.

---

## 4. BM@N TOF700 warm MRPC / NICA SPD

Published BM@N material reports conventional glass with bulk resistivity of order `2e12 ohm cm`. The warm implementation reduces glass and gas thickness relative to the colder design and uses a twelve-gap arrangement, six gaps per stack, to extend rate capability. Representative warm dimensions are approximately 0.55 mm glass and 0.22 mm gas gaps.

A key evidence point is that the approximately 1 kHz/cm² value is a **detector-local irradiation/flux scale**, not a global accelerator interaction rate. Warm/cold prototype tests retained high efficiency and approximately 60 ps timing at this scale, and the design discussion extends toward a few kHz/cm².

**[H]** Because the glass resistivity is roughly two orders of magnitude above CBM's dedicated low-R glass, local spacer perturbations can interact with appreciable bulk voltage loss at much lower particle flux. This is a good test of whether spacer registration matters near the rate-capability margin of conventional glass.

The current blocker is incomplete public documentation of line pitch and gap-to-gap routing/registration.

---

## 5. SoLID high-rate many-gap MRPC

The SoLID timing program includes many-gap low-resistivity-glass MRPC prototypes. Published examples include 32-gap architectures with approximately 128 micrometre gaps and demonstrated high efficiency under irradiation around 15 kHz/cm². Related variants use four stacks of eight gaps and gaps around 104 micrometres.

This is potentially an extreme spacer-registration case because a repeated support coordinate can compromise a large number of gaps, while a fully distributed pattern can create a large number of distinct perturbed columns.

**[H]** Increasing the gap count should amplify both the benefit of avoiding coincident dead columns and the possible penalty from distributing nonlinear field/rate-loading perturbations.

The public material recovered for this survey does not adequately specify the support geometry, pitch or cross-gap registration. If construction drawings or a thesis are obtained, SoLID should be promoted immediately to the top tier.

---

## 6. J-PARC E88 / SAΦRE warm MRPC

Recent J-PARC material is useful because it distinguishes accelerator event rate from detector-local rate. E88 is designed for approximately MHz-scale interactions, but the expected maximum local MRPC hit flux is only about 1 kHz/cm². The detector uses two five-gap stacks, and warm operation around 25–40 C is under study to lower glass resistivity and preserve timing/rate capability.

Recent Japanese R&D also describes Mylar and double-sided-adhesive spacer approaches.

**[H]** A temperature-dependent study can ask whether reducing bulk resistive loading exposes spacer-localized nonuniformity as the dominant residual limitation:

```text
(flux, rho(T), registration)
```

The current missing inputs are authoritative final glass thickness, `rho(T)` and production spacer pitch/registration.

---

## 7. BM@N TOF400

Published geometry describes a triple-stack detector with five gaps per stack, hence 15 gas gaps total. Gas gaps are approximately 200 micrometres and formed with fishing line; representative external/internal glass thicknesses are around 400/280 micrometres. Simulations for BM@N quote a detector-local maximum flux of order 1 kHz/cm² even at maximum heavy-ion beam intensity.

**[H]** Fifteen repeated line positions could generate a strong persistent low-field column. The important missing quantities are production-glass resistivity and actual line pitch/registration.

---

## 8. U-70 / SPIN warm MRPC1

Published SPIN material describes twelve gas gaps, approximately 0.25 mm thick, formed using fishing line, with glass around 0.55 mm and approximately 1.75 kV applied per gap. The measured local background is about 2–3 kHz/cm² per spill for MRPC1, and the chamber is temperature controlled near 27 C to improve rate capability.

This is another useful warm-conventional-glass case, but a credible quantitative simulation requires a measured or defensibly sourced `rho(T)`.

---

## Validation controls for staggering

### ALICE TOF prototype work

ALICE prototype studies explicitly compared conventional line routing, non-staggered zig-zag routing and staggered zig-zag routing. The non-staggered construction showed a localized efficiency penalty where spacer positions coincided, while shifting the routing between stacks reduced that coincidence.

This is an appropriate low-rate validation target for the qualitative limit

```text
flux -> 0: staggering primarily removes coincident inactive columns.
```

The objective should not be to claim an exact efficiency prediction from the macroscopic field solver. The useful validation is whether the simulated active-gap/low-field pattern changes in the experimentally observed direction.

### CMS legacy double-gap RPC

Legacy CMS construction material documents button spacers on an approximately 10 cm grid and an offset between the two gaps. The design is useful as a second geometry-control example in which repeated support dead zones were deliberately avoided.

---

## Required observables for real-detector studies

Mean field alone is insufficient. Every aligned/staggered study should record at least:

```text
<E/E0>
area(E/E0 < 0.95)
area(E/E0 < 0.90)
area(E/E0 > 1.05)
Emax/E0
```

and should generate:

1. common-scale x-z reduced-field maps;
2. `E_i(x)` for every gas gap;
3. local deposited/avalanche-current density versus x;
4. steady-state mean field loss versus rate;
5. transient settling curves at selected operating points;
6. the number of healthy/active gaps versus x;
7. an effective multi-gap inactive fraction.

A useful active-gap metric is

```text
N_good(x) = sum_i Theta(E_i(x)/E0 - E_threshold/E0).
```

This metric directly exposes the difference between an aligned support column and the same total spacer area distributed across different gaps.

For each quantity, the most informative design observable is often

```text
Delta Q = Q_staggered - Q_aligned
```

as a function of resistivity and flux.

## Principal physical questions

### Persistent dead-column penalty

Does an aligned layout create a transverse coordinate at which multiple gaps are simultaneously inactive or below field threshold? How many gaps are recovered by staggering?

### Distributed rate-loading penalty

Does staggering broaden the region in which the field-dependent current source differs from nominal, thereby increasing mean field loss or low-field area at finite `rho * flux`?

### Extreme-field penalty

Does a geometry that improves multi-gap coverage produce unacceptable local `Emax/E0` near fishing lines, pad edges or dielectric contacts? This is relevant to noise, dark current, streamer probability and aging even when mean field is acceptable.

### Geometry versus bulk loading

Can the difference between aligned and staggered layouts be scaled mainly by spacer geometry, or does the ranking change once bulk resistive voltage loss becomes comparable to the local spacer perturbation?

---

## Important 2D modelling caveat for buttons and pads

A fishing line oriented through the suppressed coordinate is naturally compatible with an x-z translationally invariant model. An isolated circular button or pad is intrinsically three-dimensional.

In the present 2D model, a section through a 4 mm circular button behaves as a 4 mm-wide ridge extruded through the implicit unit out-of-plane depth. The 2D calculation is therefore useful for:

- local sectional field structure;
- controlled aligned-versus-staggered trends;
- conservative/worst-case cuts through a pad;
- parameter-space screening.

It must **not** be interpreted directly as the true 3D areal inactive fraction or full lateral current-spreading solution around an isolated button. Before quantitative publication claims about pad area or whole-detector average loss, selected operating points should be cross-checked in 3D.

---

## Recommended publication program

### Stage 1: validation

Reproduce the qualitative ALICE observation that coincident support positions are worse in the low-rate limit. Confirm that fishing-line and disk/pad profiles produce the expected different spatial scales and field extrema.

### Stage 2: real-detector phase diagram

Use CBM MRPC2 and the CBM inner-wall MRPC1 family as the principal high-rate geometries. Scan

```text
(rho, flux, spacer type, spacer registration)
```

and identify where the ranking of aligned and staggered layouts changes.

### Stage 3: prediction / transfer

Apply the same analysis to MRPC3/TBS, BM@N warm glass, SoLID and J-PARC warm MRPCs. Keep directly sourced detector parameters distinct from assumptions and parameter scans.

The general design result should be expressed as a dependence such as

```text
optimal spacer registration = F(
    rho,
    glass thickness,
    gap thickness,
    flux * q_dep,
    number of gaps,
    spacer width/diameter,
    spacer pitch
)
```

rather than as a universal statement that aligned or staggered spacers are always preferable.

---

## Source set used for this note

The following sources were used in the 2026-10-16 survey. They should be re-checked and replaced by final archival citations/DOIs before publication where possible.

### CBM

- CBM-TOF production readiness / counter production documentation:  
  https://indico.gsi.de/event/19993/attachments/47556/69245/Counter_production_readiness__PRR_V2.pdf
- RD51 / CBM MRPC spacer-development material:  
  https://indico.cern.ch/event/1273825/contributions/5447171/attachments/2668145/4624149/RD51_KaiSun.pdf
- CBM RPC2022 status:  
  https://indico.cern.ch/event/1123140/contributions/5010232/attachments/2516082/4325787/deppner_RPC2022.pdf
- MRPC3 / mCBM performance material:  
  https://agenda.infn.it/event/19942/contributions/108443/attachments/70539/88053/mTOF_performance_during_mCBM_beam_time_at_GSI_120220.pdf
- RPC2024 programme/material, including TBS/spacer R&D:  
  https://indico.global/event/6191/timetable/?view=standard_numbered

### BM@N / NICA

- BM@N spectrometer NIM documentation (2024):  
  https://bmn.jinr.int/wp-content/uploads/2024/09/The-BM-N-spectrometer_2024_Nuclear-Instruments-and-Methods-in-Physics-Resear.pdf
- SPD TDR:  
  https://indico.jinr.ru/event/4380/attachments/18540/31751/SPD_TDR_2024_084.pdf

### SoLID

- Representative high-resolution/high-rate MRPC development paper:  
  https://www.mdpi.com/2076-3417/11/1/111

### J-PARC

- E88 / SAΦRE RPC2026 contribution:  
  https://indico.global/event/15349/contributions/162168/
- Japanese Physical Society 2026 MRPC construction/R&D programme:  
  https://jps2026a.gakkai-web.net/data/html/programjk.html

### U-70 / SPIN

- SPIN TOF MRPC description:  
  https://link.springer.com/article/10.1134/S0020441222050141

### Validation controls

- ALICE large-sample MRPC prototype study with staggered/non-staggered line routing:  
  https://www.fisica.unisa.it/antonio.dibartolomeo/Pubblicazioni/Alice/LargeSamplePrototypesMRPC.pdf
- CMS RPC construction note with spacer/offset information:  
  https://cds.cern.ch/record/687515/files/note97_062.pdf

## Evidence discipline

This note intentionally distinguishes detector-local particle flux from accelerator interaction or global beam rate. Where a source only reports a global beam/event rate, that number must not be used as `rate_Hz_cm2` without an independent detector-local occupancy/flux conversion.

Likewise, missing cross-gap spacer registration is not to be silently inferred from drawings of a single gap. For future literature-derived configs, registration should be explicitly tagged as `[P]`, `[R]` or `[A]`, and every assumed layout should remain a separate configuration rather than being presented as the experiment's built geometry.
