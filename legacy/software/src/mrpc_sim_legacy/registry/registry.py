from __future__ import annotations

import json
from copy import deepcopy
from itertools import product
from pathlib import Path
from typing import Any, Iterable

from mrpc_sim.shared.config import _deep_merge, load_config, with_overrides


_BOLTZMANN_J_K = 1.380649e-23


class RegistryError(ValueError):
    """Raised when a material/detector/case registry is inconsistent."""


def default_registry_dir() -> Path:
    """Return the archived registry directory for legacy workflows."""
    cwd_candidate = Path.cwd() / "legacy" / "configs" / "registry"
    if cwd_candidate.is_dir():
        return cwd_candidate
    return Path(__file__).resolve().parents[5] / "legacy" / "configs" / "registry"


class ProjectRegistry:
    """Resolve project materials, detectors, cases, and concrete run points.

    Terminology is intentionally strict:

    * material: reusable constitutive/material preset;
    * detector: geometry + electrodes + material references;
    * case: phase-space definition evaluated on one or more detectors;
    * run point: one Cartesian-product point of a case on one detector.

    A case also owns the operating environment: gas mixture, internal/external
    pressure, temperature, sealing state, humidity, and gas flow when known.
    Environmental coordinates can be scanned independently through
    ``environment_axes`` without silently changing detector geometry/materials.

    Registry families may be split into fragments named ``*.materials.json``,
    ``*.detectors.json``, and ``*.cases.json``. This lets validation/application
    families live next to the canonical tables without turning the three main
    JSON files into monoliths. Duplicate codenames are rejected.
    """

    def __init__(self, registry_dir: str | Path | None = None):
        self.registry_dir = Path(registry_dir) if registry_dir is not None else default_registry_dir()
        self.materials = self._load_table("materials.json", "materials")
        self.detectors = self._load_table("detectors.json", "detectors")
        self.cases = self._load_table("cases.json", "cases")
        self.validate()

    @staticmethod
    def _read_table(path: Path, key: str) -> dict[str, Any]:
        with path.open("r", encoding="utf-8") as f:
            payload = json.load(f)
        if not isinstance(payload, dict) or not isinstance(payload.get(key), dict):
            raise RegistryError(f"{path} must contain an object named {key!r}")
        return payload[key]

    def _load_table(self, filename: str, key: str) -> dict[str, Any]:
        path = self.registry_dir / filename
        if not path.exists():
            raise RegistryError(f"Missing registry file: {path}")

        table = deepcopy(self._read_table(path, key))
        for fragment_path in sorted(self.registry_dir.glob(f"*.{key}.json")):
            fragment = self._read_table(fragment_path, key)
            duplicates = sorted(set(table).intersection(fragment))
            if duplicates:
                raise RegistryError(
                    f"Registry fragment {fragment_path} duplicates {key}: "
                    + ", ".join(duplicates)
                )
            table.update(deepcopy(fragment))
        return table

    @staticmethod
    def _is_number(value: Any) -> bool:
        return isinstance(value, (int, float)) and not isinstance(value, bool)

    @classmethod
    def _validate_gas_mixture(
        cls,
        case_id: str,
        mixture: Any,
        *,
        context: str,
    ) -> None:
        if not isinstance(mixture, dict):
            raise RegistryError(f"Case {case_id!r} {context}.gas_mixture must be an object")

        status = mixture.get("status", "specified")
        if status not in {"specified", "unspecified"}:
            raise RegistryError(
                f"Case {case_id!r} {context}.gas_mixture.status must be "
                "'specified' or 'unspecified'"
            )

        basis = mixture.get("basis")
        components = mixture.get("components", [])
        if not isinstance(components, list):
            raise RegistryError(
                f"Case {case_id!r} {context}.gas_mixture.components must be a list"
            )

        if status == "unspecified":
            if components:
                raise RegistryError(
                    f"Case {case_id!r} {context} has an unspecified gas mixture "
                    "but non-empty components"
                )
            return

        if basis not in {"volume_fraction", "mole_fraction"}:
            raise RegistryError(
                f"Case {case_id!r} {context}.gas_mixture.basis must be "
                "'volume_fraction' or 'mole_fraction' for a specified mixture"
            )
        if not components:
            raise RegistryError(
                f"Case {case_id!r} {context} specifies a gas mixture without components"
            )

        total = 0.0
        for component in components:
            if not isinstance(component, dict):
                raise RegistryError(
                    f"Case {case_id!r} {context} gas components must be objects"
                )
            species = component.get("species")
            fraction = component.get("fraction")
            if not isinstance(species, str) or not species.strip():
                raise RegistryError(
                    f"Case {case_id!r} {context} gas component requires a species name"
                )
            if not cls._is_number(fraction) or float(fraction) < 0.0:
                raise RegistryError(
                    f"Case {case_id!r} {context} gas fraction for {species!r} "
                    "must be non-negative"
                )
            total += float(fraction)

        if abs(total - 1.0) > 1e-6:
            raise RegistryError(
                f"Case {case_id!r} {context} gas fractions must sum to 1; got {total}"
            )

    @classmethod
    def _validate_environment(
        cls,
        case_id: str,
        environment: Any,
        *,
        context: str = "environment",
    ) -> None:
        if not isinstance(environment, dict):
            raise RegistryError(f"Case {case_id!r} {context} must be an object")

        if "gas_mixture" not in environment:
            raise RegistryError(f"Case {case_id!r} {context} must define gas_mixture")
        cls._validate_gas_mixture(
            case_id,
            environment["gas_mixture"],
            context=context,
        )

        for key in ("internal_pressure_mbar", "external_pressure_mbar"):
            value = environment.get(key)
            if value is not None and (
                not cls._is_number(value) or float(value) < 0.0
            ):
                raise RegistryError(
                    f"Case {case_id!r} {context}.{key} must be non-negative or null"
                )

        temperature = environment.get("temperature_K")
        if temperature is not None and (
            not cls._is_number(temperature) or float(temperature) <= 0.0
        ):
            raise RegistryError(
                f"Case {case_id!r} {context}.temperature_K must be positive or null"
            )

        sealed = environment.get("sealed")
        if sealed is not None and not isinstance(sealed, bool):
            raise RegistryError(
                f"Case {case_id!r} {context}.sealed must be boolean or null"
            )

        humidity = environment.get("relative_humidity_percent")
        if humidity is not None and (
            not cls._is_number(humidity)
            or not 0.0 <= float(humidity) <= 100.0
        ):
            raise RegistryError(
                f"Case {case_id!r} {context}.relative_humidity_percent must be "
                "between 0 and 100 or null"
            )

        flow = environment.get("gas_flow_rate_sccm")
        if flow is not None and (
            not cls._is_number(flow) or float(flow) < 0.0
        ):
            raise RegistryError(
                f"Case {case_id!r} {context}.gas_flow_rate_sccm must be "
                "non-negative or null"
            )

    @staticmethod
    def _mixture_signature(mixture: dict[str, Any]) -> tuple[Any, ...] | None:
        if mixture.get("status", "specified") != "specified":
            return None
        components = tuple(
            sorted(
                (str(c["species"]), round(float(c["fraction"]), 12))
                for c in mixture.get("components", [])
            )
        )
        return (mixture.get("basis"), components)

    @classmethod
    def _validate_source_environment_compatibility(
        cls,
        case_id: str,
        environment: dict[str, Any],
        source_model: dict[str, Any],
    ) -> None:
        reference = source_model.get("reference_environment")
        applicability = source_model.get("applicability", {})
        if reference is None:
            return
        if not isinstance(reference, dict):
            raise RegistryError(
                f"Case {case_id!r} source_model.reference_environment must be an object"
            )

        if "gas_mixture" in reference:
            cls._validate_gas_mixture(
                case_id,
                reference["gas_mixture"],
                context="source_model.reference_environment",
            )

        ref_pressure = reference.get("pressure_mbar")
        if ref_pressure is not None and (
            not cls._is_number(ref_pressure) or float(ref_pressure) <= 0.0
        ):
            raise RegistryError(
                f"Case {case_id!r} source reference pressure must be positive"
            )
        ref_temperature = reference.get("temperature_K")
        if ref_temperature is not None and (
            not cls._is_number(ref_temperature) or float(ref_temperature) <= 0.0
        ):
            raise RegistryError(
                f"Case {case_id!r} source reference temperature must be positive"
            )

        mixture_policy = applicability.get("gas_mixture_policy")
        if mixture_policy == "same_as_reference_required_for_quantitative_use":
            target_sig = cls._mixture_signature(environment["gas_mixture"])
            reference_sig = cls._mixture_signature(reference.get("gas_mixture", {}))
            if target_sig is None or reference_sig is None:
                raise RegistryError(
                    f"Case {case_id!r} uses a source model that requires an explicit "
                    "matching gas mixture"
                )
            if target_sig != reference_sig:
                raise RegistryError(
                    f"Case {case_id!r} gas mixture is outside the declared source-model "
                    "applicability domain"
                )

        temperature_scaling = applicability.get("temperature_scaling")
        target_temperature = environment.get("temperature_K")
        if (
            temperature_scaling == "not_implemented"
            and ref_temperature is not None
            and target_temperature is not None
            and abs(float(ref_temperature) - float(target_temperature)) > 1e-9
        ):
            raise RegistryError(
                f"Case {case_id!r} changes temperature relative to its source model, "
                "but temperature scaling is not implemented"
            )

    @classmethod
    def _resolved_environment(cls, environment: dict[str, Any]) -> dict[str, Any]:
        resolved = deepcopy(environment)
        derived = deepcopy(resolved.get("derived", {}))

        p_internal = resolved.get("internal_pressure_mbar")
        p_external = resolved.get("external_pressure_mbar")
        temperature = resolved.get("temperature_K")

        derived["pressure_difference_mbar"] = (
            float(p_internal) - float(p_external)
            if p_internal is not None and p_external is not None
            else None
        )
        derived["ideal_gas_number_density_m3"] = (
            float(p_internal) * 100.0 / (_BOLTZMANN_J_K * float(temperature))
            if p_internal is not None
            and temperature is not None
            and float(temperature) > 0.0
            else None
        )
        resolved["derived"] = derived
        return resolved

    @classmethod
    def _resolved_source_model(
        cls,
        case_id: str,
        source_model: dict[str, Any],
        environment: dict[str, Any],
    ) -> dict[str, Any]:
        resolved = deepcopy(source_model)
        bindings = resolved.get("environment_bindings", {})
        if not isinstance(bindings, dict):
            raise RegistryError(
                f"Case {case_id!r} source_model.environment_bindings must be an object"
            )
        for target_key, environment_key in bindings.items():
            if not isinstance(target_key, str) or not isinstance(environment_key, str):
                raise RegistryError(
                    f"Case {case_id!r} source-model environment bindings must map strings"
                )
            if environment_key not in environment:
                raise RegistryError(
                    f"Case {case_id!r} source-model binding references unknown "
                    f"environment field {environment_key!r}"
                )
            value = environment[environment_key]
            if value is not None:
                resolved[target_key] = deepcopy(value)

        reference = resolved.get("reference_environment", {})
        applicability = resolved.get("applicability", {})
        if (
            isinstance(reference, dict)
            and isinstance(applicability, dict)
            and applicability.get("pressure_scaling")
            == "equal_reduced_field_E_over_p_at_fixed_temperature"
        ):
            ref_pressure = reference.get("pressure_mbar")
            target_pressure = environment.get("internal_pressure_mbar")
            if ref_pressure is not None and target_pressure not in {None, 0}:
                derived = deepcopy(resolved.get("derived", {}))
                derived["reference_field_from_target_field_scale"] = (
                    float(ref_pressure) / float(target_pressure)
                )
                resolved["derived"] = derived

        cls._validate_source_environment_compatibility(
            case_id,
            environment,
            resolved,
        )
        return resolved

    def validate(self) -> None:
        for detector_id, detector in self.detectors.items():
            status = detector.get("status", "ready")
            if status not in {"ready", "incomplete"}:
                raise RegistryError(f"Detector {detector_id!r} has invalid status {status!r}")
            refs = detector.get("materials", {})
            if not isinstance(refs, dict):
                raise RegistryError(f"Detector {detector_id!r} materials must be an object")
            for role, material_id in refs.items():
                if material_id not in self.materials:
                    raise RegistryError(
                        f"Detector {detector_id!r} role {role!r} references "
                        f"unknown material {material_id!r}"
                    )
            legacy = detector.get("legacy_config_file")
            if legacy is not None and not (self.registry_dir / legacy).resolve().exists():
                raise RegistryError(
                    f"Detector {detector_id!r} references missing legacy config {legacy!r}"
                )

        for material_id, material in self.materials.items():
            if material.get("kind") == "material_family":
                for member in material.get("members", []):
                    if member not in self.materials:
                        raise RegistryError(
                            f"Material family {material_id!r} references unknown member {member!r}"
                        )

        for case_id, case in self.cases.items():
            detector_ids = self._case_detector_ids(case)
            if not detector_ids:
                raise RegistryError(f"Case {case_id!r} has no detector reference")
            for detector_id in detector_ids:
                if detector_id not in self.detectors:
                    raise RegistryError(
                        f"Case {case_id!r} references unknown detector {detector_id!r}"
                    )
            axes = case.get("axes", {})
            if not isinstance(axes, dict):
                raise RegistryError(f"Case {case_id!r} axes must be an object")
            for name, values in axes.items():
                if not isinstance(values, list) or not values:
                    raise RegistryError(
                        f"Case {case_id!r} axis {name!r} must be a non-empty list"
                    )

            if "environment" not in case:
                raise RegistryError(
                    f"Case {case_id!r} must define an environment object; use explicit "
                    "null values when conditions are unknown"
                )
            environment = case["environment"]
            self._validate_environment(case_id, environment)

            environment_axes = case.get("environment_axes", {})
            if not isinstance(environment_axes, dict):
                raise RegistryError(
                    f"Case {case_id!r} environment_axes must be an object"
                )
            for name, values in environment_axes.items():
                if name not in environment:
                    raise RegistryError(
                        f"Case {case_id!r} environment axis {name!r} has no base field"
                    )
                if not isinstance(values, list) or not values:
                    raise RegistryError(
                        f"Case {case_id!r} environment axis {name!r} must be a non-empty list"
                    )
                for value in values:
                    trial = deepcopy(environment)
                    trial[name] = deepcopy(value)
                    self._validate_environment(
                        case_id,
                        trial,
                        context=f"environment_axes[{name!r}]",
                    )
                    self._validate_source_environment_compatibility(
                        case_id,
                        trial,
                        case.get("source_model", {}),
                    )

            self._validate_source_environment_compatibility(
                case_id,
                environment,
                case.get("source_model", {}),
            )

    @staticmethod
    def _case_detector_ids(case: dict[str, Any]) -> list[str]:
        single = case.get("detector")
        many = case.get("detectors")
        if single is not None and many is not None:
            raise RegistryError("A case may define either 'detector' or 'detectors', not both")
        if single is not None:
            return [str(single)]
        if many is None:
            return []
        return [str(v) for v in many]

    def material(self, material_id: str) -> dict[str, Any]:
        try:
            material = deepcopy(self.materials[material_id])
        except KeyError as exc:
            raise RegistryError(f"Unknown material {material_id!r}") from exc
        if material.get("kind") == "material_family":
            material["resolved_members"] = {
                member: self.material(member) for member in material.get("members", [])
            }
        material["material_id"] = material_id
        return material

    def detector(self, detector_id: str, *, require_complete: bool = True) -> dict[str, Any]:
        try:
            detector = deepcopy(self.detectors[detector_id])
        except KeyError as exc:
            raise RegistryError(f"Unknown detector {detector_id!r}") from exc

        if require_complete and detector.get("status", "ready") != "ready":
            missing = detector.get("missing", [])
            suffix = f"; missing: {', '.join(missing)}" if missing else ""
            raise RegistryError(f"Detector {detector_id!r} is incomplete{suffix}")

        detector["detector_id"] = detector_id
        detector["resolved_materials"] = {
            role: self.material(material_id)
            for role, material_id in detector.get("materials", {}).items()
        }
        return detector

    def case(self, case_id: str) -> dict[str, Any]:
        try:
            case = deepcopy(self.cases[case_id])
        except KeyError as exc:
            raise RegistryError(f"Unknown case {case_id!r}") from exc
        case["case_id"] = case_id
        case["detector_ids"] = self._case_detector_ids(case)
        return case

    def resolve_case(
        self,
        case_id: str,
        detector_id: str | None = None,
        *,
        require_complete: bool = True,
    ) -> dict[str, Any]:
        case = self.case(case_id)
        allowed = case["detector_ids"]
        if detector_id is None:
            if len(allowed) != 1:
                raise RegistryError(
                    f"Case {case_id!r} references {len(allowed)} detectors; "
                    "choose detector_id explicitly"
                )
            detector_id = allowed[0]
        if detector_id not in allowed:
            raise RegistryError(
                f"Detector {detector_id!r} is not part of case {case_id!r}: {allowed}"
            )
        return {
            "case_id": case_id,
            "detector_id": detector_id,
            "case": case,
            "detector": self.detector(detector_id, require_complete=require_complete),
        }

    def expand_case(
        self,
        case_id: str,
        detector_ids: Iterable[str] | None = None,
        *,
        require_complete: bool = True,
    ) -> list[dict[str, Any]]:
        """Expand a case into deterministic detector x phase-space run points."""
        case = self.case(case_id)
        allowed = case["detector_ids"]
        selected = allowed if detector_ids is None else [str(v) for v in detector_ids]
        unknown = [d for d in selected if d not in allowed]
        if unknown:
            raise RegistryError(
                f"Case {case_id!r} does not contain detector(s): {', '.join(unknown)}"
            )

        axes = case.get("axes", {})
        axis_names = list(axes)
        combinations = list(product(*(axes[name] for name in axis_names))) if axis_names else [()]
        fixed = deepcopy(case.get("fixed", {}))

        environment_base = deepcopy(case["environment"])
        environment_axes = case.get("environment_axes", {})
        environment_axis_names = list(environment_axes)
        environment_combinations = (
            list(product(*(environment_axes[name] for name in environment_axis_names)))
            if environment_axis_names
            else [()]
        )

        points: list[dict[str, Any]] = []
        point_index = 0
        for detector_id in selected:
            detector = self.detector(detector_id, require_complete=require_complete)
            for values in combinations:
                parameters = deepcopy(fixed)
                parameters.update(dict(zip(axis_names, values)))
                for environment_values in environment_combinations:
                    environment = deepcopy(environment_base)
                    environment.update(
                        dict(zip(environment_axis_names, environment_values))
                    )
                    self._validate_environment(case_id, environment)
                    environment = self._resolved_environment(environment)
                    source_model = self._resolved_source_model(
                        case_id,
                        case.get("source_model", {}),
                        environment,
                    )
                    points.append(
                        {
                            "case_id": case_id,
                            "detector_id": detector_id,
                            "point_index": point_index,
                            "parameters": deepcopy(parameters),
                            "environment": environment,
                            "source_model": source_model,
                            "solver": deepcopy(case.get("solver", {})),
                            "detector": detector,
                        }
                    )
                    point_index += 1
        return points

    def materialize_detector_config(self, detector_id: str) -> dict[str, Any]:
        """Return the current legacy solver config for a compatible detector."""
        detector = self.detector(detector_id)
        rel = detector.get("legacy_config_file")
        if rel is None:
            raise RegistryError(
                f"Detector {detector_id!r} uses backend {detector.get('backend')!r} "
                "and has no legacy config bridge"
            )
        cfg = load_config((self.registry_dir / rel).resolve())
        overrides = detector.get("legacy_overrides", {})
        if overrides:
            cfg = _deep_merge(cfg, overrides)
        return cfg

    def materialize_case_point_config(self, point: dict[str, Any]) -> dict[str, Any]:
        """Apply optional case parameter bindings to a legacy detector config."""
        case_id = str(point["case_id"])
        detector_id = str(point["detector_id"])
        case = self.case(case_id)
        cfg = self.materialize_detector_config(detector_id)
        bindings = case.get("config_bindings", {})
        overrides: dict[str, Any] = {}
        for parameter, dotted_path in bindings.items():
            if parameter in point.get("parameters", {}):
                overrides[str(dotted_path)] = point["parameters"][parameter]
        if overrides:
            cfg = with_overrides(cfg, **overrides)
        return cfg


def load_project_registry(registry_dir: str | Path | None = None) -> ProjectRegistry:
    return ProjectRegistry(registry_dir)
