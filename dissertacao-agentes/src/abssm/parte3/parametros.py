"""Valores de planejamento da Parte 3, lidos de configs/parte3.toml e validados na fronteira.

Os valores e a linha do texto de cada um estão no arquivo de configuração; aqui ficam só a estrutura e a
validação. As funções numéricas recebem estas estruturas (ou campos delas) e não leem arquivos.
"""
from dataclasses import dataclass
from pathlib import Path

from abssm.infra.configuracao import exige, exige_chaves, le_toml, secao
from abssm.nucleo.emv import ConfiguracaoEmv

PERFIS = ("rapido", "completo")

# Validação de que o padrão semanal soma zero: tolerância de arredondamento da soma de sete valores em ponto
# flutuante. Não é valor de planejamento (não entra em nenhuma conta); escolha registrada em
# docs/escolhas_de_implementacao.md (E3-G-17).
TOLERANCIA_DA_SOMA_DO_PADRAO_SEMANAL = 1e-12
# Os cenários com grafo sorteiam o tratamento por inteiros 0/1 (abssm.parte3.geradores.
# sorteia_tratamento_por_unidade, migrada de legado/parte3/parte3_simulacao.py:146), o que só representa pi = 1/2.
FRACAO_TRATADA_DO_SORTEIO_POR_INTEIROS = 0.5


@dataclass(frozen=True)
class Modelo:
    """Linha de base e erro entre unidades (Seção 3.6)."""

    desvio_erro: float
    desvios_base: tuple
    nivel_inicial: float
    inclinacao_inicial: float
    padrao_semanal: tuple
    periodo_sazonal: int
    fracao_tratada: float
    variancia_inicial_difusa: float


@dataclass(frozen=True)
class Teste:
    """Exigência do teste e constantes do valor crítico."""

    delta: float
    alfa: float
    poder: float
    valor_critico_normal: float
    quantil_dos_limites: float


@dataclass(frozen=True)
class EfeitoVariavel:
    """Efeito da equação (3.10)."""

    phi: float
    desvio_choque: float
    desvio_novidade: float


@dataclass(frozen=True)
class Grafo:
    """Cenário com interferência: regiões por período e efeitos direto e de vizinhança."""

    regioes: int
    tamanho_regiao: int
    efeito_direto: float
    efeito_vizinhanca: float
    blocos_candidatos: tuple
    bloco_fino: int
    bloco_grosso: int
    regioes_das_curvas: tuple

    @property
    def unidades_por_periodo(self):
        return self.regioes * self.tamanho_regiao

    @property
    def efeito_global(self):
        return self.efeito_direto + self.efeito_vizinhanca


@dataclass(frozen=True)
class Otimizacao:
    """Limites, passo, custos e durações do problema (3.15)."""

    n_min: int
    n_max: int
    passo: int
    custo_unidade: float
    custo_periodo: float
    duracoes: tuple
    duracao_do_exemplo: int


@dataclass(frozen=True)
class ConfigSimulacao:
    semente: int
    semente_dispersao: int
    trajetorias_dispersao: int
    tarefas_por_lote: int


@dataclass(frozen=True)
class ConfigRestricoes:
    semente: int
    semente_emv: int
    alfa_calibracao: float
    poder_calibracao: float
    max_verificacoes: int
    alfa_calibracao_emv: float
    poder_calibracao_emv: float
    max_verificacoes_emv: int
    duracoes_emv: tuple
    duracao_novidade: int
    duracao_de_partida_grafo: int
    tarefas_por_lote_grafo: int
    tarefas_por_lote_emv: int
    limite_da_taxa_observada: float


@dataclass(frozen=True)
class ConfigFiguras:
    aparencia_da_fronteira: str
    duracoes_do_painel_b: tuple
    rho_max_das_curvas: tuple
    expoentes_do_total_no_painel_a: tuple
    pontos_do_total_no_painel_a: int
    expoentes_de_n_no_painel_b: tuple
    pontos_de_n_no_painel_b: int
    faixa_de_kappa_min: tuple
    pontos_de_kappa_min: int


@dataclass(frozen=True)
class ConfigTabelaGrafo:
    n_periodos: int
    tamanhos_de_regiao: tuple


@dataclass(frozen=True)
class ConfigConferencias:
    fracoes_tratadas: tuple
    escalas_dos_desvios: tuple
    tolerancia_relativa_eq_3_8: float
    n_do_piso: float
    duracoes_do_piso: tuple
    tolerancia_do_piso: float
    duracoes_da_aproximacao: tuple
    n_da_aproximacao: tuple
    escalas_da_sensibilidade: tuple
    semente_fracoes_sorteadas: int
    quantil_calibracao: float
    replicas_da_margem: int
    quantil_da_margem: float   # ordem do quantil normal da margem de Monte Carlo (linha 4696)
    duracoes_custo_mesmo_critico: tuple
    vizinhos_do_exemplo_harmonico: tuple
    rho_max_dos_exemplos: tuple
    kappa_literal_do_texto: float
    tolerancia_relativa_do_apendice_b1: float
    tolerancia_absoluta_do_apendice_b1: float
    tolerancia_do_determinante_do_apendice_b1: float


@dataclass(frozen=True)
class Replicas:
    """Números de réplicas de um perfil de execução."""

    simulacao_replicas: int
    simulacao_replicas_emv: int
    simulacao_replicas_grafo: int
    restricoes_replicas: int
    restricoes_replicas_emv_calibracao: int
    restricoes_replicas_emv: int
    conferencias_sorteios_de_fracoes: int


@dataclass(frozen=True)
class Parametros:
    """Tudo o que os programas da Parte 3 precisam, para um perfil."""

    perfil: str
    modelo: Modelo
    teste: Teste
    efeito_variavel: EfeitoVariavel
    grafo: Grafo
    otimizacao: Otimizacao
    emv: ConfiguracaoEmv
    limiar_desvio_choque_nulo: float
    simulacao: ConfigSimulacao
    restricoes: ConfigRestricoes
    figuras: ConfigFiguras
    tabela_grafo: ConfigTabelaGrafo
    conferencias: ConfigConferencias
    replicas: Replicas
    bruto: dict          # cópia do arquivo lido, para o manifesto
    arquivo: str         # caminho do arquivo lido, para o manifesto


def caminho_padrao():
    """configs/parte3.toml na raiz do repositório (instalação em modo editável)."""
    return Path(__file__).resolve().parents[3] / "configs" / "parte3.toml"


def _tuplas(tabela):
    return {chave: tuple(valor) if isinstance(valor, list) else valor for chave, valor in tabela.items()}


def _monta(classe, dados, nome, origem):
    tabela = secao(dados, nome, origem)
    exige_chaves(tabela, classe.__dataclass_fields__, f"{origem} [{nome}]")
    return classe(**_tuplas(tabela))


def carrega_parametros(perfil, caminho=None):
    """Lê e valida a configuração da Parte 3 para o perfil pedido ("rapido" ou "completo")."""
    exige(perfil in PERFIS, f"perfil desconhecido: {perfil!r}; use um de {PERFIS}")
    caminho = Path(caminho) if caminho else caminho_padrao()
    dados = le_toml(caminho)
    origem = str(caminho)
    modelo = _monta(Modelo, dados, "modelo", origem)
    teste = _monta(Teste, dados, "teste", origem)
    efeito_variavel = _monta(EfeitoVariavel, dados, "efeito_variavel", origem)
    grafo = _monta(Grafo, dados, "grafo", origem)
    otimizacao = _monta(Otimizacao, dados, "otimizacao", origem)
    tabela_emv = dict(secao(dados, "emv", origem))
    exige("limiar_desvio_choque_nulo" in tabela_emv, f"{origem} [emv]: falta limiar_desvio_choque_nulo")
    limiar = tabela_emv.pop("limiar_desvio_choque_nulo")
    chaves_emv = ("partida_desvios_base", "partida_phi", "partida_desvio_choque", "limites_log_desvio",
                  "limites_logit_phi", "periodos_fora_da_verossimilhanca", "variancia_inicial", "passo_gradiente")
    exige_chaves(tabela_emv, chaves_emv, f"{origem} [emv]")
    emv = ConfiguracaoEmv(
        partida_desvios_base=tuple(tabela_emv["partida_desvios_base"]), partida_phi=tabela_emv["partida_phi"],
        partida_desvio_choque_efeito=tabela_emv["partida_desvio_choque"],
        limites_log_desvio=tuple(tabela_emv["limites_log_desvio"]),
        limites_logit_phi=tuple(tabela_emv["limites_logit_phi"]),
        periodos_fora_da_verossimilhanca=tabela_emv["periodos_fora_da_verossimilhanca"],
        variancia_inicial=tabela_emv["variancia_inicial"], passo_gradiente=tabela_emv["passo_gradiente"],
        periodo_sazonal=modelo.periodo_sazonal)
    simulacao = _monta(ConfigSimulacao, dados, "simulacao", origem)
    restricoes = _monta(ConfigRestricoes, dados, "restricoes", origem)
    figuras = _monta(ConfigFiguras, dados, "figuras", origem)
    tabela_grafo = _monta(ConfigTabelaGrafo, dados, "tabela_grafo", origem)
    conferencias = _monta(ConfigConferencias, dados, "conferencias", origem)
    perfis = secao(dados, "perfis", origem)
    exige(perfil in perfis, f"{origem}: falta a seção [perfis.{perfil}]")
    exige_chaves(perfis[perfil], Replicas.__dataclass_fields__, f"{origem} [perfis.{perfil}]")
    replicas = Replicas(**perfis[perfil])
    parametros = Parametros(
        perfil=perfil, modelo=modelo, teste=teste, efeito_variavel=efeito_variavel, grafo=grafo,
        otimizacao=otimizacao, emv=emv, limiar_desvio_choque_nulo=limiar, simulacao=simulacao,
        restricoes=restricoes, figuras=figuras,
        tabela_grafo=tabela_grafo, conferencias=conferencias, replicas=replicas, bruto=dados, arquivo=origem)
    _valida(parametros, origem)
    return parametros


def _valida(par, origem):
    """Validações de coerência, com mensagem que diz o que corrigir."""
    m, t, o, g = par.modelo, par.teste, par.otimizacao, par.grafo
    exige(m.desvio_erro > 0, f"{origem} [modelo]: desvio_erro deve ser positivo")
    exige(len(m.desvios_base) == 3 and all(d >= 0 for d in m.desvios_base),
          f"{origem} [modelo]: desvios_base deve ter três valores não negativos (nível, inclinação, sazonalidade)")
    exige(len(m.padrao_semanal) == m.periodo_sazonal,
          f"{origem} [modelo]: padrao_semanal deve ter periodo_sazonal = {m.periodo_sazonal} valores")
    exige(abs(sum(m.padrao_semanal)) < TOLERANCIA_DA_SOMA_DO_PADRAO_SEMANAL,
          f"{origem} [modelo]: padrao_semanal deve somar zero")
    exige(m.fracao_tratada == FRACAO_TRATADA_DO_SORTEIO_POR_INTEIROS,
          f"{origem} [modelo]: fracao_tratada deve ser {FRACAO_TRATADA_DO_SORTEIO_POR_INTEIROS}: os cenários com "
          "grafo sorteiam o tratamento por inteiros 0/1 (sorteio herdado do código antigo), que só representa "
          "pi = 1/2; outro valor entraria nas fórmulas e seria ignorado na geração dos dados")
    exige(0 < t.alfa < 1 and 0 < t.poder < 1, f"{origem} [teste]: alfa e poder devem estar entre 0 e 1")
    exige(t.delta > 0, f"{origem} [teste]: delta deve ser positivo")
    exige(0 <= par.efeito_variavel.phi < 1, f"{origem} [efeito_variavel]: phi deve estar em [0, 1)")
    exige(0 < o.n_min <= o.n_max and o.passo > 0, f"{origem} [otimizacao]: exige 0 < n_min <= n_max e passo > 0")
    exige(o.custo_unidade > 0 and o.custo_periodo >= 0,
          f"{origem} [otimizacao]: exige custo_unidade > 0 e custo_periodo >= 0")
    exige(list(o.duracoes) == sorted(o.duracoes) and all(d % m.periodo_sazonal == 0 for d in o.duracoes),
          f"{origem} [otimizacao]: duracoes deve ser crescente e em múltiplos de periodo_sazonal")
    exige(o.duracao_do_exemplo in o.duracoes, f"{origem} [otimizacao]: duracao_do_exemplo deve estar em duracoes")
    for bloco in g.blocos_candidatos:
        exige(g.unidades_por_periodo % bloco == 0,
              f"{origem} [grafo]: o bloco candidato {bloco} deve dividir regioes x tamanho_regiao")
    exige(g.bloco_fino in g.blocos_candidatos and g.bloco_grosso in g.blocos_candidatos,
          f"{origem} [grafo]: bloco_fino e bloco_grosso devem estar em blocos_candidatos")
    exige(par.figuras.aparencia_da_fronteira in ("padrao", "computacional"),
          f"{origem} [figuras]: aparencia_da_fronteira deve ser 'padrao' ou 'computacional'")
    for nome in ("expoentes_do_total_no_painel_a", "expoentes_de_n_no_painel_b", "faixa_de_kappa_min"):
        faixa = getattr(par.figuras, nome)
        exige(len(faixa) == 2 and faixa[0] < faixa[1], f"{origem} [figuras]: {nome} deve ser [menor, maior]")
    for nome in ("pontos_do_total_no_painel_a", "pontos_de_n_no_painel_b", "pontos_de_kappa_min"):
        valor = getattr(par.figuras, nome)
        exige(isinstance(valor, int) and valor >= 2, f"{origem} [figuras]: {nome} deve ser inteiro >= 2")
    exige(0.5 < par.conferencias.quantil_da_margem < 1,
          f"{origem} [conferencias]: quantil_da_margem é a ordem do quantil normal (0,975 no texto) e deve estar "
          "entre 0,5 e 1")
    exige(0 < par.restricoes.limite_da_taxa_observada < 0.5,
          f"{origem} [restricoes]: limite_da_taxa_observada deve estar entre 0 e 0,5")
    for nome, valor in par.replicas.__dict__.items():
        exige(isinstance(valor, int) and valor >= 2, f"{origem} [perfis.{par.perfil}]: {nome} deve ser inteiro >= 2")
