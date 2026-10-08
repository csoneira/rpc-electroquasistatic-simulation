# Step 3: WORLD mechanics

## Scope

Step 3 is the optional mechanical stage of the slow RPC superstep.

Its architectural contract is

\[
(t,\; WORLD,\; V) \longrightarrow \text{mechanical loads} \longrightarrow \text{displacement} \longrightarrow \Delta WORLD.
\]

The present implementation establishes the first executable version of this contract while keeping the structural backend intentionally replaceable.

Mechanics remains unplugable. If `mechanics.enabled` is absent or false, Step 3 returns an identity result: no loads are solved, no geometry update is proposed, and no remeshing or potential transfer is requested.

## Mechanical load carried by WORLD media

The EQS solution provides the electric field in every element. The existing Maxwell-stress utility evaluates

\[
T_{zz}=\frac{\epsilon}{2}(E_z^2-E_x^2).
\]

The WORLD environment provides thermodynamic pressure independently of the passive EQS material properties.

For a fluid/gas medium the represented normal Cauchy stress is

\[
\sigma_{zz}=T_{zz}-p.
\]

For a solid region no fictitious thermodynamic gas pressure is introduced. Its environmental pressure contribution is zero.

Unknown gas pressure remains unknown. Step 3 does not silently replace a missing pressure by atmosphere or vacuum.

## Load on one resistive plate

For a horizontal plate, Step 3 samples the WORLD medium immediately above and below the plate.

The signed global-`+z` line load is

\[
q_z(x)=b\left[\sigma_{zz}^{top}(x)-\sigma_{zz}^{bottom}(x)\right],
\]

where `b` is the represented out-of-plane beam width.

This construction has several useful properties:

- internal and external gas pressure enter through the same WORLD environment mechanism;
- an external atmosphere is included only when it is actually inside WORLD;
- a spacer touching a plate naturally appears as the adjacent medium at that `x` position;
- both sides of the plate contribute;
- pressure and electrostatic components remain separately inspectable.

If a plate face coincides with the outer WORLD boundary, no external medium is invented. That side is labeled `__outside_world_not_modelled__` and contributes no modeled traction. A simulation that needs atmospheric loading must include the atmosphere inside WORLD.

## Current structural backend

The first Step-3 structural backend is `beam_2d`.

It reuses the tested Euler-Bernoulli and Timoshenko beam solvers already present in `mrpc_sim.electromechanics`.

For the selected gap, the two bounding resistive plates are solved between two supports. Support positions are obtained either from

- exactly two spacers in the selected gap, or
- an explicit `mechanics.support_positions_mm` pair.

The raw WORLD line load is conservatively Gaussian-regularized over the support span before the beam solve. This retains the previous contact-regularization mechanism while moving the load definition to the two-sided WORLD formulation.

The selectable beam theories are

- `euler_bernoulli`;
- `timoshenko`.

The default selection is Timoshenko.

This beam backend is not claimed to be the final mechanical model. A finite-width plate/shell or full solid/contact solver can replace it later without changing the Step-3 input/output boundary.

## Load-model compatibility

Two load modes are accepted.

### `maxwell_plus_pressure`

This is the preferred new Step-3 mode. It uses

\[
\sigma_{zz}=T_{zz}-p
\]

on the two plate sides.

### `maxwell_normal`

This retains compatibility with the older electromechanical post-processing studies. Pressure is omitted and the load contains only the Maxwell-normal contribution.

The older `scripts/postprocess_electromechanics.py` remains a one-way post-processor. `mrpc_sim.mechanics_step` is the superstep-facing API.

## Geometry-update boundary

The beam response is a nonuniform displacement field `w(x)`.

The canonical RPC WORLD currently represents plate/gap interfaces as axis-aligned regions, and Step 1 currently assumes horizontal gas-gap interfaces. Therefore Step 3 does **not** replace a bent plate by a rigidly shifted rectangle.

Instead it returns a `WorldGeometryUpdateProposal` for every solved plate:

- region id;
- support-span `x` coordinates;
- vertical displacement `w(x)`;
- reference lower and upper plate surfaces;
- an explicit declaration that thickness is preserved by the beam kinematics.

A nonzero proposal sets

- `remesh_required = True`;
- `potential_transfer_required = True`.

This is the intended coupling boundary for the next implementation slice.

The next geometry layer must teach WORLD/meshing/Step 1 to consume non-horizontal material and gas interfaces before the proposed deformation is fed back into the EQS step.

## Why the proposal is not applied yet

Applying the beam deflection directly to the present `WorldRegion2D` box would either

1. discard the spatially varying deformation and use a rigid translation, or
2. create a geometry the current source-interface representation cannot solve consistently.

Both would hide an uncontrolled approximation.

The explicit proposal keeps the current result physically interpretable and makes the remaining coupling work visible.

## Configuration

A representative configuration is

```json
{
  "mechanics": {
    "enabled": true,
    "backend": "beam_2d",
    "gap_index": 0,
    "load_model": "maxwell_plus_pressure",
    "beam_theory": "timoshenko",
    "youngs_modulus_Pa": 70000000000.0,
    "poisson_ratio": 0.22,
    "shear_correction_factor": 0.8333333333333334,
    "beam_width_m": 1.0,
    "beam_nodes": 401,
    "pressure_regularization_sigma_mm": 0.25,
    "small_deflection_limit_fraction_of_gap": 0.1
  }
}
```

For the current legacy bridge, the elastic constants remain explicit mechanics parameters. Moving validated mechanical constitutive properties into the controlled material registry is a later cleanup and should include provenance rather than silently assigning generic glass constants to every detector.

## Sign conventions

All Step-3 plate loads and displacements are stored in global coordinates.

- positive line load: `+z`;
- positive displacement: `+z`.

For a one-gap detector under a nominal vertical electric field with equal gas pressures, the expected signs are therefore

- bottom plate: positive load/displacement, toward the gap;
- top plate: negative load/displacement, toward the gap.

For internal overpressure relative to exterior WORLD air and zero electric field,

- bottom outer plate is pushed toward `-z`;
- top outer plate is pushed toward `+z`.

These sign relations are regression-tested.

## Implemented tests

The Step-3 tests verify:

- disabled mechanics is an exact no-op contract;
- equal internal/external pressure cancels at zero field;
- a known pressure difference produces the expected opposite outer-plate loads;
- the nominal electrostatic field attracts the two outer plates toward the gas gap;
- a solved mechanical response returns piecewise geometry-update proposals;
- nonzero proposals request remeshing and explicit potential transfer;
- a plate face on the outer WORLD boundary is reported as outside the modeled WORLD rather than assigned an implicit atmosphere.

## Remaining work

The next coupling slice should implement, in order:

1. a WORLD geometry representation for piecewise/non-horizontal plate interfaces;
2. rasterization or a more suitable mesh treatment for those interfaces;
3. Step-1 deposition geometry on deformed gap surfaces;
4. explicit transfer/reconstruction of `V` from the old mesh to the new mesh;
5. a configurable superstep coupling policy deciding when Step 3 is called and whether electromechanical iteration is required within one global timestep;
6. later replacement/extension of the beam backend by plate/shell/contact mechanics.
