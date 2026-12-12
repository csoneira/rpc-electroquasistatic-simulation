"""Reject ambiguous declarations before simulation or external-data use."""

import json

import numpy as np
import pytest

from mrpc_analysis.shared.external_data import DatasetFormatError, load_experimental_dataset
from mrpc_sim.shared.config import load_config
from mrpc_sim.shared.run_contracts import WallClockStop
from mrpc_sim.proposal.expansion import load_proposal_catalog
from mrpc_sim.proposal.plan import stop_policy_from_definition


@pytest.mark.parametrize("content", ['{"x": 1, "x": 2}', '{"x": NaN}', '{"x": 1e999}', '[]'])
def test_config_rejects_ambiguous_or_invalid_root(tmp_path, content):
    path = tmp_path / "setup.json"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(ValueError):
        load_config(path)


@pytest.mark.parametrize("content", ['{"status":"draft","status":"active"}',
                                      '{"version": Infinity}', '[]'])
def test_proposal_rejects_ambiguous_or_invalid_root(tmp_path, content):
    proposal = tmp_path / "study" / "proposal.json"
    proposal.parent.mkdir()
    proposal.write_text(content, encoding="utf-8")
    with pytest.raises(ValueError):
        load_proposal_catalog(tmp_path)


@pytest.mark.parametrize("kwargs", [{"max_wall_time_s": True},
                                      {"max_wall_time_s": 1, "target_policy": "bad"}])
def test_wall_clock_rejects_invalid_policy_and_boolean_time(kwargs):
    with pytest.raises(ValueError):
        WallClockStop(**kwargs)


@pytest.mark.parametrize("definition", [
    {"end_time_s": True},
    {"stop": {"mode": "wall_clock", "max_wall_time_s": True}},
    {"stop": {"mode": "equilibrium", "residual_inf_A": True}},
])
def test_stop_definition_rejects_boolean_numbers(definition):
    with pytest.raises(ValueError, match="must be numeric"):
        stop_policy_from_definition(definition)


def _dataset(tmp_path, csv_text, *, allow_missing=False):
    source = tmp_path / "measurements" / "paper"
    source.mkdir(parents=True)
    (source / "values.csv").write_text(csv_text, encoding="utf-8")
    (source / "metadata.json").write_text(json.dumps({
        "classification": "experimental", "datasets": {"curve": {
            "file": "values.csv", "string_columns": ["label"],
            "columns": {"x": {"allow_missing": allow_missing}, "label": {}}
        }}}), encoding="utf-8")
    return source


def test_duplicate_csv_header_rejected_before_pandas_mangling(tmp_path):
    _dataset(tmp_path, "x,x,label\n1,2,A\n")
    with pytest.raises(DatasetFormatError, match="duplicate columns"):
        load_experimental_dataset("paper", "curve", data_root=tmp_path)


def test_missing_numeric_is_normalized_and_bad_token_refused(tmp_path):
    source = _dataset(tmp_path, "x,label\n,A\n2,B\n", allow_missing=True)
    loaded = load_experimental_dataset("paper", "curve", data_root=tmp_path)
    assert loaded.data["x"].dtype.kind == "f"
    assert np.isnan(loaded.data["x"].iloc[0])
    assert loaded.data["label"].tolist() == ["A", "B"]
    (source / "values.csv").write_text("x,label\nbogus,A\n", encoding="utf-8")
    with pytest.raises(DatasetFormatError, match="invalid numeric"):
        load_experimental_dataset("paper", "curve", data_root=tmp_path)
    (source / "values.csv").write_text("x,label\nNA,A\n", encoding="utf-8")
    with pytest.raises(DatasetFormatError, match="invalid numeric"):
        load_experimental_dataset("paper", "curve", data_root=tmp_path)


@pytest.mark.parametrize("metadata", ['{"classification":"experimental","classification":"bad"}',
                                      '{"datasets": NaN}', '[]'])
def test_external_metadata_rejects_ambiguous_or_invalid_root(tmp_path, metadata):
    source = _dataset(tmp_path, "x,label\n1,A\n")
    (source / "metadata.json").write_text(metadata, encoding="utf-8")
    with pytest.raises(DatasetFormatError):
        load_experimental_dataset("paper", "curve", data_root=tmp_path)


@pytest.mark.parametrize("csv_text", ["x,label\n1,2,A\n", "x,label\n1,A\n2\n",
                                      "x,label\n1,A\n2,B,C\n"])
def test_scientific_csv_rejects_ragged_rows(tmp_path, csv_text):
    _dataset(tmp_path, csv_text, allow_missing=True)
    with pytest.raises(DatasetFormatError, match="invalid row width"):
        load_experimental_dataset("paper", "curve", data_root=tmp_path)


def test_scientific_csv_rejects_boolean_numeric_column(tmp_path):
    _dataset(tmp_path, "x,label\nTrue,A\nFalse,B\n")
    with pytest.raises(DatasetFormatError, match="invalid numeric"):
        load_experimental_dataset("paper", "curve", data_root=tmp_path)


def test_scientific_csv_preserves_quoted_fields_and_blank_cells(tmp_path):
    _dataset(tmp_path, 'x,label\n1,"A,B"\n\n,"C"\n', allow_missing=True)
    loaded = load_experimental_dataset("paper", "curve", data_root=tmp_path)
    assert loaded.data["label"].tolist() == ["A,B", "C"]
    assert loaded.data["x"].iloc[0] == 1.
    assert np.isnan(loaded.data["x"].iloc[1])
