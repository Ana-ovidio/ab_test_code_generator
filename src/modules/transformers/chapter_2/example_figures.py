"""Figures 2.2 and 2.3: numerical example of the Kalman filter.

Colours, sizes and texts are those of the original program, which drew the figures printed in the text; they
are kept here, apart from the single style of the other chapters (src/utils/plot_style.py). Each figure is
drawn and saved inside its own style context, so the style of the other figures is not changed. The texts
inside the figures are in Portuguese, the language of the dissertation.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402  (the backend is chosen before importing pyplot)
import numpy as np  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

from src.utils.base_transformer import BaseTransformer  # noqa: E402

COLOR = {
    "control": "#7E6BBF", "control_light": "#ECE8F6",
    "treated": "#FF7822", "treated_light": "#FFE8D9",
    "state_space": "#3E8F82",
    "per_period": "#C8963E",          # contrast per period
    "reference": "#8FA89D",           # true value
    "text": "#333333", "grid": "#E6E6E6", "axis": "#595959",
}
EXAMPLE_STYLE = {
    "font.family": "DejaVu Sans", "mathtext.fontset": "dejavusans",
    "font.size": 8.5, "axes.titlesize": 9, "axes.labelsize": 8.5,
    "xtick.labelsize": 8, "ytick.labelsize": 8, "legend.fontsize": 8,
    "axes.edgecolor": COLOR["grid"], "axes.labelcolor": COLOR["text"],
    "xtick.color": COLOR["text"], "ytick.color": COLOR["text"],
    "text.color": COLOR["text"], "pdf.fonttype": 42,
}
PREDICTION_DASH = (0, (1.5, 1.5))


def _one_place(value, _position):
    return f"{value:.1f}".replace(".", ",")


def _two_places(value, _position):
    return f"{value:.2f}".replace(".", ",").replace("-", "\u2212")


class StyledFigure(plt.Figure):
    """Figure that is saved with the style and the options it was drawn with (the loader calls savefig(path))."""

    style = None
    save_options = None

    def savefig(self, fname, **kwargs):
        with ExampleFigure.style_context(self.style or {}):
            return super().savefig(fname, **{**(self.save_options or {}), **kwargs})


class ExampleFigure(BaseTransformer):
    """Base of the two figures of the example: style context and axis preparation."""

    STYLE = EXAMPLE_STYLE
    SAVE_OPTIONS = dict(bbox_inches="tight")

    @staticmethod
    def style_context(parameters):
        """Style context that starts from the Matplotlib default and applies only the given parameters."""
        return plt.rc_context({**matplotlib.rcParamsDefault, **parameters, "backend": matplotlib.get_backend()})

    @staticmethod
    def prepare_axis(axis):
        """Light grid and no top and right spines."""
        axis.grid(True, color=COLOR["grid"], linewidth=0.7)
        axis.set_axisbelow(True)
        for side in ("top", "right"):
            axis.spines[side].set_visible(False)
        axis.tick_params(length=2.5, color=COLOR["grid"])

    def draw(self, *args, **kwargs):
        """Draw and return the figure; called inside the style context. Subclasses implement."""
        raise NotImplementedError

    def process_data(self, *args, **kwargs):
        with self.style_context(self.STYLE):
            figure = self.draw(*args, **kwargs)
        figure.style, figure.save_options = self.STYLE, self.SAVE_OPTIONS
        return figure

    def save(self, path, *args, **kwargs):
        """Draw the figure, save it as `path` and close it. Returns the path."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        figure = self.process_data(*args, **kwargs)
        figure.savefig(path)
        plt.close(figure)
        return path


class FilterExampleSeriesFigure(ExampleFigure):
    """Figure 2.2: observed means of each group (points) and filtered levels (lines)."""

    def draw(self, level, means, trajectory, true_effect):
        """level: level used to generate the data (dashed); trajectory: FilterTrajectory."""
        n_periods = len(level)
        periods = np.arange(1, n_periods + 1)
        filtered_level, filtered_effect = trajectory.filtered_state[:, 0], trajectory.filtered_state[:, 1]
        figure, axis = plt.subplots(figsize=(6.2, 3.0), FigureClass=StyledFigure)
        self.prepare_axis(axis)
        axis.plot(periods, level, ls="--", lw=1.1, color=COLOR["reference"], zorder=2,
                  label=r"Verdadeiro: $\mu_t$ e $\mu_t + \tau$")
        axis.plot(periods, level + true_effect, ls="--", lw=1.1, color=COLOR["reference"], zorder=2)
        axis.plot(periods, filtered_level, lw=2.0, color=COLOR["control"], zorder=3,
                  label=r"Filtrado, controle: $\hat{\mu}_{t|t}$")
        axis.plot(periods, filtered_level + filtered_effect, lw=2.0, color=COLOR["treated"], zorder=3,
                  label=r"Filtrado, tratamento: $\hat{\mu}_{t|t} + \hat{\tau}_{t|t}$")
        axis.scatter(periods, means[:, 0], s=34, color=COLOR["control_light"], edgecolor=COLOR["control"],
                     linewidth=1.3, zorder=4, label=r"Média observada, controle: $\bar{Y}_{0,t}$")
        axis.scatter(periods, means[:, 1], s=34, color=COLOR["treated"], edgecolor=COLOR["treated"],
                     linewidth=1.3, zorder=4, label=r"Média observada, tratamento: $\bar{Y}_{1,t}$")
        # bracket showing the filtered effect in the last period
        x = n_periods + 0.18
        y_control, y_treatment = filtered_level[-1], filtered_level[-1] + filtered_effect[-1]
        axis.annotate("", xy=(x, y_treatment), xytext=(x, y_control),
                      arrowprops=dict(arrowstyle="<->", color=COLOR["state_space"], lw=1.2, shrinkA=0, shrinkB=0))
        label = r"$\hat{\tau}_{%d|%d} = %s$" % (n_periods, n_periods,
                                                f"{filtered_effect[-1]:.3f}".replace(".", "{,}"))
        axis.text(x + 0.07, (y_control + y_treatment) / 2, label, va="center", ha="left",
                  color=COLOR["state_space"], fontsize=8.5)
        axis.set_xlim(0.7, n_periods + 1.05)
        axis.set_xticks(periods)
        axis.set_xlabel("Período $t$")
        axis.set_ylabel("Métrica")
        axis.yaxis.set_major_formatter(FuncFormatter(_one_place))
        figure.legend(*axis.get_legend_handles_labels(), loc="upper center", bbox_to_anchor=(0.5, 0.0), ncol=2,
                      frameon=False, columnspacing=1.6)
        figure.tight_layout()
        return figure


class FilterExampleEffectFigure(ExampleFigure):
    """Figure 2.3: (a) filtered effect with 95% band, contrasts and true effect; (b) variances.

    In panel (b), empty markers are the variances after the prediction (from period 2 on) and full markers,
    after the correction.
    """

    def draw(self, means, trajectory, true_effect, quantile):
        n_periods = len(means)
        periods = np.arange(1, n_periods + 1)
        filtered_effect = trajectory.filtered_state[:, 1]
        filtered_cov, predicted_cov = trajectory.filtered_cov, trajectory.predicted_cov
        contrasts = means[:, 1] - means[:, 0]
        band = quantile * np.sqrt(filtered_cov[:, 1, 1])
        quantile_label = f"{quantile:g}".replace(".", "{,}")
        effect_label = f"{true_effect:g}".replace(".", "{,}")
        figure, (axis_a, axis_b) = plt.subplots(1, 2, figsize=(6.4, 2.75), gridspec_kw={"wspace": 0.32},
                                                FigureClass=StyledFigure)
        for axis in (axis_a, axis_b):
            self.prepare_axis(axis)
            axis.set_xticks(periods)
            axis.set_xlabel("Período $t$")
            axis.set_xlim(0.6, n_periods + 0.4)

        # (a) estimate of the effect
        axis_a.fill_between(periods, filtered_effect - band, filtered_effect + band, color=COLOR["state_space"],
                            alpha=0.14, lw=0, label=r"Intervalo de 95%: $\hat{\tau}_{t|t} \pm " + quantile_label
                            + r"\sqrt{P_{\tau\tau,t|t}}$")
        axis_a.axhline(true_effect, ls="--", lw=1.1, color=COLOR["reference"],
                       label=r"Efeito verdadeiro, $\tau = " + effect_label + "$")
        axis_a.scatter(periods, contrasts, s=16, color=COLOR["per_period"], zorder=4,
                       label=r"Contraste do período, $D_t = \bar{Y}_{1,t} - \bar{Y}_{0,t}$")
        axis_a.plot(periods, filtered_effect, color=COLOR["state_space"], lw=2.2, marker="o", ms=4.5, zorder=5,
                    label=r"Estimativa filtrada, $\hat{\tau}_{t|t}$")
        axis_a.set_title("(a) Efeito do tratamento", loc="left", fontweight="bold")
        axis_a.set_ylabel(r"$\tau$")
        axis_a.yaxis.set_major_formatter(FuncFormatter(_two_places))

        # (b) variances: the prediction (dotted) goes up, the correction (solid) goes down
        for k, color in ((0, COLOR["control"]), (1, COLOR["state_space"])):
            for i in range(1, n_periods):
                axis_b.plot([i, i + 1], [filtered_cov[i - 1, k, k], predicted_cov[i, k, k]], color=color, lw=1.0,
                            ls=PREDICTION_DASH, zorder=2)
                axis_b.plot([i + 1, i + 1], [predicted_cov[i, k, k], filtered_cov[i, k, k]], color=color, lw=1.8,
                            zorder=3)
            axis_b.scatter(periods[1:], predicted_cov[1:, k, k], s=22, facecolor="white", edgecolor=color, lw=1.3,
                           zorder=4)
            axis_b.scatter(periods, filtered_cov[:, k, k], s=22, color=color, zorder=5)
        gray = COLOR["axis"]
        handles = [
            Line2D([], [], color=COLOR["control"], lw=1.8),
            Line2D([], [], color=COLOR["state_space"], lw=1.8),
            Line2D([], [], color=gray, lw=1.0, ls=PREDICTION_DASH, marker="o", ms=4.5, mfc="white", mec=gray,
                   mew=1.3),
            Line2D([], [], color=gray, lw=1.8, marker="o", ms=4.5),
        ]
        names = [r"Nível, $P_{\mu\mu}$", r"Efeito, $P_{\tau\tau}$", r"Predição: chega a $P_{t|t-1}$",
                 r"Correção: chega a $P_{t|t}$"]
        axis_b.set_title("(b) Variâncias de estimação", loc="left", fontweight="bold")
        axis_b.set_ylabel("Variância")
        axis_b.set_ylim(0, 0.165)
        axis_b.yaxis.set_major_formatter(FuncFormatter(_two_places))

        handles_a, labels_a = axis_a.get_legend_handles_labels()
        order = [3, 2, 0, 1]
        axis_a.legend([handles_a[i] for i in order], [labels_a[i] for i in order], loc="upper center",
                      bbox_to_anchor=(0.5, -0.24), frameon=False, ncol=1)
        axis_b.legend(handles, names, loc="upper center", bbox_to_anchor=(0.5, -0.24), frameon=False, ncol=1)
        return figure
