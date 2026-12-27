# -*- coding: utf-8 -*-
"""inventario_md.py -- inventário determinístico de um texto de contexto em Markdown.

Serve para a dissertação exportada como texto (.md ou .txt), em que figuras e tabelas
aparecem só pela legenda ("Figura 3.4: ...", "Tabela 1.7: ...") e as equações pelo número
ao fim da linha ("... (3.15)"). Lista, com arquivo e linha, sem interpretar nada:

  secoes       títulos numerados, capítulos e apêndices, com o intervalo de linhas
  figuras      cada legenda "Figura N.M: ..."
  tabelas      cada legenda "Tabela N.M: ..."
  equacoes     cada linha que termina com um número de equação "(N.M)"
  enunciados   proposições, definições, exemplos, hipóteses etc., com número e nome
  pistas       linhas que falam de implementação (sementes, réplicas, bibliotecas, otimizador,
               tempo de execução, nomes de programas)
  citados      nomes de arquivos de código ou dados mencionados no texto

Cada item recebe o prefixo da sua numeração (Figura 3.4 -> "3"), usado para ligá-lo a uma
parte do fluxo (kb/partes.json).
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _comum import relativo, le_texto, sem_acento

NUM = r"(?:\d+|[A-Z])"
RE_TITULO = re.compile(r"^(#{1,6})\s+(.*\S)\s*$")
RE_TIT_NUM = re.compile(rf"^({NUM})((?:\.\d+)+)\s+(.*)$")
RE_CAPITULO = re.compile(rf"^(?:Capítulo|Apêndice|Anexo)\s+({NUM})\b", re.I)
RE_FIGURA = re.compile(rf"^Figura\s+({NUM})\.(\d+)\s*[:.]\s*(.*)$")
RE_TABELA = re.compile(rf"^Tabela\s+({NUM})\.(\d+)\s*[:.]\s*(.*)$")
RE_EQUACAO = re.compile(rf"\(({NUM})\.(\d+)\)\s*$")
RE_ENUNCIADO = re.compile(
    rf"^(Proposição|Lema|Teorema|Corolário|Definição|Exemplo|Hipótese|Observação|Algoritmo)\s+"
    rf"(({NUM})\.\d+(?:\.\d+)?)\s*(?:\(([^)]{{1,120}})\))?\s*\.")
RE_ARQ = re.compile(r"[\w./\\-]*\w\.(?:py|json|csv|parquet|yaml|yml|ipynb|sh)\b")
PISTAS = ("semente", "replica", "repetic", "python", "numpy", "scipy", "matplotlib", "bfgs", "valores iniciais",
          "inicializacao difusa", "nucleos", "minutos", "monte carlo", "gerador", "otimizacao parte", ".py")
SEM_PARTE = ("sumario", "referencias", "bibliografia", "resumo", "abstract", "agradecimentos")


def inventaria_md(caminho):
    linhas = le_texto(caminho).split("\n")
    arq = relativo(caminho)
    secoes, figuras, tabelas, equacoes, enunciados, pistas, citados = [], [], [], [], [], [], []
    prefixo = None                    # capítulo ou apêndice em que a linha está
    vistos_eq, ultimo_titulo = set(), None
    for n, linha in enumerate(linhas, 1):
        texto = linha.strip()
        m = RE_TITULO.match(texto)
        if m:
            nivel, titulo = len(m.group(1)), m.group(2)
            mn, mc = RE_TIT_NUM.match(titulo), RE_CAPITULO.match(titulo)
            if mn:
                prefixo = mn.group(1)
                secoes.append(dict(arquivo=arq, linha=n, nivel=nivel, numero=mn.group(1) + mn.group(2),
                                   titulo=mn.group(3), prefixo=prefixo))
            elif mc:
                prefixo = mc.group(1)
                secoes.append(dict(arquivo=arq, linha=n, nivel=nivel, numero=prefixo, titulo=titulo, prefixo=prefixo))
            elif ultimo_titulo and n - ultimo_titulo[0] <= 3 and nivel == ultimo_titulo[1] and secoes:
                secoes[-1]["titulo"] = (secoes[-1]["titulo"].rstrip("-") + ("" if secoes[-1]["titulo"].endswith("-") else " ")
                                        + titulo)                       # título partido em duas linhas
            else:
                if nivel == 1 and sem_acento(titulo.lower()).split()[0] in SEM_PARTE:
                    prefixo = None
                secoes.append(dict(arquivo=arq, linha=n, nivel=nivel, numero=None, titulo=titulo, prefixo=prefixo))
            ultimo_titulo = (n, nivel)
            continue
        if not texto:
            continue
        m = RE_FIGURA.match(texto)
        if m:
            figuras.append(dict(arquivo=arq, linha=n, numero=f"{m.group(1)}.{m.group(2)}", prefixo=m.group(1),
                                legenda=_legenda(m.group(3), linhas, n)))
            continue
        m = RE_TABELA.match(texto)
        if m:
            tabelas.append(dict(arquivo=arq, linha=n, numero=f"{m.group(1)}.{m.group(2)}", prefixo=m.group(1),
                                legenda=_legenda(m.group(3), linhas, n)))
            continue
        m = RE_EQUACAO.search(texto)
        if m and prefixo is not None:
            numero = f"{m.group(1)}.{m.group(2)}"
            if numero not in vistos_eq:
                vistos_eq.add(numero)
                equacoes.append(dict(arquivo=arq, linha=n, numero=numero, prefixo=m.group(1)))
        m = RE_ENUNCIADO.match(texto)
        if m:
            enunciados.append(dict(arquivo=arq, linha=n, tipo=m.group(1), numero=m.group(2), nome=m.group(4) or "",
                                   prefixo=m.group(3)))
        if prefixo is not None:
            plano = sem_acento(texto.lower())
            achados = [p for p in PISTAS if p in plano]
            if achados:
                pos = max(0, plano.find(achados[0]) - 110)
                pistas.append(dict(arquivo=arq, linha=n, termos=achados, prefixo=prefixo,
                                   trecho=" ".join(texto[pos:pos + 260].split())))
        for m in RE_ARQ.finditer(texto):
            citados.append(dict(arquivo=arq, linha=n, nome=m.group(0), prefixo=prefixo))
    # intervalo de linhas de cada seção: até o próximo título de nível igual ou superior
    for i, s in enumerate(secoes):
        fim = len(linhas)
        for prox in secoes[i + 1:]:
            if prox["nivel"] <= s["nivel"]:
                fim = prox["linha"] - 1
                break
        s["linha_fim"] = fim
    return dict(secoes=secoes, figuras=figuras, tabelas=tabelas, equacoes=equacoes, enunciados=enunciados,
                pistas=pistas, citados=citados)


def _legenda(inicio, linhas, n):
    """Legenda em uma linha; se veio partida (muito curta), junta a linha seguinte não vazia."""
    texto = inicio.strip()
    if len(texto) < 40:
        for seguinte in linhas[n:n + 3]:
            if seguinte.strip():
                if not re.match(r"#|Figura\s|Tabela\s", seguinte.strip()):
                    texto = (texto + " " + seguinte.strip()).strip()
                break
    return " ".join(texto.split())[:220]
