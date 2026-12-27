"""Regressão do algoritmo das restrições contra legado/parte3/parte3_restricoes.py: mesma semente, mesma saída."""
import json

import numpy as np
import parte3_dimensiona as legado_dim
import parte3_restricoes as legado
import pytest
from conftest import ConjuntoEmSerie

from abssm.nucleo.kalman import filtra, filtra_lote
from abssm.nucleo.sistema import monta_sistema
from abssm.parte3 import analises, geradores, restricoes

BASE = (0.10, 0.005, 0.05)


def _json(dados):
    return json.loads(json.dumps(dados))


@pytest.mark.parametrize("variavel, desvio_inicial", [(False, 0.0), (True, 0.0), (True, 0.30)])
def test_lote_sem_grafo_igual_ao_legado(variavel, desvio_inicial, par):
    antigo = legado.gera_sem_grafo(np.random.default_rng(42), 7, 254, 28, variavel, desvio_inicial)
    novo = geradores.gera_lote_sem_grafo(np.random.default_rng(42), 7, 254, 28, variavel, desvio_inicial, par)
    assert np.array_equal(novo[0], antigo[0]) and np.array_equal(novo[1], antigo[1])
    assert np.array_equal(geradores.soma_efeito(novo[0], 0.10), legado.com_efeito(antigo[0], 0.10))


def test_filtro_em_lote_igual_ao_legado_e_ao_filtro_de_uma_serie(par):
    observacoes, covs = geradores.gera_lote_sem_grafo(np.random.default_rng(1), 5, 684, 28, True, 0.0, par)
    antigo_sis = legado_dim.sistema("variavel", phi=0.7, sig=BASE, sig_xi=0.04)
    sistema = monta_sistema("variavel", False, 0.7, BASE, 0.04, 7)
    for fora, inicial in ((0, None), (8, 1e4)):
        antigo = legado.filtra_lote(antigo_sis["T"], antigo_sis["Q"], antigo_sis["C"], observacoes, covs, queima=fora,
                                    difusa=inicial)
        novo = filtra_lote(sistema.transicao, sistema.cov_choques, sistema.observacao, observacoes, covs,
                           inicial or 1e7, fora)
        for a, b in zip(novo, antigo):
            assert np.array_equal(a, b)
        for i in range(5):           # mesmo estado, covariância e verossimilhança do filtro de uma série
            estado, cov, ll = filtra(sistema, observacoes[i], covs[i], inicial or 1e7, fora)
            assert np.allclose(novo[0][i], estado, rtol=1e-9, atol=1e-10)
            assert np.allclose(novo[1][i], cov, rtol=1e-9, atol=1e-10)
            assert novo[2][i] == pytest.approx(ll, rel=1e-9)
    z = analises.estatistica_z_em_lote(sistema, observacoes, covs, "tau", 1e7)
    assert np.array_equal(z, legado.z_lote(antigo_sis, observacoes, covs))


def test_z_com_hiperparametros_estimados_igual_ao_legado(par):
    observacoes, covs = geradores.gera_lote_sem_grafo(np.random.default_rng(8), 2, 684, 28, True, 0.0, par)
    for i in range(2):
        assert restricoes.z_com_hiperparametros_estimados((observacoes[i], covs[i]), par) == legado.emv_z((observacoes[i], covs[i]))


@pytest.mark.parametrize("semente, n_periodos, candidatos", [(1, 21, (10,)), (2, 49, (5,)), (3, 7, (5, 10, 20))])
def test_z_do_grafo_igual_ao_legado(semente, n_periodos, candidatos, par):
    assert np.array_equal(restricoes.z_do_grafo(semente, n_periodos, candidatos, par),
                          legado.z_grafo((semente, n_periodos, candidatos)))


def _cenarios(par):
    alvos = dict(alfa_calibracao=0.04, poder_calibracao=0.82)
    pool = ConjuntoEmSerie()
    return [
        (restricoes.Cenario("constante", "constante", **alvos), legado.Cenario("constante", "constante")),
        (restricoes.Cenario("variavel", "variavel", **alvos), legado.Cenario("variavel", "variavel")),
        (restricoes.Cenario("novidade", "variavel", desvio_inicial=0.30, **alvos),
         legado.Cenario("novidade", "variavel", d0=legado.D0)),
        (restricoes.Cenario("grafo_conhecido", "grafo", bloco_candidato=10, sinal=1, **alvos),
         legado.Cenario("grafo_conhecido", "grafo", pool, cand=10, sinal=1)),
        (restricoes.Cenario("grafo_fino_pior_caso", "grafo", bloco_candidato=5, sinal=2, **alvos),
         legado.Cenario("grafo_fino_pior_caso", "grafo", pool, cand=5, sinal=2)),
        (restricoes.Cenario("grafo_grosso", "grafo", bloco_candidato=20, sinal=1, **alvos),
         legado.Cenario("grafo_grosso", "grafo", pool, cand=20, sinal=1)),
        (restricoes.Cenario("emv", "emv", alfa_calibracao=0.025, poder_calibracao=0.86),
         legado.Cenario("emv", "emv", pool, alfa_c=0.025, poder_c=0.86)),
    ]


def test_formulas_e_proximo_desenho_iguais_ao_legado(par):
    for novo, antigo in _cenarios(par):
        for n_periodos in (7, 21, 28, 42, 56):
            for critico, poder in ((legado.Z_CRIT, 0.80), (2.07, 0.82), (3.2, 0.86)):
                assert (restricoes.desenho_pelas_formulas(novo, n_periodos, critico, poder, par)
                        == antigo.formula(n_periodos, critico, poder))
        desenho = (1000, 21) if novo.tipo == "grafo" else (684, 28)
        for poder_observado in (0.0, 0.70, 0.79, 0.83, 1.0):
            assert (restricoes.proximo_desenho(novo, desenho, 2.07, poder_observado, par)
                    == antigo.proximo(desenho, 2.07, poder_observado))
    assert restricoes.proximo_desenho(_cenarios(par)[3][0], (1000, 56), 2.0, 0.5, par) is None


def test_taxa_e_limites_iguais_ao_legado(par):
    z = np.random.default_rng(0).normal(size=1000)
    assert restricoes.taxa_de_rejeicao(z, 1.7) == legado.taxa(z, 1.7)
    (erro, ep_erro), (poder, ep_poder) = legado.taxa(z, 1.7), legado.taxa(z + 2.5, 1.7)
    assert restricoes.limites_das_taxas(erro, ep_erro, poder, ep_poder, par.teste.quantil_dos_limites) == (
        erro + 1.96 * ep_erro, poder - 1.96 * ep_poder)


@pytest.mark.parametrize("indice, n_periodos, r_cal, r_ver, max_it", [
    (0, 28, 300, 300, 8), (0, 7, 150, 150, 8), (1, 14, 300, 300, 8), (1, 28, 300, 300, 8), (1, 21, 120, 120, 8),
    (2, 28, 300, 300, 8), (3, 7, 40, 40, 8), (4, 7, 30, 30, 8), (5, 7, 30, 30, 8)])
def test_dimensiona_restrito_igual_ao_legado(indice, n_periodos, r_cal, r_ver, max_it, par, serie):
    novo, antigo = _cenarios(par)[indice]
    semente = 20261208 + indice
    resultado = restricoes.dimensiona_restrito(novo, n_periodos, np.random.SeedSequence(semente), r_cal, r_ver, max_it,
                                               par, serie)
    esperado = legado.dimensiona_restrito(antigo, n_periodos, np.random.SeedSequence(semente), r_cal, r_ver, max_it)
    assert _json(resultado) == _json(esperado)


@pytest.mark.lento
def test_dimensiona_restrito_com_hiperparametros_estimados_igual_ao_legado(par, serie):
    novo, antigo = _cenarios(par)[6]
    resultado = restricoes.dimensiona_restrito(novo, 56, np.random.SeedSequence(20261209), 8, 6, 2, par, serie)
    esperado = legado.dimensiona_restrito(antigo, 56, np.random.SeedSequence(20261209), 8, 6, max_it=2)
    assert _json(resultado) == _json(esperado)


def test_tarefas_na_ordem_e_com_as_sementes_do_legado(par):
    """Mesma ordem e mesmas sequências de sementes de main (parte3_restricoes.py:277-303)."""
    tarefas = restricoes.tarefas_das_restricoes(par)
    raiz, raiz_emv = np.random.SeedSequence(20261208), np.random.SeedSequence(20261209)
    esperadas = ([("fronteira", "constante", T) for T in legado.TS] + [("fronteira", "variavel", T) for T in legado.TS]
                 + [("cenarios", "novidade", 28), ("cenarios", "grafo_conhecido", 7),
                    ("cenarios", "grafo_fino_pior_caso", 7), ("cenarios", "grafo_grosso", 7)]
                 + [("cenarios", f"emv_T{T}", T) for T in (28, 42, 56)])
    assert [(t.grupo, t.chave, t.n_periodos) for t in tarefas] == esperadas
    for tarefa in tarefas:
        antiga = (raiz_emv if tarefa.com_emv else raiz).spawn(1)[0]
        assert list(tarefa.sequencia.generate_state(8)) == list(antiga.generate_state(8))
    assert [t.max_verificacoes for t in tarefas if t.com_emv] == [4, 4, 4]
    assert {t.max_verificacoes for t in tarefas if not t.com_emv} == {8}
    assert restricoes.parametros_do_resultado(par) == dict(
        alfa=legado.ALFA, poder=legado.PODER, alfa_c=0.04, poder_c=0.82, alfa_c_emv=0.025, poder_c_emv=0.86, reps=10000,
        reps_emv_cal=2000, reps_emv=1000, c_u=legado.C_U, c_d=legado.C_D, n_min=legado.N_MIN, n_max=legado.N_MAX,
        passo=legado.PASSO)
