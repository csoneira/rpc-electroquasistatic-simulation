from __future__ import annotations

import json
from copy import deepcopy
from itertools import product
from pathlib import Path
from typing import Any, Iterable

from .config import _deep_merge, load_config, with_overrides


class RegistryError(ValueError):
    """Raised when a material/detector/case registry is inconsistent."""


def default_registry_dir() -> Path:
    """Return the repository registry directory."""
    cwd_candidate = Path.cwd() / "configs" / "registry"
    if cwd_candidate.is_dir():
        return cwd_candidate
    return Path(__file__).resolve().parents[2] / "configs" / "registry"


class ProjectRegistry:
    """Resolve project materials, detectors, cases, and concrete run points.

    Terminology is intentionally strict:

    * material: reusable constitutive/material preset;
    * detector: geometry + electrodes + material references;
    * case: phase-space definition evaluated on one or more detectors;
    * run point: one Cartesian-product point of a case on one detector.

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

        points: list[dict[str, Any]] = []
        point_index = 0
        for detector_id in selected:
            detector = self.detector(detector_id, require_complete=require_complete)
            for values in combinations:
                parameters = deepcopy(fixed)
                parameters.update(dict(zip(axis_names, values)))
                points.append(
                    {
                        "case_id": case_id,
                        "detector_id": detector_id,
                        "point_index": point_index,
                        "parameters": parameters,
                        "source_model": deepcopy(case.get("source_model", {})),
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
