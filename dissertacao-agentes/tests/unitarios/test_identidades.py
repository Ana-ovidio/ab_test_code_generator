"""Identidades e casos-limite que decorrem da matemática do Capítulo 3 (fluxo/parte3/especificacao.md, Seção 7,
itens 1 a 15). As linhas citadas são de contexto/dissertacao_AnaOvidio.md."""
import math
from dataclasses import replace

import numpy as np
import pytest
from scipy.stats import norm

from abssm.nucleo.kalman import covariancia_final, filtra
from abssm.nucleo.poder import efeito_minimo_detectavel, poder_teste_z, soma_quantis, termo_desprezado
from abssm.nucleo.sistema import monta_sistema
from abssm.parte3 import formulas, geradores, restricoes
from abssm.parte3.dimensiona import (atenuacao_de_blocos_encaixados, cov_observacoes_planejada, dimensiona,
                                     fator_de_pior_caso, modelo_do_exemplo, n_minimo, sistema_planejado,
                                     variancia_efeito_constante, variancia_global_com_regioes, variancia_planejada)


def test_poder_em_zero_e_termo_desprezado(par):
    """Item 1: poder(0) = alfa (linha 4338); poder(q) - poder = Phi(-q - z) = 9,6e-7 (linha 4348)."""
    alfa, poder = par.teste.alfa, par.teste.poder
    q = soma_quantis(alfa, poder)
    assert poder_teste_z(0.0, alfa) == pytest.approx(alfa, abs=1e-10)
    assert poder_teste_z(q, alfa) - poder == pytest.approx(termo_desprezado(alfa, poder), abs=1e-10)
    assert termo_desprezado(alfa, poder) == pytest.approx(9.6e-7, abs=0.05e-7)
    assert q == pytest.approx(2.8015852181, abs=1e-10)
    assert efeito_minimo_detectavel(4.0, alfa, poder) == pytest.approx(2 * q)


@pytest.mark.parametrize("fracao", [0.3, 0.5, 0.7])
@pytest.mark.parametrize("escala", [0.5, 1.0, 3.0])
def test_proposicao_3_2_1(fracao, escala, par):
    """Item 2: variância do efeito constante igual a sigma^2/[pi (1-pi) n T], quaisquer choques (linha 4446)."""
    base = modelo_do_exemplo(par, "constante")
    modelo = replace(base, fracao_tratada=fracao, desvios_base=tuple(escala * d for d in base.desvios_base))
    formula = variancia_efeito_constante(base.desvio_erro ** 2, fracao, 254 * 28)
    assert variancia_planejada(254, 28, modelo) == pytest.approx(formula, rel=1e-6)


def test_variancia_com_pi_meio_e_4_sigma2_sobre_nT(par):
    assert variancia_planejada(254, 28, modelo_do_exemplo(par)) == pytest.approx(4 * 1.5 ** 2 / (254 * 28), rel=1e-8)


@pytest.mark.parametrize("n_periodos", [2, 7, 14, 28, 56])
def test_proposicao_3_2_2_piso(n_periodos, par):
    """Item 3: V >= piso para todo n e T >= 2 (equação (3.11))."""
    modelo, variavel = modelo_do_exemplo(par, "variavel"), par.efeito_variavel
    piso = formulas.piso_da_variancia(variavel.desvio_choque, variavel.phi, n_periodos)
    for n in (20, 254, 5000, 1e6):
        assert variancia_planejada(n, n_periodos, modelo) >= piso


@pytest.mark.parametrize("n_periodos", [14, 28, 56])
def test_piso_e_o_limite_com_n_grande(n_periodos, par):
    """Item 3: com n = 10^9 a razão difere de 1 na sexta casa decimal (linha 4500)."""
    modelo, variavel = modelo_do_exemplo(par, "variavel"), par.efeito_variavel
    razao = variancia_planejada(1e9, n_periodos, modelo) / formulas.piso_da_variancia(
        variavel.desvio_choque, variavel.phi, n_periodos)
    assert abs(razao - 1) < 5e-6


def test_equacao_3_12_duracoes_inviaveis(par):
    """Item 4: inviável exatamente nas durações com T - 1 <= q^2 sigma_xi^2/[(1-phi)^2 delta^2] (= 13,95)."""
    teste, otim, variavel = par.teste, par.otimizacao, par.efeito_variavel
    limite = formulas.limite_da_duracao(teste.delta, variavel.desvio_choque, variavel.phi, teste.alfa, teste.poder)
    assert limite == pytest.approx(13.95, abs=0.005)
    modelo = modelo_do_exemplo(par, "variavel")
    for n_periodos in otim.duracoes:
        n, _ = n_minimo(n_periodos, teste.delta, otim.n_min, otim.n_max, teste.alfa, teste.poder, otim.passo, modelo)
        assert (n is None) == (n_periodos - 1 <= limite)


@pytest.mark.parametrize("efeito", ["constante", "variavel"])
def test_proposicao_3_3_1_monotonicidade_e_bissecao(efeito, par):
    """Item 5: V não crescente em n e em T; poder não decrescente; n devolvido é o menor viável na grade."""
    teste, otim = par.teste, par.otimizacao
    modelo = modelo_do_exemplo(par, efeito)
    ns, duracoes = (20, 100, 254, 684, 5000), tuple(otim.duracoes)
    variancias = np.array([[variancia_planejada(n, T, modelo) for T in duracoes] for n in ns])
    assert np.all(np.diff(variancias, axis=0) <= 1e-15) and np.all(np.diff(variancias, axis=1) <= 1e-15)
    poderes = poder_teste_z(teste.delta / np.sqrt(variancias), teste.alfa)
    assert np.all(np.diff(poderes, axis=0) >= -1e-12) and np.all(np.diff(poderes, axis=1) >= -1e-12)
    limite = math.ceil(math.log2((otim.n_max - otim.n_min) / otim.passo)) + 2
    assert limite == 14
    for T in duracoes:
        n, iteracoes = n_minimo(T, teste.delta, otim.n_min, otim.n_max, teste.alfa, teste.poder, otim.passo, modelo)
        if n is None:
            continue
        assert poder_teste_z(teste.delta / math.sqrt(variancia_planejada(n, T, modelo)), teste.alfa) >= teste.poder
        assert poder_teste_z(teste.delta / math.sqrt(variancia_planejada(n - otim.passo, T, modelo)),
                             teste.alfa) < teste.poder
        assert iteracoes + 2 <= limite


def test_custo_e_desempate(par):
    """Item 6: com c_d = 0, J = n T (linha 4578); ótimo pelo menor custo e, no empate, menor duração."""
    teste, otim = par.teste, par.otimizacao
    linhas, otimo = dimensiona(teste.delta, otim.duracoes, otim.n_min, otim.n_max, teste.alfa, teste.poder,
                               otim.passo, 1.0, 0.0, 1.0, modelo_do_exemplo(par))
    assert all(linha.custo == linha.total == linha.n * linha.n_periodos for linha in linhas)
    empatadas = [linha for linha in linhas if linha.custo == otimo.custo]
    assert len(empatadas) == 2 and otimo.n_periodos == min(linha.n_periodos for linha in empatadas) == 7


def test_aproximacao_3_13_fica_abaixo_da_recursao(par):
    """Item 7: a aproximação subestima a variância entre 3% e 17% na grade (linha 4518)."""
    from abssm.parte3.conferencias import subestimacao_da_aproximacao

    valores = list(subestimacao_da_aproximacao(par).values())
    assert len(valores) == 16 and all(0.03 < v < 0.175 for v in valores)


def test_solucao_relaxada_e_restricao_ativa(par):
    """Item 8: n° = 318 e T° = 36,2 (linha 4594); a restrição (B.4) é ativa no ponto (Apêndice B.5)."""
    teste, otim, variavel, modelo = par.teste, par.otimizacao, par.efeito_variavel, par.modelo
    n, duracao, total = formulas.solucao_relaxada(teste.delta, modelo.desvio_erro, modelo.fracao_tratada,
                                                  variavel.desvio_choque, variavel.phi, otim.custo_unidade,
                                                  otim.custo_periodo, teste.alfa, teste.poder)
    assert (round(n), round(duracao, 1)) == (318, 36.2)
    assert total / duracao == pytest.approx(n)
    v0 = (teste.delta / soma_quantis(teste.alfa, teste.poder)) ** 2
    assert formulas.variancia_assintotica(n, duracao, modelo.desvio_erro, modelo.fracao_tratada, variavel.desvio_choque,
                                          variavel.phi) == pytest.approx(v0, rel=1e-12)


@pytest.mark.parametrize("n, regioes", [(1000, 100), (2000, 100), (1000, 200), (1000, 50)])
def test_grafo_com_regioes_iguais(n, regioes, par):
    """Item 9: V_global = sigma^2/[pi (1-pi) r T] e não depende de n; V_viz = N_ef V_direto; soma (linha 4760)."""
    variancia = {alvo: variancia_planejada(n, 21, modelo_do_exemplo(par, alvo=alvo, regioes=regioes))
                 for alvo in ("direto", "vizinhanca", "global")}
    fechada = variancia_global_com_regioes(par.modelo.desvio_erro, par.modelo.fracao_tratada, regioes, 21)
    assert variancia["global"] == pytest.approx(fechada, rel=1e-8)
    assert variancia["direto"] == pytest.approx(variancia_planejada(n, 21, modelo_do_exemplo(par)), rel=1e-8)
    assert variancia["vizinhanca"] == pytest.approx((n / regioes - 1) * variancia["direto"], rel=1e-8)
    assert variancia["global"] == pytest.approx(variancia["direto"] + variancia["vizinhanca"], rel=1e-8)


def test_media_harmonica():
    """Item 10: metade com 2 e metade com 18 dá 3,6; todos iguais a k dá k (linha 4760)."""
    assert formulas.media_harmonica([2, 18] * 50) == pytest.approx(3.6)
    assert formulas.media_harmonica([7] * 13) == pytest.approx(7.0)


def test_pior_caso_e_atenuacao(par):
    """Item 11: fator f equivale a trocar delta por delta f (Proposição 3.5.1); kappa limitado a 1 (linha 4880)."""
    teste, otim, grafo = par.teste, par.otimizacao, par.grafo
    modelo = modelo_do_exemplo(par, alvo="global", regioes=200)
    f = fator_de_pior_caso(1.0, 4 / 9)
    assert f == pytest.approx(4 / 9) and fator_de_pior_caso(0.5, 4 / 9) == pytest.approx(13 / 18)
    com_fator = dimensiona(grafo.efeito_global, otim.duracoes, 400, 1000, teste.alfa, teste.poder, 200, 1.0, 0.0, f, modelo)
    com_delta = dimensiona(grafo.efeito_global * f, otim.duracoes, 400, 1000, teste.alfa, teste.poder, 200, 1.0, 0.0, 1.0,
                           modelo)
    for a, b in zip(com_fator[0], com_delta[0], strict=True):
        assert (a.n_periodos, a.n, a.viavel, a.poder) == (b.n_periodos, b.n, b.viavel, b.poder)
        if a.viavel:
            assert a.mde == pytest.approx(b.mde / f)
    assert atenuacao_de_blocos_encaixados(5, 10) == 4 / 9
    assert atenuacao_de_blocos_encaixados(10, 10) == 1.0 and atenuacao_de_blocos_encaixados(20, 10) == 1.0


def test_limites_da_equacao_3_17():
    """Item 12: margens de cerca de 0,004 (taxa 0,04) e 0,008 (taxa 0,82) com R = 10.000 (linha 4696)."""
    ep_erro, ep_poder = math.sqrt(0.04 * 0.96 / 10000), math.sqrt(0.82 * 0.18 / 10000)
    superior, inferior = restricoes.limites_das_taxas(0.04, ep_erro, 0.82, ep_poder, norm.ppf(0.975))
    assert round(superior - 0.04, 3) == 0.004 and round(0.82 - inferior, 3) == 0.008
    z = np.array([-3.0, -1.0, 0.5, 2.5])
    assert restricoes.taxa_de_rejeicao(z, 2.0) == (0.5, math.sqrt(0.25 / 4))


def test_filtro_e_recursao_de_covariancia(par):
    """Item 13: a covariância final do filtro com H fixa é a da recursão; dimensões 9, 10, 10 e 11."""
    modelo = modelo_do_exemplo(par, "variavel")
    sistema = sistema_planejado(modelo, com_grafo=False)
    cov_obs = cov_observacoes_planejada(684, modelo.desvio_erro, modelo.fracao_tratada)
    observacoes = 10 + np.random.default_rng(0).normal(size=(28, 2))
    _, cov_filtro, _ = filtra(sistema, observacoes, [cov_obs] * 28, modelo.variancia_inicial)
    assert np.array_equal(cov_filtro, covariancia_final(sistema, cov_obs, 28, modelo.variancia_inicial))
    dimensoes = [monta_sistema(efeito, grafo, 0.7, modelo.desvios_base, 0.04, 7).dimensao
                 for efeito, grafo in (("constante", False), ("variavel", False), ("constante", True), ("variavel", True))]
    assert dimensoes == [9, 10, 10, 11]


def test_gerador_da_linha_de_base(par):
    """Item 14: padrão semanal de soma zero; sem choques, a linha de base é 10 + 0,03 t mais o padrão."""
    modelo = par.modelo
    assert sum(modelo.padrao_semanal) == pytest.approx(0.0, abs=1e-12)
    sem_choques = replace(modelo, desvios_base=(0.0, 0.0, 0.0))
    base = geradores.linha_de_base(21, np.random.default_rng(0), sem_choques)
    # o primeiro período usa o sexto valor do padrão (parte3_simulacao.py:34) e o ciclo segue em soma zero
    estados = list(np.array(modelo.padrao_semanal)[:6][::-1])
    esperado = []
    for t in range(21):
        esperado.append(modelo.nivel_inicial + modelo.inclinacao_inicial * t + estados[0])
        estados = [-sum(estados)] + estados[:5]
    assert np.allclose(base, esperado, rtol=0, atol=1e-12)
    assert sum(b - (10 + 0.03 * t) for t, b in enumerate(base[:7])) == pytest.approx(0.0, abs=1e-12)


def test_exposicao_e_a_fracao_tratada_entre_as_demais_unidades_do_bloco():
    """Item 14: exposição = tratados entre as demais unidades do bloco, dividido por m - 1 (linha 4884)."""
    tratamento = np.array([[1.0, 0.0, 1.0, 1.0, 0.0, 0.0]])
    assert np.allclose(geradores.exposicao(tratamento, 3), [[0.5, 1.0, 0.5, 0.0, 0.5, 0.5]])
    assert np.allclose(geradores.exposicao(tratamento, 6), [[2 / 5, 3 / 5, 2 / 5, 2 / 5, 3 / 5, 3 / 5]])


@pytest.mark.parametrize("fracao, n", [(0.5, 254), (0.3, 1000), (0.8, 77)])
def test_contraste_e_media_do_periodo(fracao, n):
    """Item 15: determinante -1; Var(e) = sigma^2/[pi (1-pi) n], Var(u) = sigma^2/n, covariância nula (B.1)."""
    assert np.linalg.det(formulas.matriz_contraste_e_media(fracao)) == pytest.approx(-1.0)
    cov = formulas.cov_contraste_e_media(1.5, fracao, n)
    assert cov[0, 0] == pytest.approx(1.5 ** 2 / (fracao * (1 - fracao) * n))
    assert cov[1, 1] == pytest.approx(1.5 ** 2 / n)
    assert abs(cov[0, 1]) < 1e-15 and abs(cov[1, 0]) < 1e-15
