# Temporal 2D validation results

This document records the first completed validation ladder for the nodal
full-stack temporal 2D solver.

> **Rate-loading provenance.** The numerical results quoted below correspond to
> the historical loading model, now expressed in the clearer factorized form
> `j = flux * q_dep(E_eff)`, with the toy avalanche estimate setting `q0`
> and the normalized-logistic closure `q_dep(E)=q0 f(E/E0)`. The refactor to
> this notation/API is algebraically equivalent to the previously implemented
> `j0 f(E/E0)` default. Choosing a different q(E) closure changes the physical
> source model and requires its own scientific validation, although it uses the
> same verified EQS solver.

## Validation matrix

The complete matrix was executed:

- 2 spacer shapes: disk and fishing line;
- 4 operating corners;
- 2 layouts: aligned and staggered.

That is 16 complete temporal 2D runs.

Configured end times were respected:

- high-rate: 300 s;
- Low-R cosmic: 10,000 s;
- float-glass cosmic: 50,000 s.

## Numerical conservation

Worst final values over the complete 16-run matrix:

| diagnostic | worst value |
|---|---:|
| DC nodal residual / gap current | 1.61e-7 |
| external-electrode current-balance error | 2.07e-6 |
| gap-current spread | 1.17e-5 |
| final accepted-step field change / E0 | 7.84e-6 |

These values are sufficiently small for the present comparative detector study.

## Time-step convergence

Representative case:

- fishing line;
- high-R + 10 kHz/cm²;
- aligned;
- 300 s.

The adaptive acceptance threshold was tightened from 2% to 1% to 0.5% of E0 per
accepted step.

| threshold | steps | mean effective E [kV/cm] | median [kV/cm] | gas P99 [kV/cm] |
|---:|---:|---:|---:|---:|
| 2% | 118 | 96.62926356 | 96.21816072 | 169.392573 |
| 1% | 222 | 96.62926356 | 96.21816072 | 169.392573 |
| 0.5% | 431 | 96.62926356 | 96.21816072 | 169.392573 |

The final result is insensitive to the time-step criterion at the displayed
precision.

## Spatial convergence

Representative case:

- fishing line;
- high-R + 10 kHz/cm²;
- aligned;
- 300 s.

| mesh | unknowns | mean effective E [kV/cm] | median [kV/cm] | gas P99 [kV/cm] | raw max [kV/cm] |
|---|---:|---:|---:|---:|---:|
| coarse | 1,260 | 96.67805390 | 96.21816072 | 130.075 | 130.252 |
| default | 3,927 | 96.62926356 | 96.21816072 | 169.393 | 179.441 |
| fine | 15,049 | 96.62584491 | 96.21816072 | 172.744 | 227.061 |

Default-to-fine change in the global mean effective field is only about
-0.0035%. The median is unchanged to numerical precision.

The raw maximum does not converge because the ideal circular fishing line is
tangent to the glass at a mathematically sharp contact point. Peak-contact field
must therefore not be quoted as a physical observable until a finite contact
patch, rounding radius or deformation model is specified.

## Comparison with the validated 1D reference

The disk geometry was compared directly with the established distributed-RC
pipeline.

Aligned cases agree particularly well in the median field. Staggered high-rate
cases show larger differences because the 2D model permits continuous lateral
redistribution inside the glass volumes.

Notable median differences:

- Low-R + high-rate staggered: approximately -8% in 2D relative to 1D;
- high-R + high-rate staggered: approximately -1.2% in 2D relative to 1D.

These differences are retained as physical-model differences to investigate;
they are not removed by tuning the 2D model to the 1D result.

## Decision

The nodal temporal 2D pipeline has passed the first numerical validation ladder
and is suitable as the primary research pipeline for comparative spacer-field
studies.

The 1D distributed-RC model remains in the repository as:

- a fast regression test;
- a mechanism-level reference;
- a useful cross-check for parameter scans.

The next physical upgrade should target the avalanche/transport model and the
fishing-line contact geometry rather than introducing different solvers in
different spatial or temporal regions.
