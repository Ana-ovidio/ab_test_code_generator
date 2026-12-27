"""Etapas da Parte 3 na CLI: leitura e gravação de arquivos, registro de execução e encadeamento.

Cada etapa lê os arquivos de que depende, chama as funções numéricas (puras) e grava as saídas, o manifesto
e o log em <pasta de resultados>/parte3/<etapa>/. A lista ETAPAS é a fonte do fluxograma
(docs/fluxogramas/parte3.md) e da etapa "tudo".
"""
import json
import logging
from dataclasses import dataclass
from pathlib import Path

from abssm.figuras import estilo
from abssm.figuras import fluxogramas as modulo_fluxogramas
from abssm.figuras import parte3 as figuras_parte3
from abssm.infra.es import grava_json, grava_texto, le_json
from abssm.infra.paralelo import Mapeador
from abssm.infra.registro import Execucao
from abssm.infra.relatorio import tempo_total
from abssm.parte3 import comparacao, conferencias, resumos, restricoes, simulacao, tabelas

_registro = logging.getLogger(__name__)

PARTE = "parte3"
ARQ_SIMULACAO, ARQ_SIMULACAO_CSV = "parte3_simulacao.json", "parte3_simulacao.csv"
ARQ_RESTRICOES, ARQ_PREVISTO = "parte3_restricoes.json", "parte3_previsto.json"
ARQ_CONFERENCIAS, ARQ_RESUMOS = "parte3_conferencias.json", "parte3_resumos.json"


@dataclass(frozen=True)
class Contexto:
    """O que uma etapa precisa saber da linha de comando."""

    parametros: object
    pasta_resultados: Path
    pasta_figuras: Path
    pasta_tabelas: Path
    n_processos: int
    do_zero: bool
    so_emv: bool
    argumentos: dict
    linha_de_comando: tuple = ()
    config_fluxogramas: Path | None = None      # None: configs/parte3_fluxogramas.toml

    def execucao(self, etapa, configuracao=None, arquivo_de_configuracao=None):
        """Registro da etapa. O manifesto copia a configuração que a etapa de fato leu.

        Por omissão, configs/parte3.toml (ou o arquivo de --config); a etapa que lê outro arquivo (fluxogramas)
        informa o conteúdo e o caminho dele.
        """
        if configuracao is None:
            configuracao, arquivo_de_configuracao = self.parametros.bruto, self.parametros.arquivo
        return Execucao(self.pasta_resultados, PARTE, etapa, self.parametros.perfil, self.argumentos,
                        configuracao, self.linha_de_comando, arquivo_de_configuracao)


def _assinatura(parametros):
    """O que precisa ser igual para reaproveitar um resultado parcial: configuração inteira e perfil."""
    return dict(perfil=parametros.perfil, configuracao=parametros.bruto)


def _le_parcial(caminho, parametros, do_zero):
    """Resultado parcial de uma execução interrompida, se foi feito com a mesma configuração; senão None."""
    if do_zero or not caminho.exists():
        return None
    parcial = le_json(caminho)
    if parcial.get("assinatura") != _normaliza(_assinatura(parametros)):
        _registro.warning("resultado parcial em %s foi feito com outra configuração e será ignorado", caminho)
        return None
    return parcial


def _normaliza(dados):
    """Mesma estrutura depois de passar por JSON (listas no lugar de tuplas), para comparar com o arquivo."""
    return json.loads(json.dumps(dados))


def _retoma(ex, parcial):
    """Passa ao registro da etapa o tempo já gasto, guardado no bloco "tempo" do arquivo parcial.

    Um arquivo parcial sem o bloco (gravado antes de ele existir) conta como tempo anterior desconhecido:
    zero segundos e início não registrado, com observação no manifesto.
    """
    tempo = parcial.get("tempo", {})
    ex.registra_retomada(tempo.get("inicio_da_primeira_execucao"), tempo.get("segundos_acumulados", 0.0),
                         tempo.get("retomadas", 0))


def _atualiza_tempo_do_parcial(caminho, ex):
    """Ao sair de uma etapa interrompida (erro ou Ctrl+C), grava no arquivo parcial o tempo gasto até aqui.

    Sem isto, o tempo entre o último cenário concluído e a interrupção não entraria na duração acumulada.
    Um processo encerrado à força (sem passar por aqui) perde só esse intervalo.
    """
    if caminho.exists():
        parcial = le_json(caminho)
        parcial["tempo"] = ex.tempo_acumulado()
        grava_json(caminho, parcial)


# ----------------------------------------------------------------------------- etapas
def etapa_simulacao(ctx):
    """PRG3-02: comparação com 1,96 (Tabela 3.6, Figura 3.9) e dispersão da linha de base."""
    par, reps = ctx.parametros, ctx.parametros.replicas
    final = ctx.pasta_resultados / ARQ_SIMULACAO
    arq_parcial = ctx.pasta_resultados / "parte3_simulacao.parcial.json"
    with ctx.execucao("simulacao") as ex:
        ex.registra_sementes(simulacao=par.simulacao.semente, dispersao_da_linha_de_base=par.simulacao.semente_dispersao)
        ex.registra_replicas(sem_grafo=reps.simulacao_replicas, hiperparametros_estimados=reps.simulacao_replicas_emv,
                             com_grafo=reps.simulacao_replicas_grafo,
                             trajetorias_da_dispersao=par.simulacao.trajetorias_dispersao)
        parcial = _le_parcial(arq_parcial, par, ctx.do_zero)
        prontos = dict(parcial["cenarios"]) if parcial else {}
        if parcial:
            _retoma(ex, parcial)
            ex.registra_observacao(f"retomada: cenários reaproveitados de {arq_parcial.name}: {sorted(prontos)}")

        def grava_parcial(nome, resumo):
            prontos[nome] = resumo
            grava_json(arq_parcial, dict(assinatura=_assinatura(par), cenarios=prontos, tempo=ex.tempo_acumulado()))

        concluida = False
        try:
            with Mapeador(ctx.n_processos) as mapeia:
                resultado = simulacao.executa_simulacao(par, mapeia, cenarios_prontos=dict(prontos),
                                                        ao_concluir_cenario=grava_parcial,
                                                        segundos_anteriores=ex.segundos_anteriores)
            concluida = True
        finally:
            if not concluida:
                _atualiza_tempo_do_parcial(arq_parcial, ex)
        ex.registra_arquivo(grava_json(final, resultado))
        ex.registra_arquivo(grava_texto(ctx.pasta_resultados / ARQ_SIMULACAO_CSV,
                                        simulacao.linhas_do_csv(resultado["cenarios"])))
        if arq_parcial.exists():
            arq_parcial.unlink()
    return final


def etapa_restricoes(ctx):
    """PRG3-03: algoritmo da Subseção 3.3.1 (Tabelas 3.4 e 3.5, Figura 3.8)."""
    par, reps = ctx.parametros, ctx.parametros.replicas
    final = ctx.pasta_resultados / ARQ_RESTRICOES
    arq_parcial = ctx.pasta_resultados / "parte3_restricoes.parcial.json"
    with ctx.execucao("restricoes") as ex:
        ex.registra_sementes(fronteiras_e_cenarios=par.restricoes.semente,
                             hiperparametros_estimados=par.restricoes.semente_emv)
        ex.registra_replicas(por_amostra=reps.restricoes_replicas,
                             calibracao_com_hiperparametros_estimados=reps.restricoes_replicas_emv_calibracao,
                             verificacao_com_hiperparametros_estimados=reps.restricoes_replicas_emv)
        if ctx.so_emv:
            anterior = le_json(final)
            ex.registra_observacao(f"--so-emv: mantidos os resultados sem hiperparâmetros estimados de {final.name}; "
                                   "a duração soma a da execução que os gravou")
            manifesto = ex.manifesto_anterior
            if manifesto is not None and manifesto.get("situacao") == "concluida":
                ex.registra_retomada(*tempo_total(manifesto))
            else:       # sem manifesto da execução anterior: resta o tempo gravado no próprio resultado
                ex.registra_retomada(None, anterior.get("segundos", 0.0), 0)
        else:
            parcial = _le_parcial(arq_parcial, par, ctx.do_zero)
            anterior = parcial["resultado"] if parcial else None
            if parcial:
                _retoma(ex, parcial)
                ex.registra_observacao(f"retomada: tarefas reaproveitadas de {arq_parcial.name}")

        def grava_parcial(resultado):
            grava_json(arq_parcial, dict(assinatura=_assinatura(par), resultado=resultado,
                                         tempo=ex.tempo_acumulado()))

        concluida = False
        try:
            with Mapeador(ctx.n_processos) as mapeia:
                resultado = restricoes.executa_restricoes(par, mapeia, resultado_anterior=anterior,
                                                          so_emv=ctx.so_emv, ao_concluir_tarefa=grava_parcial)
            concluida = True
        finally:
            if not concluida:
                _atualiza_tempo_do_parcial(arq_parcial, ex)
        ex.registra_arquivo(grava_json(final, resultado))
        if arq_parcial.exists():
            arq_parcial.unlink()
    return final


def etapa_figuras(ctx):
    """PRG3-04: Figuras 3.2, 3.3, 3.4, 3.6, 3.7, 3.8 e 3.9, Tabelas 3.2, 3.4, 3.5 e 3.6 e parte3_previsto.json."""
    par = ctx.parametros
    with ctx.execucao("figuras") as ex:
        dados_simulacao = le_json(ctx.pasta_resultados / ARQ_SIMULACAO)
        estilo.aplica_estilo()
        for nome, figura in figuras_parte3.figuras_da_simulacao(dados_simulacao, par).items():
            ex.registra_arquivo(estilo.grava_figura(figura, ctx.pasta_figuras / f"{nome}.pdf"))
        ex.registra_arquivo(grava_texto(ctx.pasta_tabelas / "tab_3_fronteira.tex",
                                        tabelas.tabela_fronteira(dados_simulacao, par)))
        ex.registra_arquivo(grava_texto(ctx.pasta_tabelas / "tab_3_simulacao.tex",
                                        tabelas.tabela_simulacao(dados_simulacao, par)))
        ex.registra_arquivo(grava_json(ctx.pasta_resultados / ARQ_PREVISTO,
                                       comparacao.previsoes(dados_simulacao, par)))
        arq_restricoes = ctx.pasta_resultados / ARQ_RESTRICOES
        if arq_restricoes.exists():
            dados_restricoes = le_json(arq_restricoes)
            estilo.aplica_estilo()
            figura = figuras_parte3.fig_restricoes(dados_restricoes, par)
            ex.registra_arquivo(estilo.grava_figura(figura, ctx.pasta_figuras / "fig_3_restricoes.pdf"))
            ex.registra_arquivo(grava_texto(ctx.pasta_tabelas / "tab_3_restricoes_fronteira.tex",
                                            tabelas.tabela_restricoes_fronteira(dados_restricoes)))
            ex.registra_arquivo(grava_texto(ctx.pasta_tabelas / "tab_3_restricoes_cenarios.tex",
                                            tabelas.tabela_restricoes_cenarios(dados_restricoes, par)))
        else:
            ex.registra_observacao(f"{arq_restricoes} não existe: Figura 3.8 e Tabelas 3.4 e 3.5 não foram geradas "
                                   "(rode antes a etapa restricoes)")


def etapa_tabela_grafo(ctx):
    """PRG3-05: Tabela 3.3 (erros-padrão planejados com grafo conhecido)."""
    with ctx.execucao("tabela-grafo") as ex:
        ex.registra_arquivo(grava_texto(ctx.pasta_tabelas / "tab_3_3_erros_padrao_grafo.tex",
                                        tabelas.tabela_erros_padrao_grafo(ctx.parametros)))


def etapa_conferencias(ctx):
    """PRG3-06: números determinísticos do texto corrido, com o valor impresso ao lado."""
    par = ctx.parametros
    with ctx.execucao("conferencias") as ex:
        dados_simulacao = le_json(ctx.pasta_resultados / ARQ_SIMULACAO)
        n_sorteios = par.replicas.conferencias_sorteios_de_fracoes
        ex.registra_sementes(fracoes_sorteadas=par.conferencias.semente_fracoes_sorteadas)
        ex.registra_replicas(sorteios_de_fracoes=n_sorteios)
        lista = conferencias.conferencias(par, dados_simulacao, n_sorteios)
        divergentes = [item["id"] for item in lista if item["confere"] is False]
        if divergentes:
            _registro.warning("conferências que NÃO coincidem com o texto: %s", divergentes)
        _registro.info("conferências: %d itens, %d comparados, %d divergentes", len(lista),
                       sum(item["confere"] is not None for item in lista), len(divergentes))
        ex.registra_arquivo(grava_json(ctx.pasta_resultados / ARQ_CONFERENCIAS,
                                       dict(perfil=par.perfil, divergentes=divergentes, conferencias=lista)))
    return divergentes


def etapa_resumos(ctx):
    """PRG3-07: resumos dos resultados citados no texto corrido da Seção 3.6."""
    par = ctx.parametros
    with ctx.execucao("resumos") as ex:
        dados_simulacao = le_json(ctx.pasta_resultados / ARQ_SIMULACAO)
        dados_restricoes = le_json(ctx.pasta_resultados / ARQ_RESTRICOES)
        previsto = le_json(ctx.pasta_resultados / ARQ_PREVISTO)
        if par.perfil != "completo":
            ex.registra_observacao("perfil rápido: os resumos não são comparáveis com os números do texto")
        ex.registra_arquivo(grava_json(ctx.pasta_resultados / ARQ_RESUMOS,
                                       resumos.resumos(dados_simulacao, dados_restricoes, previsto, par)))


def etapa_fluxogramas(ctx):
    """PRG3-08: Figuras 3.1 e 3.5 (fluxogramas, sem cálculo)."""
    textos = modulo_fluxogramas.carrega_textos(ctx.config_fluxogramas)
    # o manifesto desta etapa copia o arquivo que ela lê (os textos das figuras), e não configs/parte3.toml
    with ctx.execucao("fluxogramas", configuracao=textos.bruto, arquivo_de_configuracao=textos.arquivo) as ex:
        estilo.aplica_estilo()
        for nome, figura in modulo_fluxogramas.fluxogramas(textos).items():
            ex.registra_arquivo(estilo.grava_figura(figura, ctx.pasta_figuras / f"{nome}.pdf"))


@dataclass(frozen=True)
class Etapa:
    """Descrição de uma etapa, para a CLI e para o fluxograma dos programas."""

    nome: str
    programa: str
    funcao: object
    le: tuple
    grava: tuple
    resumo: str


ETAPAS = (
    Etapa("simulacao", "PRG3-02", etapa_simulacao, ("configs/parte3.toml",),
          (ARQ_SIMULACAO, ARQ_SIMULACAO_CSV), "comparação com 1,96 e dispersão da linha de base"),
    Etapa("restricoes", "PRG3-03", etapa_restricoes, ("configs/parte3.toml",), (ARQ_RESTRICOES,),
          "restrições verificadas por simulação"),
    Etapa("figuras", "PRG3-04", etapa_figuras, ("configs/parte3.toml", ARQ_SIMULACAO, ARQ_RESTRICOES),
          ("fig_3_poder_mde.pdf", "fig_3_variancia.pdf", "fig_3_fronteira.pdf", "fig_3_grafo_conhecido.pdf",
           "fig_3_grafo_candidato.pdf", "fig_3_simulacao.pdf", "fig_3_restricoes.pdf", "tab_3_fronteira.tex",
           "tab_3_simulacao.tex", "tab_3_restricoes_fronteira.tex", "tab_3_restricoes_cenarios.tex", ARQ_PREVISTO),
          "figuras e tabelas do capítulo"),
    Etapa("tabela-grafo", "PRG3-05", etapa_tabela_grafo, ("configs/parte3.toml",),
          ("tab_3_3_erros_padrao_grafo.tex",), "Tabela 3.3"),
    Etapa("conferencias", "PRG3-06", etapa_conferencias, ("configs/parte3.toml", ARQ_SIMULACAO), (ARQ_CONFERENCIAS,),
          "números do texto corrido"),
    Etapa("resumos", "PRG3-07", etapa_resumos, ("configs/parte3.toml", ARQ_SIMULACAO, ARQ_RESTRICOES, ARQ_PREVISTO),
          (ARQ_RESUMOS,), "resumos da Seção 3.6"),
    Etapa("fluxogramas", "PRG3-08", etapa_fluxogramas, ("configs/parte3_fluxogramas.toml",),
          ("fig_3_1_procedimento.pdf", "fig_3_5_algoritmo.pdf"), "Figuras 3.1 e 3.5"),
)


def etapa_por_nome(nome):
    return next(etapa for etapa in ETAPAS if etapa.nome == nome)


def roda_tudo(ctx):
    """Roda todas as etapas na ordem de ETAPAS (cada uma grava o seu manifesto)."""
    for etapa in ETAPAS:
        _registro.info("etapa %s (%s)", etapa.nome, etapa.programa)
        etapa.funcao(ctx)


def fluxograma_mermaid():
    """Fluxograma dos programas da Parte 3 em Mermaid, gerado da lista ETAPAS."""
    linhas = ["flowchart TD",
              '    nucleo["abssm.nucleo e abssm.parte3.dimensiona<br/>PRG3-01: poder, sistema, recursão de covariância,'
              ' bisseção e enumeração"]',
              '    sugere[["python -m abssm parte3 sugere<br/>PRG3-01: sugestor de n* e T* (terminal)"]]',
              "    nucleo --> sugere"]
    arquivos = {}

    def no_do_arquivo(nome):
        if nome not in arquivos:
            arquivos[nome] = f"arq{len(arquivos)}"
            linhas.append(f'    {arquivos[nome]}[/"{nome}"/]')
        return arquivos[nome]

    for etapa in ETAPAS:
        identificador = etapa.nome.replace("-", "_")
        linhas.append(f'    {identificador}[["python -m abssm parte3 {etapa.nome}<br/>{etapa.programa}: {etapa.resumo}"]]')
        linhas.append(f"    nucleo --> {identificador}")
        for nome in etapa.le:
            linhas.append(f"    {no_do_arquivo(nome)} --> {identificador}")
        for nome in etapa.grava:
            linhas.append(f"    {identificador} --> {no_do_arquivo(nome)}")
    return "\n".join(linhas) + "\n"
