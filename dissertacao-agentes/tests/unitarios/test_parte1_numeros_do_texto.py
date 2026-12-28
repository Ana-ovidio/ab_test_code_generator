"""Números determinísticos impressos no texto da Parte 1 (Capítulo 2 e Apêndice A).

O código deve reproduzi-los no arredondamento impresso (fluxo/parte1/especificacao.md, Seção 7, itens 1 a 10).
`ctx:N` é contexto/dissertacao_AnaOvidio.txt:N. As Tabelas 2.6 a 2.8 e os números do texto corrido são
recalculados dos CSV guardados em legado/parte1 (os números das tabelas do texto).
"""
import math
from fractions import Fraction

import numpy as np
import pytest

from abssm.parte1 import exemplo_filtro, exemplos, numeros, tabelas
from abssm.parte1.espaco_estados import phi_do_logit
from abssm.parte1.numeros import meia_vida


def arredonda(valor, casas):
    return tabelas.arredonda_meio_para_cima(float(valor), casas)


# ----------------------------------------------------------------------------- exemplo motivador (ctx:1125-1137)
@pytest.mark.parametrize("chave, casas, impresso", [
    ("desvio_da_diferenca_diaria", 2, 0.15), ("sabado_menos_terca", 1, 2.9), ("tendencia_acumulada", 2, 0.87),
    ("efeito_medio_primeira_semana", 2, 0.42), ("efeito_medio_total", 2, 0.30)])
def test_exemplo_motivador(par1, chave, casas, impresso):
    assert round(exemplos.exemplo_motivador(par1.exemplo_motivador)[chave], casas) == impresso


# ----------------------------------------------------------------------------- Seção 2.1.5 (ctx:1332-1391)
def test_exemplo_2_1_5_dados(par1):
    r = exemplos.exemplo_diferenca_de_medias(par1.exemplos_lineares)
    assert np.round(r["y"], 2).tolist() == [1.20, 2.30, 1.80, 2.70, 2.35, 1.75, 2.85, 2.05]      # ctx:1333-1340


@pytest.mark.parametrize("chave, casas, impresso", [
    ("media_controle", 2, 2.00), ("media_tratamento", 2, 2.25), ("efeito", 2, 0.25), ("variancia_teorica", 2, 0.50),
    ("erro_padrao_teorico", 2, 0.71), ("soma_quadrados_residuos", 2, 1.92), ("variancia_residual", 2, 0.32),
    ("variancia_estimada", 2, 0.16), ("erro_padrao_estimado", 2, 0.40)])
def test_exemplo_2_1_5_contas(par1, chave, casas, impresso):
    assert round(exemplos.exemplo_diferenca_de_medias(par1.exemplos_lineares)[chave], casas) == impresso


# ----------------------------------------------------------------------------- Seção 2.2.3 (ctx:1493-1522)
def test_exemplo_2_2_3_dados_e_residuos(par1):
    r = exemplos.exemplo_frisch_waugh_lovell(par1.exemplos_lineares)
    assert r["y"].tolist() == [2.80, 5.13, 5.35, 6.48, 6.20, 6.15, 7.65, 7.22]                    # ctx:1494-1501
    assert np.round(r["atribuicao_residual"], 3).tolist() == [-0.399, 0.524, 0.457, -0.582, -0.582, 0.457, 0.524,
                                                              -0.399]                             # ctx:1510
    assert np.round(r["y_residual"], 3).tolist() == [-0.245, 0.505, -0.326, 0.255, -0.232, -0.400, 0.796,
                                                     -0.352]                                      # ctx:1511


@pytest.mark.parametrize("chave, casas, impresso", [
    ("numerador", 4, 0.5745), ("denominador", 4, 1.9614), ("efeito", 3, 0.293), ("r2_da_atribuicao", 4, 0.0193),
    ("denominador", 3, 1.961), ("variancia_teorica", 3, 0.510), ("erro_padrao_teorico", 3, 0.714),
    ("variancia_residual", 2, 0.43), ("variancia_estimada", 2, 0.22)])
def test_exemplo_2_2_3_contas(par1, chave, casas, impresso):
    r = exemplos.exemplo_frisch_waugh_lovell(par1.exemplos_lineares)
    assert round(r[chave], casas) == impresso
    assert r["graus_de_liberdade"] == 3                                                           # ctx:1521


# ----------------------------------------------------------------------------- Tabela 2.2 (ctx:1818-1824)
TABELA_2_2 = [(10.00, 10.11, 10.54, 0.43), (10.03, 10.32, 10.59, 0.27), (9.78, 9.87, 9.95, 0.08),
              (10.06, 10.19, 10.44, 0.25), (9.77, 9.78, 9.86, 0.08), (9.41, 9.37, 9.72, 0.35)]


@pytest.fixture(scope="module")
def exemplo(par1):
    return exemplo_filtro.resultados_do_exemplo(par1.exemplo_filtro)


def test_tabela_2_2(exemplo):
    for t, (nivel, controle, tratamento, contraste) in enumerate(TABELA_2_2):
        assert (exemplo["nivel"][t], exemplo["medias"][t, 0], exemplo["medias"][t, 1]) == (nivel, controle, tratamento)
        assert round(exemplo["contrastes"][t], 2) == contraste


# ----------------------------------------------------------------------------- Tabela 2.3 (ctx:1856-1862)
# inovações (controle, tratamento), linha do nível, linha do efeito, nível e efeito filtrados, P_mumu predita,
# P_mumu filtrada, P_tautau filtrada
TABELA_2_3 = [
    (None, None, (1.000, 0.000), (-1.000, 1.000), 10.110, 0.4300, math.inf, 0.0500, 0.1000),
    (0.210, 0.050, (0.667, 0.167), (-0.500, 0.500), 10.258, 0.3500, 0.1500, 0.0333, 0.0500),
    (-0.388, -0.658, (0.581, 0.248), (-0.333, 0.333), 9.870, 0.2600, 0.1333, 0.0290, 0.0333),
    (0.320, 0.310, (0.539, 0.289), (-0.250, 0.250), 10.132, 0.2575, 0.1290, 0.0270, 0.0250),
    (-0.352, -0.530, (0.514, 0.314), (-0.200, 0.200), 9.785, 0.2220, 0.1270, 0.0257, 0.0200),
    (-0.415, -0.287, (0.498, 0.331), (-0.167, 0.167), 9.483, 0.2433, 0.1257, 0.0249, 0.0167)]


@pytest.mark.parametrize("t", range(6))
def test_tabela_2_3(exemplo, t):
    v0, v1, linha_nivel, linha_efeito, nivel, efeito, predita, filtrada, variancia_efeito = TABELA_2_3[t]
    f = exemplo["trajetoria"]
    if v0 is not None:
        assert (round(f.inovacao[t, 0], 3), round(f.inovacao[t, 1], 3)) == (v0, v1)
    assert tuple(np.round(f.ganho[t, 0], 3)) == linha_nivel
    assert tuple(np.round(f.ganho[t, 1], 3)) == linha_efeito
    assert (round(f.estado_filtrado[t, 0], 3), round(f.estado_filtrado[t, 1], 4)) == (nivel, efeito)
    assert f.cov_predita[t, 0, 0] == predita if math.isinf(predita) else round(f.cov_predita[t, 0, 0], 4) == predita
    assert (round(f.cov_filtrada[t, 0, 0], 4), round(f.cov_filtrada[t, 1, 1], 4)) == (filtrada, variancia_efeito)


def test_tabelas_2_2_e_2_3_em_latex(exemplo):
    """As linhas gravadas trazem as células do texto, com vírgula decimal."""
    dados = tabelas.tabela_dados_do_exemplo(exemplo["nivel"], exemplo["medias"])
    assert dados[0] == "1 & $10{,}00$ & $10{,}11$ & $10{,}54$ & $0{,}43$ \\\\"
    filtro = tabelas.tabela_filtro_do_exemplo(exemplo["trajetoria"])
    assert filtro[0].startswith("1 & --- & --- & ($1{,}000$; $0{,}000$) & ($-1{,}000$; $1{,}000$) & $10{,}110$")
    assert "$\\infty$ / $0{,}0500$ & $0{,}1000$" in filtro[0]
    assert filtro[5] == ("6 & $-0{,}415$ & $-0{,}287$ & ($0{,}498$; $0{,}331$) & ($-0{,}167$; $0{,}167$) & $9{,}483$ & "
                         "$0{,}2433$ & $0{,}1257$ / $0{,}0249$ & $0{,}0167$ \\\\")


def test_equacao_2_32_periodo_1(exemplo):
    """a_{1|1} = (10,11; 0,43) e P_{1|1} = [[0,05, -0,05], [-0,05, 0,10]] (ctx:1835-1844)."""
    f = exemplo["trajetoria"]
    assert np.round(f.estado_filtrado[0], 2).tolist() == [10.11, 0.43]
    assert np.round(f.cov_filtrada[0], 2).tolist() == [[0.05, -0.05], [-0.05, 0.10]]


def test_apendice_a5_em_fracoes_exatas(exemplo):
    """(A.10)-(A.12): P_{2|1}, F_2^{-1}, K_2 e P_{2|2} (ctx:6142-6210; especificação, Seção 2)."""
    exato = exemplo["periodo_2_exato"]
    F = Fraction
    assert exato["P21"] == [[F(3, 20), F(-1, 20)], [F(-1, 20), F(1, 10)]]
    assert exato["Finv"] == [[F(20, 3), F(-10, 3)], [F(-10, 3), F(20, 3)]]          # (10/3) [[2, -1], [-1, 2]]
    assert exato["K2"] == [[F(2, 3), F(1, 6)], [F(-1, 2), F(1, 2)]]
    assert exato["P22"] == [[F(1, 30), F(-1, 40)], [F(-1, 40), F(1, 20)]]
    # ctx:1850: mu = 10,258, tau = 0,35, P_tautau = 0,05
    assert (round(float(exato["a22"][0]), 3), float(exato["a22"][1]), float(exato["P22"][1][1])) == (10.258, 0.35, 0.05)


def test_ganho_do_periodo_1_com_variancia_inicial_finita(exemplo):
    """Com kappa = 1e4, as entradas de K_1 diferem de C^{-1} em menos de 2e-5 (ctx:1833)."""
    diferenca = np.abs(exemplo["ganho_do_periodo_1_com_variancia_finita"] - np.array([[1.0, 0.0], [-1.0, 1.0]]))
    assert diferenca.max() < 2e-5


def test_intervalo_do_ultimo_periodo(exemplo):
    """tau_{6|6} = 0,2433 e intervalo 0,243 +- 0,253 (ctx:1887)."""
    assert round(exemplo["efeito_final"], 4) == 0.2433
    assert (round(exemplo["efeito_final"], 3), round(exemplo["meia_largura_do_intervalo"], 3)) == (0.243, 0.253)


def test_regime_estacionario(par1):
    """P_mumu converge para 0,021 e a soma da linha do nível, para 0,83 (ctx:1893-1895)."""
    cfg = par1.exemplo_filtro
    variancia, soma, periodos = exemplo_filtro.regime_estacionario(
        cfg.variancia_da_media, cfg.variancia_choque_nivel, cfg.tolerancia_do_regime_estacionario,
        cfg.maximo_de_periodos_do_regime)
    assert (round(variancia, 3), round(soma, 2)) == (0.021, 0.83)
    assert periodos < cfg.maximo_de_periodos_do_regime
    # forma fechada do limite, só para conferir a iteração: P = (raiz(2) - 1)/20 e soma = 2 (raiz(2) - 1)
    assert variancia == pytest.approx((math.sqrt(2) - 1) / 20, abs=1e-6)
    assert soma == pytest.approx(2 * (math.sqrt(2) - 1), abs=1e-9)


def test_regime_estacionario_sem_convergencia_e_erro(par1):
    cfg = par1.exemplo_filtro
    with pytest.raises(RuntimeError, match="maximo_de_periodos_do_regime"):
        exemplo_filtro.regime_estacionario(cfg.variancia_da_media, cfg.variancia_choque_nivel, 1e-12, 50)


# ----------------------------------------------------------------------------- constantes da Seção 2.5.4
def test_meia_vida_e_erros_de_monte_carlo():
    assert round(meia_vida(0.8), 1) == 3.1                                              # ctx:2005
    assert round(numeros.erro_padrao_da_razao_de_variancias(2000), 2) == 0.03          # ctx:2404
    assert round(100 * numeros.erro_padrao_de_proporcao(0.95, 2000), 1) == 0.5         # ctx:2403


def test_limites_da_busca_e_grade(par1):
    oti = par1.otimizacao
    assert round(oti.limites_do_desvio[1], 2) == 4.48 and oti.limites_do_desvio[0] == 0          # ctx:2361
    phi_min, phi_max = (float(phi_do_logit(limite)) for limite in oti.limites_logit_phi)
    assert (round(phi_min, 3), round(phi_max, 3)) == (0.018, 0.993)                              # ctx:2362
    faixa = [float(phi_do_logit(limite)) for limite in oti.faixa_do_logit_sorteado]
    assert [round(phi, 2) for phi in faixa] == [0.03, 0.99]                                      # ctx:2368
    grade = par1.estimacao.grade_phi
    assert len(grade) == 49 and grade[0] == 0.02 and grade[-1] == 0.98                           # ctx:2356
    assert np.allclose(np.diff(grade), 0.02)
    assert np.allclose(oti.ponto_inicial[:4] ** 2, [0.02, 1e-4, 1e-3, 1e-3])                     # ctx:2362
    assert float(phi_do_logit(oti.ponto_inicial[4])) == pytest.approx(0.7)


# ----------------------------------------------------------------------------- Tabelas 2.6 a 2.8 (CSV guardados)
TABELA_2_6 = {      # ctx:2461-2466: REQM, razão de variâncias, cobertura
    ("DC", "simples"): ("0,033", "0,99", "95,1"), ("DC", "det"): ("0,026", "1,00", "94,9"),
    ("DC", "ee"): ("0,026", "0,98", "94,8"), ("EC", "simples"): ("0,034", "1,05", "95,3"),
    ("EC", "det"): ("0,027", "0,99", "95,5"), ("EC", "ee"): ("0,026", "0,98", "95,2")}
TABELA_2_7 = {      # ctx:2583-2588: REQM (cobertura) de M1, M2, M2c, M3
    "DC": "0,161 (92,5%) 0,042 (93,0%) 0,040 (95,0%) 0,033 (96,5%)",
    "DN": "0,150 (96,0%) 0,054 (75,0%) 0,054 (74,0%) 0,051 (80,5%)",
    "DQ": "0,161 (92,5%) 0,050 (85,0%) 0,052 (86,0%) 0,050 (90,5%)",
    "EC": "0,146 (96,5%) 0,124 (28,5%) 0,046 (88,5%) 0,040 (94,5%)",
    "EN": "0,134 (97,5%) 0,127 (28,5%) 0,051 (82,0%) 0,050 (83,0%)",
    "EQ": "0,146 (96,5%) 0,128 (29,0%) 0,055 (82,5%) 0,058 (86,0%)"}
TABELA_2_8 = {      # ctx:2613-2618: mediana, > 0,10 e cobertura de M2, M2c, M3
    "DC": "0,037 25,5% 91,0% 0,035 24,5% 92,0% 0,017 0,5% 94,5%",
    "DN": "0,036 10,0% 76,5% 0,040 14,0% 78,5% 0,033 5,0% 80,0%",
    "DQ": "0,039 19,5% 73,5% 0,044 26,5% 72,5% 0,035 11,0% 84,0%",
    "EC": "0,094 47,0% 28,5% 0,040 23,5% 89,0% 0,023 0,0% 93,0%",
    "EN": "0,105 54,5% 23,0% 0,034 13,5% 82,5% 0,027 4,0% 85,5%",
    "EQ": "0,115 57,5% 21,5% 0,044 24,5% 73,0% 0,040 13,0% 80,0%"}


def _celulas(linha):
    """Células de uma linha em LaTeX, como texto corrido (sem &, \\\\ e \\%)."""
    return " ".join(linha.replace("\\%", "%").replace("\\\\", "").replace("&", " ").split())


@pytest.mark.parametrize("cenario, modelo", list(TABELA_2_6))
def test_tabela_2_6(par1, guardados_parte1, cenario, modelo):
    m = tabelas.medidas_tau_constante(guardados_parte1["repeticoes"], cenario, modelo, par1.medidas.quantil_do_intervalo)
    obtido = (tabelas.com_virgula(m["reqm"], 3), tabelas.com_virgula(m["razao_de_variancias"], 2),
              tabelas.com_virgula(m["cobertura"], 1))
    assert obtido == TABELA_2_6[cenario, modelo]


def test_tabela_2_7(par1, guardados_parte1):
    linhas = tabelas.tabela_ultimo_dia(guardados_parte1["repeticoes"], par1.medidas, par1.repeticoes.repeticoes_dinamicas)
    assert {_celulas(linha)[:2]: _celulas(linha)[3:] for linha in linhas} == TABELA_2_7


def test_tabela_2_8(par1, guardados_parte1):
    linhas = tabelas.tabela_longo_prazo(guardados_parte1["repeticoes"], par1.medidas, par1.repeticoes.repeticoes_dinamicas)
    assert {_celulas(linha)[:2]: _celulas(linha)[3:] for linha in linhas} == TABELA_2_8


def test_repeticoes_do_texto(par1, guardados_parte1):
    """2000 repetições nos cenários de efeito constante e 200 nos demais (ctx:2395)."""
    cenarios = guardados_parte1["repeticoes"]["cenario"]
    assert {c: int((cenarios == c).sum()) for c in tabelas.CENARIOS} == {
        "DC": 2000, "DN": 200, "DQ": 200, "EC": 2000, "EN": 200, "EQ": 200}
    rep = par1.repeticoes
    assert (rep.repeticoes_constantes, rep.repeticoes_dinamicas, rep.repeticoes_ee_novidade) == (2000, 200, 100)


# ----------------------------------------------------------------------------- números do texto corrido (PRG1-08)
@pytest.fixture(scope="module")
def registros(par1, guardados_parte1):
    g = guardados_parte1
    return numeros.numeros_do_texto(par1, g["repeticoes"], g["sensibilidade"], g["checagem"], g["diario"], True)


def test_todos_os_numeros_do_texto_conferem(registros):
    assert len(registros) == 58
    assert [r["id"] for r in registros] == [f"N1-{i:02d}" for i in range(1, 59)]
    assert [r["id"] for r in registros if r["confere"] is not True] == []


@pytest.mark.parametrize("identificador, impresso", [
    ("N1-01", "0,021"), ("N1-02", "0,83"), ("N1-03", "3,1"), ("N1-05", "0,07"), ("N1-06", "4"), ("N1-07", "22"),
    ("N1-08", "1,1"), ("N1-09", "3,2"), ("N1-15", "18"), ("N1-16", "0,02"), ("N1-17", "0,78"), ("N1-18", "0,47"),
    ("N1-19", "0,05"), ("N1-20", "0,43"), ("N1-21", "0,16"), ("N1-22", "0,23"), ("N1-23", "0,27"), ("N1-24", "0,238"),
    ("N1-25", "0,229"), ("N1-34", "-0,024"), ("N1-49", "5"), ("N1-50", "67"), ("N1-51", "9"), ("N1-52", "21"),
    ("N1-53", "24,5"), ("N1-54", "0,297"), ("N1-55", "0,300"), ("N1-56", "54")])
def test_numero_do_texto(registros, identificador, impresso):
    """O valor calculado, arredondado meio para cima às casas impressas, é o do texto (conferência direta)."""
    registro = next(r for r in registros if r["id"] == identificador)
    assert registro["impresso"] == impresso
    assert tabelas.com_virgula(registro["valor"], registro["casas"]) == impresso


def test_numeros_do_perfil_rapido_nao_sao_comparados(registros, par1, guardados_parte1):
    g = guardados_parte1
    rapidos = numeros.numeros_do_texto(par1, g["repeticoes"], g["sensibilidade"], g["checagem"], g["diario"], False)
    assert all(r["confere"] is None for r in rapidos if r["depende_da_simulacao"])
    assert all(r["confere"] is True for r in rapidos if not r["depende_da_simulacao"])


def test_criterio_de_phi_no_limite_e_o_da_lacuna(par1, guardados_parte1):
    """L1-M-001: com phi < 0,0185 saem 21,0%, 24,5% e 8,6%; com phi < 0,017987 (o limite, 0,0179862, com a
    folga usada no inventário), 17,0%, 13,5% e 5,75%. Nenhum dos dois é o critério declarado pelo texto."""
    mc = guardados_parte1["repeticoes"]
    limite_exato = 0.017987
    assert float(phi_do_logit(par1.otimizacao.limites_logit_phi[0])) < limite_exato
    proporcoes = {}
    for limiar in (par1.numeros_do_texto.limiar_phi_no_limite_inferior, limite_exato):
        por_cenario = {c: float((tabelas.do_cenario(mc, c, 200)["phi_M3"] < limiar).mean()) for c in tabelas.CENARIOS}
        proporcoes[limiar] = (por_cenario["DC"], por_cenario["EC"], sum(por_cenario.values()) / 6)
    assert proporcoes[par1.numeros_do_texto.limiar_phi_no_limite_inferior] == pytest.approx((0.21, 0.245, 103 / 1200))
    assert proporcoes[limite_exato] == pytest.approx((0.17, 0.135, 0.0575))
