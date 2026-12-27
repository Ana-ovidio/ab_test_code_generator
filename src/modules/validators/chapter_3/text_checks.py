"""Validators that compare the numbers of the running text of Chapter 3 with the values computed by the code.

Each validator covers one section. Each check carries the line of the exported text where the number is
printed (dissertacao_AnaOvidio.md:N), the computed value, the printed value and the comparison criterion. The
printed values are quoted as in the text (in Portuguese). What the text does not fix (grid points, tolerances,
seed) comes from the [checks] section of the configuration.
"""
from dataclasses import dataclass

import numpy as np
from scipy.stats import norm

from src.modules.calculators.closed_forms import ClosedForms
from src.modules.calculators.kalman_filter import KalmanFilter
from src.modules.calculators.monte_carlo import MonteCarlo
from src.modules.calculators.power import ZTest
from src.modules.calculators.sample_sizer import PlannedModel, SampleSizer
from src.modules.transformers.chapter_3.predicted_power import PredictedPowerTransformer
from src.utils.base_validator import BaseValidator, CheckResult, ValidationReport
from src.utils.seeds import SeedFactory

TEXT = "dissertacao_AnaOvidio.md"


@dataclass(frozen=True)
class CheckContext:
    """Quantities shared by the checks: parameters, plan of the formulas and derived values."""

    parameters: object
    planning: dict             # output of FormulaPlanTransformer
    plan: dict                 # designs of the formulas
    dispersion: float          # simulated s_b^2
    alpha: float
    power: float
    delta: float
    fraction: float            # treated fraction pi
    error_variance: float      # sigma_eps^2
    quantile_sum: float        # q = z_{1-alpha/2} + z_{1-beta}
    n_constant: int            # n of the constant effect at the example duration
    n_varying: int             # n of the varying effect at the example duration
    duration: int              # example duration
    calibrated_critical: float  # z of the calibration quantile (z_0.98)

    @classmethod
    def build(cls, parameters, planning):
        model, test, plan = parameters.model, parameters.test, planning["plan"]
        return cls(parameters=parameters, planning=planning, plan=plan,
                   dispersion=planning["parameters"]["baseline_dispersion"], alpha=test.alpha, power=test.power,
                   delta=test.delta, fraction=model.treated_fraction, error_variance=model.error_sd ** 2,
                   quantile_sum=ZTest.quantile_sum(test.alpha, test.power), n_constant=plan["n_constant"],
                   n_varying=plan["n_varying"], duration=plan["T"],
                   calibrated_critical=norm.ppf(parameters.checks.calibration_quantile))


class TextChecksValidator(BaseValidator):
    """Base of the section validators. Subclasses implement checks(context) and return a list of CheckResult."""

    name = "text checks"

    def validate(self, data, **kwargs):
        """data: a CheckContext."""
        report = ValidationReport(name=self.name, checks=self.checks(data, **kwargs))
        if report.failed:
            self.logger.warning("checks that do NOT match the text: %s", report.failed)
        self.logger.info(report.summary())
        return report

    def checks(self, context, **kwargs):
        raise NotImplementedError

    @staticmethod
    def check(identifier, description, line, computed, printed, passed, criterion):
        """One checked number: computed value, value printed in the text, line of the text and criterion."""
        return CheckResult(id=identifier, description=description, reference=f"{TEXT}:{line}", computed=computed,
                           expected=printed, passed=None if passed is None else bool(passed), criterion=criterion)

    @classmethod
    def rounded(cls, identifier, description, line, computed, printed, places):
        """Check whose criterion is to match the printed value at the printed number of decimal places."""
        return cls.check(identifier, description, line, float(computed), printed,
                         round(float(computed), places) == round(float(printed), places),
                         f"rounded to {places} decimal places")


class Section31Validator(TextChecksValidator):
    """Section 3.1: quantiles, neglected term of equation (3.3) and rule of 16 (lines 4348 and 4380)."""

    name = "section 3.1"

    def checks(self, context):
        alpha, power = context.alpha, context.power
        neglected = float(ZTest.neglected_term(alpha, power))
        return [
            self.rounded("alpha_quantile", "z_{1-alpha/2}", 4348, norm.ppf(1 - alpha / 2), "1.96", 2),
            self.rounded("power_quantile", "z_{1-beta}", 4348, norm.ppf(power), "0.84", 2),
            self.rounded("quantile_sum", "q = z_{1-alpha/2} + z_{1-beta} (equation (3.4))", 4348,
                         context.quantile_sum, "2.80", 2),
            self.check("neglected_term", "Phi(-q - z_{1-alpha/2}), neglected term of equation (3.3)", 4348,
                       neglected, "9.6e-07", f"{neglected:.1e}" == "9.6e-07", "two significant digits"),
            self.rounded("rule_of_16", "2 q^2, units per group in sigma^2/delta^2 (equation (3.5))", 4380,
                         ClosedForms.per_group_rule_of_16(alpha, power), "15.7", 1)]


class Section321Validator(TextChecksValidator):
    """Subsection 3.2.1: N* of equation (3.9), sample of the difference in means, variance ratio, check of
    equation (3.8) by the recursion and drawn fractions (lines 4446 to 4532)."""

    name = "subsection 3.2.1"

    @staticmethod
    def equation_3_8_relative_difference(parameters, n, n_periods):
        """Largest relative difference between the recursion and equation (3.8), over pi and the scales.

        Checks Proposition 3.2.1: the variance does not depend on the state variances (line 4446).
        """
        config, base = parameters.checks, PlannedModel.from_parameters(parameters, "constant")
        largest = 0.0
        for fraction in config.treated_fractions:
            for scale in config.sd_scales:
                model = base.with_changes(treated_fraction=fraction,
                                          baseline_sds=tuple(scale * d for d in base.baseline_sds))
                formula = SampleSizer.constant_effect_variance(base.error_sd ** 2, fraction, n * n_periods)
                largest = max(largest, abs(SampleSizer(model).planned_variance(n, n_periods) / formula - 1.0))
        return largest

    @staticmethod
    def increases_with_drawn_fractions(parameters, n, n_periods, n_draws):
        """Relative increase of the variance with drawn fractions over equation (3.8), in each draw.

        In each draw, n_1t ~ Binomial(n, pi) in each period and H_t = sigma^2 diag(1/n_0t, 1/n_1t) enters the
        covariance recursion (line 4474). A single generator goes through the draws in sequence.
        """
        model = PlannedModel.from_parameters(parameters, "constant")
        system = model.system(with_graph=False)
        kalman = KalmanFilter(system, model.initial_variance)
        target = system.targets["tau"]
        formula = SampleSizer.constant_effect_variance(model.error_sd ** 2, model.treated_fraction, n * n_periods)
        rng = SeedFactory.generator(np.random.SeedSequence(parameters.checks.drawn_fractions_seed))
        increases = np.empty(n_draws)
        for i in range(n_draws):
            n_treatment = rng.binomial(n, model.treated_fraction, size=n_periods)
            n_control = n - n_treatment
            covs = [model.error_sd ** 2 * np.diag([1.0 / n_control[t], 1.0 / n_treatment[t]])
                    for t in range(n_periods)]
            state_cov = kalman.final_covariance(covs, n_periods)
            increases[i] = float(target @ state_cov @ target) / formula - 1.0
        return increases

    def checks(self, context, n_draws=None):
        parameters, config = context.parameters, context.parameters.checks
        n_draws = parameters.replicas.drawn_fractions if n_draws is None else n_draws
        alpha, power, delta, fraction = context.alpha, context.power, context.delta, context.fraction
        error_variance, dispersion = context.error_variance, context.dispersion
        n_constant, duration = context.n_constant, context.duration
        total = ClosedForms.required_total(delta, error_variance, fraction, alpha, power)
        total_means = ClosedForms.required_total(delta, error_variance + dispersion, fraction, alpha, power)
        checks = [
            self.rounded("baseline_dispersion", "simulated s_b^2", 4532, dispersion, "1.20", 2),
            self.rounded("N_star", "N* of equation (3.9)", 4474, total, "7064", 0),
            self.rounded("N_difference_in_means", "sample of the difference in means, equation (3.5) with sigma_tot^2",
                         4474, total_means, "10842", 0),
            self.rounded("variance_ratio", "sigma_tot^2 / sigma_eps^2", 4472,
                         (error_variance + dispersion) / error_variance, "1.53", 2),
            self.rounded("total_variance", "sigma_tot^2 = sigma_eps^2 + s_b^2", 4530, error_variance + dispersion,
                         "3.45", 2)]
        difference = self.equation_3_8_relative_difference(parameters, n_constant, duration)
        checks.append(self.check(
            "equation_3_8_by_recursion", "largest relative difference between the recursion and equation (3.8), for "
            "the treated fractions and deviation scales of the configuration", 4446, difference,
            "seis casas decimais", difference < config.eq_3_8_relative_tolerance,
            f"relative difference < {config.eq_3_8_relative_tolerance:g}"))
        increases = self.increases_with_drawn_fractions(parameters, n_constant, duration, n_draws)
        mean = float(increases.mean())
        checks.append(self.check(
            "drawn_fractions", f"relative increase of the variance with drawn fractions (n = {n_constant}, "
            f"T = {duration}, {n_draws} draws)", 4474,
            dict(minimum=float(increases.min()), mean=mean, maximum=float(increases.max()),
                 fraction_of_draws_in_range=float(np.mean((increases >= 0.001) & (increases <= 0.005)))),
            "entre 0,1% e 0,5%", 0.001 <= mean <= 0.005,
            "depends on draws: the mean increase lies in the printed range (minimum and maximum are recorded)"))
        return checks


class Section322Validator(TextChecksValidator):
    """Subsection 3.2.2: floor (3.11), minimum duration (3.12), approximation (3.13), sensitivity to the baseline
    and the designs of the example, n = 254 and n = 684 (lines 4500 to 4594)."""

    name = "subsection 3.2.2"

    @staticmethod
    def ratios_to_floor(parameters):
        """Ratio between the variance of the long-run effect and the floor (3.11), with large n, by duration."""
        config, varying = parameters.checks, parameters.varying_effect
        sizer = SampleSizer(PlannedModel.from_parameters(parameters, "varying"))
        return {duration: sizer.planned_variance(config.floor_n, duration)
                / ClosedForms.variance_floor(varying.shock_sd, varying.phi, duration)
                for duration in config.floor_durations}

    @staticmethod
    def approximation_underestimation(parameters):
        """1 - V_asymptotic/V_exact on the grid of durations and n (equation (3.13) against the recursion)."""
        config, varying = parameters.checks, parameters.varying_effect
        model = PlannedModel.from_parameters(parameters, "varying")
        sizer = SampleSizer(model)
        values = {}
        for duration in config.approximation_durations:
            for n in config.approximation_n:
                asymptotic = ClosedForms.asymptotic_variance(n, duration, model.error_sd, model.treated_fraction,
                                                             varying.shock_sd, varying.phi)
                values[f"T={duration},n={n}"] = 1.0 - asymptotic / sizer.planned_variance(n, duration)
        return values

    @staticmethod
    def baseline_sensitivity(parameters, designs):
        """Largest relative change of V of the long-run effect when the baseline deviations are scaled."""
        model = PlannedModel.from_parameters(parameters, "varying")
        values = {}
        for n, duration in designs:
            reference = SampleSizer(model).planned_variance(n, duration)
            for scale in parameters.checks.sensitivity_scales:
                scaled = model.with_changes(baseline_sds=tuple(scale * d for d in model.baseline_sds))
                values[f"n={n},T={duration},scale={scale:g}"] = (SampleSizer(scaled).planned_variance(n, duration)
                                                                 / reference - 1.0)
        return values

    def checks(self, context):
        parameters, config, varying = context.parameters, context.parameters.checks, context.parameters.varying_effect
        optimization, plan = parameters.optimization, context.plan
        n_constant, n_varying, duration = context.n_constant, context.n_varying, context.duration
        checks = []
        for floor_duration, ratio in self.ratios_to_floor(parameters).items():
            checks.append(self.check(
                f"floor_T{floor_duration}", f"ratio between the variance with n = {config.floor_n:g} and the floor "
                f"(3.11), T = {floor_duration}", 4500, ratio, "difere de 1 na sexta casa decimal",
                abs(ratio - 1.0) < config.floor_tolerance, f"|ratio - 1| < {config.floor_tolerance:g}"))
        bound = ClosedForms.duration_bound(context.delta, varying.shock_sd, varying.phi, context.alpha, context.power)
        infeasible = [row["T"] for row in plan["frontier_varying"] if not row["feasible"]]
        checks.append(self.check(
            "minimum_duration", "right side of equation (3.12); infeasible durations of the frontier", 4594,
            dict(bound_of_T_minus_1=bound, infeasible=infeasible), "7 e 14 inviáveis",
            infeasible == [d for d in optimization.durations if d - 1 <= bound] == [7, 14],
            "the durations with T - 1 <= bound are exactly the infeasible ones of the bisection"))
        underestimation = self.approximation_underestimation(parameters)
        smallest, largest = min(underestimation.values()), max(underestimation.values())
        checks.append(self.check(
            "approximation_3_13", "1 - V_asymptotic/V_exact on the grid of the configuration", 4518,
            dict(minimum=smallest, maximum=largest, grid=underestimation), "entre 3% e 17%",
            round(100 * smallest) == 3 and round(100 * largest) == 17,
            "minimum and maximum rounded to the integer, in percent"))
        designs = [(n_constant, duration)] + [(row["n"], row["T"]) for row in plan["frontier_varying"]
                                              if row["feasible"]]
        sensitivity = self.baseline_sensitivity(parameters, designs)
        largest_change = max(abs(v) for v in sensitivity.values())
        checks.append(self.check(
            "baseline_sensitivity", "largest relative change of V when the baseline deviations are divided or "
            "multiplied by 2", 4518, dict(maximum=largest_change, designs=sensitivity), "até 1%",
            round(100 * largest_change) <= 1, "maximum rounded to the integer, in percent, <= 1"))
        checks.append(self.check("n_constant_effect", "n of equation (3.9) in 28 periods (bisection, even integers)",
                                 4570, n_constant, "254", n_constant == 254, "equality"))
        checks.append(self.check("n_varying_effect", "n that reaches the power in 28 periods with a varying effect",
                                 4570, n_varying, "684", n_varying == 684, "equality"))
        checks.append(self.rounded("power_constant_under_varying",
                                   "power of the design of the constant effect under a varying effect", 4570,
                                   plan["power_constant_under_varying"], "0.56", 2))
        return checks


class Section33Validator(TextChecksValidator):
    """Section 3.3: evaluations of the bisection, relaxed solution (equations (3.16) and (B.6)) and totals of the
    frontiers (lines 4586 and 4594)."""

    name = "section 3.3"

    def checks(self, context):
        parameters, plan = context.parameters, context.plan
        model, varying, optimization = parameters.model, parameters.varying_effect, parameters.optimization
        checks = []
        evaluations = sorted({row["iterations"] + 2 for key in ("frontier_constant", "frontier_varying")
                              for row in plan[key] if row["feasible"]})
        evaluation_limit = int(np.ceil(np.log2((optimization.n_max - optimization.n_min) / optimization.step))) + 2
        checks.append(self.check(
            "bisection_evaluations", "iterations of the bisection plus the two evaluations of the end points", 4586,
            dict(evaluations=evaluations, proposition_limit=evaluation_limit), "13 ou 14",
            set(evaluations) <= {13, 14} and max(evaluations) <= evaluation_limit,
            "set contained in {13, 14} and within the limit of Proposition 3.3.1 d)"))
        n_relaxed, relaxed_duration, _ = ClosedForms.relaxed_solution(
            context.delta, model.error_sd, context.fraction, varying.shock_sd, varying.phi, optimization.unit_cost,
            optimization.period_cost, context.alpha, context.power)
        checks.append(self.rounded("n_relaxed", "n of equation (3.16)", 4594, n_relaxed, "318", 0))
        checks.append(self.rounded("relaxed_duration", "T of equation (B.6)", 4594, relaxed_duration, "36.2", 1))
        constant_feasible = [row for row in plan["frontier_constant"] if row["feasible"]]
        varying_feasible = [row for row in plan["frontier_varying"] if row["feasible"]]
        totals = [row["total"] for row in constant_feasible]
        checks.append(self.check(
            "totals_constant_effect", "smallest and largest total of units of the constant-effect frontier", 4594,
            [min(totals), max(totals)], "7070 a 7168", [min(totals), max(totals)] == [7070, 7168], "equality"))
        checks.append(self.check(
            "totals_varying_effect", "total of units in 21 and in 56 periods, varying effect", 4594,
            [varying_feasible[0]["total"], varying_feasible[-1]["total"]], "35280 a 10640",
            [varying_feasible[0]["total"], varying_feasible[-1]["total"]] == [35280, 10640], "equality"))
        return checks


class Section331Validator(TextChecksValidator):
    """Subsection 3.3.1: slack of the calibration: Monte Carlo margins, z_0.98, z_0.98 + z_0.82 and the increase
    of about 12% of the total (line 4696)."""

    name = "subsection 3.3.1"

    def checks(self, context):
        config, constraints = context.parameters.checks, context.parameters.constraints
        checks = []
        margin_quantile = norm.ppf(config.margin_quantile)   # z_0.975 of line 4696
        for label, rate, printed in (("calibration_alpha", constraints.calibration_alpha, "0.004"),
                                     ("calibration_power", constraints.calibration_power, "0.008")):
            checks.append(self.rounded(
                f"margin_{label}", f"margin of z_0.975 standard errors for the rate {rate:g} with R = "
                f"{config.margin_replicas}", 4696,
                MonteCarlo.margin(rate, config.margin_replicas, margin_quantile), printed, 3))
        critical = context.calibrated_critical
        calibrated_sum = critical + norm.ppf(constraints.calibration_power)
        increase = (calibrated_sum / context.quantile_sum) ** 2 - 1
        checks.append(self.rounded("calibrated_critical", "z_0.98, critical value calibrated under normality", 4696,
                                   critical, "2.05", 2))
        checks.append(self.rounded("calibrated_sum", "z_0.98 + z_0.82", 4696, calibrated_sum, "2.97", 2))
        checks.append(self.check(
            "slack_increase", "(calibrated sum / q)^2 - 1, increase of the total with a constant effect", 4696,
            increase, "cerca de 12%", round(100 * increase) == 12, "rounded to the integer, in percent"))
        return checks


class Section34Validator(TextChecksValidator):
    """Section 3.4: harmonic mean (3.20), total with a graph (3.21), duration with regions (3.22) and planned
    power with the known graph (lines 4760, 4778 and 4808)."""

    name = "section 3.4"

    def checks(self, context):
        parameters, plan = context.parameters, context.plan
        model, graph, config = parameters.model, parameters.graph, parameters.checks
        alpha, power, fraction, error_variance = context.alpha, context.power, context.fraction, context.error_variance
        checks = []
        example = config.harmonic_example_neighbors
        checks.append(self.rounded(
            "harmonic_mean", f"harmonic mean with half of the units with {example[0]} and half with {example[1]} "
            "effective neighbors (equation (3.20))", 4760, ClosedForms.harmonic_mean(example), "3.6", 1))
        checks.append(self.rounded("arithmetic_mean", "arithmetic mean of the same example", 4760,
                                   float(np.mean(example)), "10", 0))
        global_total = ClosedForms.required_total(graph.global_effect, error_variance, fraction, alpha, power)
        neighbors = graph.region_size - 1
        graph_total = ClosedForms.total_with_graph(global_total, neighbors)
        checks.append(self.rounded("N_star_global", "N* with a global effect of 0.20 (equation (3.9))", 4778,
                                   global_total, "1766", 0))
        checks.append(self.rounded("total_with_graph", "N* (1 + N_ef) with N_ef = 9 (equation (3.21))", 4778,
                                   graph_total, "17660", 0))
        for multiplier, printed in ((1, 18), (2, 9)):       # "doubling the traffic halves the duration"
            n = graph.units_per_period * multiplier
            periods, _ = ClosedForms.in_whole_weeks(graph_total / n, model.seasonal_period)
            checks.append(self.check(
                f"periods_with_n_{n}", f"periods required by equation (3.21) with N_ef = {neighbors} and n = {n}",
                4778, dict(exact=graph_total / n, periods=periods), str(printed), periods == printed, "ceiling"))
        region_duration = ClosedForms.duration_with_regions(graph.global_effect, model.error_sd, fraction,
                                                            graph.regions, alpha, power)
        periods, weeks = ClosedForms.in_whole_weeks(region_duration, model.seasonal_period)
        checks.append(self.check(
            "known_graph_duration", "duration of equation (3.22) with r = 100: periods and whole weeks", 4808,
            dict(exact=region_duration, periods=periods, whole_weeks=weeks), "18 períodos; T = 21",
            (periods, weeks) == (18, 21) and plan["T_graph"] == 21,
            "ceiling and multiple of 7; equal to the optimal duration of the enumeration"))
        graph_power = float(ZTest.power(graph.global_effect / np.sqrt(SampleSizer.global_variance_with_regions(
            model.error_sd, fraction, graph.regions, weeks)), alpha))
        checks.append(self.rounded("known_graph_power", "planned power at T = 21 with r = 100", 4808, graph_power,
                                   "0.86", 2))
        return checks


class Section35Validator(TextChecksValidator):
    """Section 3.5: kappa of the finest candidate, f_min and worst-case durations (equations (3.23) and (3.25)),
    factor that quadruples the sample, planned powers (including the column "Planejado" of Table 3.6) and robust
    duration (lines 4860, 4880 and 4934 to 4960)."""

    name = "section 3.5"

    # column "Planejado" of Table 3.6 and powers with a candidate graph: prediction key, line of the text, printed
    # value and decimal places
    PRINTED_PLANNED_POWERS = (
        ("graph_m5", 4880, "0.88", 2), ("graph_m10", 4880, "0.86", 2), ("graph_m20", 4880, "0.58", 2),
        ("spillover_m5", 4880, "0.48", 2), ("constant_diff_means", 4934, "0.621", 3), ("constant_ss", 4936, "0.803", 3),
        ("varying_ss", 4940, "0.800", 3), ("varying_n_constant", 4948, "0.556", 3), ("graph_m10", 4952, "0.863", 3),
        ("graph_m5", 4954, "0.877", 3), ("graph_m20", 4954, "0.579", 3), ("spillover_m5", 4960, "0.484", 3),
        ("spillover_m5_robust", 4960, "0.835", 3))

    def checks(self, context):
        parameters, plan = context.parameters, context.plan
        model, graph, config = parameters.model, parameters.graph, parameters.checks
        alpha, power, fraction = context.alpha, context.power, context.fraction
        checks = []
        kappa = SampleSizer.nested_blocks_attenuation(graph.fine_block, graph.region_size)
        fine_blocks = graph.units_per_period // graph.fine_block
        checks.append(self.rounded("kappa_fine_candidate", "kappa = (m_cand - 1)/(m - 1) with m = 10 and m_cand = 5",
                                   4880, kappa, "0.44", 2))
        for rho_max, printed_f, printed_periods, printed_weeks in zip(config.example_rho_max, ("0.44", "0.72"),
                                                                     (45, 17), (49, 21)):
            f_min = SampleSizer.worst_case_factor(rho_max, kappa)
            exact = ClosedForms.duration_with_regions(graph.global_effect, model.error_sd, fraction, fine_blocks,
                                                      alpha, power, f_min)
            periods, weeks = ClosedForms.in_whole_weeks(exact, model.seasonal_period)
            checks.append(self.rounded(f"f_min_rho_{rho_max:g}", f"f_min with rho_max = {rho_max:g} and kappa = 4/9",
                                       4860, f_min, printed_f, 2))
            checks.append(self.check(
                f"worst_case_duration_rho_{rho_max:g}",
                f"duration of equation (3.25) with 200 blocks and rho_max = {rho_max:g}", 4860,
                dict(exact=exact, periods=periods, whole_weeks=weeks),
                f"{printed_periods} períodos; {printed_weeks} em semanas inteiras",
                (periods, weeks) == (printed_periods, printed_weeks), "ceiling and multiple of 7"))
            # recorded only: the same computation with the printed value 0.44 in place of 4/9 (not compared)
            f_literal = SampleSizer.worst_case_factor(rho_max, config.literal_kappa)
            exact_literal = ClosedForms.duration_with_regions(graph.global_effect, model.error_sd, fraction,
                                                              fine_blocks, alpha, power, f_literal)
            periods_literal = ClosedForms.in_whole_weeks(exact_literal, model.seasonal_period)[0]
            checks.append(self.check(
                f"worst_case_duration_rho_{rho_max:g}_literal_kappa",
                "same computation with the literal kappa = 0.44 (recorded; the author confirmed 4/9)", 4860,
                dict(exact=exact_literal, periods=periods_literal), None, None, "not compared"))
        checks.append(self.rounded("factor_quadruples", "1/f_min^2 with rho_max = 1 and kappa_min = 0.5", 4880,
                                   1 / SampleSizer.worst_case_factor(1.0, 0.5) ** 2, "4", 6))
        predicted = PredictedPowerTransformer().process_data(context.planning, parameters)
        for key, line, printed, places in self.PRINTED_PLANNED_POWERS:
            checks.append(self.rounded(f"planned_power_{key}_{places}places", f"planned power '{key}'", line,
                                       predicted[key], printed, places))
        checks.append(self.check("robust_duration", "worst-case duration of the finest candidate (enumeration)", 4880,
                                 plan["T_robust"], "49", plan["T_robust"] == 49, "equality"))
        return checks


class Section36Validator(TextChecksValidator):
    """Section 3.6: costs of the formulas with the same critical value z_0.98 and the internal target power
    (line 4928)."""

    name = "section 3.6"

    def checks(self, context):
        parameters = context.parameters
        optimization, config, constraints = parameters.optimization, parameters.checks, parameters.constraints
        sizer = SampleSizer(PlannedModel.from_parameters(parameters, "varying"))
        checks = []
        for cost_duration, printed in zip(config.same_critical_cost_durations, (23520, 23324)):
            n, _ = sizer.minimum_n(cost_duration, context.delta, optimization.n_min, optimization.n_max,
                                   context.alpha, constraints.calibration_power, optimization.step,
                                   critical_value=context.calibrated_critical)
            cost = SampleSizer.design_cost(n, cost_duration, optimization.unit_cost, optimization.period_cost)
            checks.append(self.check(
                f"cost_z098_T{cost_duration}", f"cost of the formulas with c = z_0.98 and target power "
                f"{constraints.calibration_power:g} at T = {cost_duration}", 4928, dict(n=n, cost=cost),
                str(printed), cost == printed, "equality"))
        return checks


class AppendixB1Validator(TextChecksValidator):
    """Appendix B.1: covariance of (e_t, u_t) of equation (B.1) and determinant of the transformation (line 5806).

    The text states exact equalities; the tolerances of the floating-point comparison come from the configuration.
    """

    name = "appendix B.1"

    def checks(self, context):
        config, fraction = context.parameters.checks, context.fraction
        error_variance, n_constant = context.error_variance, context.n_constant
        cov = ClosedForms.contrast_and_mean_cov(context.parameters.model.error_sd, fraction, n_constant)
        expected = np.diag([error_variance / (fraction * (1 - fraction) * n_constant), error_variance / n_constant])
        determinant = float(np.linalg.det(ClosedForms.contrast_and_mean_matrix(fraction)))
        passed = (np.allclose(cov, expected, rtol=config.b1_relative_tolerance, atol=config.b1_absolute_tolerance)
                  and abs(determinant + 1) < config.b1_determinant_tolerance)
        return [self.check(
            "contrast_and_mean", "covariance of (e_t, u_t) of equation (B.1) and determinant of the transformation",
            5806, dict(covariance=cov.tolist(), determinant=determinant),
            "Var(e) = sigma^2/[pi(1-pi)n], Var(u) = sigma^2/n, covariância nula, determinante -1", passed,
            f"numerical equality (relative tolerance {config.b1_relative_tolerance:g}, absolute "
            f"{config.b1_absolute_tolerance:g}; determinant {config.b1_determinant_tolerance:g})")]
