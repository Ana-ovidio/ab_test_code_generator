"""Regression of the simulation core of Chapter 2 against the previous package (abssm.parte1): same numbers.

The generator, the estimators, the filter and the whole quick-profile study must be bit-identical; the NumPy
core of the filter matches the C core within the tolerances of the previous package's own test.
"""
import os

import numpy as np
import pytest

from conftest import leaves

BLOCKS = {"daily": "diario", "replicas": "repeticoes", "check": "checagem", "sensitivity": "sensibilidade"}


@pytest.fixture(scope="module")
def parameters():
    from src.modules.extractors.chapter_2.study_parameters import StudyParametersExtractor
    return StudyParametersExtractor().extract(profile="quick")


@pytest.fixture(scope="module")
def previous_parameters(previous):
    from abssm.parte1.parametros import carrega_parametros
    return carrega_parametros("rapido")


@pytest.fixture(scope="module")
def c_cores(previous, parameters, previous_parameters):
    """(new C core, previous C core); skipped if kf.c does not compile on this machine."""
    from abssm.parte1.filtro import cria_filtro
    from src.modules.calculators.compiled_kalman_filter import KalmanCoreBuilder, TwoSeriesKalmanFilter
    if not KalmanCoreBuilder.is_available(parameters.filter):
        pytest.skip("no C compiler available")
    return TwoSeriesKalmanFilter.create(parameters.filter), cria_filtro(previous_parameters.filtro)


def realizations(parameters, previous_parameters, scenario, seed):
    from abssm.parte1.gerador import simula_experimento
    from src.modules.calculators.experiment_generator import ExperimentGenerator
    from src.modules.extractors.chapter_2.study_parameters import SCENARIOS
    baseline, shape = SCENARIOS[scenario]
    return (ExperimentGenerator(parameters.generator).simulate(seed, baseline, shape),
            simula_experimento(seed, baseline, shape, previous_parameters.gerador))


SCENARIO_NAMES = ("DC", "DN", "DQ", "EC", "EN", "EQ")


def test_kf_c_is_a_byte_copy(previous):
    from abssm.parte1.filtro import FONTE_EM_C
    from src.modules.calculators.compiled_kalman_filter import C_SOURCE
    assert C_SOURCE.read_bytes() == FONTE_EM_C.read_bytes()


@pytest.mark.parametrize("scenario", SCENARIO_NAMES)
def test_generator_equals_previous_package(parameters, previous_parameters, scenario):
    for seed in (5000, 5003):
        new, old = realizations(parameters, previous_parameters, scenario, seed)
        assert np.array_equal(new.effect, old.efeito)
        assert np.array_equal(new.cells.n, old.celulas.n)
        assert np.array_equal(new.cells.mean, old.celulas.media)
        assert np.array_equal(new.cells.sum_of_squares, old.celulas.soma_quadrados)


def test_generator_keeps_units_without_changing_the_draws(parameters, previous_parameters):
    from abssm.parte1.gerador import simula_experimento
    from src.modules.calculators.experiment_generator import ExperimentGenerator
    new = ExperimentGenerator(parameters.generator).simulate(5001, "E", "N", keep_units=True)
    old = simula_experimento(5001, "E", "N", previous_parameters.gerador, guarda_unidades=True)
    assert np.array_equal(new.cells.mean, old.celulas.media)
    assert all(np.array_equal(a, c) and np.array_equal(b, d) for (a, b), (c, d) in zip(new.units, old.unidades))


@pytest.mark.parametrize("scenario", ("DC", "EN", "EQ"))
@pytest.mark.parametrize("day", (3, 9, 30))
def test_estimators_equal_previous_package(parameters, previous_parameters, scenario, day):
    from abssm.parte1 import estimadores
    from src.modules.calculators.effect_estimators import EffectEstimators
    new, old = realizations(parameters, previous_parameters, scenario, 5001)
    period, grid = parameters.estimation.seasonal_period, parameters.estimation.phi_grid
    assert np.array_equal(grid, previous_parameters.estimacao.grade_phi)
    assert leaves(EffectEstimators.simple_linear(new.cells, day)) == leaves(estimadores.linear_simples(old.celulas, day))
    assert (leaves(EffectEstimators.deterministic(new.cells, day, period))
            == leaves(estimadores.deterministico(old.celulas, day, period)))
    assert (leaves(EffectEstimators.effect_by_period(new.cells, day))
            == leaves(estimadores.efeito_por_periodo(old.celulas, day)))
    for center in (False, True):
        fit = EffectEstimators.exponential_decay(new.cells, day, center, grid, period)
        ref = estimadores.decaimento_exponencial(old.celulas, day, center, grid, period)
        assert ((fit.effect, fit.variance, fit.long_run, fit.long_run_variance, fit.phi)
                == (ref.efeito, ref.variancia, ref.longo_prazo, ref.variancia_longo_prazo, ref.phi))


@pytest.mark.parametrize("dynamic", [False, True])
def test_system_matrices_equal_previous_package(parameters, previous_parameters, dynamic):
    from abssm.parte1.espaco_estados import matrizes_do_sistema
    from src.modules.calculators.effect_state_space import EffectStateSpace
    start = parameters.optimization.starting_point
    assert np.array_equal(start, previous_parameters.otimizacao.ponto_inicial)
    new = EffectStateSpace.system_matrices(start, dynamic, 7)
    old = matrizes_do_sistema(start, dynamic, 7)
    assert all(np.array_equal(a, b) for a, b in zip(new, old))


@pytest.mark.parametrize("dynamic", [False, True])
@pytest.mark.parametrize("out", [0, 5, 8])
def test_filter_cores(parameters, previous_parameters, c_cores, dynamic, out):
    """C core equal to the previous one; NumPy core equal to the previous NumPy core and close to the C core."""
    from abssm.parte1.filtro import filtra_duas_series
    from src.modules.calculators.compiled_kalman_filter import TwoSeriesKalmanFilter
    from src.modules.calculators.effect_state_space import EffectStateSpace
    new_c, old_c = c_cores
    cells = realizations(parameters, previous_parameters, "EN", 5000)[0].cells
    means, variances = EffectStateSpace.means_and_variances(cells, 30)
    system = EffectStateSpace.system_matrices(parameters.optimization.starting_point, dynamic, 7)
    kappa = parameters.filter.initial_variance
    ll_c, state_c, cov_c = new_c(means, variances, *system, kappa, out)
    ll_old, state_old, cov_old = old_c(means, variances, *system, kappa, out)
    assert ll_c == ll_old and np.array_equal(state_c, state_old) and np.array_equal(cov_c, cov_old)
    ll, state, cov = TwoSeriesKalmanFilter.numpy_core(means, variances, *system, kappa, out)
    ll_np, state_np, cov_np = filtra_duas_series(means, variances, *system, kappa, out)
    assert ll == ll_np and np.array_equal(state, state_np) and np.array_equal(cov, cov_np)
    assert ll == pytest.approx(ll_c, abs=1e-6)
    assert np.allclose(state, state_c, atol=1e-8, rtol=0)
    assert np.allclose(cov, cov_c, atol=1e-10, rtol=0)


def test_numpy_core_is_chosen_by_the_configuration(parameters):
    from dataclasses import replace

    from src.modules.calculators.compiled_kalman_filter import TwoSeriesKalmanFilter
    assert TwoSeriesKalmanFilter.create(replace(parameters.filter, core="numpy")) is TwoSeriesKalmanFilter.numpy_core


def test_compiled_core_is_identified(parameters, previous_parameters, c_cores):
    from abssm.parte1.filtro import identifica_nucleo_compilado
    from src.modules.calculators.compiled_kalman_filter import KalmanCoreBuilder
    new, old = KalmanCoreBuilder.identify(parameters.filter), identifica_nucleo_compilado(previous_parameters.filtro)
    assert (new.compiler_version, new.command, new.file) == (old.versao_do_compilador, old.comando, old.arquivo)
    assert len(new.sha256) == 64 and "/" not in new.command


def test_maximum_likelihood_equals_previous_package(parameters, previous_parameters, c_cores):
    from abssm.parte1 import espaco_estados as old_module
    from src.modules.calculators.effect_state_space import EffectStateSpace, FitSettings
    new_c, old_c = c_cores
    new, old = realizations(parameters, previous_parameters, "DN", 5001)
    opt, old_opt = parameters.optimization, previous_parameters.otimizacao
    settings = FitSettings.build(parameters, new_c)
    old_settings = old_module.configuracao_do_ajuste(previous_parameters, old_c)
    for scale, old_scale in (("sd", "dp"), ("log", "log")):
        m3 = EffectStateSpace.mean_reversion(new.cells, 30, settings, opt.fixed_initial_phis, 2, seed=10001,
                                             scale=scale)
        ref = old_module.espaco_de_estados_reversao_a_media(old.celulas, 30, old_settings,
                                                            old_opt.phis_iniciais_fixos, 2, semente=10001,
                                                            escala=old_scale)
        assert leaves([m3.effect, m3.variance, m3.long_run, m3.long_run_variance, m3.hyperparameters,
                       m3.fixed_points_hyperparameters, m3.log_likelihood]) == leaves(
            [ref.efeito, ref.variancia, ref.longo_prazo, ref.variancia_longo_prazo, ref.parametros,
             ref.parametros_dos_pontos_fixos, ref.log_verossimilhanca])
    constant = EffectStateSpace.constant_effect(new.cells, 30, settings, 2, seed=10001)
    assert leaves(constant) == leaves(old_module.espaco_de_estados_tau_constante(old.celulas, 30, old_settings, 2,
                                                                                 semente=10001))
    short = EffectStateSpace.mean_reversion(new.cells, 4, settings, opt.fixed_initial_phis, 2, seed=1)
    assert np.array_equal(short.hyperparameters, opt.starting_point)        # too few days: no optimization


def test_tasks_and_columns_equal_previous_package(parameters, previous_parameters):
    from abssm.parte1 import estudo
    from src.modules.transformers.chapter_2.simulation_study import SimulationStudyTransformer
    study = SimulationStudyTransformer(parameters)
    new = [(BLOCKS[task.block], task.scenario, task.replica) for task in study.tasks()]
    old = [(task.bloco, task.cenario, task.repeticao) for task in estudo.tarefas_do_estudo(previous_parameters)]
    assert new == old
    assert study.BLOCKS == tuple(BLOCKS)
    assert {BLOCKS[block]: columns for block, columns in study.COLUMNS.items()} == estudo.COLUNAS


@pytest.fixture(scope="module")
def studies(parameters, previous_parameters, c_cores):
    """The whole quick-profile study, new (parallel) and previous (parallel): ({key: rows}, {chave: linhas})."""
    from abssm.infra.paralelo import Mapeador
    from abssm.parte1 import estudo
    from src.modules.transformers.chapter_2.simulation_study import SimulationStudyTransformer
    from src.utils.parallel import ParallelMapper
    processes = os.cpu_count() or 1
    saved = []
    with ParallelMapper(processes) as mapper:
        new = SimulationStudyTransformer(parameters).process_data(mapper, on_chunk_done=lambda r: saved.append(len(r)))
    with Mapeador(processes) as mapeia:
        old = estudo.executa_estudo(previous_parameters, mapeia)
    return new, old, saved


@pytest.mark.slow
@pytest.mark.parametrize("block", tuple(BLOCKS))
def test_quick_study_csv_identical_to_previous_package(parameters, previous_parameters, studies, block):
    from abssm.infra.tabular import texto_csv
    from abssm.parte1 import estudo
    from src.hooks.csv_hook import CsvHook
    from src.modules.transformers.chapter_2.simulation_study import SimulationStudyTransformer
    new, old, saved = studies
    study = SimulationStudyTransformer(parameters)
    text = CsvHook.text(study.block_rows(new, block), study.COLUMNS[block])
    old_text = texto_csv(estudo.linhas_do_bloco(old, previous_parameters, BLOCKS[block]), estudo.COLUNAS[BLOCKS[block]])
    assert text == old_text
    assert saved and saved[-1] == len(new) == len(study.tasks())


@pytest.mark.slow
def test_resuming_from_partial_results_gives_the_same_study(parameters, studies):
    from src.modules.transformers.chapter_2.simulation_study import SimulationStudyTransformer, run_task
    new = studies[0]
    study = SimulationStudyTransformer(parameters)
    tasks = study.tasks()
    done = {task.key: new[task.key] for task in tasks[::2]}
    ran = []

    def serial(function, items, chunk_size):
        ran.extend(task.key for _, task in items)
        return [function(item) for item in items]

    resumed = study.process_data(serial, done=done)
    assert sorted(ran) == sorted(task.key for task in tasks[1::2])
    assert resumed == new
    assert run_task((parameters, tasks[-1])) == (tasks[-1].key, new[tasks[-1].key])
