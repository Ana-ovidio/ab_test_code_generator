"""Performance measures and LaTeX body of Tables 2.6, 2.7 and 2.8; summary printed after the simulation.

The original program used pandas; here the same computations are made with NumPy on columns read by CsvHook:
mean, variance (denominator R - 1) and median ignore empty cells, as in pandas, and a comparison with an empty
cell counts as false. The text inside the tables is that of the dissertation (Portuguese).
"""
import math
from dataclasses import dataclass

import numpy as np

from src.hooks.csv_hook import CsvHook
from src.modules.extractors.chapter_2.study_parameters import (CONSTANT_EFFECT_SCENARIOS, CONSTANT_MODEL_NAMES,
                                                               DYNAMIC_MODELS, MODELS_WITH_LONG_RUN,
                                                               SCENARIO_NAMES)
from src.utils.base_transformer import BaseTransformer

# Variant of M3 saved in the CSV files and quoted only in the printed summary.
SUMMARY_MODELS = DYNAMIC_MODELS + ("M3f",)
# Slack added before truncating in the half-up rounding, a constant of the original program: it keeps a value
# such as 0.0335, represented in floating point just below the half, from being rounded down.
ROUNDING_SLACK = 1e-9


@dataclass(frozen=True)
class ConstantEffectMeasures:
    """Measures of Table 2.6 of one model with constant tau in one scenario (ctx:2395-2400)."""

    mean: float
    rmse: float
    variance_ratio: float
    coverage: float


@dataclass(frozen=True)
class LastDayMeasures:
    """Measures of tau_30 of one model in one scenario (Table 2.7; ctx:2396-2398)."""

    bias: float
    rmse: float
    coverage: float


@dataclass(frozen=True)
class LongRunMeasures:
    """Measures of tau_bar of one model in one scenario (Table 2.8; ctx:2400-2401)."""

    median_absolute_error: float
    share_above_threshold: float
    coverage: float


@dataclass(frozen=True)
class StateSpaceUnderNovelty:
    """State space model with constant tau when the effect varies (ctx:2633-2636)."""

    mean_estimate: float
    mean_accumulated_effect: float
    long_run_coverage: float


class PerformanceMeasures:
    """Measures of Section 2.5.5 computed from the table of replicas."""

    @staticmethod
    def round_half_up(value, places):
        """Round half up, with the slack of the original program."""
        return math.floor(value * 10 ** places + 0.5 + ROUNDING_SLACK) / 10 ** places

    @classmethod
    def with_comma(cls, value, places):
        """Number rounded half up, with a decimal comma; an undefined measure (NaN) is written as "n/d"."""
        if math.isnan(value):
            return "n/d"
        return f"{cls.round_half_up(value, places):.{places}f}".replace(".", ",")

    @staticmethod
    def mean(values):
        """Mean that ignores empty cells; NaN if there are no values."""
        valid = values[~np.isnan(values)]
        return float(valid.mean()) if len(valid) else math.nan

    @classmethod
    def rmse(cls, error):
        """Root mean squared error (ctx:2397)."""
        return math.sqrt(cls.mean(error ** 2))

    @staticmethod
    def coverage(error, variance, quantile):
        """Coverage, in percentage points, of estimate +- quantile * sqrt(variance) (ctx:2397).

        A replica without an estimate counts as not covered, as in pandas.
        """
        if len(error) == 0:
            return math.nan
        with np.errstate(invalid="ignore"):
            return 100 * float((np.abs(error) <= quantile * np.sqrt(variance)).mean())

    @staticmethod
    def empirical_variance(values):
        """Sample variance (denominator R - 1) of the estimates, ignoring empty cells."""
        valid = values[~np.isnan(values)]
        return float(valid.var(ddof=1)) if len(valid) > 1 else math.nan

    @staticmethod
    def median(values):
        """Median that ignores empty cells; NaN if there are no values."""
        valid = values[~np.isnan(values)]
        return float(np.median(valid)) if len(valid) else math.nan

    @staticmethod
    def share_above(values, threshold):
        """Share, in percentage points, of values above the threshold (an empty cell counts as not above)."""
        if len(values) == 0:
            return math.nan
        with np.errstate(invalid="ignore"):
            return 100 * float((values > threshold).mean())

    @staticmethod
    def of_scenario(table, scenario, replicas=None):
        """Rows of the scenario; with `replicas`, only those with rep < replicas (the dynamic versions)."""
        mask = table["cenario"] == scenario
        if replicas is not None:
            mask &= table["rep"] < replicas
        return CsvHook.select(table, mask)

    @classmethod
    def constant_effect(cls, table, scenario, model, quantile):
        """Mean, RMSE, ratio of the mean estimated variance to the empirical variance, and coverage (Table 2.6),
        with every replica of the scenario."""
        group = cls.of_scenario(table, scenario)
        estimate, variance = group[f"tau_{model}"], group[f"var_{model}"]
        error = estimate - group["tau30"]
        return ConstantEffectMeasures(mean=cls.mean(estimate), rmse=cls.rmse(error),
                                      variance_ratio=cls.mean(variance) / cls.empirical_variance(estimate),
                                      coverage=cls.coverage(error, variance, quantile))

    @classmethod
    def last_day(cls, table, scenario, model, quantile, replicas):
        """Bias, RMSE and coverage of tau_30 in the first `replicas` replicas (Table 2.7)."""
        group = cls.of_scenario(table, scenario, replicas)
        error = group[f"tau_{model}"] - group["tau30"]
        return LastDayMeasures(bias=cls.mean(error), rmse=cls.rmse(error),
                               coverage=cls.coverage(error, group[f"var_{model}"], quantile))

    @classmethod
    def long_run(cls, table, scenario, model, measures, replicas):
        """Median absolute error of tau_bar, share of errors above the threshold and coverage (Table 2.8).

        measures: the Measures section of the parameters.
        """
        group = cls.of_scenario(table, scenario, replicas)
        error = group[f"bar_{model}"] - measures.long_run_effect
        return LongRunMeasures(
            median_absolute_error=cls.median(np.abs(error)),
            share_above_threshold=cls.share_above(np.abs(error), measures.long_run_error_threshold),
            coverage=cls.coverage(error, group[f"varbar_{model}"], measures.interval_quantile))

    @classmethod
    def state_space_under_novelty(cls, table, measures, scenario, replicas):
        """Mean estimate on the last day, mean effect accumulated up to that day and coverage of tau_bar, in the
        first `replicas` replicas of the scenario (ctx:2633-2636)."""
        group = cls.of_scenario(table, scenario, replicas)
        error = group["tau_ee"] - measures.long_run_effect
        return StateSpaceUnderNovelty(
            mean_estimate=cls.mean(group["tau_ee"]), mean_accumulated_effect=cls.mean(group["taumed"]),
            long_run_coverage=cls.coverage(error, group["var_ee"], measures.interval_quantile))


class ConstantEffectTable(BaseTransformer):
    """Table 2.6: models with constant tau in the scenarios of constant effect."""

    def process_data(self, replicas_table, parameters):
        quantile, comma = parameters.measures.interval_quantile, PerformanceMeasures.with_comma
        lines = []
        for scenario in CONSTANT_EFFECT_SCENARIOS:
            for position, (model, name) in enumerate(CONSTANT_MODEL_NAMES.items()):
                measures = PerformanceMeasures.constant_effect(replicas_table, scenario, model, quantile)
                lines.append(f"{scenario if position == 0 else '  '} & {name} & {comma(measures.rmse, 3)} & "
                             f"{comma(measures.variance_ratio, 2)} & {comma(measures.coverage, 1)}\\% \\\\")
            if scenario == CONSTANT_EFFECT_SCENARIOS[0]:
                lines.append("\\addlinespace")
        return "\n".join(lines) + "\n"


class LastDayEffectTable(BaseTransformer):
    """Table 2.7: RMSE and coverage of tau_30 in M1, M2, M2c and M3."""

    def process_data(self, replicas_table, parameters):
        quantile, replicas = parameters.measures.interval_quantile, parameters.replicas.dynamic_replicas
        comma = PerformanceMeasures.with_comma
        lines = []
        for scenario in SCENARIO_NAMES:
            cells = []
            for model in DYNAMIC_MODELS:
                measures = PerformanceMeasures.last_day(replicas_table, scenario, model, quantile, replicas)
                cells.append(f"{comma(measures.rmse, 3)} ({comma(measures.coverage, 1)}\\%)")
            lines.append(f"{scenario} & " + " & ".join(cells) + " \\\\")
        return "\n".join(lines) + "\n"


class LongRunEffectTable(BaseTransformer):
    """Table 2.8: median absolute error of tau_bar, share above 0.10 and coverage."""

    def process_data(self, replicas_table, parameters):
        replicas, comma = parameters.replicas.dynamic_replicas, PerformanceMeasures.with_comma
        lines = []
        for scenario in SCENARIO_NAMES:
            cells = []
            for model in MODELS_WITH_LONG_RUN:
                measures = PerformanceMeasures.long_run(replicas_table, scenario, model, parameters.measures,
                                                        replicas)
                cells += [comma(measures.median_absolute_error, 3), comma(measures.share_above_threshold, 1) + "\\%",
                          comma(measures.coverage, 1) + "\\%"]
            lines.append(f"{scenario} & " + " & ".join(cells) + " \\\\")
        return "\n".join(lines) + "\n"


class SimulationSummaryText(BaseTransformer):
    """Summary printed by the original program at the end of the simulation (same formats and labels)."""

    @staticmethod
    def summary_lines(table, measures, replicas):
        """One line per scenario and model: in the scenarios of constant effect, mean, RMSE, variance ratio and
        coverage of the models with constant tau; in all, RMSE and coverage of tau_30 of M1, M2, M2c, M3 and
        M3f and, except M1, the measures of tau_bar."""
        quantile = measures.interval_quantile
        lines = []
        for scenario in dict.fromkeys(table["cenario"].tolist()):
            if scenario in CONSTANT_EFFECT_SCENARIOS:
                n_replicas = int((table["cenario"] == scenario).sum())
                for model in CONSTANT_MODEL_NAMES:
                    constant = PerformanceMeasures.constant_effect(table, scenario, model, quantile)
                    lines.append(f"{scenario} {model:7s} R={n_replicas} media={constant.mean:.3f} "
                                 f"REQM={constant.rmse:.3f} razao={constant.variance_ratio:.2f} "
                                 f"cob={constant.coverage:.1f}")
            for model in SUMMARY_MODELS:
                last_day = PerformanceMeasures.last_day(table, scenario, model, quantile, replicas)
                text = f"{scenario} {model:4s} t30 REQM={last_day.rmse:.3f} cob={last_day.coverage:.1f}"
                if model != "M1":
                    long_run = PerformanceMeasures.long_run(table, scenario, model, measures, replicas)
                    text += (f" | bar med={long_run.median_absolute_error:.3f} "
                             f">0,10={long_run.share_above_threshold:.1f} cob={long_run.coverage:.1f}")
                lines.append(text)
        return lines

    def process_data(self, replicas_table, sensitivity_table, parameters):
        rep, measures = parameters.replicas, parameters.measures
        novelty = PerformanceMeasures.state_space_under_novelty(replicas_table, measures, "EN",
                                                                rep.state_space_novelty_replicas)
        lines = self.summary_lines(replicas_table, measures, rep.dynamic_replicas)
        lines.append(f"EN ee constante: media={novelty.mean_estimate:.4f} "
                     f"efeito medio={novelty.mean_accumulated_effect:.4f} "
                     f"cob tau_bar={novelty.long_run_coverage:.1f}")
        lines.append(f"descarte {parameters.filter.periods_out_in_sensitivity}")
        lines += self.summary_lines(sensitivity_table, measures, rep.dynamic_replicas)
        return "\n".join(lines) + "\n"
