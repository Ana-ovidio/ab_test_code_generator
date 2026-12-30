"""Validator of the texts of the flowcharts (Figures 3.1 and 3.5)."""
from src.utils.run_manifest import RunManifest
from src.utils.base_validator import BaseValidator, CheckResult, ValidationReport


class FlowchartTextsValidator(BaseValidator):
    name = "flowchart texts"
    EXPECTED_STEPS = 7          # Figure 3.1 has seven numbered steps

    def validate(self, data, figures=("figure_3_1", "figure_3_5"), **kwargs):
        """data: FlowchartTexts. Checks that no text is empty and that Figure 3.1 has its seven steps."""
        checks = []
        for figure in figures:
            texts = getattr(data, figure)
            flat = [text for value in texts.values() for text in (value if isinstance(value, list) else [value])]
            empty = [text for text in flat if not str(text).strip()]
            checks.append(CheckResult(
                id=f"{figure}_texts_not_empty", description=f"every box and label of {figure} has a text",
                reference=RunManifest.portable(data.source), computed=len(flat) - len(empty), expected=len(flat), passed=not empty,
                criterion="no empty text"))
        if "figure_3_1" in figures:
            steps = len(data.figure_3_1["steps"])
            checks.append(CheckResult(
                id="figure_3_1_steps", description="number of steps of the procedure", reference=RunManifest.portable(data.source),
                computed=steps, expected=self.EXPECTED_STEPS, passed=steps == self.EXPECTED_STEPS,
                criterion="equality"))
        return ValidationReport(name=self.name, checks=checks)
