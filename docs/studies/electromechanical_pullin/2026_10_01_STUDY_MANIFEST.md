# Manifest

- `README.md`: technical summary of the discussion, equations, results, assumptions, limitations, and reproduction instructions.
- `requirements.txt`: minimal Python dependencies.
- `scripts/01_linear_deflection_original_range.py`: first linear fixed-gap estimate over 1-10 mm pitch.
- `scripts/02_linear_deflection_expanded.py`: expanded linear map with the 125 µm-per-glass geometric-contact contour.
- `scripts/03_feedback_pullin_250um_300um.py`: nonlinear self-consistent feedback and pull-in calculation for 250 µm gap / 300 µm glass.
- `scripts/04_compare_two_geometries.py`: nonlinear maps for both 250 µm / 300 µm and 1 mm / 2 mm cases.
- `scripts/05_combine_figures_vertical.py`: vertically combines the two nonlinear maps.
- `scripts/run_all.py`: reproduces all calculations in sequence.
- `figures/`: all PNG figures generated in the conversation.
- `data/`: representative numerical values exported by the scripts.
- `ALL_CODE.md`: concatenated copy of every Python script for convenient code review.
