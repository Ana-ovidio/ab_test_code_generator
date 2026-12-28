"""Ponto de entrada: python -m abssm <parte> <etapa> [--perfil rapido|completo].

Exemplos:
    python -m abssm parte1 tudo --perfil completo                 (figuras e tabelas dos resultados guardados)
    python -m abssm parte1 tudo --perfil completo --simular       (refaz antes a simulação; cerca de uma hora)
    python -m abssm parte1 tudo --perfil rapido
    python -m abssm parte3 tudo --perfil rapido
    python -m abssm parte3 simulacao --perfil completo --processos 8
    python -m abssm parte3 sugere --delta 0.10 --sigma 1.5 --efeito variavel --phi 0.7 --sig-xi 0.04 --custo-dia 200
    python -m abssm execucao
"""
import argparse
import os
import sys

# Um fio por processo nas bibliotecas de álgebra linear: o paralelismo é o dos processos de réplicas
# (legado/parte3/parte3_restricoes.py:16-17). Precisa vir antes de importar o NumPy.
for _variavel in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_variavel, "1")

from pathlib import Path  # noqa: E402

from abssm.infra.configuracao import ErroDeConfiguracao  # noqa: E402
from abssm.infra.es import grava_texto  # noqa: E402
from abssm.infra.registro import configura_console  # noqa: E402
from abssm.infra.relatorio import manifestos, tabela_de_execucao  # noqa: E402


def _pastas_padrao(perfil):
    """Pastas de saída por perfil: o perfil rápido nunca grava sobre os resultados do perfil completo."""
    if perfil == "completo":
        return Path("resultados"), Path("figuras"), Path("tabelas")
    base = Path("resultados") / "rapido"
    return base, base / "figuras", base / "tabelas"


def _argumentos_parte1(subcomandos):
    from abssm.parte1.etapas import ETAPAS
    from abssm.parte1.parametros import FONTES, PERFIS

    parte1 = subcomandos.add_parser("parte1", help="Capítulo 2: testes A/B sem interferência")
    etapas = parte1.add_subparsers(dest="etapa", required=True)
    comuns = argparse.ArgumentParser(add_help=False)
    comuns.add_argument("--perfil", choices=PERFIS, default="rapido",
                        help="rapido: poucas repetições, só testa o encadeamento; completo: repetições do capítulo")
    comuns.add_argument("--config", default=None, help="arquivo de configuração (padrão: configs/parte1.toml)")
    comuns.add_argument("--resultados", default=None, help="pasta dos resultados (padrão depende do perfil)")
    comuns.add_argument("--figuras", default=None, help="pasta das figuras (padrão depende do perfil)")
    comuns.add_argument("--tabelas", default=None, help="pasta das tabelas (padrão depende do perfil)")
    comuns.add_argument("--docs", default=None,
                        help="numeros: pasta onde gravar também a tabela dos números do texto (padrão: docs/ no "
                             "perfil completo; nenhuma no rápido)")
    comuns.add_argument("--fonte", choices=FONTES, default=None,
                        help="figuras, tabelas e numeros: guardados lê os CSV de legado/parte1; simulacao lê os da "
                             "etapa simulacao (padrão: o do perfil em configs/parte1.toml)")
    comuns.add_argument("--simular", action="store_true",
                        help="tudo: refaz também a simulação e a compara com os resultados guardados")
    comuns.add_argument("--processos", type=int, default=os.cpu_count() or 1,
                        help="simulacao: processos em paralelo; não altera os resultados")
    comuns.add_argument("--do-zero", action="store_true", help="ignora resultados parciais de execução interrompida")
    for etapa in ETAPAS:
        etapas.add_parser(etapa.nome, parents=[comuns], help=f"{etapa.programa}: {etapa.resumo}")
    etapas.add_parser("tudo", parents=[comuns], help="PRG1-07: as etapas, na ordem (simulacao só com --simular ou "
                                                     "--fonte simulacao)")
    fluxo = etapas.add_parser("fluxograma", help="grava docs/fluxogramas/parte1.md a partir da lista de etapas")
    fluxo.add_argument("--saida", default="docs/fluxogramas/parte1.md")


def _roda_parte1(args):
    from abssm.parte1 import etapas
    from abssm.parte1.parametros import carrega_parametros

    if args.etapa == "fluxograma":
        texto = ("# Fluxograma dos programas da Parte 1\n\nGerado por `python -m abssm parte1 fluxograma` a partir "
                 "da lista de etapas (`src/abssm/parte1/etapas.py`).\n`python -m abssm parte1 tudo` roda as etapas "
                 "na ordem em que aparecem; a simulação e a comparação com os resultados guardados só rodam com "
                 "`--simular` ou `--fonte simulacao`.\n\n```mermaid\n" + etapas.fluxograma_mermaid() + "```\n")
        print("gravado:", grava_texto(args.saida, texto))
        return
    parametros = carrega_parametros(args.perfil, args.config)
    resultados, figuras, tabelas = _pastas_padrao(args.perfil)
    docs = Path(args.docs) if args.docs else (Path("docs") if args.perfil == "completo" else None)
    contexto = etapas.Contexto(
        parametros=parametros, pasta_resultados=Path(args.resultados) if args.resultados else resultados,
        pasta_figuras=Path(args.figuras) if args.figuras else figuras,
        pasta_tabelas=Path(args.tabelas) if args.tabelas else tabelas, n_processos=args.processos,
        do_zero=args.do_zero, fonte=args.fonte or parametros.repeticoes.fonte_dos_resultados, simular=args.simular,
        pasta_docs=docs,
        argumentos=dict(etapa=args.etapa, perfil=args.perfil, config=args.config, resultados=args.resultados,
                        figuras=args.figuras, tabelas=args.tabelas, docs=args.docs, fonte=args.fonte,
                        simular=args.simular, processos=args.processos, do_zero=args.do_zero),
        linha_de_comando=tuple(args.linha_de_comando))
    if args.etapa == "tudo":
        etapas.roda_tudo(contexto)
    else:
        etapas.etapa_por_nome(args.etapa).funcao(contexto)


def _argumentos_parte3(subcomandos):
    from abssm.parte3.etapas import ETAPAS
    from abssm.parte3.parametros import PERFIS

    parte3 = subcomandos.add_parser("parte3", help="Capítulo 3: dimensionamento do experimento")
    etapas = parte3.add_subparsers(dest="etapa", required=True)
    comuns = argparse.ArgumentParser(add_help=False)
    comuns.add_argument("--perfil", choices=PERFIS, default="rapido",
                        help="rapido: poucas réplicas, só testa o encadeamento; completo: réplicas do capítulo")
    comuns.add_argument("--config", default=None, help="arquivo de configuração (padrão: configs/parte3.toml)")
    comuns.add_argument("--config-fluxogramas", default=None,
                        help="fluxogramas: arquivo com os textos das Figuras 3.1 e 3.5 "
                             "(padrão: configs/parte3_fluxogramas.toml)")
    comuns.add_argument("--resultados", default=None, help="pasta dos resultados (padrão depende do perfil)")
    comuns.add_argument("--figuras", default=None, help="pasta das figuras (padrão depende do perfil)")
    comuns.add_argument("--tabelas", default=None, help="pasta das tabelas (padrão depende do perfil)")
    comuns.add_argument("--processos", type=int, default=os.cpu_count() or 1,
                        help="processos em paralelo; não altera os resultados")
    comuns.add_argument("--do-zero", action="store_true", help="ignora resultados parciais de execução interrompida")
    comuns.add_argument("--so-emv", action="store_true",
                        help="restricoes: refaz apenas os cenários com hiperparâmetros estimados")
    for etapa in ETAPAS:
        etapas.add_parser(etapa.nome, parents=[comuns], help=f"{etapa.programa}: {etapa.resumo}")
    etapas.add_parser("tudo", parents=[comuns], help="todas as etapas, na ordem")
    fluxo = etapas.add_parser("fluxograma", help="grava docs/fluxogramas/parte3.md a partir da lista de etapas")
    fluxo.add_argument("--saida", default="docs/fluxogramas/parte3.md")

    sugere = etapas.add_parser("sugere", help="PRG3-01: sugestão de n* e T* (imprime no terminal)")
    sugere.add_argument("--config", default=None)
    sugere.add_argument("--delta", type=float, required=True, help="MDE, na unidade da métrica")
    sugere.add_argument("--sigma", type=float, required=True, help="desvio-padrão dentro do grupo-dia")
    sugere.add_argument("--alfa", type=float, default=None, help="padrão: configs/parte3.toml")
    sugere.add_argument("--poder", type=float, default=None, help="padrão: configs/parte3.toml")
    sugere.add_argument("--efeito", choices=["constante", "variavel"], default="constante")
    sugere.add_argument("--phi", type=float, default=0.0)
    sugere.add_argument("--sig-xi", type=float, default=0.0)
    sugere.add_argument("--sig-base", type=float, nargs=3, default=None,
                        help="desvios dos choques de nível, inclinação e sazonalidade (padrão: configs/parte3.toml)")
    sugere.add_argument("--regioes", type=int, default=None, help="regiões por período (grafo)")
    sugere.add_argument("--alvo", choices=["tau", "direto", "global"], default="tau")
    sugere.add_argument("--kappa-min", type=float, default=1.0)
    sugere.add_argument("--rho-max", type=float, default=0.0)
    sugere.add_argument("--semanas-max", type=int, default=None, help="padrão: número de durações da configuração")
    sugere.add_argument("--n-min", type=int, default=None)
    sugere.add_argument("--n-max", type=int, default=None, help="padrão: configs/parte3.toml")
    sugere.add_argument("--custo-dia", type=float, default=0.0, help="custo de um dia, em unidades")


def _roda_sugere(args):
    from abssm.parte3.parametros import carrega_parametros
    from abssm.parte3.sugestor import sugere, texto_da_sugestao

    par = carrega_parametros("completo", args.config)
    modelo, teste, otim = par.modelo, par.teste, par.otimizacao
    linhas, otimo = sugere(
        delta=args.delta, desvio_erro=args.sigma, alfa=teste.alfa if args.alfa is None else args.alfa,
        poder=teste.poder if args.poder is None else args.poder, efeito=args.efeito, phi=args.phi,
        desvio_choque_efeito=args.sig_xi, desvios_base=args.sig_base or modelo.desvios_base, regioes=args.regioes,
        alvo=args.alvo, kappa_min=args.kappa_min, rho_max=args.rho_max,
        semanas_max=args.semanas_max or len(otim.duracoes), n_min=args.n_min or None,
        n_max=otim.n_max if args.n_max is None else args.n_max, custo_periodo=args.custo_dia,
        fracao_tratada=modelo.fracao_tratada, periodo_sazonal=modelo.periodo_sazonal,
        variancia_inicial=modelo.variancia_inicial_difusa, n_min_sem_regioes=otim.n_min,
        passo_sem_regioes=otim.passo)
    print(texto_da_sugestao(linhas, otimo))


def _roda_parte3(args):
    from abssm.parte3 import etapas
    from abssm.parte3.parametros import carrega_parametros

    if args.etapa == "sugere":
        _roda_sugere(args)
        return
    if args.etapa == "fluxograma":
        texto = ("# Fluxograma dos programas da Parte 3\n\nGerado por `python -m abssm parte3 fluxograma` a partir "
                 "da lista de etapas (`src/abssm/parte3/etapas.py`).\nAs etapas rodam na ordem em que aparecem; "
                 "`python -m abssm parte3 tudo` roda todas.\n\n```mermaid\n" + etapas.fluxograma_mermaid() + "```\n")
        print("gravado:", grava_texto(args.saida, texto))
        return
    parametros = carrega_parametros(args.perfil, args.config)
    resultados, figuras, tabelas = _pastas_padrao(args.perfil)
    contexto = etapas.Contexto(
        parametros=parametros, pasta_resultados=Path(args.resultados) if args.resultados else resultados,
        pasta_figuras=Path(args.figuras) if args.figuras else figuras,
        pasta_tabelas=Path(args.tabelas) if args.tabelas else tabelas, n_processos=args.processos,
        do_zero=args.do_zero, so_emv=args.so_emv,
        config_fluxogramas=Path(args.config_fluxogramas) if args.config_fluxogramas else None,
        argumentos=dict(etapa=args.etapa, perfil=args.perfil, config=args.config,
                        config_fluxogramas=args.config_fluxogramas, resultados=args.resultados,
                        figuras=args.figuras, tabelas=args.tabelas, processos=args.processos, do_zero=args.do_zero,
                        so_emv=args.so_emv),
        linha_de_comando=tuple(args.linha_de_comando))
    if args.etapa == "tudo":
        etapas.roda_tudo(contexto)
    else:
        etapas.etapa_por_nome(args.etapa).funcao(contexto)


def principal(argumentos=None):
    """Interpreta a linha de comando e roda a etapa pedida."""
    analisador = argparse.ArgumentParser(prog="python -m abssm", description=__doc__,
                                         formatter_class=argparse.RawDescriptionHelpFormatter)
    subcomandos = analisador.add_subparsers(dest="parte", required=True)
    _argumentos_parte1(subcomandos)
    _argumentos_parte3(subcomandos)
    execucao = subcomandos.add_parser("execucao", help="grava docs/execucao.md a partir dos manifestos")
    execucao.add_argument("--resultados", nargs="*", default=["resultados", "resultados/rapido"],
                          help="pastas de resultados onde procurar manifestos")
    execucao.add_argument("--saida", default="docs/execucao.md")
    args = analisador.parse_args(argumentos)
    args.linha_de_comando = list(sys.argv[1:] if argumentos is None else argumentos)      # vai para o manifesto
    configura_console()
    try:
        if args.parte == "parte1":
            _roda_parte1(args)
        elif args.parte == "parte3":
            _roda_parte3(args)
        elif args.parte == "execucao":
            print("gravado:", grava_texto(args.saida, tabela_de_execucao(manifestos(args.resultados))))
    except (ErroDeConfiguracao, FileNotFoundError) as erro:
        print(f"erro: {erro}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    principal()
