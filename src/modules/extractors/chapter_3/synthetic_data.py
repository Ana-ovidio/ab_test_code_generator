"""Generation of the simulated data of Section 3.6: baseline, effect path, group means and units.

In a simulation the data source is the random generator, so the generators are the extractors of each
replica. The order of the calls to the generator is fixed: changing it changes every simulated number.
"""
import numpy as np

from src.utils.base_extractor import BaseExtractor


class BaselineGenerator:
    """Baseline (trend plus seasonality) and effect path shared by the generators."""

    def __init__(self, model):
        self.model = model

    def baseline(self, n_periods, rng):
        """Local linear trend plus stochastic weekly seasonality (mu_t + gamma_t), one path.

        Each period draws, in this order, the level shock, the slope shock and the seasonality shock.
        """
        model = self.model
        level, slope = model.initial_level, model.initial_slope
        pattern = np.array(model.weekly_pattern)
        seasonal = list(pattern[:model.seasonal_period - 1][::-1])      # gamma_t, gamma_{t-1}, ...
        level_sd, slope_sd, seasonal_sd = model.baseline_sds
        base = np.empty(n_periods)
        for t in range(n_periods):
            base[t] = level + seasonal[0]
            level_shock = rng.normal(0, level_sd)
            slope_shock = rng.normal(0, slope_sd)
            level, slope = level + slope + level_shock, slope + slope_shock
            seasonal = [-sum(seasonal) + rng.normal(0, seasonal_sd)] + seasonal[:model.seasonal_period - 2]
        return base

    @staticmethod
    def effect_path(n_periods, long_run_effect, initial_deviation, phi, shock_sd, rng):
        """Path of the effect by equation (3.10), from tau_1 = tau_bar + initial_deviation."""
        effect = np.empty(n_periods)
        effect[0] = long_run_effect + initial_deviation
        for t in range(1, n_periods):
            effect[t] = long_run_effect + phi * (effect[t - 1] - long_run_effect) + rng.normal(0, shock_sd)
        return effect


class GroupMeansGenerator(BaseExtractor):
    """Replicas without a graph: counts, means and sample variances of the two groups in each period.

    The means and the variances are drawn directly, without generating each unit (equivalent in distribution
    under normal errors).
    """

    def __init__(self, parameters):
        super().__init__()
        self.model, self.varying_effect = parameters.model, parameters.varying_effect
        self.baseline_generator = BaselineGenerator(parameters.model)

    def extract(self, rng, n, n_periods, long_run_effect, initial_deviation, varying):
        """One replica.

        Order of the draws: baseline; effect path (if varying); number treated n_1t ~ Binomial(n, pi); control
        mean; treatment mean; sample variance of control and of treatment (chi-square with n_g - 1 degrees of
        freedom).
        Returns (n_control, n_treatment, control_mean, treatment_mean, control_var, treatment_var).
        """
        model, varying_effect = self.model, self.varying_effect
        error_sd = model.error_sd
        base = self.baseline_generator.baseline(n_periods, rng)
        if varying:
            effect = self.baseline_generator.effect_path(n_periods, long_run_effect, initial_deviation,
                                                         varying_effect.phi, varying_effect.shock_sd, rng)
        else:
            effect = np.full(n_periods, long_run_effect)
        n_treatment = rng.binomial(n, model.treated_fraction, size=n_periods)
        n_control = n - n_treatment
        control_mean = base + rng.normal(0, error_sd / np.sqrt(n_control))
        treatment_mean = base + effect + rng.normal(0, error_sd / np.sqrt(n_treatment))
        control_var = error_sd ** 2 * rng.chisquare(n_control - 1) / (n_control - 1)
        treatment_var = error_sd ** 2 * rng.chisquare(n_treatment - 1) / (n_treatment - 1)
        return n_control, n_treatment, control_mean, treatment_mean, control_var, treatment_var

    def extract_batch(self, rng, n_replicas, n, n_periods, varying, initial_deviation):
        """Batch of replicas without mean effect (tau_bar = 0): means of the two groups and their variances.

        Same order of draws per period as extract, vectorized over the replicas.
        Returns observations (n_replicas, n_periods, 2) and observation_covs (n_replicas, n_periods, 2, 2), with
        H_t = diag(s0/n0, s1/n1) (Section 3.6: sample variances of each group).
        """
        model, varying_effect = self.model, self.varying_effect
        error_sd = model.error_sd
        level_sd, slope_sd, seasonal_sd = model.baseline_sds
        n_seasonal = model.seasonal_period - 1
        level = np.full(n_replicas, model.initial_level)
        slope = np.full(n_replicas, model.initial_slope)
        seasonal = np.tile(np.array(model.weekly_pattern)[:n_seasonal][::-1], (n_replicas, 1))
        base = np.empty((n_replicas, n_periods))
        for t in range(n_periods):
            base[:, t] = level + seasonal[:, 0]
            level_shock = rng.normal(0, level_sd, n_replicas)
            slope_shock = rng.normal(0, slope_sd, n_replicas)
            level, slope = level + slope + level_shock, slope + slope_shock
            seasonal = np.column_stack([-seasonal.sum(1) + rng.normal(0, seasonal_sd, n_replicas),
                                        seasonal[:, :n_seasonal - 1]])
        effect_deviation = np.zeros((n_replicas, n_periods))
        if varying:
            effect_deviation[:, 0] = initial_deviation
            for t in range(1, n_periods):
                effect_deviation[:, t] = (varying_effect.phi * effect_deviation[:, t - 1]
                                          + rng.normal(0, varying_effect.shock_sd, n_replicas))
        n_treatment = rng.binomial(n, model.treated_fraction, size=(n_replicas, n_periods))
        n_control = n - n_treatment
        control_mean = base + rng.normal(0, error_sd / np.sqrt(n_control))
        treatment_mean = base + effect_deviation + rng.normal(0, error_sd / np.sqrt(n_treatment))
        control_var = error_sd ** 2 * rng.chisquare(n_control - 1) / (n_control - 1)
        treatment_var = error_sd ** 2 * rng.chisquare(n_treatment - 1) / (n_treatment - 1)
        observations = np.stack([control_mean, treatment_mean], axis=2)
        observation_covs = np.zeros((n_replicas, n_periods, 2, 2))
        observation_covs[:, :, 0, 0] = control_var / n_control
        observation_covs[:, :, 1, 1] = treatment_var / n_treatment
        return observations, observation_covs

    @staticmethod
    def add_effect(observations, delta):
        """Replicas with effect: add delta to the treatment mean of the same replicas (Subsection 3.3.1)."""
        with_effect = observations.copy()
        with_effect[:, :, 1] += delta
        return with_effect


class GraphUnitsGenerator(BaseExtractor):
    """Replicas with a graph: treatment and metric of each unit, with exposure in the true regions."""

    def __init__(self, parameters):
        super().__init__()
        self.model, self.graph = parameters.model, parameters.graph
        self.baseline_generator = BaselineGenerator(parameters.model)

    @staticmethod
    def exposure(treatment, block_size):
        """Treated fraction among the other units of the block of each unit (Section 3.6).

        treatment: (n_periods, n), with the units of one block in consecutive positions.
        """
        n_periods, n = treatment.shape
        blocks = treatment.reshape(n_periods, n // block_size, block_size)
        return ((blocks.sum(2, keepdims=True) - blocks) / (block_size - 1)).reshape(n_periods, n)

    @staticmethod
    def draw_treatment(rng, n_periods, n):
        """Treatment of each unit, as 0/1 integers with probability 1/2 (assignment per unit, Section 3.6)."""
        return rng.integers(0, 2, size=(n_periods, n)).astype(float)

    def extract(self, rng, n_periods, direct_effect, spillover_effect):
        """One replica. Order of the draws: baseline, treatment, error of each unit. Returns (treatment, metric)."""
        model, graph = self.model, self.graph
        n = graph.units_per_period
        base = self.baseline_generator.baseline(n_periods, rng)
        treatment = self.draw_treatment(rng, n_periods, n)
        metric = (base[:, None] + direct_effect * treatment
                  + spillover_effect * self.exposure(treatment, graph.region_size)
                  + rng.normal(0, model.error_sd, size=(n_periods, n)))
        return treatment, metric

    def extract_without_effect(self, rng, n_periods):
        """One replica without effect; the effects are added later to the same observations (Subsection 3.3.1).

        Returns (treatment, true_exposure, metric_without_effect).
        """
        model, graph = self.model, self.graph
        n = graph.units_per_period
        base = self.baseline_generator.baseline(n_periods, rng)
        treatment = self.draw_treatment(rng, n_periods, n)
        true_exposure = self.exposure(treatment, graph.region_size)
        metric_without_effect = base[:, None] + rng.normal(0, model.error_sd, size=(n_periods, n))
        return treatment, true_exposure, metric_without_effect
