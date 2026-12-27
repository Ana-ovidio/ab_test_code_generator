"""Validator of the Monte Carlo results of Section 3.6: structure and internal consistency.

It does not compare simulated rates with the text (that depends on the full profile and on a statistical
rule); it checks that the results are complete and that every accepted design does satisfy the constraints.
"""
from src.modules.transformers.chapter_3.report_rows import TABLE_ROWS
from src.utils.base_validator import BaseValidator, CheckResult, ValidationReport


class SimulationResultsValidator(BaseValidator):
    name = "section 3.6 simulation results"

    def __init__(self, parameters):
        super().__init__()
        self.parameters = parameters

    def validate(self, data, **kwargs):
        """data: dict with "comparison" and "constraints" (outputs of the two simulation transformers)."""
        checks = self._comparison_checks(data["comparison"]) + self._constraints_checks(data["constraints"])
        report = ValidationReport(name=self.name, checks=checks)
        if report.failed:
            self.logger.warning("simulation results checks that failed: %s", report.failed)
        self.logger.info(report.summary())
        return report

    @staticmethod
    def _check(identifier, description, computed, expected, passed, criterion):
        return CheckResult(id=identifier, description=description, reference="internal consistency",
                           computed=computed, expected=expected, passed=bool(passed), criterion=criterion)

    def _comparison_checks(self, comparison):
        scenarios = comparison["scenarios"]
        needed = sorted({pair for row in TABLE_ROWS for pair in (row.without_effect, row.with_effect) if pair})
        missing = [f"{scenario}/{key}" for scenario, key in needed
                   if scenario not in scenarios or key not in scenarios[scenario]]
        rates = [value["rate"] for summary in scenarios.values() for value in summary.values() if "rate" in value]
        reps = self.parameters.replicas
        expected_reps = {reps.simulation, reps.simulation_mle, reps.simulation_graph}
        found_reps = {value["reps"] for summary in scenarios.values() for value in summary.values()}
        return [
            self._check("comparison_rows_present", "every rate used by Table 3.6 and Figure 3.9 is in the results",
                        missing, [], not missing, "no missing scenario or analysis"),
            self._check("comparison_rates_in_unit_interval", "rejection rates between 0 and 1",
                        [min(rates), max(rates)], [0, 1], 0 <= min(rates) and max(rates) <= 1, "0 <= rate <= 1"),
            self._check("comparison_replicas", "number of replicas of each scenario is that of the profile",
                        sorted(found_reps), sorted(expected_reps), found_reps <= expected_reps, "subset")]

    def _constraints_checks(self, constraints):
        test = self.parameters.test
        durations = list(self.parameters.optimization.durations)
        records = [record for rows in constraints["frontier"].values() for record in rows]
        records += list(constraints["scenarios"].values())
        accepted = [record for record in records if record.get("accepted")]
        violating = [f"{record['scenario']} T={record['T']}" for record in accepted
                     if not (record["error_upper"] <= test.alpha and record["power_lower"] >= test.power)]
        below_normal = [f"{record['scenario']} T={record['T']}" for record in records
                        if record.get("c") is not None and record["c"] < test.normal_critical_value]
        frontier_durations = {name: [record["T"] for record in rows] for name, rows in constraints["frontier"].items()}
        return [
            self._check("accepted_designs_satisfy_constraints",
                        "every accepted design has the upper limit of the type I error <= alpha and the lower limit "
                        "of the power >= required power (equation (3.17))", violating, [], not violating,
                        "no accepted design violates a constraint"),
            self._check("critical_value_not_below_normal", "calibrated critical value never below z_{1-alpha/2}",
                        below_normal, [], not below_normal, "c >= normal critical value"),
            self._check("frontiers_cover_durations", "each frontier has one record per duration", frontier_durations,
                        dict(constant=durations, varying=durations),
                        all(found == durations for found in frontier_durations.values())
                        and set(frontier_durations) == {"constant", "varying"}, "equality")]
