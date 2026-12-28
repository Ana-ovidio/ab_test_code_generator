"""Regressão do estudo de simulação da Parte 1 (PRG1-03 e PRG1-04).

Duas referências:
- o programa antigo, legado/parte1/sim_cap1.py, executado nesta máquina a partir de uma cópia (fixture
  legado_sim): mesma entrada e mesma semente, mesma saída, inclusive em M3 (mesmo kf.c, mesmo compilador,
  mesmas opções, mesmo otimizador);
- os CSV guardados em legado/parte1, gerados na máquina original: os estimadores sem otimização coincidem a
  1e-9 (fluxo/parte1/especificacao.md, Seção 7, itens 22 e 23); M3 e o espaço de estados com tau constante
  não se reproduzem bit a bit entre máquinas (legado/parte1/README.md:51; lacuna L1-M-002).
"""
import numpy as np
import pytest

from abssm.parte1 import comparacao, estimadores, estudo, filtro
from abssm.parte1.espaco_estados import (configuracao_do_ajuste, espaco_de_estados_reversao_a_media,
                                         espaco_de_estados_tau_constante, matrizes_do_sistema, medias_e_variancias)
from abssm.parte1.gerador import simula_experimento
from abssm.parte1.parametros import CENARIOS
from abssm.parte1.tabelas import do_cenario

TOLERANCIA_CONTRA_OS_CSV = 1e-9     # [comparacao] tolerancia_sem_otimizacao; especificação, Seção 5


# ----------------------------------------------------------------------------- constantes
def test_constantes_iguais_as_do_programa_antigo(par1, legado_sim):
    s, ger, oti, fil, rep = legado_sim, par1.gerador, par1.otimizacao, par1.filtro, par1.repeticoes
    assert (ger.n_dias, par1.estimacao.periodo_sazonal, ger.efeito_longo_prazo, ger.desvio_erro, ger.media_de_unidades) == (
        s.DIAS, s.S, s.TAU_BAR, s.SIGMA, s.UNIDADES)
    assert (ger.nivel_inicial, ger.inclinacao_inicial, ger.desvio_choque_nivel, ger.desvio_choque_inclinacao) == (
        s.NIVEL0, s.INCL0, s.SD_ETA, s.SD_ZETA)
    assert np.array_equal(ger.perfil_semanal, s.SEMANA)
    assert np.array_equal(par1.estimacao.grade_phi, s.GRADE_PHI)
    assert (fil.variancia_inicial, fil.periodos_fora_da_verossimilhanca) == (s.KAPPA, s.DESCARTE)
    assert (oti.pontos_sorteados_m3, oti.pontos_sorteados_tau_constante) == (s.N_ALEAT, s.N_ALEAT_CONST)
    assert (rep.repeticoes_constantes, rep.repeticoes_dinamicas, rep.repeticoes_ee_novidade) == (
        s.REP_CONST, s.REP_DIN, s.REP_EE_N)
    assert np.array_equal(oti.ponto_inicial, s.P0)                       # bit a bit, inclusive log(0.7 / 0.3)
    assert np.array_equal(oti.ponto_inicial_tau_constante, s.P0_CONST)
    assert (oti.limites_do_desvio, oti.limites_log_variancia_da_checagem, oti.limites_logit_phi) == (
        s.LIM_DP, s.LIM_LOGVAR, s.LIM_LOGIT)
    assert CENARIOS == s.CENARIOS


def test_copia_de_kf_c_identica_a_do_legado(raiz):
    assert filtro.FONTE_EM_C.read_bytes() == (raiz / "legado" / "parte1" / "kf.c").read_bytes()


def test_colunas_iguais_as_dos_csv_guardados(guardados_parte1):
    for bloco, colunas in estudo.COLUNAS.items():
        assert list(guardados_parte1[bloco]) == list(colunas), bloco


# ----------------------------------------------------------------------------- gerador
@pytest.mark.parametrize("cenario", list(CENARIOS))
@pytest.mark.parametrize("semente", [5000, 5123])
def test_gerador_igual_ao_do_programa_antigo(par1, legado_sim, cenario, semente):
    base, forma = CENARIOS[cenario]
    (n, media, soma_quadrados), efeito = legado_sim.simular(semente, base, forma)
    nova = simula_experimento(semente, base, forma, par1.gerador)
    assert np.array_equal(nova.celulas.n, n) and np.array_equal(nova.celulas.media, media)
    assert np.array_equal(nova.celulas.soma_quadrados, soma_quadrados) and np.array_equal(nova.efeito, efeito)


# ----------------------------------------------------------------------------- estimadores sem otimização
@pytest.fixture(scope="module")
def celulas_antigas_e_novas(par1, legado_sim):
    antigas, _ = legado_sim.simular(5007, "E", "N")
    return antigas, simula_experimento(5007, "E", "N", par1.gerador).celulas


@pytest.mark.parametrize("dia", [1, 2, 5, 8, 17, 30])
def test_estimadores_iguais_aos_do_programa_antigo(par1, legado_sim, celulas_antigas_e_novas, dia):
    antigas, novas = celulas_antigas_e_novas
    periodo, grade = par1.estimacao.periodo_sazonal, par1.estimacao.grade_phi
    assert estimadores.linear_simples(novas, dia) == legado_sim.linear_simples(antigas, dia)
    assert estimadores.deterministico(novas, dia, periodo) == legado_sim.determinista(antigas, dia)
    assert estimadores.efeito_por_periodo(novas, dia) == legado_sim.m1(antigas, dia)
    for centrar in (False, True):
        a = estimadores.decaimento_exponencial(novas, dia, centrar, grade, periodo)
        assert (a.efeito, a.variancia, a.longo_prazo, a.variancia_longo_prazo, a.phi) == legado_sim.m2(antigas, dia, centrar)


# ----------------------------------------------------------------------------- filtro e espaço de estados
@pytest.mark.parametrize("dinamico", [False, True])
def test_matrizes_iguais_as_do_programa_antigo(par1, legado_sim, dinamico):
    parametros = np.array([0.31, 0.02, 0.07, 0.04, 1.3])
    for nova, antiga in zip(matrizes_do_sistema(parametros, dinamico, par1.estimacao.periodo_sazonal),
                            legado_sim._matrizes(parametros, dinamico)):
        assert np.array_equal(nova, antiga)


@pytest.mark.parametrize("dinamico", [False, True])
@pytest.mark.parametrize("dia", [1, 9, 30])
def test_filtro_em_c_igual_ao_do_programa_antigo(par1, legado_sim, filtro_c, celulas_antigas_e_novas, dinamico, dia):
    antigas, novas = celulas_antigas_e_novas
    ll_antiga, estado_antigo, cov_antiga = legado_sim._filtrar(antigas, dia, legado_sim.P0, dinamico)
    medias, variancias = medias_e_variancias(novas, dia)
    sistema = matrizes_do_sistema(par1.otimizacao.ponto_inicial, dinamico, par1.estimacao.periodo_sazonal)
    ll, estado, cov = filtro_c(medias, variancias, *sistema, par1.filtro.variancia_inicial,
                               par1.filtro.periodos_fora_da_verossimilhanca)
    assert ll == ll_antiga and np.array_equal(estado, estado_antigo) and np.array_equal(cov, cov_antiga)


@pytest.mark.parametrize("dinamico", [False, True])
@pytest.mark.parametrize("descarte", [0, 5, 8])
def test_filtro_em_numpy_faz_a_mesma_conta_de_kf_c(par1, filtro_c, celulas_antigas_e_novas, dinamico, descarte):
    """Os dois núcleos coincidem a menos do arredondamento.

    Com variância inicial 1e4 a conta é mal condicionada nos primeiros períodos: o próprio kf.c, compilado com
    outras opções, muda a log-verossimilhança em cerca de 2e-8 e os estados em 2e-10 (medido nesta máquina).
    Por isso a tolerância de 1e-10 proposta na lacuna L1-M-005 não é atingível por nenhuma segunda
    implementação; as tolerâncias abaixo são escolha (docs/escolhas_de_implementacao.md, E1-03-02).
    """
    _, novas = celulas_antigas_e_novas
    medias, variancias = medias_e_variancias(novas, 30)
    sistema = matrizes_do_sistema(par1.otimizacao.ponto_inicial, dinamico, par1.estimacao.periodo_sazonal)
    ll_c, estado_c, cov_c = filtro_c(medias, variancias, *sistema, par1.filtro.variancia_inicial, descarte)
    ll, estado, cov = filtro.filtra_duas_series(medias, variancias, *sistema, par1.filtro.variancia_inicial, descarte)
    assert ll == pytest.approx(ll_c, abs=1e-6)
    assert np.allclose(estado, estado_c, atol=1e-8, rtol=0)
    assert np.allclose(cov, cov_c, atol=1e-10, rtol=0)


def test_filtro_em_c_recusa_estado_maior_que_o_de_kf_c(filtro_c):
    with pytest.raises(ValueError, match="dimensão até 12"):
        filtro_c(np.zeros((2, 2)), np.ones((2, 2)), np.eye(13), np.eye(13), np.zeros((2, 13)), 1e4, 0)


def test_espaco_de_estados_igual_ao_do_programa_antigo(par1, legado_sim, filtro_c, celulas_antigas_e_novas):
    """Máxima verossimilhança com os mesmos pontos de partida e a mesma semente dos pontos sorteados."""
    antigas, novas = celulas_antigas_e_novas
    oti = par1.otimizacao
    cfg = configuracao_do_ajuste(par1, filtro_c)
    efeito, variancia, parametros = espaco_de_estados_tau_constante(novas, 30, cfg, oti.pontos_sorteados_tau_constante,
                                                                    semente=77)
    efeito_antigo, variancia_antiga, parametros_antigos = legado_sim.estados_constante(antigas, 30, semente=77)
    assert (efeito, variancia) == (efeito_antigo, variancia_antiga) and np.array_equal(parametros, parametros_antigos)
    m3 = espaco_de_estados_reversao_a_media(novas, 12, cfg, oti.phis_iniciais_fixos, 3, semente=78)
    antigo = legado_sim.m3(antigas, 12, semente=78, n_aleat=3)
    assert (m3.efeito, m3.variancia, m3.longo_prazo, m3.variancia_longo_prazo) == antigo[:4]
    assert np.array_equal(m3.parametros, antigo[4]) and np.array_equal(m3.parametros_dos_pontos_fixos, antigo[5])
    assert m3.log_verossimilhanca == antigo[6]


# ----------------------------------------------------------------------------- tarefas do estudo
def _iguais(nova, antiga):
    assert list(nova) == list(antiga)
    for chave in antiga:
        assert nova[chave] == antiga[chave], chave


@pytest.mark.lento
@pytest.mark.parametrize("cenario, r", [("DC", 3), ("EN", 0), ("EN", 150), ("DQ", 1), ("EC", 250), ("DN", 99)])
def test_repeticao_igual_a_do_programa_antigo(par1, legado_sim, filtro_c, cenario, r):
    """Mesma linha do CSV, coluna a coluna, inclusive M3 e as colunas M3f (legado/parte1/sim_cap1.py:217-242)."""
    _iguais(estudo.repeticao(par1, cenario, r, filtro_c), legado_sim.repeticao((cenario, r)))


@pytest.mark.lento
def test_checagem_igual_a_do_programa_antigo(par1, legado_sim, filtro_c):
    _iguais(estudo.checagem_da_otimizacao(par1, "EQ", 2, filtro_c), legado_sim.checagem_inicios(("EQ", 2)))


@pytest.mark.lento
def test_sensibilidade_igual_a_do_programa_antigo(par1, legado_sim, filtro_c, monkeypatch):
    """Oito períodos fora da verossimilhança: o programa antigo troca a variável global DESCARTE (sim_cap1.py:297)."""
    monkeypatch.setattr(legado_sim, "DESCARTE", 8)
    nova = estudo.repeticao(par1, "EQ", 1, filtro_c, par1.filtro.periodos_fora_na_sensibilidade)
    _iguais(nova, legado_sim.repeticao(("EQ", 1)))


@pytest.mark.lento
def test_acompanhamento_diario_igual_ao_do_programa_antigo(par1, legado_sim, filtro_c):
    """Os 30 dias de um cenário, com a solução de cada dia como partida do seguinte (sim_cap1.py:197-214)."""
    novas = estudo.acompanhamento_diario(par1, "DN", filtro_c)
    antigas = legado_sim.diario(("DN", 5000))
    assert len(novas) == len(antigas) == 30
    for nova, antiga in zip(novas, antigas):
        _iguais(nova, antiga)


def test_tarefas_do_estudo(par1):
    """Tarefas do perfil completo: 6 cenários no diário, 4800 repetições, 120 checagens e 1200 de sensibilidade."""
    tarefas = estudo.tarefas_do_estudo(par1)
    por_bloco = {bloco: [t for t in tarefas if t.bloco == bloco] for bloco in estudo.BLOCOS}
    assert {bloco: len(lista) for bloco, lista in por_bloco.items()} == {
        "diario": 6, "repeticoes": 4800, "checagem": 120, "sensibilidade": 1200}
    assert len({t.chave for t in tarefas}) == len(tarefas)
    assert sum(t.cenario == "DC" for t in por_bloco["repeticoes"]) == 2000
    assert sum(t.cenario == "EN" for t in por_bloco["repeticoes"]) == 200


# ----------------------------------------------------------------------------- contra os CSV guardados
SEM_OTIMIZACAO = comparacao.SEM_OTIMIZACAO_NAS_REPETICOES


@pytest.mark.parametrize("cenario", list(CENARIOS))
def test_estimadores_sem_otimizacao_iguais_aos_csv_guardados(par1, guardados_parte1, cenario):
    """Itens 22: linear simples, determinístico, M1, M2, M2c, tau30 e taumed das repetições 0 a 7 e 190 a 199."""
    base, forma = CENARIOS[cenario]
    periodo, grade, dias = par1.estimacao.periodo_sazonal, par1.estimacao.grade_phi, par1.gerador.n_dias
    guardado = do_cenario(guardados_parte1["repeticoes"], cenario)
    for r in list(range(8)) + list(range(190, 200)):
        realizacao = simula_experimento(par1.estudo.semente_base + r, base, forma, par1.gerador)
        celulas = realizacao.celulas
        nova = {"tau30": realizacao.efeito[-1], "taumed": realizacao.efeito.mean()}
        if forma == "C":
            nova["tau_simples"], nova["var_simples"] = estimadores.linear_simples(celulas, dias)
            nova["tau_det"], nova["var_det"] = estimadores.deterministico(celulas, dias, periodo)
        nova["tau_M1"], nova["var_M1"] = estimadores.efeito_por_periodo(celulas, dias)
        for rotulo, centrar in (("M2", False), ("M2c", True)):
            a = estimadores.decaimento_exponencial(celulas, dias, centrar, grade, periodo)
            nova.update({f"tau_{rotulo}": a.efeito, f"var_{rotulo}": a.variancia, f"bar_{rotulo}": a.longo_prazo,
                         f"varbar_{rotulo}": a.variancia_longo_prazo})
        linha = int(np.flatnonzero(guardado["rep"] == r)[0])
        for coluna in SEM_OTIMIZACAO:
            if coluna in nova:
                assert nova[coluna] == pytest.approx(guardado[coluna][linha], abs=TOLERANCIA_CONTRA_OS_CSV), (r, coluna)
            else:
                assert np.isnan(guardado[coluna][linha]), (r, coluna)      # só calculada nos cenários de efeito constante


@pytest.mark.parametrize("cenario", list(CENARIOS))
def test_acompanhamento_diario_sem_otimizacao_igual_ao_csv_guardado(par1, guardados_parte1, cenario):
    """Item 23: as colunas sem otimização do acompanhamento diário, nos 30 dias de cada cenário (180 pares)."""
    base, forma = CENARIOS[cenario]
    periodo, grade = par1.estimacao.periodo_sazonal, par1.estimacao.grade_phi
    realizacao = simula_experimento(par1.estudo.semente_base, base, forma, par1.gerador)
    celulas = realizacao.celulas
    diario = guardados_parte1["diario"]
    for dia in range(1, par1.gerador.n_dias + 1):
        nova = {"tau_t": realizacao.efeito[dia - 1]}
        nova["tau_M1"], nova["var_M1"] = estimadores.efeito_por_periodo(celulas, dia)
        nova["tau_simples"], nova["var_simples"] = estimadores.linear_simples(celulas, dia)
        nova["tau_det"], nova["var_det"] = estimadores.deterministico(celulas, dia, periodo)
        for rotulo, centrar in (("M2", False), ("M2c", True)):
            a = estimadores.decaimento_exponencial(celulas, dia, centrar, grade, periodo)
            nova[f"tau_{rotulo}"], nova[f"var_{rotulo}"] = a.efeito, a.variancia
            if not centrar:
                nova["phi_M2"] = a.phi
        linha = int(np.flatnonzero((diario["cenario"] == cenario) & (diario["dia"] == dia))[0])
        assert set(nova) == set(comparacao.SEM_OTIMIZACAO["diario"])
        for coluna, valor in nova.items():
            assert valor == pytest.approx(diario[coluna][linha], abs=TOLERANCIA_CONTRA_OS_CSV), (dia, coluna)


def test_espaco_de_estados_nos_primeiros_dias_proximo_do_csv_guardado(par1, guardados_parte1, filtro_c):
    """Dias 1 a 6: sem otimização (hiperparâmetros iniciais), o filtro reproduz o CSV a menos do arredondamento
    da máquina original; phi de M3 fica em 0,7 (ctx:2378)."""
    diario = guardados_parte1["diario"]
    celulas = simula_experimento(par1.estudo.semente_base, "D", "C", par1.gerador).celulas
    cfg = configuracao_do_ajuste(par1, filtro_c)
    oti = par1.otimizacao
    for dia in range(1, 7):
        linha = int(np.flatnonzero((diario["cenario"] == "DC") & (diario["dia"] == dia))[0])
        m3 = espaco_de_estados_reversao_a_media(celulas, dia, cfg, oti.phis_iniciais_fixos, oti.pontos_sorteados_m3,
                                                semente=30000 + dia)
        efeito, variancia, _ = espaco_de_estados_tau_constante(celulas, dia, cfg, oti.pontos_sorteados_tau_constante,
                                                               semente=30000 + dia)
        assert m3.efeito == pytest.approx(diario["tau_M3"][linha], abs=1e-7)
        assert m3.variancia == pytest.approx(diario["var_M3"][linha], abs=1e-7)
        assert efeito == pytest.approx(diario["tau_ee"][linha], abs=1e-7)
        assert variancia == pytest.approx(diario["var_ee"][linha], abs=1e-7)
        assert diario["phi_M3"][linha] == pytest.approx(0.7, abs=1e-12)


# ----------------------------------------------------------------------------- comparação com os guardados
def test_comparacao_de_um_arquivo_consigo_mesmo(par1, guardados_parte1):
    resultado = comparacao.compara_com_guardados(guardados_parte1, guardados_parte1, par1)
    assert resultado["divergencias"] == []
    assert resultado["blocos"]["repeticoes"]["linhas_comuns"] == 4800
    assert all(m["confere"] for m in resultado["medidas"])
    assert all(valor in (0.0, None) for bloco in resultado["blocos"].values()
               for valor in bloco["maior_diferenca_por_coluna"].values())


def test_comparacao_acusa_coluna_sem_otimizacao_alterada(par1, guardados_parte1):
    alterados = dict(guardados_parte1)
    alterados["repeticoes"] = {nome: valores.copy() for nome, valores in guardados_parte1["repeticoes"].items()}
    alterados["repeticoes"]["tau_M1"][10] += 1e-6
    alterados["repeticoes"]["tau_M3"][:200] += 0.02          # desloca M3 em DC: a REQM muda na terceira casa
    resultado = comparacao.compara_com_guardados(alterados, guardados_parte1, par1)
    assert any("tau_M1" in texto for texto in resultado["divergencias"])
    assert any(texto.startswith("DC M3 reqm") for texto in resultado["divergencias"])
