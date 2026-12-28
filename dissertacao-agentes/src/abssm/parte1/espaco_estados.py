"""PRG1-04, modelos em espaço de estados: tau constante e M3 (reversão à média), por máxima verossimilhança.

Migrado de legado/parte1/sim_cap1.py (_matrizes, _ajustar, _filtrar, estados_constante, m3). O filtro é o de
abssm.parte1.filtro (kf.c ou a mesma conta em NumPy). `ctx:N` é contexto/dissertacao_AnaOvidio.txt:N.
"""
from dataclasses import dataclass

import numpy as np
from scipy.optimize import minimize

ESCALAS = ("dp", "log")      # "dp": busca nos desvios-padrão (o estudo); "log": em log sigma^2 (só na checagem)


@dataclass(frozen=True)
class ConfiguracaoDoAjuste:
    """O que a máxima verossimilhança precisa além dos dados: filtro, dimensões, limites e pontos de partida.

    filtro: função com a interface de abssm.parte1.filtro.filtra_duas_series.
    ponto_inicial: desvios-padrão (eta, zeta, omega, xi) e logit(phi) dos valores iniciais (ctx:2362).
    periodos_fora_da_verossimilhanca: 5 no estudo, 8 na análise de sensibilidade (ctx:2363, ctx:2405).
    """

    filtro: object
    periodo_sazonal: int
    variancia_inicial: float
    periodos_fora_da_verossimilhanca: int
    ponto_inicial: np.ndarray
    limites_do_desvio: tuple
    limites_log_variancia: tuple
    limites_logit_phi: tuple
    faixa_do_log_variancia_sorteado: tuple
    faixa_do_logit_sorteado: tuple
    piso_do_desvio_na_escala_log: float
    teto_da_funcao_objetivo: float


@dataclass(frozen=True)
class AjusteEspacoEstados:
    """Resultado da máxima verossimilhança: último estado filtrado, sua covariância e os hiperparâmetros.

    parametros: ponto de maior verossimilhança (desvios-padrão e, em M3, logit(phi)).
    parametros_dos_pontos_fixos: o melhor ponto só entre os pontos de partida fixos (sem os sorteados).
    """

    estado: np.ndarray
    covariancia: np.ndarray
    parametros: np.ndarray
    parametros_dos_pontos_fixos: np.ndarray
    log_verossimilhanca: float


@dataclass(frozen=True)
class ResultadoM3:
    """M3: efeito no último dia, efeito de longo prazo, variâncias, hiperparâmetros e verossimilhança."""

    efeito: float
    variancia: float
    longo_prazo: float
    variancia_longo_prazo: float
    parametros: np.ndarray
    parametros_dos_pontos_fixos: np.ndarray
    log_verossimilhanca: float


def configuracao_do_ajuste(par, filtro, periodos_fora_da_verossimilhanca=None):
    """Monta a ConfiguracaoDoAjuste a partir dos parâmetros da Parte 1 (abssm.parte1.parametros.Parametros)."""
    oti, fil = par.otimizacao, par.filtro
    if periodos_fora_da_verossimilhanca is None:
        periodos_fora_da_verossimilhanca = fil.periodos_fora_da_verossimilhanca
    return ConfiguracaoDoAjuste(
        filtro=filtro, periodo_sazonal=par.estimacao.periodo_sazonal, variancia_inicial=fil.variancia_inicial,
        periodos_fora_da_verossimilhanca=periodos_fora_da_verossimilhanca, ponto_inicial=oti.ponto_inicial,
        limites_do_desvio=oti.limites_do_desvio, limites_log_variancia=oti.limites_log_variancia_da_checagem,
        limites_logit_phi=oti.limites_logit_phi,
        faixa_do_log_variancia_sorteado=oti.faixa_do_log_variancia_sorteado,
        faixa_do_logit_sorteado=oti.faixa_do_logit_sorteado,
        piso_do_desvio_na_escala_log=oti.piso_do_desvio_na_escala_log,
        teto_da_funcao_objetivo=oti.teto_da_funcao_objetivo)


def phi_do_logit(logit):
    """phi = 1 / (1 + exp(-logit)): a busca é feita na escala logística (ctx:2361-2362)."""
    return 1 / (1 + np.exp(-logit))


def matrizes_do_sistema(parametros, dinamico, periodo_sazonal):
    """Transição, covariância dos choques (na dimensão do estado) e matriz de observação.

    Estado [mu, nu, s - 1 sazonais, tau] (dimensão s + 2), com a transição da equação (2.21) (tendência linear
    local (2.18)-(2.19) e sazonal (2.20)) e tau constante sem choque (ctx:1622-1624); com dinamico=True, estado
    [..., tau_t, tau_bar] (dimensão s + 3) e o bloco do efeito da equação (2.52). Observação: matriz C da
    equação (2.24) com t0 = 1 (a coluna de tau_bar é nula).
    parametros: desvios-padrão de eta, zeta e omega e, se dinamico, de xi e logit(phi).
    Migrada de _matrizes (legado/parte1/sim_cap1.py:119-137).
    """
    dimensao = periodo_sazonal + 3 if dinamico else periodo_sazonal + 2
    posicao_do_efeito = periodo_sazonal + 1
    transicao = np.zeros((dimensao, dimensao))
    transicao[0, 0] = transicao[0, 1] = transicao[1, 1] = 1.0
    transicao[2, 2:periodo_sazonal + 1] = -1.0
    for j in range(3, periodo_sazonal + 1):
        transicao[j, j - 1] = 1.0
    cov_choques = np.zeros((dimensao, dimensao))
    for posicao in (0, 1, 2):
        cov_choques[posicao, posicao] = parametros[posicao] ** 2
    observacao = np.zeros((2, dimensao))
    observacao[:, 0] = observacao[:, 2] = 1.0
    observacao[1, posicao_do_efeito] = 1.0
    if dinamico:
        phi = phi_do_logit(parametros[4])
        posicao_do_longo_prazo = periodo_sazonal + 2
        transicao[posicao_do_efeito, posicao_do_efeito] = phi
        transicao[posicao_do_efeito, posicao_do_longo_prazo] = 1 - phi
        transicao[posicao_do_longo_prazo, posicao_do_longo_prazo] = 1.0
        cov_choques[posicao_do_efeito, posicao_do_efeito] = parametros[3] ** 2
    else:
        transicao[posicao_do_efeito, posicao_do_efeito] = 1.0
    return transicao, cov_choques, observacao


def medias_e_variancias(celulas, dia):
    """Observações do filtro: médias por grupo e H_t fixada pelas variâncias amostrais de cada grupo.

    H_t = diag(s2_0t / n_0t, s2_1t / n_1t), com s2 a variância amostral (denominador n - 1) (ctx:1677-1679,
    ctx:2359; legado/parte1/sim_cap1.py:145-146).
    """
    recorte = celulas.ate(dia)
    return (np.ascontiguousarray(recorte.media),
            np.ascontiguousarray(recorte.soma_quadrados / (recorte.n - 1) / recorte.n))


def filtra_com_parametros(celulas, dia, parametros, dinamico, cfg):
    """Filtro com hiperparâmetros dados; devolve (log-verossimilhança, estado, covariância) do dia `dia`.

    Migrada de _filtrar (legado/parte1/sim_cap1.py:177-179).
    """
    medias, variancias = medias_e_variancias(celulas, dia)
    return cfg.filtro(medias, variancias, *matrizes_do_sistema(parametros, dinamico, cfg.periodo_sazonal),
                      cfg.variancia_inicial, cfg.periodos_fora_da_verossimilhanca)


class _Busca:
    """Função objetivo e mudança de escala de uma máxima verossimilhança (legado/parte1/sim_cap1.py:147-157)."""

    def __init__(self, medias, variancias, dinamico, escala, cfg):
        self.medias, self.variancias, self.dinamico, self.escala, self.cfg = medias, variancias, dinamico, escala, cfg
        self.n_desvios = 4 if dinamico else 3
        limites = [cfg.limites_do_desvio if escala == "dp" else cfg.limites_log_variancia] * self.n_desvios
        self.limites = limites + ([cfg.limites_logit_phi] if dinamico else [])

    def para_a_escala_da_busca(self, parametros):
        """Desvios-padrão -> escala da busca: identidade ("dp") ou log sigma^2, com piso no desvio ("log")."""
        if self.escala == "dp":
            return parametros
        k = self.n_desvios
        return np.r_[2 * np.log(np.maximum(parametros[:k], self.cfg.piso_do_desvio_na_escala_log)), parametros[k:]]

    def para_desvios(self, ponto):
        """Escala da busca -> desvios-padrão."""
        if self.escala == "dp":
            return ponto
        k = self.n_desvios
        return np.r_[np.exp(ponto[:k] / 2), ponto[k:]]

    def objetivo(self, ponto):
        """Menos a log-verossimilhança (2.28), limitada ao teto quando a verossimilhança não é finita."""
        sistema = matrizes_do_sistema(self.para_desvios(ponto), self.dinamico, self.cfg.periodo_sazonal)
        log_verossimilhanca = self.cfg.filtro(self.medias, self.variancias, *sistema, self.cfg.variancia_inicial,
                                              self.cfg.periodos_fora_da_verossimilhanca)[0]
        return min(-log_verossimilhanca, self.cfg.teto_da_funcao_objetivo)

    def otimiza(self, partida):
        """L-BFGS-B com gradiente por diferenças finitas e opções padrão do SciPy (ctx:2360; sim_cap1.py:157)."""
        return minimize(self.objetivo, self.para_a_escala_da_busca(np.asarray(partida, float)), method="L-BFGS-B",
                        bounds=self.limites)


def _valor_da_objetivo(solucao):
    return solucao.fun


def ajusta_por_maxima_verossimilhanca(celulas, dia, primeira_partida, dinamico, cfg, phis_iniciais_fixos=(),
                                      semente=None, n_sorteados=0, escala="dp"):
    """Máxima verossimilhança dos hiperparâmetros por L-BFGS-B, com vários pontos de partida (ctx:2359-2369).

    Pontos de partida, na ordem: primeira_partida; uma variante do ponto inicial para cada phi de
    phis_iniciais_fixos; e, se há semente, n_sorteados pontos com log sigma^2 uniforme e logit(phi) uniforme
    nas faixas da configuração. Cada ponto sorteado consome quatro uniformes e mais uma, também no modelo com
    tau constante, que usa só os três primeiros desvios. Retém-se a solução de maior verossimilhança (a
    primeira, em caso de empate). Só otimiza se dia > periodos_fora_da_verossimilhanca + 1; senão filtra com
    primeira_partida (ctx:2377-2378).
    Migrada de _ajustar (legado/parte1/sim_cap1.py:140-174).
    """
    medias, variancias = medias_e_variancias(celulas, dia)
    busca = _Busca(medias, variancias, dinamico, escala, cfg)
    parametros = np.asarray(primeira_partida, float)
    parametros_dos_pontos_fixos = parametros
    if dia > cfg.periodos_fora_da_verossimilhanca + 1:
        partidas = [parametros]
        for phi_inicial in phis_iniciais_fixos:
            variante = cfg.ponto_inicial.copy()
            variante[4] = np.log(phi_inicial / (1 - phi_inicial))
            partidas.append(variante)
        solucoes = [busca.otimiza(partida) for partida in partidas]
        parametros_dos_pontos_fixos = busca.para_desvios(min(solucoes, key=_valor_da_objetivo).x)
        if semente is not None:
            gerador = np.random.default_rng(semente)
            for _ in range(n_sorteados):
                desvios = np.exp(gerador.uniform(*cfg.faixa_do_log_variancia_sorteado, 4) / 2)
                logit = gerador.uniform(*cfg.faixa_do_logit_sorteado)
                solucoes.append(busca.otimiza(np.r_[desvios, logit] if dinamico else desvios[:3]))
        parametros = busca.para_desvios(min(solucoes, key=_valor_da_objetivo).x)
    log_verossimilhanca, estado, covariancia = cfg.filtro(
        medias, variancias, *matrizes_do_sistema(parametros, dinamico, cfg.periodo_sazonal), cfg.variancia_inicial,
        cfg.periodos_fora_da_verossimilhanca)
    return AjusteEspacoEstados(estado, covariancia, parametros, parametros_dos_pontos_fixos, log_verossimilhanca)


def espaco_de_estados_tau_constante(celulas, dia, cfg, n_sorteados, primeira_partida=None, semente=None):
    """Espaço de estados na forma agregada (2.24) com tau constante; devolve (efeito, variância, parâmetros).

    Três hiperparâmetros (desvios de eta, zeta e omega); pontos de partida: os valores iniciais e n_sorteados
    pontos sorteados (ctx:2369). Migrada de estados_constante (legado/parte1/sim_cap1.py:186-188).
    """
    if primeira_partida is None:
        primeira_partida = cfg.ponto_inicial[:3].copy()
    ajuste = ajusta_por_maxima_verossimilhanca(celulas, dia, primeira_partida, False, cfg, (), semente, n_sorteados)
    posicao = cfg.periodo_sazonal + 1
    return ajuste.estado[posicao], ajuste.covariancia[posicao, posicao], ajuste.parametros


def espaco_de_estados_reversao_a_media(celulas, dia, cfg, phis_iniciais_fixos, n_sorteados, primeira_partida=None,
                                       semente=None, escala="dp"):
    """M3: espaço de estados com reversão à média, equação (2.52).

    Cinco hiperparâmetros (desvios de eta, zeta, omega e xi, e phi); pontos de partida: os valores iniciais,
    as variantes com phi de phis_iniciais_fixos e n_sorteados pontos sorteados (ctx:2366-2368).
    Migrada de m3 (legado/parte1/sim_cap1.py:191-194).
    """
    if primeira_partida is None:
        primeira_partida = cfg.ponto_inicial
    ajuste = ajusta_por_maxima_verossimilhanca(celulas, dia, primeira_partida, True, cfg, phis_iniciais_fixos,
                                               semente, n_sorteados, escala)
    efeito, longo_prazo = cfg.periodo_sazonal + 1, cfg.periodo_sazonal + 2
    return ResultadoM3(
        efeito=ajuste.estado[efeito], variancia=ajuste.covariancia[efeito, efeito],
        longo_prazo=ajuste.estado[longo_prazo], variancia_longo_prazo=ajuste.covariancia[longo_prazo, longo_prazo],
        parametros=ajuste.parametros, parametros_dos_pontos_fixos=ajuste.parametros_dos_pontos_fixos,
        log_verossimilhanca=ajuste.log_verossimilhanca)
