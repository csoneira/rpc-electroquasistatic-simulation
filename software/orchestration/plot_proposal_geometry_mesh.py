#!/usr/bin/env python3
"""Command-line entry point for proposal geometry and mesh preflight plots."""

from __future__ import annotations

from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "software" / "src"))

from mrpc_analysis.shared.geometry_mesh import main


if __name__ == "__main__":
    main()
