"""PRG1-04, estimadores sem otimização numérica: linear simples, determinístico, M1, M2 e M2c.

Migrado de legado/parte1/sim_cap1.py (_mqo, linear_simples, determinista, m1, m2). Todos usam as estatísticas
por dia e grupo dos dias 1 a `dia` (abssm.parte1.gerador.Celulas) e, pela equação (2.23), equivalem aos mesmos
estimadores calculados com as unidades.
"""
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class AjusteMqo:
    """Resultado de mínimos quadrados nas células: coeficientes, pseudo-inversa de X'NX, SQR e graus de liberdade."""

    coeficientes: np.ndarray
    inversa: np.ndarray
    soma_quadrados_residuos: float
    graus_de_liberdade: float


@dataclass(frozen=True)
class AjusteDecaimento:
    """Resultado de M2 ou M2c: efeito no último dia, efeito de longo prazo, variâncias e phi escolhido."""

    efeito: float
    variancia: float
    longo_prazo: float
    variancia_longo_prazo: float
    phi: float


def _celulas_em_linha(celulas, dia):
    recorte = celulas.ate(dia)
    return recorte.n.ravel(), recorte.media.ravel(), recorte.soma_quadrados.ravel()


def mqo_nas_celulas(celulas, dia, colunas_do_tratamento, periodo_sazonal):
    """Mínimos quadrados nas médias por célula de dia e grupo, ponderados por n.

    Equivale à regressão por unidade da equação (2.11) (forma agregada, equação (2.23)): colunas
    [colunas do tratamento, 1, dia, periodo_sazonal - 1 indicadoras de dia da semana], isto é, Z = [1 t S] da
    equação (2.12). A solução usa a pseudo-inversa de X'NX, que é a de norma mínima quando falta posto
    (ctx:2381-2383); SQR = parcela entre células + soma de quadrados dentro das células; graus de liberdade =
    total de unidades menos o posto.
    colunas_do_tratamento: função (atribuicao, indice_do_dia, n) -> lista de colunas.
    Migrada de _mqo (legado/parte1/sim_cap1.py:67-77).
    """
    n, media, soma_quadrados = _celulas_em_linha(celulas, dia)
    indice_do_dia = np.repeat(np.arange(dia), 2)
    atribuicao = np.tile([0.0, 1.0], dia)
    desenho = np.column_stack(colunas_do_tratamento(atribuicao, indice_do_dia, n)
                              + [np.ones(2 * dia), indice_do_dia + 1.0,
                                 np.eye(periodo_sazonal)[indice_do_dia % periodo_sazonal][:, 1:]])
    produto = desenho.T @ (n[:, None] * desenho)
    inversa = np.linalg.pinv(produto)
    coeficientes = inversa @ (desenho.T @ (n * media))
    soma_quadrados_residuos = (n * (media - desenho @ coeficientes) ** 2).sum() + soma_quadrados.sum()
    return AjusteMqo(coeficientes, inversa, soma_quadrados_residuos, n.sum() - np.linalg.matrix_rank(produto))


def linear_simples(celulas, dia):
    """Diferença de médias com as unidades dos dias 1 a `dia`; devolve (efeito, variância estimada).

    Implementa as equações (2.5) e (2.10), com sigma^2 = SQR/(N - 2) (ctx:1369-1373).
    Migrada de linear_simples (legado/parte1/sim_cap1.py:80-84).
    """
    recorte = celulas.ate(dia)
    n, media, soma_quadrados = recorte.n, recorte.media, recorte.soma_quadrados
    n_por_grupo = n.sum(0)
    media_por_grupo = (n * media).sum(0) / n_por_grupo
    variancia_residual = ((soma_quadrados.sum() + (n * (media - media_por_grupo) ** 2).sum())
                          / (n_por_grupo.sum() - 2))
    return media_por_grupo[1] - media_por_grupo[0], variancia_residual * (1 / n_por_grupo).sum()


def _coluna_da_atribuicao(atribuicao, _indice_do_dia, _n):
    return [atribuicao]


def deterministico(celulas, dia, periodo_sazonal):
    """Tendência e sazonalidade determinísticas com tau constante; devolve (efeito, variância estimada).

    Coeficiente de W na regressão (2.11), igual à equação (2.14), e variância sigma^2 [(X'X)^+]_{WW}, que com
    posto completo é a das equações (2.15) e (2.16) (ctx:2353).
    Migrada de determinista (legado/parte1/sim_cap1.py:87-89).
    """
    ajuste = mqo_nas_celulas(celulas, dia, _coluna_da_atribuicao, periodo_sazonal)
    return (ajuste.coeficientes[0],
            ajuste.soma_quadrados_residuos / ajuste.graus_de_liberdade * ajuste.inversa[0, 0])


def efeito_por_periodo(celulas, dia):
    """M1: contraste do dia `dia`; devolve (efeito, variância estimada).

    Implementa as equações (2.43) e (2.44), com sigma^2 combinada em todas as células dos dias 1 a `dia`,
    com N - 2 dia graus de liberdade (ctx:2385). Migrada de m1 (legado/parte1/sim_cap1.py:92-95).
    """
    recorte = celulas.ate(dia)
    n, media, soma_quadrados = recorte.n, recorte.media, recorte.soma_quadrados
    variancia_residual = soma_quadrados.sum() / (n.sum() - 2 * dia)
    return media[dia - 1, 1] - media[dia - 1, 0], variancia_residual * (1 / n[dia - 1]).sum()


def _colunas_do_decaimento(phi, centrar):
    """Colunas W e W phi^Delta da equação (2.45); em M2c, W é trocado por W - p_t nas duas (ctx:2357)."""

    def colunas(atribuicao, indice_do_dia, n):
        if centrar:
            por_dia = n.reshape(-1, 2)
            proporcao_tratada = por_dia[:, 1] / por_dia.sum(1)
            atribuicao = atribuicao - proporcao_tratada[indice_do_dia]
        return [atribuicao, atribuicao * phi ** indice_do_dia]

    return colunas


def _criterio_da_grade(ajuste_e_phi):
    """Menor SQR; em caso de empate, o menor phi (legado/parte1/sim_cap1.py:107)."""
    return (ajuste_e_phi[0].soma_quadrados_residuos, ajuste_e_phi[1])


def decaimento_exponencial(celulas, dia, centrar, grade_phi, periodo_sazonal):
    """M2 (centrar=False) e M2c (centrar=True): decaimento exponencial da equação (2.45).

    phi é escolhido por mínimos quadrados perfilados na grade (ctx:2356, ctx:2084-2086). A estimativa do
    efeito no dia `dia` é tau_bar + d_{t0} phi^(dia - 1), com variância sigma^2 lam' A^+ lam, condicional a
    phi (ctx:2385-2388); tau_bar é o coeficiente de W, com variância sigma^2 [A^+]_{00}.
    Migrada de m2 (legado/parte1/sim_cap1.py:98-110).
    """
    ajustes = [(mqo_nas_celulas(celulas, dia, _colunas_do_decaimento(phi, centrar), periodo_sazonal), phi)
               for phi in grade_phi]
    ajuste, phi = min(ajustes, key=_criterio_da_grade)
    combinacao = np.zeros(len(ajuste.coeficientes))
    combinacao[0], combinacao[1] = 1.0, phi ** (dia - 1)
    variancia_residual = ajuste.soma_quadrados_residuos / ajuste.graus_de_liberdade
    return AjusteDecaimento(
        efeito=combinacao @ ajuste.coeficientes, variancia=variancia_residual * combinacao @ ajuste.inversa @ combinacao,
        longo_prazo=ajuste.coeficientes[0], variancia_longo_prazo=variancia_residual * ajuste.inversa[0, 0], phi=phi)
