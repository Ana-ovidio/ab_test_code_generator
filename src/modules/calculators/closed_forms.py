"""Closed-form expressions of Chapter 3 and Appendix B. Each method cites the equation it implements."""
import math

import numpy as np

from src.modules.calculators.power import ZTest


class ClosedForms:
    @staticmethod
    def required_total(delta, error_variance, treated_fraction, alpha, power):
        """Total of units N = q^2 sigma^2 / [pi (1-pi) delta^2]. Equations (3.5) and (3.9).

        error_variance: sigma_eps^2 (state space, equation (3.9)) or sigma_tot^2 = sigma_eps^2 + s_b^2
        (difference in means, equation (3.5)).
        """
        return (ZTest.quantile_sum(alpha, power) ** 2 * error_variance
                / (treated_fraction * (1 - treated_fraction) * delta ** 2))

    @staticmethod
    def per_group_rule_of_16(alpha, power):
        """Coefficient 2 q^2 of sigma^2/delta^2 per group, with pi = 1/2 (text after equation (3.5): 15.7)."""
        return 2 * ZTest.quantile_sum(alpha, power) ** 2

    @staticmethod
    def variance_floor(shock_sd, phi, n_periods):
        """Floor of the variance of the long-run effect: sigma_xi^2 / [(T-1)(1-phi)^2]. Equation (3.11)."""
        return shock_sd ** 2 / ((n_periods - 1) * (1 - phi) ** 2)

    @staticmethod
    def duration_bound(delta, shock_sd, phi, alpha, power):
        """Right side of equation (3.12): feasible only if T - 1 > q^2 sigma_xi^2 / [(1-phi)^2 delta^2]."""
        return ZTest.quantile_sum(alpha, power) ** 2 * shock_sd ** 2 / ((1 - phi) ** 2 * delta ** 2)

    @staticmethod
    def asymptotic_variance(n, n_periods, error_sd, treated_fraction, shock_sd, phi):
        """Large-T approximation: (1/T) [sigma_xi^2/(1-phi)^2 + sigma_eps^2/(pi (1-pi) n)]. Equation (3.13)."""
        return (shock_sd ** 2 / (1 - phi) ** 2
                + error_sd ** 2 / (treated_fraction * (1 - treated_fraction) * n)) / n_periods

    @staticmethod
    def relaxed_solution(delta, error_sd, treated_fraction, shock_sd, phi, unit_cost, period_cost, alpha, power):
        """Solution of the relaxed problem with the asymptotic variance. Equations (3.16) and (B.6).

        With A = sigma_xi^2/(1-phi)^2, B = sigma_eps^2/[pi (1-pi)] and V0 = (delta/q)^2 (Appendix B.5):
        T = (A + sqrt(A B c_u/c_d))/V0, N = (B + sqrt(A B c_d/c_u))/V0 and n = N/T = sqrt(c_d B/(c_u A)).
        Returns (n, T, N).
        """
        a = shock_sd ** 2 / (1 - phi) ** 2
        b = error_sd ** 2 / (treated_fraction * (1 - treated_fraction))
        v0 = (delta / ZTest.quantile_sum(alpha, power)) ** 2
        duration = (a + math.sqrt(a * b * unit_cost / period_cost)) / v0
        total = (b + math.sqrt(a * b * period_cost / unit_cost)) / v0
        n = math.sqrt(period_cost * b / (unit_cost * a))
        return n, duration, total

    @staticmethod
    def harmonic_mean(effective_neighbors):
        """Harmonic mean of the effective number of neighbors: n / sum_i (1/N_ef_i). Equation (3.20)."""
        effective_neighbors = np.asarray(effective_neighbors, dtype=float)
        return len(effective_neighbors) / np.sum(1.0 / effective_neighbors)

    @staticmethod
    def total_with_graph(total_without_interference, effective_neighbors):
        """Total of unit-periods with a known graph: N* (1 + N_ef). Equation (3.21)."""
        return total_without_interference * (1 + effective_neighbors)

    @classmethod
    def duration_with_regions(cls, delta, error_sd, treated_fraction, regions, alpha, power, worst_case_factor=1.0):
        """Duration required with r regions (or candidate blocks) per period.

        T >= q^2 sigma_eps^2 / [pi (1-pi) r f_min^2 delta^2]. Equation (3.22) (f_min = 1, known graph) and
        equation (3.25) (candidate graph, Proposition 3.5.1).
        """
        return (cls.required_total(delta, error_sd ** 2, treated_fraction, alpha, power)
                / (regions * worst_case_factor ** 2))

    @staticmethod
    def in_whole_weeks(duration, seasonal_period):
        """Round the duration up: (whole periods, smallest multiple of seasonal_period that covers them)."""
        periods = math.ceil(duration)
        return periods, seasonal_period * math.ceil(periods / seasonal_period)

    @staticmethod
    def contrast_and_mean_matrix(treated_fraction):
        """Matrix that maps (control mean, treatment mean) to (contrast, period mean) (Appendix B.1)."""
        return np.array([[-1.0, 1.0], [1.0 - treated_fraction, treated_fraction]])

    @classmethod
    def contrast_and_mean_cov(cls, error_sd, treated_fraction, n):
        """Covariance of (e_t, u_t), the errors of the contrast and of the period mean. Equation (B.1)."""
        matrix = cls.contrast_and_mean_matrix(treated_fraction)
        means_cov = error_sd ** 2 * np.diag([1.0 / ((1 - treated_fraction) * n), 1.0 / (treated_fraction * n)])
        return matrix @ means_cov @ matrix.T
