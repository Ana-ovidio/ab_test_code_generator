# -*- coding: utf-8 -*-
"""parte3_dimensiona.py -- dimensionamento de testes A/B no modelo em espaço de
estados (Capítulo 3 da dissertação).

Dado o efeito mínimo detectável (delta), o nível de significância (alfa) e o
poder, devolve o menor número de unidades por período (n) e de períodos (T)
que satisfaz a restrição de poder. A variância do efeito vem da recursão de
covariância do filtro de Kalman, que não usa as observações.

Uso como programa (sugestão de dimensionamento):
  python parte3_dimensiona.py --delta 0.10 --sigma 1.5
  python parte3_dimensiona.py --delta 0.10 --sigma 1.5 --efeito variavel \
         --phi 0.7 --sig-xi 0.04 --custo-dia 200
  python parte3_dimensiona.py --delta 0.20 --sigma 1.5 --regioes 100 --alvo global
  python parte3_dimensiona.py --delta 0.20 --sigma 1.5 --regioes 200 --alvo global \
         --kappa-min 0.44 --rho-max 1.0
"""
import argparse
import numpy as np
from scipy.stats import norm

S = 7           # período sazonal (dias)
DIFUSA = 1e7    # variância inicial que aproxima a inicialização difusa


# ----------------------------------------------------------------- poder e MDE
def q_ab(alfa=0.05, poder=0.80):
    """Soma dos quantis: z_{1-alfa/2} + z_{poder}."""
    return norm.ppf(1 - alfa / 2) + norm.ppf(poder)


def poder_z(theta, alfa=0.05, crit=None):
    """Poder do teste z bilateral quando o efeito padronizado vale theta.

    crit: valor crítico; se omitido, usa o quantil normal z_{1-alfa/2}.
    """
    z = norm.ppf(1 - alfa / 2) if crit is None else crit
    return norm.cdf(theta - z) + norm.cdf(-theta - z)


# -------------------------------------------------------------------- sistema
def sistema(efeito="constante", grafo=False, phi=0.0, sig=(0.10, 0.005, 0.05),
            sig_xi=0.0, s=S):
    """Matrizes do modelo: tendência linear local, sazonalidade e efeitos.

    Estados: [mu, nu, gama_t..gama_{t-s+2}, efeito(s), (tau_V)].
    efeito='constante': um estado tau. efeito='variavel': tau_t e tau_bar,
    com tau_{t+1} = tau_bar + phi (tau_t - tau_bar) + xi_t.
    Observações sem grafo: médias do controle e do tratamento.
    Observações com grafo: intercepto e coeficientes de W e da exposição.
    """
    kb = 2 + (s - 1)
    ke = 1 if efeito == "constante" else 2
    k = kb + ke + int(grafo)
    T = np.zeros((k, k))
    Q = np.zeros((k, k))
    T[0, 0] = T[0, 1] = T[1, 1] = 1.0
    T[2, 2:kb] = -1.0
    for j in range(1, s - 1):
        T[2 + j, 1 + j] = 1.0
    Q[0, 0], Q[1, 1], Q[2, 2] = sig[0] ** 2, sig[1] ** 2, sig[2] ** 2
    if efeito == "constante":
        T[kb, kb] = 1.0
    else:
        T[kb, kb], T[kb, kb + 1], T[kb + 1, kb + 1] = phi, 1.0 - phi, 1.0
        Q[kb, kb] = sig_xi ** 2
    if grafo:
        T[k - 1, k - 1] = 1.0
    C = np.zeros((3 if grafo else 2, k))
    C[0, 0] = C[0, 2] = 1.0
    if grafo:
        C[1, kb] = 1.0
        C[2, k - 1] = 1.0
    else:
        C[1, 0] = C[1, 2] = C[1, kb] = 1.0
    alvos = {"tau": np.eye(k)[kb + ke - 1], "direto": np.eye(k)[kb + ke - 1]}
    if grafo:
        alvos["global"] = np.eye(k)[kb + ke - 1] + np.eye(k)[k - 1]
        alvos["vizinhanca"] = np.eye(k)[k - 1]
    return dict(T=T, Q=Q, C=C, k=k, alvos=alvos)


def cov_final(sis, H, n_per):
    """P_{T|T} pela recursão de covariância; H fixa ou lista de H_t."""
    T, Q, C, k = sis["T"], sis["Q"], sis["C"], sis["k"]
    P = np.eye(k) * DIFUSA
    for t in range(n_per):
        Ht = H[t] if isinstance(H, (list, tuple)) else H
        F = C @ P @ C.T + Ht
        K = P @ C.T @ np.linalg.inv(F)
        A = np.eye(k) - K @ C
        P = A @ P @ A.T + K @ Ht @ K.T        # forma de Joseph, estável com P inicial grande
        P = (P + P.T) / 2
        if t < n_per - 1:
            P = T @ P @ T.T + Q
    return P


def H_planejada(n, sigma, pi=0.5, nef=None):
    """Variância planejada das observações de um período com n unidades."""
    if nef is None:
        return sigma ** 2 * np.diag([1.0 / ((1 - pi) * n), 1.0 / (pi * n)])
    EXX = n * np.array([[1.0, pi, pi],
                        [pi, pi, pi ** 2],
                        [pi, pi ** 2, pi ** 2 + pi * (1 - pi) / nef]])
    return sigma ** 2 * np.linalg.inv(EXX)


def variancia(n, T, sigma, efeito="constante", alvo="tau", pi=0.5, nef=None,
              regioes=None, **hip):
    """Variância planejada do efeito-alvo ao fim de T períodos.

    nef: número efetivo de vizinhos (média harmônica); regioes: número de
    regiões por período, caso em que nef = n/regioes - 1.
    """
    if regioes is not None:
        nef = n / regioes - 1.0
    sis = sistema(efeito, grafo=nef is not None, **hip)
    P = cov_final(sis, H_planejada(n, sigma, pi, nef), T)
    l = sis["alvos"][alvo]
    return float(l @ P @ l)


# ---------------------------------------------------------------- otimização
def n_minimo(T, delta, n_min, n_max, alfa=0.05, poder=0.80, passo=2, crit=None, **kw):
    """Menor n (múltiplo de `passo`) em [n_min, n_max] que atinge o poder.

    Bisseção sobre a condição Poder(n, T) >= poder, monótona em n.
    Devolve (n, iterações) ou (None, 0) se nem n_max atinge o poder.
    """
    ok = lambda n: poder_z(delta / np.sqrt(variancia(n, T, **kw)), alfa, crit) >= poder
    if not ok(n_max):
        return None, 0
    if ok(n_min):
        return n_min, 0
    lo, hi, it = n_min, n_max, 0
    while hi - lo > passo:
        mid = lo + max(passo, ((hi - lo) // (2 * passo)) * passo)
        it += 1
        if ok(mid):
            hi = mid
        else:
            lo = mid
    return hi, it


def dimensiona(delta, sigma, Ts, n_min, n_max, alfa=0.05, poder=0.80,
               c_u=1.0, c_d=0.0, fator_pior_caso=1.0, **kw):
    """Resolve min c_u n T + c_d T sujeito ao poder, por enumeração em T.

    fator_pior_caso: 1 - rho_max (1 - kappa_min), que reduz o efeito detectável
    quando o grafo é apenas candidato (Seção 3.5).
    """
    d_ef = delta * fator_pior_caso
    passo = kw.pop("passo", 2)
    n_max = (n_max // passo) * passo
    linhas = []
    for T in Ts:
        n, it = n_minimo(T, d_ef, n_min, n_max, alfa, poder, passo, sigma=sigma, **kw)
        if n is None:
            linhas.append(dict(T=T, n=None, viavel=False))
            continue
        V = variancia(n, T, sigma=sigma, **kw)
        linhas.append(dict(T=T, n=n, viavel=True, total=n * T,
                           custo=c_u * n * T + c_d * T, iteracoes=it,
                           poder=float(poder_z(d_ef / np.sqrt(V), alfa)),
                           mde=float(q_ab(alfa, poder) * np.sqrt(V) / fator_pior_caso)))
    viaveis = [l for l in linhas if l["viavel"]]
    otimo = min(viaveis, key=lambda l: (l["custo"], l["T"])) if viaveis else None
    return linhas, otimo


# ------------------------------------------------------------------ programa
def main():
    p = argparse.ArgumentParser(description="Sugestão de n* e T* (Capítulo 3).")
    p.add_argument("--delta", type=float, required=True, help="MDE, na unidade da métrica")
    p.add_argument("--sigma", type=float, required=True, help="desvio-padrão dentro do grupo-dia")
    p.add_argument("--alfa", type=float, default=0.05)
    p.add_argument("--poder", type=float, default=0.80)
    p.add_argument("--efeito", choices=["constante", "variavel"], default="constante")
    p.add_argument("--phi", type=float, default=0.0)
    p.add_argument("--sig-xi", type=float, default=0.0)
    p.add_argument("--sig-base", type=float, nargs=3, default=[0.10, 0.005, 0.05],
                   help="desvios dos choques de nível, inclinação e sazonalidade")
    p.add_argument("--regioes", type=int, default=None, help="regiões por período (grafo)")
    p.add_argument("--alvo", choices=["tau", "direto", "global"], default="tau")
    p.add_argument("--kappa-min", type=float, default=1.0)
    p.add_argument("--rho-max", type=float, default=0.0)
    p.add_argument("--semanas-max", type=int, default=8)
    p.add_argument("--n-min", type=int, default=None)
    p.add_argument("--n-max", type=int, default=5000)
    p.add_argument("--custo-dia", type=float, default=0.0, help="custo de um dia, em unidades")
    a = p.parse_args()
    n_min = a.n_min or (2 * a.regioes if a.regioes else 20)
    passo = a.regioes if a.regioes else 2
    hip = dict(sig=tuple(a.sig_base))
    if a.efeito == "variavel":
        hip.update(phi=a.phi, sig_xi=a.sig_xi)
    fator = 1.0 - a.rho_max * (1.0 - a.kappa_min)
    linhas, otimo = dimensiona(a.delta, a.sigma, [S * j for j in range(1, a.semanas_max + 1)],
                               n_min, a.n_max, a.alfa, a.poder, c_d=a.custo_dia,
                               fator_pior_caso=fator, efeito=a.efeito, alvo=a.alvo,
                               regioes=a.regioes, passo=passo, **hip)
    print(f"{'T':>4} {'n*':>7} {'total':>9} {'custo':>10} {'poder':>7} {'MDE':>8}")
    for l in linhas:
        if l["viavel"]:
            print(f"{l['T']:4d} {l['n']:7d} {l['total']:9d} {l['custo']:10.0f} "
                  f"{l['poder']:7.3f} {l['mde']:8.4f}")
        else:
            print(f"{l['T']:4d} {'inviável':>7}")
    if otimo:
        print(f"\nSugestão: n* = {otimo['n']} unidades por período durante T* = {otimo['T']} "
              f"períodos (total {otimo['total']}), poder planejado {otimo['poder']:.3f}.")
    else:
        print("\nNenhuma duração da grade atinge o poder: aumente T, n_max ou o MDE.")


if __name__ == "__main__":
    main()
