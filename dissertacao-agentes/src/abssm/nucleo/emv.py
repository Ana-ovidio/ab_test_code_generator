"""Máxima verossimilhança dos cinco hiperparâmetros do modelo com efeito variável (Seção 3.6).

Hiperparâmetros: desvios-padrão dos choques de nível, de inclinação e de sazonalidade, persistência phi e
desvio-padrão do choque do efeito. A maximização usa L-BFGS-B em log dos desvios e logit de phi.

Há duas rotinas, migradas sem alteração numérica de dois programas antigos:
- emv_efeito_variavel: gradiente numérico do próprio otimizador (legado/parte3/parte3_simulacao.py:83-99);
- emv_efeito_variavel_em_lote: valor e gradiente por diferenças avançadas calculados em um único lote do
  filtro (legado/parte3/parte3_restricoes.py:109-129).
As duas maximizam a mesma verossimilhança; os caminhos numéricos diferem, e cada uma reproduz o seu programa.
"""
from dataclasses import dataclass

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit, logit

from abssm.nucleo.kalman import filtra, filtra_lote
from abssm.nucleo.sistema import monta_sistema


@dataclass(frozen=True)
class ConfiguracaoEmv:
    """Valores da maximização (contexto/dissertacao_AnaOvidio.md:4888; valores em configs/parte3.toml)."""

    partida_desvios_base: tuple          # ponto de partida dos três desvios da linha de base
    partida_phi: float                   # ponto de partida da persistência
    partida_desvio_choque_efeito: float  # ponto de partida do desvio do choque do efeito
    limites_log_desvio: tuple            # limites do logaritmo de cada desvio-padrão
    limites_logit_phi: tuple             # limites do logit da persistência
    periodos_fora_da_verossimilhanca: int
    variancia_inicial: float             # variância inicial dos estados na verossimilhança
    passo_gradiente: float               # passo das diferenças finitas
    periodo_sazonal: int


def _partida_e_limites(config):
    partida = np.r_[np.log(list(config.partida_desvios_base)), logit(config.partida_phi),
                    np.log(config.partida_desvio_choque_efeito)]
    limites = [tuple(config.limites_log_desvio)] * 3 + [tuple(config.limites_logit_phi),
                                                         tuple(config.limites_log_desvio)]
    return partida, limites


def _sistema_do_vetor(vetor, periodo_sazonal):
    """Sistema com efeito variável para o vetor (log dos três desvios, logit de phi, log do desvio do choque)."""
    return monta_sistema("variavel", com_grafo=False, phi=expit(vetor[3]), desvios_base=tuple(np.exp(vetor[:3])),
                         desvio_choque_efeito=np.exp(vetor[4]), periodo_sazonal=periodo_sazonal)


def emv_efeito_variavel(observacoes, covs_observacoes, config):
    """Estima os cinco hiperparâmetros de uma série; gradiente numérico do otimizador.

    Implementa a estimação descrita na Seção 3.6 (contexto/dissertacao_AnaOvidio.md:4888): L-BFGS-B com
    limites de caixa, partida diferente dos valores verdadeiros, verossimilhança sem os primeiros períodos.
    Devolve o sistema estimado, se o otimizador registrou convergência, phi e o desvio do choque do efeito.
    Migrada de emv_variavel (legado/parte3/parte3_simulacao.py:83-99).
    """
    partida, limites = _partida_e_limites(config)

    def menos_log_verossimilhanca(vetor):
        sistema = _sistema_do_vetor(vetor, config.periodo_sazonal)
        return -filtra(sistema, observacoes, covs_observacoes, config.variancia_inicial,
                       config.periodos_fora_da_verossimilhanca)[2]

    resultado = minimize(menos_log_verossimilhanca, partida, method="L-BFGS-B", bounds=limites,
                         options={"eps": config.passo_gradiente})
    phi = float(expit(resultado.x[3]))
    desvio_choque_efeito = float(np.exp(resultado.x[4]))
    sistema = monta_sistema("variavel", com_grafo=False, phi=phi, desvios_base=tuple(np.exp(resultado.x[:3])),
                            desvio_choque_efeito=desvio_choque_efeito, periodo_sazonal=config.periodo_sazonal)
    return sistema, bool(resultado.success), phi, desvio_choque_efeito


def emv_efeito_variavel_em_lote(observacoes, covs_observacoes, config):
    """Estima os cinco hiperparâmetros de uma série; valor e gradiente em um único lote do filtro.

    O gradiente é aproximado por diferenças avançadas com o passo de config, avaliando os seis sistemas
    (ponto e cinco deslocamentos) de uma vez. Devolve o sistema estimado e a convergência.
    Migrada de emv_z e _sistemas (legado/parte3/parte3_restricoes.py:109-129).
    """
    partida, limites = _partida_e_limites(config)
    passo = config.passo_gradiente

    def valor_e_gradiente(vetor):
        vetores = np.vstack([vetor, vetor + passo * np.eye(5)])
        sistemas = [_sistema_do_vetor(v, config.periodo_sazonal) for v in vetores]
        transicoes = np.stack([s.transicao for s in sistemas])
        covs_choques = np.stack([s.cov_choques for s in sistemas])
        valores = -filtra_lote(transicoes, covs_choques, sistemas[0].observacao, observacoes, covs_observacoes,
                               config.variancia_inicial, config.periodos_fora_da_verossimilhanca)[2]
        return valores[0], (valores[1:] - valores[0]) / passo

    resultado = minimize(valor_e_gradiente, partida, jac=True, method="L-BFGS-B", bounds=limites)
    sistema = monta_sistema("variavel", com_grafo=False, phi=float(expit(resultado.x[3])),
                            desvios_base=tuple(np.exp(resultado.x[:3])),
                            desvio_choque_efeito=float(np.exp(resultado.x[4])),
                            periodo_sazonal=config.periodo_sazonal)
    return sistema, bool(resultado.success)
