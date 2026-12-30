"""Estimators without numerical optimization: simple linear, deterministic, M1, M2 and M2c.

All use the statistics by day and group of days 1 to `day` (Cells) and, by equation (2.23), are equivalent to
the same estimators computed with the units.
"""
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class LeastSquaresFit:
    """Least squares on the cells: coefficients, pseudo-inverse of X'NX, RSS and degrees of freedom."""

    coefficients: np.ndarray
    inverse: np.ndarray
    residual_sum_of_squares: float
    degrees_of_freedom: float


@dataclass(frozen=True)
class DecayFit:
    """Result of M2 or M2c: effect on the last day, long-run effect, variances and chosen phi."""

    effect: float
    variance: float
    long_run: float
    long_run_variance: float
    phi: float


def _assignment_column(assignment, _day_index, _n):
    return [assignment]


def _grid_criterion(fit_and_phi):
    """Smallest RSS; in a tie, the smallest phi."""
    return (fit_and_phi[0].residual_sum_of_squares, fit_and_phi[1])


class EffectEstimators:
    @staticmethod
    def least_squares_on_cells(cells, day, treatment_columns, seasonal_period):
        """Least squares on the means by cell of day and group, weighted by n.

        Equivalent to the regression by unit of equation (2.11) (aggregated form, equation (2.23)): columns
        [treatment columns, 1, day, seasonal_period - 1 weekday indicators], that is, Z = [1 t S] of equation
        (2.12). The solution uses the pseudo-inverse of X'NX, the minimum norm one when rank is missing;
        RSS = between-cells part + sum of squares within the cells; degrees of freedom = total units minus rank.
        treatment_columns: function (assignment, day_index, n) -> list of columns.
        """
        window = cells.up_to(day)
        n, mean, sum_of_squares = window.n.ravel(), window.mean.ravel(), window.sum_of_squares.ravel()
        day_index = np.repeat(np.arange(day), 2)
        assignment = np.tile([0.0, 1.0], day)
        design = np.column_stack(treatment_columns(assignment, day_index, n)
                                 + [np.ones(2 * day), day_index + 1.0,
                                    np.eye(seasonal_period)[day_index % seasonal_period][:, 1:]])
        product = design.T @ (n[:, None] * design)
        inverse = np.linalg.pinv(product)
        coefficients = inverse @ (design.T @ (n * mean))
        residual_sum_of_squares = (n * (mean - design @ coefficients) ** 2).sum() + sum_of_squares.sum()
        return LeastSquaresFit(coefficients, inverse, residual_sum_of_squares,
                               n.sum() - np.linalg.matrix_rank(product))

    @staticmethod
    def simple_linear(cells, day):
        """Difference in means with the units of days 1 to `day`; returns (effect, estimated variance).

        Implements equations (2.5) and (2.10), with sigma^2 = RSS/(N - 2).
        """
        window = cells.up_to(day)
        n, mean, sum_of_squares = window.n, window.mean, window.sum_of_squares
        n_per_group = n.sum(0)
        mean_per_group = (n * mean).sum(0) / n_per_group
        residual_variance = ((sum_of_squares.sum() + (n * (mean - mean_per_group) ** 2).sum())
                             / (n_per_group.sum() - 2))
        return mean_per_group[1] - mean_per_group[0], residual_variance * (1 / n_per_group).sum()

    @classmethod
    def deterministic(cls, cells, day, seasonal_period):
        """Deterministic trend and seasonality with constant tau; returns (effect, estimated variance).

        Coefficient of W in regression (2.11), equal to equation (2.14), and variance sigma^2 [(X'X)^+]_{WW},
        which with full rank is that of equations (2.15) and (2.16).
        """
        fit = cls.least_squares_on_cells(cells, day, _assignment_column, seasonal_period)
        return (fit.coefficients[0],
                fit.residual_sum_of_squares / fit.degrees_of_freedom * fit.inverse[0, 0])

    @staticmethod
    def effect_by_period(cells, day):
        """M1: contrast of day `day`; returns (effect, estimated variance).

        Implements equations (2.43) and (2.44), with sigma^2 pooled over every cell of days 1 to `day`, with
        N - 2 day degrees of freedom.
        """
        window = cells.up_to(day)
        n, mean, sum_of_squares = window.n, window.mean, window.sum_of_squares
        residual_variance = sum_of_squares.sum() / (n.sum() - 2 * day)
        return mean[day - 1, 1] - mean[day - 1, 0], residual_variance * (1 / n[day - 1]).sum()

    @staticmethod
    def _decay_columns(phi, center):
        """Columns W and W phi^Delta of equation (2.45); in M2c, W is replaced by W - p_t in both."""

        def columns(assignment, day_index, n):
            if center:
                per_day = n.reshape(-1, 2)
                treated_proportion = per_day[:, 1] / per_day.sum(1)
                assignment = assignment - treated_proportion[day_index]
            return [assignment, assignment * phi ** day_index]

        return columns

    @classmethod
    def exponential_decay(cls, cells, day, center, phi_grid, seasonal_period):
        """M2 (center=False) and M2c (center=True): exponential decay of equation (2.45).

        phi is chosen by profiled least squares on the grid. The estimate of the effect on day `day` is
        tau_bar + d_{t0} phi^(day - 1), with variance sigma^2 lam' A^+ lam, conditional on phi; tau_bar is the
        coefficient of W, with variance sigma^2 [A^+]_{00}.
        """
        fits = [(cls.least_squares_on_cells(cells, day, cls._decay_columns(phi, center), seasonal_period), phi)
                for phi in phi_grid]
        fit, phi = min(fits, key=_grid_criterion)
        combination = np.zeros(len(fit.coefficients))
        combination[0], combination[1] = 1.0, phi ** (day - 1)
        residual_variance = fit.residual_sum_of_squares / fit.degrees_of_freedom
        return DecayFit(
            effect=combination @ fit.coefficients, variance=residual_variance * combination @ fit.inverse @ combination,
            long_run=fit.coefficients[0], long_run_variance=residual_variance * fit.inverse[0, 0], phi=phi)
