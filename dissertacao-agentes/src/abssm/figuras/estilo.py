"""Estilo único das figuras: paleta, tamanhos de fonte, vírgula decimal e ponto de milhar.

Migrado de legado/parte3/parte3_figuras.py (constantes de cor e de fonte, estilo, virg, milhar, letra).
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402  (o backend é escolhido antes de importar pyplot)
from matplotlib.ticker import FuncFormatter  # noqa: E402

ROXO, LARANJA, CINZA, CINZA_CLARO = "#5B48A8", "#E0782A", "#555555", "#BDBDBD"
FONTE_BASE, FONTE_MEDIA, FONTE_PEQUENA = 9, 8, 7

PARAMETROS_DO_ESTILO = {
    "font.size": FONTE_BASE, "axes.titlesize": FONTE_BASE, "axes.labelsize": FONTE_BASE,
    "legend.fontsize": FONTE_MEDIA, "xtick.labelsize": FONTE_PEQUENA, "ytick.labelsize": FONTE_PEQUENA,
    "axes.spines.top": False, "axes.spines.right": False, "axes.titleweight": "normal",
    "axes.titlelocation": "left", "legend.frameon": False, "savefig.dpi": 400, "savefig.bbox": "tight",
    "pdf.fonttype": 42, "xtick.direction": "out", "ytick.direction": "out", "axes.linewidth": 0.8,
    "lines.linewidth": 1.4}


def aplica_estilo():
    """Aplica o estilo das figuras ao Matplotlib (legado/parte3/parte3_figuras.py:24-30)."""
    plt.rcParams.update(PARAMETROS_DO_ESTILO)


def _com_virgula(valor, _posicao):
    return f"{valor:g}".replace(".", ",")


def _com_ponto_de_milhar(valor, _posicao):
    return f"{valor:,.0f}".replace(",", ".")


FORMATO_VIRGULA = FuncFormatter(_com_virgula)          # vírgula decimal nos eixos
FORMATO_MILHAR = FuncFormatter(_com_ponto_de_milhar)   # ponto de milhar nos eixos


def letra_do_painel(eixo, letra):
    """Letra do painel (a, b), em negrito, acima e à esquerda do eixo."""
    eixo.text(-0.14, 1.04, letra, transform=eixo.transAxes, fontsize=FONTE_BASE + 1, fontweight="bold",
              va="bottom")


def grava_figura(figura, caminho):
    """Grava a figura em PDF e a fecha."""
    caminho.parent.mkdir(parents=True, exist_ok=True)
    figura.savefig(caminho)
    plt.close(figura)
    return caminho
