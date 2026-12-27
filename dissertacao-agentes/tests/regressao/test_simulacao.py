"""Regressão da simulação da Seção 3.6 contra legado/parte3/parte3_simulacao.py: mesma semente, mesma saída."""
import numpy as np
import parte3_dimensiona as legado_dim
import parte3_simulacao as legado
import pytest

from abssm.nucleo.emv import emv_efeito_variavel
from abssm.nucleo.kalman import filtra
from abssm.nucleo.sistema import monta_sistema
from abssm.parte3 import geradores, simulacao


def _iguais(novo, antigo):
    assert set(novo) == set(antigo)
    for chave in antigo:
        assert novo[chave] == antigo[chave], chave


@pytest.mark.parametrize("semente", [0, 7, 20261207])
def test_linha_de_base_e_trajetoria(semente, par):
    antigo_rng, novo_rng = np.random.default_rng(semente), np.random.default_rng(semente)
    assert np.array_equal(geradores.linha_de_base(28, novo_rng, par.modelo), legado.linha_de_base(28, antigo_rng))
    assert np.array_equal(geradores.trajetoria_efeito(28, 0.1, 0.3, 0.7, 0.04, novo_rng),
                          legado.trajetoria_efeito(28, 0.1, 0.3, 0.7, 0.04, antigo_rng))
    assert novo_rng.random() == antigo_rng.random()        # os dois geradores consumiram os mesmos sorteios


@pytest.mark.parametrize("bloco", [5, 10, 20])
def test_exposicao(bloco):
    tratamento = np.random.default_rng(1).integers(0, 2, size=(4, 1000)).astype(float)
    assert np.array_equal(geradores.exposicao(tratamento, bloco), legado.exposicao(tratamento, bloco))


@pytest.mark.parametrize("fora, inicial", [(0, None), (8, 1e4)])
def test_filtro_igual_ao_legado(fora, inicial, par):
    rng = np.random.default_rng(5)
    observacoes = 10 + rng.normal(size=(28, 2))
    covs = [np.diag(rng.uniform(0.01, 0.02, size=2)) for _ in range(28)]
    antigo = legado.filtra(legado_dim.sistema("variavel", phi=0.7, sig=(0.10, 0.005, 0.05), sig_xi=0.04), observacoes,
                           covs, queima=fora, difusa=inicial)
    sistema = monta_sistema("variavel", False, 0.7, (0.10, 0.005, 0.05), 0.04, 7)
    novo = filtra(sistema, observacoes, covs, inicial or 1e7, fora)
    assert np.array_equal(novo[0], antigo[0]) and np.array_equal(novo[1], antigo[1]) and novo[2] == antigo[2]


CASOS_SEM_GRAFO = [  # (n, T, tau_bar, d0, variavel, com_emv)
    (254, 28, 0.0, 0.0, False, False), (254, 28, 0.10, 0.0, False, False), (684, 28, 0.0, 0.0, True, False),
    (684, 28, 0.10, 0.30, True, False), (254, 28, 0.10, 0.0, True, False), (684, 28, 0.0, 0.0, True, True),
    (684, 28, 0.10, 0.30, True, True)]


@pytest.mark.parametrize("caso", CASOS_SEM_GRAFO)
@pytest.mark.parametrize("semente", [3, 1234567])
def test_replica_sem_grafo_igual_ao_legado(caso, semente, par):
    n, n_periodos, efeito, desvio_inicial, variavel, com_emv = caso
    novo = simulacao.replica_sem_grafo(semente, n, n_periodos, efeito, desvio_inicial, variavel, com_emv, par)
    _iguais(novo, legado.replica_sem_grafo((semente,) + caso))


def test_emv_igual_ao_legado(par):
    rng = np.random.default_rng(11)
    observacoes, covs = geradores.gera_lote_sem_grafo(rng, 1, 684, 28, True, 0.0, par)
    lista = [covs[0, t] for t in range(28)]
    sistema, convergiu, phi, desvio = emv_efeito_variavel(observacoes[0], lista, par.emv)
    antigo, convergiu_antigo, phi_antigo, desvio_antigo = legado.emv_variavel(observacoes[0], lista)
    assert (convergiu, phi, desvio) == (convergiu_antigo, phi_antigo, desvio_antigo)
    assert np.array_equal(sistema.transicao, antigo["T"]) and np.array_equal(sistema.cov_choques, antigo["Q"])


@pytest.mark.parametrize("caso", [(21, 0.0, 0.0, (5, 10, 20)), (21, 0.10, 0.10, (5, 10, 20)), (21, 0.0, 0.20, (5, 10, 20)),
                                  (49, 0.0, 0.20, (5,))])
@pytest.mark.parametrize("semente", [3, 99])
def test_replica_com_grafo_igual_ao_legado(caso, semente, par):
    novo = simulacao.replica_grafo(semente, *caso, par)
    _iguais(novo, legado.replica_grafo((semente,) + caso))


def test_resume_igual_ao_legado():
    rng = np.random.default_rng(2)
    lista = [dict(m1=bool(rng.integers(0, 2)), est_phi=float(rng.normal())) for _ in range(37)]
    assert simulacao.resume(lista) == legado.resume(lista)


def test_plano_igual_ao_legado(par):
    """O plano determinístico é o do código antigo (parte3_simulacao.py:193-208)."""
    d3, duracoes = legado_dim, [7 * j for j in range(1, 9)]
    hip_c = dict(efeito="constante", sig=legado.SIG_BASE)
    hip_v = dict(efeito="variavel", sig=legado.SIG_BASE, phi=legado.PHI, sig_xi=legado.SIG_XI)
    lin_c, _ = d3.dimensiona(legado.DELTA, legado.SIGMA, duracoes, 20, 5000, legado.ALFA, legado.PODER, **hip_c)
    lin_v, _ = d3.dimensiona(legado.DELTA, legado.SIGMA, duracoes, 20, 5000, legado.ALFA, legado.PODER, **hip_v)
    lin_g, ot_g = d3.dimensiona(0.20, legado.SIGMA, duracoes, 200, 1000, legado.ALFA, legado.PODER, efeito="constante",
                                alvo="global", regioes=100, passo=100, sig=legado.SIG_BASE)
    lin_r, ot_r = d3.dimensiona(0.20, legado.SIGMA, duracoes, 400, 1000, legado.ALFA, legado.PODER,
                                fator_pior_caso=(5 - 1) / (10 - 1), efeito="constante", alvo="global", regioes=200,
                                passo=200, sig=legado.SIG_BASE)
    plano = simulacao.plano_das_formulas(par)
    assert plano["fronteira_const"] == lin_c and plano["fronteira_var"] == lin_v
    assert plano["grafo"] == lin_g and plano["grafo_robusto"] == lin_r
    assert (plano["T_grafo"], plano["T_robusto"], plano["kappa_fino"]) == (ot_g["T"], ot_r["T"], (5 - 1) / (10 - 1))
    v_cv = d3.variancia(plano["n_const"], 28, legado.SIGMA, **hip_v)
    assert plano["poder_const_em_var"] == float(d3.poder_z(legado.DELTA / np.sqrt(v_cv), legado.ALFA))


def test_dispersao_da_linha_de_base_igual_ao_legado(par):
    """s_b^2 com a semente do código antigo e divisor T (parte3_simulacao.py:233-234); impresso como 1,20."""
    rng = np.random.default_rng(7)
    antigo = float(np.mean([legado.linha_de_base(28, rng).var() for _ in range(4000)]))
    novo = simulacao.dispersao_da_linha_de_base(par)
    assert novo == antigo
    assert round(novo, 4) == 1.2033
    assert round(novo, 2) == 1.20          # contexto/dissertacao_AnaOvidio.md:4532


def test_sementes_dos_cenarios_iguais_as_do_legado(par):
    """Criar as filhas de uma vez dá as mesmas sementes de spawn(1) sucessivos (parte3_simulacao.py:211-216)."""
    from abssm.infra.sementes import sementes_das_replicas, sequencias_filhas

    raiz = np.random.SeedSequence(20261207)
    filhas = sequencias_filhas(par.simulacao.semente, 15)
    for filha in filhas:
        antigas = [int(s) for s in raiz.spawn(1)[0].generate_state(9)]
        assert sementes_das_replicas(filha, 9) == antigas


def test_cenarios_na_ordem_do_legado(par):
    plano = simulacao.plano_das_formulas(par)
    nomes = [cenario.nome for cenario in simulacao.cenarios_da_comparacao(plano, par)]
    assert nomes == ["const_H0", "const_H1", "var_flut_H0", "var_flut_H1", "var_flut_H0_emv", "var_flut_H1_emv",
                     "var_novid_H0", "var_novid_H1", "var_novid_H0_emv", "var_novid_H1_emv", "var_flut_H1_nconst",
                     "grafo_H0", "grafo_H1", "grafo_H1_viz", "grafo_H1_viz_rob"]
