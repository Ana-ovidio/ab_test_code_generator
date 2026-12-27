# -*- coding: utf-8 -*-
"""kb_buscar.py -- busca no índice local (BM25), com a origem exata de cada trecho.

Exemplos:
  python ferramentas/kb_buscar.py "variância do efeito com efeito variável piso"
  python ferramentas/kb_buscar.py "exposição grafo normalizado por linha" --fonte tese -k 3
  python ferramentas/kb_buscar.py --rotulo eq:dim_mde          # trecho que define o rótulo
  python ferramentas/kb_buscar.py --citado eq:dim_mde          # trechos que citam o rótulo
  python ferramentas/kb_buscar.py "filtro de Kalman forma de Joseph" --fonte legado --json

Fontes: kb (base consolidada), tese (.tex da dissertação), legado (código antigo),
codigo (src/ e tests/). Um trecho só é devolvido se contiver a maior parte dos termos da
consulta. Se nada for encontrado, a resposta é "nenhum trecho encontrado": nesse caso a
informação NÃO está na base e deve ser registrada como lacuna, não inventada.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _comum import ARQ_INDICE, termos, le_json

K1, B = 1.5, 0.75


def carrega():
    if not ARQ_INDICE.exists():
        sys.exit("índice ausente: rode primeiro  python ferramentas/kb_indexar.py")
    return le_json(ARQ_INDICE)


COBERTURA_MIN = 0.6     # fração dos termos da consulta que o trecho precisa conter


def pontua(indice, consulta, fonte=None):
    """Lista de (pontuação, trecho, termos presentes, termos ausentes), da melhor para a pior.

    Um trecho só entra se contiver ao menos COBERTURA_MIN dos termos distintos da consulta:
    coincidência em uma palavra solta não conta como resultado.
    """
    q = list(dict.fromkeys(termos(consulta)))
    saida = []
    for t in indice["trechos"]:
        if fonte and t["fonte"] != fonte:
            continue
        s, presentes = 0.0, []
        for termo in q:
            f = t["tf"].get(termo, 0)
            if f:
                presentes.append(termo)
                s += indice["idf"].get(termo, 0.0) * f * (K1 + 1) / (
                    f + K1 * (1 - B + B * t["tam"] / (indice["tam_medio"] or 1)))
        cobertura = len(presentes) / len(q) if q else 0.0
        if s > 0 and cobertura >= COBERTURA_MIN:
            saida.append((s * cobertura ** 2, t, presentes, [x for x in q if x not in presentes]))
    return sorted(saida, key=lambda x: -x[0])


def por_rotulo(indice, rotulo, citado=False):
    achados = []
    for t in indice["trechos"]:
        if not citado and rotulo in t.get("rotulos", []):
            achados.append((1.0, t, [], []))
        if citado and re.search(r"\\(?:eq)?ref\{" + re.escape(rotulo) + r"\}", t["texto"]):
            achados.append((1.0, t, [], []))
    return achados


def formata(pontos, k, max_chars):
    if not pontos:
        return "nenhum trecho encontrado (a informação não está na base: registre como lacuna)"
    linhas = []
    for s, t, presentes, ausentes in pontos[:k]:
        texto = t["texto"] if len(t["texto"]) <= max_chars else t["texto"][:max_chars] + "\n[... trecho cortado; leia o arquivo nas linhas indicadas]"
        rot = f" | rótulos: {', '.join(t['rotulos'])}" if t.get("rotulos") else ""
        aus = f" | termos ausentes neste trecho: {', '.join(ausentes)}" if ausentes else ""
        linhas.append(f"=== [{t['id']}] {t['fonte']} | {t['arquivo']}:{t['linha_ini']}-{t['linha_fim']} | "
                      f"{t['titulo']} | pontuação {s:.2f}{rot}{aus}\n{texto}\n")
    return "\n".join(linhas)


def main():
    ap = argparse.ArgumentParser(description="Busca na base local da dissertação.")
    ap.add_argument("consulta", nargs="?", default="")
    ap.add_argument("-k", type=int, default=5, help="número de trechos devolvidos")
    ap.add_argument("--fonte", choices=["kb", "tese", "legado", "codigo"])
    ap.add_argument("--rotulo", help="devolve o trecho do .tex que define este \\label")
    ap.add_argument("--citado", help="devolve os trechos do .tex que citam este \\label")
    ap.add_argument("--max-chars", type=int, default=2800)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    indice = carrega()
    if a.rotulo or a.citado:
        pontos = por_rotulo(indice, a.rotulo or a.citado, citado=bool(a.citado))
    elif a.consulta.strip():
        pontos = pontua(indice, a.consulta, a.fonte)
    else:
        ap.error("informe uma consulta, --rotulo ou --citado")
    if a.json:
        print(json.dumps([dict(pontuacao=round(s, 3), termos_ausentes=aus, **{c: t[c] for c in
                          ("id", "fonte", "arquivo", "linha_ini", "linha_fim", "titulo", "rotulos", "texto")})
                          for s, t, _, aus in pontos[:a.k]], ensure_ascii=False, indent=1))
    else:
        print(formata(pontos, a.k, a.max_chars))


if __name__ == "__main__":
    main()
