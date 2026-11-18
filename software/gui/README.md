# MRPC proposal GUI

This optional Tkinter front end lives entirely under `software/gui/` and works
with proposal files under `configs/specific/proposals/`.

Launch it from the repository root:

```bash
python3 software/gui/mrpc_gui.py
```

Tkinter must be available in the Python installation. Matplotlib is already a
project dependency and is used by the geometry/mesh preview.

## PROPOSAL / SETUP

Choose a proposal, then an abstract experiment. The **PHYSICAL SETUP** and
**COMPUTATIONAL SETUP** tabs present labeled form controls; they do not expose a
text editor for proposal or setup JSON. Physical parameters are grouped into
**Geometry**, **Materials**, **Charge Closure**, **Irradiation**, and **HV and
Flux Program**. Computational parameters are grouped into mesh, solver and
time integration, stopping, and output settings.

Each parameter has a value control and a **Scan this parameter** checkbox.
Leave it unchecked to use one fixed value. Check it to define an axis using
minimum, maximum, and point count, or provide explicit choices for categorical
and irregular scans. Scheduled HV and flux events are edited in a dedicated
table with one row per event.

**Save proposal setup** stores fixed values and axes in the proposal and its
paired setup files. The GUI writes those configuration files only after an
explicit confirmation. A scan choice is represented as an axis in the selected
abstract experiment; the user does not need to edit `_variables` or understand
the JSON structure.

**Preview in GUI** resolves the selected abstract experiment using either the
middle value of every axis or a seeded random realization. It builds WORLD
geometry and mesh without assembling or advancing the EQS solver, then displays
the resulting plot in the tab. Preview images are written under
`software/gui/previews/`.

For ordinary 3D setups, the visualization opens on **Interactive 3D**; the
static montage of PNG views is the second tab. Use **Show mesh overlay** in the
interactive view when you want to inspect the mesh as well. Drag with the left
mouse button to rotate and use the mouse wheel to zoom. Static 3D previews draw
spacers behind the material layers so they appear embedded in the detector.
The interactive view uses a lightweight canvas renderer, so it does not require
Matplotlib's 3D toolkit. Standalone 2D setups continue to open on **PNG
preview**.

For a 2D setup defined as a slice through 3D geometry, the first tab is
**Interactive 3D + slice**. It shows the full 3D detector with the cut plane
marked and supports rotation and zoom. The next tab, **2D cut PNG**, shows the
geometry and materials in that cross-section by itself.

## SIMULATE and ANALYZE

SIMULATE resolves and simulates all fixed experiments in the selected proposal
using the repository's current orchestration entry point. It supports a result
ID, a stop-after-steps limit, and plan-only resolution. During simulation, a
progress bar reports the runner's overall progress across fixed experiments;
its estimate follows simulated time, not elapsed wall-clock time. ANALYZE calls
the existing analyzer on a saved results directory; it does not advance
physics.

Command output appears in the Activity panel. Config files are written only
after an explicit save confirmation; simulation and analysis actions also
require explicit confirmation where applicable.
