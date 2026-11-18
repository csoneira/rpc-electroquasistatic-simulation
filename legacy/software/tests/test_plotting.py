from copy import deepcopy

import numpy as np

from mrpc_analysis.shared.legacy_plotting import _mean_field_curve_values, _selected_case_labels
from mrpc_sim.shared.config import load_shared_default_config


def test_gas_only_field_curves_mask_every_spacer_footprint_for_mean():
    cfg = load_shared_default_config()
    x_mm = np.array([0.0, 22.5, 40.0, 57.5, 80.0])
    values = np.arange(len(x_mm), dtype=float)

    staggered = _mean_field_curve_values(x_mm, values, cfg, "staggered")
    aligned = _mean_field_curve_values(x_mm, values, cfg, "aligned")

    assert np.array_equal(np.isnan(staggered), [False, True, True, True, False])
    assert np.array_equal(np.isnan(aligned), [False, False, True, False, False])


def test_gas_only_field_curves_can_be_disabled():
    cfg = deepcopy(load_shared_default_config())
    cfg["plotting"]["gas_only_field_curves"] = False
    values = np.array([1.0, 2.0, 3.0])

    plotted = _mean_field_curve_values(
        np.array([22.5, 40.0, 57.5]), values, cfg, "staggered"
    )

    assert np.array_equal(plotted, values)


def test_plotting_cases_select_and_preserve_order():
    cfg = deepcopy(load_shared_default_config())
    cfg["plotting"]["cases"] = ["lowR_hi", "lowR_cos"]

    assert list(_selected_case_labels(cfg)) == ["lowR_hi", "lowR_cos"]
