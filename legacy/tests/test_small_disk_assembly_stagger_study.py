from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "legacy" / "studies"))

from compare_small_disk_assembly_stagger import (
    build_pair,
    load_base_config,
    variant_config,
)
from mrpc_sim.geometry2d import spacer_centers_by_gap_mm


def test_small_stagger_moves_only_two_outer_gap_disks_by_quarter_diameter():
    base = load_base_config(ROOT / "configs/global/defaults/default.json", "constant_charge")
    aligned = variant_config(base, variant="aligned", offset_fraction=0.25)
    staggered = variant_config(base, variant="assembly_stagger", offset_fraction=0.25)
    center = 0.5 * float(base["geometry"]["domain_mm"])

    aligned_centers = spacer_centers_by_gap_mm(aligned, "aligned")
    staggered_centers = spacer_centers_by_gap_mm(staggered, "aligned")
    assert [values.tolist() for values in aligned_centers] == [[center], [center], [center]]
    assert [values.tolist() for values in staggered_centers] == [
        [center - 0.5],
        [center],
        [center + 0.5],
    ]

    for key in ("gap_mm", "glass_thickness_mm", "spacer_width_mm", "domain_mm"):
        assert aligned["geometry"][key] == staggered["geometry"][key]
    assert aligned["electrical"] == staggered["electrical"]
    assert aligned["rate_loading"] == staggered["rate_loading"]


def test_small_stagger_pair_uses_identical_mesh_and_canonical_models():
    base = load_base_config(ROOT / "configs/global/defaults/default.json", "constant_charge")
    base["geometry"]["domain_mm"] = 8.0
    base["geometry"]["stagger_offsets_mm"] = [0.0, -2.0, 2.0]
    base["temporal2d"]["mesh"].update(
        {
            "x_fine_dx_mm": 0.05,
            "x_medium_dx_mm": 0.2,
            "x_coarse_dx_mm": 1.0,
            "z_gap_dz_mm": 0.025,
            "z_glass_dz_mm": 0.07,
        }
    )
    simulations, _, shared_mesh = build_pair(
        base,
        case="lowR_hi",
        offset_fraction=0.25,
    )

    aligned = simulations["aligned"].model
    staggered = simulations["assembly_stagger"].model
    assert np.array_equal(aligned.x, shared_mesh[0])
    assert np.array_equal(staggered.x, shared_mesh[0])
    assert np.array_equal(aligned.z, staggered.z)
    assert not np.array_equal(aligned.epsr_elem, staggered.epsr_elem)
    assert aligned.cfg["study_geometry_variant"]["variant"] == "aligned"
    assert staggered.cfg["study_geometry_variant"]["variant"] == "assembly_stagger"
