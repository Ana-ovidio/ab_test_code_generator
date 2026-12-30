"""Simulation study of Section 2.5: daily tracking, replicas, optimization check and sensitivity.

Each task creates its own random generator from the seed of the replica; the result does not depend on the
number of processes nor on the order of execution. The column names of the four blocks and the scenario codes
are those of the saved CSV files (a data format).
"""
from dataclasses import dataclass

from src.modules.calculators.compiled_kalman_filter import TwoSeriesKalmanFilter
from src.modules.calculators.effect_estimators import EffectEstimators
from src.modules.calculators.effect_state_space import EffectStateSpace, FitSettings
from src.modules.calculators.experiment_generator import ExperimentGenerator
from src.modules.extractors.chapter_2.study_parameters import SCENARIOS
from src.utils.base_transformer import BaseTransformer

BLOCKS = ("daily", "replicas", "check", "sensitivity")

# Columns of the four files, in the order of the saved CSV files (first line).
DAILY_COLUMNS = (
    "cenario", "dia", "tau_t", "tau_M1", "var_M1", "tau_M2", "var_M2", "tau_M2c", "var_M2c", "tau_M3", "var_M3",
    "tau_simples", "var_simples", "tau_det", "var_det", "tau_ee", "var_ee", "phi_M3", "phi_M2")
REPLICA_COLUMNS = (
    "cenario", "rep", "tau30", "taumed", "tau_simples", "var_simples", "tau_det", "var_det", "tau_ee", "var_ee",
    "tau_M1", "var_M1", "tau_M2", "var_M2", "bar_M2", "varbar_M2", "tau_M2c", "var_M2c", "bar_M2c", "varbar_M2c",
    "tau_M3", "var_M3", "bar_M3", "varbar_M3", "phi_M3", "ll_M3", "tau_M3f", "var_M3f", "bar_M3f", "varbar_M3f",
    "phi_M3f", "ll_M3f")
CHECK_COLUMNS = (
    "cenario", "rep", "ll_dp16", "tau_dp16", "var_dp16", "bar_dp16", "ll_dp48", "tau_dp48", "var_dp48", "bar_dp48",
    "ll_log16", "tau_log16", "var_log16", "bar_log16")
COLUMNS = {"daily": DAILY_COLUMNS, "replicas": REPLICA_COLUMNS, "check": CHECK_COLUMNS,
           "sensitivity": REPLICA_COLUMNS}
# The three variants of the check: column label, field with the number of drawn points and search scale. The
# numbers 16 and 48 of the column names are those of the full profile and stay in the names even if the
# configuration changes the number of points.
CHECK_VARIANTS = (("dp16", "drawn_points_m3", "sd"), ("dp48", "drawn_points_check", "sd"),
                  ("log16", "drawn_points_m3", "log"))


@dataclass(frozen=True)
class Task:
    """One unit of work of the study: a whole scenario (daily) or one replica of a scenario."""

    block: str
    scenario: str
    replica: int

    @property
    def key(self):
        return f"{self.block}/{self.scenario}/{self.replica}"


def _replica_of(task):
    return task.replica


def _scenario_and_replica(task):
    return (list(SCENARIOS).index(task.scenario), task.replica)


def _serializable(row):
    return {key: value if isinstance(value, (str, int)) and not isinstance(value, bool) else float(value)
            for key, value in row.items()}


def run_task(arguments):
    """Run one task in a worker process; returns (task key, list of rows).

    arguments: (parameters, task). NumPy numbers are converted to Python floats, so the rows can be written as
    JSON (partial result) and as CSV without loss.
    """
    parameters, task = arguments
    study = SimulationStudyTransformer(parameters)
    filter_core = TwoSeriesKalmanFilter.create(parameters.filter)
    if task.block == "daily":
        rows = study.daily_tracking(task.scenario, filter_core)
    elif task.block == "replicas":
        rows = [study.replica(task.scenario, task.replica, filter_core)]
    elif task.block == "check":
        rows = [study.optimization_check(task.scenario, task.replica, filter_core)]
    else:
        rows = [study.replica(task.scenario, task.replica, filter_core,
                              parameters.filter.periods_out_in_sensitivity)]
    return task.key, [_serializable(row) for row in rows]


class SimulationStudyTransformer(BaseTransformer):
    BLOCKS = BLOCKS
    COLUMNS = COLUMNS

    def __init__(self, parameters):
        super().__init__()
        self.parameters = parameters
        self.generator = ExperimentGenerator(parameters.generator)

    def tasks(self):
        """Tasks of the four blocks, in the order of execution of the original program.

        In the replicas, the constant effect scenarios have constant_replicas replicas and the others,
        dynamic_replicas; the list is sorted by replica to mix long and short tasks.
        """
        rep = self.parameters.replicas
        tasks = [Task("daily", scenario, 0) for scenario in SCENARIOS]
        replicas = [Task("replicas", scenario, r) for scenario, (_, shape) in SCENARIOS.items()
                    for r in range(rep.constant_replicas if shape == "C" else rep.dynamic_replicas)]
        tasks += sorted(replicas, key=_replica_of)
        tasks += [Task("check", scenario, r) for scenario in SCENARIOS for r in range(rep.check_replicas)]
        tasks += [Task("sensitivity", scenario, r) for scenario in SCENARIOS
                  for r in range(rep.sensitivity_replicas)]
        return tasks

    def daily_tracking(self, scenario, filter_core):
        """Estimates of every model on each day t, with days 1 to t, in the first replica of the scenario.

        Seed of replica 0. In the state space models, the solution of the previous day is the first starting
        point of the next day and the seed of the drawn points is 30000 + day. Returns one row (dict) per day.
        """
        par = self.parameters
        baseline, shape = SCENARIOS[scenario]
        gen, est, opt = par.generator, par.estimation, par.optimization
        realization = self.generator.simulate(par.study.base_seed, baseline, shape)
        cells, grid = realization.cells, est.phi_grid
        settings = FitSettings.build(par, filter_core)
        start_m3, start_constant = opt.starting_point.copy(), opt.starting_point_constant_effect
        rows = []
        for day in range(1, gen.n_days + 1):
            row = {"cenario": scenario, "dia": day, "tau_t": realization.effect[day - 1]}
            row["tau_M1"], row["var_M1"] = EffectEstimators.effect_by_period(cells, day)
            for label, center in (("M2", False), ("M2c", True)):
                fit = EffectEstimators.exponential_decay(cells, day, center, grid, est.seasonal_period)
                row[f"tau_{label}"], row[f"var_{label}"] = fit.effect, fit.variance
            seed = par.study.drawn_points_seed_daily + day
            m3 = EffectStateSpace.mean_reversion(cells, day, settings, opt.fixed_initial_phis, opt.drawn_points_m3,
                                                 start_m3, seed)
            row["tau_M3"], row["var_M3"], start_m3 = m3.effect, m3.variance, m3.hyperparameters
            row["tau_simples"], row["var_simples"] = EffectEstimators.simple_linear(cells, day)
            row["tau_det"], row["var_det"] = EffectEstimators.deterministic(cells, day, est.seasonal_period)
            row["tau_ee"], row["var_ee"], start_constant = EffectStateSpace.constant_effect(
                cells, day, settings, opt.drawn_points_constant_effect, start_constant, seed)
            row["phi_M3"] = EffectStateSpace.phi_from_logit(start_m3[4])
            row["phi_M2"] = EffectEstimators.exponential_decay(cells, day, False, grid, est.seasonal_period).phi
            rows.append(row)
        return rows

    def replica(self, scenario, r, filter_core, periods_out_of_likelihood=None):
        """Estimates of the last day in one replica; returns one row (dict).

        Seed 5000 + r. Models with constant tau in every replica of the constant effect scenarios and, the state
        space one only, in the first state_space_novelty_replicas of the novelty scenarios. Dynamic versions in
        the first dynamic_replicas. Seed of the drawn points: 10000 + r. Also records M3 with the fixed starting
        points only (columns M3f).
        periods_out_of_likelihood: None uses the value of the study (5); the sensitivity analysis passes 8,
        which also applies to the condition to optimize.
        """
        par = self.parameters
        baseline, shape = SCENARIOS[scenario]
        gen, est, opt, rep = par.generator, par.estimation, par.optimization, par.replicas
        realization = self.generator.simulate(par.study.base_seed + r, baseline, shape)
        cells, days = realization.cells, gen.n_days
        settings = FitSettings.build(par, filter_core, periods_out_of_likelihood)
        seed = par.study.drawn_points_seed + r
        row = {"cenario": scenario, "rep": r, "tau30": realization.effect[-1], "taumed": realization.effect.mean()}
        if shape == "C":
            row["tau_simples"], row["var_simples"] = EffectEstimators.simple_linear(cells, days)
            row["tau_det"], row["var_det"] = EffectEstimators.deterministic(cells, days, est.seasonal_period)
            row["tau_ee"], row["var_ee"], _ = EffectStateSpace.constant_effect(
                cells, days, settings, opt.drawn_points_constant_effect, seed=seed)
        elif shape == "N" and r < rep.state_space_novelty_replicas:
            # varying effect: what the models with constant tau estimate
            row["tau_ee"], row["var_ee"], _ = EffectStateSpace.constant_effect(
                cells, days, settings, opt.drawn_points_constant_effect, seed=seed)
        if r < rep.dynamic_replicas:
            row["tau_M1"], row["var_M1"] = EffectEstimators.effect_by_period(cells, days)
            for label, center in (("M2", False), ("M2c", True)):
                fit = EffectEstimators.exponential_decay(cells, days, center, est.phi_grid, est.seasonal_period)
                row.update({f"tau_{label}": fit.effect, f"var_{label}": fit.variance,
                            f"bar_{label}": fit.long_run, f"varbar_{label}": fit.long_run_variance})
            m3 = EffectStateSpace.mean_reversion(cells, days, settings, opt.fixed_initial_phis, opt.drawn_points_m3,
                                                 seed=seed)
            row.update({"tau_M3": m3.effect, "var_M3": m3.variance, "bar_M3": m3.long_run,
                        "varbar_M3": m3.long_run_variance,
                        "phi_M3": EffectStateSpace.phi_from_logit(m3.hyperparameters[4]),
                        "ll_M3": m3.log_likelihood})
            # same replica with the five fixed starting points only, to measure the gain of the drawn ones
            fixed = m3.fixed_points_hyperparameters
            log_likelihood, state, covariance = EffectStateSpace.filter_with_hyperparameters(
                cells, days, fixed, True, settings)
            effect, long_run = est.seasonal_period + 1, est.seasonal_period + 2
            row.update({"tau_M3f": state[effect], "var_M3f": covariance[effect, effect],
                        "bar_M3f": state[long_run], "varbar_M3f": covariance[long_run, long_run],
                        "phi_M3f": EffectStateSpace.phi_from_logit(fixed[4]), "ll_M3f": log_likelihood})
        return row

    def optimization_check(self, scenario, r, filter_core):
        """M3 with the procedure of the study, with more drawn points and with the search in log sigma^2.

        Returns one row with the log-likelihood, tau_30, its variance and tau_bar of each variant.
        """
        par = self.parameters
        baseline, shape = SCENARIOS[scenario]
        opt = par.optimization
        cells = self.generator.simulate(par.study.base_seed + r, baseline, shape).cells
        settings = FitSettings.build(par, filter_core)
        row = {"cenario": scenario, "rep": r}
        for label, points_field, scale in CHECK_VARIANTS:
            m3 = EffectStateSpace.mean_reversion(
                cells, par.generator.n_days, settings, opt.fixed_initial_phis, getattr(opt, points_field),
                opt.starting_point, par.study.drawn_points_seed + r, scale)
            row.update({f"ll_{label}": m3.log_likelihood, f"tau_{label}": m3.effect,
                        f"var_{label}": m3.variance, f"bar_{label}": m3.long_run})
        return row

    def process_data(self, mapper, done=None, on_chunk_done=None, **kwargs):
        """Run the missing tasks and return {task key: rows}, the done ones included.

        mapper: ParallelMapper. done: partial result of an interrupted run.
        on_chunk_done: function called with the dictionary of results every tasks_between_saves tasks.
        """
        par = self.parameters
        results = dict(done or {})
        pending = [task for task in self.tasks() if task.key not in results]
        step = par.study.tasks_between_saves
        for start in range(0, len(pending), step):
            chunk = pending[start:start + step]
            for key, rows in mapper(run_task, [(par, task) for task in chunk], par.study.tasks_per_chunk):
                results[key] = rows
            if on_chunk_done is not None:
                on_chunk_done(results)
        return results

    def block_rows(self, results, block):
        """Rows of one block in the order of the saved CSV files: by scenario and, within it, by replica or day."""
        rows = []
        for task in sorted((t for t in self.tasks() if t.block == block), key=_scenario_and_replica):
            rows += results[task.key]
        return rows
