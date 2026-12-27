"""Designs computed by the formulas (deterministic) and the baseline dispersion used by the difference in means."""
import numpy as np

from src.modules.calculators.power import ZTest
from src.modules.calculators.sample_sizer import PlannedModel, SampleSizer
from src.modules.extractors.chapter_3.synthetic_data import BaselineGenerator
from src.utils.base_transformer import BaseTransformer
from src.utils.seeds import SeedFactory


class FormulaPlanTransformer(BaseTransformer):
    """Builds the `planning` block shared by the sections of Chapter 3.

    planning["plan"]: frontiers of constant and varying effect (with zero cost per period), n of the constant
    and of the varying effect at the example duration, power of the constant design under a varying effect,
    duration with a known graph and worst-case duration of the finest candidate.
    planning["parameters"]: planning values used by tables and figures, with the baseline dispersion.
    """

    def process_data(self, parameters):
        return dict(parameters=self.parameters_block(parameters, self.baseline_dispersion(parameters)),
                    plan=self.plan(parameters))

    @staticmethod
    def plan(parameters):
        test, optimization, graph = parameters.test, parameters.optimization, parameters.graph
        durations, duration = list(optimization.durations), optimization.example_duration
        constant_sizer = SampleSizer(PlannedModel.from_parameters(parameters, "constant"))
        varying_sizer = SampleSizer(PlannedModel.from_parameters(parameters, "varying"))
        # the frontiers are computed with c_u = 1 and c_d = 0, so "cost" here is the total of units; the cost
        # with c_d is added by the tables and figures
        common = dict(alpha=test.alpha, power=test.power, unit_cost=1.0, period_cost=0.0)
        constant_rows, _ = constant_sizer.solve(test.delta, durations, optimization.n_min, optimization.n_max,
                                                step=optimization.step, worst_case_factor=1.0, **common)
        varying_rows, _ = varying_sizer.solve(test.delta, durations, optimization.n_min, optimization.n_max,
                                              step=optimization.step, worst_case_factor=1.0, **common)
        n_constant = next(row.n for row in constant_rows if row.n_periods == duration)
        n_varying = next(row.n for row in varying_rows if row.n_periods == duration)
        constant_under_varying = varying_sizer.planned_variance(n_constant, duration)
        # known graph: n is fixed by the traffic; the search in n starts at two units per region, in steps of
        # one unit per region
        graph_sizer = SampleSizer(PlannedModel.from_parameters(parameters, "constant", target="global",
                                                               regions=graph.regions))
        graph_rows, graph_optimum = graph_sizer.solve(
            graph.global_effect, durations, 2 * graph.regions, graph.units_per_period, step=graph.regions,
            worst_case_factor=1.0, **common)
        # finest candidate in the worst case (all the effect through the neighbors): worst-case factor = kappa
        kappa_fine = SampleSizer.nested_blocks_attenuation(graph.fine_block, graph.region_size)
        fine_blocks = graph.units_per_period // graph.fine_block
        robust_sizer = SampleSizer(PlannedModel.from_parameters(parameters, "constant", target="global",
                                                                regions=fine_blocks))
        robust_rows, robust_optimum = robust_sizer.solve(
            graph.global_effect, durations, 2 * fine_blocks, fine_blocks * graph.fine_block, step=fine_blocks,
            worst_case_factor=kappa_fine, **common)
        return dict(
            n_constant=n_constant, n_varying=n_varying, T=duration, T_graph=graph_optimum.n_periods,
            T_robust=robust_optimum.n_periods, kappa_fine=kappa_fine,
            power_constant_under_varying=float(ZTest.power(test.delta / np.sqrt(constant_under_varying), test.alpha)),
            frontier_constant=[row.as_record() for row in constant_rows],
            frontier_varying=[row.as_record() for row in varying_rows],
            graph=[row.as_record() for row in graph_rows],
            graph_robust=[row.as_record() for row in robust_rows])

    @staticmethod
    def baseline_dispersion(parameters):
        """Dispersion s_b^2: mean, over simulated paths, of the variance of mu_t + gamma_t at the example duration.

        Uses divisor T (numpy.var default); it is the value that reproduces the printed numbers. A single
        generator, with the seed of the configuration, goes through the paths in sequence.
        """
        config = parameters.simulation
        rng = SeedFactory.generator(config.dispersion_seed)
        duration = parameters.optimization.example_duration
        generator = BaselineGenerator(parameters.model)
        return float(np.mean([generator.baseline(duration, rng).var()
                              for _ in range(config.dispersion_trajectories)]))

    @staticmethod
    def parameters_block(parameters, dispersion):
        model, test, varying, graph = parameters.model, parameters.test, parameters.varying_effect, parameters.graph
        return dict(error_sd=model.error_sd, baseline_sds=list(model.baseline_sds), delta=test.delta,
                    alpha=test.alpha, power=test.power, phi=varying.phi, shock_sd=varying.shock_sd,
                    novelty_deviation=varying.novelty_deviation, regions=graph.regions, region_size=graph.region_size,
                    direct_effect=graph.direct_effect, spillover_effect=graph.spillover_effect,
                    baseline_dispersion=dispersion)
