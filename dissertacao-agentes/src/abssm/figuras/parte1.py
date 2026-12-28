"""Figuras da Parte 1: exemplo do filtro (2.2 e 2.3) e estudo de simulação (2.4 a 2.9).

Migrado de legado/parte1/exemplo_kalman.py (estilo, eixo, fig_series, fig_tau_variancias) e de
legado/parte1/figuras_cap1.py (base, efeito, variancia e as seis chamadas do fim do arquivo). As cores, os
tamanhos e os textos são os do código antigo, que desenhou as figuras que estão no texto; a troca pela paleta
única do repositório (abssm.figuras.estilo) depende da resposta da autora à lacuna L1-M-008.

Cada figura tem duas funções: monta_* desenha e devolve a figura (é o que os testes de regressão comparam com
o código antigo) e fig_* monta e grava. As duas partes rodam dentro de um contexto de estilo
(contexto_do_exemplo, contexto_da_simulacao), sem alterar o estilo das figuras das outras partes. Valores de
planejamento (efeito de longo prazo, dias com mais unidades) chegam como argumento, vindos de
configs/parte1.toml.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402  (o backend é escolhido antes de importar pyplot)
import numpy as np  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.ticker import FuncFormatter, NullFormatter  # noqa: E402

from abssm.infra.tabular import filtra  # noqa: E402
from abssm.parte1.parametros import (CENARIOS_DA_BASE_DETERMINISTICA, CENARIOS_DA_BASE_ESTOCASTICA,  # noqa: E402
                                     CENARIOS_DE_EFEITO_CONSTANTE, MODELOS_DINAMICOS, NOMES_DOS_MODELOS_CONSTANTES)

# ----------------------------------------------------------------------------- exemplo do filtro
# Paleta do exemplo (legado/parte1/exemplo_kalman.py:45-52).
COR = {
    "controle": "#7E6BBF", "controle_claro": "#ECE8F6",
    "tratado": "#FF7822", "tratado_claro": "#FFE8D9",
    "ee": "#3E8F82",          # espaço de estados (M3 nas Figuras 2.6 a 2.9)
    "m1": "#C8963E",          # contraste por período (M1)
    "ref": "#8FA89D",         # valor verdadeiro
    "texto": "#333333", "grade": "#E6E6E6", "eixo": "#595959",
}
ESTILO_DO_EXEMPLO = {       # legado/parte1/exemplo_kalman.py:154-162
    "font.family": "DejaVu Sans", "mathtext.fontset": "dejavusans",
    "font.size": 8.5, "axes.titlesize": 9, "axes.labelsize": 8.5,
    "xtick.labelsize": 8, "ytick.labelsize": 8, "legend.fontsize": 8,
    "axes.edgecolor": COR["grade"], "axes.labelcolor": COR["texto"],
    "xtick.color": COR["texto"], "ytick.color": COR["texto"],
    "text.color": COR["texto"], "pdf.fonttype": 42,
}
TRACO_DA_PREDICAO = (0, (1.5, 1.5))


def _contexto(parametros):
    """Contexto de estilo que parte do padrão do Matplotlib e aplica só os parâmetros dados."""
    return plt.rc_context({**matplotlib.rcParamsDefault, **parametros, "backend": matplotlib.get_backend()})


def contexto_do_exemplo():
    """Estilo das Figuras 2.2 e 2.3 (estilo() do programa antigo, legado/parte1/exemplo_kalman.py:154-162)."""
    return _contexto(ESTILO_DO_EXEMPLO)


def contexto_da_simulacao():
    """Estilo das Figuras 2.4 a 2.9 (legado/parte1/figuras_cap1.py:12-14)."""
    return _contexto(ESTILO_DA_SIMULACAO)


def _uma_casa(valor, _posicao):
    return f"{valor:.1f}".replace(".", ",")


def _duas_casas(valor, _posicao):
    return f"{valor:.2f}".replace(".", ",").replace("-", "\u2212")


def _prepara_eixo(eixo):
    """Grade clara e sem as bordas de cima e da direita (legado/parte1/exemplo_kalman.py:165-170)."""
    eixo.grid(True, color=COR["grade"], linewidth=0.7)
    eixo.set_axisbelow(True)
    for lado in ("top", "right"):
        eixo.spines[lado].set_visible(False)
    eixo.tick_params(length=2.5, color=COR["grade"])


def _grava(figura, caminho, **opcoes):
    caminho = Path(caminho)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    figura.savefig(caminho, **opcoes)
    plt.close(figura)
    return caminho


def monta_series_do_exemplo(nivel, medias, trajetoria, efeito_verdadeiro):
    """Figura 2.2: médias observadas de cada grupo (pontos) e níveis filtrados (linhas). Devolve a figura.

    nivel: nível usado para gerar os dados (tracejado); trajetoria: abssm.parte1.exemplo_filtro.TrajetoriaDoFiltro.
    Chamar dentro de contexto_do_exemplo(). Migrada de fig_series (legado/parte1/exemplo_kalman.py:173-205).
    """
    n_periodos = len(nivel)
    periodos = np.arange(1, n_periodos + 1)
    nivel_filtrado, efeito_filtrado = trajetoria.estado_filtrado[:, 0], trajetoria.estado_filtrado[:, 1]
    figura, eixo = plt.subplots(figsize=(6.2, 3.0))
    _prepara_eixo(eixo)
    eixo.plot(periodos, nivel, ls="--", lw=1.1, color=COR["ref"], zorder=2,
              label=r"Verdadeiro: $\mu_t$ e $\mu_t + \tau$")
    eixo.plot(periodos, nivel + efeito_verdadeiro, ls="--", lw=1.1, color=COR["ref"], zorder=2)
    eixo.plot(periodos, nivel_filtrado, lw=2.0, color=COR["controle"], zorder=3,
              label=r"Filtrado, controle: $\hat{\mu}_{t|t}$")
    eixo.plot(periodos, nivel_filtrado + efeito_filtrado, lw=2.0, color=COR["tratado"], zorder=3,
              label=r"Filtrado, tratamento: $\hat{\mu}_{t|t} + \hat{\tau}_{t|t}$")
    eixo.scatter(periodos, medias[:, 0], s=34, color=COR["controle_claro"], edgecolor=COR["controle"],
                 linewidth=1.3, zorder=4, label=r"Média observada, controle: $\bar{Y}_{0,t}$")
    eixo.scatter(periodos, medias[:, 1], s=34, color=COR["tratado"], edgecolor=COR["tratado"],
                 linewidth=1.3, zorder=4, label=r"Média observada, tratamento: $\bar{Y}_{1,t}$")
    # chave indicando o efeito filtrado no último período
    x = n_periodos + 0.18
    y_controle, y_tratamento = nivel_filtrado[-1], nivel_filtrado[-1] + efeito_filtrado[-1]
    eixo.annotate("", xy=(x, y_tratamento), xytext=(x, y_controle),
                  arrowprops=dict(arrowstyle="<->", color=COR["ee"], lw=1.2, shrinkA=0, shrinkB=0))
    rotulo = r"$\hat{\tau}_{%d|%d} = %s$" % (n_periodos, n_periodos,
                                             f"{efeito_filtrado[-1]:.3f}".replace(".", "{,}"))
    eixo.text(x + 0.07, (y_controle + y_tratamento) / 2, rotulo, va="center", ha="left", color=COR["ee"],
              fontsize=8.5)
    eixo.set_xlim(0.7, n_periodos + 1.05)
    eixo.set_xticks(periodos)
    eixo.set_xlabel("Período $t$")
    eixo.set_ylabel("Métrica")
    eixo.yaxis.set_major_formatter(FuncFormatter(_uma_casa))
    figura.legend(*eixo.get_legend_handles_labels(), loc="upper center", bbox_to_anchor=(0.5, 0.0), ncol=2,
                  frameon=False, columnspacing=1.6)
    figura.tight_layout()
    return figura


def fig_series_do_exemplo(nivel, medias, trajetoria, efeito_verdadeiro, caminho):
    """Monta e grava a Figura 2.2 (legado/parte1/exemplo_kalman.py:206; só PDF, E1-G-10). Devolve o caminho."""
    with contexto_do_exemplo():
        return _grava(monta_series_do_exemplo(nivel, medias, trajetoria, efeito_verdadeiro), caminho,
                      bbox_inches="tight")


def monta_efeito_e_variancias_do_exemplo(medias, trajetoria, efeito_verdadeiro, quantil):
    """Figura 2.3: (a) efeito filtrado com faixa de 95%, contrastes e efeito verdadeiro; (b) variâncias.

    No painel (b), marcadores vazios são as variâncias após a predição (a partir do período 2) e cheios, após
    a correção. Devolve a figura; chamar dentro de contexto_do_exemplo().
    Migrada de fig_tau_variancias (legado/parte1/exemplo_kalman.py:211-268).
    """
    n_periodos = len(medias)
    periodos = np.arange(1, n_periodos + 1)
    efeito_filtrado = trajetoria.estado_filtrado[:, 1]
    cov_filtrada, cov_predita = trajetoria.cov_filtrada, trajetoria.cov_predita
    contrastes = medias[:, 1] - medias[:, 0]
    faixa = quantil * np.sqrt(cov_filtrada[:, 1, 1])
    quantil_no_rotulo = f"{quantil:g}".replace(".", "{,}")
    efeito_no_rotulo = f"{efeito_verdadeiro:g}".replace(".", "{,}")
    figura, (eixo_a, eixo_b) = plt.subplots(1, 2, figsize=(6.4, 2.75), gridspec_kw={"wspace": 0.32})
    for eixo in (eixo_a, eixo_b):
        _prepara_eixo(eixo)
        eixo.set_xticks(periodos)
        eixo.set_xlabel("Período $t$")
        eixo.set_xlim(0.6, n_periodos + 0.4)

    # (a) estimativa do efeito
    eixo_a.fill_between(periodos, efeito_filtrado - faixa, efeito_filtrado + faixa, color=COR["ee"], alpha=0.14,
                        lw=0, label=r"Intervalo de 95%: $\hat{\tau}_{t|t} \pm " + quantil_no_rotulo
                        + r"\sqrt{P_{\tau\tau,t|t}}$")
    eixo_a.axhline(efeito_verdadeiro, ls="--", lw=1.1, color=COR["ref"],
                   label=r"Efeito verdadeiro, $\tau = " + efeito_no_rotulo + "$")
    eixo_a.scatter(periodos, contrastes, s=16, color=COR["m1"], zorder=4,
                   label=r"Contraste do período, $D_t = \bar{Y}_{1,t} - \bar{Y}_{0,t}$")
    eixo_a.plot(periodos, efeito_filtrado, color=COR["ee"], lw=2.2, marker="o", ms=4.5, zorder=5,
                label=r"Estimativa filtrada, $\hat{\tau}_{t|t}$")
    eixo_a.set_title("(a) Efeito do tratamento", loc="left", fontweight="bold")
    eixo_a.set_ylabel(r"$\tau$")
    eixo_a.yaxis.set_major_formatter(FuncFormatter(_duas_casas))

    # (b) variâncias: a predição (pontilhado) sobe, a correção (sólido) desce
    for k, cor in ((0, COR["controle"]), (1, COR["ee"])):
        for i in range(1, n_periodos):
            eixo_b.plot([i, i + 1], [cov_filtrada[i - 1, k, k], cov_predita[i, k, k]], color=cor, lw=1.0,
                        ls=TRACO_DA_PREDICAO, zorder=2)
            eixo_b.plot([i + 1, i + 1], [cov_predita[i, k, k], cov_filtrada[i, k, k]], color=cor, lw=1.8, zorder=3)
        eixo_b.scatter(periodos[1:], cov_predita[1:, k, k], s=22, facecolor="white", edgecolor=cor, lw=1.3,
                       zorder=4)
        eixo_b.scatter(periodos, cov_filtrada[:, k, k], s=22, color=cor, zorder=5)
    cinza = COR["eixo"]
    alcas = [
        Line2D([], [], color=COR["controle"], lw=1.8),
        Line2D([], [], color=COR["ee"], lw=1.8),
        Line2D([], [], color=cinza, lw=1.0, ls=TRACO_DA_PREDICAO, marker="o", ms=4.5, mfc="white", mec=cinza,
               mew=1.3),
        Line2D([], [], color=cinza, lw=1.8, marker="o", ms=4.5),
    ]
    nomes = [r"Nível, $P_{\mu\mu}$", r"Efeito, $P_{\tau\tau}$", r"Predição: chega a $P_{t|t-1}$",
             r"Correção: chega a $P_{t|t}$"]
    eixo_b.set_title("(b) Variâncias de estimação", loc="left", fontweight="bold")
    eixo_b.set_ylabel("Variância")
    eixo_b.set_ylim(0, 0.165)
    eixo_b.yaxis.set_major_formatter(FuncFormatter(_duas_casas))

    alcas_a, rotulos_a = eixo_a.get_legend_handles_labels()
    ordem = [3, 2, 0, 1]
    eixo_a.legend([alcas_a[i] for i in ordem], [rotulos_a[i] for i in ordem], loc="upper center",
                  bbox_to_anchor=(0.5, -0.24), frameon=False, ncol=1)
    eixo_b.legend(alcas, nomes, loc="upper center", bbox_to_anchor=(0.5, -0.24), frameon=False, ncol=1)
    return figura


def fig_efeito_e_variancias_do_exemplo(medias, trajetoria, efeito_verdadeiro, quantil, caminho):
    """Monta e grava a Figura 2.3 (legado/parte1/exemplo_kalman.py:269; só PDF, E1-G-10). Devolve o caminho."""
    with contexto_do_exemplo():
        return _grava(monta_efeito_e_variancias_do_exemplo(medias, trajetoria, efeito_verdadeiro, quantil), caminho,
                      bbox_inches="tight")


# ----------------------------------------------------------------------------- estudo de simulação
ESTILO_DA_SIMULACAO = {     # legado/parte1/figuras_cap1.py:12-14
    "font.size": 9, "axes.titlesize": 9, "axes.labelsize": 9, "legend.fontsize": 8, "xtick.labelsize": 7,
    "ytick.labelsize": 7, "axes.spines.top": False, "axes.spines.right": False, "axes.titlelocation": "left",
    "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6, "legend.frameon": False,
    "pdf.fonttype": 42}
CINZA = "#6B6B6B"
TRACO_DO_EFEITO_DO_DIA, TRACO_DO_LONGO_PRAZO, TRACO_CURTO = (0, (4, 2)), (0, (1, 1.8)), (0, (3, 1.3))
# Estilo de cada versão dinâmica e de cada modelo com tau constante (legado/parte1/figuras_cap1.py:16-21).
ESTILO_DOS_DINAMICOS = {
    "M1": dict(color="#B5832A", marker="o", lw=0.6, ms=2.2, mfc="white", mew=0.55, zorder=2),
    "M2": dict(color="#D9785A", marker="s", lw=0.7, ms=1.9, mew=0, ls=TRACO_CURTO, zorder=3),
    "M2c": dict(color="#A8452D", marker="^", lw=0.7, ms=2.3, mew=0, zorder=4),
    "M3": dict(color="#2F7F73", lw=1.1, zorder=5)}
NOMES_DOS_DINAMICOS = {"M1": "M1: efeito por período", "M2": "M2: decaimento exponencial",
                       "M2c": "M2c: decaimento, $W$ centrado", "M3": "M3: espaço de estados"}
ESTILO_DOS_CONSTANTES = {"simples": ESTILO_DOS_DINAMICOS["M1"], "det": dict(ESTILO_DOS_DINAMICOS["M2c"], ls=TRACO_CURTO),
                         "ee": ESTILO_DOS_DINAMICOS["M3"]}
MARGENS = dict(left=0.09, right=0.985, top=0.905, bottom=0.315, wspace=0.07)
LEGENDA = dict(loc="lower center", ncol=3, bbox_to_anchor=(0.5, 0.0), columnspacing=1.2, handlelength=2.4)
COR_DA_FAIXA_DE_FIM_DE_SEMANA = "#EBEBEB"
MARCAS_DO_EIXO_DOS_DIAS = [1, 8, 15, 22, 29]
LIMITES_DA_VARIANCIA, MARCAS_DA_VARIANCIA = (5e-4, 4.5e-2), [1e-3, 3e-3, 1e-2, 3e-2]


def _uma_casa_com_menos(valor, _posicao):
    return f"{valor:.1f}".replace(".", ",").replace("-", "\u2212")


def _geral_com_virgula(valor, _posicao):
    return f"{valor:g}".replace(".", ",")


def faixas_dos_dias_com_fator(n_dias, dias_da_semana_com_fator, periodo_sazonal):
    """Faixas [primeiro dia - 0,5; último dia + 0,5] de cada sequência de dias com mais unidades.

    O dia t do estudo cai no dia da semana (t - 1) mod periodo_sazonal + 1, com 1 = segunda-feira
    (abssm.parte1.gerador). Com 30 dias e os dias 5, 6 e 7 (sexta a domingo; ctx:2317, ctx:2322), dá as faixas
    [k - 0,5; k + 2,5] para k = 5, 12, 19 e 26, que o código antigo escreve direto
    (legado/parte1/figuras_cap1.py:60).
    """
    com_fator = [dia for dia in range(1, n_dias + 1) if (dia - 1) % periodo_sazonal + 1 in dias_da_semana_com_fator]
    faixas = []
    for dia in com_fator:
        if faixas and dia == faixas[-1][1] + 1:
            faixas[-1][1] = dia
        else:
            faixas.append([dia, dia])
    return [(primeiro - 0.5, ultimo + 0.5) for primeiro, ultimo in faixas]


def _paineis(cenarios, titulos, n_dias):
    """Um painel por cenário, com o eixo dos dias (legado/parte1/figuras_cap1.py:29-34)."""
    figura, eixos = plt.subplots(1, len(cenarios), figsize=(6.3, 2.7), sharex=True, sharey=True)
    for eixo, titulo in zip(eixos, titulos):
        eixo.set_title(titulo, loc="left")
        eixo.set_xlim(0, n_dias + 1)
        eixo.set_xticks(MARCAS_DO_EIXO_DOS_DIAS)
        eixo.set_xlabel("Dia $t$")
        eixo.grid(True, color="#E6E6E6", lw=.4)
        eixo.set_axisbelow(True)
    figura.subplots_adjust(**MARGENS)
    return figura, eixos


def _do_cenario(diario, cenario):
    """Linhas do cenário, em ordem de dia."""
    grupo = filtra(diario, diario["cenario"] == cenario)
    ordem = np.argsort(grupo["dia"], kind="stable")
    return {nome: valores[ordem] for nome, valores in grupo.items()}


def monta_efeito_por_dia(diario, cenarios, titulos, modelos, estilos, nomes, limites, efeito_longo_prazo,
                         com_efeito_do_dia=True):
    """Efeito estimado no dia t por modelo, com os dados acumulados até o dia t (Figuras 2.4, 2.6 e 2.7).

    Linha pontilhada em efeito_longo_prazo (tau_bar do gerador, ctx:2326; o código antigo escreve 0,25 em
    figuras_cap1.py:43); com com_efeito_do_dia=True, linha tracejada com o efeito verdadeiro de cada dia.
    diario: tabela lida de estimativas_diarias (abssm.infra.tabular.le_csv). Devolve a figura; chamar dentro
    de contexto_da_simulacao(). Migrada de efeito (legado/parte1/figuras_cap1.py:39-54).
    """
    n_dias = int(diario["dia"].max())
    figura, eixos = _paineis(cenarios, titulos, n_dias)
    for eixo, cenario in zip(eixos, cenarios):
        serie = _do_cenario(diario, cenario)
        eixo.axhline(efeito_longo_prazo, color=CINZA, lw=.7, ls=TRACO_DO_LONGO_PRAZO)
        if com_efeito_do_dia:
            eixo.plot(serie["dia"], serie["tau_t"], color=CINZA, lw=.9, ls=TRACO_DO_EFEITO_DO_DIA, zorder=1)
        for modelo in modelos:
            eixo.plot(serie["dia"], serie["tau_" + modelo], **estilos[modelo])
        eixo.set_ylim(*limites)
        eixo.yaxis.set_major_formatter(FuncFormatter(_uma_casa_com_menos))
    eixos[0].set_ylabel(r"Efeito estimado no dia $t$")
    alcas = [Line2D([], [], **estilos[modelo]) for modelo in modelos]
    rotulos = [nomes[modelo] for modelo in modelos]
    if com_efeito_do_dia:
        alcas += [Line2D([], [], color=CINZA, lw=.9, ls=TRACO_DO_EFEITO_DO_DIA),
                  Line2D([], [], color=CINZA, lw=.7, ls=TRACO_DO_LONGO_PRAZO)]
        rotulos += [r"Efeito verdadeiro do dia, $\tau_t$", r"Efeito de longo prazo, $\bar{\tau}$"]
    else:
        alcas += [Line2D([], [], color=CINZA, lw=.7, ls=TRACO_DO_LONGO_PRAZO)]
        rotulos += [r"Efeito verdadeiro, $\tau$"]
    figura.legend(alcas, rotulos, **LEGENDA)
    return figura


def monta_variancia_por_dia(diario, cenarios, titulos, modelos, estilos, nomes, faixas):
    """Variância estimada no dia t por modelo, em escala logarítmica (Figuras 2.5, 2.8 e 2.9).

    faixas: lista de (início, fim) das faixas cinza, que marcam os dias de sexta-feira a domingo
    (faixas_dos_dias_com_fator). Devolve a figura; chamar dentro de contexto_da_simulacao().
    Migrada de variancia (legado/parte1/figuras_cap1.py:56-66).
    """
    n_dias = int(diario["dia"].max())
    figura, eixos = _paineis(cenarios, titulos, n_dias)
    for eixo, cenario in zip(eixos, cenarios):
        serie = _do_cenario(diario, cenario)
        for inicio, fim in faixas:
            eixo.axvspan(inicio, fim, color=COR_DA_FAIXA_DE_FIM_DE_SEMANA, lw=0, zorder=0)
        for modelo in modelos:
            eixo.plot(serie["dia"], serie["var_" + modelo], **estilos[modelo])
        eixo.set_yscale("log")
        eixo.set_ylim(*LIMITES_DA_VARIANCIA)
        eixo.set_yticks(MARCAS_DA_VARIANCIA)
        eixo.yaxis.set_major_formatter(FuncFormatter(_geral_com_virgula))
        eixo.yaxis.set_minor_formatter(NullFormatter())
    eixos[0].set_ylabel(r"Variância estimada no dia $t$")
    alcas = ([Line2D([], [], **estilos[modelo]) for modelo in modelos]
             + [plt.Rectangle((0, 0), 1, 1, color=COR_DA_FAIXA_DE_FIM_DE_SEMANA)])
    figura.legend(alcas, [nomes[modelo] for modelo in modelos] + ["Sexta-feira a domingo"], **LEGENDA)
    return figura


def _titulos_dos_efeitos(base):
    return [f"{base}C: efeito constante", f"{base}N: novidade", f"{base}Q: queda linear"]


TITULOS_DAS_BASES = ["DC: base determinística", "EC: base estocástica"]
LIMITES_DOS_DINAMICOS, LIMITES_DOS_CONSTANTES = (-0.15, 0.92), (0.0, 0.62)

# Arquivo de cada figura do estudo, com o número do texto e o nome que o código antigo usa
# (legado/parte1/figuras_cap1.py:70-76).
ARQUIVOS_DA_SIMULACAO = {
    "2.4": "fig_2_4_sim_constantes_efeito.pdf", "2.5": "fig_2_5_sim_constantes_variancia.pdf",
    "2.6": "fig_2_6_sim_det_efeito.pdf", "2.7": "fig_2_7_sim_est_efeito.pdf",
    "2.8": "fig_2_8_sim_det_variancia.pdf", "2.9": "fig_2_9_sim_est_variancia.pdf"}
ARQUIVOS_DO_EXEMPLO = {"2.2": "fig_2_2_kalman_exemplo_series.pdf", "2.3": "fig_2_3_kalman_exemplo_tau_variancias.pdf"}


def monta_figuras_da_simulacao(diario, efeito_longo_prazo, dias_da_semana_com_fator, periodo_sazonal):
    """As Figuras 2.4 a 2.9, na ordem do texto: {número: figura} (as seis chamadas de figuras_cap1.py:70-76).

    efeito_longo_prazo, dias_da_semana_com_fator: [gerador] de configs/parte1.toml; periodo_sazonal:
    [estimacao]. Chamar dentro de contexto_da_simulacao().
    """
    dinamicos = (MODELOS_DINAMICOS, ESTILO_DOS_DINAMICOS, NOMES_DOS_DINAMICOS)
    constantes = (tuple(NOMES_DOS_MODELOS_CONSTANTES), ESTILO_DOS_CONSTANTES, NOMES_DOS_MODELOS_CONSTANTES)
    deterministicos, estocasticos = list(CENARIOS_DA_BASE_DETERMINISTICA), list(CENARIOS_DA_BASE_ESTOCASTICA)
    efeito_constante = list(CENARIOS_DE_EFEITO_CONSTANTE)
    faixas = faixas_dos_dias_com_fator(int(diario["dia"].max()), dias_da_semana_com_fator, periodo_sazonal)
    return {
        "2.4": monta_efeito_por_dia(diario, efeito_constante, TITULOS_DAS_BASES, *constantes, LIMITES_DOS_CONSTANTES,
                                    efeito_longo_prazo, com_efeito_do_dia=False),
        "2.5": monta_variancia_por_dia(diario, efeito_constante, TITULOS_DAS_BASES, *constantes, faixas),
        "2.6": monta_efeito_por_dia(diario, deterministicos, _titulos_dos_efeitos("D"), *dinamicos,
                                    LIMITES_DOS_DINAMICOS, efeito_longo_prazo),
        "2.7": monta_efeito_por_dia(diario, estocasticos, _titulos_dos_efeitos("E"), *dinamicos,
                                    LIMITES_DOS_DINAMICOS, efeito_longo_prazo),
        "2.8": monta_variancia_por_dia(diario, deterministicos, _titulos_dos_efeitos("D"), *dinamicos, faixas),
        "2.9": monta_variancia_por_dia(diario, estocasticos, _titulos_dos_efeitos("E"), *dinamicos, faixas)}


def figuras_da_simulacao(diario, pasta, efeito_longo_prazo, dias_da_semana_com_fator, periodo_sazonal):
    """Monta e grava as Figuras 2.4 a 2.9; devolve os caminhos, na ordem do texto."""
    pasta = Path(pasta)
    with contexto_da_simulacao():
        figuras = monta_figuras_da_simulacao(diario, efeito_longo_prazo, dias_da_semana_com_fator, periodo_sazonal)
        return [_grava(figura, pasta / ARQUIVOS_DA_SIMULACAO[numero]) for numero, figura in figuras.items()]
