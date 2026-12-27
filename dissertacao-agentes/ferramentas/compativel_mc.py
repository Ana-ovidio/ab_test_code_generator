# -*- coding: utf-8 -*-
"""compativel_mc.py -- um resultado de Monte Carlo refeito é compatível com o do texto?

Quando o código foi inferido do texto (sem o programa original e sem as mesmas sementes),
os números simulados não saem idênticos aos da dissertação. A comparação correta é
estatística: a diferença precisa caber no erro de Monte Carlo das duas execuções, mais o
arredondamento do número impresso. A regra é fixa, para que nenhum agente decida "no olho".

  taxa (erro tipo I, poder, cobertura, proporção):
      erro-padrão de cada execução = raiz(p (1 - p) / R)
  media (viés, REQM, estimativa) com erro-padrão informado:
      usa --ep (da execução nova) e --ep-texto (se o texto informar; senão repete --ep)

  compatível  <=>  |simulado - texto| <= z * raiz(ep_novo^2 + ep_texto^2) + meia unidade da última casa do texto

z = 3 por padrão (cerca de 0,3% de alarmes falsos por comparação). Só vale para execuções no
perfil completo: com poucas réplicas a tolerância fica larga demais para provar qualquer coisa.

Exemplos:
  python ferramentas/compativel_mc.py --tipo taxa --texto 0,055 --simulado 0.0512 --reps 10000
  python ferramentas/compativel_mc.py --tipo taxa --texto 97,0% --simulado 0.955 --reps 200
  python ferramentas/compativel_mc.py --tipo media --texto 0,026 --simulado 0.0274 --ep 0.0011

Código de saída: 0 compatível | 1 incompatível.
"""
import argparse
import math
import sys


def le_numero(texto):
    """Lê '0,055', '97,0%' ou '0.055'; devolve (valor, meia unidade da última casa)."""
    t = texto.strip().replace("{,}", ",")
    pct = t.endswith("%")
    t = t.rstrip("%").strip().replace(".", "").replace(",", ".") if "," in t else t.rstrip("%").strip()
    casas = len(t.split(".")[1]) if "." in t else 0
    valor, meia = float(t), 0.5 * 10 ** (-casas)
    return (valor / 100, meia / 100) if pct else (valor, meia)


def avalia(tipo, texto, simulado, reps=None, reps_texto=None, ep=None, ep_texto=None, z=3.0):
    valor, meia = le_numero(texto)
    if tipo == "taxa":
        if not reps:
            raise ValueError("--tipo taxa exige --reps")
        p = min(max(valor, 1e-9), 1 - 1e-9)
        ep_novo = math.sqrt(p * (1 - p) / reps)
        ep_txt = math.sqrt(p * (1 - p) / (reps_texto or reps))
    else:
        if ep is None:
            raise ValueError("--tipo media exige --ep")
        ep_novo, ep_txt = ep, (ep if ep_texto is None else ep_texto)
    tolerancia = z * math.sqrt(ep_novo ** 2 + ep_txt ** 2) + meia
    diferenca = abs(simulado - valor)
    return dict(texto=valor, simulado=simulado, diferenca=diferenca, tolerancia=tolerancia,
                compativel=diferenca <= tolerancia)


def main():
    ap = argparse.ArgumentParser(description="Compara um resultado de Monte Carlo com o número do texto.")
    ap.add_argument("--tipo", choices=["taxa", "media"], required=True)
    ap.add_argument("--texto", required=True, help="número como está no texto, por exemplo 0,055 ou 97,0%%")
    ap.add_argument("--simulado", type=float, required=True, help="valor da execução nova (taxas entre 0 e 1)")
    ap.add_argument("--reps", type=int, help="réplicas da execução nova (taxa)")
    ap.add_argument("--reps-texto", type=int, help="réplicas do texto, se diferentes")
    ap.add_argument("--ep", type=float, help="erro-padrão de Monte Carlo da execução nova (media)")
    ap.add_argument("--ep-texto", type=float, help="erro-padrão informado no texto (media)")
    ap.add_argument("--z", type=float, default=3.0)
    a = ap.parse_args()
    try:
        r = avalia(a.tipo, a.texto, a.simulado, a.reps, a.reps_texto, a.ep, a.ep_texto, a.z)
    except ValueError as exc:
        ap.error(str(exc))
    print(f"texto {r['texto']:.6g} | simulado {r['simulado']:.6g} | diferença {r['diferenca']:.4g} | "
          f"tolerância {r['tolerancia']:.4g} | {'COMPATÍVEL' if r['compativel'] else 'INCOMPATÍVEL'}")
    sys.exit(0 if r["compativel"] else 1)


if __name__ == "__main__":
    main()
