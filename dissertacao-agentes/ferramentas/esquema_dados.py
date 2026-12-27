# -*- coding: utf-8 -*-
"""esquema_dados.py -- descreve o FORMATO dos dados reais sem expor nenhum valor.

Os dados reais ficam em dados/reais/ e os agentes não podem lê-los. Este programa, rodado
pela autora, grava em fluxo/esquema_dados_reais.md apenas: nome de cada arquivo, número de
linhas, nome das colunas, tipo inferido e fração de células vazias. Nenhum valor é copiado.
Confira o arquivo gerado antes de liberar o fluxo: os próprios nomes das colunas podem
precisar de troca por nomes genéricos.

Uso: python ferramentas/esquema_dados.py [--pasta dados/reais] [--amostra 5000]
"""
import argparse
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _comum import RAIZ, relativo


def tipo_de(valores):
    achou = dict(inteiro=0, real=0, data=0, texto=0)
    for v in valores:
        v = v.strip()
        if not v:
            continue
        try:
            int(v)
            achou["inteiro"] += 1
            continue
        except ValueError:
            pass
        try:
            float(v.replace(",", "."))
            achou["real"] += 1
            continue
        except ValueError:
            pass
        if len(v) >= 8 and v[:4].isdigit() and v[4] in "-/" or (len(v) >= 8 and v[2] in "-/" and v[5] in "-/"):
            achou["data"] += 1
        else:
            achou["texto"] += 1
    if not sum(achou.values()):
        return "vazio"
    if achou["texto"]:
        return "texto"
    if achou["data"]:
        return "data"
    return "real" if achou["real"] else "inteiro"


def descreve_csv(caminho, amostra):
    with open(caminho, newline="", encoding="utf-8", errors="replace") as f:
        try:
            dialeto = csv.Sniffer().sniff(f.read(20000), delimiters=",;\t|")
        except csv.Error:
            dialeto = csv.excel
        f.seek(0)
        leitor = csv.reader(f, dialeto)
        cab = next(leitor, [])
        colunas = [[] for _ in cab]
        n = 0
        for linha in leitor:
            n += 1
            if n <= amostra:
                for i, v in enumerate(linha[:len(cab)]):
                    colunas[i].append(v)
    L = [f"### {caminho.name}", "", f"- linhas de dados: {n}", f"- separador: `{dialeto.delimiter!r}`", "",
         "| Coluna | Tipo inferido | Vazias na amostra |", "|---|---|---|"]
    for nome, vals in zip(cab, colunas):
        vazias = sum(1 for v in vals if not v.strip()) / len(vals) if vals else 0
        L.append(f"| `{nome}` | {tipo_de(vals)} | {vazias:.0%} |")
    return L


def descreve_parquet(caminho):
    try:
        import pyarrow.parquet as pq
    except ImportError:
        return [f"### {caminho.name}", "", "- formato Parquet: instale `pyarrow` para listar as colunas."]
    arq = pq.ParquetFile(caminho)
    L = [f"### {caminho.name}", "", f"- linhas de dados: {arq.metadata.num_rows}", "",
         "| Coluna | Tipo |", "|---|---|"]
    return L + [f"| `{c.name}` | {c.type} |" for c in arq.schema_arrow]


def main():
    ap = argparse.ArgumentParser(description="Descreve o formato dos dados reais sem expor valores.")
    ap.add_argument("--pasta", default="dados/reais")
    ap.add_argument("--amostra", type=int, default=5000, help="linhas usadas para inferir o tipo")
    ap.add_argument("--saida", default="fluxo/esquema_dados_reais.md")
    a = ap.parse_args()
    pasta = RAIZ / a.pasta
    L = ["# Esquema dos dados reais (sem valores)", "",
         "Gerado por `ferramentas/esquema_dados.py`. Contém apenas nomes de colunas, tipos e contagens.",
         "Complete à mão, abaixo de cada arquivo, o significado de cada coluna e a unidade.", ""]
    arqs = sorted(p for p in pasta.rglob("*") if p.suffix.lower() in (".csv", ".tsv", ".txt", ".parquet")) if pasta.exists() else []
    if not arqs:
        sys.exit(f"nenhum arquivo .csv/.tsv/.parquet em {a.pasta}/")
    for p in arqs:
        L += (descreve_parquet(p) if p.suffix.lower() == ".parquet" else descreve_csv(p, a.amostra)) + [""]
    saida = RAIZ / a.saida
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text("\n".join(L), encoding="utf-8")
    print(f"esquema gravado em {relativo(saida)} ({len(arqs)} arquivos). Confira antes de liberar o fluxo.")


if __name__ == "__main__":
    main()
