# -*- coding: utf-8 -*-
"""inventario_tex.py -- inventário determinístico do que o texto da dissertação usa.

Percorre os .tex e lista, com arquivo e linha, sem interpretar nada:
  figuras   cada \\includegraphics, com rótulo, início da legenda e se o arquivo existe em disco
  tabelas   cada ambiente table/longtable, com rótulo, legenda, \\input usado e nº de células numéricas
  entradas  cada \\input / \\include (estrutura do documento e tabelas geradas por código)
  rotulos   cada \\label, com o ambiente em que aparece
  numeros   números escritos no texto corrido (candidatos a "número gerado por código")
  citados   nomes de arquivos de código ou dados mencionados no texto (.py, .json, .csv ...)

O resultado (fluxo/inventario_tex.json) é o ponto de partida do agente matemático: ele só
pode afirmar que uma figura, tabela ou número existe no texto se estiver neste inventário.

Uso: python ferramentas/inventario_tex.py [--tese tese] [--saida fluxo/inventario_tex.json]
"""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _comum import RAIZ, relativo, le_texto, grava_json, tira_comentarios_tex

RE_FIG = re.compile(r"\\includegraphics\s*(?:\[[^\]]*\])?\s*\{([^}]+)\}")
RE_ENTRADA = re.compile(r"\\(input|include|subfile)\s*\{([^}]+)\}")
RE_ROTULO = re.compile(r"\\label\{([^}]+)\}")
RE_BEGIN = re.compile(r"\\begin\{([a-zA-Z*]+)\}")
RE_END = re.compile(r"\\end\{([a-zA-Z*]+)\}")
RE_NUM = re.compile(r"(?<![\w.,{}\\])\d+(?:(?:\{,\}|,|\.)\d+)+(?:\\?%)?|(?<![\w.,{}\\])\d+\\?%")
RE_ARQ = re.compile(r"[\w./\\-]*\w\.(?:py|json|csv|parquet|yaml|yml|ipynb|sh)\b")
EXT_FIG = ("", ".pdf", ".png", ".jpg", ".jpeg", ".eps")
AMB_TABELA = {"table", "table*", "longtable", "sidewaystable"}
AMB_FIGURA = {"figure", "figure*", "sidewaysfigure"}
AMB_MAT = {"equation", "equation*", "align", "align*", "gather", "gather*", "multline", "multline*",
           "eqnarray", "eqnarray*", "displaymath", "math"}


def legenda(texto):
    """Primeiros caracteres da \\caption de um bloco, sem quebrar em chaves internas."""
    m = re.search(r"\\caption\s*(?:\[[^\]]*\])?\s*\{", texto)
    if not m:
        return ""
    nivel, i = 1, m.end()
    while i < len(texto) and nivel:
        nivel += {"{": 1, "}": -1}.get(texto[i], 0)
        i += 1
    return " ".join(texto[m.end():i - 1].split())[:200]


def acha_figura(nome, pasta_tex, pasta_tese):
    for base in (pasta_tese, pasta_tex):
        for ext in EXT_FIG:
            p = (base / (nome + ext))
            if p.is_file():
                return relativo(p)
    return None


def sem_matematica(linha):
    """Apaga trechos entre $...$ e \\( ... \\) para contar só números do texto corrido."""
    linha = re.sub(r"\$\$.*?\$\$", " ", linha)
    linha = re.sub(r"(?<!\\)\$.*?(?<!\\)\$", lambda m: " " + " ".join(RE_NUM.findall(m.group(0))) + " ", linha)
    return linha


def inventaria_arquivo(caminho, pasta_tese):
    linhas = [tira_comentarios_tex(l) for l in le_texto(caminho).split("\n")]
    arq = relativo(caminho)
    figuras, tabelas, entradas, rotulos, numeros, citados = [], [], [], [], [], []
    pilha = []                       # ambientes abertos: (nome, linha de abertura)
    secao = ""
    for n, linha in enumerate(linhas, 1):
        m = re.search(r"\\(chapter|section|subsection|subsubsection)\*?\s*(?:\[[^\]]*\])?\s*\{(.*)", linha)
        if m:
            secao = f"{m.group(1)}: {m.group(2).rsplit('}', 1)[0][:80]}"
        for m in RE_BEGIN.finditer(linha):
            pilha.append((m.group(1), n))
        ambientes = [p[0] for p in pilha]
        for m in RE_ENTRADA.finditer(linha):
            entradas.append(dict(arquivo=arq, linha=n, comando=m.group(1), alvo=m.group(2).strip(),
                                 dentro_de_tabela=bool(set(ambientes) & AMB_TABELA)))
        for m in RE_ROTULO.finditer(linha):
            rotulos.append(dict(arquivo=arq, linha=n, rotulo=m.group(1),
                                ambiente=ambientes[-1] if ambientes else "texto", secao=secao))
        for m in RE_FIG.finditer(linha):
            nome = m.group(1).strip()
            abertura = next((p[1] for p in reversed(pilha) if p[0] in AMB_FIGURA), n)
            fim = next((j for j in range(n, min(len(linhas), n + 60) + 1)
                        if re.search(r"\\end\{(?:figure|figure\*|sidewaysfigure)\}", linhas[j - 1])), n)
            bloco = "\n".join(linhas[abertura - 1:fim])
            figuras.append(dict(arquivo=arq, linha=n, grafico=nome, secao=secao,
                                rotulo=(RE_ROTULO.findall(bloco) or [None])[0], legenda=legenda(bloco),
                                em_disco=acha_figura(nome, Path(caminho).parent, pasta_tese)))
        if not (set(ambientes) & (AMB_MAT | AMB_TABELA | AMB_FIGURA | {"tabular", "tabularx", "tabular*", "tikzpicture"})):
            for m in RE_NUM.finditer(sem_matematica(linha)):
                ini = max(0, m.start() - 45)
                numeros.append(dict(arquivo=arq, linha=n, numero=m.group(0), secao=secao,
                                    contexto=" ".join(sem_matematica(linha)[ini:m.end() + 25].split())))
        for m in RE_ARQ.finditer(linha):
            if not RE_FIG.search(linha):
                citados.append(dict(arquivo=arq, linha=n, nome=m.group(0)))
        for m in RE_END.finditer(linha):
            for i in range(len(pilha) - 1, -1, -1):
                if pilha[i][0] == m.group(1):
                    nome, abertura = pilha.pop(i)
                    if nome in AMB_TABELA:
                        bloco = "\n".join(linhas[abertura - 1:n])
                        tabelas.append(dict(
                            arquivo=arq, linha=abertura, linha_fim=n, secao=secao,
                            rotulo=(RE_ROTULO.findall(bloco) or [None])[0], legenda=legenda(bloco),
                            entradas=[e.group(2).strip() for e in RE_ENTRADA.finditer(bloco)],
                            celulas_numericas=len(re.findall(r"(?<![\w{])-?\d+(?:(?:\{,\}|,|\.)\d+)?(?:\\?%)?(?=\s*(?:&|\\\\|\())", bloco))))
                    break
    return dict(figuras=figuras, tabelas=tabelas, entradas=entradas, rotulos=rotulos,
                numeros=numeros, citados=citados)


def inventaria(pasta_tese):
    pasta_tese = Path(pasta_tese)
    if not pasta_tese.is_absolute():
        pasta_tese = RAIZ / pasta_tese
    total = dict(figuras=[], tabelas=[], entradas=[], rotulos=[], numeros=[], citados=[])
    arqs = sorted(p for p in pasta_tese.rglob("*.tex")) if pasta_tese.exists() else []
    for p in arqs:
        parcial = inventaria_arquivo(p, pasta_tese)
        for k in total:
            total[k] += parcial[k]
    repetidos = sorted({r["rotulo"] for r in total["rotulos"]
                        if sum(1 for x in total["rotulos"] if x["rotulo"] == r["rotulo"]) > 1})
    return dict(pasta=relativo(pasta_tese), arquivos_tex=[relativo(p) for p in arqs],
                resumo=dict(arquivos=len(arqs), figuras=len(total["figuras"]),
                            figuras_sem_arquivo=sum(1 for f in total["figuras"] if not f["em_disco"]),
                            tabelas=len(total["tabelas"]), rotulos=len(total["rotulos"]),
                            rotulos_repetidos=repetidos, numeros_no_texto=len(total["numeros"])),
                **total)


def main():
    ap = argparse.ArgumentParser(description="Inventário de figuras, tabelas, rótulos e números dos .tex.")
    ap.add_argument("--tese", default="tese")
    ap.add_argument("--saida", default="fluxo/inventario_tex.json")
    a = ap.parse_args()
    inv = inventaria(a.tese)
    saida = Path(a.saida) if Path(a.saida).is_absolute() else RAIZ / a.saida
    grava_json(saida, inv)
    r = inv["resumo"]
    print(f"inventário gravado em {relativo(saida)}: {r['arquivos']} arquivos .tex, {r['figuras']} figuras "
          f"({r['figuras_sem_arquivo']} sem arquivo em disco), {r['tabelas']} tabelas, {r['rotulos']} rótulos, "
          f"{r['numeros_no_texto']} números no texto corrido")
    if not r["arquivos"]:
        print(f"AVISO: nenhum .tex em {inv['pasta']}/ -- copie o projeto do Overleaf para essa pasta.")
        sys.exit(1)


if __name__ == "__main__":
    main()
