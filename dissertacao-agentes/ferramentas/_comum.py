# -*- coding: utf-8 -*-
"""Funções compartilhadas pelas ferramentas do fluxo (somente biblioteca padrão)."""
import json
import re
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PASTA_INDICE = RAIZ / "kb" / ".indice"
ARQ_INDICE = PASTA_INDICE / "indice.json"

# palavras muito frequentes, ignoradas na busca
VAZIAS = set("""a o as os um uma uns umas de do da dos das em no na nos nas por para com sem sob sobre entre ate
e ou que se como mais menos muito pouco ja nao sim ao aos pela pelo pelas pelos este esta estes estas esse
essa esses essas isso isto aquele aquela aquilo seu sua seus suas ser sao foi era sera tem ter ha cada qual quais
quando onde the of and in to is for""".split())


def sem_acento(texto):
    return "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")


def termos(texto):
    """Quebra o texto em termos de busca: minúsculas, sem acento, sem palavras vazias.

    Comandos LaTeX viram termos pelo nome (\\tau -> tau; \\sigma_\\xi -> sigma, xi).
    """
    t = sem_acento(texto.lower())
    t = t.replace("{,}", ",")
    brutos = re.findall(r"[a-z][a-z0-9]*|[0-9]+(?:[.,][0-9]+)?", t)
    brutos = [b.replace(",", ".") if b[0].isdigit() else b for b in brutos]   # 0,05 e 0.05 são o mesmo termo
    return [singular(b) for b in brutos if b not in VAZIAS and (len(b) > 1 or b.isdigit())]


def singular(termo):
    """Aproxima plural e singular (variancias -> variancia, choques -> choque, regioes -> regiao)."""
    if termo[0].isdigit() or len(termo) <= 4:
        return termo
    if termo.endswith("oes"):
        return termo[:-3] + "ao"
    if termo.endswith("s") and not termo.endswith("ss"):
        return termo[:-1]
    return termo


def relativo(caminho):
    """Caminho relativo à raiz do repositório, com barras normais."""
    p = Path(caminho).resolve()
    try:
        return p.relative_to(RAIZ).as_posix()
    except ValueError:
        return p.as_posix()


def le_texto(caminho):
    return Path(caminho).read_text(encoding="utf-8", errors="replace")


def grava_json(caminho, dados):
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(json.dumps(dados, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def le_json(caminho):
    return json.loads(Path(caminho).read_text(encoding="utf-8"))


def tira_comentarios_tex(linha):
    """Remove o comentário de uma linha LaTeX (preserva \\%)."""
    m = re.search(r"(?<!\\)%", linha)
    return linha if m is None else linha[:m.start()]
