"""Geração dos dados simulados da Seção 3.6: linha de base, trajetória do efeito, médias e unidades.

Migrado de legado/parte3/parte3_simulacao.py (linha_de_base, trajetoria_efeito, exposicao e a parte de
geração de replica_sem_grafo e replica_grafo) e de parte3_restricoes.py (gera_sem_grafo, com_efeito e a
parte de geração de z_grafo). A ordem das chamadas ao gerador é a do código antigo.
"""
import numpy as np


def linha_de_base(n_periodos, gerador, modelo):
    """Tendência linear local mais sazonalidade semanal estocástica (mu_t + gama_t), uma trajetória.

    A cada período sorteia, nesta ordem, o choque de nível, o de inclinação e o de sazonalidade.
    modelo: abssm.parte3.parametros.Modelo (nível e inclinação iniciais, padrão semanal, desvios dos choques).
    Migrada de linha_de_base (legado/parte3/parte3_simulacao.py:31-40).
    """
    nivel, inclinacao = modelo.nivel_inicial, modelo.inclinacao_inicial
    padrao = np.array(modelo.padrao_semanal)
    sazonal = list(padrao[:modelo.periodo_sazonal - 1][::-1])      # gama_t, gama_{t-1}, ...
    desvio_nivel, desvio_inclinacao, desvio_sazonal = modelo.desvios_base
    base = np.empty(n_periodos)
    for t in range(n_periodos):
        base[t] = nivel + sazonal[0]
        choque_nivel = gerador.normal(0, desvio_nivel)
        choque_inclinacao = gerador.normal(0, desvio_inclinacao)
        nivel, inclinacao = nivel + inclinacao + choque_nivel, inclinacao + choque_inclinacao
        sazonal = [-sum(sazonal) + gerador.normal(0, desvio_sazonal)] + sazonal[:modelo.periodo_sazonal - 2]
    return base


def trajetoria_efeito(n_periodos, efeito_longo_prazo, desvio_inicial, phi, desvio_choque, gerador):
    """Trajetória do efeito pela equação (3.10), a partir de tau_1 = tau_bar + desvio_inicial.

    Migrada de trajetoria_efeito (legado/parte3/parte3_simulacao.py:43-48).
    """
    efeito = np.empty(n_periodos)
    efeito[0] = efeito_longo_prazo + desvio_inicial
    for t in range(1, n_periodos):
        efeito[t] = (efeito_longo_prazo + phi * (efeito[t - 1] - efeito_longo_prazo)
                     + gerador.normal(0, desvio_choque))
    return efeito


def exposicao(tratamento, tamanho_bloco):
    """Fração tratada entre as demais unidades do bloco de cada unidade (Seção 3.6).

    tratamento: (n_periodos, n), com as unidades de um mesmo bloco em posições consecutivas.
    Migrada de exposicao (legado/parte3/parte3_simulacao.py:134-138).
    """
    n_periodos, n = tratamento.shape
    blocos = tratamento.reshape(n_periodos, n // tamanho_bloco, tamanho_bloco)
    return ((blocos.sum(2, keepdims=True) - blocos) / (tamanho_bloco - 1)).reshape(n_periodos, n)


def gera_medias_sem_grafo(gerador, n, n_periodos, efeito_longo_prazo, desvio_inicial, variavel, parametros):
    """Uma réplica sem grafo: contagens, médias e variâncias amostrais dos dois grupos em cada período.

    Ordem dos sorteios (preservada do código antigo): linha de base; trajetória do efeito (se variável);
    número de tratados n_1t ~ Binomial(n, pi); média do controle; média do tratamento; variância amostral do
    controle e do tratamento (qui-quadrado com n_g - 1 graus de liberdade). As médias e as variâncias são
    sorteadas diretamente, sem gerar cada unidade (equivalente em distribuição sob erros normais).
    Devolve (n_controle, n_tratamento, media_controle, media_tratamento, var_controle, var_tratamento).
    Migrada de replica_sem_grafo (legado/parte3/parte3_simulacao.py:106-113).
    """
    modelo, variavel_cfg = parametros.modelo, parametros.efeito_variavel
    desvio_erro = modelo.desvio_erro
    base = linha_de_base(n_periodos, gerador, modelo)
    if variavel:
        efeito = trajetoria_efeito(n_periodos, efeito_longo_prazo, desvio_inicial, variavel_cfg.phi,
                                   variavel_cfg.desvio_choque, gerador)
    else:
        efeito = np.full(n_periodos, efeito_longo_prazo)
    n_tratamento = gerador.binomial(n, modelo.fracao_tratada, size=n_periodos)
    n_controle = n - n_tratamento
    media_controle = base + gerador.normal(0, desvio_erro / np.sqrt(n_controle))
    media_tratamento = base + efeito + gerador.normal(0, desvio_erro / np.sqrt(n_tratamento))
    var_controle = desvio_erro ** 2 * gerador.chisquare(n_controle - 1) / (n_controle - 1)
    var_tratamento = desvio_erro ** 2 * gerador.chisquare(n_tratamento - 1) / (n_tratamento - 1)
    return n_controle, n_tratamento, media_controle, media_tratamento, var_controle, var_tratamento


def gera_lote_sem_grafo(gerador, n_replicas, n, n_periodos, variavel, desvio_inicial, parametros):
    """Lote de réplicas sem grafo e sem efeito médio (tau_bar = 0): médias dos dois grupos e suas variâncias.

    Mesma ordem de sorteios por período de gera_medias_sem_grafo, vetorizada nas réplicas.
    Devolve observacoes (n_replicas, n_periodos, 2) e covs_observacoes (n_replicas, n_periodos, 2, 2), com
    H_t = diag(s0/n0, s1/n1) (Seção 3.6: variâncias amostrais de cada grupo).
    Migrada de gera_sem_grafo (legado/parte3/parte3_restricoes.py:76-99).
    """
    modelo, variavel_cfg = parametros.modelo, parametros.efeito_variavel
    desvio_erro = modelo.desvio_erro
    desvio_nivel, desvio_inclinacao, desvio_sazonal = modelo.desvios_base
    n_sazonais = modelo.periodo_sazonal - 1
    nivel = np.full(n_replicas, modelo.nivel_inicial)
    inclinacao = np.full(n_replicas, modelo.inclinacao_inicial)
    sazonal = np.tile(np.array(modelo.padrao_semanal)[:n_sazonais][::-1], (n_replicas, 1))
    base = np.empty((n_replicas, n_periodos))
    for t in range(n_periodos):
        base[:, t] = nivel + sazonal[:, 0]
        choque_nivel = gerador.normal(0, desvio_nivel, n_replicas)
        choque_inclinacao = gerador.normal(0, desvio_inclinacao, n_replicas)
        nivel, inclinacao = nivel + inclinacao + choque_nivel, inclinacao + choque_inclinacao
        sazonal = np.column_stack([-sazonal.sum(1) + gerador.normal(0, desvio_sazonal, n_replicas),
                                   sazonal[:, :n_sazonais - 1]])
    desvio_do_efeito = np.zeros((n_replicas, n_periodos))
    if variavel:
        desvio_do_efeito[:, 0] = desvio_inicial
        for t in range(1, n_periodos):
            desvio_do_efeito[:, t] = (variavel_cfg.phi * desvio_do_efeito[:, t - 1]
                                      + gerador.normal(0, variavel_cfg.desvio_choque, n_replicas))
    n_tratamento = gerador.binomial(n, modelo.fracao_tratada, size=(n_replicas, n_periodos))
    n_controle = n - n_tratamento
    media_controle = base + gerador.normal(0, desvio_erro / np.sqrt(n_controle))
    media_tratamento = base + desvio_do_efeito + gerador.normal(0, desvio_erro / np.sqrt(n_tratamento))
    var_controle = desvio_erro ** 2 * gerador.chisquare(n_controle - 1) / (n_controle - 1)
    var_tratamento = desvio_erro ** 2 * gerador.chisquare(n_tratamento - 1) / (n_tratamento - 1)
    observacoes = np.stack([media_controle, media_tratamento], axis=2)
    covs_observacoes = np.zeros((n_replicas, n_periodos, 2, 2))
    covs_observacoes[:, :, 0, 0] = var_controle / n_controle
    covs_observacoes[:, :, 1, 1] = var_tratamento / n_tratamento
    return observacoes, covs_observacoes


def soma_efeito(observacoes, delta):
    """Réplicas com efeito: soma delta à média do tratamento das mesmas réplicas (Subseção 3.3.1).

    Migrada de com_efeito (legado/parte3/parte3_restricoes.py:102-105).
    """
    com_efeito = observacoes.copy()
    com_efeito[:, :, 1] += delta
    return com_efeito


def sorteia_tratamento_por_unidade(gerador, n_periodos, n):
    """Tratamento de cada unidade, por inteiros 0/1 com probabilidade 1/2 (sorteio por unidade, Seção 3.6).

    Migrada de legado/parte3/parte3_simulacao.py:146 e parte3_restricoes.py:143. O sorteio por inteiros só
    representa a fração tratada 1/2 do exemplo.
    """
    return gerador.integers(0, 2, size=(n_periodos, n)).astype(float)


def gera_unidades_com_grafo(gerador, n_periodos, efeito_direto, efeito_vizinhanca, parametros):
    """Uma réplica com grafo: tratamento e métrica de cada unidade, com exposição nas regiões verdadeiras.

    Ordem dos sorteios: linha de base, tratamento, erro de cada unidade. Devolve (tratamento, metrica).
    Migrada de replica_grafo (legado/parte3/parte3_simulacao.py:143-147).
    """
    modelo, grafo = parametros.modelo, parametros.grafo
    n = grafo.unidades_por_periodo
    base = linha_de_base(n_periodos, gerador, modelo)
    tratamento = sorteia_tratamento_por_unidade(gerador, n_periodos, n)
    metrica = (base[:, None] + efeito_direto * tratamento
               + efeito_vizinhanca * exposicao(tratamento, grafo.tamanho_regiao)
               + gerador.normal(0, modelo.desvio_erro, size=(n_periodos, n)))
    return tratamento, metrica


def gera_unidades_sem_efeito_com_grafo(gerador, n_periodos, parametros):
    """Uma réplica com grafo e sem efeito: tratamento, exposição verdadeira e métrica sem efeito.

    Os efeitos são somados depois às mesmas observações (Subseção 3.3.1).
    Devolve (tratamento, exposicao_verdadeira, metrica_sem_efeito).
    Migrada de z_grafo (legado/parte3/parte3_restricoes.py:140-145).
    """
    modelo, grafo = parametros.modelo, parametros.grafo
    n = grafo.unidades_por_periodo
    base = linha_de_base(n_periodos, gerador, modelo)
    tratamento = sorteia_tratamento_por_unidade(gerador, n_periodos, n)
    exposicao_verdadeira = exposicao(tratamento, grafo.tamanho_regiao)
    metrica_sem_efeito = base[:, None] + gerador.normal(0, modelo.desvio_erro, size=(n_periodos, n))
    return tratamento, exposicao_verdadeira, metrica_sem_efeito
