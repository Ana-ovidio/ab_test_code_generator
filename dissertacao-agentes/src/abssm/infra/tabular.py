"""Leitura e gravação de tabelas em CSV sem pandas: colunas como vetores do NumPy.

Os CSV do código antigo da Parte 1 foram gravados pelo pandas (legado/parte1/sim_cap1.py:280-300): números
com a representação mais curta que recupera o valor e célula vazia onde a medida não foi calculada. Estas
funções leem e gravam o mesmo formato.
"""
import csv
import math
from pathlib import Path

import numpy as np


def le_csv(caminho, colunas_de_texto=("cenario",)):
    """Lê um CSV com cabeçalho e devolve {coluna: vetor}; célula vazia vira NaN.

    colunas_de_texto: colunas mantidas como texto; as demais são convertidas em float.
    """
    caminho = Path(caminho)
    if not caminho.exists():
        raise FileNotFoundError(
            f"arquivo de resultados não encontrado: {caminho}. Rode antes a etapa que o grava "
            "(ver docs/mapa_figuras.md) com o mesmo perfil e a mesma pasta de resultados, ou use --fonte guardados.")
    with open(caminho, encoding="utf-8", newline="") as arquivo:
        leitor = csv.reader(arquivo)
        cabecalho = next(leitor)
        linhas = [linha for linha in leitor if linha]
    tabela = {}
    for posicao, nome in enumerate(cabecalho):
        valores = [linha[posicao] for linha in linhas]
        if nome in colunas_de_texto:
            tabela[nome] = np.array(valores, dtype=str)
        else:
            tabela[nome] = np.array([float(valor) if valor != "" else math.nan for valor in valores], dtype=float)
    return tabela


def _celula(valor):
    if valor is None or (isinstance(valor, float) and math.isnan(valor)):
        return ""
    if isinstance(valor, float):
        return repr(valor)
    return str(valor)


def texto_csv(linhas, colunas):
    """Texto do CSV: uma linha por dicionário, nas colunas dadas; chave ausente ou NaN vira célula vazia."""
    partes = [",".join(colunas)]
    for linha in linhas:
        partes.append(",".join(_celula(linha.get(coluna)) for coluna in colunas))
    return "\n".join(partes) + "\n"


def filtra(tabela, mascara):
    """Linhas da tabela em que a máscara é verdadeira."""
    return {nome: valores[mascara] for nome, valores in tabela.items()}
