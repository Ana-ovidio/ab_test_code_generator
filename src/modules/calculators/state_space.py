"""Matrices of the state space model: local linear trend, seasonality and treatment effects."""
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class StateSpaceSystem:
    """State space system.

    transition: state transition matrix (the bold T of the text).
    shock_cov: covariance matrix of the state shocks (Q).
    observation: matrix that links the states to the observations of the period (C).
    dimension: number of states.
    targets: vectors that select the effect of interest (the vector l of equation (3.7)), by name.
    """

    transition: np.ndarray
    shock_cov: np.ndarray
    observation: np.ndarray
    dimension: int
    targets: dict


class LocalTrendSeasonalModel:
    """Builds the system of model (3.6), with or without the observations of the regression with a graph."""

    @staticmethod
    def build(effect, with_graph, phi, baseline_sds, effect_shock_sd, seasonal_period):
        """States: [level, slope, seasonality at t, ..., t - seasonal_period + 2, effect(s), (spillover effect)].

        effect: "constant" (one state tau) or "varying" (two states, tau_t and tau_bar, with
            tau_{t+1} = tau_bar + phi (tau_t - tau_bar) + xi_t; equation (3.10)).
        with_graph: False for the observations without a graph (control and treatment means, equation (3.6));
            True for intercept and coefficients of treatment and exposure (Section 3.4).
        baseline_sds: standard deviations of the level, slope and seasonality shocks.
        effect_shock_sd: standard deviation of the shock xi_t (varying effect only).
        Targets: "tau" and "direct" (last effect state: tau or tau_bar); with a graph, "spillover" and
        "global" = direct + spillover (equation (3.19)).
        """
        n_base = 2 + (seasonal_period - 1)
        n_effect = 1 if effect == "constant" else 2
        dimension = n_base + n_effect + int(with_graph)
        transition = np.zeros((dimension, dimension))
        shock_cov = np.zeros((dimension, dimension))
        transition[0, 0] = transition[0, 1] = transition[1, 1] = 1.0
        transition[2, 2:n_base] = -1.0
        for j in range(1, seasonal_period - 1):
            transition[2 + j, 1 + j] = 1.0
        shock_cov[0, 0] = baseline_sds[0] ** 2
        shock_cov[1, 1] = baseline_sds[1] ** 2
        shock_cov[2, 2] = baseline_sds[2] ** 2
        if effect == "constant":
            transition[n_base, n_base] = 1.0
        else:
            transition[n_base, n_base] = phi
            transition[n_base, n_base + 1] = 1.0 - phi
            transition[n_base + 1, n_base + 1] = 1.0
            shock_cov[n_base, n_base] = effect_shock_sd ** 2
        if with_graph:
            transition[dimension - 1, dimension - 1] = 1.0
        observation = np.zeros((3 if with_graph else 2, dimension))
        observation[0, 0] = observation[0, 2] = 1.0
        if with_graph:
            observation[1, n_base] = 1.0
            observation[2, dimension - 1] = 1.0
        else:
            observation[1, 0] = observation[1, 2] = observation[1, n_base] = 1.0
        identity = np.eye(dimension)
        effect_index = n_base + n_effect - 1
        targets = {"tau": identity[effect_index], "direct": identity[effect_index]}
        if with_graph:
            targets["global"] = identity[effect_index] + identity[dimension - 1]
            targets["spillover"] = identity[dimension - 1]
        return StateSpaceSystem(transition=transition, shock_cov=shock_cov, observation=observation,
                                dimension=dimension, targets=targets)
