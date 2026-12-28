"""Estudo de simulação da seção 1.5 (seis cenários) e verificação das tabelas."""
import ctypes, subprocess
from pathlib import Path
import numpy as np
from scipy.optimize import minimize

AQUI = Path(__file__).resolve().parent
if not (AQUI / "kf.so").exists():
    subprocess.run(["gcc", "-O3", "-march=native", "-shared", "-fPIC", str(AQUI / "kf.c"),
                    "-o", str(AQUI / "kf.so"), "-lm"], check=True)
_lib = ctypes.CDLL(str(AQUI / "kf.so"))
_pd = np.ctypeslib.ndpointer(np.float64, flags="C_CONTIGUOUS")
_lib.kf.restype = ctypes.c_double
_lib.kf.argtypes = [ctypes.c_int, ctypes.c_int, _pd, _pd, _pd, _pd, _pd,
                    ctypes.c_double, ctypes.c_int, _pd, _pd]

DIAS, S, TAU_BAR, SIGMA, UNIDADES = 30, 7, 0.25, 1.5, 400
NIVEL0, INCL0, SD_ETA, SD_ZETA = 10.0, 0.03, 0.30, 0.01
SEMANA = np.array([-1.0, -1.2, -0.9, -0.4, 0.7, 1.7, 1.1])   # segunda a domingo
GRADE_PHI = np.round(np.arange(0.02, 0.99, 0.02), 2)
KAPPA, DESCARTE = 1e4, 5
N_ALEAT = 16                      # inícios aleatórios adicionais na otimização de M3
REP_CONST, REP_DIN, REP_EE_N = 2000, 200, 100
# hiperparâmetros: desvios-padrão (sigma_eta, sigma_zeta, sigma_omega, sigma_xi) e logit(phi)
P0 = np.array([np.sqrt(0.02), np.sqrt(1e-4), np.sqrt(1e-3), np.sqrt(1e-3), np.log(0.7 / 0.3)])
LIM_DP, LIM_LOGVAR, LIM_LOGIT = (0.0, np.exp(1.5)), (-20.0, 3.0), (-4.0, 5.0)
CENARIOS = {"DC": ("D", "C"), "DN": ("D", "N"), "DQ": ("D", "Q"),
            "EC": ("E", "C"), "EN": ("E", "N"), "EQ": ("E", "Q")}


def efeito(forma, rng):
    t = np.arange(DIAS)
    if forma == "C":
        return np.full(DIAS, TAU_BAR)
    if forma == "Q":
        return TAU_BAR + 0.30 * np.clip(1 - t / 14, 0, None)
    d = np.empty(DIAS); d[0] = 0.30
    for k in range(1, DIAS):
        d[k] = 0.8 * d[k - 1] + rng.normal(0, 0.02)
    return TAU_BAR + d


def simular(seed, base, forma):
    """Devolve as estatísticas por dia e grupo (n, média, soma de quadrados) e tau_t."""
    rng = np.random.default_rng(seed)
    if base == "D":
        mu = NIVEL0 + INCL0 * np.arange(DIAS)
    else:
        mu, nu = np.empty(DIAS), np.empty(DIAS)
        mu[0], nu[0] = NIVEL0, INCL0
        for k in range(1, DIAS):
            nu[k] = nu[k - 1] + rng.normal(0, SD_ZETA)
            mu[k] = mu[k - 1] + nu[k - 1] + rng.normal(0, SD_ETA)
    tau = efeito(forma, rng)
    gamma = SEMANA[np.arange(DIAS) % 7]
    n, media, sq = np.zeros((DIAS, 2)), np.zeros((DIAS, 2)), np.zeros((DIAS, 2))
    for k in range(DIAS):
        nk = rng.poisson(UNIDADES * (1.3 if gamma[k] > 0 else 1.0))
        w = rng.binomial(1, 0.5, nk)
        y = mu[k] + gamma[k] + tau[k] * w + rng.normal(0, SIGMA, nk)
        for g in (0, 1):
            v = y[w == g]
            n[k, g], media[k, g], sq[k, g] = len(v), v.mean(), ((v - v.mean()) ** 2).sum()
    return (n, media, sq), tau


def _mqo(cel, d, colunas_w):
    """MQO nas médias por dia e grupo, ponderado por n (equivale ao MQO por unidade)."""
    n, media, sq = (x[:d].ravel() for x in cel)
    dia = np.repeat(np.arange(d), 2)
    w = np.tile([0.0, 1.0], d)
    X = np.column_stack(colunas_w(w, dia, n) + [np.ones(2 * d), dia + 1.0, np.eye(S)[dia % 7][:, 1:]])
    A = X.T @ (n[:, None] * X)
    Ai = np.linalg.pinv(A)
    b = Ai @ (X.T @ (n * media))
    rss = (n * (media - X @ b) ** 2).sum() + sq.sum()
    return b, Ai, rss, n.sum() - np.linalg.matrix_rank(A)


def linear_simples(cel, d):
    n, media, sq = (x[:d] for x in cel)
    N = n.sum(0); ybar = (n * media).sum(0) / N
    s2 = (sq.sum() + (n * (media - ybar) ** 2).sum()) / (N.sum() - 2)
    return ybar[1] - ybar[0], s2 * (1 / N).sum()


def determinista(cel, d):
    b, Ai, rss, gl = _mqo(cel, d, lambda w, dia, n: [w])
    return b[0], rss / gl * Ai[0, 0]


def m1(cel, d):
    n, media, sq = (x[:d] for x in cel)
    s2 = sq.sum() / (n.sum() - 2 * d)
    return media[d - 1, 1] - media[d - 1, 0], s2 * (1 / n[d - 1]).sum()


def m2(cel, d, centrar):
    def cols(phi):
        def f(w, dia, n):
            if centrar:
                p = n.reshape(-1, 2)[:, 1] / n.reshape(-1, 2).sum(1)
                w = w - p[dia]
            return [w, w * phi ** dia]
        return f
    ajustes = [(_mqo(cel, d, cols(p)), p) for p in GRADE_PHI]
    (b, Ai, rss, gl), phi = min(ajustes, key=lambda r: (r[0][2], r[1]))
    lam = np.zeros(len(b)); lam[0], lam[1] = 1.0, phi ** (d - 1)
    s2 = rss / gl
    return lam @ b, s2 * lam @ Ai @ lam, b[0], s2 * Ai[0, 0], phi


def _kalman(Y, H, T, RQR, C):
    m = len(T); a = np.empty(m); P = np.empty((m, m))
    ll = _lib.kf(len(Y), m, Y, H, T, RQR, C, KAPPA, DESCARTE, a, P.reshape(-1))
    return ll, a, P


def _matrizes(p, dinamico):
    M = S + 3 if dinamico else S + 2
    itau = S + 1
    T = np.zeros((M, M))
    T[0, 0] = T[0, 1] = T[1, 1] = 1.0
    T[2, 2:S + 1] = -1.0
    for j in range(3, S + 1):
        T[j, j - 1] = 1.0
    Q = np.zeros((M, M))
    for i, k in ((0, 0), (1, 1), (2, 2)):
        Q[i, i] = p[k] ** 2
    C = np.zeros((2, M)); C[:, 0] = C[:, 2] = 1.0; C[1, itau] = 1.0
    if dinamico:
        phi = 1 / (1 + np.exp(-p[4])); ib = S + 2
        T[itau, itau], T[itau, ib], T[ib, ib] = phi, 1 - phi, 1.0
        Q[itau, itau] = p[3] ** 2
    else:
        T[itau, itau] = 1.0
    return T, Q, C


def _ajustar(cel, d, p0, dinamico, inicios_phi=(), semente=None, n_aleat=N_ALEAT, escala="dp"):
    """Máxima verossimilhança por L-BFGS-B. Parte de p0, dos inícios fixos em phi e, se há
    semente, de n_aleat inícios aleatórios; devolve também a solução só dos inícios fixos.
    escala="dp" otimiza nos desvios-padrão (limite inferior zero), como no estudo;
    escala="log" otimiza em log sigma^2 e serve apenas à comparação de checagem_inicios."""
    n, media, sq = (x[:d] for x in cel)
    Y = np.ascontiguousarray(media); H = np.ascontiguousarray(sq / (n - 1) / n)
    k = 4 if dinamico else 3
    if escala == "dp":
        ida = volta = lambda q: q
        lim = [LIM_DP] * k
    else:
        ida = lambda q: np.r_[2 * np.log(np.maximum(q[:k], 1e-10)), q[k:]]
        volta = lambda q: np.r_[np.exp(q[:k] / 2), q[k:]]
        lim = [LIM_LOGVAR] * k
    lim = lim + ([LIM_LOGIT] if dinamico else [])
    f = lambda q: min(-_kalman(Y, H, *_matrizes(volta(q), dinamico))[0], 1e12)
    otimiza = lambda q: minimize(f, ida(np.asarray(q, float)), method="L-BFGS-B", bounds=lim)
    p = np.asarray(p0, float)
    p_fixos = p
    if d > DESCARTE + 1:
        inicios = [p]
        for phi0 in inicios_phi:
            q = P0.copy(); q[4] = np.log(phi0 / (1 - phi0)); inicios.append(q)
        sol = [otimiza(q) for q in inicios]
        p_fixos = volta(min(sol, key=lambda r: r.fun).x)
        if semente is not None:
            rng = np.random.default_rng(semente)
            for _ in range(n_aleat):
                dp = np.exp(rng.uniform(-14, 0, 4) / 2)       # log sigma^2 uniforme em [-14, 0]
                logit = rng.uniform(-3.5, 4.5)
                sol.append(otimiza(np.r_[dp, logit] if dinamico else dp[:3]))
        p = volta(min(sol, key=lambda r: r.fun).x)
    ll, a, P = _kalman(Y, H, *_matrizes(p, dinamico))
    return a, P, p, p_fixos, ll


def _filtrar(cel, d, p, dinamico=True):
    n, media, sq = (x[:d] for x in cel)
    return _kalman(np.ascontiguousarray(media), np.ascontiguousarray(sq / (n - 1) / n), *_matrizes(p, dinamico))


P0_CONST = P0[:3].copy()
N_ALEAT_CONST = 4                 # inícios aleatórios do espaço de estados com tau constante


def estados_constante(cel, d, p0=P0_CONST, semente=None):
    a, P, p = _ajustar(cel, d, p0, False, (), semente, N_ALEAT_CONST)[:3]
    return a[S + 1], P[S + 1, S + 1], p


def m3(cel, d, p0=P0, semente=None, n_aleat=N_ALEAT, escala="dp"):
    a, P, p, pf, ll = _ajustar(cel, d, p0, True, (0.3, 0.6, 0.85, 0.95), semente, n_aleat, escala)
    i, j = S + 1, S + 2
    return a[i], P[i, i], a[j], P[j, j], p, pf, ll


def diario(args):
    """Trajetória dos 30 dias da primeira repetição (semente 5000) de um cenário."""
    nome, seed = args
    cel, tau = simular(seed, *CENARIOS[nome])
    linhas, p, pc = [], P0.copy(), P0_CONST.copy()
    for d in range(1, DIAS + 1):
        r = {"cenario": nome, "dia": d, "tau_t": tau[d - 1]}
        r["tau_M1"], r["var_M1"] = m1(cel, d)
        for k, c in (("M2", False), ("M2c", True)):
            r[f"tau_{k}"], r[f"var_{k}"] = m2(cel, d, c)[:2]
        r["tau_M3"], r["var_M3"], _, _, p = m3(cel, d, p, 30_000 + d)[:5]
        r["tau_simples"], r["var_simples"] = linear_simples(cel, d)
        r["tau_det"], r["var_det"] = determinista(cel, d)
        r["tau_ee"], r["var_ee"], pc = estados_constante(cel, d, pc, 30_000 + d)
        r["phi_M3"] = 1 / (1 + np.exp(-p[4]))
        r["phi_M2"] = m2(cel, d, False)[4]
        linhas.append(r)
    return linhas


def repeticao(args):
    """Estimativas do último dia em uma repetição."""
    nome, r = args
    base, forma = CENARIOS[nome]
    cel, tau = simular(5000 + r, base, forma)
    lin = {"cenario": nome, "rep": r, "tau30": tau[-1], "taumed": tau.mean()}
    if forma == "C":
        lin["tau_simples"], lin["var_simples"] = linear_simples(cel, DIAS)
        lin["tau_det"], lin["var_det"] = determinista(cel, DIAS)
        lin["tau_ee"], lin["var_ee"], _ = estados_constante(cel, DIAS, semente=10_000 + r)
    elif forma == "N" and r < REP_EE_N:
        # efeito variável: o que os modelos com tau constante estimam
        lin["tau_ee"], lin["var_ee"], _ = estados_constante(cel, DIAS, semente=10_000 + r)
    if r < REP_DIN:
        lin["tau_M1"], lin["var_M1"] = m1(cel, DIAS)
        for k, c in (("M2", False), ("M2c", True)):
            t, v, b, vb, phi = m2(cel, DIAS, c)
            lin.update({f"tau_{k}": t, f"var_{k}": v, f"bar_{k}": b, f"varbar_{k}": vb})
        t, v, b, vb, p, pf, ll = m3(cel, DIAS, semente=10_000 + r)
        lin.update({"tau_M3": t, "var_M3": v, "bar_M3": b, "varbar_M3": vb,
                    "phi_M3": 1 / (1 + np.exp(-p[4])), "ll_M3": ll})
        # mesma repetição apenas com os cinco inícios fixos, para medir o ganho dos aleatórios
        llf, a, P = _filtrar(cel, DIAS, pf)
        lin.update({"tau_M3f": a[S + 1], "var_M3f": P[S + 1, S + 1], "bar_M3f": a[S + 2],
                    "varbar_M3f": P[S + 2, S + 2], "phi_M3f": 1 / (1 + np.exp(-pf[4])), "ll_M3f": llf})
    return lin


def checagem_inicios(args):
    """M3 com o procedimento do estudo, com 48 inícios aleatórios e com a escala log sigma^2."""
    nome, r = args
    cel, _ = simular(5000 + r, *CENARIOS[nome])
    lin = {"cenario": nome, "rep": r}
    for rotulo, n_aleat, escala in (("dp16", N_ALEAT, "dp"), ("dp48", 48, "dp"), ("log16", N_ALEAT, "log")):
        t, v, b, vb, p, pf, ll = m3(cel, DIAS, P0, 10_000 + r, n_aleat, escala)
        lin.update({f"ll_{rotulo}": ll, f"tau_{rotulo}": t, f"var_{rotulo}": v, f"bar_{rotulo}": b})
    return lin


def resumo(mc):
    z = 1.96
    for nome, g in mc.groupby("cenario", sort=False):
        if nome[1] == "C":
            for k in ("simples", "det", "ee"):
                e = g[f"tau_{k}"] - g.tau30
                print(f"{nome} {k:7s} R={len(g)} media={g[f'tau_{k}'].mean():.3f} REQM={np.sqrt((e**2).mean()):.3f} "
                      f"razao={g[f'var_{k}'].mean() / g[f'tau_{k}'].var():.2f} cob={100 * (e.abs() <= z * np.sqrt(g[f'var_{k}'])).mean():.1f}")
        h = g[g.rep < REP_DIN]
        for k in ("M1", "M2", "M2c", "M3", "M3f"):
            e = h[f"tau_{k}"] - h.tau30
            s = f"{nome} {k:4s} t30 REQM={np.sqrt((e**2).mean()):.3f} cob={100 * (e.abs() <= z * np.sqrt(h[f'var_{k}'])).mean():.1f}"
            if k != "M1" and f"bar_{k}" in h:
                b = h[f"bar_{k}"] - TAU_BAR
                s += (f" | bar med={b.abs().median():.3f} >0,10={100 * (b.abs() > .1).mean():.1f} "
                      f"cob={100 * (b.abs() <= z * np.sqrt(h[f'varbar_{k}'])).mean():.1f}")
            print(s)


if __name__ == "__main__":
    import time, multiprocessing as mp, pandas as pd
    t0 = time.time()
    with mp.get_context("fork").Pool(2) as pool:
        dia = pd.DataFrame([x for bloco in pool.map(diario, [(c, 5000) for c in CENARIOS]) for x in bloco])
        dia.to_csv("estimativas_diarias_cap1.csv", index=False)
        print("diario", round(time.time() - t0), "s", flush=True)
        tarefas = [(c, r) for c in CENARIOS for r in range(REP_CONST if c[1] == "C" else REP_DIN)]
        tarefas.sort(key=lambda x: x[1])          # mistura tarefas longas e curtas entre os processos
        mc = pd.DataFrame(pool.map(repeticao, tarefas, chunksize=4))
        mc = mc.sort_values(["cenario", "rep"], kind="stable").reset_index(drop=True)
        mc.to_csv("monte_carlo_cap1.csv", index=False)
        print("monte carlo", round(time.time() - t0), "s", flush=True)
        chk = pd.DataFrame(pool.map(checagem_inicios, [(c, r) for c in CENARIOS for r in range(20)], chunksize=2))
        chk.to_csv("checagem_inicios_cap1.csv", index=False)
        print("checagem", round(time.time() - t0), "s", flush=True)
    resumo(mc)
    en = mc[(mc.cenario == "EN") & (mc.rep < REP_EE_N)]
    z = 1.96
    print(f"EN ee constante: media={en.tau_ee.mean():.4f} efeito medio={en.taumed.mean():.4f} "
          f"cob tau_bar={100 * ((en.tau_ee - TAU_BAR).abs() <= z * np.sqrt(en.var_ee)).mean():.1f}")
    # análise de sensibilidade: excluir 8 períodos da verossimilhança em vez de 5
    DESCARTE = 8
    with mp.get_context("fork").Pool(2) as pool:
        s8 = pd.DataFrame(pool.map(repeticao, [(c, r) for c in CENARIOS for r in range(REP_DIN)], chunksize=4))
    s8.to_csv("monte_carlo_descarte8_cap1.csv", index=False)
    print("descarte 8")
    resumo(s8)
    print("total", round(time.time() - t0), "s")
