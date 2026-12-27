"""Refaz os dados de parte3_fluxo_de_chamadas.html a partir do código-fonte do pacote abssm.

Uso, a partir de ab_test_code_generator/:
    python3 actions/gera_fluxo_de_chamadas.py [pasta src] [arquivo html]

Lê os arquivos .py por análise estática (módulo ast), sem executar nem importar o pacote, monta o grafo de
chamadas e troca o bloco entre /*DADOS-INICIO*/ e /*DADOS-FIM*/ da página. O desenho da página não muda.
"""
import ast
import datetime
import json
import re
import sys
from pathlib import Path

aqui = Path(__file__).resolve().parent
raiz = Path(sys.argv[1]) if len(sys.argv) > 1 else aqui.parent / "dissertacao-agentes" / "src"
pagina = Path(sys.argv[2]) if len(sys.argv) > 2 else aqui / "parte3_fluxo_de_chamadas.html"
mods = {}
for arq in sorted(raiz.rglob("*.py")):
    nome = ".".join(arq.relative_to(raiz).with_suffix("").parts)
    if nome.endswith(".__init__"):
        nome = nome[:-9]
    mods[nome] = (arq, ast.parse(arq.read_text()))

funcs = {}        # id -> info
metodos = {}      # nome do metodo -> [ids]
for mod, (arq, arv) in mods.items():
    for no in arv.body:
        if isinstance(no, (ast.FunctionDef,)):
            funcs[f"{mod}.{no.name}"] = dict(mod=mod, nome=no.name, linha=no.lineno, fim=no.end_lineno,
                                             doc=(ast.get_docstring(no) or "").split("\n")[0], no=no, tipo="funcao")
        elif isinstance(no, ast.ClassDef):
            funcs[f"{mod}.{no.name}"] = dict(mod=mod, nome=no.name, linha=no.lineno, fim=no.end_lineno,
                                             doc=(ast.get_docstring(no) or "").split("\n")[0], no=None, tipo="classe")
            for m in no.body:
                if isinstance(m, ast.FunctionDef):
                    i = f"{mod}.{no.name}.{m.name}"
                    funcs[i] = dict(mod=mod, nome=f"{no.name}.{m.name}", linha=m.lineno, fim=m.end_lineno,
                                    doc=(ast.get_docstring(m) or "").split("\n")[0], no=m, tipo="metodo")
                    metodos.setdefault(m.name, []).append(i)

def nomes_do_modulo(mod, arv):
    """nome local -> ('func', id) | ('mod', modulo)."""
    t = {}
    for no in ast.walk(arv):
        if isinstance(no, ast.ImportFrom) and no.module and no.module.startswith("abssm"):
            for a in no.names:
                alvo = f"{no.module}.{a.name}"
                loc = a.asname or a.name
                if alvo in mods: t[loc] = ("mod", alvo)
                elif alvo in funcs: t[loc] = ("func", alvo)
        elif isinstance(no, ast.Import):
            for a in no.names:
                if a.name in mods and a.asname: t[a.asname] = ("mod", a.name)
    for i, f in funcs.items():
        if f["mod"] == mod and f["tipo"] != "metodo":
            t.setdefault(f["nome"], ("func", i))
    return t

arestas = {}
imports = {}
for mod, (arq, arv) in mods.items():
    t = nomes_do_modulo(mod, arv)
    imports[mod] = sorted({v[1] if v[0] == "mod" else funcs[v[1]]["mod"] for v in t.values()} - {mod})
    for i, f in funcs.items():
        if f["mod"] != mod or f["no"] is None: continue
        vistos, lista = set(), []
        chamados = set()
        for no in ast.walk(f["no"]):
            if isinstance(no, ast.Call): chamados.add(id(no.func))
        # percorre em ordem de aparição
        nos = sorted([n for n in ast.walk(f["no"]) if isinstance(n, (ast.Name, ast.Attribute))],
                     key=lambda n: (n.lineno, n.col_offset))
        for no in nos:
            alvo, modo = None, "chama" if id(no) in chamados else "passa"
            if isinstance(no, ast.Name) and no.id in t and t[no.id][0] == "func":
                alvo = t[no.id][1]
            elif isinstance(no, ast.Attribute):
                v = no.value
                if isinstance(v, ast.Name) and v.id in t and t[v.id][0] == "mod":
                    c = f"{t[v.id][1]}.{no.attr}"
                    if c in funcs: alvo = c
                elif modo == "chama" and no.attr in metodos and len(metodos[no.attr]) == 1 \
                        and not (isinstance(v, ast.Name) and v.id in ("np", "json", "math", "os", "sys", "plt")):
                    alvo, modo = metodos[no.attr][0], "metodo"
            if alvo and alvo != i and alvo not in vistos:
                vistos.add(alvo); lista.append(dict(para=alvo, modo=modo, linha=no.lineno))
        arestas[i] = lista

# uma classe "usa" os métodos especiais que a criação e o bloco with disparam
for i, f in funcs.items():
    if f["tipo"] == "classe":
        arestas[i] = [dict(para=f"{i}.{m}", modo="metodo", linha=funcs[f"{i}.{m}"]["linha"])
                      for m in ("__init__", "__enter__", "__call__", "__exit__") if f"{i}.{m}" in funcs]

dados = dict(funcoes={i: {k: v for k, v in f.items() if k != "no"} for i, f in funcs.items()},
             arestas=arestas, imports=imports,
             linhas={m: len(a.read_text().splitlines()) for m, (a, _) in mods.items()},
             docs={m: (ast.get_docstring(arv) or "").split("\n")[0] for m, (a, arv) in mods.items()},
             gerado=datetime.date.today().strftime("%d/%m/%Y"))
texto_json = json.dumps(dados, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
html = pagina.read_text()
padrao = re.compile(r"/\*DADOS-INICIO\*/.*?/\*DADOS-FIM\*/", re.S)
if not padrao.search(html):
    sys.exit(f"marcadores de dados não encontrados em {pagina}")
pagina.write_text(padrao.sub(lambda _: "/*DADOS-INICIO*/" + texto_json + "/*DADOS-FIM*/", html, count=1))
print(f"{len(funcs)} funções, classes e métodos; {sum(len(v) for v in arestas.values())} ligações; gravado em {pagina}")
