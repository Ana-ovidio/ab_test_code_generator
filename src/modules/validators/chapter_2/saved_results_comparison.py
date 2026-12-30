"""Validator of the redone simulation of Section 2.5 against the saved results of the original run.

The maximum likelihood estimates change with the compiler of the filter core, so the acceptance rule is that of
the [comparison] section of the configuration: equality within a tolerance in the columns without optimization
and, in the full profile, the measures of the tables within the stated margins.
"""
from src.utils.base_validator import BaseValidator, CheckResult, ValidationReport


class SavedResultsComparisonValidator(BaseValidator):
    name = "section 2.5 redone simulation against saved results"

    def validate(self, data, **kwargs):
        """data: output of SavedResultsComparisonTransformer."""
        divergences = data["divergences"]
        check = CheckResult(
            id="redone_simulation_matches_saved_results",
            description="the redone simulation agrees with the saved results within the acceptance rule",
            reference="src/data/chapter_2", computed=divergences, expected=[], passed=not divergences,
            criterion="no divergence (columns without optimization within the tolerance; in the full profile, "
                      "measures of the tables within the margins of the [comparison] section)")
        report = ValidationReport(name=self.name, checks=[check])
        if report.failed:
            self.logger.warning("redone simulation outside the acceptance rule: %s", divergences)
        return report
