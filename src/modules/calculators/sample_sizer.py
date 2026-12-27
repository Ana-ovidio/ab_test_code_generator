"""Sizing by the formulas: planned variance, bisection in n and enumeration in T (Sections 3.2 to 3.5).

Given the minimum detectable effect, the significance level and the power, returns the smallest number of
units per period (n) and of periods (n_periods, the T of the text) that satisfies the power constraint.
"""
from dataclasses import dataclass, replace

import numpy as np

from src.modules.calculators.kalman_filter import KalmanFilter
from src.modules.calculators.power import ZTest
from src.modules.calculators.state_space import LocalTrendSeasonalModel


@dataclass(frozen=True)
class PlannedModel:
    """Planning assumptions under which the variance of the target effect is computed.

    effect: "constant" or "varying" (equation (3.10)).
    target: "tau" (effect, or long-run effect), "direct", "spillover" or "global" (the last three need a graph).
    effective_neighbors: harmonic mean of the effective number of neighbors (equation (3.20)); None without graph.
    regions: number of regions per period; if given, effective_neighbors = n / regions - 1.
    """

    error_sd: float
    baseline_sds: tuple
    seasonal_period: int
    initial_variance: float
    treated_fraction: float
    effect: str = "constant"
    phi: float = 0.0
    effect_shock_sd: float = 0.0
    target: str = "tau"
    effective_neighbors: float | None = None
    regions: int | None = None

    @classmethod
    def from_parameters(cls, parameters, effect="constant", target="tau", regions=None):
        """PlannedModel with the planning values of the example of the chapter."""
        model, varying = parameters.model, parameters.varying_effect
        return cls(
            error_sd=model.error_sd, baseline_sds=model.baseline_sds, seasonal_period=model.seasonal_period,
            initial_variance=model.diffuse_initial_variance, treated_fraction=model.treated_fraction, effect=effect,
            phi=varying.phi if effect == "varying" else 0.0,
            effect_shock_sd=varying.shock_sd if effect == "varying" else 0.0, target=target, regions=regions)

    def with_changes(self, **fields):
        """Copy of the model with some fields replaced."""
        return replace(self, **fields)

    def system(self, with_graph):
        """State space system of the planning assumptions."""
        return LocalTrendSeasonalModel.build(
            self.effect, with_graph=with_graph, phi=self.phi, baseline_sds=self.baseline_sds,
            effect_shock_sd=self.effect_shock_sd, seasonal_period=self.seasonal_period)


@dataclass(frozen=True)
class SizingRow:
    """Result of one duration: smallest feasible n, total, cost, bisection iterations, power and MDE."""

    n_periods: int
    n: int | None
    feasible: bool
    total: int | None = None
    cost: float | None = None
    iterations: int | None = None
    power: float | None = None
    mde: float | None = None

    def as_record(self):
        """Dictionary written to the results files ("T" is the number of periods)."""
        if not self.feasible:
            return dict(T=self.n_periods, n=None, feasible=False)
        return dict(T=self.n_periods, n=self.n, feasible=True, total=self.total, cost=self.cost,
                    iterations=self.iterations, power=self.power, mde=self.mde)


class SampleSizer:
    """Sizing under one PlannedModel."""

    def __init__(self, model):
        self.model = model

    # ------------------------------------------------------------------ variance and power
    @staticmethod
    def planned_observation_cov(n, error_sd, treated_fraction, effective_neighbors=None):
        """Planned variance of the observations of a period with n units.

        Without a graph: H = sigma^2 diag(1/((1-pi) n), 1/(pi n)), with the planned counts n_0 = (1-pi) n and
        n_1 = pi n (text between equations (3.6) and (3.7)).
        With a graph: H = sigma^2 inv(E[X'X]), the expectation of X'X under assignment with probability pi
        (Section 3.4): Var(W) = pi (1-pi), Var(exposure) = pi (1-pi)/N_ef, zero covariance.
        """
        pi = treated_fraction
        if effective_neighbors is None:
            return error_sd ** 2 * np.diag([1.0 / ((1 - pi) * n), 1.0 / (pi * n)])
        expected_xx = n * np.array([[1.0, pi, pi],
                                    [pi, pi, pi ** 2],
                                    [pi, pi ** 2, pi ** 2 + pi * (1 - pi) / effective_neighbors]])
        return error_sd ** 2 * np.linalg.inv(expected_xx)

    def planned_variance(self, n, n_periods):
        """Planned variance of the target effect after n_periods. Equations (3.7) and (3.19).

        V(n, T) = l' P_{T|T} l, with P_{T|T} from the covariance recursion, which does not use the observations.
        With model.regions, the effective number of neighbors is n / regions - 1 (equal regions, equal weights).
        """
        model = self.model
        effective_neighbors = model.effective_neighbors
        if model.regions is not None:
            effective_neighbors = n / model.regions - 1.0
        system = model.system(with_graph=effective_neighbors is not None)
        observation_cov = self.planned_observation_cov(n, model.error_sd, model.treated_fraction, effective_neighbors)
        state_cov = KalmanFilter(system, model.initial_variance).final_covariance(observation_cov, n_periods)
        target = system.targets[model.target]
        return float(target @ state_cov @ target)

    def reaches_power(self, n, n_periods, delta, alpha, power, critical_value=None):
        """True if Power(n, T) >= power for the effect delta (constraint of problem (3.15))."""
        standardized_effect = delta / np.sqrt(self.planned_variance(n, n_periods))
        return ZTest.power(standardized_effect, alpha, critical_value) >= power

    # ------------------------------------------------------------------ search
    def minimum_n(self, n_periods, delta, n_min, n_max, alpha, power, step, critical_value=None):
        """Smallest n (on the grid of `step` from n_min) in [n_min, n_max] that reaches the power.

        Bisection on the condition Power(n, T) >= power, monotone in n (Proposition 3.3.1, item d).
        Returns (n, iterations), or (None, 0) if not even n_max reaches the power. The iterations do not count
        the two evaluations of the end points.
        """
        if not self.reaches_power(n_max, n_periods, delta, alpha, power, critical_value):
            return None, 0
        if self.reaches_power(n_min, n_periods, delta, alpha, power, critical_value):
            return n_min, 0
        lower, upper, iterations = n_min, n_max, 0
        while upper - lower > step:
            middle = lower + max(step, ((upper - lower) // (2 * step)) * step)
            iterations += 1
            if self.reaches_power(middle, n_periods, delta, alpha, power, critical_value):
                upper = middle
            else:
                lower = middle
        return upper, iterations

    def solve(self, delta, durations, n_min, n_max, alpha, power, step, unit_cost, period_cost, worst_case_factor):
        """Solve min c_u n T + c_d T subject to the power, by enumerating the durations. Problem (3.15).

        worst_case_factor: f_min = 1 - rho_max (1 - kappa_min), which reduces the detectable effect when the
        graph is only a candidate (Proposition 3.5.1); 1 when there is no candidate graph.
        Returns (rows, optimum): one SizingRow per duration and the one of smallest cost (ties: shortest
        duration), or None if no duration is feasible.
        """
        effective_delta = delta * worst_case_factor
        n_max = (n_max // step) * step
        rows = []
        for n_periods in durations:
            n, iterations = self.minimum_n(n_periods, effective_delta, n_min, n_max, alpha, power, step)
            if n is None:
                rows.append(SizingRow(n_periods=n_periods, n=None, feasible=False))
                continue
            variance = self.planned_variance(n, n_periods)
            rows.append(SizingRow(
                n_periods=n_periods, n=n, feasible=True, total=n * n_periods,
                cost=self.design_cost(n, n_periods, unit_cost, period_cost), iterations=iterations,
                power=float(ZTest.power(effective_delta / np.sqrt(variance), alpha)),
                mde=float(ZTest.quantile_sum(alpha, power) * np.sqrt(variance) / worst_case_factor)))
        feasible = [row for row in rows if row.feasible]
        optimum = min(feasible, key=lambda row: (row.cost, row.n_periods)) if feasible else None
        return rows, optimum

    # ------------------------------------------------------------------ closed pieces
    @staticmethod
    def design_cost(n, n_periods, unit_cost, period_cost):
        """Cost J(n, T) = c_u n T + c_d T. Equation (3.14)."""
        return unit_cost * n * n_periods + period_cost * n_periods

    @staticmethod
    def worst_case_factor(rho_max, kappa_min):
        """f_min = 1 - rho_max (1 - kappa_min). Proposition 3.5.1 (factor of equation (3.23) at the vertex)."""
        return 1.0 - rho_max * (1.0 - kappa_min)

    @staticmethod
    def nested_blocks_attenuation(candidate_block_size, region_size):
        """Attenuation factor kappa of a candidate in nested partitions, with equal weights within the block.

        kappa = (m_cand - 1)/(m - 1) if the candidate splits the regions; 1 if it merges them (Section 3.5 and
        Appendix B.7).
        """
        return min(1.0, (candidate_block_size - 1) / (region_size - 1))

    @staticmethod
    def global_variance_with_regions(error_sd, treated_fraction, regions, n_periods):
        """Approximate variance of the global effect with r equal regions: sigma^2 / [pi (1-pi) r T] (Section 3.4)."""
        return error_sd ** 2 / (treated_fraction * (1 - treated_fraction) * (regions * n_periods))

    @staticmethod
    def constant_effect_variance(error_variance, treated_fraction, total_units):
        """Variance of the constant effect: sigma^2 / [pi (1-pi) N]. Equation (3.8).

        error_variance: sigma_eps^2 (state space model) or the total variance sigma_tot^2 (difference in means,
        equation (3.5)).
        """
        return error_variance / (treated_fraction * (1 - treated_fraction) * total_units)
