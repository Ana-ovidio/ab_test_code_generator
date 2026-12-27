# -*- coding: utf-8 -*-
"""parte3_simulacao.py -- estudo de simulação da Seção 3.6.

Mede, por Monte Carlo, o erro tipo I e o poder nos tamanhos de amostra
calculados por parte3_dimensiona.py. Grava resultados/parte3_simulacao.json
e resultados/parte3_simulacao.csv.

Uso: python parte3_simulacao.py [--reps 10000] [--reps-emv 800] [--reps-grafo 4000]
"""
import argparse, json, os, sys, time
from multiprocessing import Pool
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit, logit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parte3_dimensiona as d3

# ------------------------------------------------------- valores de planejamento
SIGMA = 1.5                       # desvio-padrão dentro do grupo-dia
SIG_BASE = (0.10, 0.005, 0.05)    # choques de nível, inclinação e sazonalidade
MU1, NU1 = 10.0, 0.03
SAZ = np.array([-0.8, -1.2, -1.0, -0.4, 0.4, 1.4, 1.6])   # padrão semanal, soma zero
DELTA, ALFA, PODER = 0.10, 0.05, 0.80
PHI, SIG_XI, D0 = 0.7, 0.04, 0.30
R_REG, M_REG = 100, 10            # regiões por dia e tamanho da região-dia
TAU_D, TAU_V = 0.10, 0.10         # efeito global de 0,20
Z_CRIT = 1.959964


def linha_de_base(T, rng):
    """Tendência linear local mais sazonalidade semanal estocástica."""
    mu, nu = MU1, NU1
    g = list(SAZ[:6][::-1])                  # gama_t, gama_{t-1}, ...
    b = np.empty(T)
    for t in range(T):
        b[t] = mu + g[0]
        mu, nu = mu + nu + rng.normal(0, SIG_BASE[0]), nu + rng.normal(0, SIG_BASE[1])
        g = [-sum(g) + rng.normal(0, SIG_BASE[2])] + g[:5]
    return b


def trajetoria_efeito(T, taubar, d0, phi, sig_xi, rng):
    tau = np.empty(T)
    tau[0] = taubar + d0
    for t in range(1, T):
        tau[t] = taubar + phi * (tau[t - 1] - taubar) + rng.normal(0, sig_xi)
    return tau


def filtra(sis, ys, Hs, queima=0, difusa=None):
    """Filtro de Kalman; devolve estado e covariância finais e a log-verossimilhança.

    queima: períodos iniciais excluídos da verossimilhança; difusa: variância inicial.
    """
    T, Q, C, k = sis["T"], sis["Q"], sis["C"], sis["k"]
    a, P, ll = np.zeros(k), np.eye(k) * (difusa or d3.DIFUSA), 0.0
    for t in range(len(ys)):
        v = ys[t] - C @ a
        F = C @ P @ C.T + Hs[t]
        Fi = np.linalg.inv(F)
        K = P @ C.T @ Fi
        a = a + K @ v
        A = np.eye(k) - K @ C
        P = A @ P @ A.T + K @ Hs[t] @ K.T     # forma de Joseph
        P = (P + P.T) / 2
        if t >= queima:
            dF = np.linalg.det(F)
            if not np.isfinite(dF) or dF <= 0:
                return a, P, -1e10
            ll -= 0.5 * (np.log(dF) + v @ Fi @ v)
        if t < len(ys) - 1:
            a, P = T @ a, T @ P @ T.T + Q
    return a, P, ll


def rejeita(sis, ys, Hs, alvo):
    a, P, _ = filtra(sis, ys, Hs)
    l = sis["alvos"][alvo]
    return abs(l @ a) / np.sqrt(l @ P @ l) > Z_CRIT


def emv_variavel(ys, Hs):
    """Máxima verossimilhança dos cinco hiperparâmetros do modelo com efeito variável.

    A verossimilhança exclui os 8 primeiros períodos (estados difusos da linha de
    base) e usa variância inicial 1e4, que reduz o ruído numérico; o gradiente
    numérico usa passo 1e-4. Devolve o sistema estimado, a convergência, phi e sig_xi.
    """
    x0 = np.r_[np.log([0.05, 0.01, 0.10]), logit(0.5), np.log(0.02)]   # partida diferente dos valores verdadeiros
    lim = [(-9, 1)] * 3 + [(-4, 4), (-9, 1)]

    def nll(x):
        sis = d3.sistema("variavel", phi=expit(x[3]), sig=tuple(np.exp(x[:3])), sig_xi=np.exp(x[4]))
        return -filtra(sis, ys, Hs, queima=8, difusa=1e4)[2]

    r = minimize(nll, x0, method="L-BFGS-B", bounds=lim, options={"eps": 1e-4})
    phi, sx = float(expit(r.x[3])), float(np.exp(r.x[4]))
    return d3.sistema("variavel", phi=phi, sig=tuple(np.exp(r.x[:3])), sig_xi=sx), bool(r.success), phi, sx


# ------------------------------------------------------------ uma réplica, sem grafo
def replica_sem_grafo(arg):
    semente, n, T, taubar, d0, variavel, com_emv = arg
    rng = np.random.default_rng(semente)
    b = linha_de_base(T, rng)
    tau = trajetoria_efeito(T, taubar, d0, PHI, SIG_XI, rng) if variavel else np.full(T, taubar)
    n1 = rng.binomial(n, 0.5, size=T)
    n0 = n - n1
    y0 = b + rng.normal(0, SIGMA / np.sqrt(n0))
    y1 = b + tau + rng.normal(0, SIGMA / np.sqrt(n1))
    s0 = SIGMA ** 2 * rng.chisquare(n0 - 1) / (n0 - 1)
    s1 = SIGMA ** 2 * rng.chisquare(n1 - 1) / (n1 - 1)
    ys = np.column_stack([y0, y1])
    Hs = [np.diag([s0[t] / n0[t], s1[t] / n1[t]]) for t in range(T)]
    out = {}
    # modelo 1: diferença das médias agregadas, variância residual agregada
    N0, N1 = n0.sum(), n1.sum()
    m0, m1 = (n0 * y0).sum() / N0, (n1 * y1).sum() / N1
    sq = ((n0 - 1) * s0 + n0 * (y0 - m0) ** 2).sum() + ((n1 - 1) * s1 + n1 * (y1 - m1) ** 2).sum()
    out["m1"] = abs(m1 - m0) / np.sqrt(sq / (N0 + N1 - 2) * (1 / N0 + 1 / N1)) > Z_CRIT
    out["m3_const"] = rejeita(d3.sistema("constante", sig=SIG_BASE), ys, Hs, "tau")
    if variavel:
        out["m3_var"] = rejeita(d3.sistema("variavel", phi=PHI, sig=SIG_BASE, sig_xi=SIG_XI), ys, Hs, "tau")
        if com_emv:
            sis_e, ok, phi_e, sx_e = emv_variavel(ys, Hs)
            rej = rejeita(sis_e, ys, Hs, "tau")
            out.update(m3_var_emv=rej, emv_convergiu=ok, emv_sigxi_nulo=sx_e < 0.005,
                       m3_var_emv_e_sigxi_nulo=bool(rej and sx_e < 0.005), est_phi=phi_e, est_sig_xi=sx_e)
    return out


# ------------------------------------------------------------ uma réplica, com grafo
def exposicao(W, m_cand):
    """Fração tratada entre as demais unidades do bloco candidato de tamanho m_cand."""
    T, n = W.shape
    Wb = W.reshape(T, n // m_cand, m_cand)
    return ((Wb.sum(2, keepdims=True) - Wb) / (m_cand - 1)).reshape(T, n)


def replica_grafo(arg):
    semente, T, tD, tV, candidatos = arg
    rng = np.random.default_rng(semente)
    n = R_REG * M_REG
    b = linha_de_base(T, rng)
    W = rng.integers(0, 2, size=(T, n)).astype(float)
    Y = b[:, None] + tD * W + tV * exposicao(W, M_REG) + rng.normal(0, SIGMA, size=(T, n))
    out = {}
    sis = d3.sistema("constante", grafo=True, sig=SIG_BASE)
    for m_cand in candidatos:
        E = exposicao(W, m_cand)
        X = np.stack([np.ones_like(W), W, E], axis=2)           # T x n x 3
        XX = np.einsum("tni,tnj->tij", X, X)
        bt = np.linalg.solve(XX, np.einsum("tni,tn->ti", X, Y)[..., None])[..., 0]
        res = Y - np.einsum("tni,ti->tn", X, bt)
        s2 = (res ** 2).sum(1) / (n - 3)
        Hs = [s2[t] * np.linalg.inv(XX[t]) for t in range(T)]
        a, P, _ = filtra(sis, bt, Hs)
        for alvo in ("global", "direto"):
            l = sis["alvos"][alvo]
            out[f"{alvo}_m{m_cand}"] = abs(l @ a) / np.sqrt(l @ P @ l) > Z_CRIT
            out[f"est_{alvo}_m{m_cand}"] = float(l @ a)
    return out


def resume(lista):
    """Taxa de rejeição (chaves booleanas) ou média (chaves est_) e erro de Monte Carlo."""
    R, out = len(lista), {}
    for c in lista[0]:
        v = np.array([float(x[c]) for x in lista])
        if c.startswith("est_"):
            out[c] = dict(media=float(v.mean()), ep=float(v.std(ddof=1) / np.sqrt(R)), reps=R)
        else:
            p = float(v.mean())
            out[c] = dict(taxa=p, ep=float(np.sqrt(p * (1 - p) / R)), reps=R)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=10000)
    ap.add_argument("--reps-emv", type=int, default=800)
    ap.add_argument("--reps-grafo", type=int, default=4000)
    ap.add_argument("--saida", default="resultados")
    ap.add_argument("--processos", type=int, default=os.cpu_count() or 1)
    a = ap.parse_args()
    os.makedirs(a.saida, exist_ok=True)
    t0 = time.time()
    Ts = [7 * j for j in range(1, 9)]
    hip_c = dict(efeito="constante", sig=SIG_BASE)
    hip_v = dict(efeito="variavel", sig=SIG_BASE, phi=PHI, sig_xi=SIG_XI)
    # ------------------------------------------------------------ dimensionamento
    lin_c, _ = d3.dimensiona(DELTA, SIGMA, Ts, 20, 5000, ALFA, PODER, **hip_c)
    lin_v, _ = d3.dimensiona(DELTA, SIGMA, Ts, 20, 5000, ALFA, PODER, **hip_v)
    n_c = next(l["n"] for l in lin_c if l["T"] == 28)
    n_v = next(l["n"] for l in lin_v if l["T"] == 28)
    V_cv = d3.variancia(n_c, 28, SIGMA, **hip_v)          # desenho constante, efeito variável
    lin_g, ot_g = d3.dimensiona(TAU_D + TAU_V, SIGMA, Ts, 2 * R_REG, R_REG * M_REG, ALFA, PODER,
                                efeito="constante", alvo="global", regioes=R_REG, passo=R_REG, sig=SIG_BASE)
    T_g = ot_g["T"]
    kappa_fino = (5 - 1) / (M_REG - 1)
    lin_r, ot_r = d3.dimensiona(TAU_D + TAU_V, SIGMA, Ts, 2 * 200, 200 * 5, ALFA, PODER,
                                fator_pior_caso=kappa_fino, efeito="constante", alvo="global",
                                regioes=200, passo=200, sig=SIG_BASE)
    T_r = ot_r["T"]
    plano = dict(n_const=n_c, n_var=n_v, T=28, T_grafo=T_g, T_robusto=T_r, kappa_fino=kappa_fino,
                 poder_const_em_var=float(d3.poder_z(DELTA / np.sqrt(V_cv), ALFA)),
                 fronteira_const=lin_c, fronteira_var=lin_v, grafo=lin_g, grafo_robusto=lin_r)
    print("plano:", {k: v for k, v in plano.items() if not isinstance(v, list)}, flush=True)
    # ----------------------------------------------------------------- cenários
    sem = np.random.SeedSequence(20261207)
    cen = {}
    with Pool(a.processos) as pool:
        def roda(nome, func, args_base, reps):
            sementes = sem.spawn(1)[0].generate_state(reps)
            cen[nome] = resume(pool.map(func, [(int(s),) + args_base for s in sementes], chunksize=50))
            print(f"{nome}: {time.time() - t0:.0f} s", flush=True)

        roda("const_H0", replica_sem_grafo, (n_c, 28, 0.0, 0.0, False, False), a.reps)
        roda("const_H1", replica_sem_grafo, (n_c, 28, DELTA, 0.0, False, False), a.reps)
        for rot, d0 in (("flut", 0.0), ("novid", D0)):
            roda(f"var_{rot}_H0", replica_sem_grafo, (n_v, 28, 0.0, d0, True, False), a.reps)
            roda(f"var_{rot}_H1", replica_sem_grafo, (n_v, 28, DELTA, d0, True, False), a.reps)
            roda(f"var_{rot}_H0_emv", replica_sem_grafo, (n_v, 28, 0.0, d0, True, True), a.reps_emv)
            roda(f"var_{rot}_H1_emv", replica_sem_grafo, (n_v, 28, DELTA, d0, True, True), a.reps_emv)
        roda("var_flut_H1_nconst", replica_sem_grafo, (n_c, 28, DELTA, 0.0, True, False), a.reps)
        cand = (5, 10, 20)
        roda("grafo_H0", replica_grafo, (T_g, 0.0, 0.0, cand), a.reps_grafo)
        roda("grafo_H1", replica_grafo, (T_g, TAU_D, TAU_V, cand), a.reps_grafo)
        roda("grafo_H1_viz", replica_grafo, (T_g, 0.0, TAU_D + TAU_V, cand), a.reps_grafo)
        roda("grafo_H1_viz_rob", replica_grafo, (T_r, 0.0, TAU_D + TAU_V, (5,)), a.reps_grafo)
    # dispersão da linha de base em 28 dias (variância total do modelo 1)
    rng = np.random.default_rng(7)
    s2b = float(np.mean([linha_de_base(28, rng).var() for _ in range(4000)]))
    saida = dict(parametros=dict(sigma=SIGMA, sig_base=SIG_BASE, delta=DELTA, alfa=ALFA, poder=PODER,
                                 phi=PHI, sig_xi=SIG_XI, d0=D0, regioes=R_REG, m=M_REG,
                                 tau_D=TAU_D, tau_V=TAU_V, s2_base=s2b),
                 plano=plano, cenarios=cen, segundos=time.time() - t0)
    json.dump(saida, open(os.path.join(a.saida, "parte3_simulacao.json"), "w"), ensure_ascii=False, indent=1)
    with open(os.path.join(a.saida, "parte3_simulacao.csv"), "w", encoding="utf8") as f:
        f.write("cenario,analise,valor,erro_mc,replicas\n")
        for nome, r in cen.items():
            for c, v in r.items():
                f.write(f"{nome},{c},{v.get('taxa', v.get('media')):.5f},{v['ep']:.5f},{v['reps']}\n")
    print(f"fim: {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    main()
