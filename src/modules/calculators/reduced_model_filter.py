"""Kalman filter of the reduced model of the numerical example (Section 2.3.5 and Appendices A.5 and A.6).

Reduced model of equation (2.30): state (mu_t, tau), level as a random walk, no slope and no seasonality,
constant tau, aggregated by group (equations (2.24)-(2.25)).
"""
from dataclasses import dataclass
from fractions import Fraction

import numpy as np

# Matrices of the reduced model, equation (2.30).
OBSERVATION = np.array([[1.0, 0.0], [1.0, 1.0]])
TRANSITION = np.eye(2)
SHOCK_DIRECTION = np.array([[1.0], [0.0]])


@dataclass(frozen=True)
class FilterTrajectory:
    """Quantities of the filter in each period (first dimension: period)."""

    predicted_state: np.ndarray
    predicted_cov: np.ndarray
    innovation: np.ndarray
    innovation_cov: np.ndarray
    gain: np.ndarray
    filtered_state: np.ndarray
    filtered_cov: np.ndarray
    observation: np.ndarray


@dataclass(frozen=True)
class ExactPeriodTwo:
    """Computations of period 2 in exact fractions (Appendix A.5). Matrices as lists of lists of Fraction."""

    filtered_cov_1: list             # P_{1|1}, diffuse limit (2.32)
    predicted_cov_2: list            # P_{2|1}, equation (A.10)
    state_observation_cov_2: list    # P_{2|1} C'
    innovation_cov_2: list           # F_2
    innovation_determinant_2: Fraction
    innovation_inverse_2: list       # F_2^{-1}, equation (A.11)
    gain_2: list                     # K_2, equation (A.11)
    filtered_cov_2: list             # P_{2|2}, equation (A.12)
    filtered_state_1: list           # a_{1|1}
    innovation_2: list               # v_2
    filtered_state_2: list           # a_{2|2}


class ReducedModelFilter:
    """Filter of the reduced model (2.30) and its steady state."""

    @staticmethod
    def shock_covariance(level_shock_variance):
        """R Q R' of the reduced model: the only shock goes to the level (equation (2.29))."""
        return level_shock_variance * (SHOCK_DIRECTION @ SHOCK_DIRECTION.T)

    @classmethod
    def filter(cls, means, mean_variances, level_shock_variance, initial_variance=None, previous_periods=0):
        """Kalman filter of the reduced model, keeping every quantity of each period.

        Prediction by equation (2.26) and correction by equation (2.27), with P = (I - KC) P. In period 1, with
        initial_variance=None and no previous periods, it uses the exact diffuse limit of equations (2.31) and
        (2.32): K_1 = C^{-1}, a_{1|1} = C^{-1} Y_1 and P_{1|1} = C^{-1} H C^{-T}; the predicted covariance and
        F_1 are infinite. With initial_variance given, P_{1|0} = initial_variance * I.
        previous_periods: initial periods without treatment (I{t >= t0} = 0 in the observation matrix); the
        exact diffuse limit does not apply to them, so initial_variance is then required.
        mean_variances: (n_periods, 2), diagonal of H_t.
        """
        if previous_periods > 0 and initial_variance is None:
            raise ValueError("with periods before the test the exact diffuse limit does not apply: give "
                             "initial_variance ([filter_example] initial_variance_with_previous_periods)")
        shock_cov = cls.shock_covariance(level_shock_variance)
        kept = {name: [] for name in FilterTrajectory.__dataclass_fields__}
        state, state_cov = np.zeros(2), None
        for t in range(len(means)):
            observation = OBSERVATION.copy()
            if t < previous_periods:
                observation[1, 1] = 0.0
            observation_cov = np.diag(mean_variances[t])
            if t == 0 and initial_variance is None and previous_periods == 0:
                observation_inverse = np.linalg.inv(observation)
                predicted_state, predicted_cov = np.zeros(2), np.full((2, 2), np.inf)
                innovation = means[0] - observation @ predicted_state
                innovation_cov, gain = np.full((2, 2), np.inf), observation_inverse
                state = observation_inverse @ means[0]
                state_cov = observation_inverse @ observation_cov @ observation_inverse.T
            else:
                if t == 0:
                    predicted_state, predicted_cov = np.zeros(2), initial_variance * np.eye(2)
                else:
                    predicted_state = TRANSITION @ state                                  # equation (2.26)
                    predicted_cov = TRANSITION @ state_cov @ TRANSITION.T + shock_cov
                innovation = means[t] - observation @ predicted_state                     # equation (2.27)
                innovation_cov = observation @ predicted_cov @ observation.T + observation_cov
                gain = predicted_cov @ observation.T @ np.linalg.inv(innovation_cov)
                state = predicted_state + gain @ innovation
                state_cov = (np.eye(2) - gain @ observation) @ predicted_cov
            values = (predicted_state, predicted_cov, innovation, innovation_cov, gain, state.copy(),
                      state_cov.copy(), observation)
            for name, value in zip(kept, values):
                kept[name].append(value)
        return FilterTrajectory(**{name: np.array(values) for name, values in kept.items()})

    @classmethod
    def steady_state(cls, mean_variance, level_shock_variance, tolerance, maximum_periods):
        """Limit of the filtered variance of the level and of the sum of the level row of the gain (ctx:1892-1896).

        The text gives the limits (0.021 and 0.83), not how they were obtained. Choice: iterate the prediction
        (2.26) and the correction (2.27) of model (2.30), from the diffuse limit (2.32), until the change of
        P_mumu and of the sum of the level row is below the tolerance. The covariance does not depend on the
        data. Returns (filtered P_mumu, sum of the level row of the gain, number of periods used).
        """
        observation_cov = np.diag([mean_variance, mean_variance])
        shock_cov = cls.shock_covariance(level_shock_variance)
        observation_inverse = np.linalg.inv(OBSERVATION)
        state_cov = observation_inverse @ observation_cov @ observation_inverse.T
        previous = (np.inf, np.inf)
        for period in range(2, maximum_periods + 1):
            predicted_cov = TRANSITION @ state_cov @ TRANSITION.T + shock_cov
            innovation_cov = OBSERVATION @ predicted_cov @ OBSERVATION.T + observation_cov
            gain = predicted_cov @ OBSERVATION.T @ np.linalg.inv(innovation_cov)
            state_cov = (np.eye(2) - gain @ OBSERVATION) @ predicted_cov
            current = (state_cov[0, 0], gain[0].sum())
            if abs(current[0] - previous[0]) < tolerance and abs(current[1] - previous[1]) < tolerance:
                return float(current[0]), float(current[1]), period
            previous = current
        raise RuntimeError(f"steady state not reached in {maximum_periods} periods with tolerance {tolerance}; "
                           "increase [filter_example] steady_state_maximum_periods")


class ExactFractions:
    """Period 2 of the example in exact fractions (Appendix A.5)."""

    @staticmethod
    def _fractions(rows):
        return [[Fraction(value) for value in row] for row in rows]

    @staticmethod
    def _product(left, right):
        return [[sum(left[i][k] * right[k][j] for k in range(len(right))) for j in range(len(right[0]))]
                for i in range(len(left))]

    @staticmethod
    def _sum(left, right):
        return [[left[i][j] + right[i][j] for j in range(len(left[0]))] for i in range(len(left))]

    @staticmethod
    def _transpose(matrix):
        return [list(row) for row in zip(*matrix)]

    @staticmethod
    def _inverse_2x2(matrix):
        determinant = matrix[0][0] * matrix[1][1] - matrix[0][1] * matrix[1][0]
        inverse = [[matrix[1][1] / determinant, -matrix[0][1] / determinant],
                   [-matrix[1][0] / determinant, matrix[0][0] / determinant]]
        return inverse, determinant

    @classmethod
    def period_two(cls, means, mean_variance, level_shock_variance):
        """Equations (A.10) (P_{2|1}), (A.11) (F_2^{-1} and K_2) and (A.12) (P_{2|2}), from the diffuse limit
        (2.32) of period 1. The means enter as exact decimal fractions (Fraction(str(value))).
        mean_variance and level_shock_variance: fractions (in the example, 1/20 and 1/10).
        """
        product, add, transpose = cls._product, cls._sum, cls._transpose
        observation = cls._fractions([[1, 0], [1, 1]])
        observation_cov = [[mean_variance, 0], [0, mean_variance]]
        observation_inverse = cls._fractions([[1, 0], [-1, 1]])
        filtered_cov_1 = product(product(observation_inverse, observation_cov), transpose(observation_inverse))
        predicted_cov_2 = add(filtered_cov_1, [[level_shock_variance, 0], [0, 0]])
        state_observation_cov = product(predicted_cov_2, transpose(observation))
        innovation_cov_2 = add(product(product(observation, predicted_cov_2), transpose(observation)),
                               observation_cov)
        innovation_inverse, determinant = cls._inverse_2x2(innovation_cov_2)
        gain_2 = product(state_observation_cov, innovation_inverse)
        identity = cls._fractions([[1, 0], [0, 1]])
        gain_observation = product(gain_2, observation)
        filtered_cov_2 = product(add(identity, [[-value for value in row] for row in gain_observation]),
                                 predicted_cov_2)
        exact = [[Fraction(str(value)) for value in row] for row in means]
        state_1 = [exact[0][0], exact[0][1] - exact[0][0]]
        innovation_2 = [exact[1][0] - state_1[0], exact[1][1] - (state_1[0] + state_1[1])]
        state_2 = [state_1[i] + gain_2[i][0] * innovation_2[0] + gain_2[i][1] * innovation_2[1] for i in range(2)]
        return ExactPeriodTwo(
            filtered_cov_1=filtered_cov_1, predicted_cov_2=predicted_cov_2,
            state_observation_cov_2=state_observation_cov, innovation_cov_2=innovation_cov_2,
            innovation_determinant_2=determinant, innovation_inverse_2=innovation_inverse, gain_2=gain_2,
            filtered_cov_2=filtered_cov_2, filtered_state_1=state_1, innovation_2=innovation_2,
            filtered_state_2=state_2)

    @staticmethod
    def as_text(data):
        """Fractions as text ("2/3"), recursively through lists, to write JSON."""
        if isinstance(data, Fraction):
            return str(data)
        if isinstance(data, list):
            return [ExactFractions.as_text(value) for value in data]
        return data
