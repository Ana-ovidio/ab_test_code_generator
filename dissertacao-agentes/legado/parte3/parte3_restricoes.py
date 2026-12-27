# -*- coding: utf-8 -*-
"""parte3_restricoes.py -- dimensionamento com as duas restrições verificadas
por simulação (Seções 3.3 e 3.6).

Um desenho (n, T, c) só é aceito se, em uma amostra de réplicas independente
da calibração,
  limite superior de 95% do erro tipo I simulado <= alfa   e
  limite inferior de 95% do poder simulado      >= poder.
O valor crítico c é calibrado em réplicas sem efeito; as fórmulas de
parte3_dimensiona.py fornecem o ponto de partida e a atualização de n.

Uso: python parte3_restricoes.py [--saida resultados] [--reps 10000]
         [--reps-emv-cal 2000] [--reps-emv 1000] [--so-emv]
"""
import argparse, json, os, sys, time
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")          # um fio por processo: o paralelismo é o do Pool
from multiprocessing import Pool
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit, logit
from scipy.stats import norm

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parte3_dimensiona as d3
from parte3_simulacao import (SIGMA, SIG_BASE, MU1, NU1, SAZ, DELTA, ALFA, PODER, PHI, SIG_XI, D0,
                              R_REG, M_REG, TAU_D, TAU_V, Z_CRIT, linha_de_base, exposicao)

N_MIN, N_MAX, PASSO = 20, 5000, 2
C_U, C_D = 1.0, 200.0
TS = [7 * j for j in range(1, 9)]


# ------------------------------------------------------------ filtro em lote
def filtra_lote(Tm, Q, C, ys, Hs, queima=0, difusa=None):
    """Filtro de Kalman para um lote de B séries (ou de B sistemas).

    Tm, Q: (k,k) ou (B,k,k); ys: (T,p) ou (B,T,p); Hs: (T,p,p) ou (B,T,p,p).
    Devolve estado (B,k), covariância (B,k,k) e log-verossimilhança (B,).
    """
    k = C.shape[1]
    B = max(Tm.shape[0] if Tm.ndim == 3 else 1, ys.shape[0] if ys.ndim == 3 else 1)
    n_per = ys.shape[-2]
    a = np.zeros((B, k))
    P = np.broadcast_to(np.eye(k) * (difusa or d3.DIFUSA), (B, k, k)).copy()
    ll = np.zeros(B)
    Ct, I = C.T, np.eye(k)
    for t in range(n_per):
        y, H = ys[..., t, :], Hs[..., t, :, :]
        v = y - a @ Ct
        F = C @ P @ Ct + H
        Fi = np.linalg.inv(F)
        K = P @ Ct @ Fi
        a = a + (K @ v[..., None])[..., 0]
        A = I - K @ C
        P = A @ P @ np.swapaxes(A, 1, 2) + K @ H @ np.swapaxes(K, 1, 2)      # forma de Joseph
        P = (P + np.swapaxes(P, 1, 2)) / 2
        if t >= queima:
            dF = np.linalg.det(F)
            ruim = ~np.isfinite(dF) | (dF <= 0)
            ll -= 0.5 * (np.log(np.where(ruim, 1.0, dF)) + np.einsum("bi,bij,bj->b", v, Fi, v))
            ll[ruim] = -1e10
        if t < n_per - 1:
            a = (Tm @ a[..., None])[..., 0]
            P = Tm @ P @ np.swapaxes(Tm, -1, -2) + Q
    return a, P, ll


def z_lote(sis, ys, Hs, alvo="tau"):
    a, P, _ = filtra_lote(sis["T"], sis["Q"], sis["C"], ys, Hs)
    l = sis["alvos"][alvo]
    return (a @ l) / np.sqrt(np.einsum("i,bij,j->b", l, P, l))


# ------------------------------------------------------- dados sem grafo, em lote
def gera_sem_grafo(rng, R, n, T, variavel, d0):
    """Médias diárias dos dois grupos sem efeito médio (tau_bar = 0) e suas variâncias."""
    mu, nu = np.full(R, MU1), np.full(R, NU1)
    g = np.tile(SAZ[:6][::-1], (R, 1))
    b = np.empty((R, T))
    for t in range(T):
        b[:, t] = mu + g[:, 0]
        mu, nu = mu + nu + rng.normal(0, SIG_BASE[0], R), nu + rng.normal(0, SIG_BASE[1], R)
        g = np.column_stack([-g.sum(1) + rng.normal(0, SIG_BASE[2], R), g[:, :5]])
    dev = np.zeros((R, T))
    if variavel:
        dev[:, 0] = d0
        for t in range(1, T):
            dev[:, t] = PHI * dev[:, t - 1] + rng.normal(0, SIG_XI, R)
    n1 = rng.binomial(n, 0.5, size=(R, T))
    n0 = n - n1
    y0 = b + rng.normal(0, SIGMA / np.sqrt(n0))
    y1 = b + dev + rng.normal(0, SIGMA / np.sqrt(n1))
    s0 = SIGMA ** 2 * rng.chisquare(n0 - 1) / (n0 - 1)
    s1 = SIGMA ** 2 * rng.chisquare(n1 - 1) / (n1 - 1)
    ys = np.stack([y0, y1], axis=2)
    Hs = np.zeros((R, T, 2, 2))
    Hs[:, :, 0, 0], Hs[:, :, 1, 1] = s0 / n0, s1 / n1
    return ys, Hs


def com_efeito(ys, delta):
    y = ys.copy()
    y[:, :, 1] += delta
    return y


# ----------------------------------- máxima verossimilhança com gradiente em lote
def _sistemas(xs):
    ss = [d3.sistema("variavel", phi=expit(x[3]), sig=tuple(np.exp(x[:3])), sig_xi=np.exp(x[4])) for x in xs]
    return np.stack([s["T"] for s in ss]), np.stack([s["Q"] for s in ss]), ss[0]["C"]


def emv_z(arg):
    """Estima os cinco hiperparâmetros e devolve a estatística z do efeito de longo prazo."""
    y, H = arg
    x0 = np.r_[np.log([0.05, 0.01, 0.10]), logit(0.5), np.log(0.02)]
    lim = [(-9, 1)] * 3 + [(-4, 4), (-9, 1)]
    eps = 1e-4

    def nll(x):                                   # valor e gradiente em um único lote
        xs = np.vstack([x, x + eps * np.eye(5)])
        Tm, Q, C = _sistemas(xs)
        f = -filtra_lote(Tm, Q, C, y, H, queima=8, difusa=1e4)[2]
        return f[0], (f[1:] - f[0]) / eps

    r = minimize(nll, x0, jac=True, method="L-BFGS-B", bounds=lim)
    sis = d3.sistema("variavel", phi=float(expit(r.x[3])), sig=tuple(np.exp(r.x[:3])), sig_xi=float(np.exp(r.x[4])))
    return float(z_lote(sis, y, H)[0]), bool(r.success)


# ------------------------------------------------------------- dados com grafo
def z_grafo(arg):
    """z do efeito global sem efeito e com efeito, para cada grafo candidato.

    Devolve matriz (candidatos, 3): sem efeito; efeito dividido entre direto e
    vizinhança; todo o efeito transmitido pelos vizinhos.
    """
    semente, T, candidatos = arg
    rng = np.random.default_rng(semente)
    n = R_REG * M_REG
    b = linha_de_base(T, rng)
    W = rng.integers(0, 2, size=(T, n)).astype(float)
    Ev = exposicao(W, M_REG)
    Y0 = b[:, None] + rng.normal(0, SIGMA, size=(T, n))
    sinais = (0.0, TAU_D * W + TAU_V * Ev, (TAU_D + TAU_V) * Ev)
    sis = d3.sistema("constante", grafo=True, sig=SIG_BASE)
    l = sis["alvos"]["global"]
    out = np.empty((len(candidatos), 3))
    for i, m_cand in enumerate(candidatos):
        X = np.stack([np.ones_like(W), W, exposicao(W, m_cand)], axis=2)
        XXi = np.linalg.inv(np.einsum("tni,tnj->tij", X, X))
        for j, s in enumerate(sinais):
            Y = Y0 + s
            bt = np.einsum("tij,tnj,tn->ti", XXi, X, Y)
            s2 = ((Y - np.einsum("tni,ti->tn", X, bt)) ** 2).sum(1) / (n - 3)
            a, P, _ = filtra_lote(sis["T"], sis["Q"], sis["C"], bt, s2[:, None, None] * XXi)
            out[i, j] = (a[0] @ l) / np.sqrt(l @ P[0] @ l)
    return out


# ------------------------------------------------------------------- cenários
class Cenario:
    """Um cenário sabe gerar as estatísticas z e calcular o desenho pelas fórmulas."""

    def __init__(self, nome, tipo, pool=None, d0=0.0, cand=None, sinal=1, alfa_c=0.04, poder_c=0.82):
        self.nome, self.tipo, self.pool, self.d0 = nome, tipo, pool, d0
        self.cand, self.sinal = cand, sinal
        self.alfa_c, self.poder_c = alfa_c, poder_c
        self.hip = dict(efeito="constante", sig=SIG_BASE)
        if tipo in ("variavel", "emv"):
            self.hip = dict(efeito="variavel", sig=SIG_BASE, phi=PHI, sig_xi=SIG_XI)

    # estatísticas z sem efeito e com efeito igual ao MDE, em R réplicas
    def estat(self, des, R, semente, so_h0=False):
        n, T = des
        if self.tipo == "grafo":
            sem = np.random.SeedSequence(semente).generate_state(R)
            z = np.array(self.pool.map(z_grafo, [(int(s), T, (self.cand,)) for s in sem], chunksize=50))
            return z[:, 0, 0], z[:, 0, self.sinal]
        rng = np.random.default_rng(semente)
        ys, Hs = gera_sem_grafo(rng, R, n, T, self.tipo != "constante", self.d0)
        if self.tipo == "emv":
            f = lambda y: np.array([r[0] for r in self.pool.map(emv_z, [(y[i], Hs[i]) for i in range(R)], chunksize=20)])
            return f(ys), (None if so_h0 else f(com_efeito(ys, DELTA)))
        sis = d3.sistema(**self.hip)
        return z_lote(sis, ys, Hs), z_lote(sis, com_efeito(ys, DELTA), Hs)

    # desenho pelas fórmulas, para valor crítico c e poder-alvo
    def formula(self, T, crit, poder):
        if self.tipo == "grafo":
            r, m = R_REG * M_REG // self.cand, self.cand
            kappa = min(1.0, (m - 1) / (M_REG - 1))
            d_ef = (TAU_D + kappa * TAU_V) if self.sinal == 1 else kappa * (TAU_D + TAU_V)
            for Tg in TS:
                if Tg >= T and d3.poder_z(d_ef / np.sqrt(4 * SIGMA ** 2 / (r * Tg)), crit=crit) >= poder:
                    return (R_REG * M_REG, Tg)
            return None
        n, _ = d3.n_minimo(T, DELTA, N_MIN, N_MAX, ALFA, poder, PASSO, crit=crit, sigma=SIGMA, **self.hip)
        return None if n is None else (n, T)

    def proximo(self, des, crit, poder_obs):
        """Desenho seguinte quando o poder simulado ficou abaixo do exigido.

        O efeito padronizado observado, crit + z(poder_obs), corrige o das fórmulas
        por um fator k; o novo n é o menor que atinge o poder-alvo com delta * k.
        """
        n, T = des
        if self.tipo == "grafo":
            return (n, T + 7) if T + 7 <= TS[-1] else None
        th_obs = crit + norm.ppf(min(max(poder_obs, 1e-3), 1 - 1e-3))
        k = th_obs * np.sqrt(d3.variancia(n, T, SIGMA, **self.hip)) / DELTA
        n2, _ = d3.n_minimo(T, DELTA * min(k, 1.0), N_MIN, N_MAX, ALFA, self.poder_c, PASSO, crit=crit,
                            sigma=SIGMA, **self.hip)
        if n2 is None:
            return None
        if n2 <= n:                               # fórmulas não pedem aumento: escala n pelo quadrado da razão
            fator = ((crit + norm.ppf(self.poder_c)) / th_obs) ** 2
            n2 = max(n + PASSO, int(np.ceil(n * fator / PASSO) * PASSO))
        return (n2, T) if n2 <= N_MAX else None


def taxa(z, c):
    p = float(np.mean(np.abs(z) > c))
    ep = float(np.sqrt(p * (1 - p) / len(z)))
    return p, ep


def dimensiona_restrito(cen, T, sem, R_cal, R_ver, max_it=8):
    """Calibra c, atualiza o desenho pelas fórmulas e verifica as duas restrições."""
    sementes = iter(sem.generate_state(4 * max_it))
    des = cen.formula(T, Z_CRIT, PODER)                      # ponto de partida: fórmulas, c = 1,96
    out = dict(cenario=cen.nome, T=T, inicial=des, aceito=False, passos=[])
    if des is None:
        return dict(out, motivo="fórmulas: poder não atingido")
    c = None
    for _ in range(max_it):
        if c is None:                                         # calibração do valor crítico
            z0, z1 = cen.estat(des, R_cal, int(next(sementes)), so_h0=cen.tipo == "emv")
            if "erro_inicial" not in out:
                out["erro_inicial"] = taxa(z0, Z_CRIT)
                out["poder_inicial"] = taxa(z1, Z_CRIT) if z1 is not None else None
            c = max(Z_CRIT, float(np.quantile(np.abs(z0), 1 - cen.alfa_c)))
            novo = cen.formula(des[1], c, cen.poder_c)
            if novo is None:
                return dict(out, c=c, motivo="fórmulas com c calibrado: poder não atingido")
            des = (max(des[0], novo[0]), max(des[1], novo[1]))
        z0, z1 = cen.estat(des, R_ver, int(next(sementes)))   # verificação independente
        (e, ep_e), (p, ep_p) = taxa(z0, c), taxa(z1, c)
        ls, li = e + 1.96 * ep_e, p - 1.96 * ep_p
        out["passos"].append(dict(n=des[0], T=des[1], c=c, erro=e, erro_ls=ls, poder=p, poder_li=li))
        print(f"   {cen.nome}: {out['passos'][-1]}", flush=True)
        if ls <= ALFA and li >= PODER:
            return dict(out, aceito=True, n=des[0], T_final=des[1], c=c, erro=e, erro_ep=ep_e, erro_ls=ls,
                        poder=p, poder_ep=ep_p, poder_li=li, custo=C_U * des[0] * des[1] + C_D * des[1])
        if ls > ALFA:
            c = None                                          # recalibra no desenho atual
        if li < PODER:
            des = cen.proximo(des, out['passos'][-1]['c'], p)
            if des is None:
                return dict(out, c=out["passos"][-1]["c"], motivo="limite de n ou de T atingido")
    return dict(out, motivo="número máximo de iterações")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--saida", default="resultados")
    ap.add_argument("--reps", type=int, default=10000)
    ap.add_argument("--reps-emv-cal", type=int, default=2000)
    ap.add_argument("--reps-emv", type=int, default=1000)
    ap.add_argument("--processos", type=int, default=os.cpu_count() or 1)
    ap.add_argument("--so-emv", action="store_true", help="refaz apenas os cenários com hiperparâmetros estimados")
    a = ap.parse_args()
    os.makedirs(a.saida, exist_ok=True)
    arq = os.path.join(a.saida, "parte3_restricoes.json")
    t0 = time.time()
    raiz = np.random.SeedSequence(20261208)
    alfa_e, poder_e = 0.025, 0.86          # alvos internos com hiperparâmetros estimados (menos réplicas)
    res = json.load(open(arq)) if a.so_emv else dict(fronteira={}, cenarios={})
    res["parametros"] = dict(alfa=ALFA, poder=PODER, alfa_c=0.04, poder_c=0.82, alfa_c_emv=alfa_e, poder_c_emv=poder_e,
                             reps=a.reps, reps_emv_cal=a.reps_emv_cal, reps_emv=a.reps_emv, c_u=C_U, c_d=C_D,
                             n_min=N_MIN, n_max=N_MAX, passo=PASSO)

    def grava():
        json.dump(res, open(arq, "w"), ensure_ascii=False, indent=1)

    with Pool(a.processos) as pool:
        if not a.so_emv:
            for nome, tipo in (("constante", "constante"), ("variavel", "variavel")):
                cen = Cenario(nome, tipo)
                res["fronteira"][nome] = [dimensiona_restrito(cen, T, raiz.spawn(1)[0], a.reps, a.reps) for T in TS]
                print(f"fronteira {nome}: {time.time() - t0:.0f} s", flush=True); grava()
            lista = [(Cenario("novidade", "variavel", d0=D0), 28),
                     (Cenario("grafo_conhecido", "grafo", pool, cand=M_REG, sinal=1), 7),
                     (Cenario("grafo_fino_pior_caso", "grafo", pool, cand=5, sinal=2), 7),
                     (Cenario("grafo_grosso", "grafo", pool, cand=20, sinal=1), 7)]
            for cen, T in lista:
                res["cenarios"][cen.nome] = dimensiona_restrito(cen, T, raiz.spawn(1)[0], a.reps, a.reps)
                print(f"{cen.nome}: {time.time() - t0:.0f} s", flush=True); grava()
        raiz_e = np.random.SeedSequence(20261209)
        for T in (28, 42, 56):
            cen = Cenario(f"emv_T{T}", "emv", pool, alfa_c=alfa_e, poder_c=poder_e)
            res["cenarios"][cen.nome] = dimensiona_restrito(cen, T, raiz_e.spawn(1)[0], a.reps_emv_cal, a.reps_emv, max_it=4)
            print(f"{cen.nome}: {time.time() - t0:.0f} s", flush=True); grava()
    res["segundos"] = res.get("segundos", 0) + time.time() - t0
    grava()
    print(f"fim: {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    main()
