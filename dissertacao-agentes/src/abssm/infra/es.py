"""Leitura e gravação de resultados (JSON, texto) e soma de verificação dos arquivos gravados."""
import hashlib
import json
from pathlib import Path


def le_json(caminho):
    """Lê um arquivo JSON; a mensagem de erro diz qual etapa produz o arquivo ausente."""
    caminho = Path(caminho)
    if not caminho.exists():
        raise FileNotFoundError(
            f"arquivo de resultados não encontrado: {caminho}. Rode antes a etapa que o grava "
            "(ver docs/mapa_figuras.md) com o mesmo perfil e a mesma pasta de resultados.")
    with open(caminho, encoding="utf-8") as arquivo:
        return json.load(arquivo)


def grava_json(caminho, dados, recuo=1):
    """Grava JSON com acentos preservados (mesmo formato do código antigo: ensure_ascii=False, indent=1)."""
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as arquivo:
        json.dump(dados, arquivo, ensure_ascii=False, indent=recuo)
    return caminho


def grava_texto(caminho, texto):
    """Grava um arquivo de texto em UTF-8, criando a pasta se preciso."""
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(texto, encoding="utf-8")
    return caminho


def soma_de_verificacao(caminho):
    """SHA-256 do arquivo, em hexadecimal."""
    resumo = hashlib.sha256()
    with open(caminho, "rb") as arquivo:
        for bloco in iter(lambda: arquivo.read(1 << 20), b""):
            resumo.update(bloco)
    return resumo.hexdigest()
