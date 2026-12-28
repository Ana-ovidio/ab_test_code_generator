"""Tabelas de resultados da Seção 1.5 a partir de monte_carlo_cap1.csv.

Grava em tabelas/ as linhas em LaTeX (corpo da tabela, entre \\midrule e \\bottomrule).
Uso: python3 tabelas_cap1.py
"""
import math
from pathlib import Path
import numpy as np
import pandas as pd

AQUI = Path(__file__).resolve().parent
SAIDA = AQUI / "tabelas"
Z, TAU_BAR, REP_DIN = 1.96, 0.25, 200
CENARIOS = ["DC", "DN", "DQ", "EC", "EN", "EQ"]
NOMES = {"simples": "Linear simples", "det": "Tendência e sazonalidade determinísticas", "ee": "Espaço de estados"}


def br(x, casas):
    """Arredonda meio para cima e usa vírgula decimal."""
    v = math.floor(x * 10 ** casas + 0.5 + 1e-9) / 10 ** casas
    return f"{v:.{casas}f}".replace(".", ",")


def cobertura(erro, variancia):
    return 100 * (erro.abs() <= Z * np.sqrt(variancia)).mean()


def tabela_constante(mc):
    linhas = []
    for c in ("DC", "EC"):
        g = mc[mc.cenario == c]
        for i, (k, nome) in enumerate(NOMES.items()):
            e = g[f"tau_{k}"] - g.tau30
            linhas.append(f"{c if i == 0 else '  '} & {nome} & {br(np.sqrt((e ** 2).mean()), 3)} & "
                          f"{br(g[f'var_{k}'].mean() / g[f'tau_{k}'].var(), 2)} & "
                          f"{br(cobertura(e, g[f'var_{k}']), 1)}\\% \\\\")
        if c == "DC":
            linhas.append("\\addlinespace")
    return linhas


def tabela_tau30(mc):
    linhas = []
    for c in CENARIOS:
        g = mc[(mc.cenario == c) & (mc.rep < REP_DIN)]
        cel = []
        for k in ("M1", "M2", "M2c", "M3"):
            e = g[f"tau_{k}"] - g.tau30
            cel.append(f"{br(np.sqrt((e ** 2).mean()), 3)} ({br(cobertura(e, g[f'var_{k}']), 1)}\\%)")
        linhas.append(f"{c} & " + " & ".join(cel) + " \\\\")
    return linhas


def tabela_taubar(mc):
    linhas = []
    for c in CENARIOS:
        g = mc[(mc.cenario == c) & (mc.rep < REP_DIN)]
        cel = []
        for k in ("M2", "M2c", "M3"):
            e = g[f"bar_{k}"] - TAU_BAR
            cel += [br(e.abs().median(), 3), br(100 * (e.abs() > 0.10).mean(), 1) + "\\%",
                    br(cobertura(e, g[f"varbar_{k}"]), 1) + "\\%"]
        linhas.append(f"{c} & " + " & ".join(cel) + " \\\\")
    return linhas


if __name__ == "__main__":
    SAIDA.mkdir(exist_ok=True)
    mc = pd.read_csv(AQUI / "monte_carlo_cap1.csv")
    for nome, f in (("mc_constante", tabela_constante), ("mc_tau30", tabela_tau30), ("mc_taubar", tabela_taubar)):
        linhas = f(mc)
        (SAIDA / f"{nome}.tex").write_text("\n".join(linhas) + "\n", encoding="utf-8")
        print(f"\n== tab:{nome} ==", *linhas, sep="\n")
