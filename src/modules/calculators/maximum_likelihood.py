"""Maximum likelihood of the five hyperparameters of the model with a varying effect (Section 3.6).

Hyperparameters: standard deviations of the level, slope and seasonality shocks, persistence phi and standard
deviation of the effect shock. The maximization uses L-BFGS-B on the log of the deviations and the logit of phi.

There are two routines that maximize the same likelihood through different numerical paths:
- estimate: numerical gradient of the optimizer itself (used by the comparison with 1.96);
- estimate_with_batched_gradient: value and forward-difference gradient computed in one batch of the filter
  (used by the algorithm with simulated constraints).
"""
from dataclasses import dataclass

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit, logit

from src.modules.calculators.kalman_filter import KalmanFilter
from src.modules.calculators.state_space import LocalTrendSeasonalModel


@dataclass(frozen=True)
class MleConfig:
    start_baseline_sds: tuple        # starting point of the three baseline deviations
    start_phi: float                 # starting point of the persistence
    start_effect_shock_sd: float     # starting point of the deviation of the effect shock
    log_sd_bounds: tuple             # bounds of the log of each standard deviation
    logit_phi_bounds: tuple          # bounds of the logit of the persistence
    skipped_periods: int             # initial periods left out of the likelihood
    initial_variance: float          # initial variance of the states in the likelihood
    gradient_step: float             # step of the finite differences
    seasonal_period: int


class VaryingEffectMLE:
    def __init__(self, config):
        self.config = config

    def _start_and_bounds(self):
        config = self.config
        start = np.r_[np.log(list(config.start_baseline_sds)), logit(config.start_phi),
                      np.log(config.start_effect_shock_sd)]
        bounds = [tuple(config.log_sd_bounds)] * 3 + [tuple(config.logit_phi_bounds), tuple(config.log_sd_bounds)]
        return start, bounds

    def _system(self, vector):
        """System with a varying effect for the vector (log of three deviations, logit of phi, log of shock sd)."""
        return LocalTrendSeasonalModel.build(
            "varying", with_graph=False, phi=expit(vector[3]), baseline_sds=tuple(np.exp(vector[:3])),
            effect_shock_sd=np.exp(vector[4]), seasonal_period=self.config.seasonal_period)

    def estimate(self, observations, observation_covs):
        """Estimate the five hyperparameters of one series with the numerical gradient of the optimizer.

        Returns the estimated system, whether the optimizer reported convergence, phi and the shock deviation.
        """
        config = self.config
        start, bounds = self._start_and_bounds()

        def negative_log_likelihood(vector):
            kalman = KalmanFilter(self._system(vector), config.initial_variance)
            return -kalman.filter(observations, observation_covs, config.skipped_periods)[2]

        result = minimize(negative_log_likelihood, start, method="L-BFGS-B", bounds=bounds,
                          options={"eps": config.gradient_step})
        phi = float(expit(result.x[3]))
        effect_shock_sd = float(np.exp(result.x[4]))
        system = LocalTrendSeasonalModel.build(
            "varying", with_graph=False, phi=phi, baseline_sds=tuple(np.exp(result.x[:3])),
            effect_shock_sd=effect_shock_sd, seasonal_period=config.seasonal_period)
        return system, bool(result.success), phi, effect_shock_sd

    def estimate_with_batched_gradient(self, observations, observation_covs):
        """Estimate the five hyperparameters of one series; value and gradient in a single batch of the filter.

        The gradient is approximated by forward differences, evaluating the six systems (point and five
        shifts) at once. Returns the estimated system and the convergence flag.
        """
        config = self.config
        start, bounds = self._start_and_bounds()
        step = config.gradient_step

        def value_and_gradient(vector):
            vectors = np.vstack([vector, vector + step * np.eye(5)])
            systems = [self._system(v) for v in vectors]
            transitions = np.stack([s.transition for s in systems])
            shock_covs = np.stack([s.shock_cov for s in systems])
            kalman = KalmanFilter(systems[0], config.initial_variance)
            values = -kalman.filter_batch(observations, observation_covs, config.skipped_periods,
                                          transition=transitions, shock_cov=shock_covs)[2]
            return values[0], (values[1:] - values[0]) / step

        result = minimize(value_and_gradient, start, jac=True, method="L-BFGS-B", bounds=bounds)
        system = LocalTrendSeasonalModel.build(
            "varying", with_graph=False, phi=float(expit(result.x[3])), baseline_sds=tuple(np.exp(result.x[:3])),
            effect_shock_sd=float(np.exp(result.x[4])), seasonal_period=config.seasonal_period)
        return system, bool(result.success)
