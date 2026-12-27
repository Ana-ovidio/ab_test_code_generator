"""Summaries of the results quoted in the running text of Section 3.6.

Computes, from the comparison, the constraints and the predicted powers, the ranges, means, counts and
conditional rates the text reports. Only the full profile can be compared with the text; in the quick profile
the same summaries are computed to test the chain.
"""
from src.modules.transformers.chapter_3.report_rows import TABLE_ROWS, FrontierRows
from src.utils.base_transformer import BaseTransformer

TEXT = "dissertacao_AnaOvidio.md"


class SummariesTransformer(BaseTransformer):
    MLE_SCENARIOS = {"without_novelty": ("varying_fluct_H0_mle", "varying_fluct_H1_mle"),
                     "with_novelty": ("varying_novelty_H0_mle", "varying_novelty_H1_mle")}

    def __init__(self, parameters):
        super().__init__()
        self.parameters = parameters

    def process_data(self, simulation, constraints, predicted):
        parameters = self.parameters
        quantile, alpha = parameters.test.limits_quantile, parameters.test.alpha
        fine_block = parameters.graph.fine_block
        accepted = {name: dict(accepted=record.get("accepted", False), n=record.get("n"), T=record.get("T_final"),
                               c=record.get("c"), cost=record.get("cost"), checks=len(record.get("steps", [])),
                               reason=record.get("reason"))
                    for name, record in constraints["scenarios"].items()}
        return dict(
            comparable_with_the_text=parameters.profile == "full",
            frontiers=self.frontiers_summary(constraints, quantile, alpha),
            constraint_scenarios=accepted,
            maximum_likelihood=self.mle_summary(simulation),
            mean_global_estimate_fine_candidate=simulation["scenarios"]["graph_H1"][f"est_global_m{fine_block}"],
            planned_powers=self.planned_powers_in_interval(simulation, predicted, quantile),
            printed_in_the_text=self.printed_in_the_text())

    # ------------------------------------------------------------------ frontiers
    @staticmethod
    def _range(values):
        """Minimum, maximum and mean of a list; None if the list is empty."""
        values = list(values)
        if not values:
            return None
        return dict(minimum=min(values), maximum=max(values), mean=sum(values) / len(values), count=len(values))

    def frontier_summary(self, frontier, quantile, alpha):
        """Summaries of one frontier of the constraints results (text line 4928).

        Over the durations with a starting point (feasible by the formulas): initial type I error and power
        with 1.96 and how many 95% intervals of the type I error lie above alpha. Over the accepted designs:
        increase of n over n(0), total of units, critical value, limits of equation (3.17), number of checks
        and the design of smallest cost.
        """
        with_start = [r for r in frontier if "initial_error" in r]
        accepted = [r for r in frontier if r.get("accepted")]
        increases = {str(r["T"]): r["n"] / r["initial"][0] - 1.0 for r in accepted}
        cheapest = min(accepted, key=FrontierRows.final_cost_and_duration) if accepted else None
        return dict(
            durations_with_start=[r["T"] for r in with_start],
            accepted_durations=[r["T"] for r in accepted],
            initial_error=self._range(r["initial_error"][0] for r in with_start),
            initial_power=self._range(r["initial_power"][0] for r in with_start if r.get("initial_power")),
            initial_errors_with_interval_above_alpha=[
                r["T"] for r in with_start if r["initial_error"][0] - quantile * r["initial_error"][1] > alpha],
            n_increase_by_duration=increases,
            n_increase=self._range(increases.values()),
            total_units=self._range(r["n"] * r["T_final"] for r in accepted),
            critical_value=self._range(r["c"] for r in accepted),
            error_upper_limit=self._range(r["error_upper"] for r in accepted),
            power_lower_limit=self._range(r["power_lower"] for r in accepted),
            checks_by_duration={str(r["T"]): len(r["steps"]) for r in frontier if r.get("steps")},
            smallest_cost=None if cheapest is None else dict(T=cheapest["T_final"], n=cheapest["n"],
                                                             cost=cheapest["cost"]),
            cost_by_duration={str(r["T"]): r["cost"] for r in accepted})

    def frontiers_summary(self, constraints, quantile, alpha):
        """Summaries of the two frontiers and of the pooled points (the "14 intervals" of the text, line 4928)."""
        by_frontier = {name: self.frontier_summary(constraints["frontier"].get(name, []), quantile, alpha)
                       for name in ("constant", "varying")}
        everything = [r for name in ("constant", "varying") for r in constraints["frontier"].get(name, [])]
        with_start = [r for r in everything if "initial_error" in r]
        accepted = [r for r in everything if r.get("accepted")]
        pooled = dict(
            starting_points=len(with_start),
            initial_error=self._range(r["initial_error"][0] for r in with_start),
            initial_power=self._range(r["initial_power"][0] for r in with_start if r.get("initial_power")),
            error_intervals_above_alpha=sum(r["initial_error"][0] - quantile * r["initial_error"][1] > alpha
                                            for r in with_start),
            critical_value=self._range(r["c"] for r in accepted),
            error_upper_limit=self._range(r["error_upper"] for r in accepted),
            power_lower_limit=self._range(r["power_lower"] for r in accepted),
            accepted_at_first_check=sum(len(r["steps"]) == 1 for r in accepted),
            accepted_designs=len(accepted))
        return dict(by_frontier=by_frontier, pooled=pooled)

    # ------------------------------------------------------------------ maximum likelihood
    def mle_diagnostics(self, scenario):
        """Diagnostics of the maximum likelihood in one scenario with estimated hyperparameters (line 4982).

        Rejection rate within the replicas with sigma_xi estimated below the threshold: joint rate divided by
        the fraction of those replicas. Outside them: (total rate - joint rate) / (1 - fraction).
        """
        zero_fraction = scenario["mle_zero_shock_sd"]["rate"]
        joint = scenario["ss_varying_mle_and_zero_shock_sd"]["rate"]
        total = scenario["ss_varying_mle"]["rate"]
        inside = joint / zero_fraction if zero_fraction > 0 else None
        outside = (total - joint) / (1 - zero_fraction) if zero_fraction < 1 else None
        if inside is None or outside is None:
            self.logger.warning("conditional rate undefined: fraction of zero sigma_xi equal to %s", zero_fraction)
        return dict(replicas=scenario["ss_varying_mle"]["reps"], convergence=scenario["mle_converged"]["rate"],
                    zero_shock_sd_fraction=zero_fraction, rejection_rate=total, joint_rate=joint,
                    rate_inside_zero_shock_sd=inside, rate_outside_zero_shock_sd=outside,
                    mean_phi=scenario["est_phi"]["mean"])

    @staticmethod
    def _pool(a, b):
        """Diagnostics of two scenarios pooled, weighted by the number of replicas."""
        reps = a["replicas"] + b["replicas"]

        def mean(key):
            return (a[key] * a["replicas"] + b[key] * b["replicas"]) / reps

        fraction, total, joint = mean("zero_shock_sd_fraction"), mean("rejection_rate"), mean("joint_rate")
        return dict(replicas=reps, convergence=mean("convergence"), zero_shock_sd_fraction=fraction,
                    rejection_rate=total, joint_rate=joint,
                    rate_inside_zero_shock_sd=joint / fraction if fraction > 0 else None,
                    rate_outside_zero_shock_sd=(total - joint) / (1 - fraction) if fraction < 1 else None,
                    mean_phi=mean("mean_phi"))

    def mle_summary(self, simulation):
        """Diagnostics in the four scenarios with estimated hyperparameters and in the three variants.

        The text (line 4982) does not say whether the numbers come from the replicas without effect, with
        effect or both, so the three variants are recorded. The variant marked as main is that of the replicas
        without effect (the passage is about the type I error); this is a choice of the code, not a statement
        of the text.
        """
        scenarios = simulation["scenarios"]
        variants = {}
        for label, (without_effect, with_effect) in self.MLE_SCENARIOS.items():
            d_without = self.mle_diagnostics(scenarios[without_effect])
            d_with = self.mle_diagnostics(scenarios[with_effect])
            variants[label] = dict(without_effect=d_without, with_effect=d_with, pooled=self._pool(d_without, d_with))
        convergences = [variants[r][v]["convergence"] for r in variants for v in ("without_effect", "with_effect")]
        return dict(variants=variants, main_variant="without_effect",
                    main_variant_criterion=(
                        "choice of the code, not information from the text: fractions of zero sigma_xi, "
                        "conditional rates and means of phi on the replicas without effect; convergence by the "
                        "minimum and the maximum of the four scenarios (without and with novelty, without and "
                        "with effect)"),
                    convergence=dict(minimum=min(convergences), maximum=max(convergences)))

    # ------------------------------------------------------------------ planned powers
    @staticmethod
    def planned_powers_in_interval(simulation, predicted, quantile):
        """How many planned powers of Table 3.6 belong to the 95% interval of the simulated rate (line 4982).

        Rows of Table 3.6 with a prediction, without those of estimated hyperparameters; it belongs if
        |planned - rate| <= quantile * standard error (criterion of line 4892).
        """
        scenarios, rows = simulation["scenarios"], []
        for row in TABLE_ROWS:
            if row.prediction is None or row.estimated_hyperparameters:
                continue
            scenario, key = row.with_effect
            rate = scenarios[scenario][key]
            planned = predicted[row.prediction]
            rows.append(dict(scenario=scenario, analysis=key, planned=planned, rate=rate["rate"], se=rate["se"],
                             inside=abs(planned - rate["rate"]) <= quantile * rate["se"]))
        return dict(rows=rows, total=len(rows), inside_interval=sum(r["inside"] for r in rows),
                    outside_interval=[f"{r['scenario']}/{r['analysis']}" for r in rows if not r["inside"]])

    @staticmethod
    def printed_in_the_text():
        """Values printed in the text for each summary, with the line (to compare with the full profile only).

        The quotes are kept in Portuguese, as printed.
        """
        return {
            f"{TEXT}:4928": dict(
                calibrated_critical_value="entre 2,03 e 2,11",
                n_increase_constant_effect="entre 11% e 16%", total_units_constant_effect="entre 7.840 e 8.288",
                smallest_cost_constant_effect="T = 7, n = 1.120",
                n_increase_varying_effect="20% a 27% entre 28 e 56 períodos; 61% em T = 21",
                smallest_cost_varying_effect="T = 42, n = 364, J = 23.688; diferença de 28 para T = 49",
                error_upper_limit="entre 0,039 e 0,048", power_lower_limit="entre 0,812 e 0,824",
                initial_error="entre 0,047 e 0,055, média 0,052", initial_power="entre 0,797 e 0,808",
                error_intervals_above_alpha="três dos 14", mean_critical_value="2,07",
                checks="todos aceitos na primeira verificação",
                cost_estimated_hyperparameters="J = 39.200 (T = 56, n = 500), diante de 23.968"),
            f"{TEXT}:4982": dict(
                convergence="98,6% a 99,5%", zero_shock_sd_fraction="36% sem novidade e 43% com novidade",
                rate_inside_zero_shock_sd="0,28 e 0,31", rate_outside_zero_shock_sd="0,09 e 0,11",
                mean_phi="0,35 sem novidade e 0,56 com novidade",
                mean_global_estimate_fine_candidate="0,144", planned_powers="dez de doze no intervalo")}
