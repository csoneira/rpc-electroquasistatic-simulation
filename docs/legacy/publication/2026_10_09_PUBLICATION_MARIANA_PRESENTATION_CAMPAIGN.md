# Mariana presentation simulation campaign

Branch: `presentation-mariana`

## Scientific question

**Can a deliberately staggered arrangement of discrete disk spacers reduce the geometrical dead area of an MRPC without introducing an unacceptable electrical penalty, especially at high irradiation rate?**

This document fixes the presentation logic, the numerical observables, and the interpretation boundaries before producing the final slides.

## Presentation sequence

### 1. Geometry and motivation

Show only the detector geometry for the same multigap RPC with:

- aligned disk spacers;
- staggered disk spacers.

The visual question is whether staggering can avoid a through-stack spacer shadow and thereby reduce the fully correlated geometrical dead region.

### 2. Instantaneous electrostatic state

Use the canonical full-stack nodal 2D x-z EQS model with no deposited avalanche source. Apply the external HV boundary and display the `t = 0+` capacitive/electrostatic state:

- full-stack `V(x,z)` map for staggered disk spacers;
- a zoom around one spacer with equipotentials.

The intended claim is limited to the electrical model: the potential solution remains regular and the spacer perturbation is local. This is **not** a proof of mechanical stability.

### 3. Slow EQS relaxation after the HV step

The production solver does not resolve the external power-supply ramp. Its initial state is the instantaneous capacitive response with the Dirichlet HV already applied. Starting from that `t = 0+` state, show several solved `V(x,z,t)` frames during the slower conductive/dielectric relaxation.

The message is that one continuous full-stack EQS model evolves toward its passive equilibrium without changing physical model around the spacers.

### 4. Irradiation source and DC interpretation

Introduce the planar stationary relation as a limiting case, then the distributed source used by the heterogeneous solver:

`j(x,t) = Phi * q_dep(E_eff(x,t))`.

Show the equal/opposite interface-current loading around one disk spacer. In the 2D x-z model this is an interface current density versus lateral coordinate, not a full three-dimensional electrode-surface map.

### 5. Microscopic closure q(E)

Contrast a toy Townsend-growth-plus-hard-cap construction with the reconstructed Lippmann-Riegler average-charge curves. Use the production `lippmann_riegler_qEg_lut` hierarchy based on the 0.1, 0.2 and 0.3 mm source curves.

The LUT is a charge closure. It does not change the EQS field solver.

### 6. Validation and external mechanism checks

Use three levels:

1. planar DC relation / stationary EQS consistency;
2. quantitative Lippmann-Riegler Fig. 3b validation;
3. Carboni qualitative mechanism cross-check.

For Carboni, show only the two qualitative signatures reproduced by the model:

- approximate high-irradiation linearization of the I-V characteristic;
- current saturation/plateau versus increasing effective irradiation at fixed HV.

Do **not** label the Carboni comparison as a quantitative flux validation because the published `1/Abs` irradiation coordinate is not calibrated here to the model source flux.

### 7. Applications after validation

Show three examples:

- local field around a circular fishing-line spacer, with the warning that the ideal tangent-contact point maximum is mesh/contact-model sensitive;
- the existing 25 um fishing-line microgap defect potential map / field enhancement;
- planar reduced field versus irradiation rate for several glass resistivities, spanning low-R glass through ordinary float-glass scale.

The resistivity scan is intended to make the rate-capability mechanism visually explicit before the final detector-specific comparison.

### 8. DFH/CBM disk-spacer design study

The repository's old `dfh_rpc` placeholder remains incomplete, so this campaign will not silently relabel the generic three-gap reference detector as the DFH chamber.

Instead, create a separately named **published-geometry representative electrical half-stack** using documented IFIN/CBM direct-flow disk-spacer dimensions:

- one five-gap half-stack of the symmetric `2 x 5` architecture;
- low-resistivity glass, approximately `1.5e10 ohm cm`;
- `0.7 mm` glass plates;
- `0.17 mm` gas gaps, set by the commercial disk spacer thickness;
- `2 mm` disk diameter in the x-z profile model;
- `5.7 kV` across five gaps, i.e. `1.14 kV/gap`, corresponding to the reported disk-spacer prototype operating voltage;
- cosmic reference `0.013 Hz/cm2`;
- `50 kHz/cm2` as the repository's conservative CBM design/stress-study point.

The currently published direct-flow disk-spacer gas mixture is `97.5% C2H2F4 + 2.5% SF6`. The Lippmann-Riegler LUT is **not calibrated to that exact mixture**. Therefore the final geometry conclusion will be checked with more than one source closure, including a constant-q electrical baseline and the provisional Lippmann-Riegler `q(E,gap)` LUT. The result will be presented as a design study unless a DFH-specific microscopic or measured q(E) closure is supplied later.

For the five-gap staggered comparison, use a clearly documented idealized one-dimensional offset pattern across the x-z section. The physical conclusion will be based on field-quality metrics, not on an assumed conclusion.

## Final comparison metrics

For cosmic and 50 kHz/cm2, and for aligned and staggered disk layouts, archive:

- full-stack field/potential maps;
- per-gap effective-field profiles;
- mean and median active-column field;
- 5th and 95th percentiles of active-column field;
- fraction of active columns below 95%, 90%, and 80% of nominal field;
- lateral union of spacer-blocked columns;
- number of electrically usable gaps versus x for selected field-quality thresholds;
- aligned-minus-staggered field-difference maps where useful;
- current-conservation diagnostics.

The presentation conclusion will follow these outputs. If the calculation does not support the anticipated recommendation against staggering at high rate, the slide must say so rather than forcing that conclusion.

## Interpretation boundary for 50 kHz/cm2

Recent IFIN/CBM reports describe demonstrated full-area operation up to approximately 30 kHz/cm2 for the relevant high-rate prototypes. The repository retains 50 kHz/cm2 as a conservative CBM Inner-ToF design/stress-study anchor. The final slide must therefore call 50 kHz/cm2 a design/stress point, not a measured nominal operating requirement of the present DFH chamber.
