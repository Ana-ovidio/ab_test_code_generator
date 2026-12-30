"""Regression of the examples of Chapter 2 against the previous package (abssm, in dissertacao-agentes/).

Keys and labels were translated, so results are compared by their numeric leaves, in order (conftest.leaves).
Tables, printed text and figures carry only text of the dissertation and must be identical byte by byte
(figures: except the creation date).
"""
import re
from dataclasses import asdict

import pytest

from conftest import leaves, read_json


def pdf_without_date(path):
    return re.sub(rb"/CreationDate \(.*?\)", b"", path.read_bytes())


@pytest.fixture(scope="module")
def parameters():
    from src.modules.extractors.chapter_2.study_parameters import StudyParametersExtractor
    return StudyParametersExtractor().extract(profile="quick")


@pytest.fixture(scope="module")
def previous_parameters(previous):
    from abssm.parte1.parametros import carrega_parametros
    return carrega_parametros("rapido")


@pytest.fixture(scope="module")
def results(parameters):
    from src.modules.transformers.chapter_2.filter_example import FilterExampleTransformer
    return FilterExampleTransformer().process_data(parameters.filter_example)


@pytest.fixture(scope="module")
def previous_results(previous_parameters):
    from abssm.parte1 import exemplo_filtro
    return exemplo_filtro.resultados_do_exemplo(previous_parameters.exemplo_filtro)


def test_numerical_examples_equal_previous_package(parameters, previous_parameters):
    from abssm.parte1 import exemplos
    from src.modules.transformers.chapter_2 import numerical_examples as new
    old_par, par = previous_parameters, parameters
    pairs = [(exemplos.exemplo_motivador(old_par.exemplo_motivador),
              new.MotivatingExampleTransformer(), par.motivating_example),
             (exemplos.exemplo_diferenca_de_medias(old_par.exemplos_lineares),
              new.DifferenceInMeansExampleTransformer(), par.linear_examples),
             (exemplos.exemplo_frisch_waugh_lovell(old_par.exemplos_lineares),
              new.FrischWaughLovellExampleTransformer(), par.linear_examples)]
    computed = [transformer.process_data(cfg) for _, transformer, cfg in pairs]
    for (old, _, _), example in zip(pairs, computed):
        assert leaves(old) == leaves(example) and len(leaves(example)) > 0
    old_text = exemplos.texto_dos_exemplos(*(old for old, _, _ in pairs))
    new_text = "\n".join(transformer.printed_text(example) for (_, transformer, _), example in zip(pairs, computed))
    assert new_text == old_text


def test_filter_example_equals_previous_package(results, previous_results):
    old, new = previous_results, results
    assert leaves(asdict(old.trajetoria)) == leaves(asdict(new.trajectory))
    assert leaves([old.nivel, old.medias, old.contrastes, old.ganho_do_periodo_1_com_variancia_finita,
                   old.estado_do_periodo_1_com_variancia_finita, old.efeito_final, old.meia_largura_do_intervalo]) \
        == leaves([new.level, new.means, new.contrasts, new.period_1_gain_with_finite_variance,
                   new.period_1_state_with_finite_variance, new.final_effect, new.interval_half_width])
    assert leaves(asdict(old.periodo_2_exato)) == leaves(asdict(new.exact_period_2))
    assert leaves(asdict(old.tamanhos_variando)) == leaves(asdict(new.varying_sizes))
    assert leaves(asdict(old.periodos_anteriores)) == leaves(asdict(new.previous_periods))


def test_steady_state_and_half_life_equal_previous_package(parameters, previous_parameters):
    from abssm.parte1 import numeros
    from abssm.parte1.exemplo_filtro import regime_estacionario
    from src.modules.calculators.mean_reversion import MeanReversion
    from src.modules.calculators.reduced_model_filter import ReducedModelFilter
    old, new = previous_parameters.exemplo_filtro, parameters.filter_example
    assert regime_estacionario(old.variancia_da_media, old.variancia_choque_nivel,
                               old.tolerancia_do_regime_estacionario, old.maximo_de_periodos_do_regime) \
        == ReducedModelFilter.steady_state(new.mean_variance, new.level_shock_variance, new.steady_state_tolerance,
                                           new.steady_state_maximum_periods)
    assert numeros.meia_vida(previous_parameters.numeros_do_texto.persistencia_da_meia_vida) \
        == MeanReversion.half_life(parameters.text_numbers.half_life_persistence)


def test_filter_with_previous_periods_requires_the_initial_variance(parameters, results):
    from src.modules.calculators.reduced_model_filter import ReducedModelFilter
    from src.modules.transformers.chapter_2.filter_example import FilterExampleTransformer
    cfg = parameters.filter_example
    with pytest.raises(ValueError, match="initial_variance"):
        ReducedModelFilter.filter(results.means, FilterExampleTransformer.constant_variances(cfg),
                                  cfg.level_shock_variance, previous_periods=2)


def test_example_tables_are_identical_to_previous_package(results, previous_results):
    from abssm.parte1 import tabelas
    from src.modules.transformers.chapter_2.example_tables import FilterExampleDataTable, FilterExampleFilterTable
    old = previous_results
    assert FilterExampleDataTable().process_data(results.level, results.means) \
        == "\n".join(tabelas.tabela_dados_do_exemplo(old.nivel, old.medias)) + "\n"
    assert FilterExampleFilterTable().process_data(results.trajectory) \
        == "\n".join(tabelas.tabela_filtro_do_exemplo(old.trajetoria)) + "\n"


def test_example_figures_are_identical_to_previous_package(parameters, previous_parameters, results,
                                                           previous_results, tmp_path):
    from abssm.figuras import parte1 as previous_figures
    from src.modules.loaders.figure_loader import FigureLoader
    from src.modules.transformers.chapter_2.example_figures import (FilterExampleEffectFigure,
                                                                    FilterExampleSeriesFigure)
    old, old_cfg, cfg = previous_results, previous_parameters.exemplo_filtro, parameters.filter_example
    previous_figures.fig_series_do_exemplo(old.nivel, old.medias, old.trajetoria, old_cfg.efeito,
                                           tmp_path / "old_2_2.pdf")
    previous_figures.fig_efeito_e_variancias_do_exemplo(old.medias, old.trajetoria, old_cfg.efeito,
                                                        old_cfg.quantil_do_intervalo, tmp_path / "old_2_3.pdf")
    loader = FigureLoader(tmp_path)
    loader.write(FilterExampleSeriesFigure().process_data(results.level, results.means, results.trajectory,
                                                          cfg.effect), "new_2_2")
    loader.write(FilterExampleEffectFigure().process_data(results.means, results.trajectory, cfg.effect,
                                                          cfg.interval_quantile), "new_2_3")
    assert pdf_without_date(tmp_path / "old_2_2.pdf") == pdf_without_date(tmp_path / "new_2_2.pdf")
    assert pdf_without_date(tmp_path / "old_2_3.pdf") == pdf_without_date(tmp_path / "new_2_3.pdf")


PIPELINES = (("motivating_example", "MotivatingExampleETL", 8, 5),          # 6 numbers + 2 of Figure 2.1
             ("simple_ab_tests", "SimpleAbTestsETL", 10, 4),
             ("trend_and_seasonality", "TrendAndSeasonalityETL", 13, 4),
             ("latent_trend_and_seasonality", "LatentTrendAndSeasonalityETL", 25, 7),
             ("time_varying_effect", "TimeVaryingEffectETL", 2, 3),
             ("appendix_a5", "FilterCorrectionETL", 9, 3),
             ("appendix_a3", "ProjectionDecompositionETL", 5, 4))


@pytest.mark.parametrize("module, name, n_checks, n_files", PIPELINES, ids=[row[1] for row in PIPELINES])
def test_pipeline_runs_without_failed_check(module, name, n_checks, n_files, tmp_path):
    import importlib
    cls = getattr(importlib.import_module(f"src.modules.etl.chapter_2.{module}"), name)
    etl = cls(profile="quick", output_root=tmp_path)
    etl.run()
    assert etl.report.failed == [] and etl.report.compared == len(etl.report.checks) == n_checks
    assert len(etl.written) == n_files and all(path.exists() for path in etl.written)
    assert all(tmp_path / "results" / "quick" / cls.CHAPTER in path.parents
               or path.suffix in (".tex", ".pdf") for path in etl.written)
    saved = read_json(tmp_path / "results" / "quick" / cls.CHAPTER / f"{cls.SECTION}_checks.json")
    assert saved["failed"] == [] and len(saved["checks"]) == n_checks


def test_section_2_3_outputs_equal_the_transformers(tmp_path, results):
    """The pipeline of Section 2.3 writes the same tables as the transformers and the full record of the example."""
    from src.modules.etl.chapter_2.latent_trend_and_seasonality import LatentTrendAndSeasonalityETL
    from src.modules.transformers.chapter_2.example_tables import FilterExampleDataTable
    from src.modules.transformers.chapter_2.filter_example import FilterExampleTransformer
    etl = LatentTrendAndSeasonalityETL(profile="quick", output_root=tmp_path)
    etl.run()
    tables = tmp_path / "tables" / "quick" / "chapter_2"
    assert (tables / "tab_2_2_filter_example_data.tex").read_text(encoding="utf-8") \
        == FilterExampleDataTable().process_data(results.level, results.means)
    record = read_json(tmp_path / "results" / "quick" / "chapter_2" / "section_2_3_filter_example.json")
    steady = record.pop("steady_state")
    assert record == read_json_round_trip(FilterExampleTransformer.as_record(results))
    assert round(steady["level_variance"], 3) == 0.021 and round(steady["level_gain_sum"], 2) == 0.83


def read_json_round_trip(data):
    import json
    return json.loads(json.dumps(data))
