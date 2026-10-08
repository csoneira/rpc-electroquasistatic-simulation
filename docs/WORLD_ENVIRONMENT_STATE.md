# WORLD environmental state

## Purpose

`WORLD` now carries a spatial environmental state in addition to geometry and
passive EQS materials.

This distinction is deliberate:

- **material state** supplies constitutive properties such as `epsilon_r` and
  `sigma_S_m` for Step 2;
- **environment state** supplies pressure, temperature, phase and gas identity;
- geometry determines where each material/environment region exists.

Pressure is therefore **not** an electrical material property. In particular,
`dry_air_passive` means the passive EQS properties of the surrounding gas; it
does not mean that the pressure is automatically 1 atmosphere.

## Data model

The implementation lives in `src/mrpc_sim/world_environment.py`.

### `GasMixtureState`

A gas mixture is either explicitly specified or explicitly unspecified.

A specified mixture records:

- fraction basis (`volume_fraction` or `mole_fraction`);
- species names;
- fractions, constrained to sum to one.

An unspecified mixture means **unknown**, not vacuum and not zero gas content.

### `RegionEnvironmentState`

Each spatial state can contain:

- `medium_id`;
- phase (`gas`, `liquid`, `solid`, `unspecified`);
- pressure in Pa;
- temperature in K;
- gas mixture;
- sealing state when applicable;
- relative humidity when known;
- gas-flow rate when known;
- provenance/role metadata.

For gas states with both pressure and temperature, the ideal-gas number density

\[
N = \frac{p}{k_B T}
\]

is available as a derived property. This is useful for future reduced-field
closures using `E/N`.

Solid regions deliberately have no thermodynamic gas pressure. They may still
carry temperature.

### `WorldEnvironment2D`

An attached WORLD environment has:

1. one state for the WORLD fill;
2. one explicit state for **every** embedded material region.

Once an environment is attached there is therefore no environmental hole inside
the computational domain. Unknown physical values remain explicit `None`
values.

The environment uses the same region priority as material rasterization. A
spacer embedded in a gas rectangle therefore resolves as spacer/solid at the
same point where the EQS material map resolves as spacer material.

## RPC compatibility mapping

`src/mrpc_sim/rpc_environment.py` translates the existing project case schema
into WORLD state.

The current case registry provides:

- `gas_mixture`;
- `internal_pressure_mbar`;
- `external_pressure_mbar`;
- `temperature_K`;
- `sealed`;
- `relative_humidity_percent`;
- `gas_flow_rate_sccm`.

The mapping is:

| WORLD location | Pressure | Gas identity | Temperature |
|---|---:|---|---:|
| RPC gas-gap region | internal pressure | case `gas_mixture` | case temperature |
| exterior gas WORLD fill | external pressure | explicitly unspecified unless `external_gas_mixture` is provided | case temperature |
| glass/spacer solid | none | none | case temperature |
| zoomed WORLD fill when fill is the detector gas | internal pressure | case `gas_mixture` | case temperature |

`external_gas_mixture` is accepted as an optional forward-compatible field. It
is not currently required by the registry. A passive material name such as
`dry_air_passive` is not used to invent a quantitative gas composition.

Registry-driven simulations copy the already validated/resolved environment into
the legacy config bridge before constructing WORLD. The ordinary canonical
backend and the embedded-midplane-HV backend therefore preserve the same case
environment.

## Local lookup

Given `(x,z)`, `World2D.region_at_point(...)` resolves the effective material
region with the same priority semantics as the EQS rasterizer.

Then

```python
environment.state_at(world, x, z)
```

returns the corresponding environmental state.

This is the primitive future Step-1 backends can use for local `q(E,p,T,gas)` or
`q(E/N,gas)` calculations.

## Two sides of a physical surface

For any axis-aligned `WorldSurface2D`,

```python
sides = environment.surface_sides(world, surface)
```

returns the state immediately on its negative and positive sides.

For a horizontal surface:

- negative = lower `z` side;
- positive = upper `z` side.

For a vertical surface:

- negative = lower `x` side;
- positive = upper `x` side.

The lookup uses machine-adjacent coordinates (`numpy.nextafter`) and zero
geometric tolerance. It therefore samples the two sides without introducing an
arbitrary mechanical epsilon.

If both sides carry a pressure, the signed quantity

\[
\Delta p = p_+ - p_-
\]

is available directly. This is a geometric/environmental diagnostic only; the
mechanical traction law is **not yet implemented**.

## What changes physically in this slice

Nothing in the validated deposition law or passive EQS equation is changed.

The current Step-1 compatibility closure remains

\[
j = \Phi q(E).
\]

The environment is now available to Step 1, but `q` is not silently changed to
a pressure- or temperature-dependent function. Existing validation results must
therefore remain unchanged.

Step 2 still solves the same electroquasistatic problem from the same material
maps and deposition current.

## What this enables next

The new state representation is intended to support, without another geometry
redesign:

1. microscopic/deposition closures that consume local gas mixture, `p`, `T`,
   `E/p` or `E/N`;
2. pressure loads on enclosure or membrane surfaces;
3. sealed-volume pressure evolution when mechanics changes volume;
4. gas-flow-dependent state updates;
5. thermomechanical material laws;
6. environment-aware remeshing after deformation.

The next mechanics implementation should consume the two-sided WORLD environment
rather than reading `internal_pressure_mbar` and `external_pressure_mbar`
directly from a case dictionary. That keeps the mechanics local and compatible
with future WORLDs containing several chambers or gas volumes.
