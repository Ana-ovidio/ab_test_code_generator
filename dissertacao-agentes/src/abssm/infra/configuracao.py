"""Leitura e validação dos arquivos de configuração (TOML)."""
import tomllib
from pathlib import Path


class ErroDeConfiguracao(ValueError):
    """Erro de configuração, com mensagem que diz o que corrigir."""


def le_toml(caminho):
    """Lê um arquivo TOML e devolve o dicionário."""
    caminho = Path(caminho)
    if not caminho.exists():
        raise ErroDeConfiguracao(f"arquivo de configuração não encontrado: {caminho}")
    with open(caminho, "rb") as arquivo:
        try:
            return tomllib.load(arquivo)
        except tomllib.TOMLDecodeError as erro:
            raise ErroDeConfiguracao(f"{caminho}: TOML inválido ({erro})") from erro


def secao(dados, nome, origem):
    """Devolve a seção `nome`; erro claro se faltar."""
    if nome not in dados or not isinstance(dados[nome], dict):
        raise ErroDeConfiguracao(f"{origem}: falta a seção [{nome}]")
    return dados[nome]


def exige_chaves(tabela, chaves, origem):
    """Confere que a seção tem exatamente as chaves esperadas (nem a menos, nem a mais)."""
    faltam = sorted(set(chaves) - set(tabela))
    sobram = sorted(set(tabela) - set(chaves))
    if faltam:
        raise ErroDeConfiguracao(f"{origem}: faltam as chaves {faltam}")
    if sobram:
        raise ErroDeConfiguracao(f"{origem}: chaves desconhecidas {sobram}; confira a grafia")


def exige(condicao, mensagem):
    """Levanta ErroDeConfiguracao com a mensagem se a condição não vale."""
    if not condicao:
        raise ErroDeConfiguracao(mensagem)
