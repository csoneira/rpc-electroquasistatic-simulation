from __future__ import annotations

import pytest

from mrpc_sim.proposal.expansion import expand_scan, load_scan_catalog


CATALOG_PATH = "legacy/configs/parameter_scans.json"


@pytest.mark.parametrize(
    "numerical_axis",
    ("dt_max_s", "newton_tol", "mesh_dx_mm"),
)
def test_numerical_controls_cannot_be_phase_space_axes(numerical_axis):
    catalog = load_scan_catalog(CATALOG_PATH)
    catalog["scans"]["rate_test"]["axes"][numerical_axis] = [1.0]

    with pytest.raises(ValueError, match="unsupported"):
        expand_scan(catalog, "rate_test")
