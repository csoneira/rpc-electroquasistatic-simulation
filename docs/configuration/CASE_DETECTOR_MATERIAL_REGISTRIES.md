# Case, detector, and material registries

The project now uses three explicit bookkeeping layers.

## Terminology

**Material** is a reusable constitutive preset: gas, resistive glass, spacer material, electrode, or a named material family.

**Detector** is the static physical detector definition: geometry, electrode extent/topology, and references to material codenames.

**Case** keeps its established project meaning: a phase-space definition that is looped over for one simulation study. A case references one or more detector codenames; it does not own detector geometry.

**Run point** is one concrete Cartesian-product point obtained by expanding a case on one detector.

The dependency direction is therefore:

`case -> detector -> materials`

and never the reverse.

## Registry files

- `configs/registry/materials.json`
- `configs/registry/detectors.json`
- `configs/registry/cases.json`

The Python API is `mrpc_sim.registry.ProjectRegistry`.

## Examples

```python
from mrpc_sim.registry import ProjectRegistry

reg = ProjectRegistry()

detector = reg.detector("riegler_expanded")
case = reg.case("riegler_exact_vs_expanded_validation")
points = reg.expand_case("riegler_exact_vs_expanded_validation")
```

The comparison case expands to twelve run points: two detectors times six historical irradiation rates.

For a legacy detector that is still driven by the original configuration system:

```python
cfg = reg.materialize_detector_config("minitrasgo_rpc")
```

This preserves existing runners during the migration. Standalone JSON configuration files remain valid and `mrpc_sim.config.load_config()` is unchanged.

## Command-line inspection

From the repository root:

```bash
python scripts/registry.py list materials
python scripts/registry.py list detectors
python scripts/registry.py list cases
python scripts/registry.py show detector riegler_expanded
python scripts/registry.py expand-case riegler_exact_vs_expanded_validation
```

## Registered detectors

The first registry includes runnable definitions for the current reference three-gap staggered disk/fishing-line configurations, miniTRASGO, the Lippmann-like three-gap demonstration, Exact Riegler, and Expanded Riegler.

`dfh_rpc` and `mrpc_5gap_staggered_disk` are deliberately registered as **incomplete** rather than populated by guessed parameters. They can be listed and documented, but the resolver refuses to treat them as runnable until authoritative geometry/material data are added.

## Design rule

A detector should not contain irradiation rate, time integration horizon, scan values, or source-model choices. Those belong to a case.

Conversely, a case should not duplicate gap thicknesses, spacer positions, electrode dimensions, or material constants when those are properties of a detector. Cases select detector codenames and define the phase space to evaluate.

Sensitivity studies may eventually override material parameters deliberately, but such overrides should be explicit case parameters rather than silent mutations of the detector registry.
