"""Valores de planejamento da Parte 1, lidos de configs/parte1.toml e validados na fronteira.

Os valores e a linha do texto de cada um estão no arquivo de configuração; aqui ficam só a estrutura e a
validação. As funções numéricas recebem estas estruturas (ou campos delas) e não leem arquivos.
"""
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from abssm.infra.configuracao import exige, exige_chaves, le_toml, secao

PERFIS = ("rapido", "completo")
FONTES = ("guardados", "simulacao")
NUCLEOS_DO_FILTRO = ("c", "numpy")

# Cenários da Tabela 2.5 (contexto/dissertacao_AnaOvidio.txt:2339-2346; legado/parte1/sim_cap1.py:27-28):
# primeira letra, linha de base (D determinística, E estocástica); segunda, efeito (C constante, N novidade,
# Q queda linear). A ordem é a do código antigo e a das tabelas.
CENARIOS = {"DC": ("D", "C"), "DN": ("D", "N"), "DQ": ("D", "Q"),
            "EC": ("E", "C"), "EN": ("E", "N"), "EQ": ("E", "Q")}

# Listas derivadas de CENARIOS e nomes dos modelos, definidos uma só vez (tabelas, figuras, números e estudo
# importam daqui).
NOMES_DOS_CENARIOS = tuple(CENARIOS)
CENARIOS_DE_EFEITO_CONSTANTE = tuple(cenario for cenario, (_, efeito) in CENARIOS.items() if efeito == "C")
CENARIOS_DA_BASE_DETERMINISTICA = tuple(cenario for cenario, (base, _) in CENARIOS.items() if base == "D")
CENARIOS_DA_BASE_ESTOCASTICA = tuple(cenario for cenario, (base, _) in CENARIOS.items() if base == "E")
# Versões dinâmicas (ctx:2355-2356; legado/parte1/tabelas_cap1.py:47) e as que têm estimativa do efeito de
# longo prazo (legado/parte1/tabelas_cap1.py:59). O texto é o sufixo das colunas dos CSV.
MODELOS_DINAMICOS = ("M1", "M2", "M2c", "M3")
MODELOS_COM_LONGO_PRAZO = ("M2", "M2c", "M3")
# Modelos com tau constante: sufixo da coluna -> nome nas tabelas e figuras (legado/parte1/tabelas_cap1.py:15).
NOMES_DOS_MODELOS_CONSTANTES = {"simples": "Linear simples", "det": "Tendência e sazonalidade determinísticas",
                                "ee": "Espaço de estados"}

# Tolerância das duas validações de coerência da configuração feitas em ponto flutuante: o perfil semanal soma
# zero (ctx:2321) e complemento_do_phi_inicial = 1 - phi_inicial. Só decide se a configuração é aceita; não
# entra em nenhuma conta (escolha: docs/escolhas_de_implementacao.md, E1-G-13).
TOLERANCIA_DE_VALIDACAO_DA_CONFIGURACAO = 1e-12
# Dimensão máxima do estado aceita por kf.c (legado/parte1/kf.c:3, MX = 12). Único lugar em que o valor é
# escrito em Python; abssm.parte1.filtro importa daqui.
DIMENSAO_MAXIMA_DO_ESTADO = 12


@dataclass(frozen=True)
class ExemploMotivador:
    """Constantes do exemplo motivador (ctx:1120-1137)."""

    unidades_por_grupo: int
    desvio_erro: float
    perfil_semanal: tuple
    inclinacao_diaria: float
    n_dias: int
    efeito_longo_prazo: float
    excedente_inicial: float
    persistencia: float
    dias_da_primeira_semana: int


@dataclass(frozen=True)
class ExemplosLineares:
    """Constantes dos exemplos das Seções 2.1.5 e 2.2.3 (ctx:1314-1391, ctx:1470-1522)."""

    erros: tuple
    intercepto: float
    efeito: float
    atribuicao_2_1_5: tuple
    variancia_do_erro: float
    atribuicao_2_2_3: tuple
    coeficiente_tendencia: float
    coeficiente_seno: float
    coeficiente_cosseno: float
    periodo_do_ciclo: int
    casas_do_arredondamento: int


@dataclass(frozen=True)
class ExemploFiltro:
    """Constantes do exemplo numérico do filtro (Seção 2.3.5, ctx:1809-1816)."""

    semente: int
    n_periodos: int
    efeito: float
    nivel_inicial: float
    variancia_erro: float
    unidades_por_grupo: int
    variancia_choque_nivel: float
    casas_do_arredondamento: int
    variancia_inicial_da_conferencia: float
    quantil_do_intervalo: float
    semente_dos_tamanhos: int
    media_dos_tamanhos: int
    tamanho_minimo: int
    periodos_anteriores: int
    variancia_inicial_com_periodos_anteriores: float
    deslocamentos_do_tratamento_antes: tuple
    incremento_da_semente_dos_periodos_anteriores: int
    denominador_maximo_das_fracoes: int
    tolerancia_do_regime_estacionario: float
    maximo_de_periodos_do_regime: int

    @property
    def variancia_da_media(self):
        """Variância da média de um grupo em um período, sigma2_eps / n (0,05; ctx:1810)."""
        return self.variancia_erro / self.unidades_por_grupo


@dataclass(frozen=True)
class Gerador:
    """Mecanismo gerador dos dados da Seção 2.5.2 (ctx:2316-2331)."""

    n_dias: int
    media_de_unidades: float
    fator_de_sexta_a_domingo: float
    dias_da_semana_com_fator: tuple
    probabilidade_de_tratamento: float
    desvio_erro: float
    perfil_semanal: tuple
    nivel_inicial: float
    inclinacao_inicial: float
    desvio_choque_nivel: float
    desvio_choque_inclinacao: float
    efeito_longo_prazo: float
    novidade_desvio_inicial: float
    novidade_persistencia: float
    novidade_desvio_choque: float
    queda_amplitude: float
    queda_duracao: int


@dataclass(frozen=True)
class Estimacao:
    """Regressões da Seção 2.5.4: período sazonal e grade de phi de M2 e M2c (ctx:2356)."""

    periodo_sazonal: int
    grade_phi_inicio: float
    grade_phi_fim: float
    grade_phi_passo: float

    @property
    def grade_phi(self):
        """Grade {0,02; 0,04; ...; 0,98}, montada como em legado/parte1/sim_cap1.py:20."""
        return np.round(np.arange(self.grade_phi_inicio, self.grade_phi_fim + self.grade_phi_passo / 2,
                                  self.grade_phi_passo), 2)


@dataclass(frozen=True)
class Filtro:
    """Núcleo do filtro de Kalman da simulação e inicialização (ctx:2363, ctx:2390)."""

    nucleo: str
    compilador: str
    opcoes_de_compilacao: tuple
    bibliotecas: tuple
    variancia_inicial: float
    periodos_fora_da_verossimilhanca: int
    periodos_fora_na_sensibilidade: int


@dataclass(frozen=True)
class Otimizacao:
    """Máxima verossimilhança dos hiperparâmetros (ctx:2359-2373)."""

    variancias_iniciais: tuple
    phi_inicial: float
    complemento_do_phi_inicial: float
    limite_inferior_do_desvio: float
    log_do_limite_superior_do_desvio: float
    limites_logit_phi: tuple
    phis_iniciais_fixos: tuple
    pontos_sorteados_m3: int
    pontos_sorteados_tau_constante: int
    faixa_do_log_variancia_sorteado: tuple
    faixa_do_logit_sorteado: tuple
    teto_da_funcao_objetivo: float
    pontos_sorteados_da_checagem: int
    limites_log_variancia_da_checagem: tuple
    piso_do_desvio_na_escala_log: float

    @property
    def ponto_inicial(self):
        """Ponto inicial: desvios-padrão (eta, zeta, omega, xi) e logit(phi) (legado/parte1/sim_cap1.py:25)."""
        desvios = [np.sqrt(variancia) for variancia in self.variancias_iniciais]
        return np.array(desvios + [np.log(self.phi_inicial / self.complemento_do_phi_inicial)])

    @property
    def ponto_inicial_tau_constante(self):
        """Ponto inicial do espaço de estados com tau constante: os três primeiros desvios (sim:182)."""
        return self.ponto_inicial[:3].copy()

    @property
    def limites_do_desvio(self):
        """Limites dos desvios-padrão, [0; e^{1,5}] (ctx:2361; legado/parte1/sim_cap1.py:26)."""
        return (self.limite_inferior_do_desvio, float(np.exp(self.log_do_limite_superior_do_desvio)))


@dataclass(frozen=True)
class Estudo:
    """Sementes e lotes do estudo de simulação (ctx:2384)."""

    semente_base: int
    semente_dos_pontos_sorteados: int
    semente_dos_pontos_sorteados_no_diario: int
    tarefas_por_lote: int
    tarefas_entre_gravacoes: int


@dataclass(frozen=True)
class Medidas:
    """Medidas de desempenho da Seção 2.5.5 (ctx:2395-2401)."""

    quantil_do_intervalo: float
    limiar_do_erro_de_longo_prazo: float
    efeito_longo_prazo: float


@dataclass(frozen=True)
class NumerosDoTexto:
    """Limiares das contas do texto corrido (PRG1-08)."""

    limiar_phi_no_limite_inferior: float
    limiar_da_mudanca_de_tau: float
    limiar_da_queda_da_verossimilhanca: float
    persistencia_da_meia_vida: float
    primeiro_dia_da_razao_de_variancias: int
    cobertura_nominal: float


@dataclass(frozen=True)
class Comparacao:
    """Tolerâncias da comparação da simulação refeita com os CSV guardados (lacuna L1-M-002)."""

    tolerancia_sem_otimizacao: float
    casas_da_reqm: int
    tolerancia_da_cobertura: float


@dataclass(frozen=True)
class Fontes:
    """Onde ficam os CSV guardados do código antigo."""

    pasta_dos_resultados_guardados: str


@dataclass(frozen=True)
class Repeticoes:
    """Repetições de cada bloco do estudo e fonte padrão dos resultados, por perfil."""

    repeticoes_dinamicas: int
    repeticoes_constantes: int
    repeticoes_ee_novidade: int
    repeticoes_da_checagem: int
    repeticoes_da_sensibilidade: int
    fonte_dos_resultados: str


@dataclass(frozen=True)
class Parametros:
    """Todos os valores de planejamento da Parte 1, mais o perfil de execução."""

    perfil: str
    exemplo_motivador: ExemploMotivador
    exemplos_lineares: ExemplosLineares
    exemplo_filtro: ExemploFiltro
    gerador: Gerador
    estimacao: Estimacao
    filtro: Filtro
    otimizacao: Otimizacao
    estudo: Estudo
    medidas: Medidas
    numeros_do_texto: NumerosDoTexto
    comparacao: Comparacao
    fontes: Fontes
    repeticoes: Repeticoes
    bruto: dict          # cópia do arquivo lido, para o manifesto
    arquivo: str         # caminho do arquivo lido, para o manifesto


def raiz_do_repositorio():
    """Raiz do repositório (instalação em modo editável)."""
    return Path(__file__).resolve().parents[3]


def caminho_padrao():
    """configs/parte1.toml na raiz do repositório."""
    return raiz_do_repositorio() / "configs" / "parte1.toml"


def _tuplas(tabela):
    return {chave: tuple(valor) if isinstance(valor, list) else valor for chave, valor in tabela.items()}


def _monta(classe, dados, nome, origem):
    tabela = secao(dados, nome, origem)
    exige_chaves(tabela, classe.__dataclass_fields__, f"{origem} [{nome}]")
    return classe(**_tuplas(tabela))


SECOES = (("exemplo_motivador", ExemploMotivador), ("exemplos_lineares", ExemplosLineares),
          ("exemplo_filtro", ExemploFiltro), ("gerador", Gerador), ("estimacao", Estimacao), ("filtro", Filtro),
          ("otimizacao", Otimizacao), ("estudo", Estudo), ("medidas", Medidas),
          ("numeros_do_texto", NumerosDoTexto), ("comparacao", Comparacao), ("fontes", Fontes))


def carrega_parametros(perfil, caminho=None):
    """Lê e valida a configuração da Parte 1 para o perfil pedido ("rapido" ou "completo")."""
    exige(perfil in PERFIS, f"perfil desconhecido: {perfil!r}; use um de {PERFIS}")
    caminho = Path(caminho) if caminho else caminho_padrao()
    dados = le_toml(caminho)
    origem = str(caminho)
    montados = {nome: _monta(classe, dados, nome, origem) for nome, classe in SECOES}
    perfis = secao(dados, "perfis", origem)
    exige(perfil in perfis, f"{origem}: falta a seção [perfis.{perfil}]")
    exige_chaves(perfis[perfil], Repeticoes.__dataclass_fields__, f"{origem} [perfis.{perfil}]")
    parametros = Parametros(perfil=perfil, repeticoes=Repeticoes(**perfis[perfil]), bruto=dados, arquivo=origem,
                            **montados)
    _valida(parametros, origem)
    return parametros


def _valida(par, origem):
    """Validações de coerência, com mensagem que diz o que corrigir."""
    ger, est, fil, oti, rep = par.gerador, par.estimacao, par.filtro, par.otimizacao, par.repeticoes
    lin, exf = par.exemplos_lineares, par.exemplo_filtro
    exige(len(lin.erros) == len(lin.atribuicao_2_1_5) == len(lin.atribuicao_2_2_3),
          f"{origem} [exemplos_lineares]: erros e as duas atribuições devem ter o mesmo número de unidades")
    exige(set(lin.atribuicao_2_1_5) <= {0, 1} and set(lin.atribuicao_2_2_3) <= {0, 1},
          f"{origem} [exemplos_lineares]: as atribuições devem conter só 0 e 1")
    exige(exf.n_periodos >= 2 and exf.unidades_por_grupo > 0 and exf.variancia_erro > 0,
          f"{origem} [exemplo_filtro]: exige n_periodos >= 2, unidades_por_grupo > 0 e variancia_erro > 0")
    exige(isinstance(exf.denominador_maximo_das_fracoes, int) and exf.denominador_maximo_das_fracoes >= 1,
          f"{origem} [exemplo_filtro]: denominador_maximo_das_fracoes deve ser inteiro >= 1")
    exige(exf.variancia_inicial_com_periodos_anteriores > 0 and exf.variancia_inicial_da_conferencia > 0,
          f"{origem} [exemplo_filtro]: as duas variâncias iniciais devem ser positivas")
    exige(len(exf.deslocamentos_do_tratamento_antes) == exf.periodos_anteriores,
          f"{origem} [exemplo_filtro]: deslocamentos_do_tratamento_antes deve ter periodos_anteriores valores")
    exige(len(ger.perfil_semanal) == est.periodo_sazonal,
          f"{origem} [gerador]: perfil_semanal deve ter [estimacao] periodo_sazonal = {est.periodo_sazonal} valores")
    exige(abs(sum(ger.perfil_semanal)) < TOLERANCIA_DE_VALIDACAO_DA_CONFIGURACAO,
          f"{origem} [gerador]: perfil_semanal deve somar zero")
    exige(all(1 <= dia <= est.periodo_sazonal for dia in ger.dias_da_semana_com_fator),
          f"{origem} [gerador]: dias_da_semana_com_fator usa 1 = segunda-feira ... {est.periodo_sazonal} = domingo")
    exige(ger.n_dias >= 2 and ger.media_de_unidades > 0 and ger.desvio_erro > 0,
          f"{origem} [gerador]: exige n_dias >= 2, media_de_unidades > 0 e desvio_erro > 0")
    exige(0 < ger.probabilidade_de_tratamento < 1,
          f"{origem} [gerador]: probabilidade_de_tratamento deve estar entre 0 e 1")
    exige(0 < est.grade_phi_inicio < est.grade_phi_fim < 1 and est.grade_phi_passo > 0,
          f"{origem} [estimacao]: a grade de phi deve estar em (0, 1), com passo positivo")
    exige(est.periodo_sazonal + 3 <= DIMENSAO_MAXIMA_DO_ESTADO,
          f"{origem} [estimacao]: periodo_sazonal + 3 (dimensão do estado de M3) não pode passar de "
          f"{DIMENSAO_MAXIMA_DO_ESTADO}, limite de kf.c")
    exige(fil.nucleo in NUCLEOS_DO_FILTRO, f"{origem} [filtro]: nucleo deve ser um de {NUCLEOS_DO_FILTRO}")
    exige(fil.variancia_inicial > 0, f"{origem} [filtro]: variancia_inicial deve ser positiva")
    for nome in ("periodos_fora_da_verossimilhanca", "periodos_fora_na_sensibilidade"):
        valor = getattr(fil, nome)
        exige(isinstance(valor, int) and 0 <= valor < ger.n_dias - 1,
              f"{origem} [filtro]: {nome} deve ser inteiro entre 0 e n_dias - 2")
    exige(len(oti.variancias_iniciais) == 4 and all(v > 0 for v in oti.variancias_iniciais),
          f"{origem} [otimizacao]: variancias_iniciais deve ter quatro valores positivos (eta, zeta, omega, xi)")
    exige(abs(oti.phi_inicial + oti.complemento_do_phi_inicial - 1) < TOLERANCIA_DE_VALIDACAO_DA_CONFIGURACAO,
          f"{origem} [otimizacao]: complemento_do_phi_inicial deve ser 1 - phi_inicial")
    for nome in ("limites_logit_phi", "faixa_do_log_variancia_sorteado", "faixa_do_logit_sorteado",
                 "limites_log_variancia_da_checagem"):
        faixa = getattr(oti, nome)
        exige(len(faixa) == 2 and faixa[0] < faixa[1], f"{origem} [otimizacao]: {nome} deve ser [menor, maior]")
    exige(all(0 < phi < 1 for phi in oti.phis_iniciais_fixos),
          f"{origem} [otimizacao]: phis_iniciais_fixos devem estar em (0, 1)")
    for nome in ("pontos_sorteados_m3", "pontos_sorteados_tau_constante", "pontos_sorteados_da_checagem"):
        valor = getattr(oti, nome)
        exige(isinstance(valor, int) and valor >= 0, f"{origem} [otimizacao]: {nome} deve ser inteiro >= 0")
    exige(par.estudo.tarefas_por_lote >= 1 and par.estudo.tarefas_entre_gravacoes >= 1,
          f"{origem} [estudo]: tarefas_por_lote e tarefas_entre_gravacoes devem ser >= 1")
    for nome in ("repeticoes_dinamicas", "repeticoes_constantes", "repeticoes_ee_novidade",
                 "repeticoes_da_checagem", "repeticoes_da_sensibilidade"):
        valor = getattr(rep, nome)
        exige(isinstance(valor, int) and valor >= 1, f"{origem} [perfis.{par.perfil}]: {nome} deve ser inteiro >= 1")
    exige(rep.repeticoes_constantes >= rep.repeticoes_dinamicas,
          f"{origem} [perfis.{par.perfil}]: repeticoes_constantes deve ser >= repeticoes_dinamicas (as versões "
          "dinâmicas usam as primeiras repetições de cada cenário)")
    exige(rep.repeticoes_da_sensibilidade <= rep.repeticoes_dinamicas,
          f"{origem} [perfis.{par.perfil}]: repeticoes_da_sensibilidade deve ser <= repeticoes_dinamicas")
    exige(rep.fonte_dos_resultados in FONTES,
          f"{origem} [perfis.{par.perfil}]: fonte_dos_resultados deve ser um de {FONTES}")
