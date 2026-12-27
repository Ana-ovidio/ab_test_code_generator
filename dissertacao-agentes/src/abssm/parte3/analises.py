"""Análises aplicadas a cada réplica simulada: estatística Z do filtro, diferença de médias, regressões.

Migrado de legado/parte3/parte3_simulacao.py (rejeita, modelo 1 e regressões de replica_grafo) e de
parte3_restricoes.py (z_lote e regressões de z_grafo).
"""
import numpy as np

from abssm.nucleo.kalman import filtra, filtra_lote


def estimativa_e_variancia(sistema, observacoes, covs_observacoes, alvo, variancia_inicial):
    """Estimativa filtrada do alvo no último período e a sua variância filtrada (l'a e l'P l)."""
    estado, cov_estado, _ = filtra(sistema, observacoes, covs_observacoes, variancia_inicial)
    vetor = sistema.alvos[alvo]
    return vetor @ estado, vetor @ cov_estado @ vetor


def rejeita(sistema, observacoes, covs_observacoes, alvo, valor_critico, variancia_inicial):
    """True se |Z| > valor_critico, com Z = l'a / sqrt(l'P l). Implementa as equações (3.1) e (3.2).

    Migrada de rejeita (legado/parte3/parte3_simulacao.py:77-80).
    """
    estimativa, variancia = estimativa_e_variancia(sistema, observacoes, covs_observacoes, alvo, variancia_inicial)
    return abs(estimativa) / np.sqrt(variancia) > valor_critico


def estatistica_z_em_lote(sistema, observacoes, covs_observacoes, alvo, variancia_inicial):
    """Estatística Z (equação (3.1)) de cada série de um lote.

    Migrada de z_lote (legado/parte3/parte3_restricoes.py:69-72).
    """
    estado, cov_estado, _ = filtra_lote(sistema.transicao, sistema.cov_choques, sistema.observacao, observacoes,
                                        covs_observacoes, variancia_inicial)
    vetor = sistema.alvos[alvo]
    return (estado @ vetor) / np.sqrt(np.einsum("i,bij,j->b", vetor, cov_estado, vetor))


def rejeita_diferenca_de_medias(n_controle, n_tratamento, media_controle, media_tratamento, var_controle,
                                var_tratamento, valor_critico):
    """Diferença de médias que reúne as unidades de todos os períodos, com a variância residual agregada.

    Análise de comparação da Seção 3.6 ("modelo 1"): a soma de quadrados de cada grupo é reconstruída das
    médias e das variâncias amostrais por período.
    Migrada de legado/parte3/parte3_simulacao.py:118-121.
    """
    total_controle, total_tratamento = n_controle.sum(), n_tratamento.sum()
    media_geral_controle = (n_controle * media_controle).sum() / total_controle
    media_geral_tratamento = (n_tratamento * media_tratamento).sum() / total_tratamento
    soma_quadrados = (((n_controle - 1) * var_controle
                       + n_controle * (media_controle - media_geral_controle) ** 2).sum()
                      + ((n_tratamento - 1) * var_tratamento
                         + n_tratamento * (media_tratamento - media_geral_tratamento) ** 2).sum())
    erro_padrao = np.sqrt(soma_quadrados / (total_controle + total_tratamento - 2)
                          * (1 / total_controle + 1 / total_tratamento))
    return abs(media_geral_tratamento - media_geral_controle) / erro_padrao > valor_critico


def matriz_de_regressores(tratamento, exposicao_candidata):
    """Regressores (1, W, exposição) de cada unidade: (n_periodos, n, 3) (Seção 3.4)."""
    return np.stack([np.ones_like(tratamento), tratamento, exposicao_candidata], axis=2)


def regressao_por_periodo(regressores, metrica):
    """Regressão de cada período sobre (1, W, exposição), resolvendo o sistema normal.

    Devolve coeficientes (n_periodos, 3) e a lista de H_t = s2_t inv(X_t'X_t), com a variância residual de
    n - 3 graus de liberdade (Seção 3.6; covariância da equação (2.37)).
    Migrada de replica_grafo (legado/parte3/parte3_simulacao.py:153-157).
    """
    n = metrica.shape[1]
    xx = np.einsum("tni,tnj->tij", regressores, regressores)
    coeficientes = np.linalg.solve(xx, np.einsum("tni,tn->ti", regressores, metrica)[..., None])[..., 0]
    residuos = metrica - np.einsum("tni,ti->tn", regressores, coeficientes)
    var_residual = (residuos ** 2).sum(1) / (n - 3)
    covs = [var_residual[t] * np.linalg.inv(xx[t]) for t in range(metrica.shape[0])]
    return coeficientes, covs


def inversa_xx(regressores):
    """inv(X_t'X_t) de cada período, calculada uma vez por grafo candidato (parte3_restricoes.py:152)."""
    return np.linalg.inv(np.einsum("tni,tnj->tij", regressores, regressores))


def regressao_por_periodo_com_inversa(regressores, inversa, metrica):
    """Regressão de cada período usando inv(X'X) já calculada (mesma conta de regressao_por_periodo).

    O caminho numérico (produto pela inversa) é o do algoritmo das restrições e é mantido para reproduzir
    o código antigo. Devolve coeficientes (n_periodos, 3) e covariâncias (n_periodos, 3, 3).
    Migrada de z_grafo (legado/parte3/parte3_restricoes.py:155-157).
    """
    n = metrica.shape[1]
    coeficientes = np.einsum("tij,tnj,tn->ti", inversa, regressores, metrica)
    var_residual = ((metrica - np.einsum("tni,ti->tn", regressores, coeficientes)) ** 2).sum(1) / (n - 3)
    return coeficientes, var_residual[:, None, None] * inversa
