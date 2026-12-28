"""PRG1-04, mecanismo gerador dos dados da Seção 2.5.2 (seis cenários).

Migrado de legado/parte1/sim_cap1.py (efeito, simular), preservando a ordem dos sorteios: linha de base
estocástica (em cada dia, primeiro o choque da inclinação, depois o do nível), trajetória de novidade e, em
cada dia, número de unidades (Poisson), atribuição (binomial) e erros (normal) (sim_cap1.py:45-63).
"""
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Celulas:
    """Estatísticas por dia e grupo (colunas: controle, tratamento), suficientes para todos os estimadores.

    n: número de unidades; media: média da métrica; soma_quadrados: soma dos quadrados em torno da média da
    célula. Formas (n_dias, 2).
    """

    n: np.ndarray
    media: np.ndarray
    soma_quadrados: np.ndarray

    def ate(self, dia):
        """Células dos dias 1 a `dia` (os dados disponíveis ao fim daquele dia; ctx:2376)."""
        return Celulas(self.n[:dia], self.media[:dia], self.soma_quadrados[:dia])


@dataclass(frozen=True)
class Realizacao:
    """Uma realização do experimento: células, trajetória do efeito e, se pedido, as unidades de cada dia."""

    celulas: Celulas
    efeito: np.ndarray
    unidades: tuple | None = None       # por dia, (atribuicao, metrica); só com guarda_unidades=True


def trajetoria_do_efeito(forma, cfg, gerador):
    """Trajetória tau_t do cenário (ctx:2326-2331).

    "C": constante em tau_bar. "Q": queda linear, tau_bar + amplitude * max(0, 1 - (t - 1)/duração). "N":
    novidade, tau_bar + d_t, com d_1 dado e d_{t+1} = phi d_t + xi_t, que é a reversão à média da equação
    (2.35) escrita no desvio (equação (2.37)). Só a novidade consome o gerador (n_dias - 1 normais).
    Migrada de efeito (legado/parte1/sim_cap1.py:31-40).
    """
    dias = np.arange(cfg.n_dias)
    if forma == "C":
        return np.full(cfg.n_dias, cfg.efeito_longo_prazo)
    if forma == "Q":
        return cfg.efeito_longo_prazo + cfg.queda_amplitude * np.clip(1 - dias / cfg.queda_duracao, 0, None)
    desvio = np.empty(cfg.n_dias)
    desvio[0] = cfg.novidade_desvio_inicial
    for k in range(1, cfg.n_dias):
        desvio[k] = cfg.novidade_persistencia * desvio[k - 1] + gerador.normal(0, cfg.novidade_desvio_choque)
    return cfg.efeito_longo_prazo + desvio


def linha_de_base(base, cfg, gerador):
    """Nível mu_t da linha de base (ctx:2323-2325).

    "D": determinística, mu_t = nível inicial + inclinação (t - 1). "E": tendência linear local das equações
    (2.18) e (2.19), mu_{t+1} = mu_t + nu_t + eta_t e nu_{t+1} = nu_t + zeta_t; em cada dia sorteia-se
    primeiro zeta, depois eta (legado/parte1/sim_cap1.py:49-53).
    """
    if base == "D":
        return cfg.nivel_inicial + cfg.inclinacao_inicial * np.arange(cfg.n_dias)
    nivel, inclinacao = np.empty(cfg.n_dias), np.empty(cfg.n_dias)
    nivel[0], inclinacao[0] = cfg.nivel_inicial, cfg.inclinacao_inicial
    for k in range(1, cfg.n_dias):
        inclinacao[k] = inclinacao[k - 1] + gerador.normal(0, cfg.desvio_choque_inclinacao)
        nivel[k] = nivel[k - 1] + inclinacao[k - 1] + gerador.normal(0, cfg.desvio_choque_nivel)
    return nivel


def sazonalidade(cfg):
    """Perfil semanal gama_t repetido ao longo dos dias; o dia 1 é segunda-feira (ctx:2321-2322)."""
    perfil = np.array(cfg.perfil_semanal)
    return perfil[np.arange(cfg.n_dias) % len(perfil)]


def media_de_unidades_por_dia(cfg):
    """Média de Poisson de cada dia: a média base, multiplicada pelo fator de sexta a domingo (ctx:2317).

    O código antigo aplica o fator quando gama_t > 0 (legado/parte1/sim_cap1.py:58), o que, com o perfil do
    texto, são exatamente sexta, sábado e domingo; aqui os dias vêm da configuração, como o texto os enuncia.
    """
    dia_da_semana = np.arange(cfg.n_dias) % len(cfg.perfil_semanal) + 1          # 1 = segunda-feira
    com_fator = np.isin(dia_da_semana, cfg.dias_da_semana_com_fator)
    return [cfg.media_de_unidades * (cfg.fator_de_sexta_a_domingo if tem else 1.0) for tem in com_fator]


def simula_experimento(semente, base, forma, cfg, guarda_unidades=False):
    """Uma realização dos n_dias do experimento, pela equação (2.61): Y = mu_t + gama_t + tau_t W + erro.

    semente: semente da repetição (ctx:2384: 5000 + r). base: "D" ou "E"; forma: "C", "N" ou "Q".
    Devolve as estatísticas por dia e grupo e tau_t; com guarda_unidades=True, também as unidades (a ordem
    dos sorteios não muda). Migrada de simular (legado/parte1/sim_cap1.py:43-64).
    """
    gerador = np.random.default_rng(semente)
    nivel = linha_de_base(base, cfg, gerador)
    efeito = trajetoria_do_efeito(forma, cfg, gerador)
    sazonal = sazonalidade(cfg)
    medias_de_unidades = media_de_unidades_por_dia(cfg)
    n, media, soma_quadrados = (np.zeros((cfg.n_dias, 2)) for _ in range(3))
    unidades = []
    for k in range(cfg.n_dias):
        n_unidades = gerador.poisson(medias_de_unidades[k])
        atribuicao = gerador.binomial(1, cfg.probabilidade_de_tratamento, n_unidades)
        metrica = nivel[k] + sazonal[k] + efeito[k] * atribuicao + gerador.normal(0, cfg.desvio_erro, n_unidades)
        for grupo in (0, 1):
            valores = metrica[atribuicao == grupo]
            n[k, grupo] = len(valores)
            media[k, grupo] = valores.mean()
            soma_quadrados[k, grupo] = ((valores - valores.mean()) ** 2).sum()
        if guarda_unidades:
            unidades.append((atribuicao, metrica))
    return Realizacao(Celulas(n, media, soma_quadrados), efeito, tuple(unidades) if guarda_unidades else None)
