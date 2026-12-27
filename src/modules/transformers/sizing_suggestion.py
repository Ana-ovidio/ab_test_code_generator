"""Sizing suggestion: n* and T* for a minimum detectable effect, on the grid of whole weeks (Chapter 3)."""
from src.modules.calculators.sample_sizer import PlannedModel, SampleSizer
from src.utils.base_transformer import BaseTransformer


class SizingSuggestionTransformer(BaseTransformer):
    """Solves problem (3.15) for values given by the user and formats the answer as a text table."""

    def process_data(self, delta, error_sd, alpha, power, effect, phi, effect_shock_sd, baseline_sds, regions,
                     target, kappa_min, rho_max, max_weeks, n_min, n_max, period_cost, treated_fraction,
                     seasonal_period, initial_variance, n_min_without_regions, step_without_regions):
        """Return (rows, optimum).

        With regions, the search in n starts at two units per region (if n_min is not given), in steps of one
        unit per region; without regions, n_min_without_regions and step_without_regions apply. The cost per
        unit is 1.
        """
        if target == "global" and regions is None:
            raise ValueError("target 'global' needs the number of regions per period")
        step = regions if regions else step_without_regions
        if n_min is None:
            n_min = 2 * regions if regions else n_min_without_regions
        model = PlannedModel(
            error_sd=error_sd, baseline_sds=tuple(baseline_sds), seasonal_period=seasonal_period,
            initial_variance=initial_variance, treated_fraction=treated_fraction, effect=effect,
            phi=phi if effect == "varying" else 0.0,
            effect_shock_sd=effect_shock_sd if effect == "varying" else 0.0, target=target, regions=regions)
        durations = [seasonal_period * week for week in range(1, max_weeks + 1)]
        return SampleSizer(model).solve(delta, durations, n_min, n_max, alpha, power, step, unit_cost=1.0,
                                        period_cost=period_cost,
                                        worst_case_factor=SampleSizer.worst_case_factor(rho_max, kappa_min))

    def from_parameters(self, parameters, delta=None, effect="constant", regions=None, target="tau", kappa_min=1.0,
                        rho_max=0.0, max_weeks=8, n_min=None):
        """Same computation with the planning values of the configuration as defaults."""
        model, test, varying, optimization = (parameters.model, parameters.test, parameters.varying_effect,
                                              parameters.optimization)
        return self.process_data(
            delta=test.delta if delta is None else delta, error_sd=model.error_sd, alpha=test.alpha, power=test.power,
            effect=effect, phi=varying.phi, effect_shock_sd=varying.shock_sd, baseline_sds=model.baseline_sds,
            regions=regions, target=target, kappa_min=kappa_min, rho_max=rho_max, max_weeks=max_weeks, n_min=n_min,
            n_max=optimization.n_max, period_cost=optimization.period_cost, treated_fraction=model.treated_fraction,
            seasonal_period=model.seasonal_period, initial_variance=model.diffuse_initial_variance,
            n_min_without_regions=optimization.n_min, step_without_regions=optimization.step)

    @staticmethod
    def as_text(rows, optimum):
        """Table and closing sentence."""
        output = [f"{'T':>4} {'n*':>7} {'total':>9} {'cost':>10} {'power':>7} {'MDE':>8}"]
        for row in rows:
            if row.feasible:
                output.append(f"{row.n_periods:4d} {row.n:7d} {row.total:9d} {row.cost:10.0f} "
                              f"{row.power:7.3f} {row.mde:8.4f}")
            else:
                output.append(f"{row.n_periods:4d} {'infeasible':>10}")
        if optimum:
            output.append(f"\nSuggestion: n* = {optimum.n} units per period for T* = {optimum.n_periods} "
                          f"periods (total {optimum.total}), planned power {optimum.power:.3f}.")
        else:
            output.append("\nNo duration of the grid reaches the power: increase T, n_max or the MDE.")
        return "\n".join(output)
