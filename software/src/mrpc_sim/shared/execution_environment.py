"""Runtime details stored alongside the simulation input digest."""
import platform
from pathlib import Path
import subprocess

import numpy
import scipy


def git_revision():
    root = Path(__file__).resolve().parents[4]
    if not (root / ".git").exists():
        return "unknown"
    try:
        return subprocess.check_output(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            text=True, stderr=subprocess.DEVNULL, timeout=5,
        ).strip() or "unknown"
    except (OSError, subprocess.SubprocessError):
        return "unknown"


def execution_environment(*, revision=None):
    return {
        "python": platform.python_version(),
        "numpy": numpy.__version__,
        "scipy": scipy.__version__,
        "platform": platform.platform(),
        "git_revision": git_revision() if revision is None else revision,
    }
