# Step 3: diagnostic WORLD mechanics

## Scope

The mechanical layer is optional and **one-way** in the current project scope.

The slow electrical state evolution remains

\[
(t,\; WORLD,\; V_n)
\rightarrow I_{dep}
\rightarrow V_{n+1},
\]

with fixed WORLD geometry for the complete electrical simulation.

When requested at a selected electrical state, the mechanical diagnostic layer evaluates

\[
(WORLD,\;V,\;environment)
\longrightarrow
\text{stress/traction diagnostics and plate loads}.
\]

It does not update WORLD, move mesh nodes, change gas gaps, rebuild `C`/`G`, transfer `V`, or feed any mechanical result back into Step 1 or Step 2.

After an electrical run has ended, a stored mechanical diagnostic state may optionally be passed to the beam equations to estimate bending. That deflection is post-processing only.

## Terminology

The implementation keeps the following quantities distinct:

- **normal stress / traction**: Pa;
- **thermodynamic pressure**: Pa;
- **plate line load**: N/m;
- **beam deflection**: m.

`WorldMechanicalLoadMap2D.total_sigma_zz_Pa` is a simplified applied normal-stress diagnostic,

\[
\sigma_{zz}=T_{zz}-p.
\]

It is not a solved solid-mechanics stress tensor inside glass or spacer material. A full internal solid stress field would require a structural finite-element or equivalent mechanics solve, which is outside the present scope.

## Mechanical load carried by WORLD media

The EQS solution provides the electric field in every element. The existing Maxwell-stress utility evaluates

\[
T_{zz}=\frac{\epsilon}{2}(E_z^2-E_x^2).
\]

The WORLD environment provides thermodynamic pressure independently of passive EQS material properties.

For a fluid/gas medium the represented normal stress is

\[
\sigma_{zz}=T_{zz}-p.
\]

For a solid region no fictitious thermodynamic gas pressure is introduced. Its environmental pressure contribution is zero.

Unknown gas pressure remains unknown. The mechanics layer does not silently replace missing pressure by atmosphere or vacuum.

## Load on one resistive plate

For a horizontal plate, the diagnostic layer samples the WORLD medium immediately above and below the plate.

The signed global-`+z` line load is

\[
q_z(x)=b\left[\sigma_{zz}^{top}(x)-\sigma_{zz}^{bottom}(x)\right],
\]

where `b` is the represented out-of-plane width.

This construction means:

- internal and external gas pressure use the same WORLD environment mechanism;
- external atmosphere contributes only when it is actually represented inside WORLD;
- a spacer touching a plate naturally appears as the adjacent medium at that `x` position;
- both sides of the plate contribute;
- pressure and electrostatic terms remain separately inspectable.

If a plate face coincides with the outer WORLD boundary, no external medium is invented. That side is labeled `__outside_world_not_modelled__` and contributes no modeled traction. A simulation requiring atmospheric loading must include atmosphere inside WORLD.

## In-run diagnostic API

The canonical entry point is

```python
run_mechanical_diagnostics(model, potential_V)
```

`run_step3_mechanics(...)` remains as a compatibility alias but has exactly the same diagnostic-only behavior.

If `mechanics.enabled` is false or absent, the result is a strict no-op diagnostic result.

When enabled, the result contains:

- the reference WORLD;
- the full element-centred Maxwell/pressure normal-stress diagnostic map;
- per-plate two-sided load profiles;
- explanatory notes.

It deliberately contains no:

- beam response;
- displacement;
- geometry update;
- remeshing request;
- potential-transfer request.

The caller may evaluate this layer at any selected simulation time and store the resulting maps/profiles.

## Load-model compatibility

Two load modes are accepted.

### `maxwell_plus_pressure`

Preferred diagnostic mode:

\[
\sigma_{zz}=T_{zz}-p.
\]

### `maxwell_normal`

Compatibility mode for older electromechanical studies. Pressure is omitted and the plate load contains only the Maxwell-normal contribution.

## Optional post-run beam estimate

After the electrical simulation has completed, a stored diagnostic result may be passed explicitly to

```python
estimate_beam_bending(model, diagnostics)
```

The current post-processing backend reuses the tested Euler-Bernoulli and Timoshenko beam solvers in `mrpc_sim.electromechanics`.

For the selected gap, the two bounding resistive plates are estimated between two supports. Support positions are obtained either from

- exactly two spacers in the selected gap, or
- an explicit `mechanics.support_positions_mm` pair.

The raw WORLD line load is conservatively Gaussian-regularized over the support span before the beam estimate.

Selectable beam theories are

- `euler_bernoulli`;
- `timoshenko`.

The default selection is Timoshenko.

The resulting `PlateBeamResponse` contains the estimated deflection but **does not modify WORLD**. It is a derived engineering estimate from a frozen electrical/mechanical load state.

## Configuration

A representative configuration is

```json
{
  "mechanics": {
    "enabled": true,
    "load_model": "maxwell_plus_pressure",
    "backend": "beam_2d",
    "gap_index": 0,
    "beam_theory": "timoshenko",
    "youngs_modulus_Pa": 70000000000.0,
    "poisson_ratio": 0.22,
    "shear_correction_factor": 0.8333333333333334,
    "beam_width_m": 1.0,
    "beam_nodes": 401,
    "pressure_regularization_sigma_mm": 0.25
  }
}
```

Only `enabled` and `load_model` matter for the in-run diagnostic calculation. The beam/backend/material-elasticity parameters are consumed only if post-run beam bending is explicitly requested.

The elastic constants remain explicit mechanics parameters for backward compatibility. Moving validated mechanical constitutive properties into the controlled material registry would require provenance and is a separate future cleanup.

## Sign conventions

All plate loads and post-processed deflections use global coordinates.

- positive line load: `+z`;
- positive beam deflection: `+z`.

For a one-gap detector under a nominal vertical electric field with equal gas pressures:

- bottom plate load is positive, toward the gap;
- top plate load is negative, toward the gap.

For internal overpressure relative to exterior WORLD air and zero electric field:

- bottom outer plate is pushed toward `-z`;
- top outer plate is pushed toward `+z`.

These sign relations are regression-tested.

## Implemented tests

The mechanics tests verify:

- disabled mechanics is an exact diagnostic no-op;
- equal internal/external fluid pressure cancels away from solid spacer-contact cells;
- a pressure difference produces the expected opposite outer-plate loads;
- the nominal electrostatic field attracts the two outer plates toward the gas gap;
- in-run diagnostics expose no displacement/geometry/remeshing contract;
- beam bending occurs only through the explicit post-processing function and leaves WORLD unchanged;
- a plate face on the outer WORLD boundary is reported as outside modeled WORLD rather than assigned an implicit atmosphere.

## Explicitly out of scope for now

The current project does not mechanically feed back into the electrical solver. In particular it does not implement:

- deformable WORLD geometry;
- moving or unstructured meshes for mechanics;
- mechanically modified gap sizes;
- remeshing after bending;
- transfer of `V` between mechanical geometries;
- electromechanical fixed-point iteration;
- deformation-dependent Step-1 deposition.

These are not prerequisites for the present slow RPC solver. The mechanics layer is a diagnostic/post-processing facility while Step 1 and Step 2 remain the state-evolution engine.
