# -*- coding: utf-8 -*-
"""preparar.py -- conferência inicial do fluxo (roda antes dos agentes).

1. se receber --contexto <arquivo>, copia o arquivo para contexto/;
2. grava o inventário determinístico do contexto (fluxo/inventario_contexto.json);
3. monta o índice de busca local (kb/.indice/indice.json);
4. grava a descrição da máquina (fluxo/ambiente.json);
5. imprime, por parte, o que o texto contém e se há código antigo em legado/ (opcional).

A única entrada obrigatória é o arquivo de contexto: a versão atual da dissertação em
.md, .txt ou .tex. Sai com código 1 se não houver nenhum.

Uso: python ferramentas/preparar.py [--parte parte3] [--contexto caminho/da/dissertacao.md]
"""
import argparse
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _comum import RAIZ, relativo, grava_json
import ambiente
import inventario_contexto
import kb_indexar

PARTES = ("parte1", "parte2", "parte3", "reais")


def codigo_antigo(parte):
    pasta = RAIZ / "legado" / parte
    return sorted(relativo(p) for p in pasta.rglob("*.py")) if pasta.exists() else []


def main():
    ap = argparse.ArgumentParser(description="Conferência inicial do fluxo.")
    ap.add_argument("--parte", choices=PARTES, default=None)
    ap.add_argument("--contexto", default=None, help="arquivo de contexto a copiar para contexto/")
    a = ap.parse_args()
    if a.contexto:
        origem = Path(a.contexto).expanduser()
        if not origem.is_file():
            sys.exit(f"arquivo de contexto não encontrado: {origem}")
        destino = RAIZ / "contexto" / origem.name
        destino.parent.mkdir(exist_ok=True)
        if origem.resolve() != destino.resolve():
            shutil.copyfile(origem, destino)
            print(f"contexto copiado para {relativo(destino)}")

    inv = inventario_contexto.inventaria("contexto")
    grava_json(RAIZ / "fluxo" / "inventario_contexto.json", inv)
    indice = kb_indexar.monta("contexto")
    grava_json(kb_indexar.ARQ_INDICE, indice)
    grava_json(RAIZ / "fluxo" / "ambiente.json", ambiente.descreve())

    r = inv["resumo"]
    problemas, avisos = [], []
    if not r["arquivos"]:
        problemas.append("nenhum arquivo de contexto em contexto/: coloque lá a versão atual da dissertação "
                         "(.md, .txt ou .tex) ou rode com --contexto <arquivo>")
    print("== Contexto ==")
    for arq in inv["arquivos"]:
        print(f"  {arq}")
    print(f"  {r['figuras']} figuras | {r['tabelas']} tabelas | {r['equacoes']} equações numeradas | {r['secoes']} seções")
    print("== Por parte ==")
    for parte in PARTES:
        if a.parte and parte != a.parte:
            continue
        c = r["por_parte"][parte]
        cod = codigo_antigo(parte)
        print(f"  {parte}: {c['figuras']} figuras, {c['tabelas']} tabelas, {c['equacoes']} equações, "
              f"{c['pistas']} pistas de implementação | código antigo: "
              + (f"{len(cod)} arquivo(s) em legado/{parte}/" if cod else "nenhum (os programas serão inferidos do texto)"))
        if parte != "reais" and r["arquivos"] and not (c["figuras"] or c["tabelas"] or c["equacoes"]):
            avisos.append(f"{parte}: nada no texto com os prefixos {inv['partes'][parte]}; confira kb/partes.json")
    if (a.parte in (None, "reais")) and not (RAIZ / "fluxo" / "esquema_dados_reais.md").is_file():
        avisos.append("fluxo/esquema_dados_reais.md ausente: rode ferramentas/esquema_dados.py antes da parte 'reais'")
    print("== Índice de busca ==")
    print(f"  {indice['n']} trechos em {relativo(kb_indexar.ARQ_INDICE)}")
    for x in avisos:
        print("AVISO:", x)
    for x in problemas:
        print("PROBLEMA:", x)
    sys.exit(1 if problemas else 0)


if __name__ == "__main__":
    main()
