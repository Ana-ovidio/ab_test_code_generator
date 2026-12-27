"""Figuras 3.2, 3.3, 3.4, 3.6, 3.7, 3.8 e 3.9 do Capítulo 3, uma função por figura.

Migrado de legado/parte3/parte3_figuras.py. Cada função recebe os resultados já lidos (dicionários dos
arquivos JSON) e os parâmetros e devolve a figura; a gravação fica na CLI. As posições de rótulos e os
limites dos eixos são os do código antigo.
"""
from dataclasses import replace

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import FixedLocator, NullLocator
from scipy.stats import norm

from abssm.figuras.estilo import (CINZA, CINZA_CLARO, FONTE_MEDIA, FONTE_PEQUENA, FORMATO_MILHAR, FORMATO_VIRGULA,
                                  LARANJA, ROXO, letra_do_painel)
from abssm.nucleo.poder import poder_teste_z, soma_quantis
from abssm.parte3.comparacao import (LINHAS_DA_FIGURA, custo_e_duracao, fronteiras_com_custo, previsoes,
                                     resultados_dos_cenarios)
from abssm.parte3.dimensiona import (fator_de_pior_caso, modelo_do_exemplo, variancia_efeito_constante,
                                     variancia_global_com_regioes, variancia_planejada)

ESTILOS_DE_LINHA = (":", "-", "--")      # ordem das curvas nas Figuras 3.3(b) e 3.6


def fig_poder_mde(parametros):
    """Figura 3.2: distribuição da estimativa, em erros-padrão, sem efeito e com efeito igual ao MDE.

    Duas densidades normais deslocadas de q (equação (3.4)); áreas alfa/2 em cinza e beta em lilás.
    Migrada de fig_poder_mde (legado/parte3/parte3_figuras.py:41-64).
    """
    teste = parametros.teste
    q, z = soma_quantis(teste.alfa, teste.poder), norm.ppf(1 - teste.alfa / 2)
    x = np.linspace(-3.5, 6.3, 600)
    figura, eixo = plt.subplots(figsize=(5.0, 2.7))
    eixo.fill_between(x, norm.pdf(x), where=x >= z, color=CINZA, alpha=0.45, lw=0)
    eixo.fill_between(x, norm.pdf(x), where=x <= -z, color=CINZA, alpha=0.45, lw=0)
    eixo.fill_between(x, norm.pdf(x - q), where=x <= z, color=ROXO, alpha=0.30, lw=0)
    eixo.plot(x, norm.pdf(x), color=CINZA)
    eixo.plot(x, norm.pdf(x - q), color=ROXO)
    eixo.axvline(z, ymax=0.90, color=CINZA, ls="--", lw=0.9)
    eixo.text(z, 0.435, "valor crítico", ha="center", fontsize=FONTE_MEDIA, color=CINZA)
    eixo.text(-1.25, 0.26, "sem efeito ($H_0$)", ha="right", fontsize=FONTE_MEDIA, color=CINZA)
    eixo.text(q + 1.2, 0.26, "efeito igual ao MDE", ha="left", fontsize=FONTE_MEDIA, color=ROXO)
    eixo.text(1.42, 0.022, r"$\beta$", ha="center", fontsize=FONTE_MEDIA, color=ROXO)
    eixo.annotate(r"$\alpha/2$", xy=(2.25, 0.012), xytext=(3.0, 0.075), fontsize=FONTE_MEDIA, color=CINZA,
                  arrowprops=dict(arrowstyle="-", color=CINZA, lw=0.6))
    eixo.annotate(r"$\alpha/2$", xy=(-2.25, 0.012), xytext=(-3.3, 0.075), fontsize=FONTE_MEDIA, color=CINZA,
                  arrowprops=dict(arrowstyle="-", color=CINZA, lw=0.6))
    eixo.set_xticks([0, z, q])
    eixo.set_xticklabels(["0", r"$z_{1-\alpha/2}$", r"$q_{\alpha\beta}$"])
    eixo.set_xlabel("Estimativa do efeito, em erros-padrão")
    eixo.set_yticks([])
    eixo.spines["left"].set_visible(False)
    eixo.set_ylim(0, 0.47)
    eixo.set_xlim(-3.5, 6.3)
    return figura


def fig_variancia(simulacao, parametros):
    """Figura 3.3: MDE em função da amostra.

    (a) Efeito constante: q sqrt(sigma^2/[pi (1-pi) N]) com a variância total (diferença de médias, equação
    (3.5)) e com sigma_eps^2 (espaço de estados, equação (3.8)); os pontos marcam N das equações (3.5) e (3.9).
    (b) Efeito variável: MDE do efeito de longo prazo pela recursão (3.7) e pisos da equação (3.11).
    simulacao: conteúdo de parte3_simulacao.json (bloco "parametros", com a dispersão s2_base).
    As grades dos eixos (extremos e número de pontos) vêm da seção [figuras] de configs/parte3.toml.
    Migrada de fig_variancia (legado/parte3/parte3_figuras.py:67-97).
    """
    par = simulacao["parametros"]
    fracao = parametros.modelo.fracao_tratada
    q, desvio_erro, delta = soma_quantis(par["alfa"], par["poder"]), par["sigma"], par["delta"]
    variancia_total = desvio_erro ** 2 + par["s2_base"]
    phi, desvio_choque = par["phi"], par["sig_xi"]
    modelo_variavel = replace(modelo_do_exemplo(parametros, "variavel"), desvio_erro=desvio_erro,
                              desvios_base=tuple(par["sig_base"]), phi=phi, desvio_choque_efeito=desvio_choque)
    figura, (a, b) = plt.subplots(1, 2, figsize=(6.5, 2.9), gridspec_kw=dict(wspace=0.42))
    config = parametros.figuras
    totais = np.logspace(*config.expoentes_do_total_no_painel_a, config.pontos_do_total_no_painel_a)
    a.plot(totais, q * np.sqrt(variancia_efeito_constante(variancia_total, fracao, totais)), color=LARANJA,
           label="diferença de médias")
    a.plot(totais, q * np.sqrt(variancia_efeito_constante(desvio_erro ** 2, fracao, totais)), color=ROXO,
           label="espaço de estados")
    a.axhline(delta, color=CINZA_CLARO, ls="--", lw=0.9)
    for variancia, cor in ((variancia_total, LARANJA), (desvio_erro ** 2, ROXO)):
        a.plot(q * q * variancia / (fracao * (1 - fracao) * delta ** 2), delta, "o", color=cor, ms=4)
    a.legend(loc="upper right", handlelength=1.4, borderaxespad=0.1)
    a.text(9e4, delta + 0.008, "MDE-alvo", color=CINZA, fontsize=FONTE_PEQUENA, ha="right")
    a.set_xscale("log")
    a.set_xlabel("Total de unidades, $nT$")
    a.set_ylabel("MDE")
    a.xaxis.set_major_locator(FixedLocator([1e3, 1e4, 1e5]))
    a.xaxis.set_major_formatter(FORMATO_MILHAR)
    a.xaxis.set_minor_locator(NullLocator())
    a.yaxis.set_major_formatter(FORMATO_VIRGULA)
    a.set_title("Efeito constante")
    a.set_ylim(0, 0.36)
    letra_do_painel(a, "a")
    ns = np.unique(np.round(np.logspace(*config.expoentes_de_n_no_painel_b,
                                        config.pontos_de_n_no_painel_b)).astype(int) // 2 * 2)      # inteiros pares
    for n_periodos, estilo_linha in zip(config.duracoes_do_painel_b, ESTILOS_DE_LINHA):
        mde = [q * np.sqrt(variancia_planejada(int(n), n_periodos, modelo_variavel)) for n in ns]
        b.plot(ns, mde, color=ROXO, ls=estilo_linha)
        piso = q * desvio_choque / ((1 - phi) * np.sqrt(n_periodos - 1))
        b.plot([ns[0], ns[-1]], [piso, piso], color=CINZA_CLARO, lw=0.7, ls=estilo_linha)
        b.text(ns[-1] * 1.12, mde[-1], f"$T={n_periodos}$", color=ROXO, fontsize=FONTE_MEDIA, va="center")
    b.axhline(delta, color=CINZA_CLARO, ls="--", lw=0.9)
    b.text(110, 0.03, "linhas cinza: piso de cada duração", color=CINZA, fontsize=FONTE_PEQUENA)
    b.set_xscale("log")
    b.set_xlabel("Unidades por período, $n$")
    b.set_ylabel("MDE do efeito de longo prazo")
    b.xaxis.set_major_locator(FixedLocator([100, 1000, 10000]))
    b.xaxis.set_major_formatter(FORMATO_MILHAR)
    b.xaxis.set_minor_locator(NullLocator())
    b.yaxis.set_major_formatter(FORMATO_VIRGULA)
    b.set_title("Efeito variável")
    b.set_ylim(0, 0.36)
    b.set_xlim(90, 60000)
    letra_do_painel(b, "b")
    return figura


# aparência de gráfico científico padrão do Matplotlib: moldura completa, grade e legenda em caixa
# (legado/parte3/parte3_figuras.py:109-117)
APARENCIA_COMPUTACIONAL = {
    "axes.spines.top": True, "axes.spines.right": True, "axes.grid": True, "axes.axisbelow": True,
    "grid.linestyle": ":", "grid.linewidth": 0.6, "grid.color": "#B0B0B0",
    "legend.frameon": True, "legend.framealpha": 1.0, "legend.edgecolor": "#808080", "legend.fancybox": False,
    "xtick.direction": "in", "ytick.direction": "in", "xtick.top": True, "ytick.right": True,
    "axes.titlelocation": "center", "font.size": 10, "axes.labelsize": 10, "axes.titlesize": 10,
    "xtick.labelsize": 9, "ytick.labelsize": 9, "legend.fontsize": 9, "legend.title_fontsize": 9,
    "lines.linewidth": 1.3}


def fig_fronteira(simulacao, parametros, aparencia="padrao"):
    """Figura 3.4: fronteira n*(T) das fórmulas e custo J = n T + c_d T, para efeito constante e variável.

    Solução do problema (3.15) por duração; o marcador vazado indica o mínimo de cada caso.
    aparencia="padrao": mesma aparência das demais figuras (eixos abertos, rótulos junto das curvas).
    aparencia="computacional": moldura completa, grade e legenda em caixa (APARENCIA_COMPUTACIONAL).
    Migrada de fig_fronteira (legado/parte3/parte3_figuras.py:120-169).
    """
    custo_periodo = parametros.otimizacao.custo_periodo
    fronteira_constante, fronteira_variavel = fronteiras_com_custo(simulacao, custo_periodo)
    duracoes = list(parametros.otimizacao.duracoes)
    if aparencia == "padrao":
        figura, (a, b) = plt.subplots(1, 2, figsize=(6.5, 2.9), gridspec_kw=dict(wspace=0.42))
        for fronteira, cor, marcador in ((fronteira_constante, ROXO, "o"), (fronteira_variavel, LARANJA, "s")):
            viaveis = [linha for linha in fronteira if linha["viavel"]]
            a.plot([linha["T"] for linha in viaveis], [linha["n"] for linha in viaveis], color=cor, marker=marcador,
                   ms=4)
            b.plot([linha["T"] for linha in viaveis], [linha["custo_dia"] for linha in viaveis], color=cor,
                   marker=marcador, ms=4)
            otimo = min(viaveis, key=custo_e_duracao)
            b.plot(otimo["T"], otimo["custo_dia"], marker=marcador, ms=9, mfc="none", mec=cor, mew=1.2)
        for linha in fronteira_variavel:
            if not linha["viavel"]:
                a.text(linha["T"], 2600, "inviável", color=LARANJA, fontsize=FONTE_PEQUENA, rotation=90,
                       ha="center", va="bottom")
        a.text(30, 1500, "efeito variável", color=LARANJA, fontsize=FONTE_MEDIA)
        a.text(9, 150, "efeito constante", color=ROXO, fontsize=FONTE_MEDIA)
        a.set_yscale("log")
        a.set_xlabel("Duração $T$ (períodos)")
        a.set_ylabel("Menor $n$ que atinge o poder")
        a.yaxis.set_major_locator(FixedLocator([100, 300, 1000, 3000]))
        a.yaxis.set_major_formatter(FORMATO_MILHAR)
        a.yaxis.set_minor_locator(NullLocator())
        a.set_xticks(duracoes)
        a.set_ylim(90, 6000)
        a.set_title("Fronteira entre duração e tráfego")
        letra_do_painel(a, "a")
        b.set_xlabel("Duração $T$ (períodos)")
        b.set_ylabel("Custo $J(n,T)$, em unidades")
        b.yaxis.set_major_formatter(FORMATO_MILHAR)
        b.set_xticks(duracoes)
        b.set_ylim(5000, 42000)
        b.set_title(f"Custo com um dia valendo {custo_periodo:g} unidades")
        letra_do_painel(b, "b")
        return figura
    with plt.rc_context(APARENCIA_COMPUTACIONAL):
        figura, (a, b) = plt.subplots(1, 2, figsize=(6.5, 3.0), gridspec_kw=dict(wspace=0.40))
        for fronteira, cor, marcador, nome in ((fronteira_constante, ROXO, "o", "constante"),
                                               (fronteira_variavel, LARANJA, "s", "variável")):
            viaveis = [linha for linha in fronteira if linha["viavel"]]
            a.plot([linha["T"] for linha in viaveis], [linha["n"] for linha in viaveis], color=cor, marker=marcador,
                   ms=4.5)
            b.plot([linha["T"] for linha in viaveis], [linha["custo_dia"] for linha in viaveis], color=cor,
                   marker=marcador, ms=4.5, label="efeito " + nome)
            otimo = min(viaveis, key=custo_e_duracao)
            b.plot(otimo["T"], otimo["custo_dia"], marker="o", ms=11, mfc="none", mec="black", mew=1.1, ls="none")
        inviaveis = [linha["T"] for linha in fronteira_variavel if not linha["viavel"]]
        a.plot(inviaveis, [3500] * len(inviaveis), marker="x", ms=6, mew=1.4, color=LARANJA, ls="none")
        b.plot([], [], marker="x", ms=6, mew=1.4, color=LARANJA, ls="none", label="efeito variável: inviável")
        a.set_yscale("log")
        a.set_xlabel("Duração $T$ (períodos)")
        a.set_ylabel("Menor $n$ que atinge o poder")
        a.yaxis.set_major_locator(FixedLocator([100, 300, 1000, 3000]))
        a.yaxis.set_major_formatter(FORMATO_MILHAR)
        a.yaxis.set_minor_locator(NullLocator())
        a.set_xticks(duracoes)
        a.set_xlim(3.5, 59.5)
        a.set_ylim(90, 6500)
        a.set_title("Unidades por período")
        letra_do_painel(a, "a")
        b.plot([], [], marker="o", ms=9, mfc="none", mec="black", mew=1.1, ls="none", label="menor custo")
        b.set_xlabel("Duração $T$ (períodos)")
        b.set_ylabel("Custo $J(n,T)$, em unidades")
        b.yaxis.set_major_formatter(FORMATO_MILHAR)
        b.set_xticks(duracoes)
        b.set_xlim(3.5, 59.5)
        b.set_ylim(4000, 43000)
        figura.legend(*b.get_legend_handles_labels(), loc="upper center", bbox_to_anchor=(0.5, -0.04), ncol=4,
                      handlelength=1.8, columnspacing=1.2, handletextpad=0.5)   # legenda única, abaixo dos painéis
        b.set_title("Custo do desenho")
        letra_do_painel(b, "b")
    return figura


def fig_grafo_conhecido(simulacao, parametros):
    """Figura 3.6: poder planejado para o efeito global com o grafo conhecido, por duração e número de regiões.

    Poder da equação (3.3) com a variância sigma^2/[pi (1-pi) r T] (expressão sem número da Seção 3.4).
    Migrada de fig_grafo_conhecido (legado/parte3/parte3_figuras.py:172-187).
    """
    par = simulacao["parametros"]
    desvio_erro, efeito_global = par["sigma"], par["tau_D"] + par["tau_V"]
    fracao = parametros.modelo.fracao_tratada
    figura, eixo = plt.subplots(figsize=(4.2, 2.9))
    duracoes = np.array(parametros.otimizacao.duracoes)
    for regioes, estilo_linha in zip(parametros.grafo.regioes_das_curvas, ESTILOS_DE_LINHA):
        poderes = [poder_teste_z(efeito_global / np.sqrt(variancia_global_com_regioes(desvio_erro, fracao, regioes,
                                                                                      n_periodos)), par["alfa"])
                   for n_periodos in duracoes]
        eixo.plot(duracoes, poderes, color=ROXO, ls=estilo_linha, marker="o", ms=3, label=f"$r={regioes}$")
    eixo.axhline(par["poder"], color=CINZA_CLARO, ls="--", lw=0.9)
    eixo.set_xlabel("Duração $T$ (períodos)")
    eixo.set_ylabel("Poder para o efeito global")
    eixo.set_xticks(duracoes)
    eixo.set_ylim(0, 1.05)
    eixo.set_xlim(5, 58)
    eixo.legend(loc="lower right", handlelength=2.2, title="regiões por período", title_fontsize=FONTE_MEDIA)
    eixo.yaxis.set_major_formatter(FORMATO_VIRGULA)
    eixo.set_title("Poder com o grafo conhecido")
    return figura


def fig_grafo_candidato(parametros):
    """Figura 3.7: fator 1/f_min^2 que multiplica a amostra quando a análise usa um grafo candidato.

    f_min = 1 - rho_max (1 - kappa_min) (Proposição 3.5.1), para kappa_min na faixa de configs/parte3.toml
    (figuras.faixa_de_kappa_min: de 0,3 a 1).
    Migrada de fig_grafo_candidato (legado/parte3/parte3_figuras.py:190-202).
    """
    figura, eixo = plt.subplots(figsize=(4.2, 2.9))
    config = parametros.figuras
    kappa = np.linspace(*config.faixa_de_kappa_min, config.pontos_de_kappa_min)
    for rho_max, estilo_linha in zip(config.rho_max_das_curvas, ("-", "--")):
        fator = 1 / fator_de_pior_caso(rho_max, kappa) ** 2
        eixo.plot(kappa, fator, color=LARANJA, ls=estilo_linha,
                  label=rf"$\rho_{{\max}}={rho_max:g}$".replace(".", "{,}"))
    eixo.set_yscale("log")
    eixo.set_xlabel(r"Menor fator de atenuação admitido, $\kappa_{\min}$")
    eixo.set_ylabel(r"Fator que multiplica a amostra, $1/f_{\min}^{2}$")
    eixo.yaxis.set_major_locator(FixedLocator([1, 2, 5, 10]))
    eixo.yaxis.set_major_formatter(FORMATO_VIRGULA)
    eixo.yaxis.set_minor_locator(NullLocator())
    eixo.xaxis.set_major_formatter(FORMATO_VIRGULA)
    eixo.set_ylim(0.9, 16)
    eixo.legend(loc="upper right", handlelength=2.2)
    eixo.set_title("Amostra exigida com grafo candidato")
    return figura


def fig_simulacao(simulacao, parametros):
    """Figura 3.9: taxas de rejeição simuladas com 1,96, com intervalo de 95%, e poder planejado (losangos).

    Migrada de fig_simulacao (legado/parte3/parte3_figuras.py:244-263).
    """
    cenarios, previsto = simulacao["cenarios"], previsoes(simulacao, parametros)
    quantil = parametros.teste.quantil_dos_limites
    figura, (a, b) = plt.subplots(1, 2, figsize=(5.2, 3.6), sharey=True, gridspec_kw=dict(wspace=0.08))
    posicoes = np.arange(len(LINHAS_DA_FIGURA))[::-1]
    for y, (_rotulo, sem_efeito, com_efeito, chave_previsao) in zip(posicoes, LINHAS_DA_FIGURA):
        for eixo, (cenario, chave) in ((a, sem_efeito), (b, com_efeito)):
            taxa = cenarios[cenario][chave]
            eixo.errorbar(taxa["taxa"], y, xerr=quantil * taxa["ep"], fmt="o", color=ROXO, ms=3.5, lw=1, capsize=0)
        if chave_previsao:
            b.plot(previsto[chave_previsao], y, marker="D", ms=5, mfc="none", mec=LARANJA, mew=1.0, ls="none")
    a.axvline(parametros.teste.alfa, color=CINZA_CLARO, ls="--", lw=0.9)
    b.axvline(parametros.teste.poder, color=CINZA_CLARO, ls="--", lw=0.9)
    a.set_yticks(posicoes)
    a.set_yticklabels([linha[0] for linha in LINHAS_DA_FIGURA])
    a.tick_params(axis="y", length=0)
    b.tick_params(axis="y", length=0)
    a.set_xlim(0, 0.47)
    b.set_xlim(0.3, 1.02)
    a.xaxis.set_major_formatter(FORMATO_VIRGULA)
    b.xaxis.set_major_formatter(FORMATO_VIRGULA)
    a.set_xlabel("Taxa de rejeição\nsem efeito")
    b.set_xlabel("Taxa de rejeição\ncom efeito igual ao MDE")
    a.set_title("Erro tipo I")
    b.set_title("Poder")
    a.plot([], [], "o", color=ROXO, ms=3.5, label="simulado")
    a.plot([], [], marker="D", ms=5, mfc="none", mec=LARANJA, ls="none", label="planejado")
    a.legend(loc="lower right", handletextpad=0.2, borderaxespad=0.2)
    return figura


def fig_restricoes(restricoes, parametros):
    """Figura 3.8: erro tipo I e poder antes (fórmulas, 1,96) e depois (c calibrado) das restrições simuladas.

    As barras são o intervalo de 95% de Monte Carlo; as faixas cinza marcam as regiões que cumprem as
    restrições do problema (3.18).
    restricoes: conteúdo de parte3_restricoes.json.
    As linhas são as de comparacao.cenarios_das_restricoes(parametros); cenário ausente do arquivo é pulado com
    aviso no log, e cenário sem ponto de partida (sem "erro_inicial") não tem o que desenhar.
    Migrada de fig_restricoes (legado/parte3/parte3_figuras.py:344-369).
    """
    quantil, teste = parametros.teste.quantil_dos_limites, parametros.teste
    linhas = [(rotulo, dados) for rotulo, dados in resultados_dos_cenarios(restricoes, parametros)
              if "erro_inicial" in dados]
    figura, (a, b) = plt.subplots(1, 2, figsize=(5.2, 3.3), sharey=True, gridspec_kw=dict(wspace=0.08))
    posicoes = np.arange(len(linhas))[::-1]
    a.axvspan(0, teste.alfa, color=CINZA_CLARO, alpha=0.25, lw=0)
    b.axvspan(teste.poder, 0.90, color=CINZA_CLARO, alpha=0.25, lw=0)
    for y, (_rotulo, dados) in zip(posicoes, linhas):
        erro_inicial, ep_erro_inicial = dados["erro_inicial"]
        a.errorbar(erro_inicial, y + 0.16, xerr=quantil * ep_erro_inicial, fmt="o", ms=4, mfc="white", mec=LARANJA,
                   ecolor=LARANJA, lw=1)
        if dados.get("poder_inicial"):
            poder_inicial, ep_poder_inicial = dados["poder_inicial"]
            b.errorbar(poder_inicial, y + 0.16, xerr=quantil * ep_poder_inicial, fmt="o", ms=4, mfc="white",
                       mec=LARANJA, ecolor=LARANJA, lw=1)
        if dados.get("aceito"):
            a.errorbar(dados["erro"], y - 0.16, xerr=quantil * dados["erro_ep"], fmt="o", ms=3.5, color=ROXO, lw=1)
            b.errorbar(dados["poder"], y - 0.16, xerr=quantil * dados["poder_ep"], fmt="o", ms=3.5, color=ROXO,
                       lw=1)
    a.set_yticks(posicoes)
    a.set_yticklabels([linha[0] for linha in linhas])
    a.tick_params(axis="y", length=0)
    b.tick_params(axis="y", length=0)
    maior_erro = max((dados["erro_inicial"][0] for _, dados in linhas), default=0.0)
    a.set_xlim(0, max(0.11, maior_erro + 0.05))
    b.set_xlim(0.74, 0.90)
    a.xaxis.set_major_formatter(FORMATO_VIRGULA)
    b.xaxis.set_major_formatter(FORMATO_VIRGULA)
    a.set_xlabel("Taxa de rejeição\nsem efeito")
    b.set_xlabel("Taxa de rejeição\ncom efeito igual ao MDE")
    a.set_title("Erro tipo I")
    b.set_title("Poder")
    a.plot([], [], "o", ms=4, mfc="white", mec=LARANJA, label="fórmulas, 1,96")
    a.plot([], [], "o", ms=3.5, color=ROXO, label="desenho aceito")
    a.legend(loc="lower right", handletextpad=0.2, borderaxespad=0.2)
    return figura


def figuras_da_simulacao(simulacao, parametros):
    """Figuras que dependem de parte3_simulacao.json (ou de nada), com o nome de arquivo do código antigo.

    Migrada de todas (legado/parte3/parte3_figuras.py:411-416).
    """
    return {"fig_3_poder_mde": fig_poder_mde(parametros),
            "fig_3_variancia": fig_variancia(simulacao, parametros),
            "fig_3_fronteira": fig_fronteira(simulacao, parametros, parametros.figuras.aparencia_da_fronteira),
            "fig_3_grafo_conhecido": fig_grafo_conhecido(simulacao, parametros),
            "fig_3_grafo_candidato": fig_grafo_candidato(parametros),
            "fig_3_simulacao": fig_simulacao(simulacao, parametros)}
