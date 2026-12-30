"""State space models of Chapter 2: constant tau and M3 (mean reversion), by maximum likelihood.

The filter is that of src/modules/calculators/compiled_kalman_filter.py (kf.c or the same computation in NumPy).
"""
from dataclasses import dataclass

import numpy as np
from scipy.optimize import minimize

SCALES = ("sd", "log")       # "sd": search on the standard deviations (the study); "log": on log sigma^2 (check only)


@dataclass(frozen=True)
class FitSettings:
    """What the maximum likelihood needs besides the data: filter, dimensions, bounds and starting points.

    filter: function with the interface of TwoSeriesKalmanFilter.numpy_core.
    starting_point: standard deviations (eta, zeta, omega, xi) and logit(phi) of the initial values.
    periods_out_of_likelihood: 5 in the study, 8 in the sensitivity analysis.
    """

    filter: object
    seasonal_period: int
    initial_variance: float
    periods_out_of_likelihood: int
    starting_point: np.ndarray
    sd_bounds: tuple
    log_variance_bounds: tuple
    logit_phi_bounds: tuple
    drawn_log_variance_range: tuple
    drawn_logit_range: tuple
    log_scale_sd_floor: float
    objective_ceiling: float

    @classmethod
    def build(cls, parameters, filter_core, periods_out_of_likelihood=None):
        """FitSettings from the parameters of Chapter 2 (StudyParameters)."""
        opt, fil = parameters.optimization, parameters.filter
        if periods_out_of_likelihood is None:
            periods_out_of_likelihood = fil.periods_out_of_likelihood
        return cls(
            filter=filter_core, seasonal_period=parameters.estimation.seasonal_period,
            initial_variance=fil.initial_variance, periods_out_of_likelihood=periods_out_of_likelihood,
            starting_point=opt.starting_point, sd_bounds=opt.sd_bounds,
            log_variance_bounds=opt.check_log_variance_bounds, logit_phi_bounds=opt.logit_phi_bounds,
            drawn_log_variance_range=opt.drawn_log_variance_range, drawn_logit_range=opt.drawn_logit_range,
            log_scale_sd_floor=opt.log_scale_sd_floor, objective_ceiling=opt.objective_ceiling)


@dataclass(frozen=True)
class StateSpaceFit:
    """Result of the maximum likelihood: last filtered state, its covariance and the hyperparameters.

    hyperparameters: point of largest likelihood (standard deviations and, in M3, logit(phi)).
    fixed_points_hyperparameters: the best point among the fixed starting points only (without the drawn ones).
    """

    state: np.ndarray
    covariance: np.ndarray
    hyperparameters: np.ndarray
    fixed_points_hyperparameters: np.ndarray
    log_likelihood: float


@dataclass(frozen=True)
class MeanReversionResult:
    """M3: effect on the last day, long-run effect, variances, hyperparameters and likelihood."""

    effect: float
    variance: float
    long_run: float
    long_run_variance: float
    hyperparameters: np.ndarray
    fixed_points_hyperparameters: np.ndarray
    log_likelihood: float


def _objective_value(solution):
    return solution.fun


class _Search:
    """Objective function and change of scale of one maximum likelihood."""

    def __init__(self, means, variances, dynamic, scale, settings):
        self.means, self.variances, self.dynamic, self.scale, self.settings = means, variances, dynamic, scale, settings
        self.n_sds = 4 if dynamic else 3
        bounds = [settings.sd_bounds if scale == "sd" else settings.log_variance_bounds] * self.n_sds
        self.bounds = bounds + ([settings.logit_phi_bounds] if dynamic else [])

    def to_search_scale(self, hyperparameters):
        """Standard deviations -> search scale: identity ("sd") or log sigma^2, with a floor on the sd ("log")."""
        if self.scale == "sd":
            return hyperparameters
        k = self.n_sds
        return np.r_[2 * np.log(np.maximum(hyperparameters[:k], self.settings.log_scale_sd_floor)),
                     hyperparameters[k:]]

    def to_sds(self, point):
        """Search scale -> standard deviations."""
        if self.scale == "sd":
            return point
        k = self.n_sds
        return np.r_[np.exp(point[:k] / 2), point[k:]]

    def objective(self, point):
        """Minus the log-likelihood (2.28), capped at the ceiling when the likelihood is not finite."""
        system = EffectStateSpace.system_matrices(self.to_sds(point), self.dynamic, self.settings.seasonal_period)
        log_likelihood = self.settings.filter(self.means, self.variances, *system, self.settings.initial_variance,
                                              self.settings.periods_out_of_likelihood)[0]
        return min(-log_likelihood, self.settings.objective_ceiling)

    def optimize(self, start):
        """L-BFGS-B with finite difference gradient and the default options of SciPy."""
        return minimize(self.objective, self.to_search_scale(np.asarray(start, float)), method="L-BFGS-B",
                        bounds=self.bounds)


class EffectStateSpace:
    @staticmethod
    def phi_from_logit(logit):
        """phi = 1 / (1 + exp(-logit)): the search is done on the logistic scale."""
        return 1 / (1 + np.exp(-logit))

    @classmethod
    def system_matrices(cls, hyperparameters, dynamic, seasonal_period):
        """Transition, shock covariance (in the state dimension) and observation matrix.

        State [mu, nu, s - 1 seasonals, tau] (dimension s + 2), with the transition of equation (2.21) (local
        linear trend (2.18)-(2.19) and seasonal (2.20)) and constant tau without shock; with dynamic=True, state
        [..., tau_t, tau_bar] (dimension s + 3) and the effect block of equation (2.52). Observation: matrix C
        of equation (2.24) with t0 = 1 (the column of tau_bar is null).
        hyperparameters: standard deviations of eta, zeta and omega and, if dynamic, of xi and logit(phi).
        """
        dimension = seasonal_period + 3 if dynamic else seasonal_period + 2
        effect_position = seasonal_period + 1
        transition = np.zeros((dimension, dimension))
        transition[0, 0] = transition[0, 1] = transition[1, 1] = 1.0
        transition[2, 2:seasonal_period + 1] = -1.0
        for j in range(3, seasonal_period + 1):
            transition[j, j - 1] = 1.0
        shock_covariance = np.zeros((dimension, dimension))
        for position in (0, 1, 2):
            shock_covariance[position, position] = hyperparameters[position] ** 2
        observation = np.zeros((2, dimension))
        observation[:, 0] = observation[:, 2] = 1.0
        observation[1, effect_position] = 1.0
        if dynamic:
            phi = cls.phi_from_logit(hyperparameters[4])
            long_run_position = seasonal_period + 2
            transition[effect_position, effect_position] = phi
            transition[effect_position, long_run_position] = 1 - phi
            transition[long_run_position, long_run_position] = 1.0
            shock_covariance[effect_position, effect_position] = hyperparameters[3] ** 2
        else:
            transition[effect_position, effect_position] = 1.0
        return transition, shock_covariance, observation

    @staticmethod
    def means_and_variances(cells, day):
        """Observations of the filter: means by group and H_t fixed by the sample variances of each group.

        H_t = diag(s2_0t / n_0t, s2_1t / n_1t), with s2 the sample variance (denominator n - 1).
        """
        window = cells.up_to(day)
        return (np.ascontiguousarray(window.mean),
                np.ascontiguousarray(window.sum_of_squares / (window.n - 1) / window.n))

    @classmethod
    def filter_with_hyperparameters(cls, cells, day, hyperparameters, dynamic, settings):
        """Filter with given hyperparameters; returns (log-likelihood, state, covariance) of day `day`."""
        means, variances = cls.means_and_variances(cells, day)
        return settings.filter(means, variances,
                               *cls.system_matrices(hyperparameters, dynamic, settings.seasonal_period),
                               settings.initial_variance, settings.periods_out_of_likelihood)

    @classmethod
    def fit(cls, cells, day, first_start, dynamic, settings, fixed_initial_phis=(), seed=None, n_drawn=0,
            scale="sd"):
        """Maximum likelihood of the hyperparameters by L-BFGS-B, with several starting points.

        Starting points, in order: first_start; one variant of the starting point for each phi of
        fixed_initial_phis; and, if there is a seed, n_drawn points with uniform log sigma^2 and uniform
        logit(phi) in the ranges of the configuration. Each drawn point consumes four uniforms and one more,
        also in the model with constant tau, which uses only the first three standard deviations. The solution
        of largest likelihood is kept (the first, in a tie). It only optimizes if
        day > periods_out_of_likelihood + 1; otherwise it filters with first_start.
        """
        means, variances = cls.means_and_variances(cells, day)
        search = _Search(means, variances, dynamic, scale, settings)
        hyperparameters = np.asarray(first_start, float)
        fixed_points_hyperparameters = hyperparameters
        if day > settings.periods_out_of_likelihood + 1:
            starts = [hyperparameters]
            for initial_phi in fixed_initial_phis:
                variant = settings.starting_point.copy()
                variant[4] = np.log(initial_phi / (1 - initial_phi))
                starts.append(variant)
            solutions = [search.optimize(start) for start in starts]
            fixed_points_hyperparameters = search.to_sds(min(solutions, key=_objective_value).x)
            if seed is not None:
                rng = np.random.default_rng(seed)
                for _ in range(n_drawn):
                    sds = np.exp(rng.uniform(*settings.drawn_log_variance_range, 4) / 2)
                    logit = rng.uniform(*settings.drawn_logit_range)
                    solutions.append(search.optimize(np.r_[sds, logit] if dynamic else sds[:3]))
            hyperparameters = search.to_sds(min(solutions, key=_objective_value).x)
        log_likelihood, state, covariance = settings.filter(
            means, variances, *cls.system_matrices(hyperparameters, dynamic, settings.seasonal_period),
            settings.initial_variance, settings.periods_out_of_likelihood)
        return StateSpaceFit(state, covariance, hyperparameters, fixed_points_hyperparameters, log_likelihood)

    @classmethod
    def constant_effect(cls, cells, day, settings, n_drawn, first_start=None, seed=None):
        """State space in the aggregated form (2.24) with constant tau; returns (effect, variance, hyperparameters).

        Three hyperparameters (standard deviations of eta, zeta and omega); starting points: the initial values
        and n_drawn drawn points.
        """
        if first_start is None:
            first_start = settings.starting_point[:3].copy()
        fit = cls.fit(cells, day, first_start, False, settings, (), seed, n_drawn)
        position = settings.seasonal_period + 1
        return fit.state[position], fit.covariance[position, position], fit.hyperparameters

    @classmethod
    def mean_reversion(cls, cells, day, settings, fixed_initial_phis, n_drawn, first_start=None, seed=None,
                       scale="sd"):
        """M3: state space with mean reversion, equation (2.52).

        Five hyperparameters (standard deviations of eta, zeta, omega and xi, and phi); starting points: the
        initial values, the variants with phi of fixed_initial_phis and n_drawn drawn points.
        """
        if first_start is None:
            first_start = settings.starting_point
        fit = cls.fit(cells, day, first_start, True, settings, fixed_initial_phis, seed, n_drawn, scale)
        effect, long_run = settings.seasonal_period + 1, settings.seasonal_period + 2
        return MeanReversionResult(
            effect=fit.state[effect], variance=fit.covariance[effect, effect],
            long_run=fit.state[long_run], long_run_variance=fit.covariance[long_run, long_run],
            hyperparameters=fit.hyperparameters, fixed_points_hyperparameters=fit.fixed_points_hyperparameters,
            log_likelihood=fit.log_likelihood)
