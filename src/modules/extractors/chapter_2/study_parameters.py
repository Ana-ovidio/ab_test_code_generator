"""Planning values of Chapter 2, read from src/configs/chapter_2.toml and validated at the boundary.

The values and the line of the text of each one are in the configuration file; here are only the structure
and the validation. The numerical classes receive these structures and do not read files.
"""
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from src.hooks.toml_hook import TomlHook
from src.utils.base_extractor import BaseExtractor
from src.utils.paths import CONFIGS_DIR, PROFILES

RESULT_SOURCES = ("saved", "simulation")
FILTER_CORES = ("c", "numpy")

# Scenarios of Table 2.5: first letter, baseline (D deterministic, E stochastic); second, effect (C constant,
# N novelty, Q linear decline). The order is that of the original program and of the tables.
SCENARIOS = {"DC": ("D", "C"), "DN": ("D", "N"), "DQ": ("D", "Q"),
             "EC": ("E", "C"), "EN": ("E", "N"), "EQ": ("E", "Q")}
SCENARIO_NAMES = tuple(SCENARIOS)
CONSTANT_EFFECT_SCENARIOS = tuple(name for name, (_, effect) in SCENARIOS.items() if effect == "C")
DETERMINISTIC_BASELINE_SCENARIOS = tuple(name for name, (baseline, _) in SCENARIOS.items() if baseline == "D")
STOCHASTIC_BASELINE_SCENARIOS = tuple(name for name, (baseline, _) in SCENARIOS.items() if baseline == "E")
# Dynamic versions and those with an estimate of the long-run effect. The text is the suffix of the CSV columns.
DYNAMIC_MODELS = ("M1", "M2", "M2c", "M3")
MODELS_WITH_LONG_RUN = ("M2", "M2c", "M3")
# Models with constant tau: column suffix -> name in the tables and figures (text of the dissertation).
CONSTANT_MODEL_NAMES = {"simples": "Linear simples", "det": "Tendência e sazonalidade determinísticas",
                        "ee": "Espaço de estados"}

# Tolerance of the two floating point coherence checks of the configuration: the weekly pattern sums to zero and
# initial_phi_complement = 1 - initial_phi. It only decides whether the configuration is accepted.
CONFIGURATION_TOLERANCE = 1e-12
# Maximum state dimension accepted by kf.c (MX = 12).
MAXIMUM_STATE_DIMENSION = 12


@dataclass(frozen=True)
class MotivatingExample:
    """Constants of the motivating example (ctx:1120-1137)."""

    units_per_group: int
    error_sd: float
    weekly_pattern: tuple
    daily_slope: float
    n_days: int
    long_run_effect: float
    initial_excess: float
    persistence: float
    first_week_days: int


@dataclass(frozen=True)
class LinearExamples:
    """Constants of the examples of Sections 2.1.5 and 2.2.3 (ctx:1314-1391, ctx:1470-1522)."""

    errors: tuple
    intercept: float
    effect: float
    assignment_2_1_5: tuple
    error_variance: float
    assignment_2_2_3: tuple
    trend_coefficient: float
    sine_coefficient: float
    cosine_coefficient: float
    cycle_period: int
    rounding_places: int


@dataclass(frozen=True)
class FilterExample:
    """Constants of the numerical example of the filter (Section 2.3.5, ctx:1809-1816)."""

    seed: int
    n_periods: int
    effect: float
    initial_level: float
    error_variance: float
    units_per_group: int
    level_shock_variance: float
    rounding_places: int
    check_initial_variance: float
    interval_quantile: float
    group_sizes_seed: int
    group_sizes_mean: int
    minimum_group_size: int
    previous_periods: int
    initial_variance_with_previous_periods: float
    treatment_shifts_before: tuple
    previous_periods_seed_increment: int
    maximum_fraction_denominator: int
    steady_state_tolerance: float
    steady_state_maximum_periods: int

    @property
    def mean_variance(self):
        """Variance of the mean of one group in one period, sigma2_eps / n (0.05; ctx:1810)."""
        return self.error_variance / self.units_per_group


@dataclass(frozen=True)
class Generator:
    """Data generating mechanism of Section 2.5.2 (ctx:2316-2331)."""

    n_days: int
    mean_units: float
    friday_to_sunday_factor: float
    weekdays_with_factor: tuple
    treatment_probability: float
    error_sd: float
    weekly_pattern: tuple
    initial_level: float
    initial_slope: float
    level_shock_sd: float
    slope_shock_sd: float
    long_run_effect: float
    novelty_initial_deviation: float
    novelty_persistence: float
    novelty_shock_sd: float
    decline_amplitude: float
    decline_duration: int


@dataclass(frozen=True)
class Estimation:
    """Regressions of Section 2.5.4: seasonal period and phi grid of M2 and M2c (ctx:2356)."""

    seasonal_period: int
    phi_grid_start: float
    phi_grid_end: float
    phi_grid_step: float

    @property
    def phi_grid(self):
        """Grid {0.02; 0.04; ...; 0.98}, built as in the original program."""
        return np.round(np.arange(self.phi_grid_start, self.phi_grid_end + self.phi_grid_step / 2,
                                  self.phi_grid_step), 2)


@dataclass(frozen=True)
class FilterSettings:
    """Core of the Kalman filter of the simulation and initialization (ctx:2363, ctx:2390)."""

    core: str
    compiler: str
    compile_options: tuple
    libraries: tuple
    initial_variance: float
    periods_out_of_likelihood: int
    periods_out_in_sensitivity: int


@dataclass(frozen=True)
class Optimization:
    """Maximum likelihood of the hyperparameters (ctx:2359-2373)."""

    initial_variances: tuple
    initial_phi: float
    initial_phi_complement: float
    sd_lower_bound: float
    log_sd_upper_bound: float
    logit_phi_bounds: tuple
    fixed_initial_phis: tuple
    drawn_points_m3: int
    drawn_points_constant_effect: int
    drawn_log_variance_range: tuple
    drawn_logit_range: tuple
    objective_ceiling: float
    drawn_points_check: int
    check_log_variance_bounds: tuple
    log_scale_sd_floor: float

    @property
    def starting_point(self):
        """Starting point: standard deviations (eta, zeta, omega, xi) and logit(phi)."""
        sds = [np.sqrt(variance) for variance in self.initial_variances]
        return np.array(sds + [np.log(self.initial_phi / self.initial_phi_complement)])

    @property
    def starting_point_constant_effect(self):
        """Starting point of the state space model with constant tau: the first three standard deviations."""
        return self.starting_point[:3].copy()

    @property
    def sd_bounds(self):
        """Bounds of the standard deviations, [0; e^{1.5}] (ctx:2361)."""
        return (self.sd_lower_bound, float(np.exp(self.log_sd_upper_bound)))


@dataclass(frozen=True)
class Study:
    """Seeds and chunks of the simulation study (ctx:2384)."""

    base_seed: int
    drawn_points_seed: int
    drawn_points_seed_daily: int
    tasks_per_chunk: int
    tasks_between_saves: int


@dataclass(frozen=True)
class Measures:
    """Performance measures of Section 2.5.5 (ctx:2395-2401)."""

    interval_quantile: float
    long_run_error_threshold: float
    long_run_effect: float


@dataclass(frozen=True)
class TextNumbers:
    """Thresholds of the computations of the running text."""

    phi_at_lower_bound_threshold: float
    effect_change_threshold: float
    likelihood_drop_threshold: float
    half_life_persistence: float
    variance_ratio_first_day: int
    nominal_coverage: float


@dataclass(frozen=True)
class Comparison:
    """Tolerances of the comparison of the redone simulation with the saved results."""

    tolerance_without_optimization: float
    rmse_places: int
    coverage_tolerance: float


@dataclass(frozen=True)
class Sources:
    """Where the saved CSV files of the original run are."""

    saved_results_folder: str


@dataclass(frozen=True)
class Replicas:
    """Replicas of each block of the study and default source of the results, by profile."""

    dynamic_replicas: int
    constant_replicas: int
    state_space_novelty_replicas: int
    check_replicas: int
    sensitivity_replicas: int
    results_source: str


@dataclass(frozen=True)
class StudyParameters:
    """Every planning value of Chapter 2, plus the run profile."""

    profile: str
    motivating_example: MotivatingExample
    linear_examples: LinearExamples
    filter_example: FilterExample
    generator: Generator
    estimation: Estimation
    filter: FilterSettings
    optimization: Optimization
    study: Study
    measures: Measures
    text_numbers: TextNumbers
    comparison: Comparison
    sources: Sources
    replicas: Replicas
    raw: dict            # copy of the file read, for the manifest
    source: str          # path of the file read, for the manifest


SECTIONS = (("motivating_example", MotivatingExample), ("linear_examples", LinearExamples),
            ("filter_example", FilterExample), ("generator", Generator), ("estimation", Estimation),
            ("filter", FilterSettings), ("optimization", Optimization), ("study", Study), ("measures", Measures),
            ("text_numbers", TextNumbers), ("comparison", Comparison), ("sources", Sources))


class StudyParametersExtractor(BaseExtractor):
    """Reads and validates the configuration of Chapter 2 for one profile."""

    DEFAULT_PATH = CONFIGS_DIR / "chapter_2.toml"

    def __init__(self):
        super().__init__()
        self.hook = TomlHook()

    def extract(self, profile="quick", path=None, **kwargs):
        hook = self.hook
        hook.require(profile in PROFILES, f"unknown profile: {profile!r}; use one of {PROFILES}")
        path = Path(path) if path else self.DEFAULT_PATH
        data, source = hook.read(path), str(path)
        built = {name: self._build(cls, data, name, source) for name, cls in SECTIONS}
        profiles = hook.section(data, "profiles", source)
        hook.require(profile in profiles, f"{source}: section [profiles.{profile}] is missing")
        hook.require_keys(profiles[profile], Replicas.__dataclass_fields__, f"{source} [profiles.{profile}]")
        parameters = StudyParameters(profile=profile, replicas=Replicas(**profiles[profile]), raw=data,
                                     source=source, **built)
        self._validate(parameters, source)
        return parameters

    def _build(self, cls, data, name, source):
        table = self.hook.section(data, name, source)
        self.hook.require_keys(table, cls.__dataclass_fields__, f"{source} [{name}]")
        return cls(**{key: tuple(value) if isinstance(value, list) else value for key, value in table.items()})

    def _validate(self, par, source):
        """Coherence checks, with a message that says what to fix."""
        require = self.hook.require
        gen, est, fil, opt, rep = par.generator, par.estimation, par.filter, par.optimization, par.replicas
        lin, exf = par.linear_examples, par.filter_example
        require(len(lin.errors) == len(lin.assignment_2_1_5) == len(lin.assignment_2_2_3),
                f"{source} [linear_examples]: errors and the two assignments must have the same number of units")
        require(set(lin.assignment_2_1_5) <= {0, 1} and set(lin.assignment_2_2_3) <= {0, 1},
                f"{source} [linear_examples]: the assignments must contain only 0 and 1")
        require(exf.n_periods >= 2 and exf.units_per_group > 0 and exf.error_variance > 0,
                f"{source} [filter_example]: requires n_periods >= 2, units_per_group > 0 and error_variance > 0")
        require(isinstance(exf.maximum_fraction_denominator, int) and exf.maximum_fraction_denominator >= 1,
                f"{source} [filter_example]: maximum_fraction_denominator must be an integer >= 1")
        require(exf.initial_variance_with_previous_periods > 0 and exf.check_initial_variance > 0,
                f"{source} [filter_example]: the two initial variances must be positive")
        require(len(exf.treatment_shifts_before) == exf.previous_periods,
                f"{source} [filter_example]: treatment_shifts_before must have previous_periods values")
        require(len(gen.weekly_pattern) == est.seasonal_period,
                f"{source} [generator]: weekly_pattern must have [estimation] seasonal_period = "
                f"{est.seasonal_period} values")
        require(abs(sum(gen.weekly_pattern)) < CONFIGURATION_TOLERANCE,
                f"{source} [generator]: weekly_pattern must sum to zero")
        require(all(1 <= day <= est.seasonal_period for day in gen.weekdays_with_factor),
                f"{source} [generator]: weekdays_with_factor uses 1 = Monday ... {est.seasonal_period} = Sunday")
        require(gen.n_days >= 2 and gen.mean_units > 0 and gen.error_sd > 0,
                f"{source} [generator]: requires n_days >= 2, mean_units > 0 and error_sd > 0")
        require(0 < gen.treatment_probability < 1,
                f"{source} [generator]: treatment_probability must be between 0 and 1")
        require(0 < est.phi_grid_start < est.phi_grid_end < 1 and est.phi_grid_step > 0,
                f"{source} [estimation]: the phi grid must be in (0, 1), with a positive step")
        require(est.seasonal_period + 3 <= MAXIMUM_STATE_DIMENSION,
                f"{source} [estimation]: seasonal_period + 3 (state dimension of M3) cannot exceed "
                f"{MAXIMUM_STATE_DIMENSION}, the limit of kf.c")
        require(fil.core in FILTER_CORES, f"{source} [filter]: core must be one of {FILTER_CORES}")
        require(fil.initial_variance > 0, f"{source} [filter]: initial_variance must be positive")
        for name in ("periods_out_of_likelihood", "periods_out_in_sensitivity"):
            value = getattr(fil, name)
            require(isinstance(value, int) and 0 <= value < gen.n_days - 1,
                    f"{source} [filter]: {name} must be an integer between 0 and n_days - 2")
        require(len(opt.initial_variances) == 4 and all(v > 0 for v in opt.initial_variances),
                f"{source} [optimization]: initial_variances must have four positive values (eta, zeta, omega, xi)")
        require(abs(opt.initial_phi + opt.initial_phi_complement - 1) < CONFIGURATION_TOLERANCE,
                f"{source} [optimization]: initial_phi_complement must be 1 - initial_phi")
        for name in ("logit_phi_bounds", "drawn_log_variance_range", "drawn_logit_range",
                     "check_log_variance_bounds"):
            interval = getattr(opt, name)
            require(len(interval) == 2 and interval[0] < interval[1],
                    f"{source} [optimization]: {name} must be [smaller, larger]")
        require(all(0 < phi < 1 for phi in opt.fixed_initial_phis),
                f"{source} [optimization]: fixed_initial_phis must be in (0, 1)")
        for name in ("drawn_points_m3", "drawn_points_constant_effect", "drawn_points_check"):
            value = getattr(opt, name)
            require(isinstance(value, int) and value >= 0, f"{source} [optimization]: {name} must be an integer >= 0")
        require(par.study.tasks_per_chunk >= 1 and par.study.tasks_between_saves >= 1,
                f"{source} [study]: tasks_per_chunk and tasks_between_saves must be >= 1")
        for name in ("dynamic_replicas", "constant_replicas", "state_space_novelty_replicas", "check_replicas",
                     "sensitivity_replicas"):
            value = getattr(rep, name)
            require(isinstance(value, int) and value >= 1,
                    f"{source} [profiles.{par.profile}]: {name} must be an integer >= 1")
        require(rep.constant_replicas >= rep.dynamic_replicas,
                f"{source} [profiles.{par.profile}]: constant_replicas must be >= dynamic_replicas (the dynamic "
                "versions use the first replicas of each scenario)")
        require(rep.sensitivity_replicas <= rep.dynamic_replicas,
                f"{source} [profiles.{par.profile}]: sensitivity_replicas must be <= dynamic_replicas")
        require(rep.results_source in RESULT_SOURCES,
                f"{source} [profiles.{par.profile}]: results_source must be one of {RESULT_SOURCES}")
