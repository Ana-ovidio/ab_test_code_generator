"""Data generating mechanism of Section 2.5.2 (six scenarios).

The order of the draws of the original program is preserved: stochastic baseline (each day, first the slope
shock, then the level shock), novelty trajectory and, each day, number of units (Poisson), assignment
(binomial) and errors (normal).
"""
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Cells:
    """Statistics by day and group (columns: control, treatment), sufficient for every estimator.

    n: number of units; mean: mean of the metric; sum_of_squares: sum of squares around the cell mean.
    Shapes (n_days, 2).
    """

    n: np.ndarray
    mean: np.ndarray
    sum_of_squares: np.ndarray

    def up_to(self, day):
        """Cells of days 1 to `day` (the data available at the end of that day)."""
        return Cells(self.n[:day], self.mean[:day], self.sum_of_squares[:day])


@dataclass(frozen=True)
class Realization:
    """One realization of the experiment: cells, effect trajectory and, if asked, the units of each day."""

    cells: Cells
    effect: np.ndarray
    units: tuple | None = None          # per day, (assignment, metric); only with keep_units=True


class ExperimentGenerator:
    """Generates one experiment of a scenario. settings: Generator (src/configs/chapter_2.toml [generator])."""

    def __init__(self, settings):
        self.settings = settings

    def effect_trajectory(self, shape, rng):
        """Trajectory tau_t of the scenario.

        "C": constant at tau_bar. "Q": linear decline, tau_bar + amplitude * max(0, 1 - (t - 1)/duration). "N":
        novelty, tau_bar + d_t, with d_1 given and d_{t+1} = phi d_t + xi_t, the mean reversion of equation
        (2.35) written in the deviation (equation (2.37)). Only the novelty consumes the generator
        (n_days - 1 normals).
        """
        cfg = self.settings
        days = np.arange(cfg.n_days)
        if shape == "C":
            return np.full(cfg.n_days, cfg.long_run_effect)
        if shape == "Q":
            return cfg.long_run_effect + cfg.decline_amplitude * np.clip(1 - days / cfg.decline_duration, 0, None)
        deviation = np.empty(cfg.n_days)
        deviation[0] = cfg.novelty_initial_deviation
        for k in range(1, cfg.n_days):
            deviation[k] = cfg.novelty_persistence * deviation[k - 1] + rng.normal(0, cfg.novelty_shock_sd)
        return cfg.long_run_effect + deviation

    def baseline(self, kind, rng):
        """Level mu_t of the baseline.

        "D": deterministic, mu_t = initial level + slope (t - 1). "E": local linear trend of equations (2.18)
        and (2.19), mu_{t+1} = mu_t + nu_t + eta_t and nu_{t+1} = nu_t + zeta_t; each day zeta is drawn first,
        then eta.
        """
        cfg = self.settings
        if kind == "D":
            return cfg.initial_level + cfg.initial_slope * np.arange(cfg.n_days)
        level, slope = np.empty(cfg.n_days), np.empty(cfg.n_days)
        level[0], slope[0] = cfg.initial_level, cfg.initial_slope
        for k in range(1, cfg.n_days):
            slope[k] = slope[k - 1] + rng.normal(0, cfg.slope_shock_sd)
            level[k] = level[k - 1] + slope[k - 1] + rng.normal(0, cfg.level_shock_sd)
        return level

    def seasonality(self):
        """Weekly pattern gamma_t repeated along the days; day 1 is a Monday."""
        pattern = np.array(self.settings.weekly_pattern)
        return pattern[np.arange(self.settings.n_days) % len(pattern)]

    def mean_units_per_day(self):
        """Poisson mean of each day: the base mean, multiplied by the factor from Friday to Sunday."""
        cfg = self.settings
        weekday = np.arange(cfg.n_days) % len(cfg.weekly_pattern) + 1          # 1 = Monday
        with_factor = np.isin(weekday, cfg.weekdays_with_factor)
        return [cfg.mean_units * (cfg.friday_to_sunday_factor if has else 1.0) for has in with_factor]

    def simulate(self, seed, baseline, shape, keep_units=False):
        """One realization of the n_days of the experiment, by equation (2.61): Y = mu_t + gamma_t + tau_t W + error.

        seed: seed of the replica (5000 + r). baseline: "D" or "E"; shape: "C", "N" or "Q". Returns the
        statistics by day and group and tau_t; with keep_units=True, also the units (the order of the draws
        does not change).
        """
        cfg = self.settings
        rng = np.random.default_rng(seed)
        level = self.baseline(baseline, rng)
        effect = self.effect_trajectory(shape, rng)
        seasonal = self.seasonality()
        unit_means = self.mean_units_per_day()
        n, mean, sum_of_squares = (np.zeros((cfg.n_days, 2)) for _ in range(3))
        units = []
        for k in range(cfg.n_days):
            n_units = rng.poisson(unit_means[k])
            assignment = rng.binomial(1, cfg.treatment_probability, n_units)
            metric = level[k] + seasonal[k] + effect[k] * assignment + rng.normal(0, cfg.error_sd, n_units)
            for group in (0, 1):
                values = metric[assignment == group]
                n[k, group] = len(values)
                mean[k, group] = values.mean()
                sum_of_squares[k, group] = ((values - values.mean()) ** 2).sum()
            if keep_units:
                units.append((assignment, metric))
        return Realization(Cells(n, mean, sum_of_squares), effect, tuple(units) if keep_units else None)
