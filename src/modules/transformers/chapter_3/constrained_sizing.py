"""Sizing with the two constraints checked by simulation (Subsection 3.3.1 and Section 3.6).

A design (n, T, c) is only accepted if, in a sample of replicas independent of the calibration, the upper 95%
limit of the simulated type I error does not exceed alpha and the lower 95% limit of the simulated power is at
least the required power (equation (3.17), problem (3.18)). The critical value c is calibrated on replicas
without effect; the formulas give the starting point and the update of n.
"""
import time
from dataclasses import dataclass

import numpy as np
from scipy.stats import norm

from src.modules.calculators.kalman_filter import KalmanFilter
from src.modules.calculators.maximum_likelihood import VaryingEffectMLE
from src.modules.calculators.monte_carlo import MonteCarlo
from src.modules.calculators.power import ZTest
from src.modules.calculators.replica_analyses import FilterAnalysis, PeriodRegression
from src.modules.calculators.sample_sizer import PlannedModel, SampleSizer
from src.modules.calculators.state_space import LocalTrendSeasonalModel
from src.modules.extractors.chapter_3.synthetic_data import GraphUnitsGenerator, GroupMeansGenerator
from src.utils.base_transformer import BaseTransformer
from src.utils.seeds import SeedFactory


@dataclass(frozen=True)
class ConstraintScenario:
    """Scenario of the algorithm with simulated constraints.

    kind: "constant", "varying" (known hyperparameters), "mle" (estimated hyperparameters) or "graph".
    initial_deviation: novelty deviation (tau_1 - tau_bar) in the scenarios without a graph.
    candidate_block: block size of the graph used by the analysis ("graph" only).
    signal: 1 if the global effect is split between direct and spillover; 2 if all of it goes through neighbors.
    calibration_alpha, calibration_power: internal targets alpha_c and 1 - beta_c of steps b) and c).
    """

    name: str
    kind: str
    initial_deviation: float = 0.0
    candidate_block: int | None = None
    signal: int = 1
    calibration_alpha: float = 0.0
    calibration_power: float = 0.0


@dataclass(frozen=True)
class SizingTask:
    """One application of the algorithm: where the result goes, scenario, duration, seeds and replicas."""

    group: str                 # "frontier" or "scenarios"
    key: str                   # name of the frontier or of the scenario
    scenario: ConstraintScenario
    n_periods: int
    sequence: object           # numpy.random.SeedSequence
    calibration_replicas: int
    check_replicas: int
    max_checks: int
    with_mle: bool


@dataclass(frozen=True)
class MleZStatistic:
    """Estimates the five hyperparameters of one series and returns (Z of the long-run effect, convergence)."""

    parameters: object

    def __call__(self, series):
        observations, covs = series
        system, converged = VaryingEffectMLE(self.parameters.mle).estimate_with_batched_gradient(observations, covs)
        z = FilterAnalysis(system, self.parameters.model.diffuse_initial_variance).z_batch(observations, covs, "tau")
        return float(z[0]), converged


@dataclass(frozen=True)
class GraphZStatistics:
    """Z of the global effect without and with effect, for each candidate block, in one replica with a graph.

    Returns a matrix (candidates, 3): no effect; effect split between direct and spillover; all the effect
    through the neighbors. The effect is added to the same observations without effect (Subsection 3.3.1).
    """

    n_periods: int
    candidates: tuple
    parameters: object

    def __call__(self, seed):
        model, graph = self.parameters.model, self.parameters.graph
        treatment, true_exposure, metric_without_effect = GraphUnitsGenerator(self.parameters).extract_without_effect(
            SeedFactory.generator(seed), self.n_periods)
        signals = (0.0, graph.direct_effect * treatment + graph.spillover_effect * true_exposure,
                   (graph.direct_effect + graph.spillover_effect) * true_exposure)
        system = LocalTrendSeasonalModel.build(
            "constant", with_graph=True, phi=0.0, baseline_sds=model.baseline_sds, effect_shock_sd=0.0,
            seasonal_period=model.seasonal_period)
        kalman = KalmanFilter(system, model.diffuse_initial_variance)
        target = system.targets["global"]
        output = np.empty((len(self.candidates), 3))
        for i, block in enumerate(self.candidates):
            regressors = PeriodRegression.regressors(treatment, GraphUnitsGenerator.exposure(treatment, block))
            inverse = PeriodRegression.inverse_xx(regressors)
            for j, signal in enumerate(signals):
                metric = metric_without_effect + signal
                coefficients, covs = PeriodRegression.fit_with_inverse(regressors, inverse, metric)
                state, state_cov, _ = kalman.filter_batch(coefficients, covs)
                output[i, j] = (state[0] @ target) / np.sqrt(target @ state_cov[0] @ target)
        return output


class ConstrainedSizingTransformer(BaseTransformer):
    """Algorithm of Subsection 3.3.1 applied to the frontiers and to the scenarios of Section 3.6."""

    def __init__(self, parameters):
        super().__init__()
        self.parameters = parameters

    # ------------------------------------------------------------------ Z statistics
    def scenario_model(self, scenario):
        """Planning assumptions of the scenario: constant effect, or varying with the planning values."""
        effect = "varying" if scenario.kind in ("varying", "mle") else "constant"
        return PlannedModel.from_parameters(self.parameters, effect)

    def scenario_statistics(self, scenario, design, n_replicas, seed, mapper, only_without_effect=False):
        """Z statistics without effect and with effect equal to the MDE, in n_replicas replicas of design (n, T).

        The replicas with effect are the same replicas without effect with the effect added (Subsection 3.3.1).
        only_without_effect: with estimated hyperparameters, compute only the replicas without effect (calibration).
        """
        parameters = self.parameters
        n, n_periods = design
        config, delta = parameters.constraints, parameters.test.delta
        if scenario.kind == "graph":
            seeds = SeedFactory.replica_seeds(np.random.SeedSequence(seed), n_replicas)
            function = GraphZStatistics(n_periods=n_periods, candidates=(scenario.candidate_block,),
                                        parameters=parameters)
            z = np.array(mapper(function, seeds, config.graph_chunk_size))
            return z[:, 0, 0], z[:, 0, scenario.signal]
        generator = GroupMeansGenerator(parameters)
        observations, covs = generator.extract_batch(SeedFactory.generator(seed), n_replicas, n, n_periods,
                                                     scenario.kind != "constant", scenario.initial_deviation)
        if scenario.kind == "mle":
            function = MleZStatistic(parameters)

            def estimated_z(series):
                pairs = [(series[i], covs[i]) for i in range(n_replicas)]
                return np.array([result[0] for result in mapper(function, pairs, config.mle_chunk_size)])

            z_without = estimated_z(observations)
            return z_without, (None if only_without_effect else estimated_z(generator.add_effect(observations, delta)))
        analysis = FilterAnalysis(self.scenario_model(scenario).system(with_graph=False),
                                  parameters.model.diffuse_initial_variance)
        return (analysis.z_batch(observations, covs, "tau"),
                analysis.z_batch(generator.add_effect(observations, delta), covs, "tau"))

    # ------------------------------------------------------------------ formulas
    def design_by_formulas(self, scenario, n_periods, critical_value, power):
        """Design (n, T) by the analytical expressions, for the given critical value and target power (steps a, c).

        Without a graph: smallest n that reaches the power at the given duration (Proposition 3.3.1).
        With a graph: n is fixed and the search is in the duration; shortest duration of the grid, from
        n_periods, whose power, with the variance sigma^2/[pi (1-pi) r T] of the candidate block and the
        attenuated effect, reaches the target (equations (3.22) and (3.25)); the effect is tau_D + kappa tau_V,
        or kappa (tau_D + tau_V) when all the effect goes through the neighbors (equation (3.23)).
        Returns None if no design reaches the power.
        """
        parameters = self.parameters
        model, test, optimization, graph = parameters.model, parameters.test, parameters.optimization, parameters.graph
        if scenario.kind == "graph":
            blocks = graph.units_per_period // scenario.candidate_block
            kappa = SampleSizer.nested_blocks_attenuation(scenario.candidate_block, graph.region_size)
            if scenario.signal == 1:
                effect = graph.direct_effect + kappa * graph.spillover_effect
            else:
                effect = kappa * (graph.direct_effect + graph.spillover_effect)
            for duration in optimization.durations:
                variance = SampleSizer.global_variance_with_regions(model.error_sd, model.treated_fraction, blocks,
                                                                    duration)
                if duration >= n_periods and ZTest.power(effect / np.sqrt(variance), test.alpha,
                                                         critical_value) >= power:
                    return (graph.units_per_period, duration)
            return None
        n, _ = SampleSizer(self.scenario_model(scenario)).minimum_n(
            n_periods, test.delta, optimization.n_min, optimization.n_max, test.alpha, power, optimization.step,
            critical_value=critical_value)
        return None if n is None else (n, n_periods)

    def next_design(self, scenario, design, critical_value, observed_power):
        """Next design when the simulated power fell below the requirement (Subsection 3.3.1).

        With a graph (fixed n): the duration grows by one week, up to the longest duration of the grid.
        Without a graph: the observed standardized effect, c + Phi^{-1}(observed power), corrects that of the
        formulas by a factor k; the new n is the smallest that reaches the internal target power with
        delta * min(k, 1). If the formulas ask for no increase, n is scaled by the square of the ratio between
        the required and the observed standardized effects.
        The observed power is clipped to [bound, 1 - bound] before inverting the normal.
        Returns None if the limit of n or of T is reached.
        """
        parameters = self.parameters
        n, n_periods = design
        test, optimization = parameters.test, parameters.optimization
        if scenario.kind == "graph":
            week = parameters.model.seasonal_period
            return (n, n_periods + week) if n_periods + week <= optimization.durations[-1] else None
        sizer = SampleSizer(self.scenario_model(scenario))
        bound = parameters.constraints.observed_rate_bound
        clipped = min(max(observed_power, bound), 1 - bound)
        observed_standardized_effect = critical_value + norm.ppf(clipped)
        ratio = observed_standardized_effect * np.sqrt(sizer.planned_variance(n, n_periods)) / test.delta
        new_n, _ = sizer.minimum_n(n_periods, test.delta * min(ratio, 1.0), optimization.n_min, optimization.n_max,
                                   test.alpha, scenario.calibration_power, optimization.step,
                                   critical_value=critical_value)
        if new_n is None:
            return None
        if new_n <= n:                # the formulas ask for no increase: scale n by the square of the ratio
            factor = ((critical_value + norm.ppf(scenario.calibration_power)) / observed_standardized_effect) ** 2
            new_n = max(n + optimization.step, int(np.ceil(n * factor / optimization.step) * optimization.step))
        return (new_n, n_periods) if new_n <= optimization.n_max else None

    # ------------------------------------------------------------------ algorithm
    def size_one(self, scenario, n_periods, sequence, calibration_replicas, check_replicas, max_checks, mapper):
        """Algorithm of Subsection 3.3.1 for one duration: calibrate c, update the design and check the constraints.

        Steps (Figure 3.5): a) starting point by the formulas with the normal critical value; b) calibration of
        c as the 1 - alpha_c quantile of |Z| on replicas without effect, never below the normal critical value;
        c) update by the maximum between the current design and that of the formulas with c and the internal
        target power; d) check with new replicas and acceptance if the two limits of equation (3.17) satisfy the
        constraints of problem (3.18). Type I error violated: recalibrate at the current design. Power violated:
        next_design. Both corrections are applied in the same pass when both constraints fail.
        sequence: SeedSequence of the scenario and duration; gives 4 * max_checks seeds, used in the order of
        the calibrations and checks.
        """
        test, optimization = self.parameters.test, self.parameters.optimization
        normal_critical = test.normal_critical_value
        seeds = iter(sequence.generate_state(4 * max_checks))
        design = self.design_by_formulas(scenario, n_periods, normal_critical, test.power)
        output = dict(scenario=scenario.name, T=n_periods, initial=design, accepted=False, steps=[])
        if design is None:
            return dict(output, reason="formulas: power not reached")
        critical_value = None
        for _ in range(max_checks):
            if critical_value is None:                                   # b) calibration of the critical value
                z_without, z_with = self.scenario_statistics(scenario, design, calibration_replicas,
                                                             int(next(seeds)), mapper,
                                                             only_without_effect=scenario.kind == "mle")
                if "initial_error" not in output:
                    output["initial_error"] = MonteCarlo.rejection_rate(z_without, normal_critical)
                    output["initial_power"] = (MonteCarlo.rejection_rate(z_with, normal_critical)
                                               if z_with is not None else None)
                critical_value = max(normal_critical,
                                     float(np.quantile(np.abs(z_without), 1 - scenario.calibration_alpha)))
                new = self.design_by_formulas(scenario, design[1], critical_value,
                                              scenario.calibration_power)       # c) update
                if new is None:
                    return dict(output, c=critical_value, reason="formulas with calibrated c: power not reached")
                design = (max(design[0], new[0]), max(design[1], new[1]))
            z_without, z_with = self.scenario_statistics(scenario, design, check_replicas, int(next(seeds)),
                                                         mapper)                # d) independent check
            (error, error_se), (power, power_se) = (MonteCarlo.rejection_rate(z_without, critical_value),
                                                    MonteCarlo.rejection_rate(z_with, critical_value))
            error_upper, power_lower = MonteCarlo.limits(error, error_se, power, power_se, test.limits_quantile)
            output["steps"].append(dict(n=design[0], T=design[1], c=critical_value, error=error,
                                        error_upper=error_upper, power=power, power_lower=power_lower))
            self.logger.info("   %s: %s", scenario.name, output["steps"][-1])
            if error_upper <= test.alpha and power_lower >= test.power:
                return dict(output, accepted=True, n=design[0], T_final=design[1], c=critical_value, error=error,
                            error_se=error_se, error_upper=error_upper, power=power, power_se=power_se,
                            power_lower=power_lower,
                            cost=SampleSizer.design_cost(design[0], design[1], optimization.unit_cost,
                                                         optimization.period_cost))
            if error_upper > test.alpha:
                critical_value = None                                    # recalibrate at the current design
            if power_lower < test.power:
                design = self.next_design(scenario, design, output["steps"][-1]["c"], power)
                if design is None:
                    return dict(output, c=output["steps"][-1]["c"], reason="limit of n or of T reached")
        return dict(output, reason="maximum number of iterations")

    # ------------------------------------------------------------------ run
    def tasks(self):
        """Tasks, in a fixed order: the order defines the seed of each one.

        SeedSequence(seed): one child per duration of the frontiers of constant and of varying effect and one
        per scenario (novelty, known graph, finest candidate in the worst case, coarsest candidate).
        SeedSequence(mle_seed): one child per duration with estimated hyperparameters.
        """
        parameters = self.parameters
        config, optimization = parameters.constraints, parameters.optimization
        graph, reps = parameters.graph, parameters.replicas
        targets = dict(calibration_alpha=config.calibration_alpha, calibration_power=config.calibration_power)
        common = dict(calibration_replicas=reps.constraints, check_replicas=reps.constraints,
                      max_checks=config.max_checks, with_mle=False)
        scenarios = [
            (ConstraintScenario("novelty", "varying", initial_deviation=parameters.varying_effect.novelty_deviation,
                                **targets), config.novelty_duration),
            (ConstraintScenario("known_graph", "graph", candidate_block=graph.region_size, signal=1, **targets),
             config.graph_start_duration),
            (ConstraintScenario("fine_graph_worst_case", "graph", candidate_block=graph.fine_block, signal=2,
                                **targets), config.graph_start_duration),
            (ConstraintScenario("coarse_graph", "graph", candidate_block=graph.coarse_block, signal=1, **targets),
             config.graph_start_duration)]
        children = iter(SeedFactory.child_sequences(config.seed, 2 * len(optimization.durations) + len(scenarios)))
        tasks = []
        for name in ("constant", "varying"):
            scenario = ConstraintScenario(name, name, **targets)
            tasks += [SizingTask("frontier", name, scenario, duration, next(children), **common)
                      for duration in optimization.durations]
        tasks += [SizingTask("scenarios", scenario.name, scenario, duration, next(children), **common)
                  for scenario, duration in scenarios]
        mle_children = iter(SeedFactory.child_sequences(config.mle_seed, len(config.mle_durations)))
        for duration in config.mle_durations:
            scenario = ConstraintScenario(f"mle_T{duration}", "mle", calibration_alpha=config.mle_calibration_alpha,
                                          calibration_power=config.mle_calibration_power)
            tasks.append(SizingTask("scenarios", scenario.name, scenario, duration, next(mle_children),
                                    calibration_replicas=reps.constraints_mle_calibration,
                                    check_replicas=reps.constraints_mle, max_checks=config.mle_max_checks,
                                    with_mle=True))
        return tasks

    def parameters_block(self):
        parameters = self.parameters
        test, config = parameters.test, parameters.constraints
        optimization, reps = parameters.optimization, parameters.replicas
        return dict(alpha=test.alpha, power=test.power, calibration_alpha=config.calibration_alpha,
                    calibration_power=config.calibration_power, mle_calibration_alpha=config.mle_calibration_alpha,
                    mle_calibration_power=config.mle_calibration_power, reps=reps.constraints,
                    reps_mle_calibration=reps.constraints_mle_calibration, reps_mle=reps.constraints_mle,
                    unit_cost=optimization.unit_cost, period_cost=optimization.period_cost, n_min=optimization.n_min,
                    n_max=optimization.n_max, step=optimization.step)

    @staticmethod
    def _already_done(result, task):
        if task.group == "frontier":
            return any(item["T"] == task.n_periods for item in result["frontier"].get(task.key, []))
        return task.key in result["scenarios"]

    def process_data(self, mapper, previous=None, only_mle=False, on_task_done=None):
        """Run the algorithm on every task and return the dictionary of the results file.

        previous: result of an interrupted run with the same parameters; the tasks already in it are skipped,
            without shifting the seeds of the others (each task has its own sequence).
        only_mle: redo only the scenarios with estimated hyperparameters, keeping the rest of `previous`.
        on_task_done(result): called after each task (writes the partial result).
        """
        start = time.time()
        result = dict(frontier={}, scenarios={})
        if previous is not None:
            result = dict(frontier=dict(previous.get("frontier", {})), scenarios=dict(previous.get("scenarios", {})))
        previous_seconds = previous.get("seconds", 0) if previous else 0
        result["parameters"] = self.parameters_block()
        for task in self.tasks():
            if only_mle and not task.with_mle:
                continue
            if not (only_mle and task.with_mle) and self._already_done(result, task):
                self.logger.info("%s %s T=%d: reused from the partial result", task.group, task.key, task.n_periods)
                continue
            record = self.size_one(task.scenario, task.n_periods, task.sequence, task.calibration_replicas,
                                   task.check_replicas, task.max_checks, mapper)
            if task.group == "frontier":
                result["frontier"].setdefault(task.key, []).append(record)
            else:
                result["scenarios"][task.key] = record
            self.logger.info("%s %s T=%d: %.0f s", task.group, task.key, task.n_periods, time.time() - start)
            result["seconds"] = previous_seconds + time.time() - start
            if on_task_done:
                on_task_done(result)
        result["seconds"] = previous_seconds + time.time() - start
        return result
