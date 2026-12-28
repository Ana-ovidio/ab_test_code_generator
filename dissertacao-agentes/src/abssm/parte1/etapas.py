"""Etapas da Parte 1 na CLI: leitura e gravação de arquivos, registro de execução e encadeamento.

Cada etapa lê os arquivos de que depende, chama as funções numéricas (puras) e grava as saídas, o manifesto e
o log em <pasta de resultados>/parte1/<etapa>/. A lista ETAPAS é a fonte do fluxograma
(docs/fluxogramas/parte1.md) e da etapa "tudo", que corresponde a legado/parte1/gerar_tudo.py (PRG1-07).

Fonte dos resultados das etapas figuras, tabelas e numeros: "guardados" lê os CSV do código antigo em
legado/parte1 (são os números das tabelas do texto; lacuna L1-M-002); "simulacao" lê os CSV gravados pela etapa
simulacao na pasta de resultados.
"""
import logging
import math
from dataclasses import asdict, dataclass
from fractions import Fraction
from pathlib import Path

import numpy as np

from abssm.figuras import parte1 as figuras_parte1
from abssm.infra import retomada
from abssm.infra.configuracao import ErroDeConfiguracao
from abssm.infra.es import grava_json, grava_texto
from abssm.infra.paralelo import Mapeador
from abssm.infra.registro import Execucao
from abssm.infra.tabular import le_csv, texto_csv
from abssm.parte1 import comparacao, estudo, exemplo_filtro, exemplos, filtro, numeros, tabelas
from abssm.parte1.parametros import raiz_do_repositorio

_registro = logging.getLogger(__name__)

PARTE = "parte1"
CONFIG = "configs/parte1.toml"
# Arquivos gravados pela etapa simulacao (em <resultados>/parte1/) e os correspondentes do código antigo
# (legado/parte1/sim_cap1.py:279-300; contexto/dissertacao_AnaOvidio.txt:2391).
ARQUIVOS_DA_SIMULACAO = {"diario": "estimativas_diarias.csv", "repeticoes": "monte_carlo.csv",
                         "checagem": "checagem_inicios.csv", "sensibilidade": "monte_carlo_descarte8.csv"}
ARQUIVOS_GUARDADOS = {"diario": "estimativas_diarias_cap1.csv", "repeticoes": "monte_carlo_cap1.csv",
                      "checagem": "checagem_inicios_cap1.csv", "sensibilidade": "monte_carlo_descarte8_cap1.csv"}
ARQ_RESUMO, ARQ_PARCIAL = "resumo_da_simulacao.txt", "simulacao.parcial.json"
ARQ_EXEMPLOS_JSON, ARQ_EXEMPLOS_TXT = "exemplos_numericos.json", "exemplos_numericos.txt"
ARQ_EXEMPLO_FILTRO = "exemplo_filtro.json"
ARQ_NUMEROS_JSON, ARQ_NUMEROS_MD = "numeros_do_texto.json", "numeros_do_texto.md"
ARQ_NUMEROS_DOCS = "numeros_do_texto_parte1.md"
ARQ_COMPARACAO = "comparacao_com_guardados.json"
TABELAS_DO_EXEMPLO = {"2.2": "tab_2_2_exemplo_filtro_dados.tex", "2.3": "tab_2_3_exemplo_filtro.tex"}
TABELAS_DA_SIMULACAO = {"2.6": "tab_2_6_mc_constante.tex", "2.7": "tab_2_7_mc_tau30.tex",
                        "2.8": "tab_2_8_mc_taubar.tex"}


@dataclass(frozen=True)
class Contexto:
    """O que uma etapa precisa saber da linha de comando."""

    parametros: object
    pasta_resultados: Path
    pasta_figuras: Path
    pasta_tabelas: Path
    n_processos: int
    do_zero: bool
    fonte: str                     # "guardados" ou "simulacao"
    simular: bool                  # "tudo" roda também a etapa simulacao
    argumentos: dict
    linha_de_comando: tuple = ()
    pasta_docs: Path | None = None  # onde gravar a tabela dos números do texto; None: só na pasta de resultados

    @property
    def pasta(self):
        """Pasta dos resultados da Parte 1."""
        return self.pasta_resultados / PARTE

    def execucao(self, etapa):
        par = self.parametros
        return Execucao(self.pasta_resultados, PARTE, etapa, par.perfil, self.argumentos, par.bruto,
                        self.linha_de_comando, par.arquivo)


def _pasta_dos_guardados(par):
    pasta = Path(par.fontes.pasta_dos_resultados_guardados)
    return pasta if pasta.is_absolute() else raiz_do_repositorio() / pasta


def caminhos_dos_resultados(ctx, fonte=None):
    """Caminho dos quatro CSV do estudo, conforme a fonte ("guardados" ou "simulacao")."""
    fonte = fonte or ctx.fonte
    if fonte == "guardados":
        if ctx.parametros.perfil != "completo":
            raise ErroDeConfiguracao(
                "--fonte guardados exige --perfil completo: os resultados guardados em legado/parte1 têm as "
                "repetições do capítulo, e as tabelas usam as repetições do perfil")
        pasta = _pasta_dos_guardados(ctx.parametros)
        return {bloco: pasta / nome for bloco, nome in ARQUIVOS_GUARDADOS.items()}
    return {bloco: ctx.pasta / nome for bloco, nome in ARQUIVOS_DA_SIMULACAO.items()}


def _comparavel(ctx):
    """True se os números lidos são os do estudo completo (guardados, ou simulação no perfil completo)."""
    return ctx.fonte == "guardados" or ctx.parametros.perfil == "completo"


def caminho_para_registro(caminho):
    """Caminho como vai para o manifesto, o log e os arquivos de saída: sem a pasta pessoal de quem roda.

    Relativo à raiz do repositório quando o arquivo está nela (por exemplo, legado/parte1/monte_carlo_cap1.csv);
    senão, relativo à pasta de trabalho; senão, só o nome do arquivo. Mesma convenção dos arquivos gravados
    (abssm.infra.registro; docs/escolhas_de_implementacao.md, E3-G-04).
    """
    absoluto = Path(caminho).resolve()
    for base in (raiz_do_repositorio(), Path.cwd().resolve()):
        if absoluto.is_relative_to(base):
            return absoluto.relative_to(base).as_posix()
    return absoluto.name


def _registra_fonte(ex, ctx, caminhos):
    ex.registra_observacao(
        f"fonte dos resultados: {ctx.fonte} ({', '.join(caminho_para_registro(c) for c in caminhos)})")
    if not _comparavel(ctx):
        ex.registra_observacao("perfil rápido: os números não são os da dissertação e não se comparam com o texto")


def _sem_nan(dados):
    """Troca NaN por None, recursivamente, para gravar JSON válido."""
    if isinstance(dados, dict):
        return {chave: _sem_nan(valor) for chave, valor in dados.items()}
    if isinstance(dados, (list, tuple)):
        return [_sem_nan(valor) for valor in dados]
    if isinstance(dados, float) and math.isnan(dados):
        return None
    return dados


# ----------------------------------------------------------------------------- etapas
def etapa_exemplos(ctx):
    """PRG1-01: exemplo motivador e exemplos das Seções 2.1.5 e 2.2.3 (valores e texto impresso)."""
    par = ctx.parametros
    with ctx.execucao("exemplos") as ex:
        motivador = exemplos.exemplo_motivador(par.exemplo_motivador)
        medias = exemplos.exemplo_diferenca_de_medias(par.exemplos_lineares)
        fwl = exemplos.exemplo_frisch_waugh_lovell(par.exemplos_lineares)
        dados = dict(exemplo_motivador=exemplos.para_json(motivador), secao_2_1_5=exemplos.para_json(medias),
                     secao_2_2_3=exemplos.para_json(fwl))
        ex.registra_arquivo(grava_json(ctx.pasta / ARQ_EXEMPLOS_JSON, dados))
        ex.registra_arquivo(grava_texto(ctx.pasta / ARQ_EXEMPLOS_TXT, exemplos.texto_dos_exemplos(motivador, medias, fwl)))


def _matriz(valores):
    """Matriz do NumPy -> listas; infinito (limite difuso do período 1) -> texto "inf", para JSON válido."""
    return [[("inf" if math.isinf(x) else float(x)) for x in linha] for linha in np.atleast_2d(valores)]


def _fracoes_em_texto(dados):
    if isinstance(dados, Fraction):
        return str(dados)
    if isinstance(dados, list):
        return [_fracoes_em_texto(valor) for valor in dados]
    return dados


def etapa_exemplo_filtro(ctx):
    """PRG1-02: exemplo numérico do filtro (Tabelas 2.2 e 2.3, Figuras 2.2 e 2.3, Apêndice A.5)."""
    cfg = ctx.parametros.exemplo_filtro
    with ctx.execucao("exemplo-filtro") as ex:
        ex.registra_sementes(dados_do_exemplo=cfg.semente, tamanhos_variando=cfg.semente_dos_tamanhos,
                             periodos_anteriores=cfg.semente + cfg.incremento_da_semente_dos_periodos_anteriores)
        ex.registra_replicas(realizacoes=1)
        r = exemplo_filtro.resultados_do_exemplo(cfg)
        trajetoria = r.trajetoria
        dados = dict(
            nivel=r.nivel.tolist(), medias=r.medias.tolist(), contrastes=r.contrastes.tolist(),
            filtro={nome: [_matriz(valor) if np.ndim(valor) == 2 else np.asarray(valor).tolist()
                           for valor in getattr(trajetoria, nome)] for nome in trajetoria.__dataclass_fields__},
            ganho_do_periodo_1_com_variancia_finita=_matriz(r.ganho_do_periodo_1_com_variancia_finita),
            estado_do_periodo_1_com_variancia_finita=r.estado_do_periodo_1_com_variancia_finita.tolist(),
            # chaves do programa antigo (P11, K2, ...), para o arquivo gravado não mudar de formato
            periodo_2_em_fracoes={nome: _fracoes_em_texto(valor)
                                  for nome, valor in r.periodo_2_exato.com_as_chaves_do_programa_antigo().items()},
            efeito_final=float(r.efeito_final), meia_largura_do_intervalo=float(r.meia_largura_do_intervalo),
            tamanhos_variando=asdict(r.tamanhos_variando), periodos_anteriores=asdict(r.periodos_anteriores))
        ex.registra_arquivo(grava_json(ctx.pasta / ARQ_EXEMPLO_FILTRO, dados))
        ex.registra_arquivo(grava_texto(ctx.pasta_tabelas / TABELAS_DO_EXEMPLO["2.2"],
                                        "\n".join(tabelas.tabela_dados_do_exemplo(r.nivel, r.medias)) + "\n"))
        ex.registra_arquivo(grava_texto(ctx.pasta_tabelas / TABELAS_DO_EXEMPLO["2.3"],
                                        "\n".join(tabelas.tabela_filtro_do_exemplo(trajetoria)) + "\n"))
        ex.registra_arquivo(figuras_parte1.fig_series_do_exemplo(
            r.nivel, r.medias, trajetoria, cfg.efeito, ctx.pasta_figuras / figuras_parte1.ARQUIVOS_DO_EXEMPLO["2.2"]))
        ex.registra_arquivo(figuras_parte1.fig_efeito_e_variancias_do_exemplo(
            r.medias, trajetoria, cfg.efeito, cfg.quantil_do_intervalo,
            ctx.pasta_figuras / figuras_parte1.ARQUIVOS_DO_EXEMPLO["2.3"]))


def _texto_do_resumo(par, monte_carlo, descarte8):
    """Texto impresso pelo programa antigo ao fim da simulação (legado/parte1/sim_cap1.py:290-302)."""
    rep, medidas = par.repeticoes, par.medidas
    ee = tabelas.resumo_ee_na_novidade(monte_carlo, medidas, "EN", rep.repeticoes_ee_novidade)
    linhas = tabelas.linhas_do_resumo(monte_carlo, medidas, rep.repeticoes_dinamicas)
    linhas.append(f"EN ee constante: media={ee.media_da_estimativa:.4f} efeito medio={ee.efeito_medio_acumulado:.4f} "
                  f"cob tau_bar={ee.cobertura_de_tau_bar:.1f}")
    linhas.append(f"descarte {par.filtro.periodos_fora_na_sensibilidade}")
    linhas += tabelas.linhas_do_resumo(descarte8, medidas, rep.repeticoes_dinamicas)
    return "\n".join(linhas) + "\n"


def _registra_nucleo_do_filtro(ex, cfg):
    """Registra no manifesto qual núcleo do filtro a simulação usa e, no núcleo em C, o que o compilou.

    As estimativas por máxima verossimilhança mudam com o compilador e as opções (legado/parte1/README.md:51);
    o texto relata "C (GCC 13.3)" (contexto/dissertacao_AnaOvidio.txt:2390) e o nome do comando da configuração
    não basta para saber o que rodou (no macOS, "gcc" é o Clang da Apple).
    """
    ex.registra_observacao(f"núcleo do filtro: {cfg.nucleo}")
    if cfg.nucleo != "c":
        return
    nucleo = filtro.identifica_nucleo_compilado(cfg)
    ex.registra_observacao(f"compilador do filtro em C: {nucleo.versao_do_compilador}")
    ex.registra_observacao(f"comando de compilação: {nucleo.comando}")
    ex.registra_observacao(f"biblioteca carregada: {nucleo.arquivo}, sha256 {nucleo.sha256}")


def etapa_simulacao(ctx):
    """PRG1-04: estudo de simulação da Seção 2.5 (quatro arquivos CSV e o resumo impresso)."""
    par, rep, est = ctx.parametros, ctx.parametros.repeticoes, ctx.parametros.estudo
    arq_parcial = ctx.pasta / ARQ_PARCIAL
    assinatura = retomada.assinatura(par.perfil, par.bruto)
    with ctx.execucao("simulacao") as ex:
        ex.registra_sementes(repeticao_r=f"{est.semente_base} + r",
                             pontos_sorteados_nas_repeticoes=f"{est.semente_dos_pontos_sorteados} + r",
                             pontos_sorteados_no_dia_d=f"{est.semente_dos_pontos_sorteados_no_diario} + d")
        ex.registra_replicas(versoes_dinamicas=rep.repeticoes_dinamicas, tau_constante=rep.repeticoes_constantes,
                             ee_na_novidade=rep.repeticoes_ee_novidade, checagem_por_cenario=rep.repeticoes_da_checagem,
                             sensibilidade=rep.repeticoes_da_sensibilidade)
        _registra_nucleo_do_filtro(ex, par.filtro)
        parcial = retomada.le_parcial(arq_parcial, assinatura, ctx.do_zero)
        prontas = dict(parcial["resultados"]) if parcial else {}
        if parcial:
            retomada.retoma(ex, parcial)
            ex.registra_observacao(f"retomada: {len(prontas)} tarefas reaproveitadas de {arq_parcial.name}")

        def grava_parcial(resultados):
            retomada.grava_parcial(arq_parcial, assinatura, resultados, ex)
            _registro.info("simulação: %d de %d tarefas concluídas", len(resultados), n_tarefas)

        n_tarefas = len(estudo.tarefas_do_estudo(par))
        concluida = False
        try:
            with Mapeador(ctx.n_processos) as mapeia:
                resultados = estudo.executa_estudo(par, mapeia, prontas, grava_parcial)
            concluida = True
        finally:
            if not concluida:
                retomada.atualiza_tempo_do_parcial(arq_parcial, ex)
        for bloco, nome in ARQUIVOS_DA_SIMULACAO.items():
            linhas = estudo.linhas_do_bloco(resultados, par, bloco)
            ex.registra_arquivo(grava_texto(ctx.pasta / nome, texto_csv(linhas, estudo.COLUNAS[bloco])))
        monte_carlo = le_csv(ctx.pasta / ARQUIVOS_DA_SIMULACAO["repeticoes"])
        descarte8 = le_csv(ctx.pasta / ARQUIVOS_DA_SIMULACAO["sensibilidade"])
        ex.registra_arquivo(grava_texto(ctx.pasta / ARQ_RESUMO, _texto_do_resumo(par, monte_carlo, descarte8)))
        if arq_parcial.exists():
            arq_parcial.unlink()


def etapa_figuras(ctx):
    """PRG1-05: Figuras 2.4 a 2.9, a partir do acompanhamento diário."""
    with ctx.execucao("figuras") as ex:
        caminho = caminhos_dos_resultados(ctx)["diario"]
        _registra_fonte(ex, ctx, [caminho])
        gerador, estimacao = ctx.parametros.gerador, ctx.parametros.estimacao
        for arquivo in figuras_parte1.figuras_da_simulacao(
                le_csv(caminho), ctx.pasta_figuras, gerador.efeito_longo_prazo, gerador.dias_da_semana_com_fator,
                estimacao.periodo_sazonal):
            ex.registra_arquivo(arquivo)


def etapa_tabelas(ctx):
    """PRG1-06: Tabelas 2.6, 2.7 e 2.8, a partir das repetições."""
    par = ctx.parametros
    with ctx.execucao("tabelas") as ex:
        caminho = caminhos_dos_resultados(ctx)["repeticoes"]
        _registra_fonte(ex, ctx, [caminho])
        monte_carlo = le_csv(caminho)
        repeticoes = par.repeticoes.repeticoes_dinamicas
        ex.registra_replicas(versoes_dinamicas=repeticoes, tau_constante=par.repeticoes.repeticoes_constantes)
        conteudo = {"2.6": tabelas.tabela_constante(monte_carlo, par.medidas),
                    "2.7": tabelas.tabela_ultimo_dia(monte_carlo, par.medidas, repeticoes),
                    "2.8": tabelas.tabela_longo_prazo(monte_carlo, par.medidas, repeticoes)}
        for numero, linhas in conteudo.items():
            ex.registra_arquivo(grava_texto(ctx.pasta_tabelas / TABELAS_DA_SIMULACAO[numero], "\n".join(linhas) + "\n"))


def etapa_numeros(ctx):
    """PRG1-08: números do texto corrido, com o valor impresso ao lado. Devolve os ids que não conferem."""
    par = ctx.parametros
    with ctx.execucao("numeros") as ex:
        caminhos = caminhos_dos_resultados(ctx)
        _registra_fonte(ex, ctx, caminhos.values())
        lidos = {bloco: le_csv(caminho) for bloco, caminho in caminhos.items()}
        registros = numeros.numeros_do_texto(par, lidos["repeticoes"], lidos["sensibilidade"], lidos["checagem"],
                                             lidos["diario"], _comparavel(ctx))
        divergentes = [registro.id for registro in registros if registro.confere is False]
        if divergentes:
            _registro.warning("números que NÃO coincidem com o texto: %s", divergentes)
        _registro.info("números do texto: %d itens, %d comparados, %d divergentes", len(registros),
                       sum(registro.confere is not None for registro in registros), len(divergentes))
        entradas = {bloco: caminho_para_registro(caminho) for bloco, caminho in caminhos.items()}
        ex.registra_arquivo(grava_json(ctx.pasta / ARQ_NUMEROS_JSON, _sem_nan(
            dict(perfil=par.perfil, fonte=ctx.fonte, entradas=entradas, divergentes=divergentes,
                 numeros=[registro.para_json() for registro in registros]))))
        texto = numeros.tabela_em_markdown(registros, f"`{ctx.fonte}`, perfil `{par.perfil}`")
        ex.registra_arquivo(grava_texto(ctx.pasta / ARQ_NUMEROS_MD, texto))
        if ctx.pasta_docs is not None:
            ex.registra_arquivo(grava_texto(ctx.pasta_docs / ARQ_NUMEROS_DOCS, texto))
    return divergentes


def etapa_comparacao(ctx):
    """Compara a simulação refeita com os resultados guardados (lacuna L1-M-002). Devolve as divergências."""
    par = ctx.parametros
    with ctx.execucao("comparacao") as ex:
        simulados = {bloco: le_csv(ctx.pasta / nome) for bloco, nome in ARQUIVOS_DA_SIMULACAO.items()}
        pasta = _pasta_dos_guardados(par)
        guardados = {bloco: le_csv(pasta / nome) for bloco, nome in ARQUIVOS_GUARDADOS.items()}
        resultado = comparacao.compara_com_guardados(simulados, guardados, par)
        if par.perfil != "completo":
            ex.registra_observacao("perfil rápido: só as colunas sem otimização são conferidas, nas linhas comuns; as "
                                   "medidas das tabelas não são comparadas")
        if resultado["divergencias"]:
            _registro.warning("comparação com os resultados guardados, fora da regra de aceitação: %s",
                              resultado["divergencias"])
        ex.registra_arquivo(grava_json(ctx.pasta / ARQ_COMPARACAO, _sem_nan(resultado)))
    return resultado["divergencias"]


@dataclass(frozen=True)
class Etapa:
    """Descrição de uma etapa, para a CLI e para o fluxograma dos programas."""

    nome: str
    programa: str
    funcao: object
    le: tuple
    grava: tuple
    resumo: str


_CSV_DO_ESTUDO = "CSV do estudo: guardados (legado/parte1/*_cap1.csv) ou da etapa simulacao"
ETAPAS = (
    Etapa("exemplos", "PRG1-01", etapa_exemplos, (CONFIG,), (ARQ_EXEMPLOS_JSON, ARQ_EXEMPLOS_TXT),
          "exemplo motivador e exemplos das Seções 2.1.5 e 2.2.3"),
    Etapa("exemplo-filtro", "PRG1-02", etapa_exemplo_filtro, (CONFIG,),
          (ARQ_EXEMPLO_FILTRO, *TABELAS_DO_EXEMPLO.values(), *figuras_parte1.ARQUIVOS_DO_EXEMPLO.values()),
          "exemplo do filtro: Tabelas 2.2 e 2.3, Figuras 2.2 e 2.3"),
    Etapa("simulacao", "PRG1-03 e PRG1-04", etapa_simulacao, (CONFIG, "kf.c"),
          (*ARQUIVOS_DA_SIMULACAO.values(), ARQ_RESUMO), "estudo de simulação da Seção 2.5 (opcional em tudo: --simular)"),
    Etapa("figuras", "PRG1-05", etapa_figuras, (CONFIG, _CSV_DO_ESTUDO),
          tuple(figuras_parte1.ARQUIVOS_DA_SIMULACAO.values()), "Figuras 2.4 a 2.9"),
    Etapa("tabelas", "PRG1-06", etapa_tabelas, (CONFIG, _CSV_DO_ESTUDO), tuple(TABELAS_DA_SIMULACAO.values()),
          "Tabelas 2.6 a 2.8"),
    Etapa("numeros", "PRG1-08", etapa_numeros, (CONFIG, _CSV_DO_ESTUDO), (ARQ_NUMEROS_JSON, ARQ_NUMEROS_MD),
          "números do texto corrido"),
    Etapa("comparacao", "PRG1-04", etapa_comparacao,
          (CONFIG, *ARQUIVOS_DA_SIMULACAO.values(), "legado/parte1/*_cap1.csv"), (ARQ_COMPARACAO,),
          "simulação refeita contra os resultados guardados (só depois de simulacao)"),
)


def etapa_por_nome(nome):
    return next(etapa for etapa in ETAPAS if etapa.nome == nome)


def roda_tudo(ctx):
    """PRG1-07: roda as etapas na ordem de ETAPAS, como legado/parte1/gerar_tudo.py.

    A simulação só é refeita com --simular ou quando a fonte dos resultados é "simulacao"
    (gerar_tudo.py:13-15); a comparação com os resultados guardados só roda depois dela.
    """
    simula = ctx.simular or ctx.fonte == "simulacao"
    for etapa in ETAPAS:
        if etapa.nome in ("simulacao", "comparacao") and not simula:
            _registro.info("etapa %s pulada (use --simular para refazer a simulação)", etapa.nome)
            continue
        _registro.info("etapa %s (%s)", etapa.nome, etapa.programa)
        etapa.funcao(ctx)


def fluxograma_mermaid():
    """Fluxograma dos programas da Parte 1 em Mermaid, gerado da lista ETAPAS."""
    linhas = ["flowchart TD"]
    arquivos = {}

    def no_do_arquivo(nome):
        if nome not in arquivos:
            arquivos[nome] = f"arq{len(arquivos)}"
            linhas.append(f'    {arquivos[nome]}[/"{nome}"/]')
        return arquivos[nome]

    for etapa in ETAPAS:
        identificador = etapa.nome.replace("-", "_")
        linhas.append(f'    {identificador}[["python -m abssm parte1 {etapa.nome}<br/>{etapa.programa}: {etapa.resumo}"]]')
        for nome in etapa.le:
            linhas.append(f"    {no_do_arquivo(nome)} --> {identificador}")
        for nome in etapa.grava:
            linhas.append(f"    {identificador} --> {no_do_arquivo(nome)}")
    for nome in ARQUIVOS_DA_SIMULACAO.values():       # os CSV da simulação são uma das duas fontes das etapas seguintes
        linhas.append(f"    {no_do_arquivo(nome)} -.-> {no_do_arquivo(_CSV_DO_ESTUDO)}")
    return "\n".join(linhas) + "\n"
