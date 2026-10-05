# Lippmann-Riegler planar RPC: external-HV reaction currents

## Purpose

This note extends the planar high-rate asymptotics study by calculating the
current that the ideal external HV source must provide at the two imposed-
potential electrodes.

These currents are **not new source terms in the detector model**. The physical
EQS equation remains

```text
C dV/dt + G V = I_dep
```

on the unconstrained detector degrees of freedom. `I_dep` is the already-defined
avalanche/deposition source. The HV currents are reactions generated because the
top and bottom electrode potentials are prescribed rather than solved.

## Derivation from the uneliminated discrete equations

Partition the voltage degrees of freedom into free nodes `f` and prescribed
Dirichlet nodes `D`. The free rows are the equations actually advanced by the
solver. The production temporal solver uses backward Euler, so the full
uneliminated residual at step `n+1` is

```text
R^(n+1) = C (V^(n+1) - V^n)/dt + G V^(n+1) - I_dep(V^(n+1)).
```

The free rows are solved to zero. At the prescribed rows, the residual is the
current that must be supplied by the external ideal voltage source:

```text
I_HV,D^(n+1) = R_D^(n+1).
```

The sign convention is therefore

```text
I_HV > 0  <=>  the external voltage source injects conventional current
                into the simulated detector at that prescribed node.
```

The aggregate physical electrode currents are

```text
I_plus  = sum of I_HV over the top +HV electrode nodes
I_minus = sum of I_HV over the bottom 0-V electrode nodes.
```

The same reaction may be decomposed diagnostically into

```text
I_HV = I_disp + I_cond - I_dep,D
```

with

```text
I_disp = C (V^(n+1) - V^n)/dt
I_cond = G V^(n+1).
```

This is only a decomposition of one Maxwell/EQS current balance. It does not
introduce additional physics.

## Sign verification

The sign was checked explicitly rather than assumed. A simple passive planar
stack was given a finite gas conductivity and +3 kV on the top prescribed
electrode. The reconstructed reaction is positive at the top electrode and
negative at the bottom electrode. Thus the natural residual already has the
stated source-into-detector sign; no reporting-stage sign flip is applied.

## Independence from Dirichlet elimination

The reaction is reconstructed from the original full `C`, `G`, full voltage
vectors, and full `I_dep`, not inferred from `Cff`, `Gff`, or the eliminated
right-hand side.

An independent boundary-flux check is also implemented. It rebuilds the top and
bottom vertical finite-volume edge coefficients directly from the material
arrays and mesh geometry, then evaluates conductive and backward-Euler
displacement fluxes across those boundary edges. This agrees with the full-row
reaction to numerical precision.

Implementation:

```text
src/mrpc_sim/hv_reaction.py
```

Permanent tests:

```text
tests/test_hv_reaction_currents.py
```

## Why I_plus and I_minus are equal and opposite here

The calculation does not impose `I_plus = -I_minus`. Nevertheless the current
model has two properties:

1. `C` and `G` are conservative graph-Laplacian matrices;
2. each avalanche loading transfers equal and opposite current to the two gas
   faces, so the full deposition vector has zero sum.

After the free rows are satisfied, those properties imply for this closed
two-terminal model

```text
I_plus + I_minus = 0
```

up to numerical residual, including during transients. Capacitive storage is
still very important: it changes the conductive/displacement decomposition and
the time dependence of each reaction. It simply does not create a net current
source for the complete two-terminal detector.

This equality is therefore used as a conservation check, not as an assumption.

## Geometry and current normalization

The electrical benchmark is exactly the one already used for the Fig. 3b
validation:

- one 0.3 mm gas gap;
- 3 kV nominal gap voltage;
- `E0 = 100 kV/cm`;
- total resistive thickness equivalent to the historical 3 mm plate, represented
  by two 1.5 mm plates in the present one-gap production solver;
- `rho = 1e12 ohm cm`;
- `epsilon_r(glass) = 8`;
- `sigma_gas = 0` for the validation limit;
- pressure-mapped 0.3 mm Lippmann-Riegler `q(E)` closure.

The production 2D assembly is extruded through `model.depth = 1 m`. Potentials
and fields are independent of that extrusion depth because both matrices and
interface sources scale linearly with it. For comparison with the historical
Lippmann-Riegler simulated chamber area, reaction currents are scaled to a
3 cm out-of-plane depth, giving the original 3 cm x 3 cm = 9 cm2 area.

The primary current observable stored by this study is therefore the actual
source current for that 9 cm2 reference area. Current density is also stored.

## Zero-irradiation baseline

For the exact validation configuration the zero-rate steady HV current is

```text
I_plus = I_minus = 0.
```

This is not an arbitrary subtraction. Glass has finite conductivity, but
`sigma_gas = 0`, so in the relaxed no-source state there is no closed DC
conduction path through the complete stack and no field remains in the glass.

The main rate plot therefore shows total HV-source reaction current. No baseline
has been subtracted.

## Representative steady values

The temporal integration starts from the relaxed no-irradiation DC state and
switches irradiation on at `t = 0`. The following values are the state reached
at 20 s, by which time the displacement-current fraction is negligible at the
quoted high-rate points and very small at 300 Hz/cm2.

| Rate [Hz/cm2] | Final field [kV/cm] | I_plus [nA], 9 cm2 | I_minus [nA], 9 cm2 |
|---:|---:|---:|---:|
| 0 | 100.000000 | 0 | 0 |
| 0.013 | 99.999598 | 0.000362 | -0.000362 |
| 300 | 94.778219 | 4.699653 | -4.699653 |
| 50,000 | 76.849925 | 20.835068 | -20.835068 |
| 1,000,000 | 70.630099 | 26.432911 | -26.432911 |
| 1,000,000,000 | 60.913876 | 35.177512 | -35.177512 |

The current therefore develops the same strong quasi-saturation already visible
in the field scan. Increasing rate is increasingly compensated by the collapse
of `q(E)`.

At true stationary state with `sigma_gas = 0`, the top-source magnitude also
reduces to the intuitive deposited-current balance

```text
|I_plus| = area * Phi * q(E),
```

but this relation is **not** used to define or calculate the transient current.
The transient observable always comes from the full backward-Euler Dirichlet
reaction.

## Transient behaviour

Two representative histories are generated:

- 300 Hz/cm2, corresponding to the central Lippmann-Riegler validation region;
- 1 MHz/cm2, the project's extreme future-experiment operating point.

At 1 MHz/cm2 the first accepted steps are dominated by displacement current. For
the 9 cm2 reference chamber the top reaction is initially on the microamp scale,
then rapidly relaxes as the capacitive contribution decays, approaching the
approximately 26.43 nA steady conductive current.

This is a useful demonstration of why the HV current must be calculated with the
same time discretization as the EQS solve rather than estimated from a separate
DC formula.

## Numerical conservation checks

Across the executed dense rate loop, the observed worst final-step diagnostics
in the production-equivalent calculation were approximately:

```text
max free-row residual       < 1.6e-20 A   (1 m model extrusion)
max global residual sum     < 1.3e-21 A   (1 m model extrusion)
max boundary-flux mismatch  < 8.5e-22 A   (1 m model extrusion)
max |I_plus + I_minus|      < 7e-13 nA    (9 cm2 reported area)
```

The direct finite-volume boundary-flux calculation and the full-matrix
Dirichlet reaction therefore agree at numerical roundoff level.

## Complete rate loop and extrapolation caveat

The current scan uses exactly the same 700 logarithmically spaced rates as the
preceding field-asymptotics scan: `1e-3` through `1e10 Hz/cm2`, plus a separately
reported zero-rate baseline.

The lowest field represented by the pressure-mapped microscopic `q(E)` table is
about 59.198 kV/cm, reached at approximately `3.75e9 Hz/cm2`. Results beyond
that rate use the repository's endpoint-clamped tabulated extrapolation and are
not microscopic predictions.

With that artificial nonzero endpoint charge, the current begins growing again
at still larger rates and the field is driven toward zero. The temporal Newton
solve ceases to have a stable positive-field solution near the corresponding
endpoint-clamp breakdown scale (about `9.18e9 Hz/cm2`); in the executed 700-point
loop the last two points did not converge. This is an extrapolation-limit
diagnostic, not a failure of the validated physical-rate region.

## Reproducibility

Run:

```bash
python scripts/validation/scan_lippmann_riegler_hv_current.py
```

The script retains the accepted-step current history for every scanned rate,
writes a final rate table, and generates the main current-vs-rate figure plus
the two representative transient figures.
