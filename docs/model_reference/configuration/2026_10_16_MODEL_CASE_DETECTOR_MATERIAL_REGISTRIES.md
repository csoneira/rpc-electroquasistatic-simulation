# Case, detector, and material registries

The project uses three explicit bookkeeping layers, with operating-environment metadata owned by the case layer.

## Terminology

**Material** is a reusable constitutive preset: gas, resistive glass, spacer material, electrode, or a named material family.

**Detector** is the static physical detector definition: geometry, electrode extent/topology, and references to material codenames.

**Case** keeps its established project meaning: a phase-space definition that is looped over for one simulation study. A case references one or more detector codenames; it does not own detector geometry. It does own the operating environment because pressure, temperature, gas state, and sealing/flow conditions can vary between studies without changing the detector construction.

**Run point** is one concrete Cartesian-product point obtained by expanding a case on one detector.

The dependency direction is therefore:

`case -> detector -> materials`

and never the reverse.

## Registry files

- `configs/registry/materials.json`
- `configs/registry/detectors.json`
- `configs/registry/cases.json`
- optional family fragments `*.materials.json`, `*.detectors.json`, and `*.cases.json`

The Python API is `mrpc_sim.registry.ProjectRegistry`.

## Case environment schema

Every registered case carries an explicit `environment` object. Unknown quantities are written as JSON `null`; `null` means **unspecified**, never zero.

The standard fields are:

```json
"environment": {
  "gas_mixture": {
    "status": "specified",
    "basis": "volume_fraction",
    "components": [
      {"species": "C2F4H2", "fraction": 0.85},
      {"species": "i-C4H10", "fraction": 0.05},
      {"species": "SF6", "fraction": 0.10}
    ]
  },
  "internal_pressure_mbar": 1013.0,
  "external_pressure_mbar": 1013.0,
  "temperature_K": 296.15,
  "sealed": null,
  "relative_humidity_percent": null,
  "gas_flow_rate_sccm": null
}
```

The registry validates specified gas fractions and requires them to sum to one. Internal and external pressure are separate fields deliberately: a sealed detector can later carry a nonzero pressure differential, while an equalized or flowing detector can have equal values. The `sealed` flag is independent and may remain `null` when construction information is not known.

The current EQS solver does **not** automatically change its passive material matrices when these values change. They are first-class case metadata and phase-space coordinates so later constitutive layers can use them explicitly rather than reconstructing them from prose or hidden assumptions.

### Environmental phase-space axes

A case may add `environment_axes`. These axes form a Cartesian product with the ordinary case `axes`:

```json
"environment_axes": {
  "internal_pressure_mbar": [900.0, 970.0, 1013.0],
  "temperature_K": [283.15, 293.15, 303.15]
}
```

Each expanded run point receives its fully resolved `environment`. This makes pressure, temperature, gas composition, humidity, or another explicitly stored environmental field available to future scan runners and derived-observable code without moving them into detector geometry.

For every resolved environment the registry currently adds two non-invasive derived values:

- `derived.pressure_difference_mbar = internal_pressure_mbar - external_pressure_mbar` when both pressures are known;
- `derived.ideal_gas_number_density_m3 = p/(k_B T)` when internal pressure and temperature are known.

The ideal-gas number density is bookkeeping for future reduced-field work. It does not mean that the present solver already evaluates Magboltz transport or automatically replaces `E/p` by `E/N`.

## Source-model reference environment

An imported avalanche/deposited-charge model may have been generated at conditions different from the case being simulated. Those source conditions belong under `source_model.reference_environment`, not under the case environment.

This distinction is important for the Lippmann-Riegler charge data. The archived timing-RPC microscopic calculation is documented for

- `C2F4H2 / i-C4H10 / SF6 = 85 / 5 / 10`;
- `p = 970 mbar`;
- `T = 296.15 K`.

The current Fig. 3b reconstruction targets 1013 mbar at the same temperature. Its case therefore stores 1013 mbar, while `source_model.reference_environment` stores the original 970 mbar conditions. The source model declares

```json
"applicability": {
  "gas_mixture_policy": "same_as_reference_required_for_quantitative_use",
  "pressure_scaling": "equal_reduced_field_E_over_p_at_fixed_temperature",
  "temperature_scaling": "not_implemented"
}
```

The registry enforces the gas-mixture restriction for that quantitative source model. It also rejects a temperature change while the source explicitly says temperature scaling is not implemented. For the present fixed-temperature pressure mapping, expanded run points expose

`source_model.derived.reference_field_from_target_field_scale = p_reference / p_target`.

Thus at 970 -> 1013 mbar the stored scale is `970/1013`, the same reduced-field mapping used in the Riegler validation. This prepares the registry for pressure scans without pretending that one charge curve is universal across gas mixtures.

A future microscopic source model can instead declare its own supported mixture, pressure, and temperature domain. For temperature-dependent glass studies, the same case temperature can later feed an explicit `rho(T)` material law. That dependence must be implemented and documented rather than silently changing the material registry value.

## Examples

```python
from mrpc_sim.registry import ProjectRegistry

reg = ProjectRegistry()

detector = reg.detector("riegler_expanded")
case = reg.case("riegler_exact_vs_expanded_validation")
points = reg.expand_case("riegler_exact_vs_expanded_validation")
```

The comparison case expands to twelve run points: two detectors times six historical irradiation rates. Each point also carries a resolved `environment` and a resolved `source_model`.

For a legacy detector that is still driven by the original configuration system:

```python
cfg = reg.materialize_detector_config("minitrasgo_rpc")
```

This preserves existing runners during the migration. Standalone JSON configuration files remain valid and `mrpc_sim.config.load_config()` is unchanged.

## Command-line inspection

Registry inspection is a maintenance operation under `scripts/maintenance/`:

```bash
python scripts/maintenance/inspect_registry.py list materials
python scripts/maintenance/inspect_registry.py list detectors
python scripts/maintenance/inspect_registry.py list cases
python scripts/maintenance/inspect_registry.py show detector riegler_expanded
python scripts/maintenance/inspect_registry.py expand-case riegler_exact_vs_expanded_validation
```

## Registered detectors

The registry includes runnable definitions for the current reference three-gap staggered disk/fishing-line configurations, miniTRASGO, the Lippmann-like three-gap demonstration, Exact Riegler, Expanded Riegler, and the additional validation/application fragments.

`dfh_rpc` and `mrpc_5gap_staggered_disk` are deliberately registered as **incomplete** rather than populated by guessed parameters. They can be listed and documented, but the resolver refuses to treat them as runnable until authoritative geometry/material data are added.

## Design rule

A detector should not contain irradiation rate, time integration horizon, scan values, source-model choices, ambient pressure, operating temperature, or gas-flow conditions. Those belong to a case.

Conversely, a case should not duplicate gap thicknesses, spacer positions, electrode dimensions, or static material constants when those are properties of a detector or material preset. Cases select detector codenames and define the operating phase space to evaluate.

Gas **composition** is recorded in the case environment because it is an operating gas condition and because imported avalanche/transport closures can be mixture-specific. Passive gas constitutive values such as the currently configured `epsilon_r` and `sigma` remain material-model parameters until a documented dependence on pressure, temperature, or mixture is implemented.

Sensitivity studies may override material parameters deliberately, but such overrides should be explicit case parameters rather than silent mutations of the detector registry. Likewise, future dependencies such as `rho_glass(T)`, gas density, `E/N`, Magboltz transport tables, or sealed-chamber pressure loads should consume the explicit environment fields rather than inferring them from filenames or publication context.
