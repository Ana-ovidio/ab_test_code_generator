"""Quantiles, power of the two-sided z test and minimum detectable effect (Section 3.1)."""
import numpy as np
from scipy.stats import norm


class ZTest:
    @staticmethod
    def quantile_sum(alpha, power):
        """Sum of quantiles q = z_{1-alpha/2} + z_{power}. Equation (3.4)."""
        return norm.ppf(1 - alpha / 2) + norm.ppf(power)

    @staticmethod
    def power(standardized_effect, alpha, critical_value=None):
        """Power of the two-sided z test. Equation (3.3).

        standardized_effect: effect divided by its standard error (theta).
        critical_value: if omitted, the normal quantile z_{1-alpha/2} (equation (3.2)); in Subsection 3.3.1 it
        is the calibrated critical value c.
        """
        if critical_value is None:
            critical_value = norm.ppf(1 - alpha / 2)
        return norm.cdf(standardized_effect - critical_value) + norm.cdf(-standardized_effect - critical_value)

    @classmethod
    def minimum_detectable_effect(cls, variance, alpha, power):
        """Minimum detectable effect q * sqrt(V). Definition 3.1.1 through equation (3.4)."""
        return cls.quantile_sum(alpha, power) * np.sqrt(variance)

    @classmethod
    def neglected_term(cls, alpha, power):
        """Second term of equation (3.3) at theta = q: Phi(-q - z_{1-alpha/2})."""
        return norm.cdf(-cls.quantile_sum(alpha, power) - norm.ppf(1 - alpha / 2))
