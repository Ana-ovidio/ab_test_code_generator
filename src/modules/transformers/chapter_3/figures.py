"""Figures 3.2, 3.3, 3.4, 3.6, 3.7, 3.8 and 3.9 of Chapter 3, one class per figure.

Each class receives results already computed and returns the Matplotlib figure; writing is the loader's job.
Labels are in Portuguese because they are printed in the dissertation.
"""
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import FixedLocator, NullLocator
from scipy.stats import norm

from src.modules.calculators.power import ZTest
from src.modules.calculators.sample_sizer import PlannedModel, SampleSizer
from src.modules.transformers.chapter_3.predicted_power import PredictedPowerTransformer
from src.modules.transformers.chapter_3.report_rows import FIGURE_ROWS, ConstraintRows, FrontierRows
from src.utils.base_transformer import BaseTransformer
from src.utils.plot_style import PlotStyle

PURPLE, ORANGE, GRAY, LIGHT_GRAY = PlotStyle.PURPLE, PlotStyle.ORANGE, PlotStyle.GRAY, PlotStyle.LIGHT_GRAY
MEDIUM_FONT, SMALL_FONT = PlotStyle.MEDIUM_FONT, PlotStyle.SMALL_FONT
COMMA_FORMAT, THOUSANDS_FORMAT = PlotStyle.COMMA_FORMAT, PlotStyle.THOUSANDS_FORMAT


class FigureTransformer(BaseTransformer):
    """Base of the figures: applies the style of the project before drawing."""

    def process_data(self, *args, **kwargs):
        PlotStyle.apply()
        return self.draw(*args, **kwargs)

    def draw(self, *args, **kwargs):
        raise NotImplementedError


class PowerMdeFigure(FigureTransformer):
    """Figure 3.2: distribution of the estimate, in standard errors, without effect and with effect equal to the MDE.

    Two normal densities shifted by q (equation (3.4)); areas alpha/2 in gray and beta in lilac.
    """

    def draw(self, parameters):
        test = parameters.test
        q, z = ZTest.quantile_sum(test.alpha, test.power), norm.ppf(1 - test.alpha / 2)
        x = np.linspace(-3.5, 6.3, 600)
        figure, axis = plt.subplots(figsize=(5.0, 2.7))
        axis.fill_between(x, norm.pdf(x), where=x >= z, color=GRAY, alpha=0.45, lw=0)
        axis.fill_between(x, norm.pdf(x), where=x <= -z, color=GRAY, alpha=0.45, lw=0)
        axis.fill_between(x, norm.pdf(x - q), where=x <= z, color=PURPLE, alpha=0.30, lw=0)
        axis.plot(x, norm.pdf(x), color=GRAY)
        axis.plot(x, norm.pdf(x - q), color=PURPLE)
        axis.axvline(z, ymax=0.90, color=GRAY, ls="--", lw=0.9)
        axis.text(z, 0.435, "valor crítico", ha="center", fontsize=MEDIUM_FONT, color=GRAY)
        axis.text(-1.25, 0.26, "sem efeito ($H_0$)", ha="right", fontsize=MEDIUM_FONT, color=GRAY)
        axis.text(q + 1.2, 0.26, "efeito igual ao MDE", ha="left", fontsize=MEDIUM_FONT, color=PURPLE)
        axis.text(1.42, 0.022, r"$\beta$", ha="center", fontsize=MEDIUM_FONT, color=PURPLE)
        axis.annotate(r"$\alpha/2$", xy=(2.25, 0.012), xytext=(3.0, 0.075), fontsize=MEDIUM_FONT, color=GRAY,
                      arrowprops=dict(arrowstyle="-", color=GRAY, lw=0.6))
        axis.annotate(r"$\alpha/2$", xy=(-2.25, 0.012), xytext=(-3.3, 0.075), fontsize=MEDIUM_FONT, color=GRAY,
                      arrowprops=dict(arrowstyle="-", color=GRAY, lw=0.6))
        axis.set_xticks([0, z, q])
        axis.set_xticklabels(["0", r"$z_{1-\alpha/2}$", r"$q_{\alpha\beta}$"])
        axis.set_xlabel("Estimativa do efeito, em erros-padrão")
        axis.set_yticks([])
        axis.spines["left"].set_visible(False)
        axis.set_ylim(0, 0.47)
        axis.set_xlim(-3.5, 6.3)
        return figure


class MdeBySampleFigure(FigureTransformer):
    """Figure 3.3: MDE as a function of the sample.

    (a) Constant effect: q sqrt(sigma^2/[pi (1-pi) N]) with the total variance (difference in means, equation
    (3.5)) and with sigma_eps^2 (state space, equation (3.8)); the dots mark N of equations (3.5) and (3.9).
    (b) Varying effect: MDE of the long-run effect by recursion (3.7) and floors of equation (3.11).
    """

    def draw(self, planning, parameters):
        par = planning["parameters"]
        fraction = parameters.model.treated_fraction
        q, error_sd, delta = ZTest.quantile_sum(par["alpha"], par["power"]), par["error_sd"], par["delta"]
        total_variance = error_sd ** 2 + par["baseline_dispersion"]
        phi, shock_sd = par["phi"], par["shock_sd"]
        varying_sizer = SampleSizer(PlannedModel.from_parameters(parameters, "varying").with_changes(
            error_sd=error_sd, baseline_sds=tuple(par["baseline_sds"]), phi=phi, effect_shock_sd=shock_sd))
        constant_variance = SampleSizer.constant_effect_variance
        figure, (a, b) = plt.subplots(1, 2, figsize=(6.5, 2.9), gridspec_kw=dict(wspace=0.42))
        config = parameters.figures
        totals = np.logspace(*config.panel_a_total_exponents, config.panel_a_total_points)
        a.plot(totals, q * np.sqrt(constant_variance(total_variance, fraction, totals)), color=ORANGE,
               label="diferença de médias")
        a.plot(totals, q * np.sqrt(constant_variance(error_sd ** 2, fraction, totals)), color=PURPLE,
               label="espaço de estados")
        a.axhline(delta, color=LIGHT_GRAY, ls="--", lw=0.9)
        for variance, color in ((total_variance, ORANGE), (error_sd ** 2, PURPLE)):
            a.plot(q * q * variance / (fraction * (1 - fraction) * delta ** 2), delta, "o", color=color, ms=4)
        a.legend(loc="upper right", handlelength=1.4, borderaxespad=0.1)
        a.text(9e4, delta + 0.008, "MDE-alvo", color=GRAY, fontsize=SMALL_FONT, ha="right")
        a.set_xscale("log")
        a.set_xlabel("Total de unidades, $nT$")
        a.set_ylabel("MDE")
        a.xaxis.set_major_locator(FixedLocator([1e3, 1e4, 1e5]))
        a.xaxis.set_major_formatter(THOUSANDS_FORMAT)
        a.xaxis.set_minor_locator(NullLocator())
        a.yaxis.set_major_formatter(COMMA_FORMAT)
        a.set_title("Efeito constante")
        a.set_ylim(0, 0.36)
        PlotStyle.panel_letter(a, "a")
        ns = np.unique(np.round(np.logspace(*config.panel_b_n_exponents,
                                            config.panel_b_n_points)).astype(int) // 2 * 2)      # even integers
        for n_periods, line_style in zip(config.panel_b_durations, PlotStyle.LINE_STYLES):
            mde = [q * np.sqrt(varying_sizer.planned_variance(int(n), n_periods)) for n in ns]
            b.plot(ns, mde, color=PURPLE, ls=line_style)
            floor = q * shock_sd / ((1 - phi) * np.sqrt(n_periods - 1))
            b.plot([ns[0], ns[-1]], [floor, floor], color=LIGHT_GRAY, lw=0.7, ls=line_style)
            b.text(ns[-1] * 1.12, mde[-1], f"$T={n_periods}$", color=PURPLE, fontsize=MEDIUM_FONT, va="center")
        b.axhline(delta, color=LIGHT_GRAY, ls="--", lw=0.9)
        b.text(110, 0.03, "linhas cinza: piso de cada duração", color=GRAY, fontsize=SMALL_FONT)
        b.set_xscale("log")
        b.set_xlabel("Unidades por período, $n$")
        b.set_ylabel("MDE do efeito de longo prazo")
        b.xaxis.set_major_locator(FixedLocator([100, 1000, 10000]))
        b.xaxis.set_major_formatter(THOUSANDS_FORMAT)
        b.xaxis.set_minor_locator(NullLocator())
        b.yaxis.set_major_formatter(COMMA_FORMAT)
        b.set_title("Efeito variável")
        b.set_ylim(0, 0.36)
        b.set_xlim(90, 60000)
        PlotStyle.panel_letter(b, "b")
        return figure


class FrontierFigure(FigureTransformer):
    """Figure 3.4: frontier n*(T) of the formulas and cost J = n T + c_d T, for constant and varying effect.

    Solution of problem (3.15) per duration; the hollow marker shows the minimum of each case.
    frontier_appearance "standard": same look as the other figures (open axes, labels next to the curves).
    frontier_appearance "computational": full frame, grid and boxed legend.
    """

    COMPUTATIONAL_RC = {
        "axes.spines.top": True, "axes.spines.right": True, "axes.grid": True, "axes.axisbelow": True,
        "grid.linestyle": ":", "grid.linewidth": 0.6, "grid.color": "#B0B0B0",
        "legend.frameon": True, "legend.framealpha": 1.0, "legend.edgecolor": "#808080", "legend.fancybox": False,
        "xtick.direction": "in", "ytick.direction": "in", "xtick.top": True, "ytick.right": True,
        "axes.titlelocation": "center", "font.size": 10, "axes.labelsize": 10, "axes.titlesize": 10,
        "xtick.labelsize": 9, "ytick.labelsize": 9, "legend.fontsize": 9, "legend.title_fontsize": 9,
        "lines.linewidth": 1.3}

    def draw(self, planning, parameters):
        period_cost = parameters.optimization.period_cost
        constant, varying = FrontierRows.with_cost(planning, period_cost)
        durations = list(parameters.optimization.durations)
        if parameters.figures.frontier_appearance == "standard":
            return self._standard(constant, varying, durations, period_cost)
        with plt.rc_context(self.COMPUTATIONAL_RC):
            return self._computational(constant, varying, durations)

    @staticmethod
    def _standard(constant, varying, durations, period_cost):
        figure, (a, b) = plt.subplots(1, 2, figsize=(6.5, 2.9), gridspec_kw=dict(wspace=0.42))
        for frontier, color, marker in ((constant, PURPLE, "o"), (varying, ORANGE, "s")):
            feasible = [row for row in frontier if row["feasible"]]
            a.plot([row["T"] for row in feasible], [row["n"] for row in feasible], color=color, marker=marker, ms=4)
            b.plot([row["T"] for row in feasible], [row["cost_per_day"] for row in feasible], color=color,
                   marker=marker, ms=4)
            best = min(feasible, key=FrontierRows.cost_and_duration)
            b.plot(best["T"], best["cost_per_day"], marker=marker, ms=9, mfc="none", mec=color, mew=1.2)
        for row in varying:
            if not row["feasible"]:
                a.text(row["T"], 2600, "inviável", color=ORANGE, fontsize=SMALL_FONT, rotation=90, ha="center",
                       va="bottom")
        a.text(30, 1500, "efeito variável", color=ORANGE, fontsize=MEDIUM_FONT)
        a.text(9, 150, "efeito constante", color=PURPLE, fontsize=MEDIUM_FONT)
        a.set_yscale("log")
        a.set_xlabel("Duração $T$ (períodos)")
        a.set_ylabel("Menor $n$ que atinge o poder")
        a.yaxis.set_major_locator(FixedLocator([100, 300, 1000, 3000]))
        a.yaxis.set_major_formatter(THOUSANDS_FORMAT)
        a.yaxis.set_minor_locator(NullLocator())
        a.set_xticks(durations)
        a.set_ylim(90, 6000)
        a.set_title("Fronteira entre duração e tráfego")
        PlotStyle.panel_letter(a, "a")
        b.set_xlabel("Duração $T$ (períodos)")
        b.set_ylabel("Custo $J(n,T)$, em unidades")
        b.yaxis.set_major_formatter(THOUSANDS_FORMAT)
        b.set_xticks(durations)
        b.set_ylim(5000, 42000)
        b.set_title(f"Custo com um dia valendo {period_cost:g} unidades")
        PlotStyle.panel_letter(b, "b")
        return figure

    @staticmethod
    def _computational(constant, varying, durations):
        figure, (a, b) = plt.subplots(1, 2, figsize=(6.5, 3.0), gridspec_kw=dict(wspace=0.40))
        for frontier, color, marker, name in ((constant, PURPLE, "o", "constante"), (varying, ORANGE, "s", "variável")):
            feasible = [row for row in frontier if row["feasible"]]
            a.plot([row["T"] for row in feasible], [row["n"] for row in feasible], color=color, marker=marker,
                   ms=4.5)
            b.plot([row["T"] for row in feasible], [row["cost_per_day"] for row in feasible], color=color,
                   marker=marker, ms=4.5, label="efeito " + name)
            best = min(feasible, key=FrontierRows.cost_and_duration)
            b.plot(best["T"], best["cost_per_day"], marker="o", ms=11, mfc="none", mec="black", mew=1.1, ls="none")
        infeasible = [row["T"] for row in varying if not row["feasible"]]
        a.plot(infeasible, [3500] * len(infeasible), marker="x", ms=6, mew=1.4, color=ORANGE, ls="none")
        b.plot([], [], marker="x", ms=6, mew=1.4, color=ORANGE, ls="none", label="efeito variável: inviável")
        a.set_yscale("log")
        a.set_xlabel("Duração $T$ (períodos)")
        a.set_ylabel("Menor $n$ que atinge o poder")
        a.yaxis.set_major_locator(FixedLocator([100, 300, 1000, 3000]))
        a.yaxis.set_major_formatter(THOUSANDS_FORMAT)
        a.yaxis.set_minor_locator(NullLocator())
        a.set_xticks(durations)
        a.set_xlim(3.5, 59.5)
        a.set_ylim(90, 6500)
        a.set_title("Unidades por período")
        PlotStyle.panel_letter(a, "a")
        b.plot([], [], marker="o", ms=9, mfc="none", mec="black", mew=1.1, ls="none", label="menor custo")
        b.set_xlabel("Duração $T$ (períodos)")
        b.set_ylabel("Custo $J(n,T)$, em unidades")
        b.yaxis.set_major_formatter(THOUSANDS_FORMAT)
        b.set_xticks(durations)
        b.set_xlim(3.5, 59.5)
        b.set_ylim(4000, 43000)
        figure.legend(*b.get_legend_handles_labels(), loc="upper center", bbox_to_anchor=(0.5, -0.04), ncol=4,
                      handlelength=1.8, columnspacing=1.2, handletextpad=0.5)   # single legend, below the panels
        b.set_title("Custo do desenho")
        PlotStyle.panel_letter(b, "b")
        return figure


class KnownGraphFigure(FigureTransformer):
    """Figure 3.6: planned power for the global effect with the known graph, by duration and number of regions.

    Power of equation (3.3) with the variance sigma^2/[pi (1-pi) r T] (Section 3.4).
    """

    def draw(self, planning, parameters):
        par = planning["parameters"]
        error_sd, global_effect = par["error_sd"], par["direct_effect"] + par["spillover_effect"]
        fraction = parameters.model.treated_fraction
        figure, axis = plt.subplots(figsize=(4.2, 2.9))
        durations = np.array(parameters.optimization.durations)
        for regions, line_style in zip(parameters.graph.curve_regions, PlotStyle.LINE_STYLES):
            powers = [ZTest.power(global_effect / np.sqrt(SampleSizer.global_variance_with_regions(
                error_sd, fraction, regions, n_periods)), par["alpha"]) for n_periods in durations]
            axis.plot(durations, powers, color=PURPLE, ls=line_style, marker="o", ms=3, label=f"$r={regions}$")
        axis.axhline(par["power"], color=LIGHT_GRAY, ls="--", lw=0.9)
        axis.set_xlabel("Duração $T$ (períodos)")
        axis.set_ylabel("Poder para o efeito global")
        axis.set_xticks(durations)
        axis.set_ylim(0, 1.05)
        axis.set_xlim(5, 58)
        axis.legend(loc="lower right", handlelength=2.2, title="regiões por período", title_fontsize=MEDIUM_FONT)
        axis.yaxis.set_major_formatter(COMMA_FORMAT)
        axis.set_title("Poder com o grafo conhecido")
        return figure


class CandidateGraphFigure(FigureTransformer):
    """Figure 3.7: factor 1/f_min^2 that multiplies the sample when the analysis uses a candidate graph.

    f_min = 1 - rho_max (1 - kappa_min) (Proposition 3.5.1).
    """

    def draw(self, parameters):
        figure, axis = plt.subplots(figsize=(4.2, 2.9))
        config = parameters.figures
        kappa = np.linspace(*config.kappa_min_range, config.kappa_min_points)
        for rho_max, line_style in zip(config.rho_max_curves, ("-", "--")):
            factor = 1 / SampleSizer.worst_case_factor(rho_max, kappa) ** 2
            axis.plot(kappa, factor, color=ORANGE, ls=line_style,
                      label=rf"$\rho_{{\max}}={rho_max:g}$".replace(".", "{,}"))
        axis.set_yscale("log")
        axis.set_xlabel(r"Menor fator de atenuação admitido, $\kappa_{\min}$")
        axis.set_ylabel(r"Fator que multiplica a amostra, $1/f_{\min}^{2}$")
        axis.yaxis.set_major_locator(FixedLocator([1, 2, 5, 10]))
        axis.yaxis.set_major_formatter(COMMA_FORMAT)
        axis.yaxis.set_minor_locator(NullLocator())
        axis.xaxis.set_major_formatter(COMMA_FORMAT)
        axis.set_ylim(0.9, 16)
        axis.legend(loc="upper right", handlelength=2.2)
        axis.set_title("Amostra exigida com grafo candidato")
        return figure


class SimulationFigure(FigureTransformer):
    """Figure 3.9: rejection rates simulated with 1.96, with 95% interval, and planned power (diamonds)."""

    def draw(self, simulation, parameters):
        scenarios = simulation["scenarios"]
        predicted = PredictedPowerTransformer().process_data(simulation, parameters)
        quantile = parameters.test.limits_quantile
        figure, (a, b) = plt.subplots(1, 2, figsize=(5.2, 3.6), sharey=True, gridspec_kw=dict(wspace=0.08))
        positions = np.arange(len(FIGURE_ROWS))[::-1]
        for y, (_label, without_effect, with_effect, prediction_key) in zip(positions, FIGURE_ROWS):
            for axis, (scenario, key) in ((a, without_effect), (b, with_effect)):
                rate = scenarios[scenario][key]
                axis.errorbar(rate["rate"], y, xerr=quantile * rate["se"], fmt="o", color=PURPLE, ms=3.5, lw=1,
                              capsize=0)
            if prediction_key:
                b.plot(predicted[prediction_key], y, marker="D", ms=5, mfc="none", mec=ORANGE, mew=1.0, ls="none")
        a.axvline(parameters.test.alpha, color=LIGHT_GRAY, ls="--", lw=0.9)
        b.axvline(parameters.test.power, color=LIGHT_GRAY, ls="--", lw=0.9)
        a.set_yticks(positions)
        a.set_yticklabels([row[0] for row in FIGURE_ROWS])
        a.tick_params(axis="y", length=0)
        b.tick_params(axis="y", length=0)
        a.set_xlim(0, 0.47)
        b.set_xlim(0.3, 1.02)
        a.xaxis.set_major_formatter(COMMA_FORMAT)
        b.xaxis.set_major_formatter(COMMA_FORMAT)
        a.set_xlabel("Taxa de rejeição\nsem efeito")
        b.set_xlabel("Taxa de rejeição\ncom efeito igual ao MDE")
        a.set_title("Erro tipo I")
        b.set_title("Poder")
        a.plot([], [], "o", color=PURPLE, ms=3.5, label="simulado")
        a.plot([], [], marker="D", ms=5, mfc="none", mec=ORANGE, ls="none", label="planejado")
        a.legend(loc="lower right", handletextpad=0.2, borderaxespad=0.2)
        return figure


class ConstraintsFigure(FigureTransformer):
    """Figure 3.8: type I error and power before (formulas, 1.96) and after (calibrated c) the simulated constraints.

    The bars are the 95% Monte Carlo interval; the gray bands mark the regions that satisfy the constraints of
    problem (3.18). A scenario without a starting point has nothing to draw.
    """

    def draw(self, constraints, parameters):
        quantile, test = parameters.test.limits_quantile, parameters.test
        rows = [(label, data) for label, data in ConstraintRows(parameters).present(constraints)
                if "initial_error" in data]
        figure, (a, b) = plt.subplots(1, 2, figsize=(5.2, 3.3), sharey=True, gridspec_kw=dict(wspace=0.08))
        positions = np.arange(len(rows))[::-1]
        a.axvspan(0, test.alpha, color=LIGHT_GRAY, alpha=0.25, lw=0)
        b.axvspan(test.power, 0.90, color=LIGHT_GRAY, alpha=0.25, lw=0)
        for y, (_label, data) in zip(positions, rows):
            initial_error, initial_error_se = data["initial_error"]
            a.errorbar(initial_error, y + 0.16, xerr=quantile * initial_error_se, fmt="o", ms=4, mfc="white",
                       mec=ORANGE, ecolor=ORANGE, lw=1)
            if data.get("initial_power"):
                initial_power, initial_power_se = data["initial_power"]
                b.errorbar(initial_power, y + 0.16, xerr=quantile * initial_power_se, fmt="o", ms=4, mfc="white",
                           mec=ORANGE, ecolor=ORANGE, lw=1)
            if data.get("accepted"):
                a.errorbar(data["error"], y - 0.16, xerr=quantile * data["error_se"], fmt="o", ms=3.5, color=PURPLE,
                           lw=1)
                b.errorbar(data["power"], y - 0.16, xerr=quantile * data["power_se"], fmt="o", ms=3.5, color=PURPLE,
                           lw=1)
        a.set_yticks(positions)
        a.set_yticklabels([row[0] for row in rows])
        a.tick_params(axis="y", length=0)
        b.tick_params(axis="y", length=0)
        largest_error = max((data["initial_error"][0] for _, data in rows), default=0.0)
        a.set_xlim(0, max(0.11, largest_error + 0.05))
        b.set_xlim(0.74, 0.90)
        a.xaxis.set_major_formatter(COMMA_FORMAT)
        b.xaxis.set_major_formatter(COMMA_FORMAT)
        a.set_xlabel("Taxa de rejeição\nsem efeito")
        b.set_xlabel("Taxa de rejeição\ncom efeito igual ao MDE")
        a.set_title("Erro tipo I")
        b.set_title("Poder")
        a.plot([], [], "o", ms=4, mfc="white", mec=ORANGE, label="fórmulas, 1,96")
        a.plot([], [], "o", ms=3.5, color=PURPLE, label="desenho aceito")
        a.legend(loc="lower right", handletextpad=0.2, borderaxespad=0.2)
        return figure
