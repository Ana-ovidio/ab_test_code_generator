"""Single style of the figures: palette, font sizes, decimal comma and thousands dot on the axes."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402  (the backend is chosen before importing pyplot)
from matplotlib.ticker import FuncFormatter  # noqa: E402


def _with_comma(value, _position):
    return f"{value:g}".replace(".", ",")


def _with_thousands(value, _position):
    return f"{value:,.0f}".replace(",", ".")


class PlotStyle:
    PURPLE, ORANGE, GRAY, LIGHT_GRAY = "#5B48A8", "#E0782A", "#555555", "#BDBDBD"
    BASE_FONT, MEDIUM_FONT, SMALL_FONT = 9, 8, 7
    LINE_STYLES = (":", "-", "--")          # order of the curves in Figures 3.3(b) and 3.6
    COMMA_FORMAT = FuncFormatter(_with_comma)             # decimal comma on the axes
    THOUSANDS_FORMAT = FuncFormatter(_with_thousands)     # thousands dot on the axes

    RC_PARAMS = {
        "font.size": BASE_FONT, "axes.titlesize": BASE_FONT, "axes.labelsize": BASE_FONT,
        "legend.fontsize": MEDIUM_FONT, "xtick.labelsize": SMALL_FONT, "ytick.labelsize": SMALL_FONT,
        "axes.spines.top": False, "axes.spines.right": False, "axes.titleweight": "normal",
        "axes.titlelocation": "left", "legend.frameon": False, "savefig.dpi": 400, "savefig.bbox": "tight",
        "pdf.fonttype": 42, "xtick.direction": "out", "ytick.direction": "out", "axes.linewidth": 0.8,
        "lines.linewidth": 1.4}

    @classmethod
    def apply(cls):
        """Apply the style of the figures to Matplotlib."""
        plt.rcParams.update(cls.RC_PARAMS)

    @classmethod
    def panel_letter(cls, axis, letter):
        """Panel letter (a, b), in bold, above and to the left of the axis."""
        axis.text(-0.14, 1.04, letter, transform=axis.transAxes, fontsize=cls.BASE_FONT + 1, fontweight="bold",
                  va="bottom")
