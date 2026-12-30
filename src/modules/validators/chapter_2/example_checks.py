"""Validators that compare the numbers printed in the examples of Chapter 2 and of Appendix A with the values
computed by the code.

Each validator covers one section. Each check carries the line of the exported text where the number is
printed (dissertacao_AnaOvidio.txt:N), the computed value, the printed value (with a decimal point) and the
comparison criterion.
"""
import math
from fractions import Fraction

import numpy as np

from src.modules.calculators.reduced_model_filter import OBSERVATION, ReducedModelFilter
from src.utils.base_validator import BaseValidator, CheckResult, ValidationReport

TEXT = "dissertacao_AnaOvidio.txt"
# Slack added before truncating in the round-half-up: a value such as 0.0335, stored just below the half in
# floating point, is not rounded down (same constant as the tables of the chapter).
ROUNDING_SLACK = 1e-9


def printed(value, places):
    """Value rounded half up to the printed places, as text with a decimal point; "-0.00" becomes "0.00"."""
    rounded = math.floor(float(value) * 10 ** places + 0.5 + ROUNDING_SLACK) / 10 ** places
    text = f"{rounded:.{places}f}"
    return text[1:] if text.startswith("-") and set(text[1:]) <= set("0.") else text


class ExampleChecksValidator(BaseValidator):
    """Base of the section validators. Subclasses implement checks(data) and return a list of CheckResult."""

    name = "example checks"

    def validate(self, data, **kwargs):
        report = ValidationReport(name=self.name, checks=self.checks(data, **kwargs))
        if report.failed:
            self.logger.warning("checks that do NOT match the text: %s", report.failed)
        self.logger.info(report.summary())
        return report

    def checks(self, data, **kwargs):
        raise NotImplementedError

    @staticmethod
    def check(identifier, description, line, computed, expected, passed, criterion):
        return CheckResult(id=identifier, description=description, reference=f"{TEXT}:{line}", computed=computed,
                           expected=expected, passed=None if passed is None else bool(passed), criterion=criterion)

    @classmethod
    def rounded(cls, identifier, description, line, computed, expected, places):
        """The computed value, rounded half up to the printed places, is the printed text."""
        return cls.check(identifier, description, line, float(computed), expected,
                         printed(computed, places) == expected, f"rounded half up to {places} decimal places")

    @classmethod
    def rounded_list(cls, identifier, description, line, computed, expected, places):
        """Every value of a list, rounded half up to its printed places, is the printed text.

        places: one number for all values or one per value.
        """
        places = [places] * len(expected) if isinstance(places, int) else list(places)
        texts = [printed(value, n) for value, n in zip(computed, places)]
        return cls.check(identifier, description, line, [float(value) for value in computed], list(expected),
                         texts == list(expected), "each value rounded half up to its printed decimal places")

    @classmethod
    def exact(cls, identifier, description, line, computed, expected):
        """Exact equality (fractions), recorded as text."""
        as_text = lambda value: [as_text(v) for v in value] if isinstance(value, list) else str(value)  # noqa: E731
        return cls.check(identifier, description, line, as_text(computed), as_text(expected), computed == expected,
                         "exact equality of fractions")


class MotivatingExampleValidator(ExampleChecksValidator):
    """Motivating example (lines 1127 to 1137). data: (output of MotivatingExampleTransformer, MotivatingExample)."""

    name = "motivating example"

    def checks(self, data):
        example, cfg = data
        return [
            self.rounded("daily_difference_sd", "standard deviation of the difference in means of one day", 1127,
                         example["daily_difference_sd"], "0.15", 2),
            self.rounded("saturday_minus_tuesday", "metric on Saturdays minus on Tuesdays", 1130,
                         example["saturday_minus_tuesday"], "2.9", 1),
            self.rounded("accumulated_trend", "trend accumulated between the first and the thirtieth day", 1131,
                         example["accumulated_trend"], "0.87", 2),
            self.rounded("initial_effect", "effect on the first day", 1136, cfg.long_run_effect + cfg.initial_excess,
                         "0.55", 2),
            self.rounded("mean_effect_first_week", "mean effect in the first week", 1137,
                         example["mean_effect_first_week"], "0.42", 2),
            self.rounded("mean_effect_total", "mean effect in the 30 days", 1137, example["mean_effect_total"],
                         "0.30", 2)]


class Section215Validator(ExampleChecksValidator):
    """Example of Section 2.1.5 (lines 1333 to 1391). data: output of DifferenceInMeansExampleTransformer."""

    name = "section 2.1.5"

    def checks(self, example):
        return [
            self.rounded_list("y", "observations y_i of the table", "1333-1340", example["y"],
                              ["1.20", "2.30", "1.80", "2.70", "2.35", "1.75", "2.85", "2.05"], 2),
            self.rounded("control_mean", "mean of the control group", 1342, example["control_mean"], "2.00", 2),
            self.rounded("treatment_mean", "mean of the treatment group", 1344, example["treatment_mean"], "2.25", 2),
            self.rounded("effect", "least squares estimate of the effect", 1346, example["effect"], "0.25", 2),
            self.rounded("theoretical_variance", "theoretical variance, equation (2.10)", 1359,
                         example["theoretical_variance"], "0.50", 2),
            self.rounded("theoretical_standard_error", "theoretical standard error", 1360,
                         example["theoretical_standard_error"], "0.71", 2),
            self.rounded("residual_sum_of_squares", "sum of squared residuals", 1380,
                         example["residual_sum_of_squares"], "1.92", 2),
            self.rounded("residual_variance", "estimated residual variance", 1382, example["residual_variance"],
                         "0.32", 2),
            self.rounded("estimated_variance", "estimated variance of the effect", 1391,
                         example["estimated_variance"], "0.16", 2),
            self.rounded("estimated_standard_error", "estimated standard error", 1391,
                         example["estimated_standard_error"], "0.40", 2)]


class Section223Validator(ExampleChecksValidator):
    """Example of Section 2.2.3 (lines 1494 to 1522). data: output of FrischWaughLovellExampleTransformer."""

    name = "section 2.2.3"

    def checks(self, example):
        return [
            self.rounded_list("y", "observations y_i of the table", "1494-1501", example["y"],
                              ["2.80", "5.13", "5.35", "6.48", "6.20", "6.15", "7.65", "7.22"], 2),
            self.rounded_list("assignment_residual", "residual of W after the projection on Z", 1510,
                              example["assignment_residual"],
                              ["-0.399", "0.524", "0.457", "-0.582", "-0.582", "0.457", "0.524", "-0.399"], 3),
            self.rounded_list("y_residual", "residual of Y after the projection on Z", 1511, example["y_residual"],
                              ["-0.245", "0.505", "-0.326", "0.255", "-0.232", "-0.400", "0.796", "-0.352"], 3),
            self.rounded("numerator", "numerator of equation (2.14)", 1515, example["numerator"], "0.5745", 4),
            self.rounded("denominator", "denominator of equation (2.14)", 1515, example["denominator"], "1.9614", 4),
            self.rounded("effect", "estimate of the effect", 1515, example["effect"], "0.293", 3),
            self.rounded("assignment_r2", "R^2 of W on trend and seasonality", 1517, example["assignment_r2"],
                         "0.0193", 4),
            self.rounded("denominator_3_places", "W'M_Z W", 1518, example["denominator"], "1.961", 3),
            self.rounded("theoretical_variance", "theoretical variance, equation (2.15)", 1519,
                         example["theoretical_variance"], "0.510", 3),
            self.rounded("theoretical_standard_error", "theoretical standard error", 1520,
                         example["theoretical_standard_error"], "0.714", 3),
            self.check("degrees_of_freedom", "degrees of freedom of the residual variance", 1521,
                       int(example["degrees_of_freedom"]), 3, example["degrees_of_freedom"] == 3, "equality"),
            self.rounded("residual_variance", "estimated residual variance", 1521, example["residual_variance"],
                         "0.43", 2),
            self.rounded("estimated_variance", "estimated variance of the effect", 1522,
                         example["estimated_variance"], "0.22", 2)]


class Section235Validator(ExampleChecksValidator):
    """Example of Section 2.3.5: Tables 2.2 and 2.3 and the numbers of the running text (lines 1810 to 1895).

    data: (FilterExampleResults, FilterExample).
    """

    name = "section 2.3.5"

    TABLE_2_2 = (("10.00", "10.11", "10.54", "0.43"), ("10.03", "10.32", "10.59", "0.27"),
                 ("9.78", "9.87", "9.95", "0.08"), ("10.06", "10.19", "10.44", "0.25"),
                 ("9.77", "9.78", "9.86", "0.08"), ("9.41", "9.37", "9.72", "0.35"))
    # Table 2.3 without period 1 innovations and predicted variance (dash and infinity in the text): gain rows
    # (4 values), filtered level, filtered effect, filtered P_mumu, P_tautau; then innovations (2) and predicted
    # P_mumu from period 2 on.
    TABLE_2_3 = (
        (("1.000", "0.000", "-1.000", "1.000", "10.110", "0.4300", "0.0500", "0.1000"), None),
        (("0.667", "0.167", "-0.500", "0.500", "10.258", "0.3500", "0.0333", "0.0500"), ("0.210", "0.050", "0.1500")),
        (("0.581", "0.248", "-0.333", "0.333", "9.870", "0.2600", "0.0290", "0.0333"), ("-0.388", "-0.658", "0.1333")),
        (("0.539", "0.289", "-0.250", "0.250", "10.132", "0.2575", "0.0270", "0.0250"), ("0.320", "0.310", "0.1290")),
        (("0.514", "0.314", "-0.200", "0.200", "9.785", "0.2220", "0.0257", "0.0200"), ("-0.352", "-0.530", "0.1270")),
        (("0.498", "0.331", "-0.167", "0.167", "9.483", "0.2433", "0.0249", "0.0167"), ("-0.415", "-0.287", "0.1257")))
    GAIN_DIFFERENCE_BOUND = 2e-5      # "differ from these by less than 2 x 10^-5" (line 1833)

    def checks(self, data):
        results, cfg = data
        trajectory = results.trajectory
        state, cov, gain = trajectory.filtered_state, trajectory.filtered_cov, trajectory.gain
        checks = [self.rounded("mean_variance", "diagonal of H, sigma2_eps / n", 1810, cfg.mean_variance, "0.05", 2)]
        for t, expected in enumerate(self.TABLE_2_2):
            values = (results.level[t], results.means[t, 0], results.means[t, 1], results.contrasts[t])
            checks.append(self.rounded_list(f"table_2_2_period_{t + 1}", "Table 2.2: level, means of control and "
                                            "treatment and contrast", 1819 + t, values, expected, 2))
        gain_difference = float(np.abs(results.period_1_gain_with_finite_variance - np.linalg.inv(OBSERVATION)).max())
        checks += [
            self.check("period_1_gain_with_kappa", "largest difference between K_1 with kappa = 1e4 and C^{-1}",
                       1833, gain_difference, "< 2e-05", gain_difference < self.GAIN_DIFFERENCE_BOUND,
                       "smaller than the printed bound"),
            self.rounded_list("period_1_state", "a_{1|1} = C^{-1} Y_1", "1840-1841", state[0], ["10.11", "0.43"], 2),
            self.rounded_list("period_1_covariance", "P_{1|1}, equation (2.32)", 1844, cov[0].ravel(),
                              ["0.05", "-0.05", "-0.05", "0.10"], 2),
            self.rounded_list("period_2_state_and_variance", "filtered level, effect and P_tautau of period 2", 1850,
                              (state[1, 0], state[1, 1], cov[1, 1, 1]), ["10.258", "0.35", "0.05"], (3, 2, 2))]
        for t, (always, from_period_2) in enumerate(self.TABLE_2_3):
            values = [gain[t, 0, 0], gain[t, 0, 1], gain[t, 1, 0], gain[t, 1, 1], state[t, 0], state[t, 1],
                      cov[t, 0, 0], cov[t, 1, 1]]
            expected, places = list(always), [3, 3, 3, 3, 3, 4, 4, 4]
            if from_period_2 is None:
                diffuse = bool(np.isinf(trajectory.predicted_cov[t][0, 0]))
                checks.append(self.check("table_2_3_period_1_diffuse", "Table 2.3: no prediction in period 1 "
                                         "(dash and infinity)", 1857, diffuse, True, diffuse, "equality"))
            else:
                values += [trajectory.innovation[t, 0], trajectory.innovation[t, 1], trajectory.predicted_cov[t][0, 0]]
                expected, places = expected + list(from_period_2), places + [3, 3, 4]
            checks.append(self.rounded_list(f"table_2_3_period_{t + 1}", "Table 2.3: gain rows, filtered states, "
                                            "variances and, from period 2 on, innovations and predicted variance",
                                            1857 + t, values, expected, places))
        periods = np.arange(1, cfg.n_periods + 1)
        variance_identity = float(np.abs(cov[:, 1, 1] - 2 * cfg.mean_variance / periods).max())
        steady_variance, steady_gain_sum, _ = ReducedModelFilter.steady_state(
            cfg.mean_variance, cfg.level_shock_variance, cfg.steady_state_tolerance, cfg.steady_state_maximum_periods)
        checks += [
            self.check("effect_variance_identity", "largest |P_tautau - 0.10 / t|", 1886, variance_identity, 0.0,
                       variance_identity < 1e-12, "difference below 1e-12"),
            self.rounded("final_effect", "filtered effect in the last period", 1887, results.final_effect,
                         "0.2433", 4),
            self.rounded_list("final_interval", "95% interval of the last period: centre and half-width", 1887,
                              (results.final_effect, results.interval_half_width), ["0.243", "0.253"], 3),
            self.rounded("level_rise_period_4", "rise of the filtered level in period 4", 1890,
                         state[3, 0] - state[2, 0], "0.26", 2),
            self.rounded_list("level_variance_first_and_last", "filtered P_mumu in periods 1 and 6", "1892-1893",
                              (cov[0, 0, 0], cov[-1, 0, 0]), ["0.050", "0.025"], 3),
            self.rounded("steady_state_level_variance", "limit of the filtered variance of the level", 1893,
                         steady_variance, "0.021", 3),
            self.rounded("steady_state_gain_sum", "limit of the sum of the level row of the gain", 1895,
                         steady_gain_sum, "0.83", 2)]
        return checks


class Section24Validator(ExampleChecksValidator):
    """Half-life of equation (2.40) with phi = 0.8 (lines 2005 and 2329). data: half-life in periods."""

    name = "section 2.4"

    def checks(self, half_life):
        return [self.rounded("half_life", "half-life with phi = 0.8, in periods", 2005, half_life, "3.1", 1),
                self.rounded("half_life_in_days", "half-life of the novelty path, in days (about 3)", 2329,
                             half_life, "3", 0)]


class AppendixA5Validator(ExampleChecksValidator):
    """Appendix A.5: period 2 of the example in exact fractions (lines 6155 to 6210). data: ExactPeriodTwo."""

    name = "appendix A.5"

    @staticmethod
    def _matrix(rows):
        return [[Fraction(value) for value in row] for row in rows]

    def checks(self, exact):
        fraction, matrix = Fraction, self._matrix
        return [
            self.exact("predicted_cov_2", "P_{2|1}, equation (A.10)", 6155, exact.predicted_cov_2,
                       matrix([["3/20", "-1/20"], ["-1/20", "1/10"]])),
            self.exact("innovation_2", "v_2", "6157-6164", exact.innovation_2, [fraction("21/100"), fraction("1/20")]),
            self.exact("state_observation_cov_2", "P_{2|1} C'", 6169, exact.state_observation_cov_2,
                       matrix([["3/20", "1/10"], ["-1/20", "1/20"]])),
            self.exact("innovation_cov_2", "F_2", 6179, exact.innovation_cov_2,
                       matrix([["1/5", "1/10"], ["1/10", "1/5"]])),
            self.exact("innovation_inverse_2", "F_2^{-1} = (10/3) [2 -1; -1 2]", 6184, exact.innovation_inverse_2,
                       matrix([["20/3", "-10/3"], ["-10/3", "20/3"]])),
            self.exact("gain_2", "K_2, equation (A.11)", 6190, exact.gain_2,
                       matrix([["2/3", "1/6"], ["-1/2", "1/2"]])),
            self.rounded("filtered_level_2", "filtered level of period 2", 6195, exact.filtered_state_2[0],
                         "10.258", 3),
            self.rounded("filtered_effect_2", "filtered effect of period 2", 6196, exact.filtered_state_2[1],
                         "0.35", 2),
            self.exact("filtered_cov_2", "P_{2|2}, equation (A.12)", 6210, exact.filtered_cov_2,
                       matrix([["1/30", "-1/40"], ["-1/40", "1/20"]]))]
