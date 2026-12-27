"""Dimensionamento pelas fórmulas: variância planejada, bisseção em n e enumeração em T (Seções 3.2 a 3.5).

Migrado de legado/parte3/parte3_dimensiona.py (H_planejada, variancia, n_minimo, dimensiona e o sugestor).
Dado o efeito mínimo detectável, o nível de significância e o poder, devolve o menor número de unidades por
período (n) e de períodos (n_periodos, o T do texto) que satisfaz a restrição de poder.
"""
from dataclasses import dataclass, replace

import numpy as np

from abssm.nucleo.kalman import covariancia_final
from abssm.nucleo.poder import poder_teste_z, soma_quantis
from abssm.nucleo.sistema import monta_sistema


@dataclass(frozen=True)
class ModeloPlanejado:
    """Hipóteses de planejamento com que a variância do efeito-alvo é calculada.

    efeito: "constante" ou "variavel" (equação (3.10)).
    alvo: "tau" (efeito, ou efeito de longo prazo), "direto", "vizinhanca" ou "global" (os três últimos
        exigem grafo).
    n_efetivo_vizinhos: média harmônica do número efetivo de vizinhos (equação (3.20)); None sem grafo.
    regioes: número de regiões por período; se informado, n_efetivo_vizinhos = n / regioes - 1.
    """

    desvio_erro: float
    desvios_base: tuple
    periodo_sazonal: int
    variancia_inicial: float
    fracao_tratada: float
    efeito: str = "constante"
    phi: float = 0.0
    desvio_choque_efeito: float = 0.0
    alvo: str = "tau"
    n_efetivo_vizinhos: float | None = None
    regioes: int | None = None


@dataclass(frozen=True)
class LinhaDoDimensionamento:
    """Resultado de uma duração: menor n viável, total, custo, iterações da bisseção, poder e MDE."""

    n_periodos: int
    n: int | None
    viavel: bool
    total: int | None = None
    custo: float | None = None
    iteracoes: int | None = None
    poder: float | None = None
    mde: float | None = None

    def como_registro(self):
        """Dicionário com as chaves dos arquivos de resultados do código antigo ("T" é o número de períodos).

        Mesmas chaves e mesma ordem de legado/parte3/parte3_dimensiona.py:161-167, para que os arquivos
        JSON novos sejam comparáveis campo a campo com os antigos.
        """
        if not self.viavel:
            return dict(T=self.n_periodos, n=None, viavel=False)
        return dict(T=self.n_periodos, n=self.n, viavel=True, total=self.total, custo=self.custo,
                    iteracoes=self.iteracoes, poder=self.poder, mde=self.mde)


def modelo_do_exemplo(parametros, efeito="constante", alvo="tau", regioes=None):
    """ModeloPlanejado com os valores de planejamento do exemplo do capítulo (configs/parte3.toml)."""
    modelo, variavel = parametros.modelo, parametros.efeito_variavel
    return ModeloPlanejado(
        desvio_erro=modelo.desvio_erro, desvios_base=modelo.desvios_base, periodo_sazonal=modelo.periodo_sazonal,
        variancia_inicial=modelo.variancia_inicial_difusa, fracao_tratada=modelo.fracao_tratada, efeito=efeito,
        phi=variavel.phi if efeito == "variavel" else 0.0,
        desvio_choque_efeito=variavel.desvio_choque if efeito == "variavel" else 0.0, alvo=alvo, regioes=regioes)


def cov_observacoes_planejada(n, desvio_erro, fracao_tratada, n_efetivo_vizinhos=None):
    """Variância planejada das observações de um período com n unidades.

    Sem grafo: H = sigma^2 diag(1/((1-pi) n), 1/(pi n)), com as contagens planejadas n_0 = (1-pi) n e
    n_1 = pi n (texto entre as equações (3.6) e (3.7)).
    Com grafo: H = sigma^2 inv(E[X'X]), em que E[X'X] é a esperança de X'X sob sorteio com probabilidade pi
    (Seção 3.4, base da equação (3.19)): Var(W) = pi (1-pi), Var(exposição) = pi (1-pi)/N_ef, covariância nula.
    Migrada de H_planejada (legado/parte3/parte3_dimensiona.py:99-106).
    """
    pi = fracao_tratada
    if n_efetivo_vizinhos is None:
        return desvio_erro ** 2 * np.diag([1.0 / ((1 - pi) * n), 1.0 / (pi * n)])
    esperanca_xx = n * np.array([[1.0, pi, pi],
                                 [pi, pi, pi ** 2],
                                 [pi, pi ** 2, pi ** 2 + pi * (1 - pi) / n_efetivo_vizinhos]])
    return desvio_erro ** 2 * np.linalg.inv(esperanca_xx)


def sistema_planejado(modelo, com_grafo):
    """Sistema em espaço de estados das hipóteses de planejamento."""
    return monta_sistema(modelo.efeito, com_grafo=com_grafo, phi=modelo.phi, desvios_base=modelo.desvios_base,
                         desvio_choque_efeito=modelo.desvio_choque_efeito, periodo_sazonal=modelo.periodo_sazonal)


def variancia_planejada(n, n_periodos, modelo):
    """Variância planejada do efeito-alvo ao fim de n_periodos. Implementa as equações (3.7) e (3.19).

    V(n, T) = l' P_{T|T} l, com P_{T|T} da recursão de covariância, que não usa as observações.
    Com modelo.regioes, o número efetivo de vizinhos é n / regioes - 1 (regiões iguais, pesos iguais).
    Migrada de variancia (legado/parte3/parte3_dimensiona.py:109-121).
    """
    n_efetivo_vizinhos = modelo.n_efetivo_vizinhos
    if modelo.regioes is not None:
        n_efetivo_vizinhos = n / modelo.regioes - 1.0
    sistema = sistema_planejado(modelo, com_grafo=n_efetivo_vizinhos is not None)
    cov_observacoes = cov_observacoes_planejada(n, modelo.desvio_erro, modelo.fracao_tratada, n_efetivo_vizinhos)
    cov_estado = covariancia_final(sistema, cov_observacoes, n_periodos, modelo.variancia_inicial)
    alvo = sistema.alvos[modelo.alvo]
    return float(alvo @ cov_estado @ alvo)


def atinge_o_poder(n, n_periodos, delta, alfa, poder, modelo, valor_critico=None):
    """True se Poder(n, T) >= poder para o efeito delta (restrição do problema (3.15))."""
    efeito_padronizado = delta / np.sqrt(variancia_planejada(n, n_periodos, modelo))
    return poder_teste_z(efeito_padronizado, alfa, valor_critico) >= poder


def n_minimo(n_periodos, delta, n_min, n_max, alfa, poder, passo, modelo, valor_critico=None):
    """Menor n (na grade de passo `passo` a partir de n_min) em [n_min, n_max] que atinge o poder.

    Bisseção sobre a condição Poder(n, T) >= poder, monótona em n (Proposição 3.3.1, item d).
    Devolve (n, iterações), ou (None, 0) se nem n_max atinge o poder. As iterações não contam as duas
    avaliações dos extremos.
    Migrada de n_minimo (legado/parte3/parte3_dimensiona.py:125-144).
    """
    if not atinge_o_poder(n_max, n_periodos, delta, alfa, poder, modelo, valor_critico):
        return None, 0
    if atinge_o_poder(n_min, n_periodos, delta, alfa, poder, modelo, valor_critico):
        return n_min, 0
    inferior, superior, iteracoes = n_min, n_max, 0
    while superior - inferior > passo:
        meio = inferior + max(passo, ((superior - inferior) // (2 * passo)) * passo)
        iteracoes += 1
        if atinge_o_poder(meio, n_periodos, delta, alfa, poder, modelo, valor_critico):
            superior = meio
        else:
            inferior = meio
    return superior, iteracoes


def custo_do_desenho(n, n_periodos, custo_unidade, custo_periodo):
    """Custo J(n, T) = c_u n T + c_d T. Implementa a equação (3.14)."""
    return custo_unidade * n * n_periodos + custo_periodo * n_periodos


def dimensiona(delta, duracoes, n_min, n_max, alfa, poder, passo, custo_unidade, custo_periodo, fator_pior_caso,
               modelo):
    """Resolve min c_u n T + c_d T sujeito ao poder, por enumeração das durações. Implementa o problema (3.15).

    fator_pior_caso: f_min = 1 - rho_max (1 - kappa_min), que reduz o efeito detectável quando o grafo é
    apenas candidato (Proposição 3.5.1); 1 quando não há grafo candidato.
    Devolve (linhas, ótimo): uma LinhaDoDimensionamento por duração e a de menor custo (em empate, a de
    menor duração), ou None se nenhuma duração é viável.
    Migrada de dimensiona (legado/parte3/parte3_dimensiona.py:147-170).
    """
    efeito_efetivo = delta * fator_pior_caso
    n_max = (n_max // passo) * passo
    linhas = []
    for n_periodos in duracoes:
        n, iteracoes = n_minimo(n_periodos, efeito_efetivo, n_min, n_max, alfa, poder, passo, modelo)
        if n is None:
            linhas.append(LinhaDoDimensionamento(n_periodos=n_periodos, n=None, viavel=False))
            continue
        variancia = variancia_planejada(n, n_periodos, modelo)
        linhas.append(LinhaDoDimensionamento(
            n_periodos=n_periodos, n=n, viavel=True, total=n * n_periodos,
            custo=custo_do_desenho(n, n_periodos, custo_unidade, custo_periodo), iteracoes=iteracoes,
            poder=float(poder_teste_z(efeito_efetivo / np.sqrt(variancia), alfa)),
            mde=float(soma_quantis(alfa, poder) * np.sqrt(variancia) / fator_pior_caso)))
    viaveis = [linha for linha in linhas if linha.viavel]
    otimo = min(viaveis, key=_custo_e_duracao) if viaveis else None
    return linhas, otimo


def _custo_e_duracao(linha):
    return (linha.custo, linha.n_periodos)


def fator_de_pior_caso(rho_max, kappa_min):
    """f_min = 1 - rho_max (1 - kappa_min). Implementa a Proposição 3.5.1 (fator da equação (3.23) no vértice)."""
    return 1.0 - rho_max * (1.0 - kappa_min)


def atenuacao_de_blocos_encaixados(tamanho_bloco_candidato, tamanho_regiao):
    """Fator de atenuação kappa de um candidato em partições encaixadas, com pesos iguais dentro do bloco.

    kappa = (m_cand - 1)/(m - 1) se o candidato divide as regiões; 1 se as reúne (Seção 3.5 e Apêndice B.7).
    Migrada de legado/parte3/parte3_restricoes.py:193 (e parte3_simulacao.py:201 para o candidato mais fino).
    """
    return min(1.0, (tamanho_bloco_candidato - 1) / (tamanho_regiao - 1))


def variancia_global_com_regioes(desvio_erro, fracao_tratada, regioes, n_periodos):
    """Variância aproximada do efeito global com r regiões iguais: sigma^2 / [pi (1-pi) r T].

    Expressão sem número da Seção 3.4 (a que o texto se refere como "equação (3.4)" ao fim da dedução;
    lacuna L3-M-003). Com pi = 1/2 é a conta 4 sigma^2/(r T) do código antigo
    (legado/parte3/parte3_restricoes.py:196; parte3_figuras.py:179, 212): a divisão por 0,25 é exata em
    ponto flutuante, de modo que o resultado é idêntico bit a bit.
    """
    return desvio_erro ** 2 / (fracao_tratada * (1 - fracao_tratada) * (regioes * n_periodos))


def variancia_efeito_constante(variancia_erro, fracao_tratada, total_unidades):
    """Variância do efeito constante: sigma^2 / [pi (1-pi) N]. Implementa a equação (3.8).

    variancia_erro: sigma_eps^2 (modelo em espaço de estados) ou a variância total sigma_tot^2 (diferença de
    médias, equação (3.5)). Com pi = 1/2 é a conta 4 sigma^2/N do código antigo
    (legado/parte3/parte3_figuras.py:73-74, 215-216), idêntica bit a bit.
    """
    return variancia_erro / (fracao_tratada * (1 - fracao_tratada) * total_unidades)


def com_alvo(modelo, **campos):
    """Cópia do modelo com campos trocados (por exemplo, alvo ou regioes)."""
    return replace(modelo, **campos)
