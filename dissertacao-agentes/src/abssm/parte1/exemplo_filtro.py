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

# Tolerâncias das sete conferências de identidade de resultados_do_exemplo. O programa antigo chama
# np.allclose sem argumentos (legado/parte1/exemplo_kalman.py:299-301 e 312-315), isto é, com os valores
# padrão da biblioteca: relativa 1e-5 e absoluta 1e-8. Aqui os mesmos dois valores ficam escritos, para que a
# conferência não dependa do padrão da biblioteca. Só decidem se a etapa é interrompida; não entram em
# nenhuma conta nem em número gravado (escolha: docs/escolhas_de_implementacao.md, E1-02-04).
TOLERANCIA_RELATIVA_DAS_IDENTIDADES = 1e-5
TOLERANCIA_ABSOLUTA_DAS_IDENTIDADES = 1e-8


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


@dataclass(frozen=True)
class Periodo2Exato:
    """Contas do período 2 em frações exatas (Apêndice A.5). Matrizes como listas de listas de Fraction."""

    cov_filtrada_1: list             # P_{1|1}, limite difuso (2.32)
    cov_predita_2: list              # P_{2|1}, equação (A.10)
    cov_estado_observacao_2: list    # P_{2|1} C'
    cov_inovacao_2: list             # F_2
    determinante_da_inovacao_2: Fraction
    inversa_da_inovacao_2: list      # F_2^{-1}, equação (A.11)
    ganho_2: list                    # K_2, equação (A.11)
    cov_filtrada_2: list             # P_{2|2}, equação (A.12)
    estado_filtrado_1: list          # a_{1|1}
    inovacao_2: list                 # v_2
    estado_filtrado_2: list          # a_{2|2}

    def com_as_chaves_do_programa_antigo(self):
        """Dicionário com as chaves de conferir_periodo_2 (legado/parte1/exemplo_kalman.py:147-148).

        Usado na gravação de exemplo_filtro.json e na regressão contra o programa antigo.
        """
        return dict(P11=self.cov_filtrada_1, P21=self.cov_predita_2, PCt=self.cov_estado_observacao_2,
                    F2=self.cov_inovacao_2, detF=self.determinante_da_inovacao_2, Finv=self.inversa_da_inovacao_2,
                    K2=self.ganho_2, P22=self.cov_filtrada_2, a11=self.estado_filtrado_1, v2=self.inovacao_2,
                    a22=self.estado_filtrado_2)


@dataclass(frozen=True)
class TamanhosVariando:
    """Demonstração com o número de unidades variando entre os períodos (ctx:1900-1902)."""

    tamanhos: list
    efeito_filtrado: float
    media_simples_dos_contrastes: float
    media_ponderada_dos_contrastes: float


@dataclass(frozen=True)
class PeriodosAnteriores:
    """Demonstração com períodos anteriores ao teste (ctx:1902-1904)."""

    efeito_filtrado: float
    media_dos_contrastes_no_experimento: float
    variancia_do_filtro: float
    variancia_sem_periodos_anteriores: float
    linhas_do_ganho_do_efeito_antes: list


@dataclass(frozen=True)
class ResultadosDoExemplo:
    """Tudo o que a etapa exemplo-filtro grava (Tabelas 2.2 e 2.3, Figuras 2.2 e 2.3, Apêndice A.5)."""

    nivel: np.ndarray
    medias: np.ndarray
    contrastes: np.ndarray
    trajetoria: TrajetoriaDoFiltro
    ganho_do_periodo_1_com_variancia_finita: np.ndarray
    estado_do_periodo_1_com_variancia_finita: np.ndarray
    periodo_2_exato: Periodo2Exato
    efeito_final: float
    meia_largura_do_intervalo: float
    tamanhos_variando: TamanhosVariando
    periodos_anteriores: PeriodosAnteriores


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
    Migrada de filtro (legado/parte1/exemplo_kalman.py:70-102). Uma diferença de interface, sem efeito nos
    números: com períodos anteriores o limite difuso exato não se aplica (exemplo_kalman.py:85) e o programa
    antigo usa 1e8 quando nenhuma variância inicial é informada (exemplo_kalman.py:92); aqui ela é
    obrigatória nesse caso, e o valor vem de configs/parte1.toml
    ([exemplo_filtro] variancia_inicial_com_periodos_anteriores).
    """
    if periodos_anteriores > 0 and variancia_inicial is None:
        raise ValueError("com períodos anteriores ao teste o limite difuso exato não se aplica: informe "
                         "variancia_inicial ([exemplo_filtro] variancia_inicial_com_periodos_anteriores)")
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
                estado_predito, cov_predita = np.zeros(2), variancia_inicial * np.eye(2)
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
    variancia_da_media e variancia_choque_nivel: frações (no exemplo, 1/20 e 1/10; ver variancias_em_fracoes).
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
    return Periodo2Exato(
        cov_filtrada_1=cov_filtrada_1, cov_predita_2=cov_predita_2, cov_estado_observacao_2=cov_estado_observacao,
        cov_inovacao_2=cov_inovacao_2, determinante_da_inovacao_2=determinante,
        inversa_da_inovacao_2=inversa_da_inovacao, ganho_2=ganho_2, cov_filtrada_2=cov_filtrada_2,
        estado_filtrado_1=estado_1, inovacao_2=inovacao_2, estado_filtrado_2=estado_2)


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
    return TamanhosVariando(tamanhos=tamanhos.tolist(), efeito_filtrado=float(trajetoria.estado_filtrado[-1, 1]),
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
    return PeriodosAnteriores(
        efeito_filtrado=float(trajetoria.estado_filtrado[-1, 1]),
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


def variancias_em_fracoes(cfg):
    """As duas variâncias do exemplo como frações exatas: (variância da média, variância do choque do nível).

    O programa antigo escreve as frações direto, Fr(1, 20) e Fr(1, 10) (legado/parte1/exemplo_kalman.py:131 e
    135). Aqui os valores vêm da configuração em ponto flutuante (2,25/45 e 0,10; ctx:1810) e são convertidos
    para a fração mais próxima com denominador até cfg.denominador_maximo_das_fracoes, o que dá 1/20 e 1/10
    (escolha: docs/escolhas_de_implementacao.md, E1-02-02).
    """
    limite = cfg.denominador_maximo_das_fracoes
    return (Fraction(cfg.variancia_da_media).limit_denominator(limite),
            Fraction(cfg.variancia_choque_nivel).limit_denominator(limite))


def resultados_do_exemplo(cfg):
    """Todas as grandezas do exemplo, para gravar e para as Tabelas 2.2 e 2.3 e as Figuras 2.2 e 2.3.

    Confere as identidades que o programa antigo afirma (legado/parte1/exemplo_kalman.py:299-301, 312-315):
    o período 2 em frações exatas coincide com o filtro, e valem a média dos contrastes da equação (2.33),
    P_tautau = 2 h / t e a linha do ganho do efeito (-1/t; 1/t). A comparação usa as duas tolerâncias
    escritas no início do módulo, iguais às do programa antigo (escolha E1-02-04).
    """
    nivel, medias = gera_dados(cfg)
    variancias = variancias_constantes(cfg)
    trajetoria = filtra_modelo_reduzido(medias, variancias, cfg.variancia_choque_nivel)
    com_variancia_finita = filtra_modelo_reduzido(medias, variancias, cfg.variancia_choque_nivel,
                                                  variancia_inicial=cfg.variancia_inicial_da_conferencia)
    exato = confere_periodo_2(medias, *variancias_em_fracoes(cfg))
    contrastes = medias[:, 1] - medias[:, 0]
    periodos = np.arange(1, cfg.n_periodos + 1)
    efeito_filtrado = trajetoria.estado_filtrado[:, 1]
    def coincide(calculado, esperado):
        """Vale |calculado - esperado| <= absoluta + relativa * |esperado| em todos os elementos."""
        return bool(np.allclose(calculado, esperado, rtol=TOLERANCIA_RELATIVA_DAS_IDENTIDADES,
                                atol=TOLERANCIA_ABSOLUTA_DAS_IDENTIDADES))

    identidades = dict(
        periodo_2_ganho=coincide(np.array(exato.ganho_2, float), trajetoria.ganho[1]),
        periodo_2_covariancia=coincide(np.array(exato.cov_filtrada_2, float), trajetoria.cov_filtrada[1]),
        periodo_2_estado=coincide(np.array(exato.estado_filtrado_2, float), trajetoria.estado_filtrado[1]),
        media_dos_contrastes=coincide(efeito_filtrado, np.cumsum(contrastes) / periodos),
        variancia_do_efeito=coincide(trajetoria.cov_filtrada[:, 1, 1], 2 * cfg.variancia_da_media / periodos),
        ganho_do_tratamento=coincide(trajetoria.ganho[1:, 1, 1], 1 / periodos[1:]),
        ganho_do_controle=coincide(trajetoria.ganho[1:, 1, 0], -1 / periodos[1:]))
    falhas = [nome for nome, vale in identidades.items() if not vale]
    if falhas:
        raise AssertionError(f"identidades do exemplo do filtro que não valem: {falhas}")
    efeito_final, meia_largura = intervalo_do_ultimo_periodo(trajetoria, cfg.quantil_do_intervalo)
    return ResultadosDoExemplo(
        nivel=nivel, medias=medias, contrastes=contrastes, trajetoria=trajetoria,
        ganho_do_periodo_1_com_variancia_finita=com_variancia_finita.ganho[0],
        estado_do_periodo_1_com_variancia_finita=com_variancia_finita.estado_filtrado[0],
        periodo_2_exato=exato, efeito_final=efeito_final, meia_largura_do_intervalo=meia_largura,
        tamanhos_variando=demonstracao_dos_tamanhos_variando(medias, cfg),
        periodos_anteriores=demonstracao_dos_periodos_anteriores(medias, cfg))
