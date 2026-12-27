"""Planned power of each analysis of the comparison, by the formulas of the chapter (column "Planejado")."""
import numpy as np

from src.modules.calculators.power import ZTest
from src.modules.calculators.sample_sizer import PlannedModel, SampleSizer
from src.utils.base_transformer import BaseTransformer


class PredictedPowerTransformer(BaseTransformer):
    """Formulas: equation (3.8) with sigma_eps^2 ("constant_ss") and with the total variance
    ("constant_diff_means", equation (3.5)); recursion (3.7) with a varying effect ("varying_ss"); expression
    sigma^2/[pi (1-pi) r T] of Section 3.4 with the attenuated effect of equation (3.23) (keys "graph_" and
    "spillover_")."""

    def process_data(self, planning, parameters):
        par, plan = planning["parameters"], planning["plan"]
        error_sd, delta, alpha = par["error_sd"], par["delta"], par["alpha"]
        fraction, graph = parameters.model.treated_fraction, parameters.graph
        total = plan["n_constant"] * plan["T"]
        global_effect, graph_duration = par["direct_effect"] + par["spillover_effect"], plan["T_graph"]
        units = par["regions"] * par["region_size"]
        fine_regions, coarse_regions = units // graph.fine_block, units // graph.coarse_block
        kappa_fine = plan["kappa_fine"]
        varying_sizer = SampleSizer(PlannedModel.from_parameters(parameters, "varying").with_changes(
            error_sd=error_sd, baseline_sds=tuple(par["baseline_sds"]), phi=par["phi"],
            effect_shock_sd=par["shock_sd"]))

        def power(standardized_effect):
            return float(ZTest.power(standardized_effect, alpha))

        def region_variance(regions, n_periods):
            return SampleSizer.global_variance_with_regions(error_sd, fraction, regions, n_periods)

        constant_variance = SampleSizer.constant_effect_variance
        return {
            "constant_ss": power(delta / np.sqrt(constant_variance(error_sd ** 2, fraction, total))),
            "constant_diff_means": power(delta / np.sqrt(constant_variance(
                error_sd ** 2 + par["baseline_dispersion"], fraction, total))),
            "varying_ss": power(delta / np.sqrt(varying_sizer.planned_variance(plan["n_varying"], plan["T"]))),
            "varying_n_constant": plan["power_constant_under_varying"],
            "graph_m10": power(global_effect / np.sqrt(region_variance(par["regions"], graph_duration))),
            "graph_m5": power((par["direct_effect"] + kappa_fine * par["spillover_effect"])
                              / np.sqrt(region_variance(fine_regions, graph_duration))),
            "graph_m20": power(global_effect / np.sqrt(region_variance(coarse_regions, graph_duration))),
            "spillover_m10": power(global_effect / np.sqrt(region_variance(par["regions"], graph_duration))),
            "spillover_m5": power(kappa_fine * global_effect / np.sqrt(region_variance(fine_regions, graph_duration))),
            "spillover_m20": power(global_effect / np.sqrt(region_variance(coarse_regions, graph_duration))),
            "spillover_m5_robust": power(kappa_fine * global_effect
                                         / np.sqrt(region_variance(fine_regions, plan["T_robust"]))),
        }
