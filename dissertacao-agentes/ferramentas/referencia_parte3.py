# -*- coding: utf-8 -*-
"""referencia_parte3.py -- valores de referência determinísticos da Parte 3.

Calcula, com o código antigo (legado/parte3/parte3_dimensiona.py), grandezas que não
dependem de sorteio e grava kb/valores_referencia_parte3.json. O código novo deve
reproduzir estes valores (teste de regressão); o validador pode regerar o arquivo e
comparar. Rode de novo apenas se o código antigo mudar.

Uso: python ferramentas/referencia_parte3.py [--conferir]
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _comum import RAIZ, grava_json, le_json

sys.path.insert(0, str(RAIZ / "legado" / "parte3"))
ARQ = RAIZ / "kb" / "valores_referencia_parte3.json"
TS = [7 * j for j in range(1, 9)]
SIG_BASE = (0.10, 0.005, 0.05)


def calcula():
    import parte3_dimensiona as d3
    limpa = lambda linhas: [{k: (round(v, 10) if isinstance(v, float) else v) for k, v in l.items()} for l in linhas]
    hip_v = dict(efeito="variavel", sig=SIG_BASE, phi=0.7, sig_xi=0.04)
    casos = {}
    lin, ot = d3.dimensiona(0.10, 1.5, TS, 20, 5000, efeito="constante", sig=SIG_BASE)
    casos["A_efeito_constante"] = dict(
        comando="python parte3_dimensiona.py --delta 0.10 --sigma 1.5", linhas=limpa(lin), otimo=limpa([ot])[0])
    lin, ot = d3.dimensiona(0.10, 1.5, TS, 20, 5000, c_d=200.0, **hip_v)
    casos["B_efeito_variavel_custo_dia_200"] = dict(
        comando="python parte3_dimensiona.py --delta 0.10 --sigma 1.5 --efeito variavel --phi 0.7 --sig-xi 0.04 --custo-dia 200",
        linhas=limpa(lin), otimo=limpa([ot])[0])
    lin, ot = d3.dimensiona(0.20, 1.5, TS, 200, 5000, efeito="constante", alvo="global", regioes=100, passo=100, sig=SIG_BASE)
    casos["C_grafo_conhecido_100_regioes"] = dict(
        comando="python parte3_dimensiona.py --delta 0.20 --sigma 1.5 --regioes 100 --alvo global",
        linhas=limpa(lin), otimo=limpa([ot])[0])
    lin, ot = d3.dimensiona(0.20, 1.5, TS, 400, 5000, fator_pior_caso=1.0 - 1.0 * (1.0 - 0.44), efeito="constante",
                            alvo="global", regioes=200, passo=200, sig=SIG_BASE)
    casos["D_grafo_candidato_pior_caso"] = dict(
        comando="python parte3_dimensiona.py --delta 0.20 --sigma 1.5 --regioes 200 --alvo global --kappa-min 0.44 --rho-max 1.0",
        linhas=limpa(lin), otimo=limpa([ot])[0])
    return dict(
        origem="legado/parte3/parte3_dimensiona.py (funções q_ab, poder_z, sistema, variancia, dimensiona)",
        tolerancia_sugerida=1e-8,
        quantis=dict(q_ab_005_080=round(d3.q_ab(0.05, 0.80), 10),
                     poder_z_theta_q_ab=round(float(d3.poder_z(d3.q_ab())), 10),
                     poder_z_theta_0=round(float(d3.poder_z(0.0)), 10)),
        dimensao_do_estado=dict(
            constante_sem_grafo=d3.sistema("constante")["k"], variavel_sem_grafo=d3.sistema("variavel")["k"],
            constante_com_grafo=d3.sistema("constante", grafo=True)["k"],
            variavel_com_grafo=d3.sistema("variavel", grafo=True)["k"]),
        variancias=dict(
            constante_n254_T28=round(d3.variancia(254, 28, 1.5, sig=SIG_BASE), 12),
            formula_fechada_4sigma2_sobre_nT=round(4 * 1.5 ** 2 / (254 * 28), 12),
            variavel_n684_T28=round(d3.variancia(684, 28, 1.5, **hip_v), 12),
            variavel_n254_T28=round(d3.variancia(254, 28, 1.5, **hip_v), 12),
            piso_efeito_variavel_T28=round(0.04 ** 2 / ((28 - 1) * (1 - 0.7) ** 2), 12),
            grafo_global_n1000_r100_T21=round(d3.variancia(1000, 21, 1.5, alvo="global", regioes=100, sig=SIG_BASE), 12),
            formula_fechada_4sigma2_sobre_rT=round(4 * 1.5 ** 2 / (100 * 21), 12),
            grafo_direto_n1000_r100_T21=round(d3.variancia(1000, 21, 1.5, alvo="direto", regioes=100, sig=SIG_BASE), 12)),
        dimensionamento=casos)


def compara(gravado, novo, tolerancia, caminho=""):
    """Compara as duas estruturas campo a campo.

    Números de ponto flutuante são comparados pela diferença absoluta, com a tolerância
    do próprio arquivo ('tolerancia_sugerida'); inteiros, textos e a forma da estrutura,
    por igualdade. Devolve (lista de diferenças, maior diferença absoluta entre floats).
    """
    eh_bool = isinstance(gravado, bool) or isinstance(novo, bool)
    if not eh_bool and isinstance(gravado, float) or not eh_bool and isinstance(novo, float):
        if not isinstance(gravado, (int, float)) or not isinstance(novo, (int, float)):
            return [f"{caminho}: tipos diferentes ({gravado!r} e {novo!r})"], 0.0
        dif = abs(gravado - novo)
        return ([f"{caminho}: gravado {gravado!r}, recalculado {novo!r}, diferença {dif:.3g}"] if dif > tolerancia else []), dif
    if isinstance(gravado, dict) and isinstance(novo, dict):
        if set(gravado) != set(novo):
            return [f"{caminho}: chaves diferentes ({sorted(set(gravado) ^ set(novo))})"], 0.0
        pares = [(f"{caminho}.{k}" if caminho else str(k), gravado[k], novo[k]) for k in gravado]
    elif isinstance(gravado, list) and isinstance(novo, list):
        if len(gravado) != len(novo):
            return [f"{caminho}: {len(gravado)} itens gravados e {len(novo)} recalculados"], 0.0
        pares = [(f"{caminho}[{i}]", g, n) for i, (g, n) in enumerate(zip(gravado, novo))]
    else:
        return ([] if gravado == novo else [f"{caminho}: gravado {gravado!r}, recalculado {novo!r}"]), 0.0
    diferencas, maior = [], 0.0
    for sub, g, n in pares:
        d, m = compara(g, n, tolerancia, sub)
        diferencas += d
        maior = max(maior, m)
    return diferencas, maior


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--conferir", action="store_true", help="recalcula e compara com o arquivo gravado, sem regravar")
    a = ap.parse_args()
    novo = calcula()
    if a.conferir:
        gravado = le_json(ARQ)
        tolerancia = float(gravado.get("tolerancia_sugerida", 0.0))
        diferencas, maior = compara(gravado, novo, tolerancia)
        igual = not diferencas
        if igual:
            print("valores de referência conferem com o código antigo "
                  f"(tolerância {tolerancia:g} nos números de ponto flutuante; maior diferença {maior:.3g}; "
                  "inteiros e textos por igualdade)")
        else:
            print("DIFERENÇA em relação ao arquivo gravado")
            for linha in diferencas:
                print("  " + linha)
        sys.exit(0 if igual else 1)
    grava_json(ARQ, novo)
    print("gravado:", ARQ.relative_to(RAIZ).as_posix())


if __name__ == "__main__":
    main()
