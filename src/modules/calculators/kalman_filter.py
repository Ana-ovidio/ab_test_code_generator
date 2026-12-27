"""Kalman filter (one series and batched), likelihood and covariance recursion.

The update uses the Joseph form, stable with the large initial variance that approximates the diffuse
initialization; the prediction only happens between periods (not after the last one).
"""
import logging

import numpy as np

# Value returned as log-likelihood when the determinant of the innovation covariance is not finite or not
# positive. It only makes the optimizer reject the point.
INVALID_LOG_LIKELIHOOD = -1e10

_logger = logging.getLogger(__name__)


class KalmanFilter:
    """Kalman filter of one state space system with a given initial variance for every state."""

    def __init__(self, system, initial_variance):
        self.system = system
        self.initial_variance = initial_variance

    def final_covariance(self, observation_cov, n_periods):
        """Filtered covariance of the states at the last period, P_{T|T}, without using the observations.

        Covariance recursion of equations (1.49), the basis of equation (3.7).
        observation_cov: a fixed matrix H or a list (or tuple) with one matrix H_t per period.
        """
        system = self.system
        transition, shock_cov, observation = system.transition, system.shock_cov, system.observation
        identity = np.eye(system.dimension)
        state_cov = np.eye(system.dimension) * self.initial_variance
        for t in range(n_periods):
            obs_cov = observation_cov[t] if isinstance(observation_cov, (list, tuple)) else observation_cov
            innovation_cov = observation @ state_cov @ observation.T + obs_cov
            gain = state_cov @ observation.T @ np.linalg.inv(innovation_cov)
            factor = identity - gain @ observation
            state_cov = factor @ state_cov @ factor.T + gain @ obs_cov @ gain.T      # Joseph form
            state_cov = (state_cov + state_cov.T) / 2
            if t < n_periods - 1:
                state_cov = transition @ state_cov @ transition.T + shock_cov
        return state_cov

    def filter(self, observations, observation_covs, skipped_periods=0):
        """Filter one series; return final filtered state, its covariance and the log-likelihood.

        observations: (n_periods, p); observation_covs: sequence of n_periods matrices (p, p).
        skipped_periods: initial periods left out of the likelihood sum.
        """
        system = self.system
        transition, shock_cov, observation = system.transition, system.shock_cov, system.observation
        identity = np.eye(system.dimension)
        state = np.zeros(system.dimension)
        state_cov = np.eye(system.dimension) * self.initial_variance
        log_likelihood = 0.0
        n_periods = len(observations)
        for t in range(n_periods):
            innovation = observations[t] - observation @ state
            innovation_cov = observation @ state_cov @ observation.T + observation_covs[t]
            inverse = np.linalg.inv(innovation_cov)
            gain = state_cov @ observation.T @ inverse
            state = state + gain @ innovation
            factor = identity - gain @ observation
            state_cov = factor @ state_cov @ factor.T + gain @ observation_covs[t] @ gain.T      # Joseph form
            state_cov = (state_cov + state_cov.T) / 2
            if t >= skipped_periods:
                determinant = np.linalg.det(innovation_cov)
                if not np.isfinite(determinant) or determinant <= 0:
                    _logger.debug("invalid determinant of the innovation covariance at period %d", t)
                    return state, state_cov, INVALID_LOG_LIKELIHOOD
                log_likelihood -= 0.5 * (np.log(determinant) + innovation @ inverse @ innovation)
            if t < n_periods - 1:
                state = transition @ state
                state_cov = transition @ state_cov @ transition.T + shock_cov
        return state, state_cov, log_likelihood

    def filter_batch(self, observations, observation_covs, skipped_periods=0, transition=None, shock_cov=None):
        """Filter a batch of B series (or of B systems with the same series).

        observations: (T, p) or (B, T, p); observation_covs: (T, p, p) or (B, T, p, p).
        transition, shock_cov: optional (B, k, k) arrays that replace those of the system (one per batch item).
        Returns state (B, k), covariance (B, k, k) and log-likelihood (B,).
        """
        observation = self.system.observation
        transition = self.system.transition if transition is None else transition
        shock_cov = self.system.shock_cov if shock_cov is None else shock_cov
        dimension = observation.shape[1]
        n_batch = max(transition.shape[0] if transition.ndim == 3 else 1,
                      observations.shape[0] if observations.ndim == 3 else 1)
        n_periods = observations.shape[-2]
        state = np.zeros((n_batch, dimension))
        state_cov = np.broadcast_to(np.eye(dimension) * self.initial_variance, (n_batch, dimension, dimension)).copy()
        log_likelihood = np.zeros(n_batch)
        observation_t, identity = observation.T, np.eye(dimension)
        for t in range(n_periods):
            obs_t, obs_cov = observations[..., t, :], observation_covs[..., t, :, :]
            innovation = obs_t - state @ observation_t
            innovation_cov = observation @ state_cov @ observation_t + obs_cov
            inverse = np.linalg.inv(innovation_cov)
            gain = state_cov @ observation_t @ inverse
            state = state + (gain @ innovation[..., None])[..., 0]
            factor = identity - gain @ observation
            state_cov = (factor @ state_cov @ np.swapaxes(factor, 1, 2)
                         + gain @ obs_cov @ np.swapaxes(gain, 1, 2))      # Joseph form
            state_cov = (state_cov + np.swapaxes(state_cov, 1, 2)) / 2
            if t >= skipped_periods:
                determinant = np.linalg.det(innovation_cov)
                invalid = ~np.isfinite(determinant) | (determinant <= 0)
                log_likelihood -= 0.5 * (np.log(np.where(invalid, 1.0, determinant))
                                         + np.einsum("bi,bij,bj->b", innovation, inverse, innovation))
                if invalid.any():
                    _logger.debug("invalid determinant in %d series of the batch at period %d",
                                  int(invalid.sum()), t)
                log_likelihood[invalid] = INVALID_LOG_LIKELIHOOD
            if t < n_periods - 1:
                state = (transition @ state[..., None])[..., 0]
                state_cov = transition @ state_cov @ np.swapaxes(transition, -1, -2) + shock_cov
        return state, state_cov, log_likelihood
