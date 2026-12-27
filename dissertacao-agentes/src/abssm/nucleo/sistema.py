"""Matrizes do modelo em espaço de estados: tendência linear local, sazonalidade e efeitos.

Migrado de legado/parte3/parte3_dimensiona.py (função sistema, linhas 42-80).
"""
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Sistema:
    """Sistema em espaço de estados.

    transicao: matriz de transição dos estados (o T em negrito do texto).
    cov_choques: matriz de covariância dos choques dos estados (Q).
    observacao: matriz que liga os estados às observações do período (C).
    dimensao: número de estados.
    alvos: vetores que selecionam o efeito de interesse (o vetor l da equação (3.7)), por nome.
    """

    transicao: np.ndarray
    cov_choques: np.ndarray
    observacao: np.ndarray
    dimensao: int
    alvos: dict


def monta_sistema(efeito, com_grafo, phi, desvios_base, desvio_choque_efeito, periodo_sazonal):
    """Monta o sistema do modelo (3.6), com ou sem as observações da regressão com grafo.

    Estados: [nível, inclinação, sazonalidade em t, ..., t - periodo_sazonal + 2, efeito(s), (efeito de
    vizinhança)]. Dimensão 9, 10, 10 ou 11 com período sazonal 7.

    efeito: "constante" (um estado tau) ou "variavel" (dois estados, tau_t e tau_bar, com
        tau_{t+1} = tau_bar + phi (tau_t - tau_bar) + xi_t; implementa a equação (3.10)).
    com_grafo: False para as observações sem grafo (médias do controle e do tratamento, equação (3.6));
        True para intercepto e coeficientes do tratamento e da exposição (Seção 3.4).
    desvios_base: desvios-padrão dos choques de nível, de inclinação e de sazonalidade.
    desvio_choque_efeito: desvio-padrão do choque xi_t (só com efeito variável).
    Alvos: "tau" e "direto" (último estado de efeito: tau ou tau_bar); com grafo, "vizinhanca" e
    "global" = direto + vizinhança (equação (3.19)).
    """
    n_base = 2 + (periodo_sazonal - 1)
    n_efeito = 1 if efeito == "constante" else 2
    dimensao = n_base + n_efeito + int(com_grafo)
    transicao = np.zeros((dimensao, dimensao))
    cov_choques = np.zeros((dimensao, dimensao))
    transicao[0, 0] = transicao[0, 1] = transicao[1, 1] = 1.0
    transicao[2, 2:n_base] = -1.0
    for j in range(1, periodo_sazonal - 1):
        transicao[2 + j, 1 + j] = 1.0
    cov_choques[0, 0] = desvios_base[0] ** 2
    cov_choques[1, 1] = desvios_base[1] ** 2
    cov_choques[2, 2] = desvios_base[2] ** 2
    if efeito == "constante":
        transicao[n_base, n_base] = 1.0
    else:
        transicao[n_base, n_base] = phi
        transicao[n_base, n_base + 1] = 1.0 - phi
        transicao[n_base + 1, n_base + 1] = 1.0
        cov_choques[n_base, n_base] = desvio_choque_efeito ** 2
    if com_grafo:
        transicao[dimensao - 1, dimensao - 1] = 1.0
    observacao = np.zeros((3 if com_grafo else 2, dimensao))
    observacao[0, 0] = observacao[0, 2] = 1.0
    if com_grafo:
        observacao[1, n_base] = 1.0
        observacao[2, dimensao - 1] = 1.0
    else:
        observacao[1, 0] = observacao[1, 2] = observacao[1, n_base] = 1.0
    identidade = np.eye(dimensao)
    indice_efeito = n_base + n_efeito - 1
    alvos = {"tau": identidade[indice_efeito], "direto": identidade[indice_efeito]}
    if com_grafo:
        alvos["global"] = identidade[indice_efeito] + identidade[dimensao - 1]
        alvos["vizinhanca"] = identidade[dimensao - 1]
    return Sistema(transicao=transicao, cov_choques=cov_choques, observacao=observacao, dimensao=dimensao,
                   alvos=alvos)
