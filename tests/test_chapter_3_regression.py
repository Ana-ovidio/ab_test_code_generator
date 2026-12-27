"""Regression against the previous package (abssm, in dissertacao-agentes/): same numbers, tables and figures.

Keys and labels were translated, so results are compared by their numeric leaves, in order (conftest.leaves).
Tables and figures carry only text printed in the dissertation and must be identical byte by byte.
"""
import re

import pytest

from conftest import leaves, read_json

TABLES = {"tab_3_fronteira": "tab_3_2_frontier", "tab_3_3_erros_padrao_grafo": "tab_3_3_graph_standard_errors",
          "tab_3_restricoes_fronteira": "tab_3_4_constrained_frontier",
          "tab_3_restricoes_cenarios": "tab_3_5_constrained_scenarios", "tab_3_simulacao": "tab_3_6_simulation"}
FIGURES = {"fig_3_1_procedimento": "fig_3_1_procedure", "fig_3_poder_mde": "fig_3_2_power_mde",
           "fig_3_variancia": "fig_3_3_mde_by_sample", "fig_3_fronteira": "fig_3_4_frontier",
           "fig_3_5_algoritmo": "fig_3_5_algorithm", "fig_3_grafo_conhecido": "fig_3_6_known_graph",
           "fig_3_grafo_candidato": "fig_3_7_candidate_graph", "fig_3_restricoes": "fig_3_8_constraints",
           "fig_3_simulacao": "fig_3_9_simulation"}
DETERMINISTIC_TABLES = ("tab_3_fronteira", "tab_3_3_erros_padrao_grafo")
SIMULATION_FIGURES = ("fig_3_restricoes", "fig_3_simulacao")


def pdf_without_date(path):
    return re.sub(rb"/CreationDate \(.*?\)", b"", path.read_bytes())


def test_formula_plan_equals_previous_package(previous, previous_quick_parameters, planning):
    from abssm.parte3.simulacao import plano_das_formulas
    old = plano_das_formulas(previous_quick_parameters)
    assert leaves(old) == leaves(planning["plan"])


def test_text_checks_equal_previous_results(deterministic_outputs, previous_quick_results):
    root, _ = deterministic_outputs
    old = read_json(previous_quick_results / "parte3_conferencias.json")["conferencias"]
    files = sorted((root / "results" / "quick").glob("*/section_*_checks.json"))
    new = [c for file in files for c in read_json(file)["checks"] if c["reference"].startswith("dissertacao")]
    # the two deterministic checks of Section 3.6 belong to the simulation pipeline, which is not run here
    from src.modules.validators.chapter_3.text_checks import Section36Validator
    _, pipelines = deterministic_outputs
    context = pipelines["PowerAndMdeETL"].check_context()
    new += [c.as_record() for c in Section36Validator().validate(context).checks]

    def by_line_and_value(line, value):
        return (int(line.split(":")[1]), repr(leaves(value)))

    old_sorted = sorted((by_line_and_value(c["texto"], c["calculado"]), c["confere"]) for c in old)
    new_sorted = sorted((by_line_and_value(c["reference"], c["computed"]), c["passed"]) for c in new)
    assert len(old_sorted) == 64
    assert old_sorted == new_sorted


def test_every_text_check_passes(deterministic_outputs):
    _, pipelines = deterministic_outputs
    assert {name: etl.report.failed for name, etl in pipelines.items() if etl.report.failed} == {}


@pytest.mark.parametrize("old_name", DETERMINISTIC_TABLES)
def test_deterministic_tables_are_identical(deterministic_outputs, previous_quick_results, old_name):
    root, _ = deterministic_outputs
    new = root / "tables" / "quick" / "chapter_3" / f"{TABLES[old_name]}.tex"
    assert new.read_text() == (previous_quick_results / "tabelas" / f"{old_name}.tex").read_text()


@pytest.mark.parametrize("old_name", [name for name in FIGURES if name not in SIMULATION_FIGURES])
def test_deterministic_figures_are_identical(deterministic_outputs, previous_quick_results, old_name):
    root, _ = deterministic_outputs
    new = root / "figs" / "quick" / "chapter_3" / f"{FIGURES[old_name]}.pdf"
    assert pdf_without_date(new) == pdf_without_date(previous_quick_results / "figuras" / f"{old_name}.pdf")


@pytest.mark.slow
class TestSimulationStudy:
    def results(self, simulation_outputs, name):
        root, _ = simulation_outputs
        return read_json(root / "results" / "quick" / "chapter_3" / f"{name}.json")

    def test_comparison_equals_previous_results(self, simulation_outputs, previous_quick_results):
        old = read_json(previous_quick_results / "parte3_simulacao.json")
        new = self.results(simulation_outputs, "section_3_6_comparison")
        assert leaves(old["cenarios"]) == leaves(new["scenarios"])
        assert leaves(old["plano"]) == leaves(new["plan"])

    def test_constraints_equal_previous_results(self, simulation_outputs, previous_quick_results):
        old = read_json(previous_quick_results / "parte3_restricoes.json")
        new = self.results(simulation_outputs, "section_3_6_constraints")
        assert leaves(old["fronteira"]) == leaves(new["frontier"])
        assert leaves(old["cenarios"]) == leaves(new["scenarios"])

    @pytest.mark.parametrize("old_name, new_name", [("parte3_previsto", "section_3_6_predicted_power"),
                                                    ("parte3_resumos", "section_3_6_summaries")])
    def test_derived_results_equal_previous_results(self, simulation_outputs, previous_quick_results, old_name,
                                                    new_name):
        assert leaves(read_json(previous_quick_results / f"{old_name}.json")) == leaves(
            self.results(simulation_outputs, new_name))

    @pytest.mark.parametrize("old_name", [name for name in TABLES if name not in DETERMINISTIC_TABLES])
    def test_simulation_tables_are_identical(self, simulation_outputs, previous_quick_results, old_name):
        root, _ = simulation_outputs
        new = root / "tables" / "quick" / "chapter_3" / f"{TABLES[old_name]}.tex"
        assert new.read_text() == (previous_quick_results / "tabelas" / f"{old_name}.tex").read_text()

    @pytest.mark.parametrize("old_name", SIMULATION_FIGURES)
    def test_simulation_figures_are_identical(self, simulation_outputs, previous_quick_results, old_name):
        root, _ = simulation_outputs
        new = root / "figs" / "quick" / "chapter_3" / f"{FIGURES[old_name]}.pdf"
        assert pdf_without_date(new) == pdf_without_date(previous_quick_results / "figuras" / f"{old_name}.pdf")

    def test_validation_passes_and_partial_files_are_removed(self, simulation_outputs):
        root, etl = simulation_outputs
        assert etl.report.failed == []
        assert list((root / "results").rglob("*.partial.json")) == []

    def test_interrupted_run_resumes_with_the_same_numbers(self, simulation_outputs, tmp_path):
        """A partial file with one finished scenario is reused, and the final result does not change."""
        from src.modules.etl.chapter_3.simulation_study import SimulationStudyETL
        from src.modules.transformers.chapter_3.comparison_simulation import ComparisonSimulationTransformer
        from src.utils.parallel import ParallelMapper
        finished = self.results(simulation_outputs, "section_3_6_comparison")["scenarios"]
        etl = SimulationStudyETL(profile="quick", output_root=tmp_path)
        etl.extract()
        marked = dict(finished["constant_H0"], marker={"rate": 0.0, "se": 0.0, "reps": 1})
        etl.json_hook.write(etl._partial_path(etl.COMPARISON),
                            dict(signature=etl._signature(), scenarios={"constant_H0": marked}))
        with ParallelMapper(8) as mapper:
            resumed = etl._run_comparison(mapper, from_scratch=False)
        assert "marker" in resumed["scenarios"]["constant_H0"]            # reused, not recomputed
        del resumed["scenarios"]["constant_H0"]["marker"]
        assert leaves(resumed["scenarios"]) == leaves(finished)
        assert ComparisonSimulationTransformer.csv_lines(resumed["scenarios"])
