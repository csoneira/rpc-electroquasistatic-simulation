import importlib.util
from pathlib import Path


def load_make_plots_module():
    script = Path(__file__).resolve().parents[2] / "free_scripts" / "make_plots.py"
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


def test_figures_for_cases_omits_unselected_case_outputs():
    module = load_make_plots_module()
    selected = set(module.FIGURE_FILES)

    low_r_only = module.figures_for_cases(selected, {"lowR_cos", "lowR_hi"})

    assert len(low_r_only) == 24
    assert "lowR_cos_local_field" in low_r_only
    assert "lowR_hi_local_field" in low_r_only
    assert "highR_cos_local_field" not in low_r_only
    assert "highR_high_mu_and_efficiency" not in low_r_only
    assert low_r_only & module.MESH_FIGURES == module.MESH_FIGURES
