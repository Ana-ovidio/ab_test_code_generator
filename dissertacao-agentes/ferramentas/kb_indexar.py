# -*- coding: utf-8 -*-
"""kb_indexar.py -- monta o índice de busca local (a "RAG" do fluxo).

Lê três fontes, corta cada uma em trechos e grava kb/.indice/indice.json:
  contexto/  texto da dissertação (.md, .txt ou .tex)    -> um trecho por seção numerada (seções
                                                           longas são divididas em blocos)
  kb/        base de conhecimento consolidada (.md)      -> um trecho por título
  legado/, src/, tests/   código (.py)                   -> um trecho por função ou classe

Cada trecho guarda arquivo e linhas, para que a busca devolva sempre a origem exata. Não usa
rede nem pacotes externos. Na busca, o texto da dissertação é a fonte "tese".

Uso: python ferramentas/kb_indexar.py [--contexto contexto] [--quieto]
"""
import argparse
import ast
import math
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _comum import RAIZ, ARQ_INDICE, termos, relativo, le_texto, grava_json, tira_comentarios_tex, sem_acento
import inventario_md

TAM_MAX = 2800          # caracteres por trecho de texto
SECOES = ("part", "chapter", "section", "subsection", "subsubsection")
RE_SECAO = re.compile(r"\\(" + "|".join(SECOES) + r")\*?\s*(?:\[[^\]]*\])?\s*\{")
RE_ROTULO = re.compile(r"\\label\{([^}]+)\}")
IGNORAR = {".git", ".indice", "__pycache__", ".venv", "venv", "node_modules", ".pytest_cache"}


def arquivos(pasta, sufixo):
    pasta = Path(pasta)
    if not pasta.exists():
        return []
    return sorted(p for p in pasta.rglob("*" + sufixo)
                  if not (set(p.relative_to(pasta).parts[:-1]) & IGNORAR))


def titulo_tex(linha, pos):
    """Lê o argumento entre chaves que começa em pos (logo após a chave de abertura)."""
    nivel, i = 1, pos
    while i < len(linha) and nivel:
        nivel += {"{": 1, "}": -1}.get(linha[i], 0)
        i += 1
    return linha[pos:i - 1].strip()


def blocos_tex(linhas):
    """Agrupa linhas em blocos que não cortam ambientes (\\begin ... \\end)."""
    bloco, ini, fundo = [], 1, 0
    for n, linha in enumerate(linhas, 1):
        if not bloco:
            ini = n
        bloco.append(linha)
        limpa = tira_comentarios_tex(linha)
        fundo += len(re.findall(r"\\begin\{", limpa)) - len(re.findall(r"\\end\{", limpa))
        fundo = max(fundo, 0)
        if fundo == 0 and not linha.strip():
            yield ini, n, bloco
            bloco = []
    if bloco:
        yield ini, ini + len(bloco) - 1, bloco


def trechos_tex(caminho):
    linhas = le_texto(caminho).split("\n")
    # 1) limites de seção
    cortes = [(1, "(início do arquivo)")]
    for n, linha in enumerate(linhas, 1):
        limpa = tira_comentarios_tex(linha)
        m = RE_SECAO.search(limpa)
        if m:
            cortes.append((n, f"{m.group(1)}: {titulo_tex(limpa, m.end())}"))
    cortes.append((len(linhas) + 1, None))
    arq = relativo(caminho)
    for (ini, titulo), (fim, _) in zip(cortes, cortes[1:]):
        corpo = linhas[ini - 1:fim - 1]
        if not "".join(corpo).strip():
            continue
        # 2) seções longas: divide em blocos inteiros até TAM_MAX
        parte, p_ini, tam = [], ini, 0
        for b_ini, b_fim, bloco in blocos_tex(corpo):
            texto = "\n".join(bloco)
            if parte and tam + len(texto) > TAM_MAX:
                yield _trecho("tese", arq, p_ini, ini + b_ini - 2, titulo, "\n".join(parte))
                parte, p_ini, tam = [], ini + b_ini - 1, 0
            parte.append(texto)
            tam += len(texto)
        if parte:
            yield _trecho("tese", arq, p_ini, fim - 1, titulo, "\n".join(parte))


def trechos_contexto_md(caminho):
    """Texto da dissertação em Markdown: um trecho por seção, dividido em blocos de até TAM_MAX."""
    linhas = le_texto(caminho).split("\n")
    arq = relativo(caminho)
    secoes = inventario_md.inventaria_md(caminho)["secoes"]
    if not secoes:
        secoes = [dict(linha=1, numero=None, titulo=Path(caminho).stem)]
    limites = [s["linha"] for s in secoes[1:]] + [len(linhas) + 1]
    for s, prox in zip(secoes, limites):
        titulo = ((s["numero"] + " ") if s.get("numero") else "") + s["titulo"]
        if sem_acento(titulo.lower()).startswith("sumario"):
            continue                                  # o sumário repete todos os títulos e polui a busca
        bloco, ini, tam = [], s["linha"], 0
        for n in range(s["linha"], prox):
            linha = linhas[n - 1]
            if bloco and tam + len(linha) > TAM_MAX:
                yield _trecho("tese", arq, ini, n - 1, titulo, "\n".join(bloco))
                bloco, ini, tam = [], n, 0
            if linha.strip() or bloco:
                bloco.append(linha)
                tam += len(linha)
            else:
                ini = n + 1
        if "".join(bloco).strip():
            yield _trecho("tese", arq, ini, prox - 1, titulo, "\n".join(bloco))


def trechos_md(caminho):
    linhas = le_texto(caminho).split("\n")
    arq = relativo(caminho)
    cortes, em_codigo = [(1, Path(caminho).stem)], False
    for n, linha in enumerate(linhas, 1):
        if linha.startswith("```"):
            em_codigo = not em_codigo
        if not em_codigo and re.match(r"#{1,3} ", linha):
            cortes.append((n, linha.lstrip("# ").strip()))
    cortes.append((len(linhas) + 1, None))
    for (ini, titulo), (fim, _) in zip(cortes, cortes[1:]):
        texto = "\n".join(linhas[ini - 1:fim - 1])
        if texto.strip():
            yield _trecho("kb", arq, ini, fim - 1, titulo, texto)


def trechos_py(caminho, fonte):
    texto = le_texto(caminho)
    linhas = texto.split("\n")
    arq = relativo(caminho)
    try:
        arvore = ast.parse(texto)
    except SyntaxError:
        yield _trecho(fonte, arq, 1, len(linhas), "(arquivo com erro de sintaxe)", texto[:TAM_MAX])
        return
    nos = [n for n in arvore.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
    primeiro = min((n.lineno for n in nos), default=len(linhas) + 1)
    if primeiro > 1:
        yield _trecho(fonte, arq, 1, primeiro - 1, "(cabeçalho, importações e constantes)",
                      "\n".join(linhas[:primeiro - 1]))
    for n in nos:
        ini = min([n.lineno] + [d.lineno for d in n.decorator_list])
        yield _trecho(fonte, arq, ini, n.end_lineno, f"{type(n).__name__[:-3].lower()} {n.name}",
                      "\n".join(linhas[ini - 1:n.end_lineno]))


def _trecho(fonte, arq, ini, fim, titulo, texto):
    return dict(fonte=fonte, arquivo=arq, linha_ini=ini, linha_fim=fim, titulo=titulo,
                rotulos=RE_ROTULO.findall(texto) if fonte == "tese" else [], texto=texto.strip("\n"))


def monta(pasta_contexto="contexto"):
    trechos = []
    pasta = RAIZ / pasta_contexto
    for p in arquivos(pasta, ".md") + arquivos(pasta, ".txt"):
        if p.name.upper() != "LEIAME.MD":
            trechos += list(trechos_contexto_md(p))
    for p in arquivos(pasta, ".tex"):
        trechos += list(trechos_tex(p))
    for p in arquivos(RAIZ / "kb", ".md"):
        if p.name != "00_indice.md":          # só descreve a base e traz exemplos de consulta
            trechos += list(trechos_md(p))
    for pasta_cod, fonte in (("legado", "legado"), ("src", "codigo"), ("tests", "codigo")):
        for p in arquivos(RAIZ / pasta_cod, ".py"):
            trechos += list(trechos_py(p, fonte))
    df = Counter()
    for i, t in enumerate(trechos):
        t["id"] = f"T{i:04d}"
        cont = Counter(termos(t["titulo"] + " " + t["texto"]))
        t["tf"], t["tam"] = dict(cont), sum(cont.values())
        df.update(cont.keys())
    n = len(trechos)
    return dict(n=n, tam_medio=(sum(t["tam"] for t in trechos) / n) if n else 0.0,
                idf={k: math.log(1 + (n - v + 0.5) / (v + 0.5)) for k, v in df.items()}, trechos=trechos)


def main():
    ap = argparse.ArgumentParser(description="Monta o índice de busca local.")
    ap.add_argument("--contexto", default="contexto", help="pasta com o texto da dissertação")
    ap.add_argument("--quieto", action="store_true")
    a = ap.parse_args()
    indice = monta(a.contexto)
    grava_json(ARQ_INDICE, indice)
    if not a.quieto:
        por_fonte = Counter(t["fonte"] for t in indice["trechos"])
        print(f"índice gravado em {relativo(ARQ_INDICE)}: {indice['n']} trechos "
              + ", ".join(f"{k}={v}" for k, v in sorted(por_fonte.items())))
        if not por_fonte.get("tese"):
            print(f"AVISO: nenhum texto encontrado em {a.contexto}/ -- coloque lá o arquivo de contexto da dissertação.")


if __name__ == "__main__":
    main()
