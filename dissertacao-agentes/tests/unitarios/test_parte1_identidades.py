"""Identidades e casos-limite da Parte 1 (fluxo/parte1/especificacao.md, Seção 7, itens 11 a 21).

`ctx:N` é contexto/dissertacao_AnaOvidio.txt:N. Os testes usam o filtro em NumPy (sem compilador), salvo os
que comparam os dois núcleos.
"""
import numpy as np
import pytest
from scipy.stats import multivariate_normal

from abssm.parte1 import estimadores, exemplo_filtro, exemplos
from abssm.parte1.espaco_estados import (ajusta_por_maxima_verossimilhanca, configuracao_do_ajuste,
                                         espaco_de_estados_tau_constante, matrizes_do_sistema)
from abssm.parte1.filtro import filtra_duas_series
from abssm.parte1.gerador import (media_de_unidades_por_dia, sazonalidade, simula_experimento, trajetoria_do_efeito)
from abssm.parte1.parametros import CENARIOS

S = 7       # período sazonal do estudo (ctx:2321)


@pytest.fixture(scope="module")
def realizacao(par1):
    """Repetição 0 do cenário EN, com as unidades guardadas."""
    return simula_experimento(par1.estudo.semente_base, "E", "N", par1.gerador, guarda_unidades=True)


def _regressao_por_unidade(realizacao, dia, colunas_do_tratamento):
    """Mínimos quadrados com as unidades dos dias 1 a `dia`: coeficientes, SQR e matriz (X'X)^{-1}."""
    blocos, respostas = [], []
    for k in range(dia):
        atribuicao, metrica = realizacao.unidades[k]
        n = len(metrica)
        sazonais = np.tile(np.eye(S)[k % S][1:], (n, 1))
        blocos.append(np.column_stack(colunas_do_tratamento(atribuicao.astype(float), k)
                                      + [np.ones(n), np.full(n, k + 1.0), sazonais]))
        respostas.append(metrica)
    desenho, resposta = np.vstack(blocos), np.concatenate(respostas)
    coeficientes = np.linalg.lstsq(desenho, resposta, rcond=None)[0]
    residuos = resposta - desenho @ coeficientes
    return coeficientes, residuos @ residuos, np.linalg.inv(desenho.T @ desenho), len(resposta) - desenho.shape[1]


# ----------------------------------------------------------------------------- itens 11 e 12: regressões
def test_diferenca_de_medias_e_coeficiente_da_regressao(realizacao):
    """(2.5) e Apêndice A.1/A.2: coeficiente de W com intercepto = diferença de médias; (2.10) = sigma2 (X'X)^{-1}."""
    dia = 12
    atribuicao = np.concatenate([realizacao.unidades[k][0] for k in range(dia)]).astype(float)
    metrica = np.concatenate([realizacao.unidades[k][1] for k in range(dia)])
    desenho = np.column_stack([atribuicao, np.ones(len(metrica))])
    coeficientes = np.linalg.lstsq(desenho, metrica, rcond=None)[0]
    residuos = metrica - desenho @ coeficientes
    variancia = residuos @ residuos / (len(metrica) - 2) * np.linalg.inv(desenho.T @ desenho)[0, 0]
    efeito, variancia_estimada = estimadores.linear_simples(realizacao.celulas, dia)
    assert efeito == pytest.approx(coeficientes[0], abs=1e-11)
    assert efeito == pytest.approx(metrica[atribuicao == 1].mean() - metrica[atribuicao == 0].mean(), abs=1e-12)
    assert variancia_estimada == pytest.approx(variancia, rel=1e-10)


def test_fwl_e_o_coeficiente_da_regressao_completa(par1):
    """(2.14) é o coeficiente de W na regressão completa; (2.15) e (2.16) dão a mesma variância (ctx:6137-6140)."""
    cfg = par1.exemplos_lineares
    r = exemplos.exemplo_frisch_waugh_lovell(cfg)
    tempo = r["tempo"]
    seno, cosseno = np.sin(2 * np.pi * tempo / cfg.periodo_do_ciclo), np.cos(2 * np.pi * tempo / cfg.periodo_do_ciclo)
    desenho = np.column_stack([r["atribuicao"], np.ones(len(tempo)), tempo, seno, cosseno])
    coeficientes = np.linalg.lstsq(desenho, r["y"], rcond=None)[0]
    assert r["efeito"] == pytest.approx(coeficientes[0], abs=1e-10)
    n_tratamento = r["atribuicao"].sum()
    n_controle = len(tempo) - n_tratamento
    pela_2_16 = cfg.variancia_do_erro / (n_tratamento * n_controle / len(tempo) * (1 - r["r2_da_atribuicao"]))
    assert r["variancia_teorica"] == pytest.approx(pela_2_16, rel=1e-12)
    assert r["variancia_teorica"] == pytest.approx(np.linalg.inv(desenho.T @ desenho)[0, 0], rel=1e-10)


# ----------------------------------------------------------------------------- item 13: forma agregada (2.23)
def _so_atribuicao(atribuicao, _dia):
    return [atribuicao]


def test_mqo_nas_celulas_igual_a_regressao_por_unidade(realizacao):
    """Mínimos quadrados nas médias por célula, ponderados por n, dão o mesmo que a regressão por unidade."""
    dia = 20
    coeficientes, sqr, inversa, graus = _regressao_por_unidade(realizacao, dia, _so_atribuicao)
    ajuste = estimadores.mqo_nas_celulas(realizacao.celulas, dia, estimadores._coluna_da_atribuicao, S)
    assert np.allclose(ajuste.coeficientes, coeficientes, atol=1e-8)
    assert ajuste.soma_quadrados_residuos == pytest.approx(sqr, rel=1e-10)
    assert ajuste.graus_de_liberdade == graus
    efeito, variancia = estimadores.deterministico(realizacao.celulas, dia, S)
    assert efeito == pytest.approx(coeficientes[0], abs=1e-9)
    assert variancia == pytest.approx(sqr / graus * inversa[0, 0], rel=1e-8)


def test_decaimento_nas_celulas_igual_a_regressao_por_unidade(realizacao, par1):
    """M2 com phi dado: colunas W e W phi^(dia - 1) nas células dão o mesmo que com as unidades (equação (2.45))."""
    dia, phi = 30, 0.8

    def colunas(atribuicao, k):
        return [atribuicao, atribuicao * phi ** k]

    coeficientes, sqr, _, _ = _regressao_por_unidade(realizacao, dia, colunas)
    ajuste = estimadores.mqo_nas_celulas(realizacao.celulas, dia, estimadores._colunas_do_decaimento(phi, False), S)
    assert np.allclose(ajuste.coeficientes, coeficientes, atol=1e-7)
    assert ajuste.soma_quadrados_residuos == pytest.approx(sqr, rel=1e-10)


# ----------------------------------------------------------------------------- item 14: sazonalidade (2.20)
def test_soma_de_um_ciclo_sazonal_e_zero(par1):
    """Propagada pela transição sem choque, a soma dos efeitos sazonais de um ciclo é zero (ctx:1581)."""
    perfil = np.array(par1.gerador.perfil_semanal)
    assert abs(perfil.sum()) < 1e-12                                              # ctx:2321
    transicao, _, observacao = matrizes_do_sistema(np.zeros(3), False, S)
    estado = np.zeros(S + 2)
    estado[2:S + 1] = perfil[S - 2::-1]                  # gama_t, ..., gama_{t-s+2}, com gama_t = perfil[5]
    sazonais = []
    for _ in range(2 * S):
        estado = transicao @ estado
        sazonais.append(observacao[0] @ estado)
    esperado = [perfil[(S - 1 + k) % S] for k in range(2 * S)]      # depois de perfil[5] vem perfil[6], perfil[0], ...
    assert np.allclose(sazonais, esperado, atol=1e-12)
    assert abs(sum(sazonais[:S])) < 1e-12


# ----------------------------------------------------------------------------- item 15: média dos contrastes (2.33)
def test_efeito_filtrado_e_a_media_dos_contrastes_no_modelo_reduzido(par1):
    cfg = par1.exemplo_filtro
    _, medias = exemplo_filtro.gera_dados(cfg)
    f = exemplo_filtro.filtra_modelo_reduzido(medias, exemplo_filtro.variancias_constantes(cfg), cfg.variancia_choque_nivel)
    periodos = np.arange(1, cfg.n_periodos + 1)
    contrastes = medias[:, 1] - medias[:, 0]
    assert np.allclose(f.estado_filtrado[:, 1], np.cumsum(contrastes) / periodos, atol=1e-12)
    assert np.allclose(f.cov_filtrada[:, 1, 1], 0.10 / periodos, atol=1e-14)                  # ctx:1886
    assert np.allclose(f.ganho[:, 1], np.c_[-1 / periodos, 1 / periodos], atol=1e-12)        # ctx:1863


def test_efeito_filtrado_e_a_media_dos_contrastes_no_modelo_completo(par1):
    """Com tau constante, H constante, sem período anterior e inicialização difusa (ctx:1897-1899).

    Com variância inicial 1e4 a igualdade vale a menos de um termo da ordem de 1/kappa (1e-7 neste caso).
    """
    gerador = np.random.default_rng(1)
    n_dias, variancia_da_media = 30, 0.004
    medias = 10 + gerador.normal(0, 0.3, (n_dias, 2))
    medias[:, 1] += 0.25
    variancias = np.full((n_dias, 2), variancia_da_media)
    sistema = matrizes_do_sistema(np.array([0.3, 0.01, 0.05]), False, S)
    _, estado, covariancia = filtra_duas_series(medias, variancias, *sistema, par1.filtro.variancia_inicial, 5)
    assert estado[S + 1] == pytest.approx((medias[:, 1] - medias[:, 0]).mean(), abs=1e-6)
    assert covariancia[S + 1, S + 1] == pytest.approx(2 * variancia_da_media / n_dias, abs=1e-9)


# ----------------------------------------------------------------------------- item 16: Joseph e (I - KC)P
def test_forma_de_joseph_coincide_com_a_forma_simples(par1):
    """kf.c usa a forma de Joseph; o texto escreve P = (I - KC)P em (2.27): mesma matriz (divergência D1)."""
    cfg = par1.exemplo_filtro
    _, medias = exemplo_filtro.gera_dados(cfg)
    variancias = exemplo_filtro.variancias_constantes(cfg)
    simples = exemplo_filtro.filtra_modelo_reduzido(medias, variancias, cfg.variancia_choque_nivel, variancia_inicial=1e4)
    _, estado, covariancia = filtra_duas_series(medias, variancias, exemplo_filtro.TRANSICAO,
                                                exemplo_filtro.cov_do_choque(cfg.variancia_choque_nivel),
                                                exemplo_filtro.OBSERVACAO, 1e4, 0)
    assert np.allclose(estado, simples.estado_filtrado[-1], atol=1e-9)
    assert np.allclose(covariancia, simples.cov_filtrada[-1], atol=1e-9)


# ----------------------------------------------------------------------------- item 17: verossimilhança (2.28)
@pytest.mark.parametrize("dinamico, parametros", [(False, [0.3, 0.05, 0.1]), (True, [0.3, 0.05, 0.1, 0.05, 0.8])])
def test_verossimilhanca_e_a_densidade_normal_conjunta(dinamico, parametros):
    """(2.28) sem períodos excluídos = log da densidade normal conjunta das 2T médias, em um caso pequeno."""
    gerador = np.random.default_rng(1)
    n_periodos, variancia_inicial = 4, 50.0
    medias = gerador.normal(10, 1, (n_periodos, 2))
    variancias = np.abs(gerador.normal(0.01, 0.002, (n_periodos, 2)))
    transicao, cov_choques, observacao = matrizes_do_sistema(np.array(parametros), dinamico, S)
    covs_do_estado = [variancia_inicial * np.eye(len(transicao))]
    for _ in range(1, n_periodos):
        covs_do_estado.append(transicao @ covs_do_estado[-1] @ transicao.T + cov_choques)
    conjunta = np.zeros((2 * n_periodos, 2 * n_periodos))
    for t in range(n_periodos):
        for s in range(t, n_periodos):
            bloco = observacao @ covs_do_estado[t] @ np.linalg.matrix_power(transicao.T, s - t) @ observacao.T
            if s == t:
                bloco = bloco + np.diag(variancias[t])
            conjunta[2 * t:2 * t + 2, 2 * s:2 * s + 2] = bloco
            conjunta[2 * s:2 * s + 2, 2 * t:2 * t + 2] = bloco.T
    referencia = multivariate_normal(np.zeros(2 * n_periodos), conjunta).logpdf(medias.ravel())
    log_verossimilhanca, _, _ = filtra_duas_series(medias, variancias, transicao, cov_choques, observacao,
                                                   variancia_inicial, 0)
    assert log_verossimilhanca == pytest.approx(referencia, abs=1e-7)


def test_periodos_fora_da_verossimilhanca_so_tiram_termos(par1, realizacao):
    """Excluir períodos muda a verossimilhança e não muda os estados filtrados (kf.c:29)."""
    cfg = configuracao_do_ajuste(par1, filtra_duas_series)
    from abssm.parte1.espaco_estados import medias_e_variancias
    medias, variancias = medias_e_variancias(realizacao.celulas, 30)
    sistema = matrizes_do_sistema(cfg.ponto_inicial, True, S)
    ll5, estado5, cov5 = filtra_duas_series(medias, variancias, *sistema, 1e4, 5)
    ll8, estado8, cov8 = filtra_duas_series(medias, variancias, *sistema, 1e4, 8)
    assert np.array_equal(estado5, estado8) and np.array_equal(cov5, cov8)
    assert ll5 != ll8


def test_determinante_nao_positivo_devolve_menos_infinito():
    """Se det F_t não é positivo, a log-verossimilhança é -infinito (kf.c:21)."""
    sistema = matrizes_do_sistema(np.array([0.1, 0.1, 0.1]), False, S)
    medias, variancias = np.ones((3, 2)), np.tile([-1e9, 1.0], (3, 1))      # F_00 negativo: determinante negativo
    assert filtra_duas_series(medias, variancias, *sistema, 1e4, 0)[0] == -np.inf


# ----------------------------------------------------------------------------- item 18: dimensões e bloco (2.52)
def test_dimensoes_e_bloco_do_efeito():
    transicao, cov_choques, observacao = matrizes_do_sistema(np.array([0.3, 0.2, 0.1]), False, S)
    assert transicao.shape == (9, 9) and observacao.shape == (2, 9)                      # s + 2 (ctx:1623)
    assert observacao.tolist() == [[1, 0, 1, 0, 0, 0, 0, 0, 0], [1, 0, 1, 0, 0, 0, 0, 0, 1]]   # (2.24), t0 = 1
    assert transicao[8].tolist() == [0] * 8 + [1] and cov_choques[8, 8] == 0             # tau constante, sem choque
    assert np.allclose(np.diag(cov_choques)[:3], [0.09, 0.04, 0.01])
    assert transicao[:2, :2].tolist() == [[1, 1], [0, 1]]                                 # (2.18)-(2.19)
    assert transicao[2, 2:8].tolist() == [-1] * 6                                         # (2.20)
    phi = 0.8
    transicao, cov_choques, observacao = matrizes_do_sistema(np.array([0.3, 0.2, 0.1, 0.05, np.log(phi / (1 - phi))]),
                                                             True, S)
    assert transicao.shape == (10, 10)                                                    # s + 3 (ctx:2152)
    assert np.allclose(transicao[8:, 8:], [[phi, 1 - phi], [0, 1]])                       # (2.52)
    assert np.all(observacao[:, 9] == 0)                                                  # coluna de tau_bar nula
    assert cov_choques[8, 8] == pytest.approx(0.05 ** 2) and cov_choques[9, 9] == 0


# ----------------------------------------------------------------------------- item 19: primeiros dias
def test_com_um_dia_os_modelos_de_tau_constante_dao_o_contraste(par1, realizacao):
    """ctx:2410-2412: com um único dia os três modelos coincidem com D_1 (o espaço de estados, a menos de 1/kappa)."""
    celulas = realizacao.celulas
    contraste = celulas.media[0, 1] - celulas.media[0, 0]
    assert estimadores.linear_simples(celulas, 1)[0] == pytest.approx(contraste, abs=1e-12)
    assert estimadores.deterministico(celulas, 1, S)[0] == pytest.approx(contraste, abs=1e-10)
    cfg = configuracao_do_ajuste(par1, filtra_duas_series)
    efeito, _, _ = espaco_de_estados_tau_constante(celulas, 1, cfg, par1.otimizacao.pontos_sorteados_tau_constante)
    assert efeito == pytest.approx(contraste, abs=1e-4)


@pytest.mark.parametrize("dia", [1, 2])
@pytest.mark.parametrize("centrar", [False, True])
def test_nos_dias_1_e_2_m2_e_m2c_coincidem_com_m1(par1, realizacao, dia, centrar):
    """ctx:2383: com a solução de norma mínima, M2 e M2c dão a estimativa e a variância de M1."""
    efeito_m1, variancia_m1 = estimadores.efeito_por_periodo(realizacao.celulas, dia)
    ajuste = estimadores.decaimento_exponencial(realizacao.celulas, dia, centrar, par1.estimacao.grade_phi, S)
    assert ajuste.efeito == pytest.approx(efeito_m1, abs=1e-9)
    assert ajuste.variancia == pytest.approx(variancia_m1, rel=1e-8)


@pytest.mark.parametrize("dia", [1, 6])
def test_ate_o_dia_6_os_hiperparametros_ficam_nos_valores_iniciais(par1, realizacao, dia):
    """ctx:2377-2378: a máxima verossimilhança só é aplicada a partir do dia 7 (phi fica em 0,7)."""
    cfg = configuracao_do_ajuste(par1, filtra_duas_series)
    ajuste = ajusta_por_maxima_verossimilhanca(realizacao.celulas, dia, cfg.ponto_inicial, True, cfg,
                                               par1.otimizacao.phis_iniciais_fixos, semente=1, n_sorteados=2)
    assert np.array_equal(ajuste.parametros, cfg.ponto_inicial)
    assert np.array_equal(ajuste.parametros_dos_pontos_fixos, cfg.ponto_inicial)


# ----------------------------------------------------------------------------- item 20: mesmas sementes
@pytest.mark.parametrize("base", ["D", "E"])
def test_m1_coincide_nos_cenarios_constante_e_queda_linear(par1, base):
    """Nota de rodapé de ctx:2625-2626: mesmas sementes e efeito 0,25 no dia 30 nos dois cenários."""
    constante = simula_experimento(par1.estudo.semente_base + 3, base, "C", par1.gerador)
    queda = simula_experimento(par1.estudo.semente_base + 3, base, "Q", par1.gerador)
    assert np.array_equal(constante.celulas.n, queda.celulas.n)
    assert np.array_equal(constante.celulas.media[:, 0], queda.celulas.media[:, 0])          # o controle não muda
    assert np.array_equal(constante.celulas.media[-1], queda.celulas.media[-1])              # dia 30: efeito 0,25
    assert np.allclose(constante.celulas.soma_quadrados, queda.celulas.soma_quadrados, rtol=1e-12)
    m1_constante = estimadores.efeito_por_periodo(constante.celulas, 30)
    m1_queda = estimadores.efeito_por_periodo(queda.celulas, 30)
    assert m1_constante[0] == m1_queda[0] and m1_constante[1] == pytest.approx(m1_queda[1], rel=1e-12)


# ----------------------------------------------------------------------------- item 21: gerador
def test_calendario_do_gerador(par1):
    """Dia 1 é segunda-feira; fator 1,3 de sexta a domingo, isto é, nos dias 5, 6, 7, 12, ... (ctx:2317, ctx:2322)."""
    ger = par1.gerador
    medias = media_de_unidades_por_dia(ger)
    com_fator = [dia for dia in range(1, ger.n_dias + 1) if medias[dia - 1] == ger.media_de_unidades * 1.3]
    assert com_fator == [5, 6, 7, 12, 13, 14, 19, 20, 21, 26, 27, 28]
    assert all(medias[dia - 1] == 400 for dia in range(1, 31) if dia not in com_fator)
    sazonal = sazonalidade(ger)
    assert sazonal[:8].tolist() == [-1.0, -1.2, -0.9, -0.4, 0.7, 1.7, 1.1, -1.0]
    # regra do código antigo (legado/parte1/sim_cap1.py:58): fator quando gama_t > 0; dá os mesmos dias
    assert com_fator == [dia for dia in range(1, 31) if sazonal[dia - 1] > 0]


def test_trajetorias_do_efeito(par1):
    ger = par1.gerador
    gerador = np.random.default_rng(0)
    assert np.all(trajetoria_do_efeito("C", ger, gerador) == 0.25)
    queda = trajetoria_do_efeito("Q", ger, gerador)
    assert queda[0] == pytest.approx(0.55) and queda[13] == pytest.approx(0.25 + 0.30 / 14)
    assert np.all(queda[14:] == 0.25)                                    # constante a partir do dia 15 (ctx:2330-2331)
    assert gerador.bit_generator.state == np.random.default_rng(0).bit_generator.state      # C e Q não sorteiam
    novidade = trajetoria_do_efeito("N", ger, gerador)
    assert novidade[0] == pytest.approx(0.25 + 0.30)                     # d_1 = 0,30 (ctx:2328)
    referencia = np.random.default_rng(0)
    desvio = 0.30
    for k in range(1, ger.n_dias):
        desvio = 0.8 * desvio + referencia.normal(0, 0.02)
        assert novidade[k] == pytest.approx(0.25 + desvio, abs=1e-15)


def test_celulas_resumem_as_unidades(realizacao):
    """As estatísticas por dia e grupo são as das unidades geradas, e guardar as unidades não muda os sorteios."""
    for k in (0, 11, 29):
        atribuicao, metrica = realizacao.unidades[k]
        for grupo in (0, 1):
            valores = metrica[atribuicao == grupo]
            assert realizacao.celulas.n[k, grupo] == len(valores)
            assert realizacao.celulas.media[k, grupo] == valores.mean()
            assert realizacao.celulas.soma_quadrados[k, grupo] == ((valores - valores.mean()) ** 2).sum()


def test_mesma_semente_mesma_realizacao(par1, realizacao):
    outra = simula_experimento(par1.estudo.semente_base, "E", "N", par1.gerador)
    assert outra.unidades is None
    for nome in ("n", "media", "soma_quadrados"):
        assert np.array_equal(getattr(outra.celulas, nome), getattr(realizacao.celulas, nome))
    assert np.array_equal(outra.efeito, realizacao.efeito)


def test_seis_cenarios():
    assert list(CENARIOS) == ["DC", "DN", "DQ", "EC", "EN", "EQ"]                          # Tabela 2.5 (ctx:2341-2346)
