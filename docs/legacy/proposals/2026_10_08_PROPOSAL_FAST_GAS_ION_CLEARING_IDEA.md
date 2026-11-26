# Fast gas-flow ion clearing: research idea by C. Soneira-Landín

## Attribution and status

**Research idea proposed by C. Soneira-Landín on 2026-10-07.**

Status: **conceptual research idea, not implemented and not experimentally validated.**

The idea arose from a discarded asymmetric ion-collection sensitivity study. In that experiment, reducing only the positive-ion charge deposited on the local cathode strongly reduced local resistive loading, but the implementation was physically inadmissible for `f_ion < 1` because the missing positive charge was not represented anywhere else in the modeled charge balance. That implementation was intentionally **not merged into `main`**; the production source remains the conservative equal-and-opposite interface source.

The present idea asks whether a real open-system transport mechanism could produce a similar *local* effect while preserving charge conservation globally: use sufficiently fast forced gas flow, together with a short path to an outlet, to advect a significant fraction of avalanche positive ions out of the active gas gap before they reach the local resistive cathode.

This document records the idea and its literature context. It is not a claim of novelty, priority beyond the explicit project attribution above, or patentability.

## Charge-conserving interpretation

The essential distinction from the discarded factor is that the ions do not disappear.

For one avalanche, let the electron charge be collected on the anode while the positive charge is partitioned between local cathode collection and an ionic outlet flux. For an open active-gap control volume,

\[
Q_e+Q_{i,\mathrm{cathode}}+Q_{i,\mathrm{outlet}}=0
\]

when no other charged species or reactions contribute to the control-volume balance.

Define

\[
f_{\mathrm{cathode}}=\frac{Q_{i,\mathrm{cathode}}}{Q_{i,\mathrm{produced}}},
\qquad
f_{\mathrm{out}}=\frac{Q_{i,\mathrm{outlet}}}{Q_{i,\mathrm{produced}}}.
\]

In the simplest bookkeeping model,

\[
f_{\mathrm{cathode}}+f_{\mathrm{out}}=1.
\]

The local resistive cathode could then experience an effective ion-collection fraction below unity without violating global charge conservation. Exported ions must eventually neutralize on a downstream wall, electrode, filter, plumbing element, or other electrical boundary; that neutralization supplies the compensating external-circuit charge transfer.

## Competing transport times

For an ion produced inside a gas gap, two processes compete:

1. electrical drift toward the local cathode;
2. neutral-gas advection toward an outlet.

A minimal kinematic model is

\[
\mathbf v_i=\mathbf u_{\mathrm{gas}}+\mu_i\mathbf E,
\]

with diffusion and ion chemistry added when needed.

Let

- `L_out` be the characteristic advective distance from the ion-production region to an outlet;
- `u_g` be the relevant component of gas velocity toward that outlet;
- `d_i` be the electric-drift distance to the cathode;
- `mu_i` be the positive-ion mobility;
- `E` be the local electric field.

Then

\[
t_{\mathrm{adv}}\sim\frac{L_{\mathrm{out}}}{u_g},
\qquad
 t_i\sim\frac{d_i}{\mu_i E}.
\]

A necessary order-of-magnitude condition for significant ion clearing is

\[
\boxed{t_{\mathrm{adv}}\lesssim t_i.}
\]

The fraction reaching an outlet would depend on the full three-dimensional velocity field, ion-production distribution, electric field, diffusion, ion-molecule reactions and absorbing boundaries. The scalar relation above is only a first feasibility criterion.

## Timescale caution

A generic ion-transit time must not be assumed for thin timing MRPC gaps. Positive-ion drift velocity depends on gas mixture, pressure and electric field, and thin MRPCs combine sub-millimetre gaps with large fields. The appropriate `t_i` for a proposed chamber must therefore come from measured or defensible ion-mobility data for the relevant operating condition.

A directly relevant RPC source is:

D. Stocco, M. Metting van Rijn, C.M. Franck, *Pulsed townsend electron and ion swarm parameter measurements of the trigger RPC standard mixture*, Nucl. Instrum. Meth. A 1064 (2024) 169441, DOI `10.1016/j.nima.2024.169441`.

That work measures positive-ion transport in the standard trigger-RPC gas and provides the type of mobility/velocity input required for a feasibility study.

## Why ordinary RPC flushing is far too slow

Conventional RPC/MRPC gas flow is designed for mixture stability, removal of impurities/by-products, and ageing control, not microsecond ion evacuation.

As one MRPC example, the BM@N TOF gas system can operate between 6 and 90 L/h, with a typical 21 L/h corresponding to roughly two detector-volume exchanges per day:

S. Afanasiev et al., *The BM@N spectrometer at the NICA accelerator complex*, Nucl. Instrum. Meth. A 1065 (2024) 169532, DOI `10.1016/j.nima.2024.169532`.

For intuition only, if `t_i = 100 us` were assumed, advecting an ion over 1 cm before cathode collection would require

\[
u_g\sim\frac{0.01\ \mathrm{m}}{10^{-4}\ \mathrm{s}}=100\ \mathrm{m/s},
\]

and a 10 cm path would require about 1000 m/s. If the actual ion transit in a thin timing MRPC is shorter, the required velocity is proportionally larger. Simply increasing a conventional centimetre-scale inlet flow is therefore not a credible implementation of the idea.

The key design variable is likely **distance to an extraction boundary**, not only total volumetric flow.

## Closest RPC/MRPC literature identified in the project search

A targeted literature search performed on 2026-10-07 found substantial adjacent work but no direct precedent for the specific mechanism proposed here.

### Direct-flow/sealed high-rate MRPC structures

Kai Sun, Shihao Zhang and Yi Wang, *High rate MRPC technology for TOF systems and beyond*, Frontiers in Detector Science and Technology 4 (2026) 1826588, DOI `10.3389/fdest.2026.1826588`, discusses direct-flow and sealed structures that reduce dead gas volume and make the working gas pass directly through active gaps. The stated motivation is gas-exchange uniformity and removal of avalanche dissociation products, not ultrafast removal of ordinary avalanche positive ions before cathode collection.

### RPC gas-flow transport of irradiation products

M. Thiel et al., *Simulation of F− and HF Transport in the RPC Gas Flow*, XVIII Conference on Resistive Plate Chambers and Related Detectors (2026), couples a three-dimensional RPC gas-flow field to transport of irradiation-related chemical products and ionic species. Its stated objective is impurity/HF transport and ageing rather than rapid ion clearing to reduce cathode charging.

Conference contribution: `https://indico.global/event/15349/contributions/162214/`

### Analogous ion transport outside RPCs

The underlying principle that bulk gas motion can transport ions is established outside RPC technology. For example:

B. Lin and J. Sunner, *Ion transport by viscous gas flow through capillaries*, J. Am. Soc. Mass Spectrom. 5 (1994) 873-885, DOI `10.1016/1044-0305(94)87012-8`.

That work concerns a very different geometry and detector objective, but it supports the general transport principle.

## Literature conclusion

The result of the project search is deliberately narrow:

> **No direct precedent was found for intentionally using ultrafast neutral-gas flow in an RPC/MRPC to advect a significant fraction of ordinary avalanche positive ions out of the active gap before local cathode collection, with the objective of reducing resistive-electrode charging and rate-induced field sag.**

There is substantial adjacent literature on direct-flow MRPC geometries, gas exchange, ageing-product transport, positive-ion mobility, and ion transport by gas flow in other devices. The search result is not proof that no prior discussion exists and is not a patent/novelty opinion.

## What a serious feasibility study would require

Before modifying the production EQS model, a useful study should answer:

1. What is `t_i` for the actual MRPC gas, pressure and field, using measured or validated ion-mobility data?
2. Where in the gap are the dominant positive ions produced?
3. What outlet distance `L_out` is geometrically achievable without destroying field uniformity or introducing unacceptable dead material?
4. What gas velocity and pressure drop are required to make `t_adv/t_i <= O(1)`?
5. Do ion-molecule reactions preserve a mobile positive charge long enough for outlet transport?
6. Where does the extracted ionic charge neutralize, and what external current path closes the charge balance?
7. Do the required flow structures perturb gap thickness, spacers, mechanical stability, detector efficiency, or timing?

A conventional centimetre-scale inlet-to-outlet path is unlikely to satisfy the timescale requirement. If pursued, potentially relevant architectures would have to make `L_out` very small, for example distributed micro-inlets/outlets, very short flow cells, or another nearby extraction boundary. Such structures would require a new electrostatic and mechanical study because they could become the dominant local field perturbation.

## Repository policy

The non-conservative asymmetric `ion_collection_factor < 1` implementation was explored on a discarded development branch and was intentionally **not merged into `main`**. It must not be used as a physical surrogate for this fast-flow idea.

A future gas-clearing model, if implemented, must include the ionic outlet flux explicitly in its control-volume charge balance. Until then, the canonical EQS source in `main` remains equal and opposite on the two gas-facing interfaces.
