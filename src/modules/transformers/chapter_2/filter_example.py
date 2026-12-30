"""Numerical example of the Kalman filter (Section 2.3.5 and Appendices A.5 and A.6): data, filter, check of
period 2 in exact fractions, interval of the last period and the two demonstrations the text comments."""
import math
from dataclasses import asdict, dataclass
from fractions import Fraction

import numpy as np

from src.modules.calculators.reduced_model_filter import (ExactFractions, ExactPeriodTwo, FilterTrajectory,
                                                          ReducedModelFilter)
from src.utils.base_transformer import BaseTransformer
from src.utils.seeds import SeedFactory

# Tolerances of the seven identity checks of process_data (those of numpy.allclose by default, written here so
# that the check does not depend on the library default). They only decide whether the step is interrupted.
IDENTITY_RELATIVE_TOLERANCE = 1e-5
IDENTITY_ABSOLUTE_TOLERANCE = 1e-8


@dataclass(frozen=True)
class VaryingSizes:
    """Demonstration with the number of units varying between periods (ctx:1900-1902)."""

    sizes: list
    filtered_effect: float
    simple_mean_of_contrasts: float
    weighted_mean_of_contrasts: float


@dataclass(frozen=True)
class PreviousPeriods:
    """Demonstration with periods before the test (ctx:1902-1904)."""

    filtered_effect: float
    mean_of_contrasts_in_experiment: float
    filter_variance: float
    variance_without_previous_periods: float
    effect_gain_rows_before: list


@dataclass(frozen=True)
class FilterExampleResults:
    """Everything the example produces (Tables 2.2 and 2.3, Figures 2.2 and 2.3, Appendix A.5)."""

    level: np.ndarray
    means: np.ndarray
    contrasts: np.ndarray
    trajectory: FilterTrajectory
    period_1_gain_with_finite_variance: np.ndarray
    period_1_state_with_finite_variance: np.ndarray
    exact_period_2: ExactPeriodTwo
    final_effect: float
    interval_half_width: float
    varying_sizes: VaryingSizes
    previous_periods: PreviousPeriods


class FilterExampleTransformer(BaseTransformer):
    """cfg in every method: FilterExample (section [filter_example] of the configuration)."""

    @staticmethod
    def generate_data(cfg, seed=None):
        """Data of the example (Table 2.2): returns (rounded level, means of control and treatment).

        Order of the draws: n_periods - 1 level shocks (the first period has no shock), then the n_periods x 2
        matrix of errors of the means. Means and level rounded to two places; the filter receives the rounded
        means. seed: if omitted, that of the configuration.
        """
        generator = SeedFactory.generator(cfg.seed if seed is None else seed)
        shocks = generator.normal(0, np.sqrt(cfg.level_shock_variance), cfg.n_periods - 1)
        level = cfg.initial_level + np.concatenate([[0.0], np.cumsum(shocks)])
        errors = generator.normal(0, np.sqrt(cfg.mean_variance), (cfg.n_periods, 2))
        control_mean = np.round(level + errors[:, 0], cfg.rounding_places)
        treatment_mean = np.round(level + cfg.effect + errors[:, 1], cfg.rounding_places)
        return np.round(level, cfg.rounding_places), np.c_[control_mean, treatment_mean]

    @staticmethod
    def constant_variances(cfg):
        """Diagonal of H in every period: sigma2_eps / n in the two groups (ctx:1810)."""
        return np.full((cfg.n_periods, 2), cfg.mean_variance)

    @staticmethod
    def last_period_interval(trajectory, quantile):
        """Filtered estimate of the effect in the last period and half-width of the interval (ctx:1887)."""
        return trajectory.filtered_state[-1, 1], quantile * np.sqrt(trajectory.filtered_cov[-1, 1, 1])

    @staticmethod
    def variance_fractions(cfg):
        """The two variances of the example as exact fractions: (variance of the mean, level shock variance).

        The values come from the configuration in floating point (2.25/45 and 0.10; ctx:1810) and are converted
        to the nearest fraction with denominator up to cfg.maximum_fraction_denominator: 1/20 and 1/10.
        """
        limit = cfg.maximum_fraction_denominator
        return (Fraction(cfg.mean_variance).limit_denominator(limit),
                Fraction(cfg.level_shock_variance).limit_denominator(limit))

    @staticmethod
    def varying_sizes(means, cfg):
        """Filter when the number of units varies between periods (ctx:1900-1902).

        Poisson sizes, with a minimum, drawn with their own seed; compares the filtered effect of the last
        period with the simple mean of the contrasts and with the mean weighted by the inverse variance of
        each contrast.
        """
        generator = SeedFactory.generator(cfg.group_sizes_seed)
        sizes = generator.poisson(cfg.group_sizes_mean, (cfg.n_periods, 2)).clip(cfg.minimum_group_size)
        variances = cfg.error_variance / sizes
        trajectory = ReducedModelFilter.filter(means, variances, cfg.level_shock_variance)
        contrasts = means[:, 1] - means[:, 0]
        weights = 1 / variances.sum(axis=1)
        return VaryingSizes(sizes=sizes.tolist(), filtered_effect=float(trajectory.filtered_state[-1, 1]),
                            simple_mean_of_contrasts=float(contrasts.mean()),
                            weighted_mean_of_contrasts=float((weights * contrasts).sum() / weights.sum()))

    @classmethod
    def previous_periods(cls, means, cfg):
        """Filter with periods before the test, in which no group is treated (ctx:1902-1904).

        The previous periods use the control means of another realization (seed + increment) in the two
        groups, with a small shift in the second; the treatment starts after them.
        """
        before = cfg.previous_periods
        _, other_means = cls.generate_data(cfg, cfg.seed + cfg.previous_periods_seed_increment)
        shifts = np.array([[0, shift] for shift in cfg.treatment_shifts_before])
        means_with_before = np.vstack([other_means[:before, [0, 0]] + shifts, means])
        variances = np.full((cfg.n_periods + before, 2), cfg.mean_variance)
        trajectory = ReducedModelFilter.filter(means_with_before, variances, cfg.level_shock_variance,
                                               initial_variance=cfg.initial_variance_with_previous_periods,
                                               previous_periods=before)
        contrasts = means[:, 1] - means[:, 0]
        return PreviousPeriods(
            filtered_effect=float(trajectory.filtered_state[-1, 1]),
            mean_of_contrasts_in_experiment=float(contrasts.mean()),
            filter_variance=float(trajectory.filtered_cov[-1, 1, 1]),
            variance_without_previous_periods=float(2 * cfg.mean_variance / cfg.n_periods),
            effect_gain_rows_before=trajectory.gain[:before, 1].tolist())

    def process_data(self, cfg):
        """Every quantity of the example. Checks the identities the text states: period 2 in exact fractions
        equals the filter, the mean of the contrasts of equation (2.33), P_tautau = 2 h / t and the effect row
        of the gain (-1/t; 1/t); an identity that does not hold interrupts the step.
        """
        level, means = self.generate_data(cfg)
        variances = self.constant_variances(cfg)
        trajectory = ReducedModelFilter.filter(means, variances, cfg.level_shock_variance)
        with_finite_variance = ReducedModelFilter.filter(means, variances, cfg.level_shock_variance,
                                                         initial_variance=cfg.check_initial_variance)
        exact = ExactFractions.period_two(means, *self.variance_fractions(cfg))
        contrasts = means[:, 1] - means[:, 0]
        periods = np.arange(1, cfg.n_periods + 1)
        filtered_effect = trajectory.filtered_state[:, 1]

        def matches(computed, expected):
            return bool(np.allclose(computed, expected, rtol=IDENTITY_RELATIVE_TOLERANCE,
                                    atol=IDENTITY_ABSOLUTE_TOLERANCE))

        identities = dict(
            period_2_gain=matches(np.array(exact.gain_2, float), trajectory.gain[1]),
            period_2_covariance=matches(np.array(exact.filtered_cov_2, float), trajectory.filtered_cov[1]),
            period_2_state=matches(np.array(exact.filtered_state_2, float), trajectory.filtered_state[1]),
            mean_of_contrasts=matches(filtered_effect, np.cumsum(contrasts) / periods),
            effect_variance=matches(trajectory.filtered_cov[:, 1, 1], 2 * cfg.mean_variance / periods),
            treatment_gain=matches(trajectory.gain[1:, 1, 1], 1 / periods[1:]),
            control_gain=matches(trajectory.gain[1:, 1, 0], -1 / periods[1:]))
        failures = [name for name, holds in identities.items() if not holds]
        if failures:
            raise AssertionError(f"identities of the filter example that do not hold: {failures}")
        final_effect, half_width = self.last_period_interval(trajectory, cfg.interval_quantile)
        return FilterExampleResults(
            level=level, means=means, contrasts=contrasts, trajectory=trajectory,
            period_1_gain_with_finite_variance=with_finite_variance.gain[0],
            period_1_state_with_finite_variance=with_finite_variance.filtered_state[0],
            exact_period_2=exact, final_effect=final_effect, interval_half_width=half_width,
            varying_sizes=self.varying_sizes(means, cfg), previous_periods=self.previous_periods(means, cfg))

    # ------------------------------------------------------------------ records for JSON
    @staticmethod
    def _matrix(values):
        """NumPy matrix -> lists; infinity (diffuse limit of period 1) -> text "inf", for valid JSON."""
        return [[("inf" if math.isinf(x) else float(x)) for x in row] for row in np.atleast_2d(values)]

    @staticmethod
    def exact_record(exact):
        """Period 2 in fractions, as text."""
        return {name: ExactFractions.as_text(getattr(exact, name)) for name in exact.__dataclass_fields__}

    @classmethod
    def as_record(cls, results):
        """Content written as JSON by the pipeline of Section 2.3."""
        trajectory = results.trajectory
        return dict(
            level=results.level.tolist(), means=results.means.tolist(), contrasts=results.contrasts.tolist(),
            filter={name: [cls._matrix(value) if np.ndim(value) == 2 else np.asarray(value).tolist()
                           for value in getattr(trajectory, name)] for name in trajectory.__dataclass_fields__},
            period_1_gain_with_finite_variance=cls._matrix(results.period_1_gain_with_finite_variance),
            period_1_state_with_finite_variance=results.period_1_state_with_finite_variance.tolist(),
            period_2_in_fractions=cls.exact_record(results.exact_period_2),
            final_effect=float(results.final_effect), interval_half_width=float(results.interval_half_width),
            varying_sizes=asdict(results.varying_sizes), previous_periods=asdict(results.previous_periods))
