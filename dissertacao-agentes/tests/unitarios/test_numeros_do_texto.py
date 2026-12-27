"""Números determinísticos impressos no texto, no arredondamento impresso (especificação, Seção 7, itens 16 a 23).

As linhas citadas são de contexto/dissertacao_AnaOvidio.md.
"""
import math

import numpy as np
import pytest
from scipy.stats import norm

from abssm.parte3 import comparacao, conferencias, formulas, simulacao, tabelas
from abssm.parte3.dimensiona import (custo_do_desenho, dimensiona, fator_de_pior_caso, modelo_do_exemplo, n_minimo,
                                     variancia_planejada)

# Tabela 3.2 (linha 4600): T, (n*, n*T, J) com efeito constante e com efeito variável (None = inviável)
TABELA_3_2 = [
    (7, (1010, 7070, 8470), None), (14, (506, 7084, 9884), None),
    (21, (338, 7098, 11298), (1680, 35280, 39480)), (28, (254, 7112, 12712), (684, 19152, 24752)),
    (35, (202, 7070, 14070), (418, 14630, 21630)), (42, (170, 7140, 15540), (300, 12600, 21000)),
    (49, (146, 7154, 16954), (232, 11368, 21168)), (56, (128, 7168, 18368), (190, 10640, 21840))]


@pytest.fixture(scope="module")
def plano(par):
    return simulacao.plano_das_formulas(par)


@pytest.fixture(scope="module")
def simulacao_deterministica(par, plano):
    """Blocos "parametros" e "plano" do arquivo da simulação, sem rodar réplicas."""
    dispersao = simulacao.dispersao_da_linha_de_base(par)
    return dict(parametros=simulacao.parametros_do_resultado(par, dispersao), plano=plano)


@pytest.mark.parametrize("linha", TABELA_3_2)
def test_tabela_3_2(linha, par):
    """Item 16: Tabela 3.2 inteira, com c_u = 1 e c_d = 200."""
    n_periodos, constante, variavel = linha
    teste, otim = par.teste, par.otimizacao
    for efeito, impresso in (("constante", constante), ("variavel", variavel)):
        linhas, _ = dimensiona(teste.delta, [n_periodos], otim.n_min, otim.n_max, teste.alfa, teste.poder, otim.passo,
                               otim.custo_unidade, otim.custo_periodo, 1.0, modelo_do_exemplo(par, efeito))
        if impresso is None:
            assert not linhas[0].viavel
        else:
            assert (linhas[0].n, linhas[0].total, linhas[0].custo) == impresso


def test_otimos_da_tabela_3_2(par):
    """Item 16: custo mínimo em T = 7 com n = 1.010 e em T = 42 com n = 300 (linha 4594)."""
    teste, otim = par.teste, par.otimizacao
    otimos = {}
    for efeito in ("constante", "variavel"):
        _, otimo = dimensiona(teste.delta, otim.duracoes, otim.n_min, otim.n_max, teste.alfa, teste.poder, otim.passo,
                              otim.custo_unidade, otim.custo_periodo, 1.0, modelo_do_exemplo(par, efeito))
        otimos[efeito] = (otimo.n_periodos, otimo.n)
    assert otimos == {"constante": (7, 1010), "variavel": (42, 300)}


def test_tabela_3_2_em_latex(par, simulacao_deterministica):
    texto = tabelas.tabela_fronteira(simulacao_deterministica, par)
    assert "7 & 1.010 & 7.070 & 8.470* & \\multicolumn{3}{c}{inviável} \\\\" in texto
    assert "42 & 170 & 7.140 & 15.540 & 300 & 12.600 & 21.000* \\\\" in texto
    assert texto.count("*") == 2 + texto.count("^{*}")
    assert len([linha for linha in texto.splitlines() if linha[:1].isdigit()]) == 8


@pytest.mark.parametrize("unidades_por_regiao, alvo, impresso", [
    (10, "direto", 0.021), (10, "vizinhanca", 0.062), (10, "global", 0.065),
    (20, "direto", 0.015), (20, "vizinhanca", 0.064), (20, "global", 0.065)])
def test_tabela_3_3(unidades_por_regiao, alvo, impresso, par):
    """Item 17: erros-padrão planejados com 100 regiões e 21 períodos (linha 4798)."""
    modelo = modelo_do_exemplo(par, "constante", alvo=alvo, regioes=100)
    assert round(math.sqrt(variancia_planejada(100 * unidades_por_regiao, 21, modelo)), 3) == impresso
    linha = next(l for l in tabelas.erros_padrao_com_grafo(par) if l["unidades_por_regiao"] == unidades_por_regiao)
    assert round(linha[alvo], 3) == impresso
    assert (linha["n"], linha["n_efetivo_vizinhos"]) == (100 * unidades_por_regiao, unidades_por_regiao - 1)


def test_tabela_3_3_em_latex(par):
    texto = tabelas.tabela_erros_padrao_grafo(par)
    assert "10 & 1.000 & 9 & 0{,}021 & 0{,}062 & 0{,}065 \\\\" in texto
    assert "20 & 2.000 & 19 & 0{,}015 & 0{,}064 & 0{,}065 \\\\" in texto


def test_plano_das_formulas(plano):
    """Item 18: n = 254 e n = 684, poder 0,56 (linha 4570); T = 21 (linha 4808); T = 49 (linha 4860)."""
    assert (plano["n_const"], plano["n_var"], plano["T"]) == (254, 684, 28)
    assert round(plano["poder_const_em_var"], 2) == 0.56
    assert (plano["T_grafo"], plano["T_robusto"]) == (21, 49)
    grafo = next(l for l in plano["grafo"] if l["T"] == 21)
    assert round(grafo["poder"], 2) == 0.86


@pytest.mark.parametrize("chave, impresso", [
    ("const_m1", 0.621), ("const_m3", 0.803), ("var_m3", 0.800), ("var_nconst", 0.556), ("grafo_m10", 0.863),
    ("grafo_m5", 0.877), ("grafo_m20", 0.579), ("viz_m10", 0.863), ("viz_m5", 0.484), ("viz_m20", 0.579),
    ("viz_m5_rob", 0.835)])
def test_poderes_planejados_da_tabela_3_6(chave, impresso, par, simulacao_deterministica):
    """Item 19: coluna "Planejado" da Tabela 3.6 (linhas 4934-4960); 0,621 depende de s_b^2 simulado."""
    assert round(comparacao.previsoes(simulacao_deterministica, par)[chave], 3) == impresso


def test_numeros_das_secoes_3_2_a_3_6(par):
    """Item 20: N* = 7.064; 1.766 e 17.660; 18 e 9 períodos; 45 e 17 períodos; 23.520 e 23.324; 2,05; 2,97; 12%."""
    teste, otim, modelo, grafo = par.teste, par.otimizacao, par.modelo, par.grafo
    var_erro = modelo.desvio_erro ** 2
    assert round(formulas.total_exigido(teste.delta, var_erro, 0.5, teste.alfa, teste.poder)) == 7064
    total_global = formulas.total_exigido(grafo.efeito_global, var_erro, 0.5, teste.alfa, teste.poder)
    assert round(total_global) == 1766 and round(formulas.total_com_grafo(total_global, 9)) == 17660
    assert math.ceil(formulas.total_com_grafo(total_global, 9) / 1000) == 18
    assert math.ceil(formulas.total_com_grafo(total_global, 9) / 2000) == 9
    duracao = formulas.duracao_com_regioes(grafo.efeito_global, modelo.desvio_erro, 0.5, 100, teste.alfa, teste.poder)
    assert formulas.em_semanas_inteiras(duracao, 7) == (18, 21)
    critico = norm.ppf(0.98)
    custos = []
    for n_periodos in (42, 49):
        n, _ = n_minimo(n_periodos, teste.delta, otim.n_min, otim.n_max, teste.alfa, 0.82, otim.passo,
                        modelo_do_exemplo(par, "variavel"), valor_critico=critico)
        custos.append(custo_do_desenho(n, n_periodos, otim.custo_unidade, otim.custo_periodo))
    assert custos == [23520, 23324]
    soma = critico + norm.ppf(0.82)
    assert (round(critico, 2), round(soma, 2)) == (2.05, 2.97)
    assert round(100 * ((soma / (norm.ppf(0.975) + norm.ppf(0.80))) ** 2 - 1)) == 12
    assert round(formulas.unidades_por_grupo_regra_16(teste.alfa, teste.poder), 1) == 15.7


def test_kappa_do_candidato_mais_fino(par):
    """Item 22: com kappa = 4/9, a equação (3.25) dá 45 e 17 períodos (linha 4860); 0,44 literal daria 46 e 18."""
    teste, modelo, grafo = par.teste, par.modelo, par.grafo

    def periodos(kappa, rho_max):
        exato = formulas.duracao_com_regioes(grafo.efeito_global, modelo.desvio_erro, modelo.fracao_tratada, 200,
                                             teste.alfa, teste.poder, fator_de_pior_caso(rho_max, kappa))
        return formulas.em_semanas_inteiras(exato, 7)

    assert periodos(4 / 9, 1.0) == (45, 49) and periodos(4 / 9, 0.5) == (17, 21)
    assert periodos(0.44, 1.0)[0] == 46 and periodos(0.44, 0.5)[0] == 18
    assert round(4 / 9, 2) == 0.44 and round(fator_de_pior_caso(0.5, 4 / 9), 2) == 0.72


def test_dispersao_da_linha_de_base(simulacao_deterministica):
    """Item 23: s_b^2 = 1,2033 com a semente do código antigo e divisor 28; impresso 1,20 (linha 4532)."""
    dispersao = simulacao_deterministica["parametros"]["s2_base"]
    assert round(dispersao, 4) == 1.2033 and round(dispersao, 2) == 1.20
    assert round((2.25 + dispersao) / 2.25, 2) == 1.53            # linha 4472
    assert round(formulas.total_exigido(0.10, 2.25 + dispersao, 0.5, 0.05, 0.80)) == 10842        # linha 4474


def test_todas_as_conferencias_coincidem_com_o_texto(par, simulacao_deterministica):
    """PRG3-06: todo número conferido coincide com o impresso; a lista cobre os itens da especificação."""
    lista = conferencias.conferencias(par, simulacao_deterministica, 200)
    divergentes = [item["id"] for item in lista if item["confere"] is False]
    assert divergentes == []
    identificadores = [item["id"] for item in lista]
    assert len(identificadores) == len(set(identificadores))
    for esperado in ("termo_desprezado", "regra_16", "N_estrela", "N_diferenca_de_medias", "equacao_3_8_pela_recursao",
                     "fracoes_sorteadas", "piso_T14", "aproximacao_3_13", "sensibilidade_linha_de_base",
                     "poder_constante_em_variavel", "avaliacoes_da_bissecao", "n_relaxado", "duracao_relaxada",
                     "critico_calibrado", "media_harmonica", "N_estrela_global", "duracao_grafo_conhecido",
                     "duracao_pior_caso_rho_1", "custo_z098_T42", "custo_z098_T49", "contraste_e_media"):
        assert esperado in identificadores
    for item in lista:
        assert item["texto"].startswith("contexto/dissertacao_AnaOvidio.md:")


def test_fracoes_sorteadas_reprodutiveis_e_perto_de_1_sobre_n(par):
    """Mesma semente, mesmos acréscimos; a média fica na faixa impressa, 0,1% a 0,5% (linha 4474)."""
    a = conferencias.acrescimos_com_fracoes_sorteadas(par, 254, 28, 60)
    b = conferencias.acrescimos_com_fracoes_sorteadas(par, 254, 28, 60)
    assert np.array_equal(a, b)
    assert 0.001 <= a.mean() <= 0.005 and np.all(a > 0)
