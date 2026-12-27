"""Filtro de Kalman (um caso e em lote), verossimilhança e recursão de covariância.

Migrado de legado/parte3/parte3_dimensiona.py (cov_final), parte3_simulacao.py (filtra) e
parte3_restricoes.py (filtra_lote). A atualização usa a forma de Joseph, estável com a variância inicial
grande que aproxima a inicialização difusa; a previsão só ocorre entre períodos (não após o último).
"""
import logging

import numpy as np

# Valor devolvido como log-verossimilhança quando o determinante da covariância da inovação não é finito ou
# não é positivo. É o valor do código antigo (legado/parte3/parte3_simulacao.py:70 e parte3_restricoes.py:62),
# do qual a regressão depende; o texto não o cita (contexto/dissertacao_AnaOvidio.md:4888). Fica aqui, e não
# em configs/, porque o núcleo não lê configuração e o valor não é de planejamento: só serve para o
# otimizador rejeitar o ponto. Registrado em docs/escolhas_de_implementacao.md (E3-G-16).
# Registro no log: a ocorrência é emitida em nível DEBUG, que NÃO chega a execucao.log (as etapas gravam a
# partir de INFO e os processos filhos das réplicas não têm manipulador de log). O valor só aparece dentro
# da maximização; o desfecho de cada réplica fica nos resultados (campo emv_convergiu) e a taxa de
# convergência, nos resumos (E3-G-16).
VEROSSIMILHANCA_INVALIDA = -1e10

_registro = logging.getLogger(__name__)


def covariancia_final(sistema, cov_observacoes, n_periodos, variancia_inicial):
    """Covariância filtrada dos estados no último período, P_{T|T}, sem usar as observações.

    Recursão de covariância das equações (1.49), base da equação (3.7).
    cov_observacoes: matriz H fixa ou lista (ou tupla) com uma matriz H_t por período.
    variancia_inicial: variância inicial de todos os estados (aproxima a inicialização difusa).
    Migrada de cov_final (legado/parte3/parte3_dimensiona.py:83-96).
    """
    transicao, cov_choques, observacao = sistema.transicao, sistema.cov_choques, sistema.observacao
    identidade = np.eye(sistema.dimensao)
    cov_estado = np.eye(sistema.dimensao) * variancia_inicial
    for t in range(n_periodos):
        cov_obs = cov_observacoes[t] if isinstance(cov_observacoes, (list, tuple)) else cov_observacoes
        cov_inovacao = observacao @ cov_estado @ observacao.T + cov_obs
        ganho = cov_estado @ observacao.T @ np.linalg.inv(cov_inovacao)
        fator = identidade - ganho @ observacao
        cov_estado = fator @ cov_estado @ fator.T + ganho @ cov_obs @ ganho.T      # forma de Joseph
        cov_estado = (cov_estado + cov_estado.T) / 2
        if t < n_periodos - 1:
            cov_estado = transicao @ cov_estado @ transicao.T + cov_choques
    return cov_estado


def filtra(sistema, observacoes, covs_observacoes, variancia_inicial, periodos_fora_da_verossimilhanca=0):
    """Filtro de Kalman de uma série; devolve estado e covariância filtrados finais e a log-verossimilhança.

    observacoes: (n_periodos, p); covs_observacoes: sequência de n_periodos matrizes (p, p).
    periodos_fora_da_verossimilhanca: períodos iniciais excluídos da soma da verossimilhança.
    Se o determinante da covariância da inovação não for finito e positivo, devolve
    VEROSSIMILHANCA_INVALIDA. A ocorrência é emitida só em nível DEBUG e não aparece em execucao.log (ver o
    comentário da constante).
    Migrada de filtra (legado/parte3/parte3_simulacao.py:51-74).
    """
    transicao, cov_choques, observacao = sistema.transicao, sistema.cov_choques, sistema.observacao
    identidade = np.eye(sistema.dimensao)
    estado = np.zeros(sistema.dimensao)
    cov_estado = np.eye(sistema.dimensao) * variancia_inicial
    log_verossimilhanca = 0.0
    n_periodos = len(observacoes)
    for t in range(n_periodos):
        inovacao = observacoes[t] - observacao @ estado
        cov_inovacao = observacao @ cov_estado @ observacao.T + covs_observacoes[t]
        inversa = np.linalg.inv(cov_inovacao)
        ganho = cov_estado @ observacao.T @ inversa
        estado = estado + ganho @ inovacao
        fator = identidade - ganho @ observacao
        cov_estado = fator @ cov_estado @ fator.T + ganho @ covs_observacoes[t] @ ganho.T      # forma de Joseph
        cov_estado = (cov_estado + cov_estado.T) / 2
        if t >= periodos_fora_da_verossimilhanca:
            determinante = np.linalg.det(cov_inovacao)
            if not np.isfinite(determinante) or determinante <= 0:
                _registro.debug("determinante inválido da covariância da inovação no período %d", t)
                return estado, cov_estado, VEROSSIMILHANCA_INVALIDA
            log_verossimilhanca -= 0.5 * (np.log(determinante) + inovacao @ inversa @ inovacao)
        if t < n_periodos - 1:
            estado = transicao @ estado
            cov_estado = transicao @ cov_estado @ transicao.T + cov_choques
    return estado, cov_estado, log_verossimilhanca


def filtra_lote(transicao, cov_choques, observacao, observacoes, covs_observacoes, variancia_inicial,
                periodos_fora_da_verossimilhanca=0):
    """Filtro de Kalman para um lote de B séries (ou de B sistemas com a mesma série).

    transicao, cov_choques: (k, k) ou (B, k, k); observacoes: (T, p) ou (B, T, p);
    covs_observacoes: (T, p, p) ou (B, T, p, p).
    Devolve estado (B, k), covariância (B, k, k) e log-verossimilhança (B,). Onde o determinante da
    covariância da inovação não é finito e positivo, a log-verossimilhança recebe VEROSSIMILHANCA_INVALIDA
    (emitido só em nível DEBUG; não aparece em execucao.log, ver o comentário da constante).
    Migrada de filtra_lote (legado/parte3/parte3_restricoes.py:35-66).
    """
    dimensao = observacao.shape[1]
    n_lote = max(transicao.shape[0] if transicao.ndim == 3 else 1,
                 observacoes.shape[0] if observacoes.ndim == 3 else 1)
    n_periodos = observacoes.shape[-2]
    estado = np.zeros((n_lote, dimensao))
    cov_estado = np.broadcast_to(np.eye(dimensao) * variancia_inicial, (n_lote, dimensao, dimensao)).copy()
    log_verossimilhanca = np.zeros(n_lote)
    observacao_t, identidade = observacao.T, np.eye(dimensao)
    for t in range(n_periodos):
        obs_t, cov_obs = observacoes[..., t, :], covs_observacoes[..., t, :, :]
        inovacao = obs_t - estado @ observacao_t
        cov_inovacao = observacao @ cov_estado @ observacao_t + cov_obs
        inversa = np.linalg.inv(cov_inovacao)
        ganho = cov_estado @ observacao_t @ inversa
        estado = estado + (ganho @ inovacao[..., None])[..., 0]
        fator = identidade - ganho @ observacao
        cov_estado = (fator @ cov_estado @ np.swapaxes(fator, 1, 2)
                      + ganho @ cov_obs @ np.swapaxes(ganho, 1, 2))      # forma de Joseph
        cov_estado = (cov_estado + np.swapaxes(cov_estado, 1, 2)) / 2
        if t >= periodos_fora_da_verossimilhanca:
            determinante = np.linalg.det(cov_inovacao)
            invalido = ~np.isfinite(determinante) | (determinante <= 0)
            log_verossimilhanca -= 0.5 * (np.log(np.where(invalido, 1.0, determinante))
                                          + np.einsum("bi,bij,bj->b", inovacao, inversa, inovacao))
            if invalido.any():
                _registro.debug("determinante inválido em %d séries do lote no período %d", int(invalido.sum()), t)
            log_verossimilhanca[invalido] = VEROSSIMILHANCA_INVALIDA
        if t < n_periodos - 1:
            estado = (transicao @ estado[..., None])[..., 0]
            cov_estado = transicao @ cov_estado @ np.swapaxes(transicao, -1, -2) + cov_choques
    return estado, cov_estado, log_verossimilhanca
