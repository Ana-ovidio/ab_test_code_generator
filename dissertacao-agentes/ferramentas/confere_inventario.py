# -*- coding: utf-8 -*-
"""confere_inventario.py -- confere o inventário do agente matemático contra os arquivos.

O agente matemático grava fluxo/<parte>/inventario.json (contrato em kb/60_contratos.md):
os programas que o texto implica, cada figura e tabela com o seu destino, as equações e os
parâmetros. Este programa verifica, sem interpretar matemática, que nada ali foi inventado
nem esquecido:

  - toda figura ou tabela declarada existe no inventário determinístico do contexto
    (fluxo/inventario_contexto.json), no mesmo arquivo e linha, com o mesmo número;
  - toda figura e toda tabela da parte recebeu um destino (nenhuma ficou de fora);
  - toda equação citada existe no texto;
  - todo programa inferido traz a linha do texto que sustenta a inferência e a lista do que
    o texto não determina;
  - todo arquivo, linha e função citados existem de fato.

Códigos de saída: 0 inventário íntegro | 2 há erros (o agente deve corrigir e gravar de novo).

Uso: python ferramentas/confere_inventario.py parte3
"""
import argparse
import ast
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _comum import RAIZ, le_json

TIPOS = ("figura", "tabela", "numero", "dados")
SITUACOES = ("codigo_disponivel", "inferido_do_texto", "sem_calculo")
ORIGENS = ("codigo_disponivel", "inferido_do_texto")
RE_ORIGEM = re.compile(r"^(?P<arq>[^:]+):(?P<lin>\d+)")
RE_PROGRAMA = re.compile(r"^PRG[123R]-\d{2}$")


def linhas_de(arquivo):
    p = RAIZ / str(arquivo)
    if not p.is_file():
        return None
    return len(p.read_text(encoding="utf-8", errors="replace").splitlines())


def confere_origem(origem, onde, erros, contexto=None):
    """origem no formato 'caminho:linha' (texto livre depois da linha é aceito).

    Devolve True se a origem existe; com `contexto` (conjunto de arquivos), só se estiver nele.
    """
    m = RE_ORIGEM.match(str(origem or ""))
    if not m:
        erros.append(f"{onde}: origem '{origem}' fora do formato caminho:linha")
        return False
    n = linhas_de(m.group("arq"))
    if n is None:
        erros.append(f"{onde}: arquivo inexistente: {m.group('arq')}")
    elif not 1 <= int(m.group("lin")) <= n:
        erros.append(f"{onde}: linha {m.group('lin')} não existe em {m.group('arq')} ({n} linhas)")
    elif contexto is not None and m.group("arq") not in contexto:
        return False
    else:
        return True
    return False


def funcoes_de(arquivo):
    try:
        arvore = ast.parse((RAIZ / arquivo).read_text(encoding="utf-8"))
    except (OSError, SyntaxError):
        return set()
    return {n.name for n in ast.walk(arvore) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}


def confere(parte, inv, ctx):
    erros = []
    if inv.get("parte") != parte:
        erros.append(f"campo 'parte' deveria ser '{parte}'")
    lidas = list(inv.get("fontes_lidas", []))
    for f in lidas:
        if linhas_de(f) is None:
            erros.append(f"fontes_lidas: arquivo inexistente: {f}")
    arquivos_ctx = set(ctx.get("arquivos", []))
    if not arquivos_ctx & set(lidas):
        erros.append("fontes_lidas não contém nenhum arquivo de contexto: o inventário precisa partir do texto")

    # ------------------------------------------------------------------ programas
    programas = {}
    for i, p in enumerate(inv.get("programas", [])):
        onde = f"programas[{i}] ({p.get('id')})"
        if not RE_PROGRAMA.match(str(p.get("id", ""))):
            erros.append(f"{onde}: id fora do padrão PRG<1|2|3|R>-<nn>")
        if p.get("id") in programas:
            erros.append(f"{onde}: id repetido")
        programas[p.get("id")] = p
        if not str(p.get("finalidade", "")).strip():
            erros.append(f"{onde}: 'finalidade' vazia")
        if p.get("origem") not in ORIGENS:
            erros.append(f"{onde}: 'origem' deve ser um de {ORIGENS}")
        evs = p.get("evidencias", [])
        validas = [confere_origem(ev, onde + " evidencias", erros, contexto=arquivos_ctx) for ev in evs]
        if p.get("origem") == "codigo_disponivel":
            arq = (p.get("codigo") or {}).get("arquivo")
            if linhas_de(arq) is None:
                erros.append(f"{onde}: 'codigo_disponivel' exige codigo.arquivo existente (recebido: {arq})")
        if p.get("origem") == "inferido_do_texto":
            if not any(validas):
                erros.append(f"{onde}: programa inferido exige ao menos uma evidência no texto de contexto (arquivo:linha)")
            nd = p.get("nao_determinado_pelo_texto")
            if not isinstance(nd, list):
                erros.append(f"{onde}: programa inferido exige a lista 'nao_determinado_pelo_texto' (pode ser vazia)")
            else:
                for j, x in enumerate(nd):
                    if not (isinstance(x, dict) and str(x.get("item", "")).strip() and str(x.get("escolha", "")).strip()):
                        erros.append(f"{onde}: nao_determinado_pelo_texto[{j}] precisa de 'item' e 'escolha'")

    # ------------------------------------------------------------------ artefatos
    figs = {(f["arquivo"], f["linha"]): f for f in ctx.get("figuras", [])}
    tabs = {(t["arquivo"], t["linha"]): t for t in ctx.get("tabelas", [])}
    tex_lidos = {f for f in lidas if str(f).endswith(".tex")}
    declarados, ids = set(), set()
    for i, a in enumerate(inv.get("artefatos", [])):
        onde = f"artefatos[{i}] ({a.get('id')})"
        if a.get("id") in ids:
            erros.append(f"{onde}: id repetido")
        ids.add(a.get("id"))
        if a.get("tipo") not in TIPOS:
            erros.append(f"{onde}: 'tipo' deve ser um de {TIPOS}")
        if a.get("situacao") not in SITUACOES:
            erros.append(f"{onde}: 'situacao' deve ser um de {SITUACOES}")
        nt = a.get("no_texto") or {}
        chave = (nt.get("arquivo"), nt.get("linha"))
        if a.get("tipo") in ("figura", "tabela"):
            base, nome = (figs, "legenda de figura") if a["tipo"] == "figura" else (tabs, "tabela")
            if chave not in base:
                erros.append(f"{onde}: não há {nome} em {chave[0]}:{chave[1]} no inventário do contexto")
            else:
                item = base[chave]
                if item.get("numero") is not None and str(nt.get("numero")) != item["numero"]:
                    erros.append(f"{onde}: em {chave[0]}:{chave[1]} o texto traz o número {item['numero']}, não '{nt.get('numero')}'")
                if item.get("grafico") and nt.get("grafico") != item["grafico"]:
                    erros.append(f"{onde}: o texto inclui '{item['grafico']}', não '{nt.get('grafico')}'")
            declarados.add((a.get("tipo"),) + chave)
        else:
            n = linhas_de(chave[0])
            if n is None or not isinstance(chave[1], int) or not 1 <= chave[1] <= n:
                erros.append(f"{onde}: no_texto aponta para arquivo ou linha inexistente: {chave[0]}:{chave[1]}")
        sit = a.get("situacao")
        if sit == "codigo_disponivel":
            g = a.get("gerador") or {}
            if linhas_de(g.get("arquivo")) is None:
                erros.append(f"{onde}: 'codigo_disponivel' exige gerador.arquivo existente (recebido: {g.get('arquivo')})")
            elif g.get("funcao") and g["funcao"] not in funcoes_de(g["arquivo"]):
                erros.append(f"{onde}: função '{g['funcao']}' não existe em {g['arquivo']}")
            elif not g.get("funcao"):
                erros.append(f"{onde}: 'codigo_disponivel' exige gerador.funcao")
        if sit == "inferido_do_texto":
            if a.get("programa") not in programas:
                erros.append(f"{onde}: 'inferido_do_texto' exige 'programa' com um id listado em programas")
            if not any([confere_origem(ev, onde + " evidencias", erros, contexto=arquivos_ctx) for ev in a.get("evidencias", [])]):
                erros.append(f"{onde}: artefato inferido exige ao menos uma evidência no texto de contexto (arquivo:linha)")
        if sit == "sem_calculo" and not str(a.get("justificativa", "")).strip():
            erros.append(f"{onde}: 'sem_calculo' exige 'justificativa'")
    for tipo, base in (("figura", figs), ("tabela", tabs)):
        for (arq, lin), item in base.items():
            da_parte = item.get("parte") == parte or (item.get("parte") is None and arq in tex_lidos)
            if da_parte and (tipo, arq, lin) not in declarados:
                nome = item.get("numero") or item.get("grafico") or item.get("rotulo")
                erros.append(f"{tipo} do texto sem destino no inventário: {tipo.capitalize()} {nome} em {arq}:{lin}")

    # ------------------------------------------------------- equações e parâmetros
    numeros = {e["numero"] for e in ctx.get("equacoes", []) if e.get("numero")}
    rotulos = {e["rotulo"] for e in ctx.get("equacoes", []) if e.get("rotulo")}
    for i, e in enumerate(inv.get("equacoes", [])):
        onde = f"equacoes[{i}] ({e.get('numero') or e.get('rotulo')})"
        if e.get("numero") is not None and str(e["numero"]).strip("()") not in numeros:
            erros.append(f"{onde}: não há equação com esse número no inventário do contexto")
        if e.get("numero") is None and e.get("rotulo") not in rotulos:
            erros.append(f"{onde}: equação sem número nem rótulo existente no texto")
        confere_origem(e.get("origem"), onde, erros)
        if e.get("implementada_em"):
            confere_origem(e["implementada_em"], onde + " implementada_em", erros)
        if e.get("programa") and e["programa"] not in programas:
            erros.append(f"{onde}: programa '{e['programa']}' não está listado em programas")
    for i, p in enumerate(inv.get("parametros", [])):
        onde = f"parametros[{i}] ({p.get('nome')})"
        if not p.get("origem_codigo") and not p.get("origem_texto"):
            erros.append(f"{onde}: parâmetro sem origem no texto nem no código")
        for campo in ("origem_codigo", "origem_texto"):
            if p.get(campo):
                confere_origem(p[campo], f"{onde} {campo}", erros)
    return erros


def resumo(inv):
    arts = inv.get("artefatos", [])
    conta = {s: sum(1 for a in arts if a.get("situacao") == s) for s in SITUACOES}
    progs = inv.get("programas", [])
    inferidos = [p for p in progs if p.get("origem") == "inferido_do_texto"]
    escolhas = sum(len(p.get("nao_determinado_pelo_texto") or []) for p in inferidos)
    return (f"{len(progs)} programas ({len(inferidos)} inferidos do texto, com {escolhas} escolhas que o texto não "
            f"determina), {len(arts)} artefatos (" + ", ".join(f"{k}={v}" for k, v in conta.items()) + "), "
            f"{len(inv.get('equacoes', []))} equações, {len(inv.get('parametros', []))} parâmetros")


def main():
    ap = argparse.ArgumentParser(description="Confere o inventário do agente matemático.")
    ap.add_argument("parte", choices=["parte1", "parte2", "parte3", "reais"])
    a = ap.parse_args()
    arq_inv = RAIZ / "fluxo" / a.parte / "inventario.json"
    arq_ctx = RAIZ / "fluxo" / "inventario_contexto.json"
    for p in (arq_inv, arq_ctx):
        if not p.is_file():
            sys.exit(f"arquivo ausente: {p.relative_to(RAIZ).as_posix()}")
    try:
        inv = le_json(arq_inv)
    except ValueError as exc:
        print(f"JSON inválido em {arq_inv.name}: {exc}")
        sys.exit(2)
    erros = confere(a.parte, inv, le_json(arq_ctx))
    if erros:
        print(f"inventário de {a.parte} com {len(erros)} erro(s):")
        for e in erros:
            print(" -", e)
        sys.exit(2)
    print(f"inventário de {a.parte} íntegro: " + resumo(inv))


if __name__ == "__main__":
    main()
