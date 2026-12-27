"""Comparison with the critical value of 1.96 in the designs of the formulas (Section 3.6, Table 3.6, Figure 3.9).

Measures the type I error and the power of each analysis in each scenario, including three situations that
contradict the assumptions: the difference in means, the constant-effect model applied to a varying effect and
the sample of the constant effect used when the effect varies.
"""
import time
from dataclasses import dataclass

import numpy as np

from src.modules.calculators.kalman_filter import KalmanFilter
from src.modules.calculators.maximum_likelihood import VaryingEffectMLE
from src.modules.calculators.monte_carlo import MonteCarlo
from src.modules.calculators.replica_analyses import DifferenceInMeans, FilterAnalysis, PeriodRegression
from src.modules.calculators.state_space import LocalTrendSeasonalModel
from src.modules.extractors.chapter_3.synthetic_data import GraphUnitsGenerator, GroupMeansGenerator
from src.utils.base_transformer import BaseTransformer
from src.utils.seeds import SeedFactory


@dataclass(frozen=True)
class NoGraphReplica:
    """One replica without a graph: generate the data and apply the analyses; rejections with 1.96.

    Analyses: "diff_means" (pooled difference in means), "ss_constant" (state space with constant effect) and,
    if the effect varies, "ss_varying" (planning hyperparameters) and, with with_mle, "ss_varying_mle"
    (hyperparameters estimated by maximum likelihood) with the diagnostics of the estimation.
    Instances are picklable, so they can be sent to worker processes.
    """

    n: int
    n_periods: int
    long_run_effect: float
    initial_deviation: float
    varying: bool
    with_mle: bool
    parameters: object

    def __call__(self, seed):
        parameters = self.parameters
        model, test, varying_effect = parameters.model, parameters.test, parameters.varying_effect
        diffuse, critical = model.diffuse_initial_variance, test.normal_critical_value
        (n_control, n_treatment, control_mean, treatment_mean, control_var,
         treatment_var) = GroupMeansGenerator(parameters).extract(
            SeedFactory.generator(seed), self.n, self.n_periods, self.long_run_effect, self.initial_deviation,
            self.varying)
        observations = np.column_stack([control_mean, treatment_mean])
        covs = [np.diag([control_var[t] / n_control[t], treatment_var[t] / n_treatment[t]])
                for t in range(self.n_periods)]
        output = {}
        output["diff_means"] = DifferenceInMeans.rejects(n_control, n_treatment, control_mean, treatment_mean,
                                                         control_var, treatment_var, critical)
        constant_system = LocalTrendSeasonalModel.build(
            "constant", with_graph=False, phi=0.0, baseline_sds=model.baseline_sds, effect_shock_sd=0.0,
            seasonal_period=model.seasonal_period)
        output["ss_constant"] = FilterAnalysis(constant_system, diffuse).rejects(observations, covs, "tau", critical)
        if self.varying:
            varying_system = LocalTrendSeasonalModel.build(
                "varying", with_graph=False, phi=varying_effect.phi, baseline_sds=model.baseline_sds,
                effect_shock_sd=varying_effect.shock_sd, seasonal_period=model.seasonal_period)
            output["ss_varying"] = FilterAnalysis(varying_system, diffuse).rejects(observations, covs, "tau", critical)
            if self.with_mle:
                estimated_system, converged, phi, shock_sd = VaryingEffectMLE(parameters.mle).estimate(
                    observations, covs)
                rejected = FilterAnalysis(estimated_system, diffuse).rejects(observations, covs, "tau", critical)
                zero_shock = shock_sd < parameters.zero_shock_sd_threshold
                output.update(ss_varying_mle=rejected, mle_converged=converged, mle_zero_shock_sd=zero_shock,
                              ss_varying_mle_and_zero_shock_sd=bool(rejected and zero_shock), est_phi=phi,
                              est_shock_sd=shock_sd)
        return output


@dataclass(frozen=True)
class GraphReplica:
    """One replica with a graph: for each candidate block, test the global and the direct effects with 1.96.

    For each candidate: regression per period on (1, W, exposure in the candidate block), filter with the
    three coefficients as observations, and Z of the global and direct targets, plus the estimates ("est_").
    """

    n_periods: int
    direct_effect: float
    spillover_effect: float
    candidates: tuple
    parameters: object

    def __call__(self, seed):
        parameters = self.parameters
        model, critical = parameters.model, parameters.test.normal_critical_value
        treatment, metric = GraphUnitsGenerator(parameters).extract(
            SeedFactory.generator(seed), self.n_periods, self.direct_effect, self.spillover_effect)
        system = LocalTrendSeasonalModel.build(
            "constant", with_graph=True, phi=0.0, baseline_sds=model.baseline_sds, effect_shock_sd=0.0,
            seasonal_period=model.seasonal_period)
        kalman = KalmanFilter(system, model.diffuse_initial_variance)
        output = {}
        for block in self.candidates:
            regressors = PeriodRegression.regressors(treatment, GraphUnitsGenerator.exposure(treatment, block))
            coefficients, covs = PeriodRegression.fit(regressors, metric)
            state, state_cov, _ = kalman.filter(coefficients, covs)
            for target in ("global", "direct"):
                vector = system.targets[target]
                output[f"{target}_m{block}"] = abs(vector @ state) / np.sqrt(vector @ state_cov @ vector) > critical
                output[f"est_{target}_m{block}"] = float(vector @ state)
        return output


@dataclass(frozen=True)
class ComparisonScenario:
    """One scenario: name, replica (already with its fixed arguments) and number of replicas."""

    name: str
    replica: object
    replicas: int


class ComparisonSimulationTransformer(BaseTransformer):
    """Runs every scenario of the comparison and returns the dictionary of the results file."""

    def __init__(self, parameters):
        super().__init__()
        self.parameters = parameters

    def scenarios(self, plan):
        """Scenarios of the comparison. The order is fixed: it defines the seed of each scenario."""
        parameters = self.parameters
        test, graph, reps = parameters.test, parameters.graph, parameters.replicas
        n_constant, n_varying, duration = plan["n_constant"], plan["n_varying"], plan["T"]
        graph_duration, robust_duration = plan["T_graph"], plan["T_robust"]
        novelty = parameters.varying_effect.novelty_deviation

        def no_graph(n, effect, initial_deviation, varying, with_mle):
            return NoGraphReplica(n=n, n_periods=duration, long_run_effect=effect,
                                  initial_deviation=initial_deviation, varying=varying, with_mle=with_mle,
                                  parameters=parameters)

        def with_graph(n_periods, direct, spillover, candidates):
            return GraphReplica(n_periods=n_periods, direct_effect=direct, spillover_effect=spillover,
                                candidates=candidates, parameters=parameters)

        scenarios = [
            ComparisonScenario("constant_H0", no_graph(n_constant, 0.0, 0.0, False, False), reps.simulation),
            ComparisonScenario("constant_H1", no_graph(n_constant, test.delta, 0.0, False, False), reps.simulation)]
        for label, initial_deviation in (("fluct", 0.0), ("novelty", novelty)):
            scenarios += [
                ComparisonScenario(f"varying_{label}_H0", no_graph(n_varying, 0.0, initial_deviation, True, False),
                                   reps.simulation),
                ComparisonScenario(f"varying_{label}_H1",
                                   no_graph(n_varying, test.delta, initial_deviation, True, False), reps.simulation),
                ComparisonScenario(f"varying_{label}_H0_mle", no_graph(n_varying, 0.0, initial_deviation, True, True),
                                   reps.simulation_mle),
                ComparisonScenario(f"varying_{label}_H1_mle",
                                   no_graph(n_varying, test.delta, initial_deviation, True, True),
                                   reps.simulation_mle)]
        candidates = tuple(graph.candidate_blocks)
        scenarios += [
            ComparisonScenario("varying_fluct_H1_n_constant", no_graph(n_constant, test.delta, 0.0, True, False),
                               reps.simulation),
            ComparisonScenario("graph_H0", with_graph(graph_duration, 0.0, 0.0, candidates), reps.simulation_graph),
            ComparisonScenario("graph_H1", with_graph(graph_duration, graph.direct_effect, graph.spillover_effect,
                                                      candidates), reps.simulation_graph),
            ComparisonScenario("graph_H1_spillover", with_graph(graph_duration, 0.0, graph.global_effect, candidates),
                               reps.simulation_graph),
            ComparisonScenario("graph_H1_spillover_robust",
                               with_graph(robust_duration, 0.0, graph.global_effect, (graph.fine_block,)),
                               reps.simulation_graph)]
        return scenarios

    def process_data(self, planning, mapper, done=None, on_scenario_done=None, previous_seconds=0.0):
        """Run the comparison.

        planning: output of FormulaPlanTransformer (designs in which the rates are measured).
        mapper(function, seeds, chunk_size): applies the replica to each seed, in order (ParallelMapper).
        done: summaries already computed (resumed run), by name; those scenarios are skipped without shifting
            the seeds of the others.
        on_scenario_done(name, summary): called after each scenario (writes the partial result).
        previous_seconds: time already spent in earlier calls of a resumed run.
        Seeds: SeedSequence(seed).spawn, one child per scenario in the order of scenarios(), and
        generate_state(replicas) gives the seed of each replica.
        """
        start = time.time()
        plan = planning["plan"]
        self.logger.info("plan: %s", {key: value for key, value in plan.items() if not isinstance(value, list)})
        scenarios = self.scenarios(plan)
        children = SeedFactory.child_sequences(self.parameters.simulation.seed, len(scenarios))
        monte_carlo = MonteCarlo(mapper, self.parameters.simulation.chunk_size)
        summaries = {}
        for scenario, child in zip(scenarios, children):
            if done and scenario.name in done:
                summaries[scenario.name] = done[scenario.name]
                self.logger.info("%s: reused from the partial result", scenario.name)
                continue
            summaries[scenario.name] = MonteCarlo.summarize(monte_carlo.run(scenario.replica, child, scenario.replicas))
            self.logger.info("%s: %.0f s", scenario.name, time.time() - start)
            if on_scenario_done:
                on_scenario_done(scenario.name, summaries[scenario.name])
        return dict(parameters=planning["parameters"], plan=plan, scenarios=summaries,
                    seconds=previous_seconds + time.time() - start)

    @staticmethod
    def csv_lines(scenarios):
        """Content of the CSV with one line per scenario and analysis."""
        lines = ["scenario,analysis,value,mc_error,replicas"]
        for name, summary in scenarios.items():
            for key, value in summary.items():
                lines.append(f"{name},{key},{value.get('rate', value.get('mean')):.5f},{value['se']:.5f},{value['reps']}")
        return "\n".join(lines) + "\n"
