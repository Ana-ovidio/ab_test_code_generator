"""Regression of the reports of Section 2.5 against the previous package (abssm), with the saved results.

Tables are compared byte by byte, figures by the bytes of the PDF except the creation date, and the numbers of
the text by their computed values and by whether they match.
"""
import math
import re

import pytest

from conftest import PREVIOUS_REPOSITORY, leaves

OLD_FILES = {"daily": "estimativas_diarias_cap1.csv", "replicas": "monte_carlo_cap1.csv",
             "check": "checagem_inicios_cap1.csv", "sensitivity": "monte_carlo_descarte8_cap1.csv"}
OLD_TABLE_FILES = {"2.6": "tab_2_6_mc_constante.tex", "2.7": "tab_2_7_mc_tau30.tex", "2.8": "tab_2_8_mc_taubar.tex"}


def pdf_without_date(path):
    return re.sub(rb"/CreationDate \(.*?\)", b"", path.read_bytes())


def same_number(a, b):
    if a is None or b is None or (isinstance(b, float) and math.isnan(b)):
        return a is None and (b is None or math.isnan(b))
    return a == b


@pytest.fixture(scope="module")
def parameters():
    from src.modules.extractors.chapter_2.study_parameters import StudyParametersExtractor
    return StudyParametersExtractor().extract(profile="full")


@pytest.fixture(scope="module")
def results(parameters):
    from src.modules.extractors.chapter_2.study_results import StudyResultsExtractor
    return StudyResultsExtractor().extract(parameters, source="saved")


@pytest.fixture(scope="module")
def old_parameters(previous):
    from abssm.parte1.parametros import carrega_parametros
    return carrega_parametros("completo")


@pytest.fixture(scope="module")
def old_tables(previous):
    from abssm.infra.tabular import le_csv
    folder = PREVIOUS_REPOSITORY / "legado" / "parte1"
    if not folder.exists():
        pytest.skip("saved results of the previous repository not present")
    return {block: le_csv(folder / name) for block, name in OLD_FILES.items()}


def test_saved_files_are_copies_of_the_original_results(results):
    folder = PREVIOUS_REPOSITORY / "legado" / "parte1"
    if not folder.exists():
        pytest.skip("saved results of the previous repository not present")
    for block, path in results.paths.items():
        assert path.read_bytes() == (folder / OLD_FILES[block]).read_bytes()
    assert results.source == "saved" and results.comparable


def test_saved_source_requires_the_full_profile():
    from src.hooks.toml_hook import ConfigurationError
    from src.modules.extractors.chapter_2.study_parameters import StudyParametersExtractor
    from src.modules.extractors.chapter_2.study_results import StudyResultsExtractor
    quick = StudyParametersExtractor().extract(profile="quick")
    with pytest.raises(ConfigurationError):
        StudyResultsExtractor.paths(quick, "saved")
    assert not StudyResultsExtractor.is_comparable(quick, "simulation")


def test_tables_are_identical(results, parameters, old_tables, old_parameters):
    from abssm.parte1 import tabelas
    from src.modules.transformers.chapter_2.simulation_tables import (ConstantEffectTable, LastDayEffectTable,
                                                                      LongRunEffectTable)
    table, old = results.tables["replicas"], old_tables["replicas"]
    reps = old_parameters.repeticoes.repeticoes_dinamicas
    expected = {"2.6": tabelas.tabela_constante(old, old_parameters.medidas),
                "2.7": tabelas.tabela_ultimo_dia(old, old_parameters.medidas, reps),
                "2.8": tabelas.tabela_longo_prazo(old, old_parameters.medidas, reps)}
    new = {"2.6": ConstantEffectTable().process_data(table, parameters),
           "2.7": LastDayEffectTable().process_data(table, parameters),
           "2.8": LongRunEffectTable().process_data(table, parameters)}
    for number, lines in expected.items():
        assert new[number] == "\n".join(lines) + "\n"
        written = PREVIOUS_REPOSITORY / "tabelas" / OLD_TABLE_FILES[number]
        if written.exists():
            assert new[number].encode("utf-8") == written.read_bytes()


def test_summary_text_is_identical(results, parameters, old_tables, old_parameters):
    from abssm.parte1.etapas import _texto_do_resumo
    from src.modules.transformers.chapter_2.simulation_tables import SimulationSummaryText
    new = SimulationSummaryText().process_data(results.tables["replicas"], results.tables["sensitivity"], parameters)
    assert new == _texto_do_resumo(old_parameters, old_tables["replicas"], old_tables["sensitivity"])


def test_figures_are_identical(results, parameters, old_tables, old_parameters, tmp_path):
    from abssm.figuras import parte1 as old_figures
    from src.modules.loaders.figure_loader import FigureLoader
    from src.modules.transformers.chapter_2.simulation_figures import SimulationFigures
    from src.utils.plot_style import PlotStyle
    generator = old_parameters.gerador
    old_paths = old_figures.figuras_da_simulacao(
        old_tables["daily"], tmp_path / "old", generator.efeito_longo_prazo, generator.dias_da_semana_com_fator,
        old_parameters.estimacao.periodo_sazonal)
    figures = SimulationFigures().process_data(results.tables["daily"], parameters)
    assert tuple(figures) == SimulationFigures.NAMES
    PlotStyle.apply()        # the global style of the other chapters must not change these figures
    loader = FigureLoader(tmp_path / "new")
    for (name, figure), old_path in zip(figures.items(), old_paths):
        assert name[:7] == old_path.name[:7]
        assert pdf_without_date(loader.write(figure, name)) == pdf_without_date(old_path)


def test_text_numbers_equal_previous_package(results, parameters, old_tables, old_parameters):
    from abssm.parte1.numeros import numeros_do_texto
    from src.modules.validators.chapter_2.simulation_text_numbers import SimulationTextNumbersValidator
    old = [record for record in numeros_do_texto(old_parameters, old_tables["replicas"], old_tables["sensitivity"],
                                                 old_tables["check"], old_tables["daily"], True)
           if record.id not in ("N1-01", "N1-02", "N1-03", "N1-04")]
    report = SimulationTextNumbersValidator().validate(results, parameters)
    assert len(report.checks) == len(old) == 54
    for check, record in zip(report.checks, old):
        assert check.id.startswith(record.id + "_")
        assert check.reference.split(":")[1] == record.linha.split(":")[1]
        assert check.expected == record.impresso
        computed = check.computed if isinstance(check.computed, list) else [check.computed, None]
        assert same_number(computed[0], record.valor) and same_number(computed[1], record.valor_maximo)
        assert check.passed == record.confere
    assert report.failed == [] and report.compared == 54
    markdown = SimulationTextNumbersValidator.as_markdown(report, "`saved`, profile `full`")
    assert markdown.count("\n| N1-") == 54 and "NO |" not in markdown


def test_numbers_are_recorded_but_not_compared_when_not_comparable(results, parameters):
    from dataclasses import replace
    from src.modules.validators.chapter_2.simulation_text_numbers import SimulationTextNumbersValidator
    report = SimulationTextNumbersValidator().validate(replace(results, comparable=False), parameters)
    assert report.compared == 0 and report.is_valid


def test_comparison_of_saved_results_with_themselves(results, parameters, old_tables, old_parameters):
    import json
    from abssm.parte1.comparacao import compara_com_guardados
    from src.modules.transformers.chapter_2.saved_results_comparison import SavedResultsComparisonTransformer
    new = SavedResultsComparisonTransformer().process_data(results.tables, results.tables, parameters)
    names = {"daily": "diario", "replicas": "repeticoes", "check": "checagem", "sensitivity": "sensibilidade"}
    in_old_names = {names[block]: table for block, table in old_tables.items()}
    old = compara_com_guardados(in_old_names, in_old_names, old_parameters)
    assert new["divergences"] == [] and old["divergencias"] == []
    json.dumps(new, allow_nan=False)
    without_nan = [None if isinstance(leaf, float) and math.isnan(leaf) else leaf for leaf in leaves(old)]
    assert leaves(new) == without_nan
    assert len(new["measures"]) == 22 and all(m["matches"] for m in new["measures"])
