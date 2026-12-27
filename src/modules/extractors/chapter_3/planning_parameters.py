"""Planning values of Chapter 3, read from src/configs/chapter_3.toml and validated at the boundary.

The values and the line of the text of each one are in the configuration file; here are only the structure
and the validation. The numerical classes receive these structures and do not read files.
"""
from dataclasses import dataclass
from pathlib import Path

from src.hooks.toml_hook import TomlHook
from src.modules.calculators.maximum_likelihood import MleConfig
from src.utils.base_extractor import BaseExtractor
from src.utils.paths import CONFIGS_DIR, PROFILES

# Rounding tolerance of the sum of the seven values of the weekly pattern (not a planning value).
WEEKLY_PATTERN_SUM_TOLERANCE = 1e-12
# The scenarios with a graph draw the treatment as 0/1 integers, which only represents pi = 1/2.
TREATED_FRACTION_OF_INTEGER_DRAW = 0.5


@dataclass(frozen=True)
class BaselineModel:
    """Baseline and error between units (Section 3.6)."""

    error_sd: float
    baseline_sds: tuple
    initial_level: float
    initial_slope: float
    weekly_pattern: tuple
    seasonal_period: int
    treated_fraction: float
    diffuse_initial_variance: float


@dataclass(frozen=True)
class TestRequirement:
    """Requirement of the test and constants of the critical value."""

    __test__ = False        # not a pytest class

    delta: float
    alpha: float
    power: float
    normal_critical_value: float
    limits_quantile: float


@dataclass(frozen=True)
class VaryingEffect:
    """Effect of equation (3.10)."""

    phi: float
    shock_sd: float
    novelty_deviation: float


@dataclass(frozen=True)
class GraphScenario:
    """Scenario with interference: regions per period and direct and spillover effects."""

    regions: int
    region_size: int
    direct_effect: float
    spillover_effect: float
    candidate_blocks: tuple
    fine_block: int
    coarse_block: int
    curve_regions: tuple

    @property
    def units_per_period(self):
        return self.regions * self.region_size

    @property
    def global_effect(self):
        return self.direct_effect + self.spillover_effect


@dataclass(frozen=True)
class Optimization:
    """Bounds, step, costs and durations of problem (3.15)."""

    n_min: int
    n_max: int
    step: int
    unit_cost: float
    period_cost: float
    durations: tuple
    example_duration: int


@dataclass(frozen=True)
class SimulationConfig:
    seed: int
    dispersion_seed: int
    dispersion_trajectories: int
    chunk_size: int


@dataclass(frozen=True)
class ConstraintsConfig:
    seed: int
    mle_seed: int
    calibration_alpha: float
    calibration_power: float
    max_checks: int
    mle_calibration_alpha: float
    mle_calibration_power: float
    mle_max_checks: int
    mle_durations: tuple
    novelty_duration: int
    graph_start_duration: int
    graph_chunk_size: int
    mle_chunk_size: int
    observed_rate_bound: float


@dataclass(frozen=True)
class FiguresConfig:
    frontier_appearance: str
    panel_b_durations: tuple
    rho_max_curves: tuple
    panel_a_total_exponents: tuple
    panel_a_total_points: int
    panel_b_n_exponents: tuple
    panel_b_n_points: int
    kappa_min_range: tuple
    kappa_min_points: int


@dataclass(frozen=True)
class GraphTableConfig:
    n_periods: int
    region_sizes: tuple


@dataclass(frozen=True)
class ChecksConfig:
    treated_fractions: tuple
    sd_scales: tuple
    eq_3_8_relative_tolerance: float
    floor_n: float
    floor_durations: tuple
    floor_tolerance: float
    approximation_durations: tuple
    approximation_n: tuple
    sensitivity_scales: tuple
    drawn_fractions_seed: int
    calibration_quantile: float
    margin_replicas: int
    margin_quantile: float
    same_critical_cost_durations: tuple
    harmonic_example_neighbors: tuple
    example_rho_max: tuple
    literal_kappa: float
    b1_relative_tolerance: float
    b1_absolute_tolerance: float
    b1_determinant_tolerance: float


@dataclass(frozen=True)
class Replicas:
    """Numbers of replicas of one run profile."""

    simulation: int
    simulation_mle: int
    simulation_graph: int
    constraints: int
    constraints_mle_calibration: int
    constraints_mle: int
    drawn_fractions: int


@dataclass(frozen=True)
class PlanningParameters:
    """Everything the pipelines of Chapter 3 need, for one profile."""

    profile: str
    model: BaselineModel
    test: TestRequirement
    varying_effect: VaryingEffect
    graph: GraphScenario
    optimization: Optimization
    mle: MleConfig
    zero_shock_sd_threshold: float
    simulation: SimulationConfig
    constraints: ConstraintsConfig
    figures: FiguresConfig
    graph_table: GraphTableConfig
    checks: ChecksConfig
    replicas: Replicas
    raw: dict          # copy of the file read, for the run manifest
    source: str        # path of the file read, for the run manifest


class PlanningParametersExtractor(BaseExtractor):
    """Reads and validates the configuration of Chapter 3 for the requested profile."""

    DEFAULT_PATH = CONFIGS_DIR / "chapter_3.toml"
    MLE_KEYS = ("start_baseline_sds", "start_phi", "start_effect_shock_sd", "log_sd_bounds", "logit_phi_bounds",
                "skipped_periods", "initial_variance", "gradient_step")

    def __init__(self, hook=None):
        super().__init__()
        self.hook = hook or TomlHook()

    def extract(self, profile, path=None):
        hook = self.hook
        hook.require(profile in PROFILES, f"unknown profile: {profile!r}; use one of {PROFILES}")
        path = Path(path) if path else self.DEFAULT_PATH
        data, source = hook.read(path), str(path)
        model = self._build(BaselineModel, data, "model", source)
        mle_table = dict(hook.section(data, "mle", source))
        hook.require("zero_shock_sd_threshold" in mle_table, f"{source} [mle]: zero_shock_sd_threshold is missing")
        threshold = mle_table.pop("zero_shock_sd_threshold")
        hook.require_keys(mle_table, self.MLE_KEYS, f"{source} [mle]")
        mle = MleConfig(seasonal_period=model.seasonal_period, **self._tuples(mle_table))
        profiles = hook.section(data, "profiles", source)
        hook.require(profile in profiles, f"{source}: section [profiles.{profile}] is missing")
        hook.require_keys(profiles[profile], Replicas.__dataclass_fields__, f"{source} [profiles.{profile}]")
        parameters = PlanningParameters(
            profile=profile, model=model,
            test=self._build(TestRequirement, data, "test", source),
            varying_effect=self._build(VaryingEffect, data, "varying_effect", source),
            graph=self._build(GraphScenario, data, "graph", source),
            optimization=self._build(Optimization, data, "optimization", source),
            mle=mle, zero_shock_sd_threshold=threshold,
            simulation=self._build(SimulationConfig, data, "simulation", source),
            constraints=self._build(ConstraintsConfig, data, "constraints", source),
            figures=self._build(FiguresConfig, data, "figures", source),
            graph_table=self._build(GraphTableConfig, data, "graph_table", source),
            checks=self._build(ChecksConfig, data, "checks", source),
            replicas=Replicas(**profiles[profile]), raw=data, source=source)
        self._validate(parameters, source)
        return parameters

    @staticmethod
    def _tuples(table):
        return {key: tuple(value) if isinstance(value, list) else value for key, value in table.items()}

    def _build(self, cls, data, name, source):
        table = self.hook.section(data, name, source)
        self.hook.require_keys(table, cls.__dataclass_fields__, f"{source} [{name}]")
        return cls(**self._tuples(table))

    def _validate(self, par, source):
        """Consistency checks, with a message that says what to fix."""
        require = self.hook.require
        m, t, o, g = par.model, par.test, par.optimization, par.graph
        require(m.error_sd > 0, f"{source} [model]: error_sd must be positive")
        require(len(m.baseline_sds) == 3 and all(d >= 0 for d in m.baseline_sds),
                f"{source} [model]: baseline_sds must have three non-negative values (level, slope, seasonality)")
        require(len(m.weekly_pattern) == m.seasonal_period,
                f"{source} [model]: weekly_pattern must have seasonal_period = {m.seasonal_period} values")
        require(abs(sum(m.weekly_pattern)) < WEEKLY_PATTERN_SUM_TOLERANCE,
                f"{source} [model]: weekly_pattern must sum to zero")
        require(m.treated_fraction == TREATED_FRACTION_OF_INTEGER_DRAW,
                f"{source} [model]: treated_fraction must be {TREATED_FRACTION_OF_INTEGER_DRAW}: the scenarios "
                "with a graph draw the treatment as 0/1 integers, which only represents pi = 1/2; another value "
                "would enter the formulas and be ignored when the data are generated")
        require(0 < t.alpha < 1 and 0 < t.power < 1, f"{source} [test]: alpha and power must be between 0 and 1")
        require(t.delta > 0, f"{source} [test]: delta must be positive")
        require(0 <= par.varying_effect.phi < 1, f"{source} [varying_effect]: phi must be in [0, 1)")
        require(0 < o.n_min <= o.n_max and o.step > 0, f"{source} [optimization]: needs 0 < n_min <= n_max and step > 0")
        require(o.unit_cost > 0 and o.period_cost >= 0,
                f"{source} [optimization]: needs unit_cost > 0 and period_cost >= 0")
        require(list(o.durations) == sorted(o.durations) and all(d % m.seasonal_period == 0 for d in o.durations),
                f"{source} [optimization]: durations must be increasing and multiples of seasonal_period")
        require(o.example_duration in o.durations, f"{source} [optimization]: example_duration must be in durations")
        for block in g.candidate_blocks:
            require(g.units_per_period % block == 0,
                    f"{source} [graph]: candidate block {block} must divide regions x region_size")
        require(g.fine_block in g.candidate_blocks and g.coarse_block in g.candidate_blocks,
                f"{source} [graph]: fine_block and coarse_block must be in candidate_blocks")
        require(par.figures.frontier_appearance in ("standard", "computational"),
                f"{source} [figures]: frontier_appearance must be 'standard' or 'computational'")
        for name in ("panel_a_total_exponents", "panel_b_n_exponents", "kappa_min_range"):
            value = getattr(par.figures, name)
            require(len(value) == 2 and value[0] < value[1], f"{source} [figures]: {name} must be [lower, upper]")
        for name in ("panel_a_total_points", "panel_b_n_points", "kappa_min_points"):
            value = getattr(par.figures, name)
            require(isinstance(value, int) and value >= 2, f"{source} [figures]: {name} must be an integer >= 2")
        require(0.5 < par.checks.margin_quantile < 1,
                f"{source} [checks]: margin_quantile is the order of the normal quantile (0.975 in the text) and "
                "must be between 0.5 and 1")
        require(0 < par.constraints.observed_rate_bound < 0.5,
                f"{source} [constraints]: observed_rate_bound must be between 0 and 0.5")
        for name, value in par.replicas.__dict__.items():
            require(isinstance(value, int) and value >= 2,
                    f"{source} [profiles.{par.profile}]: {name} must be an integer >= 2")
