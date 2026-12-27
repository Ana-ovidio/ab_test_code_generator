# -*- coding: utf-8 -*-
"""inventario_contexto.py -- inventário determinístico dos arquivos de contexto.

Percorre a pasta contexto/ e grava fluxo/inventario_contexto.json com o que o texto da
dissertação contém, com arquivo e linha: seções, figuras, tabelas, equações numeradas,
enunciados, pistas de implementação e nomes de programas citados.

  .md e .txt   texto exportado (legendas "Figura N.M: ...", equações "(N.M)")  -> inventario_md
  .tex         fonte LaTeX (\\includegraphics, \\label, ambientes de tabela)    -> inventario_tex

Cada item recebe a parte do fluxo a que pertence, pelos prefixos de kb/partes.json
(Figura 3.4 -> prefixo 3 -> parte3). É o ponto de partida do agente matemático: ele só pode
afirmar que uma figura, tabela ou equação existe se ela estiver neste inventário, e precisa
dar destino a todas as figuras e tabelas da sua parte.

Uso: python ferramentas/inventario_contexto.py [--contexto contexto]
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _comum import RAIZ, relativo, grava_json, le_json
import inventario_md
import inventario_tex

CHAVES = ("secoes", "figuras", "tabelas", "equacoes", "enunciados", "pistas", "citados")
PARTES = ("parte1", "parte2", "parte3", "reais")


def le_partes():
    arq = RAIZ / "kb" / "partes.json"
    dados = le_json(arq) if arq.is_file() else {}
    return {p: [str(x) for x in dados.get(p, {}).get("prefixos", [])] for p in PARTES}


def parte_de(prefixo, partes):
    for parte, prefixos in partes.items():
        if prefixo is not None and str(prefixo) in prefixos:
            return parte
    return None


def inventaria(pasta="contexto"):
    pasta = Path(pasta)
    if not pasta.is_absolute():
        pasta = RAIZ / pasta
    partes = le_partes()
    total = {k: [] for k in CHAVES}
    arqs = sorted(p for p in pasta.rglob("*") if p.suffix.lower() in (".md", ".txt", ".tex")
                  and p.name.upper() != "LEIAME.MD") if pasta.exists() else []
    for p in arqs:
        if p.suffix.lower() == ".tex":
            bruto = inventario_tex.inventaria_arquivo(p, pasta)
            parcial = dict(
                figuras=[dict(f, numero=None, prefixo=None) for f in bruto["figuras"]],
                tabelas=[dict(t, numero=None, prefixo=None) for t in bruto["tabelas"]],
                equacoes=[dict(arquivo=r["arquivo"], linha=r["linha"], numero=None, rotulo=r["rotulo"], prefixo=None)
                          for r in bruto["rotulos"] if r["ambiente"] in inventario_tex.AMB_MAT],
                enunciados=[], secoes=[], pistas=[],
                citados=[dict(c, prefixo=None) for c in bruto["citados"]])
            parcial["rotulos"] = bruto["rotulos"]
        else:
            parcial = inventario_md.inventaria_md(p)
        for k in CHAVES:
            for item in parcial.get(k, []):
                item["parte"] = parte_de(item.get("prefixo"), partes)
            total[k] += parcial.get(k, [])
    por_parte = {parte: dict(figuras=sum(1 for f in total["figuras"] if f["parte"] == parte),
                             tabelas=sum(1 for t in total["tabelas"] if t["parte"] == parte),
                             equacoes=sum(1 for e in total["equacoes"] if e["parte"] == parte),
                             pistas=sum(1 for e in total["pistas"] if e["parte"] == parte))
                 for parte in PARTES}
    return dict(pasta=relativo(pasta), arquivos=[relativo(p) for p in arqs], partes=partes,
                resumo=dict(arquivos=len(arqs), figuras=len(total["figuras"]), tabelas=len(total["tabelas"]),
                            equacoes=len(total["equacoes"]), secoes=len(total["secoes"]), por_parte=por_parte),
                **total)


def main():
    ap = argparse.ArgumentParser(description="Inventário determinístico dos arquivos de contexto.")
    ap.add_argument("--contexto", default="contexto")
    ap.add_argument("--saida", default="fluxo/inventario_contexto.json")
    a = ap.parse_args()
    inv = inventaria(a.contexto)
    saida = Path(a.saida) if Path(a.saida).is_absolute() else RAIZ / a.saida
    grava_json(saida, inv)
    r = inv["resumo"]
    print(f"inventário gravado em {relativo(saida)}: {r['arquivos']} arquivo(s) de contexto, {r['figuras']} figuras, "
          f"{r['tabelas']} tabelas, {r['equacoes']} equações numeradas, {r['secoes']} seções")
    for parte, c in r["por_parte"].items():
        print(f"  {parte}: {c['figuras']} figuras, {c['tabelas']} tabelas, {c['equacoes']} equações, "
              f"{c['pistas']} pistas de implementação")
    if not r["arquivos"]:
        print(f"AVISO: nenhum arquivo .md, .txt ou .tex em {inv['pasta']}/.")
        sys.exit(1)


if __name__ == "__main__":
    main()
