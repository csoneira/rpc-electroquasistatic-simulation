import importlib.util
from pathlib import Path


def load_make_plots_module():
    script = Path(__file__).parents[1] / "scripts" / "make_plots.py"
    spec = importlib.util.spec_from_file_location("make_plots", script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_promote_staged_figures_replaces_last_and_keeps_root_current(tmp_path):
    module = load_make_plots_module()
    outdir = tmp_path / "figures"
    outdir.mkdir()
    (outdir / "old.png").write_text("old")
    last = outdir / "LAST"
    last.mkdir()
    (last / "older.png").write_text("older")
    staging = outdir / ".NEXT"
    staging.mkdir()
    (staging / "new.png").write_text("new")

    module.promote_staged_figures(outdir, staging)

    assert (outdir / "new.png").read_text() == "new"
    assert not (outdir / "old.png").exists()
    assert (outdir / "LAST" / "old.png").read_text() == "old"
    assert not (outdir / "LAST" / "older.png").exists()
    assert not staging.exists()
