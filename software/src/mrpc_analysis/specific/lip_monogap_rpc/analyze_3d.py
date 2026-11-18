#!/usr/bin/env python3
"""Write AMIDE volumes for the LIP monogap RPC 3D electrode study."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import sys

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[5]
SOURCE_ROOT = REPO_ROOT / "software" / "src"
EXPORTER_DIR = SOURCE_ROOT / "mrpc_analysis" / "specific" / "passive_hv_turn_on_direct"
sys.path.insert(0, str(SOURCE_ROOT))
sys.path.insert(0, str(EXPORTER_DIR))
from export_amide_3d import export_point

from mrpc_analysis.shared.geometry_mesh import plot_proposal_geometry_mesh
from mrpc_analysis.shared.derived_point import point_analysis_directory


def _load_scalar_map_plotter():
    """Reuse passive-HV proposal's shared 3D scalar-map renderer for this proposal."""
    path = EXPORTER_DIR / "analyze_3d.py"
    spec = importlib.util.spec_from_file_location("passive_hv_3d_analysis", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load shared 3D analysis renderer: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.PROPOSAL_TITLE = "LIP monogap RPC"
    return module._plot_3d_world


_plot_3d_world = _load_scalar_map_plotter()


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("usage: analyze_3d.py <proposal-run-directory>")
    run_dir = Path(sys.argv[1]).resolve()
    points_dir = run_dir / "points"
    if not points_dir.is_dir():
        raise FileNotFoundError(f"proposal run has no points directory: {run_dir}")
    point_dirs = sorted(path for path in points_dir.iterdir() if path.is_dir())
    if not point_dirs:
        raise FileNotFoundError(f"proposal run contains no fixed-experiment results: {run_dir}")
    output_dir = run_dir / "analysis"
    geometry_paths = plot_proposal_geometry_mesh(
        "lip_monogap_rpc", run_dir / "geometry_mesh"
    )
    for path in geometry_paths:
        print(path)
    for point_dir in point_dirs:
        manifest = json.loads(
            (point_dir / "manifest.json").read_text(encoding="utf-8")
        )
        execution = manifest["execution"]
        cfg = manifest["point"]["cfg"]
        with np.load(point_dir / "final_state.npz") as state:
            x_m = np.asarray(state["x_nodes_m"], dtype=float)
            y_m = np.asarray(state["y_nodes_m"], dtype=float)
            z_m = np.asarray(state["z_nodes_m"], dtype=float)
            conductivity = np.asarray(
                state["material_conductivity_S_m"], dtype=float
            )
            permittivity = np.asarray(
                state["material_permittivity_F_m"], dtype=float
            )
            potential = np.asarray(state["potential_V"], dtype=float).reshape(
                len(z_m), len(y_m), len(x_m)
            )
        with np.load(
            point_analysis_directory(point_dir) / "derived_state.npz"
        ) as state:
            field = np.asarray(state["element_E_magnitude_V_m"], dtype=float)

        setup_id = point_dir.name.rsplit("__p", 1)[0]
        setup_label = {
            "copper_electrodes": "Copper electrodes",
            "resistive_paint": "Resistive-paint electrodes",
            "paint_silver_frame": "Resistive paint with silver frame",
            "paint_silver_frame_cross": "Resistive paint with silver frame and cross",
        }.get(setup_id, setup_id.replace("_", " "))
        time_s = float(execution["end_time_s"])
        state_label = (
            "initialized state, zero solver steps"
            if int(execution.get("supersteps", 0)) == 0
            else "final stored state"
        )
        for path in _plot_3d_world(
            point_dir, output_dir, setup_label, x_m, y_m, z_m,
            conductivity, permittivity, potential, field, time_s, state_label, cfg,
        ):
            print(path)
        for path in export_point(
            point_dir,
            output_dir,
            proposal_title="LIP monogap RPC",
        ):
            print(path)
        print(output_dir / f"amide_3d_{point_dir.name}.json")


if __name__ == "__main__":
    main()
