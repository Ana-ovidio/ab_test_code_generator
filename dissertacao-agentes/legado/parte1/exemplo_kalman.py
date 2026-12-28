"""
Exemplo numérico ilustrativo do filtro de Kalman (Seção 1.3).

Modelo reduzido de (41): nível local (passeio aleatório), sem inclinação e sem
sazonalidade, efeito tau constante, forma agregada por grupo (47)-(48).

    estado      alpha_t = (mu_t, tau)'
    transição   mu_{t+1} = mu_t + eta_t,   eta_t ~ N(0, s2_eta);  tau_{t+1} = tau_t
    observação  Y_t = (Ybar_{0,t}, Ybar_{1,t})' = C alpha_t + eps_t,  H = diag(h0, h1)

Gera os dados, roda o filtro, confere as contas do período 2 em frações exatas,
imprime as tabelas do texto e salva as figuras em figuras/.

Uso: python3 exemplo_kalman.py
"""
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

# ----------------------------------------------------------------------
# Parâmetros (conhecidos por construção do exemplo)
# ----------------------------------------------------------------------
SEMENTE = 53
T_PER = 6                 # períodos observados; t0 = 1 (sem período pré-experimento)
TAU = 0.25                # efeito verdadeiro
MU1 = 10.0                # nível no primeiro período
S2_EPS = 2.25             # variância individual (sigma_eps = 1,5, como na seção 1.1.5)
N_GRUPO = 45              # unidades por grupo em cada período
H_GRUPO = S2_EPS / N_GRUPO   # = 0,05
S2_ETA = 0.10             # variância do choque do nível

C = np.array([[1.0, 0.0], [1.0, 1.0]])
TT = np.eye(2)
R = np.array([[1.0], [0.0]])
RQR = S2_ETA * (R @ R.T)

# ----------------------------------------------------------------------
# Paleta da dissertação
# ----------------------------------------------------------------------
COR = {
    "controle": "#7E6BBF", "controle_claro": "#ECE8F6",
    "tratado": "#FF7822", "tratado_claro": "#FFE8D9",
    "ee": "#3E8F82",          # espaço de estados (M3 nas Figuras 2-4)
    "m1": "#C8963E",          # contraste por período (M1)
    "ref": "#8FA89D",         # valor verdadeiro
    "texto": "#333333", "grade": "#E6E6E6", "eixo": "#595959",
}


# ----------------------------------------------------------------------
# Dados
# ----------------------------------------------------------------------
def gerar_dados(semente=SEMENTE):
    rng = np.random.default_rng(semente)
    mu = MU1 + np.concatenate([[0.0], np.cumsum(rng.normal(0, np.sqrt(S2_ETA), T_PER - 1))])
    eps = rng.normal(0, np.sqrt(H_GRUPO), (T_PER, 2))
    y0 = np.round(mu + eps[:, 0], 2)
    y1 = np.round(mu + TAU + eps[:, 1], 2)
    return np.round(mu, 2), np.c_[y0, y1]


# ----------------------------------------------------------------------
# Filtro de Kalman com inicialização difusa exata no primeiro período
# ----------------------------------------------------------------------
def filtro(Y, H_seq, kappa=None, pre=0):
    """Retorna dicionário com a_pred, P_pred, v, F, K, a_filt, P_filt por período.

    kappa=None usa o limite difuso exato (K_1 = C^{-1}) quando a primeira
    observação já tem tratamento; caso contrário usa P_{1|0} = kappa I.
    pre = número de períodos iniciais sem tratamento (I{t >= t0} = 0).
    """
    n = len(Y)
    res = {k: [] for k in ("a_pred", "P_pred", "v", "F", "K", "a_filt", "P_filt", "C")}
    a, P = np.zeros(2), None
    for t in range(n):
        Ct = C.copy()
        if t < pre:
            Ct[1, 1] = 0.0
        H = np.diag(H_seq[t])
        if t == 0 and kappa is None and pre == 0:
            Cinv = np.linalg.inv(Ct)
            a_pred, P_pred = np.zeros(2), np.full((2, 2), np.inf)
            v, F, K = Y[0] - Ct @ a_pred, np.full((2, 2), np.inf), Cinv
            a, P = Cinv @ Y[0], Cinv @ H @ Cinv.T
        else:
            if t == 0:
                a_pred, P_pred = np.zeros(2), (kappa or 1e8) * np.eye(2)
            else:
                a_pred, P_pred = TT @ a, TT @ P @ TT.T + RQR            # (49)
            v = Y[t] - Ct @ a_pred                                    # (50)
            F = Ct @ P_pred @ Ct.T + H
            K = P_pred @ Ct.T @ np.linalg.inv(F)
            a = a_pred + K @ v
            P = (np.eye(2) - K @ Ct) @ P_pred
        for k, x in zip(res, (a_pred, P_pred, v, F, K, a.copy(), P.copy(), Ct)):
            res[k].append(x)
    return {k: np.array(x) for k, x in res.items()}


# ----------------------------------------------------------------------
# Conferência das contas do período 2 em frações exatas
# ----------------------------------------------------------------------
def mat(rows):
    return [[Fr(x) for x in r] for r in rows]


def mul(A, B):
    return [[sum(A[i][k] * B[k][j] for k in range(len(B))) for j in range(len(B[0]))]
            for i in range(len(A))]


def add(A, B):
    return [[A[i][j] + B[i][j] for j in range(len(A[0]))] for i in range(len(A))]


def tr(A):
    return [list(r) for r in zip(*A)]


def inv2(A):
    d = A[0][0] * A[1][1] - A[0][1] * A[1][0]
    return [[A[1][1] / d, -A[0][1] / d], [-A[1][0] / d, A[0][0] / d]], d


def conferir_periodo_2(Y):
    h = Fr(1, 20)
    Cf, Hf = mat([[1, 0], [1, 1]]), [[h, 0], [0, h]]
    Cinv = mat([[1, 0], [-1, 1]])
    P11 = mul(mul(Cinv, Hf), tr(Cinv))
    P21 = add(P11, [[Fr(1, 10), 0], [0, 0]])
    PCt = mul(P21, tr(Cf))
    F2 = add(mul(mul(Cf, P21), tr(Cf)), Hf)
    Finv, detF = inv2(F2)
    K2 = mul(PCt, Finv)
    I = mat([[1, 0], [0, 1]])
    KC = mul(K2, Cf)
    P22 = mul(add(I, [[-x for x in r] for r in KC]), P21)
    yy = [[Fr(str(x)) for x in r] for r in Y]
    a11 = [yy[0][0], yy[0][1] - yy[0][0]]
    v2 = [yy[1][0] - a11[0], yy[1][1] - (a11[0] + a11[1])]
    a22 = [a11[i] + K2[i][0] * v2[0] + K2[i][1] * v2[1] for i in range(2)]
    return dict(P11=P11, P21=P21, PCt=PCt, F2=F2, detF=detF, Finv=Finv, K2=K2,
                P22=P22, a11=a11, v2=v2, a22=a22)


# ----------------------------------------------------------------------
# Figuras
# ----------------------------------------------------------------------
def estilo():
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "mathtext.fontset": "dejavusans",
        "font.size": 8.5, "axes.titlesize": 9, "axes.labelsize": 8.5,
        "xtick.labelsize": 8, "ytick.labelsize": 8, "legend.fontsize": 8,
        "axes.edgecolor": COR["grade"], "axes.labelcolor": COR["texto"],
        "xtick.color": COR["texto"], "ytick.color": COR["texto"],
        "text.color": COR["texto"], "pdf.fonttype": 42,
    })


def eixo(ax):
    ax.grid(True, color=COR["grade"], linewidth=0.7)
    ax.set_axisbelow(True)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    ax.tick_params(length=2.5, color=COR["grade"])


def fig_series(mu, Y, res, saida):
    t = np.arange(1, T_PER + 1)
    mu_hat = res["a_filt"][:, 0]
    tau_hat = res["a_filt"][:, 1]
    fig, ax = plt.subplots(figsize=(6.2, 3.0))
    eixo(ax)
    ax.plot(t, mu, ls="--", lw=1.1, color=COR["ref"], zorder=2,
            label=r"Verdadeiro: $\mu_t$ e $\mu_t + \tau$")
    ax.plot(t, mu + TAU, ls="--", lw=1.1, color=COR["ref"], zorder=2)
    ax.plot(t, mu_hat, lw=2.0, color=COR["controle"], zorder=3,
            label=r"Filtrado, controle: $\hat{\mu}_{t|t}$")
    ax.plot(t, mu_hat + tau_hat, lw=2.0, color=COR["tratado"], zorder=3,
            label=r"Filtrado, tratamento: $\hat{\mu}_{t|t} + \hat{\tau}_{t|t}$")
    ax.scatter(t, Y[:, 0], s=34, color=COR["controle_claro"], edgecolor=COR["controle"],
               linewidth=1.3, zorder=4, label=r"Média observada, controle: $\bar{Y}_{0,t}$")
    ax.scatter(t, Y[:, 1], s=34, color=COR["tratado"], edgecolor=COR["tratado"],
               linewidth=1.3, zorder=4, label=r"Média observada, tratamento: $\bar{Y}_{1,t}$")
    # chave indicando tau_hat no último período
    x = T_PER + 0.18
    y_a, y_b = mu_hat[-1], mu_hat[-1] + tau_hat[-1]
    ax.annotate("", xy=(x, y_b), xytext=(x, y_a),
                arrowprops=dict(arrowstyle="<->", color=COR["ee"], lw=1.2, shrinkA=0, shrinkB=0))
    ax.text(x + 0.07, (y_a + y_b) / 2, r"$\hat{\tau}_{6|6} = %s$" % f"{tau_hat[-1]:.3f}".replace(".", "{,}"),
            va="center", ha="left", color=COR["ee"], fontsize=8.5)
    ax.set_xlim(0.7, T_PER + 1.05)
    ax.set_xticks(t)
    ax.set_xlabel("Período $t$")
    ax.set_ylabel("Métrica")
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(
        lambda y, _: f"{y:.1f}".replace(".", ",")))
    fig.legend(*ax.get_legend_handles_labels(), loc="upper center",
               bbox_to_anchor=(0.5, 0.0), ncol=2, frameon=False, columnspacing=1.6)
    fig.tight_layout()
    fig.savefig(saida, bbox_inches="tight")
    fig.savefig(str(saida).replace(".pdf", ".png"), bbox_inches="tight", dpi=300)
    plt.close(fig)


def fig_tau_variancias(Y, res, saida):
    t = np.arange(1, T_PER + 1)
    tau_hat = res["a_filt"][:, 1]
    P_f = res["P_filt"]
    P_p = res["P_pred"]
    D = Y[:, 1] - Y[:, 0]
    banda = 1.96 * np.sqrt(P_f[:, 1, 1])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.4, 2.75), gridspec_kw={"wspace": 0.32})
    for ax in (ax1, ax2):
        eixo(ax)
        ax.set_xticks(t)
        ax.set_xlabel("Período $t$")
        ax.set_xlim(0.6, T_PER + 0.4)

    # (a) estimativa do efeito
    ax1.fill_between(t, tau_hat - banda, tau_hat + banda, color=COR["ee"], alpha=0.14, lw=0,
                     label=r"Intervalo de 95%: $\hat{\tau}_{t|t} \pm 1{,}96\sqrt{P_{\tau\tau,t|t}}$")
    ax1.axhline(TAU, ls="--", lw=1.1, color=COR["ref"], label=r"Efeito verdadeiro, $\tau = 0{,}25$")
    ax1.scatter(t, D, s=16, color=COR["m1"], zorder=4,
                label=r"Contraste do período, $D_t = \bar{Y}_{1,t} - \bar{Y}_{0,t}$")
    ax1.plot(t, tau_hat, color=COR["ee"], lw=2.2, marker="o", ms=4.5, zorder=5,
             label=r"Estimativa filtrada, $\hat{\tau}_{t|t}$")
    ax1.set_title("(a) Efeito do tratamento", loc="left", fontweight="bold")
    ax1.set_ylabel(r"$\tau$")
    fmt = matplotlib.ticker.FuncFormatter(lambda y, _: f"{y:.2f}".replace(".", ",").replace("-", "\u2212"))
    ax1.yaxis.set_major_formatter(fmt)

    # (b) variâncias: a predição (pontilhado) sobe, a correção (sólido) desce
    for k, cor in ((0, COR["controle"]), (1, COR["ee"])):
        for i in range(1, T_PER):
            ax2.plot([i, i + 1], [P_f[i - 1, k, k], P_p[i, k, k]], color=cor, lw=1.0,
                     ls=(0, (1.5, 1.5)), zorder=2)
            ax2.plot([i + 1, i + 1], [P_p[i, k, k], P_f[i, k, k]], color=cor, lw=1.8, zorder=3)
        ax2.scatter(t[1:], P_p[1:, k, k], s=22, facecolor="white", edgecolor=cor, lw=1.3, zorder=4)
        ax2.scatter(t, P_f[:, k, k], s=22, color=cor, zorder=5)
    cinza = COR["eixo"]
    alcas = [
        matplotlib.lines.Line2D([], [], color=COR["controle"], lw=1.8),
        matplotlib.lines.Line2D([], [], color=COR["ee"], lw=1.8),
        matplotlib.lines.Line2D([], [], color=cinza, lw=1.0, ls=(0, (1.5, 1.5)), marker="o",
                                ms=4.5, mfc="white", mec=cinza, mew=1.3),
        matplotlib.lines.Line2D([], [], color=cinza, lw=1.8, marker="o", ms=4.5),
    ]
    nomes = [r"Nível, $P_{\mu\mu}$", r"Efeito, $P_{\tau\tau}$",
             r"Predição: chega a $P_{t|t-1}$", r"Correção: chega a $P_{t|t}$"]
    ax2.set_title("(b) Variâncias de estimação", loc="left", fontweight="bold")
    ax2.set_ylabel("Variância")
    ax2.set_ylim(0, 0.165)
    fmt3 = matplotlib.ticker.FuncFormatter(lambda y, _: f"{y:.2f}".replace(".", ",").replace("-", "\u2212"))
    ax2.yaxis.set_major_formatter(fmt3)

    h1, l1 = ax1.get_legend_handles_labels()
    ordem = [3, 2, 0, 1]
    ax1.legend([h1[i] for i in ordem], [l1[i] for i in ordem], loc="upper center",
               bbox_to_anchor=(0.5, -0.24), frameon=False, ncol=1)
    ax2.legend(alcas, nomes, loc="upper center", bbox_to_anchor=(0.5, -0.24), frameon=False,
               ncol=1)
    fig.savefig(saida, bbox_inches="tight")
    fig.savefig(str(saida).replace(".pdf", ".png"), bbox_inches="tight", dpi=300)
    plt.close(fig)


# ----------------------------------------------------------------------
# Execução
# ----------------------------------------------------------------------
def br(x, d=3):
    return f"{x:.{d}f}".replace(".", ",").replace("-", "−")


def main():
    mu, Y = gerar_dados()
    D = Y[:, 1] - Y[:, 0]
    res = filtro(Y, [[H_GRUPO, H_GRUPO]] * T_PER)

    print("== Dados ==")
    for i in range(T_PER):
        print(f"t={i+1}  mu={mu[i]:.2f}  Y0={Y[i,0]:.2f}  Y1={Y[i,1]:.2f}  D={D[i]:.2f}")

    print("\n== Inicialização difusa: ganho no período 1 com kappa = 1e4 ==")
    r4 = filtro(Y, [[H_GRUPO, H_GRUPO]] * T_PER, kappa=1e4)
    print(np.round(r4["K"][0], 6), " (limite: C^{-1} = [[1,0],[-1,1]])")
    print("a_1|1 com kappa=1e4:", np.round(r4["a_filt"][0], 6), " | exato:", res["a_filt"][0])

    print("\n== Período 2 em frações exatas ==")
    c = conferir_periodo_2(Y)
    for k, x in c.items():
        print(f"{k}: {x}")
    assert np.allclose(np.array(c["K2"], float), res["K"][1])
    assert np.allclose(np.array(c["P22"], float), res["P_filt"][1])
    assert np.allclose(np.array(c["a22"], float), res["a_filt"][1])

    print("\n== Tabela por período ==")
    print("t | v0 v1 | K_mu (2) | K_tau (2) | mu_hat tau_hat | P_mumu|t-1 P_mumu|t P_tautau|t P_mutau|t | média D")
    for i in range(T_PER):
        K, v = res["K"][i], res["v"][i]
        a, P, Pp = res["a_filt"][i], res["P_filt"][i], res["P_pred"][i]
        print(f"{i+1} | {v[0]:+.3f} {v[1]:+.3f} | {K[0,0]:.4f} {K[0,1]:.4f} | {K[1,0]:+.4f} {K[1,1]:+.4f}"
              f" | {a[0]:.4f} {a[1]:.4f} | {Pp[0,0]:.4f} {P[0,0]:.4f} {P[1,1]:.4f} {P[0,1]:+.4f}"
              f" | {D[:i+1].mean():.4f}")
    tau_hat = res["a_filt"][:, 1]
    assert np.allclose(tau_hat, np.cumsum(D) / np.arange(1, T_PER + 1))
    assert np.allclose(res["P_filt"][:, 1, 1], 2 * H_GRUPO / np.arange(1, T_PER + 1))
    assert np.allclose(res["K"][1:, 1, 1], 1 / np.arange(2, T_PER + 1))
    assert np.allclose(res["K"][1:, 1, 0], -1 / np.arange(2, T_PER + 1))

    # regime estacionário do nível: P_pred = p, P_filt = p - ... (só para referência)
    print("\nIntervalo de 95% no último período: "
          f"{tau_hat[-1]:.4f} ± {1.96*np.sqrt(res['P_filt'][-1,1,1]):.4f}")

    print("\n== Quando o filtro deixa de reproduzir a média dos contrastes ==")
    rng = np.random.default_rng(7)
    n_var = rng.poisson(45, (T_PER, 2)).clip(10)
    H_var = S2_EPS / n_var
    r_var = filtro(Y, H_var)
    w = 1 / H_var.sum(axis=1)
    print("tamanhos variando:", n_var.tolist())
    print("  filtro:", np.round(r_var["a_filt"][-1, 1], 4),
          " média simples de D:", np.round(D.mean(), 4),
          " média de D ponderada por 1/Var(D_t):", np.round((w * D).sum() / w.sum(), 4))
    # dois períodos pré-experimento (mesmos dados deslocados; tratamento só a partir de t0 = 3)
    mu_pre, Y_pre = gerar_dados(SEMENTE + 1)
    Ypp = np.vstack([Y_pre[:2, [0, 0]] + np.array([[0, 0.03], [0, -0.02]]), Y])
    r_pre = filtro(Ypp, [[H_GRUPO, H_GRUPO]] * (T_PER + 2), kappa=1e8, pre=2)
    print("com 2 períodos pré-experimento: filtro", np.round(r_pre["a_filt"][-1, 1], 4),
          " média de D no experimento", np.round(D.mean(), 4),
          " Var filtro", np.round(r_pre["P_filt"][-1, 1, 1], 5), " vs", np.round(2 * H_GRUPO / T_PER, 5))
    print("  linha do ganho de tau nos períodos pré:", np.round(r_pre["K"][:2, 1], 6).tolist())

    estilo()
    pasta = Path(__file__).resolve().parent / "figuras"
    pasta.mkdir(exist_ok=True)
    fig_series(mu, Y, res, pasta / "kalman_exemplo_series.pdf")
    fig_tau_variancias(Y, res, pasta / "kalman_exemplo_tau_variancias.pdf")
    print("\nFiguras salvas em", pasta)


if __name__ == "__main__":
    main()
