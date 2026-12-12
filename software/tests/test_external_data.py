from __future__ import annotations

import json

import numpy as np
import pytest

from mrpc_analysis.shared.external_data import (
    DatasetFormatError,
    load_experimental_dataset,
    load_reference_dataset,
    repository_data_root,
)


def _write_source(tmp_path, classification: str, *, malformed: bool = False):
    literature_category = "measurements" if classification == "experimental" else "simulations"
    source = tmp_path / literature_category / "paper_2024"
    source.mkdir(parents=True)
    (source / "curve.csv").write_text(
        "condition,field_kV_cm,value\nA,90.0,1.25\nB,100.0,2.5\n",
        encoding="utf-8",
    )
    columns = {
        "condition": {"quantity": "operating condition", "unit": "1"},
        "field_kV_cm": {"quantity": "field", "unit": "kV/cm"},
        "value": {"quantity": "observable", "unit": "pC"},
    }
    if malformed:
        columns["missing"] = {"quantity": "missing", "unit": "1"}
    (source / "metadata.json").write_text(
        json.dumps(
            {
                "classification": classification,
                "citation": "Example publication",
                "datasets": {
                    "curve": {
                        "file": "curve.csv",
                        "figure": "Fig. 1",
                        "string_columns": ["condition"],
                        "columns": columns,
                    }
                },
            }
        ),
        encoding="utf-8",
    )


def test_load_experimental_dataset_preserves_values_units_and_provenance(tmp_path):
    _write_source(tmp_path, "experimental")
    dataset = load_experimental_dataset("paper_2024", "curve", data_root=tmp_path)

    assert dataset.classification == "experimental"
    assert dataset.data["condition"].tolist() == ["A", "B"]
    assert dataset.data["field_kV_cm"].tolist() == [90.0, 100.0]
    assert dataset.metadata["citation"] == "Example publication"
    assert dataset.metadata["columns"]["value"]["unit"] == "pC"


def test_load_reference_dataset_uses_separate_namespace(tmp_path):
    _write_source(tmp_path, "reference")
    dataset = load_reference_dataset("paper_2024", "curve", data_root=tmp_path)
    assert dataset.classification == "reference"

    with pytest.raises(FileNotFoundError):
        load_experimental_dataset("paper_2024", "curve", data_root=tmp_path)


def test_explicit_external_data_root_for_installed_layout(tmp_path, monkeypatch):
    _write_source(tmp_path, "experimental")
    monkeypatch.setenv("MRPC_DATA_ROOT", str(tmp_path))
    assert repository_data_root() == tmp_path.resolve()
    assert load_experimental_dataset("paper_2024", "curve").data["value"].tolist() == [1.25, 2.5]
    monkeypatch.setenv("MRPC_DATA_ROOT", str(tmp_path / "absent"))
    with pytest.raises(FileNotFoundError, match="MRPC_DATA_ROOT"):
        repository_data_root()


def test_external_dataset_loader_rejects_missing_declared_column(tmp_path):
    _write_source(tmp_path, "experimental", malformed=True)
    with pytest.raises(DatasetFormatError, match="missing columns"):
        load_experimental_dataset("paper_2024", "curve", data_root=tmp_path)


@pytest.mark.parametrize("component", ["../paper", "paper/curve", "", "."])
def test_external_dataset_loader_rejects_path_traversal(tmp_path, component):
    with pytest.raises(ValueError):
        load_experimental_dataset(component, "curve", data_root=tmp_path)


def test_repository_abbrescia_dataset_preserves_raw_digitized_values():
    dataset = load_experimental_dataset("abbrescia_et_al_2024_epjc_84_300", "fig14_gamma_rate_vs_dose")
    assert dataset.metadata["doi"] == "10.1140/epjc/s10052-024-12545-8"
    np.testing.assert_allclose(
        dataset.data["dose_uGy_h"],
        [510.2040816326532, 1033.1632653061226, 1632.6530612244899, 2069.515306122449],
        rtol=0.0,
        atol=5e-13,
    )
    np.testing.assert_allclose(
        dataset.data["gamma_cluster_rate_Hz_cm2"],
        [71.80591805289168, 133.6003584792926, 207.74503946416826, 267.97211565673985],
        rtol=0.0,
        atol=5e-14,
    )


def test_repository_mondal_datasets_preserve_external_values_and_caveat():
    settings = load_experimental_dataset("mondal_et_al_2022_nima_1025_166042", "photon_flux_settings")
    assert settings.metadata["doi"] == "10.1016/j.nima.2021.166042"
    assert "inferred ordered pairing" in settings.metadata["caveat"]
    np.testing.assert_array_equal(
        settings.data["photon_flux_kHz_cm2"].to_numpy(dtype=float),
        [18.0, 40.0, 59.0, 87.0, 128.0, 187.0, 275.0, 403.0],
    )

    anchor = load_experimental_dataset("mondal_et_al_2022_nima_1025_166042", "independent_current_anchor")
    np.testing.assert_array_equal(
        anchor.data[["hv_V", "photon_flux_kHz_cm2", "current_density_nA_cm2"]].to_numpy(dtype=float),
        [[9900.0, 403.0, 16.7]],
    )


def test_repository_riegler_reference_points_are_analysis_evidence():
    dataset = load_reference_dataset("lippmann_riegler_kalweit_2006_npbps_158_127", "fig3b_reference_points")
    assert dataset.metadata["doi"] == "10.1016/j.nuclphysbps.2006.07.037"
    assert dataset.data["series"].tolist() == [
        "constant_q",
        "constant_q",
        "constant_q",
        "constant_q",
        "field_dependent_q",
        "field_dependent_q",
        "field_dependent_q",
        "field_dependent_q",
        "field_dependent_q",
        "field_dependent_q",
        "field_dependent_q",
    ]
    np.testing.assert_array_equal(
        dataset.data["flux_Hz_cm2"].to_numpy(dtype=float),
        [20.0, 100.0, 200.0, 300.0, 20.0, 100.0, 200.0, 300.0, 400.0, 500.0, 600.0],
    )

    legacy = load_reference_dataset("lippmann_riegler_kalweit_2006_npbps_158_127", "fig3b_legacy_digitization")
    assert "not consumed" in legacy.metadata["caveat"]
