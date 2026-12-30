"""Figures 2.4 to 2.9: estimates and estimated variances by day in the simulation study of Section 2.5.

The colours, sizes and texts are those of the original program, which drew the figures that are in the text
(texts in Portuguese). Each figure is drawn inside its own style context and remembers it, so that saving it
later (in the load step) uses the same style whatever the global Matplotlib style is.
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402  (the backend is chosen before importing pyplot)
import numpy as np  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.ticker import FuncFormatter, NullFormatter  # noqa: E402

from src.hooks.csv_hook import CsvHook  # noqa: E402
from src.modules.extractors.chapter_2.study_parameters import (CONSTANT_EFFECT_SCENARIOS,  # noqa: E402
                                                               CONSTANT_MODEL_NAMES,
                                                               DETERMINISTIC_BASELINE_SCENARIOS, DYNAMIC_MODELS,
                                                               STOCHASTIC_BASELINE_SCENARIOS)
from src.utils.base_transformer import BaseTransformer  # noqa: E402

SIMULATION_STYLE = {
    "font.size": 9, "axes.titlesize": 9, "axes.labelsize": 9, "legend.fontsize": 8, "xtick.labelsize": 7,
    "ytick.labelsize": 7, "axes.spines.top": False, "axes.spines.right": False, "axes.titlelocation": "left",
    "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6, "legend.frameon": False,
    "pdf.fonttype": 42}
GRAY = "#6B6B6B"
DAILY_EFFECT_DASH, LONG_RUN_DASH, SHORT_DASH = (0, (4, 2)), (0, (1, 1.8)), (0, (3, 1.3))
# Style of each dynamic version and of each model with constant tau.
DYNAMIC_STYLES = {
    "M1": dict(color="#B5832A", marker="o", lw=0.6, ms=2.2, mfc="white", mew=0.55, zorder=2),
    "M2": dict(color="#D9785A", marker="s", lw=0.7, ms=1.9, mew=0, ls=SHORT_DASH, zorder=3),
    "M2c": dict(color="#A8452D", marker="^", lw=0.7, ms=2.3, mew=0, zorder=4),
    "M3": dict(color="#2F7F73", lw=1.1, zorder=5)}
DYNAMIC_NAMES = {"M1": "M1: efeito por período", "M2": "M2: decaimento exponencial",
                 "M2c": "M2c: decaimento, $W$ centrado", "M3": "M3: espaço de estados"}
CONSTANT_STYLES = {"simples": DYNAMIC_STYLES["M1"], "det": dict(DYNAMIC_STYLES["M2c"], ls=SHORT_DASH),
                   "ee": DYNAMIC_STYLES["M3"]}
MARGINS = dict(left=0.09, right=0.985, top=0.905, bottom=0.315, wspace=0.07)
LEGEND = dict(loc="lower center", ncol=3, bbox_to_anchor=(0.5, 0.0), columnspacing=1.2, handlelength=2.4)
WEEKEND_BAND_COLOR = "#EBEBEB"
DAY_AXIS_TICKS = [1, 8, 15, 22, 29]
VARIANCE_LIMITS, VARIANCE_TICKS = (5e-4, 4.5e-2), [1e-3, 3e-3, 1e-2, 3e-2]
BASELINE_TITLES = ["DC: base determinística", "EC: base estocástica"]
DYNAMIC_LIMITS, CONSTANT_LIMITS = (-0.15, 0.92), (0.0, 0.62)


def _one_place_with_minus(value, _position):
    return f"{value:.1f}".replace(".", ",").replace("-", "\u2212")


def _general_with_comma(value, _position):
    return f"{value:g}".replace(".", ",")


def _effect_titles(baseline):
    return [f"{baseline}C: efeito constante", f"{baseline}N: novidade", f"{baseline}Q: queda linear"]


class SimulationFigureStyle:
    """Style context of Figures 2.4 to 2.9: Matplotlib defaults plus the parameters of the original program."""

    @staticmethod
    def context():
        return plt.rc_context({**matplotlib.rcParamsDefault, **SIMULATION_STYLE,
                               "backend": matplotlib.get_backend()})

    @classmethod
    def keep_on_save(cls, figure):
        """Make figure.savefig run inside the style context, wherever it is called from."""
        def savefig(*args, **kwargs):
            with cls.context():
                return Figure.savefig(figure, *args, **kwargs)
        figure.savefig = savefig
        return figure


class DailyFigure(BaseTransformer):
    """Common parts of the figures by day: one panel per scenario and the series of one scenario."""

    @staticmethod
    def weekday_bands(n_days, weekdays_with_factor, seasonal_period):
        """Bands [first day - 0.5; last day + 0.5] of each run of days with more units.

        Day t of the study falls on weekday (t - 1) mod seasonal_period + 1, with 1 = Monday. With 30 days and
        the weekdays 5, 6 and 7 (Friday to Sunday) it gives [k - 0.5; k + 2.5] for k = 5, 12, 19 and 26.
        """
        with_factor = [day for day in range(1, n_days + 1) if (day - 1) % seasonal_period + 1 in weekdays_with_factor]
        bands = []
        for day in with_factor:
            if bands and day == bands[-1][1] + 1:
                bands[-1][1] = day
            else:
                bands.append([day, day])
        return [(first - 0.5, last + 0.5) for first, last in bands]

    @staticmethod
    def _panels(scenarios, titles, n_days):
        figure, axes = plt.subplots(1, len(scenarios), figsize=(6.3, 2.7), sharex=True, sharey=True)
        for axis, title in zip(axes, titles):
            axis.set_title(title, loc="left")
            axis.set_xlim(0, n_days + 1)
            axis.set_xticks(DAY_AXIS_TICKS)
            axis.set_xlabel("Dia $t$")
            axis.grid(True, color="#E6E6E6", lw=.4)
            axis.set_axisbelow(True)
        figure.subplots_adjust(**MARGINS)
        return figure, axes

    @staticmethod
    def _of_scenario(daily, scenario):
        """Rows of the scenario, in day order."""
        group = CsvHook.select(daily, daily["cenario"] == scenario)
        order = np.argsort(group["dia"], kind="stable")
        return {name: values[order] for name, values in group.items()}


class EffectByDayFigure(DailyFigure):
    """Effect estimated on day t by model, with the data accumulated up to day t (Figures 2.4, 2.6 and 2.7).

    Dotted line at the long-run effect; with with_daily_effect=True, dashed line with the true effect of each day.
    """

    def process_data(self, daily, scenarios, titles, models, styles, names, limits, long_run_effect,
                     with_daily_effect=True):
        with SimulationFigureStyle.context():
            n_days = int(daily["dia"].max())
            figure, axes = self._panels(scenarios, titles, n_days)
            for axis, scenario in zip(axes, scenarios):
                series = self._of_scenario(daily, scenario)
                axis.axhline(long_run_effect, color=GRAY, lw=.7, ls=LONG_RUN_DASH)
                if with_daily_effect:
                    axis.plot(series["dia"], series["tau_t"], color=GRAY, lw=.9, ls=DAILY_EFFECT_DASH, zorder=1)
                for model in models:
                    axis.plot(series["dia"], series["tau_" + model], **styles[model])
                axis.set_ylim(*limits)
                axis.yaxis.set_major_formatter(FuncFormatter(_one_place_with_minus))
            axes[0].set_ylabel(r"Efeito estimado no dia $t$")
            handles = [Line2D([], [], **styles[model]) for model in models]
            labels = [names[model] for model in models]
            if with_daily_effect:
                handles += [Line2D([], [], color=GRAY, lw=.9, ls=DAILY_EFFECT_DASH),
                            Line2D([], [], color=GRAY, lw=.7, ls=LONG_RUN_DASH)]
                labels += [r"Efeito verdadeiro do dia, $\tau_t$", r"Efeito de longo prazo, $\bar{\tau}$"]
            else:
                handles += [Line2D([], [], color=GRAY, lw=.7, ls=LONG_RUN_DASH)]
                labels += [r"Efeito verdadeiro, $\tau$"]
            figure.legend(handles, labels, **LEGEND)
        return SimulationFigureStyle.keep_on_save(figure)


class VarianceByDayFigure(DailyFigure):
    """Variance estimated on day t by model, on a logarithmic scale (Figures 2.5, 2.8 and 2.9).

    bands: list of (start, end) of the gray bands that mark Friday to Sunday.
    """

    def process_data(self, daily, scenarios, titles, models, styles, names, bands):
        with SimulationFigureStyle.context():
            n_days = int(daily["dia"].max())
            figure, axes = self._panels(scenarios, titles, n_days)
            for axis, scenario in zip(axes, scenarios):
                series = self._of_scenario(daily, scenario)
                for start, end in bands:
                    axis.axvspan(start, end, color=WEEKEND_BAND_COLOR, lw=0, zorder=0)
                for model in models:
                    axis.plot(series["dia"], series["var_" + model], **styles[model])
                axis.set_yscale("log")
                axis.set_ylim(*VARIANCE_LIMITS)
                axis.set_yticks(VARIANCE_TICKS)
                axis.yaxis.set_major_formatter(FuncFormatter(_general_with_comma))
                axis.yaxis.set_minor_formatter(NullFormatter())
            axes[0].set_ylabel(r"Variância estimada no dia $t$")
            handles = ([Line2D([], [], **styles[model]) for model in models]
                       + [plt.Rectangle((0, 0), 1, 1, color=WEEKEND_BAND_COLOR)])
            figure.legend(handles, [names[model] for model in models] + ["Sexta-feira a domingo"], **LEGEND)
        return SimulationFigureStyle.keep_on_save(figure)


class SimulationFigures(BaseTransformer):
    """The six figures of the study, in the order of the text: {output name: figure}."""

    NAMES = ("fig_2_4_constant_effect_estimates", "fig_2_5_constant_effect_variance",
             "fig_2_6_deterministic_baseline_effect", "fig_2_7_stochastic_baseline_effect",
             "fig_2_8_deterministic_baseline_variance", "fig_2_9_stochastic_baseline_variance")

    def process_data(self, daily, parameters):
        """daily: table of the daily tracking; parameters: StudyParameters (long-run effect, weekdays with more
        units and seasonal period)."""
        generator = parameters.generator
        long_run_effect = generator.long_run_effect
        dynamic = (DYNAMIC_MODELS, DYNAMIC_STYLES, DYNAMIC_NAMES)
        constant = (tuple(CONSTANT_MODEL_NAMES), CONSTANT_STYLES, CONSTANT_MODEL_NAMES)
        deterministic, stochastic = list(DETERMINISTIC_BASELINE_SCENARIOS), list(STOCHASTIC_BASELINE_SCENARIOS)
        constant_effect = list(CONSTANT_EFFECT_SCENARIOS)
        bands = DailyFigure.weekday_bands(int(daily["dia"].max()), generator.weekdays_with_factor,
                                          parameters.estimation.seasonal_period)
        effect, variance = EffectByDayFigure(), VarianceByDayFigure()
        figures = (
            effect.process_data(daily, constant_effect, BASELINE_TITLES, *constant, CONSTANT_LIMITS, long_run_effect,
                                with_daily_effect=False),
            variance.process_data(daily, constant_effect, BASELINE_TITLES, *constant, bands),
            effect.process_data(daily, deterministic, _effect_titles("D"), *dynamic, DYNAMIC_LIMITS, long_run_effect),
            effect.process_data(daily, stochastic, _effect_titles("E"), *dynamic, DYNAMIC_LIMITS, long_run_effect),
            variance.process_data(daily, deterministic, _effect_titles("D"), *dynamic, bands),
            variance.process_data(daily, stochastic, _effect_titles("E"), *dynamic, bands))
        return dict(zip(self.NAMES, figures))
