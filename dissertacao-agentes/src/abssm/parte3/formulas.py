"""Expressões em forma fechada do Capítulo 3 e do Apêndice B usadas nas conferências numéricas (PRG3-06).

Inferido do texto: cada função cita a equação que implementa. São funções puras.
"""
import math

import numpy as np

from abssm.nucleo.poder import soma_quantis


def total_exigido(delta, variancia_erro, fracao_tratada, alfa, poder):
    """Total de unidades N = q^2 sigma^2 / [pi (1-pi) delta^2]. Implementa as equações (3.5) e (3.9).

    variancia_erro: sigma_eps^2 (espaço de estados, equação (3.9)) ou sigma_tot^2 = sigma_eps^2 + s_b^2
    (diferença de médias, equação (3.5)).
    """
    return soma_quantis(alfa, poder) ** 2 * variancia_erro / (fracao_tratada * (1 - fracao_tratada) * delta ** 2)


def unidades_por_grupo_regra_16(alfa, poder):
    """Coeficiente 2 q^2 de sigma^2/delta^2 por grupo, com pi = 1/2 (texto após a equação (3.5): 15,7)."""
    return 2 * soma_quantis(alfa, poder) ** 2


def piso_da_variancia(desvio_choque, phi, n_periodos):
    """Piso da variância do efeito de longo prazo: sigma_xi^2 / [(T-1)(1-phi)^2]. Implementa a equação (3.11)."""
    return desvio_choque ** 2 / ((n_periodos - 1) * (1 - phi) ** 2)


def limite_da_duracao(delta, desvio_choque, phi, alfa, poder):
    """Lado direito da equação (3.12): a duração só é viável se T - 1 > q^2 sigma_xi^2 / [(1-phi)^2 delta^2]."""
    return soma_quantis(alfa, poder) ** 2 * desvio_choque ** 2 / ((1 - phi) ** 2 * delta ** 2)


def variancia_assintotica(n, n_periodos, desvio_erro, fracao_tratada, desvio_choque, phi):
    """Aproximação para T grande: (1/T) [sigma_xi^2/(1-phi)^2 + sigma_eps^2/(pi (1-pi) n)]. Implementa (3.13)."""
    return (desvio_choque ** 2 / (1 - phi) ** 2
            + desvio_erro ** 2 / (fracao_tratada * (1 - fracao_tratada) * n)) / n_periodos


def solucao_relaxada(delta, desvio_erro, fracao_tratada, desvio_choque, phi, custo_unidade, custo_periodo, alfa,
                     poder):
    """Solução do problema relaxado com a variância assintótica. Implementa as equações (3.16) e (B.6).

    Com A = sigma_xi^2/(1-phi)^2, B = sigma_eps^2/[pi (1-pi)] e V0 = (delta/q)^2 (Apêndice B.5):
    T° = (A + sqrt(A B c_u/c_d))/V0, N° = (B + sqrt(A B c_d/c_u))/V0 e n° = N°/T° = sqrt(c_d B/(c_u A)).
    Exige efeito variável (A > 0) e custo por período positivo.
    Devolve (n°, T°, N°).
    """
    a = desvio_choque ** 2 / (1 - phi) ** 2
    b = desvio_erro ** 2 / (fracao_tratada * (1 - fracao_tratada))
    v0 = (delta / soma_quantis(alfa, poder)) ** 2
    duracao = (a + math.sqrt(a * b * custo_unidade / custo_periodo)) / v0
    total = (b + math.sqrt(a * b * custo_periodo / custo_unidade)) / v0
    n = math.sqrt(custo_periodo * b / (custo_unidade * a))
    return n, duracao, total


def media_harmonica(n_efetivos):
    """Média harmônica do número efetivo de vizinhos: n / soma_i (1/N_ef_i). Implementa a equação (3.20)."""
    n_efetivos = np.asarray(n_efetivos, dtype=float)
    return len(n_efetivos) / np.sum(1.0 / n_efetivos)


def total_com_grafo(total_sem_interferencia, n_efetivo_vizinhos):
    """Total de unidades-período com grafo conhecido: N* (1 + N_ef). Implementa a equação (3.21)."""
    return total_sem_interferencia * (1 + n_efetivo_vizinhos)


def duracao_com_regioes(delta, desvio_erro, fracao_tratada, regioes, alfa, poder, fator_pior_caso=1.0):
    """Duração exigida com r regiões (ou blocos candidatos) por período.

    T >= q^2 sigma_eps^2 / [pi (1-pi) r f_min^2 delta^2]. Implementa a equação (3.22) (f_min = 1, grafo
    conhecido) e a equação (3.25) (grafo candidato, Proposição 3.5.1).
    """
    return (total_exigido(delta, desvio_erro ** 2, fracao_tratada, alfa, poder)
            / (regioes * fator_pior_caso ** 2))


def em_semanas_inteiras(duracao, periodo_sazonal):
    """Arredonda a duração para cima: (períodos inteiros, menor múltiplo de periodo_sazonal que os cobre).

    Regra inferida dos pares impressos "18 períodos ... T = 21" (contexto/dissertacao_AnaOvidio.md:4808) e
    "45 períodos, ou 49 em semanas inteiras" (linha 4860); o texto não a enuncia (escolha registrada).
    """
    periodos = math.ceil(duracao)
    return periodos, periodo_sazonal * math.ceil(periodos / periodo_sazonal)


def matriz_contraste_e_media(fracao_tratada):
    """Matriz que leva (média do controle, média do tratamento) em (contraste, média do período).

    Contraste = Y1 - Y0; média do período = (1 - pi) Y0 + pi Y1 (Apêndice B.1). O determinante vale -1.
    """
    return np.array([[-1.0, 1.0], [1.0 - fracao_tratada, fracao_tratada]])


def cov_contraste_e_media(desvio_erro, fracao_tratada, n):
    """Covariância de (e_t, u_t), os erros do contraste e da média do período. Implementa a equação (B.1).

    Calculada como M H M', com H = sigma^2 diag(1/n_0, 1/n_1). O enunciado dá Var(e_t) = sigma^2/[pi (1-pi) n],
    Var(u_t) = sigma^2/n e covariância nula.
    """
    matriz = matriz_contraste_e_media(fracao_tratada)
    cov_medias = desvio_erro ** 2 * np.diag([1.0 / ((1 - fracao_tratada) * n), 1.0 / (fracao_tratada * n)])
    return matriz @ cov_medias @ matriz.T


def margem_de_monte_carlo(taxa, n_replicas, quantil):
    """Margem quantil * sqrt(p (1 - p)/R) dos limites da equação (3.17)."""
    return quantil * math.sqrt(taxa * (1 - taxa) / n_replicas)
