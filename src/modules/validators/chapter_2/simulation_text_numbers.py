"""Validator of the numbers of the running text of Section 2.5 that come from the simulation results.

Each check carries the line of the exported text where the number is printed (dissertacao_AnaOvidio.txt:N),
the computed value, the printed value (as in the text, with a decimal comma) and the rule. The text gives the
number, not the computation: the definitions used here are implementation choices. Ids N1-05 to N1-58 are those
of the list of numbers of the text (N1-01 to N1-04 belong to the examples of Sections 2.3 and 2.4).

Rules: "equal" (the value, rounded half up to the printed places, is the printed one); "at_most" (the text
says "at most": the rounded value does not exceed the printed one); "range_contains" (the text says "about" for
a quantity that varies between scenarios or days: the printed value lies between the smallest and the largest
computed values, rounded).
"""
import math
from dataclasses import dataclass

import numpy as np

from src.hooks.csv_hook import CsvHook
from src.modules.extractors.chapter_2.study_parameters import (CONSTANT_EFFECT_SCENARIOS, CONSTANT_MODEL_NAMES,
                                                               DYNAMIC_MODELS, MODELS_WITH_LONG_RUN,
                                                               SCENARIO_NAMES)
from src.modules.transformers.chapter_2.simulation_tables import PerformanceMeasures
from src.utils.base_validator import BaseValidator, CheckResult, ValidationReport

TEXT = "dissertacao_AnaOvidio.txt"
RULES = ("equal", "at_most", "range_contains")
# Slack of the rules "at_most" and "range_contains", as a fraction of half a unit of the last printed place:
# both compare numbers already rounded, and the slack only absorbs the floating point representation error.
RELATIVE_COMPARISON_SLACK = 1e-6


@dataclass(frozen=True)
class TextNumber:
    """One number of the text: what it is, where it is, how it is printed and how much was computed."""

    id: str
    line: int
    description: str
    printed: str                   # as in the text, with a decimal comma
    value: float | None
    places: int                    # printed decimal places
    rule: str = "equal"
    maximum: float | None = None   # only in the rule "range_contains"

    def matches(self):
        """True if the computed value reproduces the printed one by the rule; None if there is no value."""
        value, places = self.value, self.places
        if value is None or math.isnan(value):
            return None
        printed = float(self.printed.replace(",", "."))
        slack = 0.5 * 10 ** -places * RELATIVE_COMPARISON_SLACK
        rounded = PerformanceMeasures.round_half_up(value, places)
        if self.rule == "equal":
            return self.rounded_text() == self.printed
        if self.rule == "at_most":
            return rounded <= printed + slack
        maximum = PerformanceMeasures.round_half_up(self.maximum, places)
        return rounded - slack <= printed <= maximum + slack

    def rounded_text(self):
        """Value rounded half up to the printed places, with a comma; "-0,000" becomes "0,000"."""
        if math.isnan(self.value):
            return "n/d"
        text = PerformanceMeasures.with_comma(self.value, self.places)
        return text[1:] if text.startswith("-") and set(text[1:]) <= set("0,") else text


def _number(identifier, line, description, printed, value, places, rule="equal", maximum=None):
    if rule not in RULES:
        raise ValueError(f"unknown rule in {identifier}: {rule!r}; use one of {RULES}")
    return TextNumber(id=identifier, line=line, description=description, printed=printed,
                      value=None if value is None else float(value), places=places, rule=rule,
                      maximum=None if maximum is None else float(maximum))


def _minimum(values):
    valid = [value for value in values if not math.isnan(value)]
    return min(valid) if valid else math.nan


def _maximum(values):
    valid = [value for value in values if not math.isnan(value)]
    return max(valid) if valid else math.nan


def _finite(value):
    """None in place of NaN, so the check record is valid JSON."""
    return None if value is None or math.isnan(value) else value


class SimulationTextNumbersValidator(BaseValidator):
    name = "section 2.5 text numbers"

    # ------------------------------------------------------------------ helpers
    @staticmethod
    def proportion_standard_error(proportion, replicas):
        """Monte Carlo standard error of a proportion estimated with `replicas` replicas (ctx:2401-2403)."""
        return math.sqrt(proportion * (1 - proportion) / replicas)

    @staticmethod
    def variance_ratio_standard_error(replicas):
        """Standard error of a relative empirical variance under normality, sqrt(2 / (R - 1)) (ctx:2403-2404)."""
        return math.sqrt(2 / (replicas - 1))

    @staticmethod
    def _on_day(daily, scenario, day, column):
        """Value of a column of the daily tracking in the scenario and day; NaN if the row does not exist."""
        mask = (daily["cenario"] == scenario) & (daily["dia"] == day)
        return float(daily[column][mask][0]) if mask.any() else math.nan

    # ------------------------------------------------------------------ groups of numbers
    @staticmethod
    def optimization_check_numbers(check, cfg):
        """Summaries of the optimization check of M3 (ctx:2369-2373)."""
        gain = check["ll_dp48"] - check["ll_dp16"]
        change = np.abs(check["tau_dp48"] - check["tau_dp16"])
        drop = check["ll_dp16"] - check["ll_log16"]
        n_fits = len(gain)
        return [
            _number("N1-05_largest_likelihood_gain", 2371, "largest increase of the log-likelihood with 48 drawn "
                    "points instead of 16", "0,07", float(gain.max()) if n_fits else math.nan, 2),
            _number("N1-06_fits_with_changed_effect", 2372,
                    f"fits in which tau_30 changed by more than {cfg.effect_change_threshold}", "4",
                    float((change > cfg.effect_change_threshold).sum()), 0),
            _number("N1-07_share_log_search_below", 2373, "share of fits (%) with log-likelihood more than "
                    f"{cfg.likelihood_drop_threshold} below in the search in log sigma^2", "22",
                    PerformanceMeasures.share_above(drop, cfg.likelihood_drop_threshold), 0)]

    @staticmethod
    def _table_coverages(replicas_table, measures, replicas):
        """Every coverage of Tables 2.7 and 2.8, as a proportion."""
        coverages = []
        for scenario in SCENARIO_NAMES:
            for model in DYNAMIC_MODELS:
                coverages.append(PerformanceMeasures.last_day(replicas_table, scenario, model,
                                                              measures.interval_quantile, replicas).coverage / 100)
            for model in MODELS_WITH_LONG_RUN:
                coverages.append(PerformanceMeasures.long_run(replicas_table, scenario, model, measures,
                                                              replicas).coverage / 100)
        return coverages

    @classmethod
    def monte_carlo_error_numbers(cls, replicas_table, par):
        """Monte Carlo standard errors quoted in ctx:2401-2404."""
        rep, cfg = par.replicas, par.text_numbers
        errors = [100 * cls.proportion_standard_error(coverage, rep.dynamic_replicas)
                  for coverage in cls._table_coverages(replicas_table, par.measures, rep.dynamic_replicas)
                  if not math.isnan(coverage)]
        return [
            _number("N1-08_smallest_coverage_standard_error", 2402, "smallest Monte Carlo standard error (percentage "
                    "points) among the coverages of Tables 2.7 and 2.8", "1,1", _minimum(errors), 1),
            _number("N1-09_largest_coverage_standard_error", 2402, "largest Monte Carlo standard error (percentage "
                    "points) among the coverages of Tables 2.7 and 2.8", "3,2", _maximum(errors), 1),
            _number("N1-10_nominal_coverage_standard_error", 2403, "Monte Carlo standard error (percentage points) "
                    "of a coverage of 95% with the replicas of the models with constant tau", "0,5",
                    100 * cls.proportion_standard_error(cfg.nominal_coverage, rep.constant_replicas), 1),
            _number("N1-11_variance_ratio_standard_error", 2404, "standard error of the variance ratio, "
                    "sqrt(2/(R - 1))", "0,03", cls.variance_ratio_standard_error(rep.constant_replicas), 2)]

    @staticmethod
    def sensitivity_numbers(replicas_table, sensitivity_table, par):
        """Sensitivity analysis with eight periods out of the likelihood (ctx:2405-2407)."""
        replicas = par.replicas.sensitivity_replicas
        rmse_differences, coverage_differences = [], []
        for scenario in SCENARIO_NAMES:
            arguments = (scenario, "M3", par.measures.interval_quantile, replicas)
            study, sensitivity = (PerformanceMeasures.last_day(table, *arguments)
                                  for table in (replicas_table, sensitivity_table))
            long_study, long_sensitivity = (PerformanceMeasures.long_run(table, scenario, "M3", par.measures, replicas)
                                            for table in (replicas_table, sensitivity_table))
            rmse_differences.append(abs(study.rmse - sensitivity.rmse))
            coverage_differences += [abs(study.coverage - sensitivity.coverage),
                                     abs(long_study.coverage - long_sensitivity.coverage)]
        return [
            _number("N1-12_largest_rmse_change", 2406, "largest change of the RMSE of M3 with the exclusion of eight "
                    "periods", "0,003", _maximum(rmse_differences), 3, rule="at_most"),
            _number("N1-13_largest_coverage_change", 2406, "largest change (percentage points) of the coverages of "
                    "M3 (tau_30 and tau_bar) with the exclusion of eight periods", "3",
                    _maximum(coverage_differences), 0, rule="at_most")]

    @classmethod
    def figure_numbers(cls, daily, replicas_table, cfg):
        """Values of the figures quoted in the text (ctx:2413-2415, ctx:2479-2481, ctx:2380-2381)."""
        ratios = []
        for scenario in CONSTANT_EFFECT_SCENARIOS:
            group = CsvHook.select(daily, (daily["cenario"] == scenario)
                                   & (daily["dia"] >= cfg.variance_ratio_first_day))
            ratios += (group["var_simples"] / group["var_det"]).tolist()
        stochastic = CsvHook.select(daily, daily["cenario"] == "EC")
        reduction = 100 * (1 - stochastic["var_ee"] / stochastic["var_det"])
        last_day = int(_maximum(daily["dia"].tolist())) if len(daily["dia"]) else 0
        replica_zero = PerformanceMeasures.of_scenario(replicas_table, "DQ", 1)["tau_M3"]
        numbers = [
            _number("N1-14_variance_ratio_simple_to_deterministic", 2413, "ratio of the variance of the difference "
                    "in means to that of the deterministic model from the eighth day on, in DC and EC (about 1.5): "
                    "smallest and largest value", "1,5", _minimum(ratios), 1, rule="range_contains",
                    maximum=_maximum(ratios)),
            _number("N1-15_largest_state_space_variance_reduction", 2414, "largest reduction (%) of the variance of "
                    "the state space model relative to the deterministic model in scenario EC", "18",
                    _maximum(reduction.tolist()), 0)]
        jumps = (("N1-16_phi_m3_en_day_10", "EN", 10, "0,02"), ("N1-17_phi_m3_en_day_11", "EN", 11, "0,78"),
                 ("N1-18_phi_m3_dn_day_7", "DN", 7, "0,47"), ("N1-19_phi_m3_dn_day_8", "DN", 8, "0,05"))
        for identifier, scenario, day, printed in jumps:
            numbers.append(_number(identifier, 2479, f"phi estimated by M3 on day {day} of scenario {scenario}, in "
                                   "the first replica", printed, cls._on_day(daily, scenario, day, "phi_M3"), 2))
        last = (("N1-20_m2_en_last_day", "tau_M2", "M2", "0,43", 2480),
                ("N1-21_true_effect_en_last_day", "tau_t", "true effect", "0,16", 2481),
                ("N1-22_m2c_en_last_day", "tau_M2c", "M2c", "0,23", 2481),
                ("N1-23_m3_en_last_day", "tau_M3", "M3", "0,27", 2481))
        for identifier, column, name, printed, line in last:
            numbers.append(_number(identifier, line, f"{name} on the last day of scenario EN, in the first replica",
                                   printed, cls._on_day(daily, "EN", last_day, column), 2))
        numbers += [
            _number("N1-24_m3_dq_day_30_daily_tracking", 2381, "M3 on day 30 of scenario DQ in the daily tracking "
                    "(figures)", "0,238", cls._on_day(daily, "DQ", last_day, "tau_M3"), 3),
            _number("N1-25_m3_dq_day_30_replica_zero", 2381, "M3 on day 30 of scenario DQ in replica 0 (tables)",
                    "0,229", float(replica_zero[0]) if len(replica_zero) else math.nan, 3)]
        return numbers

    @staticmethod
    def bias_numbers(replicas_table, par):
        """Means of the models with constant tau and bias of the dynamic versions (ctx:2435, 2578-2579, 2603)."""
        quantile, replicas = par.measures.interval_quantile, par.replicas.dynamic_replicas
        means = [PerformanceMeasures.constant_effect(replicas_table, scenario, model, quantile).mean
                 for scenario in CONSTANT_EFFECT_SCENARIOS for model in CONSTANT_MODEL_NAMES]
        bias = {model: {scenario: PerformanceMeasures.last_day(replicas_table, scenario, model, quantile,
                                                               replicas).bias
                        for scenario in SCENARIO_NAMES} for model in DYNAMIC_MODELS}
        decay = list(bias["M2"].values()) + list(bias["M2c"].values())
        return [
            _number("N1-26_smallest_constant_model_mean", 2435, "smallest mean of the estimates of the models with "
                    "constant tau (DC and EC)", "0,249", _minimum(means), 3),
            _number("N1-27_largest_constant_model_mean", 2435, "largest mean of the estimates of the models with "
                    "constant tau (DC and EC)", "0,250", _maximum(means), 3),
            _number("N1-28_smallest_m1_bias", 2578, "smallest bias of M1 on the last day among the scenarios",
                    "-0,010", _minimum(bias["M1"].values()), 3),
            _number("N1-29_largest_m1_bias", 2578, "largest bias of M1 on the last day among the scenarios", "0,010",
                    _maximum(bias["M1"].values()), 3),
            _number("N1-30_smallest_m3_bias", 2578, "smallest bias of M3 on the last day among the scenarios",
                    "-0,005", _minimum(bias["M3"].values()), 3),
            _number("N1-31_largest_m3_bias", 2578, "largest bias of M3 on the last day among the scenarios", "0,003",
                    _maximum(bias["M3"].values()), 3),
            _number("N1-32_smallest_decay_bias", 2579, "smallest bias of M2 and M2c on the last day among the "
                    "scenarios", "-0,024", _minimum(decay), 3),
            _number("N1-33_largest_decay_bias", 2579, "largest bias of M2 and M2c on the last day among the "
                    "scenarios (the text prints 0)", "0,000", _maximum(decay), 3),
            _number("N1-34_m2_bias_dq", 2603, "bias of M2 in scenario DQ", "-0,024", bias["M2"]["DQ"], 3),
            _number("N1-35_m2c_bias_dq", 2603, "bias of M2c in scenario DQ", "-0,024", bias["M2c"]["DQ"], 3)]

    @staticmethod
    def varying_effect_cost_numbers(replicas_table, par):
        """Cost of letting the effect vary when it is constant (ctx:2467-2469)."""
        quantile, replicas = par.measures.interval_quantile, par.replicas.dynamic_replicas
        excesses, coverages = [], []
        for scenario in CONSTANT_EFFECT_SCENARIOS:
            dynamic = PerformanceMeasures.last_day(replicas_table, scenario, "M3", quantile, replicas)
            constant = PerformanceMeasures.last_day(replicas_table, scenario, "ee", quantile, replicas)
            excesses.append(100 * (dynamic.rmse / constant.rmse - 1))
            coverages.append(dynamic.coverage)
        return [
            _number("N1-36_m3_rmse_excess", 2468, "how much the RMSE of M3 is above (%) that of the state space "
                    "model with constant tau in the same replicas, in DC and EC (about 35%): smallest and largest "
                    "value", "35", _minimum(excesses), 0, rule="range_contains", maximum=_maximum(excesses)),
            _number("N1-37_smallest_m3_coverage_constant_effect", 2469, "smallest coverage (%) of M3 in the "
                    "scenarios of constant effect", "94,5", _minimum(coverages), 1),
            _number("N1-38_largest_m3_coverage_constant_effect", 2469, "largest coverage (%) of M3 in the scenarios "
                    "of constant effect", "96,5", _maximum(coverages), 1)]

    @staticmethod
    def long_run_numbers(replicas_table, par):
        """Replicas of M3 with error of tau_bar above the threshold (ctx:2619-2624)."""
        measures, replicas = par.measures, par.replicas.dynamic_replicas
        median = PerformanceMeasures.median
        phi_in_group, phi_in_scenario, sd_in_group, sd_outside = {}, {}, {}, {}
        n_in_group, n_covered = {}, 0
        for scenario in SCENARIO_NAMES:
            group = PerformanceMeasures.of_scenario(replicas_table, scenario, replicas)
            error = np.abs(group["bar_M3"] - measures.long_run_effect)
            sd = np.sqrt(group["varbar_M3"])
            above = error > measures.long_run_error_threshold
            n_in_group[scenario] = int(above.sum())
            n_covered += int((error[above] <= measures.interval_quantile * sd[above]).sum())
            phi_in_group[scenario], phi_in_scenario[scenario] = median(group["phi_M3"][above]), median(group["phi_M3"])
            sd_in_group[scenario], sd_outside[scenario] = median(sd[above]), median(sd[~above])
        quoted = ("DQ", "EN", "EQ")
        return [
            _number("N1-39_smallest_median_phi_large_error", 2621, "smallest median of phi in the replicas with "
                    "error of tau_bar above 0.10 (DQ, EN and EQ)", "0,91", _minimum(phi_in_group[c] for c in quoted),
                    2),
            _number("N1-40_largest_median_phi_large_error", 2621, "largest median of phi in the replicas with error "
                    "of tau_bar above 0.10 (DQ, EN and EQ)", "0,94", _maximum(phi_in_group[c] for c in quoted), 2),
            _number("N1-41_smallest_median_phi_all", 2622, "smallest median of phi in all the replicas (DQ, EN and "
                    "EQ)", "0,68", _minimum(phi_in_scenario[c] for c in quoted), 2),
            _number("N1-42_largest_median_phi_all", 2622, "largest median of phi in all the replicas (DQ, EN and "
                    "EQ)", "0,85", _maximum(phi_in_scenario[c] for c in quoted), 2),
            _number("N1-43_dn_replicas_large_error", 2622, "replicas of scenario DN with error of tau_bar above "
                    "0.10", "10", float(n_in_group["DN"]), 0),
            _number("N1-44_dn_median_phi_large_error", 2622, "median of phi in those replicas of scenario DN",
                    "0,78", phi_in_group["DN"], 2),
            _number("N1-45_smallest_median_sd_large_error", 2623, "smallest median of the reported standard "
                    "deviation of tau_bar in the replicas with error above 0.10 (DQ, EN and EQ)", "0,04",
                    _minimum(sd_in_group[c] for c in quoted), 2),
            _number("N1-46_largest_median_sd_large_error", 2623, "largest median of the reported standard deviation "
                    "of tau_bar in the replicas with error above 0.10 (DQ, EN and EQ)", "0,06",
                    _maximum(sd_in_group[c] for c in quoted), 2),
            _number("N1-47_smallest_median_sd_others", 2623, "smallest median of the reported standard deviation in "
                    "the other replicas (DQ, EN and EQ)", "0,03", _minimum(sd_outside[c] for c in quoted), 2),
            _number("N1-48_largest_median_sd_others", 2623, "largest median of the reported standard deviation in "
                    "the other replicas (DQ, EN and EQ)", "0,04", _maximum(sd_outside[c] for c in quoted), 2),
            _number("N1-49_intervals_covering_large_error", 2624, "95% intervals that contain tau_bar among the "
                    "replicas with error above 0.10 (six scenarios)", "5", float(n_covered), 0),
            _number("N1-50_replicas_large_error", 2624, "replicas with error of tau_bar above 0.10 (six scenarios)",
                    "67", float(sum(n_in_group.values())), 0)]

    @staticmethod
    def phi_at_bound_numbers(replicas_table, par):
        """Share of fits of M3 with phi at the lower bound of the search (ctx:2260, ctx:2631-2632).

        Criterion (choice): estimated phi below the threshold of the configuration, in the first replicas (those
        of the dynamic versions) of each scenario.
        """
        threshold, replicas = par.text_numbers.phi_at_lower_bound_threshold, par.replicas.dynamic_replicas
        at_bound, total = {}, 0
        for scenario in SCENARIO_NAMES:
            phi = PerformanceMeasures.of_scenario(replicas_table, scenario, replicas)["phi_M3"]
            at_bound[scenario] = (int((phi < threshold).sum()), len(phi))
            total += len(phi)
        overall = 100 * sum(n for n, _ in at_bound.values()) / total if total else math.nan
        by_scenario = {c: 100 * n / size if size else math.nan for c, (n, size) in at_bound.items()}
        return [
            _number("N1-51_phi_at_lower_bound_all", 2631, "fits of M3 (%) with phi at the lower bound of the search, "
                    "in the six scenarios (also in line 2260)", "9", overall, 0),
            _number("N1-52_phi_at_lower_bound_dc", 2632, "fits of M3 (%) with phi at the lower bound in scenario DC",
                    "21", by_scenario["DC"], 0),
            _number("N1-53_phi_at_lower_bound_ec", 2632, "fits of M3 (%) with phi at the lower bound in scenario EC",
                    "24,5", by_scenario["EC"], 1)]

    @classmethod
    def state_space_under_novelty_numbers(cls, replicas_table, par):
        """State space model with constant tau in scenario EN (ctx:2633-2636)."""
        replicas = par.replicas.state_space_novelty_replicas
        summary = PerformanceMeasures.state_space_under_novelty(replicas_table, par.measures, "EN", replicas)
        coverage = summary.long_run_coverage
        above = 100 * (summary.mean_estimate / par.measures.long_run_effect - 1)
        standard_error = (100 * cls.proportion_standard_error(coverage / 100, replicas)
                          if not math.isnan(coverage) else math.nan)
        return [
            _number("N1-54_state_space_mean_en", 2634, "mean of the state space model with constant tau on the last "
                    "day, scenario EN", "0,297", summary.mean_estimate, 3),
            _number("N1-55_mean_accumulated_effect_en", 2635, "mean effect accumulated up to the last day, scenario "
                    "EN", "0,300", summary.mean_accumulated_effect, 3),
            _number("N1-56_long_run_coverage_en", 2636, "coverage (%) of tau_bar by the interval of the state space "
                    "model with constant tau, scenario EN", "54", coverage, 0),
            _number("N1-57_mean_above_long_run", 2635, "how much that mean is above tau_bar (%)", "19", above, 0),
            _number("N1-58_long_run_coverage_standard_error", 2636, "Monte Carlo standard error of that coverage "
                    "(percentage points)", "5", standard_error, 0)]

    # ------------------------------------------------------------------ the validator
    @classmethod
    def numbers(cls, tables, parameters):
        """Every TextNumber, N1-05 to N1-58, in order. tables: {block: table} of the study."""
        replicas_table, cfg = tables["replicas"], parameters.text_numbers
        return (cls.optimization_check_numbers(tables["check"], cfg)
                + cls.monte_carlo_error_numbers(replicas_table, parameters)
                + cls.sensitivity_numbers(replicas_table, tables["sensitivity"], parameters)
                + cls.figure_numbers(tables["daily"], replicas_table, cfg)
                + cls.bias_numbers(replicas_table, parameters)
                + cls.varying_effect_cost_numbers(replicas_table, parameters)
                + cls.long_run_numbers(replicas_table, parameters)
                + cls.phi_at_bound_numbers(replicas_table, parameters)
                + cls.state_space_under_novelty_numbers(replicas_table, parameters))

    @staticmethod
    def as_check(number, comparable):
        """CheckResult of one number; with comparable False the number is recorded, not compared."""
        computed = _finite(number.value)
        if number.rule == "range_contains":
            computed = [computed, _finite(number.maximum)]
        return CheckResult(id=number.id, description=number.description, reference=f"{TEXT}:{number.line}",
                           computed=computed, expected=number.printed,
                           passed=number.matches() if comparable else None,
                           criterion=f"{number.rule}, {number.places} decimal places")

    def validate(self, data, parameters=None, **kwargs):
        """data: StudyResults (tables of the study and whether they compare with the text)."""
        checks = [self.as_check(number, data.comparable) for number in self.numbers(data.tables, parameters)]
        report = ValidationReport(name=self.name, checks=checks)
        if report.failed:
            self.logger.warning("numbers that do NOT match the text: %s", report.failed)
        if not data.comparable:
            self.logger.info("quick profile: the numbers are not those of the dissertation and are not compared")
        self.logger.info(report.summary())
        return report

    @staticmethod
    def as_markdown(report, heading):
        """Markdown table of the numbers: line of the text, printed value, computed value and whether it matches.

        heading: where the results came from (for example, "`saved`, profile `full`").
        """
        def general(value):
            return "n/a" if value is None else f"{value:.6g}".replace(".", ",")

        lines = ["# Numbers of the running text of Section 2.5", "",
                 f"Source of the results: {heading}.",
                 "Rules: `equal`, the value rounded half up to the printed places is the printed one; `at_most`, the "
                 "text says \"at most\"; `range_contains`, the text says \"about\" and the printed value lies between "
                 "the smallest and the largest computed values.", "",
                 "| Id | Line | What it is | Printed | Computed | Rule | Matches |", "|---|---|---|---|---|---|---|"]
        for check in report.checks:
            computed = check.computed
            if isinstance(computed, list):
                text = general(computed[0]) + ("" if computed[1] is None else f" to {general(computed[1])}")
            else:
                text = general(computed)
            matches = {True: "yes", False: "NO", None: "not compared"}[check.passed]
            lines.append(f"| {check.id} | {check.reference} | {check.description} | {check.expected} | {text} | "
                         f"{check.criterion} | {matches} |")
        return "\n".join(lines) + "\n"
