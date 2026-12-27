"""Analyses applied to each simulated replica: Z statistic of the filter, difference in means, regressions."""
import numpy as np

from src.modules.calculators.kalman_filter import KalmanFilter


class FilterAnalysis:
    """Test of a target effect from the filtered state of a system."""

    def __init__(self, system, initial_variance):
        self.system = system
        self.kalman = KalmanFilter(system, initial_variance)

    def estimate_and_variance(self, observations, observation_covs, target):
        """Filtered estimate of the target at the last period and its filtered variance (l'a and l'P l)."""
        state, state_cov, _ = self.kalman.filter(observations, observation_covs)
        vector = self.system.targets[target]
        return vector @ state, vector @ state_cov @ vector

    def rejects(self, observations, observation_covs, target, critical_value):
        """True if |Z| > critical_value, with Z = l'a / sqrt(l'P l). Equations (3.1) and (3.2)."""
        estimate, variance = self.estimate_and_variance(observations, observation_covs, target)
        return abs(estimate) / np.sqrt(variance) > critical_value

    def z_batch(self, observations, observation_covs, target):
        """Z statistic (equation (3.1)) of each series of a batch."""
        state, state_cov, _ = self.kalman.filter_batch(observations, observation_covs)
        vector = self.system.targets[target]
        return (state @ vector) / np.sqrt(np.einsum("i,bij,j->b", vector, state_cov, vector))


class DifferenceInMeans:
    @staticmethod
    def rejects(n_control, n_treatment, control_mean, treatment_mean, control_var, treatment_var, critical_value):
        """Difference in means that pools the units of all periods, with the pooled residual variance.

        Comparison analysis of Section 3.6: the sum of squares of each group is rebuilt from the means and the
        sample variances of each period.
        """
        total_control, total_treatment = n_control.sum(), n_treatment.sum()
        overall_control = (n_control * control_mean).sum() / total_control
        overall_treatment = (n_treatment * treatment_mean).sum() / total_treatment
        sum_of_squares = (((n_control - 1) * control_var
                           + n_control * (control_mean - overall_control) ** 2).sum()
                          + ((n_treatment - 1) * treatment_var
                             + n_treatment * (treatment_mean - overall_treatment) ** 2).sum())
        standard_error = np.sqrt(sum_of_squares / (total_control + total_treatment - 2)
                                 * (1 / total_control + 1 / total_treatment))
        return abs(overall_treatment - overall_control) / standard_error > critical_value


class PeriodRegression:
    """Regression of each period on (1, W, exposure) (Section 3.4)."""

    @staticmethod
    def regressors(treatment, candidate_exposure):
        """Regressors (1, W, exposure) of each unit: (n_periods, n, 3)."""
        return np.stack([np.ones_like(treatment), treatment, candidate_exposure], axis=2)

    @staticmethod
    def fit(regressors, metric):
        """Solve the normal system of each period.

        Returns coefficients (n_periods, 3) and the list of H_t = s2_t inv(X_t'X_t), with the residual variance
        of n - 3 degrees of freedom (Section 3.6).
        """
        n = metric.shape[1]
        xx = np.einsum("tni,tnj->tij", regressors, regressors)
        coefficients = np.linalg.solve(xx, np.einsum("tni,tn->ti", regressors, metric)[..., None])[..., 0]
        residuals = metric - np.einsum("tni,ti->tn", regressors, coefficients)
        residual_var = (residuals ** 2).sum(1) / (n - 3)
        covs = [residual_var[t] * np.linalg.inv(xx[t]) for t in range(metric.shape[0])]
        return coefficients, covs

    @staticmethod
    def inverse_xx(regressors):
        """inv(X_t'X_t) of each period, computed once per candidate graph."""
        return np.linalg.inv(np.einsum("tni,tnj->tij", regressors, regressors))

    @staticmethod
    def fit_with_inverse(regressors, inverse, metric):
        """Regression of each period using inv(X'X) already computed (numerical path of the constraints).

        Returns coefficients (n_periods, 3) and covariances (n_periods, 3, 3).
        """
        n = metric.shape[1]
        coefficients = np.einsum("tij,tnj,tn->ti", inverse, regressors, metric)
        residual_var = ((metric - np.einsum("tni,ti->tn", regressors, coefficients)) ** 2).sum(1) / (n - 3)
        return coefficients, residual_var[:, None, None] * inverse
