# -*- coding: utf-8 -*-
"""consenso.py -- decide, por regra fixa, se os quatro agentes chegaram a um consenso.

O consenso não é uma opinião de nenhum agente: é calculado aqui, a partir dos quatro
pareceres da rodada, gravados em fluxo/<parte>/rodada_<NN>/:
    construtor.json   validador.json   matematico.json   revisor.json

Há consenso quando, na mesma rodada:
  1. os quatro arquivos existem e seguem o contrato (kb/60_contratos.md);
  2. os quatro vereditos são "aprovado";
  3. nenhuma pendência está "aberta" (bloqueante ou melhoria);
  4. o construtor não deixou resposta "contestada" sem tréplica;
  5. o validador executou ao menos uma verificação com resultado "ok" e nenhuma "falhou";
  6. toda evidência citada aponta para um arquivo que existe (e para uma linha que existe);
  7. toda pendência aberta na rodada anterior reaparece com um estado (nenhuma some em silêncio).

Códigos de saída: 0 consenso | 1 ainda sem consenso | 2 parecer inválido (o agente deve
reescrever) | 3 estagnado (as mesmas pendências abertas da rodada anterior: decisão humana).

Uso: python ferramentas/consenso.py parte3 1
"""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _comum import RAIZ, relativo, grava_json, le_json

AGENTES = ("construtor", "validador", "matematico", "revisor")
PARTES = ("parte1", "parte2", "parte3", "reais")
SIGLA = {"validador": "VAL", "matematico": "MAT", "revisor": "REV"}
RE_ID = re.compile(r"^P[123R]-(MAT|VAL|REV)-\d{3}$")
VEREDITOS = ("aprovado", "mudancas_necessarias")
SEVERIDADES = ("bloqueante", "melhoria")
ESTADOS = ("aberta", "resolvida", "encerrada")
RESPOSTAS = ("implementada", "contestada", "recusada")
RESULTADOS = ("ok", "falhou", "nao_executado")


def pasta_rodada(parte, rodada):
    return RAIZ / "fluxo" / parte / f"rodada_{rodada:02d}"


def confere_evidencia(ev, onde, erros):
    if not isinstance(ev, dict) or not ev.get("arquivo"):
        erros.append(f"{onde}: evidência sem campo 'arquivo'")
        return
    p = RAIZ / ev["arquivo"]
    if not p.is_file():
        erros.append(f"{onde}: evidência aponta para arquivo inexistente: {ev['arquivo']}")
        return
    if ev.get("linha") is not None:
        try:
            n = len(p.read_text(encoding="utf-8", errors="replace").splitlines())
        except OSError:
            n = 0
        if not isinstance(ev["linha"], int) or not 1 <= ev["linha"] <= n:
            erros.append(f"{onde}: linha {ev['linha']} não existe em {ev['arquivo']} ({n} linhas)")


def valida(agente, d, parte, rodada):
    """Devolve a lista de erros de contrato do parecer de um agente."""
    e = []
    if d.get("agente") != agente:
        e.append(f"campo 'agente' deveria ser '{agente}'")
    if d.get("parte") != parte:
        e.append(f"campo 'parte' deveria ser '{parte}'")
    if d.get("rodada") != rodada:
        e.append(f"campo 'rodada' deveria ser {rodada}")
    if d.get("veredito") not in VEREDITOS:
        e.append(f"'veredito' deve ser um de {VEREDITOS}")
    if not str(d.get("resumo", "")).strip():
        e.append("'resumo' vazio")
    if agente == "construtor":
        for i, r in enumerate(d.get("respostas", [])):
            onde = f"respostas[{i}]"
            if not RE_ID.match(str(r.get("id_pendencia", ""))):
                e.append(f"{onde}: id_pendencia fora do padrão P<parte>-<MAT|VAL|REV>-<nnn>")
            if r.get("resposta") not in RESPOSTAS:
                e.append(f"{onde}: 'resposta' deve ser um de {RESPOSTAS}")
            if r.get("resposta") in ("contestada", "recusada") and not str(r.get("justificativa", "")).strip():
                e.append(f"{onde}: resposta '{r.get('resposta')}' exige justificativa")
            for ev in r.get("evidencias", []):
                confere_evidencia(ev, onde, e)
        for i, a in enumerate(d.get("alteracoes", [])):
            if a.get("tipo") != "removido" and not (RAIZ / str(a.get("arquivo", ""))).is_file():
                e.append(f"alteracoes[{i}]: arquivo declarado não existe: {a.get('arquivo')}")
        return e
    vistos = set()
    for i, p in enumerate(d.get("pendencias", [])):
        onde = f"pendencias[{i}] ({p.get('id')})"
        pid = str(p.get("id", ""))
        if not RE_ID.match(pid) or f"-{SIGLA[agente]}-" not in pid:
            e.append(f"{onde}: id fora do padrão P<1|2|3|R>-{SIGLA[agente]}-<nnn>")
        if pid in vistos:
            e.append(f"{onde}: id repetido")
        vistos.add(pid)
        if p.get("severidade") not in SEVERIDADES:
            e.append(f"{onde}: 'severidade' deve ser um de {SEVERIDADES}")
        if p.get("estado") not in ESTADOS:
            e.append(f"{onde}: 'estado' deve ser um de {ESTADOS}")
        if not str(p.get("descricao", "")).strip():
            e.append(f"{onde}: descrição vazia")
        evs = p.get("evidencias", [])
        if p.get("severidade") == "bloqueante" and p.get("estado") == "aberta" and not evs:
            e.append(f"{onde}: pendência bloqueante aberta exige ao menos uma evidência (arquivo e linha)")
        for ev in evs:
            confere_evidencia(ev, onde, e)
    if agente == "validador":
        ver = d.get("verificacoes", [])
        if not ver:
            e.append("validador sem 'verificacoes': nada foi executado")
        for i, v in enumerate(ver):
            if v.get("resultado") not in RESULTADOS:
                e.append(f"verificacoes[{i}]: 'resultado' deve ser um de {RESULTADOS}")
            if v.get("resultado") != "nao_executado" and not str(v.get("comando", "")).strip():
                e.append(f"verificacoes[{i}]: falta o comando executado")
            if v.get("resultado") == "nao_executado" and not str(v.get("motivo", "")).strip():
                e.append(f"verificacoes[{i}]: 'nao_executado' exige o campo 'motivo'")
    return e


def abertas_da_rodada(pareceres):
    ab = []
    for agente in ("validador", "matematico", "revisor"):
        for p in pareceres.get(agente, {}).get("pendencias", []):
            if p.get("estado") == "aberta":
                ab.append(dict(id=p.get("id"), severidade=p.get("severidade"), agente=agente,
                               descricao=p.get("descricao", "")))
    return ab


def avalia(parte, rodada):
    pasta = pasta_rodada(parte, rodada)
    pareceres, invalidos, motivos = {}, {}, []
    for agente in AGENTES:
        arq = pasta / f"{agente}.json"
        if not arq.is_file():
            invalidos[agente] = [f"arquivo ausente: {relativo(arq)}"]
            continue
        try:
            d = le_json(arq)
        except ValueError as exc:
            invalidos[agente] = [f"JSON inválido: {exc}"]
            continue
        erros = valida(agente, d, parte, rodada)
        if erros:
            invalidos[agente] = erros
        pareceres[agente] = d
    abertas = abertas_da_rodada(pareceres)
    # uma pendência aberta na rodada anterior não pode desaparecer: precisa voltar com um estado
    anterior = pasta_rodada(parte, rodada - 1) / "consenso.json"
    abertas_antes = le_json(anterior).get("abertas", []) if rodada > 1 and anterior.is_file() else []
    for p in abertas_antes:
        ids_agora = {x.get("id") for x in pareceres.get(p["agente"], {}).get("pendencias", [])}
        if p["agente"] in pareceres and p["id"] not in ids_agora:
            invalidos.setdefault(p["agente"], []).append(
                f"a pendência {p['id']}, aberta na rodada {rodada - 1}, não aparece neste parecer: "
                "repita-a com o estado atual (aberta, resolvida ou encerrada)")
    for agente in AGENTES:
        v = pareceres.get(agente, {}).get("veredito")
        if v != "aprovado":
            motivos.append(f"{agente}: veredito '{v}'")
    for p in abertas:
        motivos.append(f"pendência {p['severidade']} aberta: {p['id']} ({p['agente']})")
    contestadas = [r["id_pendencia"] for r in pareceres.get("construtor", {}).get("respostas", [])
                   if r.get("resposta") == "contestada"]
    estados = {p.get("id"): p.get("estado") for a in ("validador", "matematico", "revisor")
               for p in pareceres.get(a, {}).get("pendencias", [])}
    for pid in contestadas:
        if estados.get(pid) not in ("resolvida", "encerrada"):
            motivos.append(f"contestação do construtor sem tréplica: {pid}")
    ver = pareceres.get("validador", {}).get("verificacoes", [])
    if any(v.get("resultado") == "falhou" for v in ver):
        motivos.append("validador: há verificação com resultado 'falhou'")
    if not any(v.get("resultado") == "ok" for v in ver):
        motivos.append("validador: nenhuma verificação com resultado 'ok'")
    nao_verificados = [dict(descricao=v.get("descricao", ""), motivo=v.get("motivo", ""))
                       for v in ver if v.get("resultado") == "nao_executado"]
    estagnado = bool(abertas) and sorted(p["id"] for p in abertas_antes) == sorted(p["id"] for p in abertas)
    lacunas = [dict(agente=a, **l) for a in AGENTES for l in pareceres.get(a, {}).get("lacunas", [])
               if isinstance(l, dict)]
    consenso = not invalidos and not motivos
    return dict(parte=parte, rodada=rodada, consenso=consenso, estagnado=estagnado, invalidos=invalidos,
                motivos=motivos, abertas=abertas, nao_verificados=nao_verificados, lacunas=lacunas,
                vereditos={a: pareceres.get(a, {}).get("veredito") for a in AGENTES})


def relatorio(r):
    L = [f"# Consenso — {r['parte']}, rodada {r['rodada']}", "",
         f"Resultado: {'CONSENSO' if r['consenso'] else 'sem consenso'}"
         + (" (ESTAGNADO: mesmas pendências da rodada anterior)" if r["estagnado"] else ""), "",
         "| Agente | Veredito |", "|---|---|"]
    L += [f"| {a} | {v} |" for a, v in r["vereditos"].items()]
    if r["invalidos"]:
        L += ["", "## Pareceres inválidos (o agente deve reescrever)"]
        for a, erros in r["invalidos"].items():
            L += [f"- {a}: {x}" for x in erros]
    if r["motivos"]:
        L += ["", "## O que impede o consenso"] + [f"- {m}" for m in r["motivos"]]
    if r["nao_verificados"]:
        L += ["", "## Itens que o validador não executou (não bloqueiam, mas não estão verificados)"]
        L += [f"- {x['descricao']} — motivo: {x['motivo']}" for x in r["nao_verificados"]]
    if r["lacunas"]:
        L += ["", "## Lacunas para a autora responder"]
        L += [f"- [{x.get('agente')}] {x.get('pergunta', '')} (onde: {x.get('onde', '')})" for x in r["lacunas"]]
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser(description="Verifica o consenso de uma rodada.")
    ap.add_argument("parte", choices=PARTES)
    ap.add_argument("rodada", type=int)
    a = ap.parse_args()
    r = avalia(a.parte, a.rodada)
    pasta = pasta_rodada(a.parte, a.rodada)
    pasta.mkdir(parents=True, exist_ok=True)
    grava_json(pasta / "consenso.json", r)
    texto = relatorio(r)
    (pasta / "CONSENSO.md").write_text(texto, encoding="utf-8")
    print(texto)
    sys.exit(2 if r["invalidos"] else 0 if r["consenso"] else 3 if r["estagnado"] else 1)


if __name__ == "__main__":
    main()
