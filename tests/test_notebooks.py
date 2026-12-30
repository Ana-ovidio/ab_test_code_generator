"""The notebooks run from top to bottom in the quick profile and follow the ETL pattern."""
import os
from pathlib import Path

import nbformat
import pytest

NOTEBOOKS_DIR = Path(__file__).resolve().parents[1] / "notebooks"
NOTEBOOKS = sorted(NOTEBOOKS_DIR.rglob("*.ipynb"))
MONTE_CARLO = {"3_6_simulation_study": "tab_3_*.tex", "2_5_simulation_study": "tab_2_*.tex"}   # tables written


def source_of(path):
    return "\n".join(cell.source for cell in nbformat.read(path, as_version=4).cells if cell.cell_type == "code")


def test_one_notebook_per_section_of_chapter_3():
    names = [path.stem for path in (NOTEBOOKS_DIR / "chapter_3_experiment_sizing").glob("*.ipynb")]
    assert sorted(names) == ["3_0_procedure_overview", "3_1_power_significance_and_mde",
                             "3_2_power_in_state_space_model", "3_3_optimization_problem",
                             "3_4_sizing_with_known_graph", "3_5_sizing_with_unknown_graph", "3_6_simulation_study"]


def test_one_notebook_per_section_of_chapter_2():
    names = [path.stem for path in (NOTEBOOKS_DIR / "chapter_2_ab_tests_without_interference").glob("*.ipynb")]
    assert sorted(names) == ["2_0_motivating_example", "2_1_simple_ab_tests",
                             "2_2_trend_and_seasonality_in_the_metric",
                             "2_3_trend_and_seasonality_as_latent_variables", "2_4_time_varying_treatment_effect",
                             "2_5_simulation_study"]


@pytest.mark.parametrize("path", NOTEBOOKS, ids=lambda path: path.stem)
def test_notebook_follows_the_etl_pattern(path):
    source = source_of(path)
    steps = ["etl.extract(", "etl.transform(", "etl.validate(", "etl.load("]
    positions = [source.find(step) for step in steps]
    assert all(position >= 0 for position in positions) and positions == sorted(positions)
    assert "def " not in source and "class " not in source          # logic lives in src/, not in the notebook


def execute(path, output_root):
    from nbclient import NotebookClient
    os.environ.update(ABTEST_PROFILE="quick", ABTEST_OUTPUT_ROOT=str(output_root), MPLBACKEND="Agg")
    try:
        NotebookClient(nbformat.read(path, as_version=4), timeout=1800, kernel_name="python3",
                       resources={"metadata": {"path": str(path.parent)}}).execute()
    finally:
        for name in ("ABTEST_PROFILE", "ABTEST_OUTPUT_ROOT", "MPLBACKEND"):
            os.environ.pop(name, None)


@pytest.mark.parametrize("path", [p for p in NOTEBOOKS if p.stem not in MONTE_CARLO], ids=lambda path: path.stem)
def test_notebook_runs(path, tmp_path):
    execute(path, tmp_path)
    assert list(tmp_path.rglob("*_manifest.json"))


@pytest.mark.slow
@pytest.mark.parametrize("path", [p for p in NOTEBOOKS if p.stem in MONTE_CARLO], ids=lambda path: path.stem)
def test_monte_carlo_notebook_runs(path, tmp_path):
    execute(path, tmp_path)
    assert len(list(tmp_path.rglob(MONTE_CARLO[path.stem]))) == 3
