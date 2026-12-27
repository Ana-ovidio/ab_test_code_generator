# -*- coding: utf-8 -*-
"""parte3_figuras.py -- figuras e tabelas do Capítulo 3, a partir de
parte3_dimensiona.py, de resultados/parte3_simulacao.json e de
resultados/parte3_restricoes.json.

Uso: python parte3_figuras.py [--resultados resultados] [--saida figuras]
"""
import argparse, json, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, FixedLocator, NullLocator
from scipy.stats import norm

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parte3_dimensiona as d3

ROXO, LARANJA, CINZA, CINZA_CLARO = "#5B48A8", "#E0782A", "#555555", "#BDBDBD"
BASE, MEDIO, PEQ = 9, 8, 7
C_DIA = 200.0    # custo de um dia, em unidades, no exemplo da Seção 3.3


def estilo():
    plt.rcParams.update({
        "font.size": BASE, "axes.titlesize": BASE, "axes.labelsize": BASE, "legend.fontsize": MEDIO,
        "xtick.labelsize": PEQ, "ytick.labelsize": PEQ, "axes.spines.top": False,
        "axes.spines.right": False, "axes.titleweight": "normal", "axes.titlelocation": "left",
        "legend.frameon": False, "savefig.dpi": 400, "savefig.bbox": "tight", "pdf.fonttype": 42,
        "xtick.direction": "out", "ytick.direction": "out", "axes.linewidth": 0.8, "lines.linewidth": 1.4})


virg = FuncFormatter(lambda v, p: f"{v:g}".replace(".", ","))
milhar = FuncFormatter(lambda v, p: f"{v:,.0f}".replace(",", "."))


def letra(ax, s):
    ax.text(-0.14, 1.04, s, transform=ax.transAxes, fontsize=BASE + 1, fontweight="bold", va="bottom")


def fig_poder_mde():
    q, z = d3.q_ab(), norm.ppf(0.975)
    x = np.linspace(-3.5, 6.3, 600)
    fig, ax = plt.subplots(figsize=(5.0, 2.7))
    ax.fill_between(x, norm.pdf(x), where=x >= z, color=CINZA, alpha=0.45, lw=0)
    ax.fill_between(x, norm.pdf(x), where=x <= -z, color=CINZA, alpha=0.45, lw=0)
    ax.fill_between(x, norm.pdf(x - q), where=x <= z, color=ROXO, alpha=0.30, lw=0)
    ax.plot(x, norm.pdf(x), color=CINZA)
    ax.plot(x, norm.pdf(x - q), color=ROXO)
    ax.axvline(z, ymax=0.90, color=CINZA, ls="--", lw=0.9)
    ax.text(z, 0.435, "valor crítico", ha="center", fontsize=MEDIO, color=CINZA)
    ax.text(-1.25, 0.26, "sem efeito ($H_0$)", ha="right", fontsize=MEDIO, color=CINZA)
    ax.text(q + 1.2, 0.26, "efeito igual ao MDE", ha="left", fontsize=MEDIO, color=ROXO)
    ax.text(1.42, 0.022, r"$\beta$", ha="center", fontsize=MEDIO, color=ROXO)
    ax.annotate(r"$\alpha/2$", xy=(2.25, 0.012), xytext=(3.0, 0.075), fontsize=MEDIO, color=CINZA,
                arrowprops=dict(arrowstyle="-", color=CINZA, lw=0.6))
    ax.annotate(r"$\alpha/2$", xy=(-2.25, 0.012), xytext=(-3.3, 0.075), fontsize=MEDIO, color=CINZA,
                arrowprops=dict(arrowstyle="-", color=CINZA, lw=0.6))
    ax.set_xticks([0, z, q])
    ax.set_xticklabels(["0", r"$z_{1-\alpha/2}$", r"$q_{\alpha\beta}$"])
    ax.set_xlabel("Estimativa do efeito, em erros-padrão")
    ax.set_yticks([]); ax.spines["left"].set_visible(False)
    ax.set_ylim(0, 0.47); ax.set_xlim(-3.5, 6.3)
    return fig


def fig_variancia(res):
    q, sig, delta = d3.q_ab(), res["parametros"]["sigma"], res["parametros"]["delta"]
    s2tot = sig ** 2 + res["parametros"]["s2_base"]
    phi, sx = res["parametros"]["phi"], res["parametros"]["sig_xi"]
    fig, (a, b) = plt.subplots(1, 2, figsize=(6.5, 2.9), gridspec_kw=dict(wspace=0.42))
    N = np.logspace(3, 5, 80)
    a.plot(N, q * np.sqrt(4 * s2tot / N), color=LARANJA, label="diferença de médias")
    a.plot(N, q * np.sqrt(4 * sig ** 2 / N), color=ROXO, label="espaço de estados")
    a.axhline(delta, color=CINZA_CLARO, ls="--", lw=0.9)
    for s2, cor in ((s2tot, LARANJA), (sig ** 2, ROXO)):
        a.plot(4 * q * q * s2 / delta ** 2, delta, "o", color=cor, ms=4)
    a.legend(loc="upper right", handlelength=1.4, borderaxespad=0.1)
    a.text(9e4, delta + 0.008, "MDE-alvo", color=CINZA, fontsize=PEQ, ha="right")
    a.set_xscale("log"); a.set_xlabel("Total de unidades, $nT$"); a.set_ylabel("MDE")
    a.xaxis.set_major_locator(FixedLocator([1e3, 1e4, 1e5])); a.xaxis.set_major_formatter(milhar)
    a.xaxis.set_minor_locator(NullLocator()); a.yaxis.set_major_formatter(virg)
    a.set_title("Efeito constante"); a.set_ylim(0, 0.36); letra(a, "a")
    ns = np.unique(np.round(np.logspace(2, 4.3, 40)).astype(int) // 2 * 2)
    for T, ls in ((14, ":"), (28, "-"), (56, "--")):
        mde = [q * np.sqrt(d3.variancia(int(n), T, sig, efeito="variavel", phi=phi, sig_xi=sx)) for n in ns]
        b.plot(ns, mde, color=ROXO, ls=ls)
        piso = q * sx / ((1 - phi) * np.sqrt(T - 1))
        b.plot([ns[0], ns[-1]], [piso, piso], color=CINZA_CLARO, lw=0.7, ls=ls)
        b.text(ns[-1] * 1.12, mde[-1], f"$T={T}$", color=ROXO, fontsize=MEDIO, va="center")
    b.axhline(delta, color=CINZA_CLARO, ls="--", lw=0.9)
    b.text(110, 0.03, "linhas cinza: piso de cada duração", color=CINZA, fontsize=PEQ)
    b.set_xscale("log"); b.set_xlabel("Unidades por período, $n$"); b.set_ylabel("MDE do efeito de longo prazo")
    b.xaxis.set_major_locator(FixedLocator([100, 1000, 10000])); b.xaxis.set_major_formatter(milhar)
    b.xaxis.set_minor_locator(NullLocator()); b.yaxis.set_major_formatter(virg)
    b.set_title("Efeito variável"); b.set_ylim(0, 0.36); b.set_xlim(90, 60000); letra(b, "b")
    return fig


def fronteiras(res):
    fc = [l for l in res["plano"]["fronteira_const"]]
    fv = [l for l in res["plano"]["fronteira_var"]]
    for l in fc + fv:
        if l["viavel"]:
            l["custo_dia"] = l["total"] + C_DIA * l["T"]
    return fc, fv


# aparência de gráfico científico padrão do Matplotlib: moldura completa, grade e legenda em caixa
COMPUTACIONAL = {
    "axes.spines.top": True, "axes.spines.right": True, "axes.grid": True, "axes.axisbelow": True,
    "grid.linestyle": ":", "grid.linewidth": 0.6, "grid.color": "#B0B0B0",
    "legend.frameon": True, "legend.framealpha": 1.0, "legend.edgecolor": "#808080", "legend.fancybox": False,
    "xtick.direction": "in", "ytick.direction": "in", "xtick.top": True, "ytick.right": True,
    "axes.titlelocation": "center", "font.size": 10, "axes.labelsize": 10, "axes.titlesize": 10,
    "xtick.labelsize": 9, "ytick.labelsize": 9, "legend.fontsize": 9, "legend.title_fontsize": 9,
    "lines.linewidth": 1.3}


def fig_fronteira(res, aparencia="padrao"):
    """Fronteira n*(T) das fórmulas e custo J = n T + C_DIA T, para efeito constante e variável.

    aparencia="padrao": mesma aparência das demais figuras (eixos abertos, rótulos junto das curvas).
    aparencia="computacional": moldura completa, grade e legenda em caixa (ver COMPUTACIONAL).
    """
    fc, fv = fronteiras(res)
    if aparencia == "padrao":
        fig, (a, b) = plt.subplots(1, 2, figsize=(6.5, 2.9), gridspec_kw=dict(wspace=0.42))
        for f, cor, mk, nome in ((fc, ROXO, "o", "efeito constante"), (fv, LARANJA, "s", "efeito variável")):
            v = [l for l in f if l["viavel"]]
            a.plot([l["T"] for l in v], [l["n"] for l in v], color=cor, marker=mk, ms=4)
            b.plot([l["T"] for l in v], [l["custo_dia"] for l in v], color=cor, marker=mk, ms=4)
            ot = min(v, key=lambda l: (l["custo_dia"], l["T"]))
            b.plot(ot["T"], ot["custo_dia"], marker=mk, ms=9, mfc="none", mec=cor, mew=1.2)
        for l in fv:
            if not l["viavel"]:
                a.text(l["T"], 2600, "inviável", color=LARANJA, fontsize=PEQ, rotation=90, ha="center", va="bottom")
        a.text(30, 1500, "efeito variável", color=LARANJA, fontsize=MEDIO)
        a.text(9, 150, "efeito constante", color=ROXO, fontsize=MEDIO)
        a.set_yscale("log"); a.set_xlabel("Duração $T$ (períodos)"); a.set_ylabel("Menor $n$ que atinge o poder")
        a.yaxis.set_major_locator(FixedLocator([100, 300, 1000, 3000])); a.yaxis.set_major_formatter(milhar)
        a.yaxis.set_minor_locator(NullLocator()); a.set_xticks(range(7, 57, 7)); a.set_ylim(90, 6000)
        a.set_title("Fronteira entre duração e tráfego"); letra(a, "a")
        b.set_xlabel("Duração $T$ (períodos)"); b.set_ylabel("Custo $J(n,T)$, em unidades")
        b.yaxis.set_major_formatter(milhar); b.set_xticks(range(7, 57, 7)); b.set_ylim(5000, 42000)
        b.set_title("Custo com um dia valendo 200 unidades"); letra(b, "b")
        return fig
    with plt.rc_context(COMPUTACIONAL):
        fig, (a, b) = plt.subplots(1, 2, figsize=(6.5, 3.0), gridspec_kw=dict(wspace=0.40))
        for f, cor, mk, nome in ((fc, ROXO, "o", "constante"), (fv, LARANJA, "s", "variável")):
            v = [l for l in f if l["viavel"]]
            a.plot([l["T"] for l in v], [l["n"] for l in v], color=cor, marker=mk, ms=4.5)
            b.plot([l["T"] for l in v], [l["custo_dia"] for l in v], color=cor, marker=mk, ms=4.5, label="efeito " + nome)
            ot = min(v, key=lambda l: (l["custo_dia"], l["T"]))
            b.plot(ot["T"], ot["custo_dia"], marker="o", ms=11, mfc="none", mec="black", mew=1.1, ls="none")
        inv = [l["T"] for l in fv if not l["viavel"]]
        a.plot(inv, [3500] * len(inv), marker="x", ms=6, mew=1.4, color=LARANJA, ls="none")
        b.plot([], [], marker="x", ms=6, mew=1.4, color=LARANJA, ls="none", label="efeito variável: inviável")
        a.set_yscale("log"); a.set_xlabel("Duração $T$ (períodos)"); a.set_ylabel("Menor $n$ que atinge o poder")
        a.yaxis.set_major_locator(FixedLocator([100, 300, 1000, 3000])); a.yaxis.set_major_formatter(milhar)
        a.yaxis.set_minor_locator(NullLocator()); a.set_xticks(range(7, 57, 7)); a.set_xlim(3.5, 59.5); a.set_ylim(90, 6500)
        a.set_title("Unidades por período"); letra(a, "a")
        b.plot([], [], marker="o", ms=9, mfc="none", mec="black", mew=1.1, ls="none", label="menor custo")
        b.set_xlabel("Duração $T$ (períodos)"); b.set_ylabel("Custo $J(n,T)$, em unidades")
        b.yaxis.set_major_formatter(milhar); b.set_xticks(range(7, 57, 7)); b.set_xlim(3.5, 59.5); b.set_ylim(4000, 43000)
        fig.legend(*b.get_legend_handles_labels(), loc="upper center", bbox_to_anchor=(0.5, -0.04), ncol=4,
                   handlelength=1.8, columnspacing=1.2, handletextpad=0.5)      # legenda única, abaixo dos dois painéis
        b.set_title("Custo do desenho"); letra(b, "b")
    return fig


def fig_grafo_conhecido(res):
    """Poder planejado para o efeito global com o grafo conhecido, por duração e número de regiões."""
    p = res["parametros"]
    sig, dG = p["sigma"], p["tau_D"] + p["tau_V"]
    fig, a = plt.subplots(figsize=(4.2, 2.9))
    Ts = np.arange(7, 57, 7)
    for r, ls in ((50, ":"), (100, "-"), (200, "--")):
        pod = [d3.poder_z(dG / np.sqrt(4 * sig ** 2 / (r * T))) for T in Ts]
        a.plot(Ts, pod, color=ROXO, ls=ls, marker="o", ms=3, label=f"$r={r}$")
    a.axhline(0.80, color=CINZA_CLARO, ls="--", lw=0.9)
    a.set_xlabel("Duração $T$ (períodos)"); a.set_ylabel("Poder para o efeito global")
    a.set_xticks(Ts); a.set_ylim(0, 1.05); a.set_xlim(5, 58)
    a.legend(loc="lower right", handlelength=2.2, title="regiões por período", title_fontsize=MEDIO)
    a.yaxis.set_major_formatter(virg)
    a.set_title("Poder com o grafo conhecido")
    return fig


def fig_grafo_candidato():
    """Fator 1/f_min^2 que multiplica a amostra quando a análise usa um grafo candidato (Seção 3.5)."""
    fig, b = plt.subplots(figsize=(4.2, 2.9))
    k = np.linspace(0.3, 1, 100)
    for rho, ls in ((1.0, "-"), (0.5, "--")):
        f = 1 / (1 - rho * (1 - k)) ** 2
        b.plot(k, f, color=LARANJA, ls=ls, label=rf"$\rho_{{\max}}={rho:g}$".replace(".", "{,}"))
    b.set_yscale("log"); b.set_xlabel(r"Menor fator de atenuação admitido, $\kappa_{\min}$")
    b.set_ylabel(r"Fator que multiplica a amostra, $1/f_{\min}^{2}$")
    b.yaxis.set_major_locator(FixedLocator([1, 2, 5, 10])); b.yaxis.set_major_formatter(virg)
    b.yaxis.set_minor_locator(NullLocator()); b.xaxis.set_major_formatter(virg); b.set_ylim(0.9, 16)
    b.legend(loc="upper right", handlelength=2.2); b.set_title("Amostra exigida com grafo candidato")
    return fig


def previsoes(res):
    """Poder planejado de cada análise, pelas fórmulas do capítulo."""
    p, pl = res["parametros"], res["plano"]
    sig, dl = p["sigma"], p["delta"]
    N = pl["n_const"] * pl["T"]
    dG, Tg = p["tau_D"] + p["tau_V"], pl["T_grafo"]
    pz = lambda th: float(d3.poder_z(th))
    V = lambda r, T: 4 * sig ** 2 / (r * T)
    kf = pl["kappa_fino"]
    return {
        "const_m3": pz(dl / np.sqrt(4 * sig ** 2 / N)),
        "const_m1": pz(dl / np.sqrt(4 * (sig ** 2 + p["s2_base"]) / N)),
        "var_m3": pz(dl / np.sqrt(d3.variancia(pl["n_var"], pl["T"], sig, efeito="variavel", phi=p["phi"], sig_xi=p["sig_xi"]))),
        "var_nconst": pl["poder_const_em_var"],
        "grafo_m10": pz(dG / np.sqrt(V(100, Tg))),
        "grafo_m5": pz((p["tau_D"] + kf * p["tau_V"]) / np.sqrt(V(200, Tg))),
        "grafo_m20": pz(dG / np.sqrt(V(50, Tg))),
        "viz_m10": pz(dG / np.sqrt(V(100, Tg))),
        "viz_m5": pz(kf * dG / np.sqrt(V(200, Tg))),
        "viz_m20": pz(dG / np.sqrt(V(50, Tg))),
        "viz_m5_rob": pz(kf * dG / np.sqrt(V(200, pl["T_robusto"]))),
    }


LINHAS = [  # rótulo, (cenário H0, chave), (cenário H1, chave), chave da previsão
    ("Constante: diferença de médias", ("const_H0", "m1"), ("const_H1", "m1"), "const_m1"),
    ("Constante: espaço de estados", ("const_H0", "m3_const"), ("const_H1", "m3_const"), "const_m3"),
    ("Variável: efeito suposto constante", ("var_flut_H0", "m3_const"), ("var_flut_H1", "m3_const"), None),
    ("Variável: hiperparâmetros conhecidos", ("var_flut_H0", "m3_var"), ("var_flut_H1", "m3_var"), "var_m3"),
    ("Variável: hiperparâmetros estimados", ("var_flut_H0_emv", "m3_var_emv"), ("var_flut_H1_emv", "m3_var_emv"), "var_m3"),
    ("Novidade: efeito suposto constante", ("var_novid_H0", "m3_const"), ("var_novid_H1", "m3_const"), None),
    ("Novidade: hiperparâmetros conhecidos", ("var_novid_H0", "m3_var"), ("var_novid_H1", "m3_var"), "var_m3"),
    ("Novidade: hiperparâmetros estimados", ("var_novid_H0_emv", "m3_var_emv"), ("var_novid_H1_emv", "m3_var_emv"), "var_m3"),
    ("Grafo conhecido", ("grafo_H0", "global_m10"), ("grafo_H1", "global_m10"), "grafo_m10"),
    ("Grafo candidato mais fino", ("grafo_H0", "global_m5"), ("grafo_H1", "global_m5"), "grafo_m5"),
    ("Grafo candidato mais grosso", ("grafo_H0", "global_m20"), ("grafo_H1", "global_m20"), "grafo_m20"),
]


def fig_simulacao(res):
    cen, prev = res["cenarios"], previsoes(res)
    fig, (a, b) = plt.subplots(1, 2, figsize=(5.2, 3.6), sharey=True, gridspec_kw=dict(wspace=0.08))
    ys = np.arange(len(LINHAS))[::-1]
    for y, (rot, h0, h1, kp) in zip(ys, LINHAS):
        for ax, (c, ch) in ((a, h0), (b, h1)):
            r = cen[c][ch]
            ax.errorbar(r["taxa"], y, xerr=1.96 * r["ep"], fmt="o", color=ROXO, ms=3.5, lw=1, capsize=0)
        if kp:
            b.plot(prev[kp], y, marker="D", ms=5, mfc="none", mec=LARANJA, mew=1.0, ls="none")
    a.axvline(0.05, color=CINZA_CLARO, ls="--", lw=0.9); b.axvline(0.80, color=CINZA_CLARO, ls="--", lw=0.9)
    a.set_yticks(ys); a.set_yticklabels([l[0] for l in LINHAS]); a.tick_params(axis="y", length=0)
    b.tick_params(axis="y", length=0)
    a.set_xlim(0, 0.47); b.set_xlim(0.3, 1.02)
    a.xaxis.set_major_formatter(virg); b.xaxis.set_major_formatter(virg)
    a.set_xlabel("Taxa de rejeição\nsem efeito"); b.set_xlabel("Taxa de rejeição\ncom efeito igual ao MDE")
    a.set_title("Erro tipo I"); b.set_title("Poder")
    a.plot([], [], "o", color=ROXO, ms=3.5, label="simulado"); a.plot([], [], marker="D", ms=5, mfc="none", mec=LARANJA, ls="none", label="planejado")
    a.legend(loc="lower right", handletextpad=0.2, borderaxespad=0.2)
    return fig


def _mil(v):
    return f"{v:,.0f}".replace(",", ".")


def _dec(v, casas=3):
    return f"{v:.{casas}f}".replace(".", "{,}")


def tabelas(res, pasta):
    """Grava tab_3_fronteira.tex e tab_3_simulacao.tex (apenas o ambiente tabular)."""
    os.makedirs(pasta, exist_ok=True)
    fc, fv = fronteiras(res)
    oc = min((l for l in fc if l["viavel"]), key=lambda l: (l["custo_dia"], l["T"]))
    ov = min((l for l in fv if l["viavel"]), key=lambda l: (l["custo_dia"], l["T"]))
    L = [r"\begin{tabular}{@{}r rrr rrr@{}}", r"\toprule",
         r" & \multicolumn{3}{c}{Efeito constante} & \multicolumn{3}{c}{Efeito variável} \\",
         r"\cmidrule(lr){2-4}\cmidrule(l){5-7}",
         r"$T$ & $n^{*}(T)$ & $n^{*}T$ & $J$ & $n^{*}(T)$ & $n^{*}T$ & $J$ \\", r"\midrule"]
    for a, b in zip(fc, fv):
        cel = lambda l, o: (f"{_mil(l['n'])} & {_mil(l['total'])} & {_mil(l['custo_dia'])}{'*' if l is o else ''}"
                            if l["viavel"] else r"\multicolumn{3}{c}{inviável}")
        L.append(f"{a['T']} & {cel(a, oc)} & {cel(b, ov)} \\\\")
    L += [r"\bottomrule", r"\end{tabular}"]
    open(os.path.join(pasta, "tab_3_fronteira.tex"), "w", encoding="utf8").write("\n".join(L) + "\n")

    cen, prev, pl = res["cenarios"], previsoes(res), res["plano"]
    tx = lambda c, k: f"{_dec(cen[c][k]['taxa'])} ({_dec(cen[c][k]['ep'])})"
    nc, nv, T, Tg, Tr = pl["n_const"], pl["n_var"], pl["T"], pl["T_grafo"], pl["T_robusto"]
    ng = res["parametros"]["regioes"] * res["parametros"]["m"]
    linhas = [
        ("Efeito constante", "diferença de médias", nc, T, ("const_H0", "m1"), ("const_H1", "m1"), "const_m1"),
        ("", "espaço de estados", nc, T, ("const_H0", "m3_const"), ("const_H1", "m3_const"), "const_m3"),
        ("Efeito variável", "efeito suposto constante", nv, T, ("var_flut_H0", "m3_const"), ("var_flut_H1", "m3_const"), None),
        ("", "hiperparâmetros conhecidos", nv, T, ("var_flut_H0", "m3_var"), ("var_flut_H1", "m3_var"), "var_m3"),
        ("", "hiperparâmetros estimados", nv, T, ("var_flut_H0_emv", "m3_var_emv"), ("var_flut_H1_emv", "m3_var_emv"), "var_m3"),
        ("Efeito variável com novidade", "efeito suposto constante", nv, T, ("var_novid_H0", "m3_const"), ("var_novid_H1", "m3_const"), None),
        ("", "hiperparâmetros conhecidos", nv, T, ("var_novid_H0", "m3_var"), ("var_novid_H1", "m3_var"), "var_m3"),
        ("", "hiperparâmetros estimados", nv, T, ("var_novid_H0_emv", "m3_var_emv"), ("var_novid_H1_emv", "m3_var_emv"), "var_m3"),
        ("Efeito variável, amostra do efeito constante", "hiperparâmetros conhecidos", nc, T, None, ("var_flut_H1_nconst", "m3_var"), "var_nconst"),
        ("Grafo, metade do efeito pelos vizinhos", "grafo verdadeiro", ng, Tg, ("grafo_H0", "global_m10"), ("grafo_H1", "global_m10"), "grafo_m10"),
        ("", "candidato mais fino", ng, Tg, ("grafo_H0", "global_m5"), ("grafo_H1", "global_m5"), "grafo_m5"),
        ("", "candidato mais grosso", ng, Tg, ("grafo_H0", "global_m20"), ("grafo_H1", "global_m20"), "grafo_m20"),
        ("Grafo, todo o efeito pelos vizinhos", "grafo verdadeiro", ng, Tg, None, ("grafo_H1_viz", "global_m10"), "viz_m10"),
        ("", "candidato mais fino", ng, Tg, None, ("grafo_H1_viz", "global_m5"), "viz_m5"),
        ("", "candidato mais grosso", ng, Tg, None, ("grafo_H1_viz", "global_m20"), "viz_m20"),
        ("", "candidato mais fino, pior caso", ng, Tr, None, ("grafo_H1_viz_rob", "global_m5"), "viz_m5_rob"),
    ]
    L = [r"\begin{tabularx}{\textwidth}{@{}>{\raggedright\arraybackslash}p{36mm}>{\raggedright\arraybackslash}Xrrccc@{}}", r"\toprule",
         r"Cenário & Análise & $n$ & $T$ & Erro tipo I & Poder & Planejado \\", r"\midrule"]
    for cenario, analise, n, Tp, h0, h1, kp in linhas:
        if cenario and len(L) > 4:
            L.append(r"\addlinespace")
        L.append(f"{cenario} & {analise} & {_mil(n)} & {Tp} & {tx(*h0) if h0 else '--'} & {tx(*h1)} & "
                 f"{_dec(prev[kp]) if kp else '--'} \\\\")
    L += [r"\bottomrule", r"\end{tabularx}"]
    open(os.path.join(pasta, "tab_3_simulacao.tex"), "w", encoding="utf8").write("\n".join(L) + "\n")


# ----------------------------------------- restrições verificadas por simulação
CEN_RESTR = [  # rótulo, chave em fronteira (com T) ou em cenarios
    ("Efeito constante", ("fronteira", "constante", 28)),
    ("Efeito variável", ("fronteira", "variavel", 28)),
    ("Efeito variável com novidade", ("cenarios", "novidade")),
    ("Hiperparâmetros estimados, $T=28$", ("cenarios", "emv_T28")),
    ("Hiperparâmetros estimados, $T=42$", ("cenarios", "emv_T42")),
    ("Hiperparâmetros estimados, $T=56$", ("cenarios", "emv_T56")),
    ("Grafo conhecido", ("cenarios", "grafo_conhecido")),
    ("Grafo candidato mais fino, pior caso", ("cenarios", "grafo_fino_pior_caso")),
    ("Grafo candidato mais grosso", ("cenarios", "grafo_grosso")),
]


def _pega(res2, chave):
    if chave[0] == "fronteira":
        return next(d for d in res2["fronteira"][chave[1]] if d["T"] == chave[2])
    return res2["cenarios"].get(chave[1])


def fig_restricoes(res2):
    """Erro tipo I e poder antes (fórmulas, 1,96) e depois (c calibrado) das restrições simuladas."""
    linhas = [(r, _pega(res2, k)) for r, k in CEN_RESTR]
    linhas = [(r, d) for r, d in linhas if d is not None and "erro_inicial" in d]
    fig, (a, b) = plt.subplots(1, 2, figsize=(5.2, 3.3), sharey=True, gridspec_kw=dict(wspace=0.08))
    ys = np.arange(len(linhas))[::-1]
    a.axvspan(0, 0.05, color=CINZA_CLARO, alpha=0.25, lw=0); b.axvspan(0.80, 0.90, color=CINZA_CLARO, alpha=0.25, lw=0)
    for y, (rot, d) in zip(ys, linhas):
        e0, ep0 = d["erro_inicial"]
        a.errorbar(e0, y + 0.16, xerr=1.96 * ep0, fmt="o", ms=4, mfc="white", mec=LARANJA, ecolor=LARANJA, lw=1)
        if d.get("poder_inicial"):
            p0, epp0 = d["poder_inicial"]
            b.errorbar(p0, y + 0.16, xerr=1.96 * epp0, fmt="o", ms=4, mfc="white", mec=LARANJA, ecolor=LARANJA, lw=1)
        if d.get("aceito"):
            a.errorbar(d["erro"], y - 0.16, xerr=1.96 * d["erro_ep"], fmt="o", ms=3.5, color=ROXO, lw=1)
            b.errorbar(d["poder"], y - 0.16, xerr=1.96 * d["poder_ep"], fmt="o", ms=3.5, color=ROXO, lw=1)
    a.set_yticks(ys); a.set_yticklabels([l[0] for l in linhas]); a.tick_params(axis="y", length=0)
    b.tick_params(axis="y", length=0)
    a.set_xlim(0, max(0.11, max(d["erro_inicial"][0] for _, d in linhas) + 0.05)); b.set_xlim(0.74, 0.90)
    a.xaxis.set_major_formatter(virg); b.xaxis.set_major_formatter(virg)
    a.set_xlabel("Taxa de rejeição\nsem efeito"); b.set_xlabel("Taxa de rejeição\ncom efeito igual ao MDE")
    a.set_title("Erro tipo I"); b.set_title("Poder")
    a.plot([], [], "o", ms=4, mfc="white", mec=LARANJA, label="fórmulas, 1,96")
    a.plot([], [], "o", ms=3.5, color=ROXO, label="desenho aceito")
    a.legend(loc="lower right", handletextpad=0.2, borderaxespad=0.2)
    return fig


def tabelas_restricoes(res2, pasta, res=None):
    """Grava tab_3_restricoes_fronteira.tex e tab_3_restricoes_cenarios.tex."""
    os.makedirs(pasta, exist_ok=True)
    fc, fv = res2["fronteira"]["constante"], res2["fronteira"]["variavel"]
    ot = lambda f: min((d for d in f if d.get("aceito")), key=lambda d: (d["custo"], d["T_final"]))
    oc, ov = ot(fc), ot(fv)
    cel = lambda d, o: (f"{_mil(d['inicial'][0])} & {_dec(d['c'], 2)} & {_mil(d['n'])} & {_mil(d['custo'])}{'*' if d is o else ''}"
                        if d.get("aceito") else r"\multicolumn{4}{c}{inviável}")
    L = [r"\begin{tabular}{@{}r rrrr rrrr@{}}", r"\toprule",
         r" & \multicolumn{4}{c}{Efeito constante} & \multicolumn{4}{c}{Efeito variável} \\",
         r"\cmidrule(lr){2-5}\cmidrule(l){6-9}",
         r"$T$ & $n^{(0)}$ & $c$ & $n$ & $J$ & $n^{(0)}$ & $c$ & $n$ & $J$ \\", r"\midrule"]
    for a, b in zip(fc, fv):
        L.append(f"{a['T']} & {cel(a, oc)} & {cel(b, ov)} \\\\")
    L += [r"\bottomrule", r"\end{tabular}"]
    open(os.path.join(pasta, "tab_3_restricoes_fronteira.tex"), "w", encoding="utf8").write("\n".join(L) + "\n")

    par = lambda v: f"{_dec(v[0])} ({_dec(v[1])})"
    L = [r"\begin{tabularx}{\textwidth}{@{}>{\raggedright\arraybackslash}Xcccccc@{}}", r"\toprule",
         r" & \multicolumn{2}{c}{Fórmulas, valor crítico 1,96} & \multicolumn{4}{c}{Desenho aceito} \\",
         r"\cmidrule(lr){2-3}\cmidrule(l){4-7}",
         r"Cenário & $(n,T)$ & Erro tipo I & $c$ & $(n,T)$ & Erro tipo I & Poder \\", r"\midrule"]
    for rot, chave in CEN_RESTR:
        d = _pega(res2, chave)
        if d is None:
            continue
        ini = f"({_mil(d['inicial'][0])}; {d['inicial'][1]})" if d.get("inicial") else "--"
        e0 = par(d["erro_inicial"]) if "erro_inicial" in d else "--"
        if d.get("aceito"):
            fim = (f"{_dec(d['c'], 2)} & ({_mil(d['n'])}; {d['T_final']}) & {_dec(d['erro'])} [{_dec(d['erro_ls'])}] & "
                   f"{_dec(d['poder'])} [{_dec(d['poder_li'])}]")
        else:
            cc = _dec(d["c"], 2) if d.get("c") else "--"
            fim = f"{cc} & " + r"\multicolumn{3}{c}{nenhum desenho aceito}"
        L.append(f"{rot} & {ini} & {e0} & {fim} \\\\")
    L += [r"\bottomrule", r"\end{tabularx}"]
    open(os.path.join(pasta, "tab_3_restricoes_cenarios.tex"), "w", encoding="utf8").write("\n".join(L) + "\n")


def todas(res):
    estilo()
    return {"fig_3_poder_mde": fig_poder_mde(), "fig_3_variancia": fig_variancia(res),
            "fig_3_fronteira": fig_fronteira(res), "fig_3_grafo_conhecido": fig_grafo_conhecido(res),
            "fig_3_grafo_candidato": fig_grafo_candidato(),
            "fig_3_simulacao": fig_simulacao(res)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--resultados", default="resultados")
    ap.add_argument("--saida", default="figuras")
    ap.add_argument("--tabelas", default="tabelas")
    a = ap.parse_args()
    res = json.load(open(os.path.join(a.resultados, "parte3_simulacao.json")))
    os.makedirs(a.saida, exist_ok=True)
    for nome, fig in todas(res).items():
        fig.savefig(os.path.join(a.saida, nome + ".pdf"))
        plt.close(fig)
    tabelas(res, a.tabelas)
    json.dump(previsoes(res), open(os.path.join(a.resultados, "parte3_previsto.json"), "w"), indent=1)
    arq = os.path.join(a.resultados, "parte3_restricoes.json")
    if os.path.exists(arq):
        res2 = json.load(open(arq))
        estilo(); fig = fig_restricoes(res2)
        fig.savefig(os.path.join(a.saida, "fig_3_restricoes.pdf")); plt.close(fig)
        tabelas_restricoes(res2, a.tabelas)


if __name__ == "__main__":
    main()
