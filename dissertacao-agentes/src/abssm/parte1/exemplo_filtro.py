"""PRG1-02: exemplo numérico do filtro de Kalman (Seção 2.3.5 e Apêndices A.5 e A.6).

Migrado de legado/parte1/exemplo_kalman.py (gerar_dados, filtro, conferir_periodo_2 e as contas de main).
Modelo reduzido da equação (2.30): estado (mu_t, tau), nível como passeio aleatório, sem inclinação e sem
sazonalidade, tau constante, forma agregada por grupo (2.24)-(2.25). `ctx:N` é
contexto/dissertacao_AnaOvidio.txt:N. A função regime_estacionario é de PRG1-08 (inferida do texto).
"""
from dataclasses import dataclass
from fractions import Fraction

import numpy as np

# Matrizes do modelo reduzido, equação (2.30) (legado/parte1/exemplo_kalman.py:37-40).
OBSERVACAO = np.array([[1.0, 0.0], [1.0, 1.0]])
TRANSICAO = np.eye(2)
DIRECAO_DO_CHOQUE = np.array([[1.0], [0.0]])
# Variância inicial usada pelo programa antigo quando há períodos anteriores ao teste e nenhuma é informada
# (legado/parte1/exemplo_kalman.py:92); o exemplo sempre a informa pela configuração.
VARIANCIA_INICIAL_SEM_LIMITE_EXATO = 1e8


@dataclass(frozen=True)
class TrajetoriaDoFiltro:
    """Grandezas do filtro em cada período (primeira dimensão: período)."""

    estado_predito: np.ndarray
    cov_predita: np.ndarray
    inovacao: np.ndarray
    cov_inovacao: np.ndarray
    ganho: np.ndarray
    estado_filtrado: np.ndarray
    cov_filtrada: np.ndarray
    observacao: np.ndarray


def cov_do_choque(variancia_choque_nivel):
    """R Q R' do modelo reduzido: o único choque vai para o nível (equação (2.29))."""
    return variancia_choque_nivel * (DIRECAO_DO_CHOQUE @ DIRECAO_DO_CHOQUE.T)


def gera_dados(cfg, semente=None):
    """Dados do exemplo (Tabela 2.2): devolve (nível arredondado, médias do controle e do tratamento).

    Ordem dos sorteios: n_periodos - 1 choques do nível (o primeiro período não tem choque), depois a matriz
    n_periodos x 2 de erros das médias. Médias e nível arredondados a duas casas; o filtro recebe as médias
    arredondadas. Migrada de gerar_dados (legado/parte1/exemplo_kalman.py:58-64).
    cfg: abssm.parte1.parametros.ExemploFiltro; semente: se omitida, a da configuração.
    """
    gerador = np.random.default_rng(cfg.semente if semente is None else semente)
    choques = gerador.normal(0, np.sqrt(cfg.variancia_choque_nivel), cfg.n_periodos - 1)
    nivel = cfg.nivel_inicial + np.concatenate([[0.0], np.cumsum(choques)])
    erros = gerador.normal(0, np.sqrt(cfg.variancia_da_media), (cfg.n_periodos, 2))
    media_controle = np.round(nivel + erros[:, 0], cfg.casas_do_arredondamento)
    media_tratamento = np.round(nivel + cfg.efeito + erros[:, 1], cfg.casas_do_arredondamento)
    return np.round(nivel, cfg.casas_do_arredondamento), np.c_[media_controle, media_tratamento]


def filtra_modelo_reduzido(medias, variancias_das_medias, variancia_choque_nivel, variancia_inicial=None,
                           periodos_anteriores=0):
    """Filtro de Kalman do modelo reduzido (2.30), guardando todas as grandezas de cada período.

    Predição pela equação (2.26) e correção pela equação (2.27), com P = (I - KC) P. No período 1, com
    variancia_inicial=None e sem períodos anteriores, usa o limite difuso exato das equações (2.31) e (2.32):
    K_1 = C^{-1}, a_{1|1} = C^{-1} Y_1 e P_{1|1} = C^{-1} H C^{-T}; a covariância predita e F_1 ficam
    infinitas. Com variancia_inicial dada, P_{1|0} = variancia_inicial * I.
    periodos_anteriores: períodos iniciais sem tratamento (I{t >= t0} = 0 na matriz de observação).
    variancias_das_medias: (n_periodos, 2), diagonal de H_t.
    Migrada de filtro (legado/parte1/exemplo_kalman.py:70-102), inclusive a variância inicial usada
    quando há períodos anteriores e nenhuma é informada (VARIANCIA_INICIAL_SEM_LIMITE_EXATO).
    """
    cov_choques = cov_do_choque(variancia_choque_nivel)
    guardados = {nome: [] for nome in TrajetoriaDoFiltro.__dataclass_fields__}
    estado, cov_estado = np.zeros(2), None
    for t in range(len(medias)):
        observacao = OBSERVACAO.copy()
        if t < periodos_anteriores:
            observacao[1, 1] = 0.0
        cov_observacao = np.diag(variancias_das_medias[t])
        if t == 0 and variancia_inicial is None and periodos_anteriores == 0:
            inversa_da_observacao = np.linalg.inv(observacao)
            estado_predito, cov_predita = np.zeros(2), np.full((2, 2), np.inf)
            inovacao = medias[0] - observacao @ estado_predito
            cov_inovacao, ganho = np.full((2, 2), np.inf), inversa_da_observacao
            estado = inversa_da_observacao @ medias[0]
            cov_estado = inversa_da_observacao @ cov_observacao @ inversa_da_observacao.T
        else:
            if t == 0:
                estado_predito, cov_predita = np.zeros(2), (variancia_inicial or VARIANCIA_INICIAL_SEM_LIMITE_EXATO) * np.eye(2)
            else:
                estado_predito = TRANSICAO @ estado                                   # equação (2.26)
                cov_predita = TRANSICAO @ cov_estado @ TRANSICAO.T + cov_choques
            inovacao = medias[t] - observacao @ estado_predito                        # equação (2.27)
            cov_inovacao = observacao @ cov_predita @ observacao.T + cov_observacao
            ganho = cov_predita @ observacao.T @ np.linalg.inv(cov_inovacao)
            estado = estado_predito + ganho @ inovacao
            cov_estado = (np.eye(2) - ganho @ observacao) @ cov_predita
        valores = (estado_predito, cov_predita, inovacao, cov_inovacao, ganho, estado.copy(), cov_estado.copy(),
                   observacao)
        for nome, valor in zip(guardados, valores):
            guardados[nome].append(valor)
    return TrajetoriaDoFiltro(**{nome: np.array(valores) for nome, valores in guardados.items()})


def _fracoes(linhas):
    return [[Fraction(valor) for valor in linha] for linha in linhas]


def _produto(esquerda, direita):
    return [[sum(esquerda[i][k] * direita[k][j] for k in range(len(direita))) for j in range(len(direita[0]))]
            for i in range(len(esquerda))]


def _soma(esquerda, direita):
    return [[esquerda[i][j] + direita[i][j] for j in range(len(esquerda[0]))] for i in range(len(esquerda))]


def _transposta(matriz):
    return [list(linha) for linha in zip(*matriz)]


def _inversa_2x2(matriz):
    determinante = matriz[0][0] * matriz[1][1] - matriz[0][1] * matriz[1][0]
    inversa = [[matriz[1][1] / determinante, -matriz[0][1] / determinante],
               [-matriz[1][0] / determinante, matriz[0][0] / determinante]]
    return inversa, determinante


def confere_periodo_2(medias, variancia_da_media, variancia_choque_nivel):
    """Contas do período 2 em frações exatas (Apêndice A.5).

    Reproduz as equações (A.10) (P_{2|1}), (A.11) (F_2^{-1} e K_2) e (A.12) (P_{2|2}), a partir do limite
    difuso (2.32) do período 1. As médias entram como frações decimais exatas (Fraction(str(valor))).
    variancia_da_media e variancia_choque_nivel: frações (no exemplo, 1/20 e 1/10).
    Migrada de conferir_periodo_2 (legado/parte1/exemplo_kalman.py:130-148).
    """
    observacao = _fracoes([[1, 0], [1, 1]])
    cov_observacao = [[variancia_da_media, 0], [0, variancia_da_media]]
    inversa_da_observacao = _fracoes([[1, 0], [-1, 1]])
    cov_filtrada_1 = _produto(_produto(inversa_da_observacao, cov_observacao), _transposta(inversa_da_observacao))
    cov_predita_2 = _soma(cov_filtrada_1, [[variancia_choque_nivel, 0], [0, 0]])
    cov_estado_observacao = _produto(cov_predita_2, _transposta(observacao))
    cov_inovacao_2 = _soma(_produto(_produto(observacao, cov_predita_2), _transposta(observacao)), cov_observacao)
    inversa_da_inovacao, determinante = _inversa_2x2(cov_inovacao_2)
    ganho_2 = _produto(cov_estado_observacao, inversa_da_inovacao)
    identidade = _fracoes([[1, 0], [0, 1]])
    ganho_observacao = _produto(ganho_2, observacao)
    cov_filtrada_2 = _produto(_soma(identidade, [[-valor for valor in linha] for linha in ganho_observacao]),
                              cov_predita_2)
    exatas = [[Fraction(str(valor)) for valor in linha] for linha in medias]
    estado_1 = [exatas[0][0], exatas[0][1] - exatas[0][0]]
    inovacao_2 = [exatas[1][0] - estado_1[0], exatas[1][1] - (estado_1[0] + estado_1[1])]
    estado_2 = [estado_1[i] + ganho_2[i][0] * inovacao_2[0] + ganho_2[i][1] * inovacao_2[1] for i in range(2)]
    return dict(P11=cov_filtrada_1, P21=cov_predita_2, PCt=cov_estado_observacao, F2=cov_inovacao_2,
                detF=determinante, Finv=inversa_da_inovacao, K2=ganho_2, P22=cov_filtrada_2, a11=estado_1,
                v2=inovacao_2, a22=estado_2)


def variancias_constantes(cfg):
    """Diagonal de H em todos os períodos: sigma2_eps / n nos dois grupos (ctx:1810)."""
    return np.full((cfg.n_periodos, 2), cfg.variancia_da_media)


def intervalo_do_ultimo_periodo(trajetoria, quantil):
    """Estimativa filtrada do efeito no último período e meia-largura do intervalo (ctx:1887).

    Migrada de legado/parte1/exemplo_kalman.py:318-319.
    """
    return trajetoria.estado_filtrado[-1, 1], quantil * np.sqrt(trajetoria.cov_filtrada[-1, 1, 1])


def demonstracao_dos_tamanhos_variando(medias, cfg):
    """Filtro quando o número de unidades varia entre os períodos (ctx:1900-1902).

    Tamanhos Poisson, com mínimo, sorteados com semente própria; compara o efeito filtrado do último período
    com a média simples dos contrastes e com a média ponderada pelo inverso da variância de cada contraste.
    Migrada de legado/parte1/exemplo_kalman.py:322-330.
    """
    gerador = np.random.default_rng(cfg.semente_dos_tamanhos)
    tamanhos = gerador.poisson(cfg.media_dos_tamanhos, (cfg.n_periodos, 2)).clip(cfg.tamanho_minimo)
    variancias = cfg.variancia_erro / tamanhos
    trajetoria = filtra_modelo_reduzido(medias, variancias, cfg.variancia_choque_nivel)
    contrastes = medias[:, 1] - medias[:, 0]
    pesos = 1 / variancias.sum(axis=1)
    return dict(tamanhos=tamanhos.tolist(), efeito_filtrado=float(trajetoria.estado_filtrado[-1, 1]),
                media_simples_dos_contrastes=float(contrastes.mean()),
                media_ponderada_dos_contrastes=float((pesos * contrastes).sum() / pesos.sum()))


def demonstracao_dos_periodos_anteriores(medias, cfg):
    """Filtro com períodos anteriores ao teste, nos quais os dois grupos não recebem tratamento (ctx:1902-1904).

    Os períodos anteriores usam as médias do controle de outra realização (semente + incremento) nos dois
    grupos, com um pequeno deslocamento no segundo; o tratamento começa depois deles.
    Migrada de legado/parte1/exemplo_kalman.py:331-338.
    """
    antes = cfg.periodos_anteriores
    _, medias_de_outra_realizacao = gera_dados(cfg, cfg.semente + cfg.incremento_da_semente_dos_periodos_anteriores)
    deslocamentos = np.array([[0, deslocamento] for deslocamento in cfg.deslocamentos_do_tratamento_antes])
    medias_com_antes = np.vstack([medias_de_outra_realizacao[:antes, [0, 0]] + deslocamentos, medias])
    variancias = np.full((cfg.n_periodos + antes, 2), cfg.variancia_da_media)
    trajetoria = filtra_modelo_reduzido(medias_com_antes, variancias, cfg.variancia_choque_nivel,
                                        variancia_inicial=cfg.variancia_inicial_com_periodos_anteriores,
                                        periodos_anteriores=antes)
    contrastes = medias[:, 1] - medias[:, 0]
    return dict(efeito_filtrado=float(trajetoria.estado_filtrado[-1, 1]),
                media_dos_contrastes_no_experimento=float(contrastes.mean()),
                variancia_do_filtro=float(trajetoria.cov_filtrada[-1, 1, 1]),
                variancia_sem_periodos_anteriores=float(2 * cfg.variancia_da_media / cfg.n_periodos),
                linhas_do_ganho_do_efeito_antes=trajetoria.ganho[:antes, 1].tolist())


def regime_estacionario(variancia_da_media, variancia_choque_nivel, tolerancia, maximo_de_periodos):
    """Limite da covariância filtrada do nível e da soma da linha do nível no ganho (ctx:1892-1896).

    PRG1-08, inferido do texto: o texto dá os limites (0,021 e 0,83) e não como foram obtidos. Escolha
    registrada (inventário, PRG1-08; docs/escolhas_de_implementacao.md, E1-08-08): iterar a predição (2.26) e a
    correção (2.27) do modelo (2.30), a partir do limite difuso (2.32), até a variação de P_mumu e da soma da
    linha do nível ficar abaixo da tolerância. A covariância não depende dos dados. Devolve
    (P_mumu filtrada, soma da linha do nível no ganho, número de períodos usados).
    """
    cov_observacao = np.diag([variancia_da_media, variancia_da_media])
    cov_choques = cov_do_choque(variancia_choque_nivel)
    inversa_da_observacao = np.linalg.inv(OBSERVACAO)
    cov_estado = inversa_da_observacao @ cov_observacao @ inversa_da_observacao.T
    anterior = (np.inf, np.inf)
    for periodo in range(2, maximo_de_periodos + 1):
        cov_predita = TRANSICAO @ cov_estado @ TRANSICAO.T + cov_choques
        cov_inovacao = OBSERVACAO @ cov_predita @ OBSERVACAO.T + cov_observacao
        ganho = cov_predita @ OBSERVACAO.T @ np.linalg.inv(cov_inovacao)
        cov_estado = (np.eye(2) - ganho @ OBSERVACAO) @ cov_predita
        atual = (cov_estado[0, 0], ganho[0].sum())
        if abs(atual[0] - anterior[0]) < tolerancia and abs(atual[1] - anterior[1]) < tolerancia:
            return float(atual[0]), float(atual[1]), periodo
        anterior = atual
    raise RuntimeError(f"regime estacionário não atingido em {maximo_de_periodos} períodos com tolerância "
                       f"{tolerancia}; aumente [exemplo_filtro] maximo_de_periodos_do_regime")


def resultados_do_exemplo(cfg):
    """Todas as grandezas do exemplo, para gravar e para as Tabelas 2.2 e 2.3 e as Figuras 2.2 e 2.3.

    Confere as identidades que o programa antigo afirma (legado/parte1/exemplo_kalman.py:299-301, 312-315):
    o período 2 em frações exatas coincide com o filtro, e valem a média dos contrastes da equação (2.33),
    P_tautau = 2 h / t e a linha do ganho do efeito (-1/t; 1/t).
    """
    nivel, medias = gera_dados(cfg)
    variancias = variancias_constantes(cfg)
    trajetoria = filtra_modelo_reduzido(medias, variancias, cfg.variancia_choque_nivel)
    com_variancia_finita = filtra_modelo_reduzido(medias, variancias, cfg.variancia_choque_nivel,
                                                  variancia_inicial=cfg.variancia_inicial_da_conferencia)
    exato = confere_periodo_2(medias, Fraction(cfg.variancia_da_media).limit_denominator(10 ** 6),
                              Fraction(cfg.variancia_choque_nivel).limit_denominator(10 ** 6))
    contrastes = medias[:, 1] - medias[:, 0]
    periodos = np.arange(1, cfg.n_periodos + 1)
    efeito_filtrado = trajetoria.estado_filtrado[:, 1]
    identidades = dict(
        periodo_2_ganho=np.allclose(np.array(exato["K2"], float), trajetoria.ganho[1]),
        periodo_2_covariancia=np.allclose(np.array(exato["P22"], float), trajetoria.cov_filtrada[1]),
        periodo_2_estado=np.allclose(np.array(exato["a22"], float), trajetoria.estado_filtrado[1]),
        media_dos_contrastes=np.allclose(efeito_filtrado, np.cumsum(contrastes) / periodos),
        variancia_do_efeito=np.allclose(trajetoria.cov_filtrada[:, 1, 1], 2 * cfg.variancia_da_media / periodos),
        ganho_do_tratamento=np.allclose(trajetoria.ganho[1:, 1, 1], 1 / periodos[1:]),
        ganho_do_controle=np.allclose(trajetoria.ganho[1:, 1, 0], -1 / periodos[1:]))
    falhas = [nome for nome, vale in identidades.items() if not vale]
    if falhas:
        raise AssertionError(f"identidades do exemplo do filtro que não valem: {falhas}")
    efeito_final, meia_largura = intervalo_do_ultimo_periodo(trajetoria, cfg.quantil_do_intervalo)
    return dict(nivel=nivel, medias=medias, contrastes=contrastes, trajetoria=trajetoria,
                ganho_do_periodo_1_com_variancia_finita=com_variancia_finita.ganho[0],
                estado_do_periodo_1_com_variancia_finita=com_variancia_finita.estado_filtrado[0],
                periodo_2_exato=exato, efeito_final=efeito_final, meia_largura_do_intervalo=meia_largura,
                tamanhos_variando=demonstracao_dos_tamanhos_variando(medias, cfg),
                periodos_anteriores=demonstracao_dos_periodos_anteriores(medias, cfg))
