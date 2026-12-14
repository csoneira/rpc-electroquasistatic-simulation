from __future__ import annotations

from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "legacy" / "free_scripts"))

from microgap_local import (
    MicrogapSpec,
    centerline_microgap_statistics,
    series_center_estimate_E_V_m,
    solve_fishing_line_microgap,
)


def test_microgap_spec_geometry_and_series_estimate():
    spec = MicrogapSpec()
    assert np.isclose(spec.spacer_diameter_m, 225e-6)
    assert np.isclose(spec.nominal_field_V_m, 12e6)
    estimate = series_center_estimate_E_V_m(spec)
    assert estimate > 2.5 * spec.nominal_field_V_m


def test_microgap_solver_recovers_boundary_potentials_and_enhancement():
    spec = MicrogapSpec(mesh_step_m=5e-6)
    sol = solve_fishing_line_microgap(spec)
    V = np.asarray(sol["V_V"])
    assert np.allclose(V[0], 0.0)
    assert np.allclose(V[-1], spec.voltage_V)
    stats = centerline_microgap_statistics(sol, spec)
    assert stats["mean_E_over_E0"] > 2.0


def test_zero_microgap_represents_full_contact_fishing_line():
    spec = MicrogapSpec(microgap_m=0.0, mesh_step_m=5e-6)
    assert np.isclose(spec.spacer_diameter_m, spec.gap_m)
    sol = solve_fishing_line_microgap(spec)
    V = np.asarray(sol["V_V"])
    assert np.allclose(V[0], 0.0)
    assert np.allclose(V[-1], spec.voltage_V)
    assert np.asarray(sol["spacer_mask"]).any()
