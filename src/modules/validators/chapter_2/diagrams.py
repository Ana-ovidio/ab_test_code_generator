"""Validators of the two diagrams of Chapter 2: the texts of Figure 2.1 and the decomposition of Figure A.1."""
import numpy as np

from src.utils.base_validator import BaseValidator, CheckResult, ValidationReport

TEXT = "dissertacao_AnaOvidio.txt"


class ChapterOrganizationValidator(BaseValidator):
    name = "figure 2.1 texts"
    SECTIONS = ("2.1", "2.2", "2.3", "2.4")          # sections of the row of boxes (lines 1152 to 1165)
    COMPARISON_SECTION = "2.5"                       # line 1166

    def validate(self, data, **kwargs):
        """data: DiagramData. Each box names its section, in the order of the chapter."""
        figure = data.figure_2_1
        named = [next((s for s in self.SECTIONS if f"Seção {s}" in text), None) for text in figure["sections"]]
        checks = [
            CheckResult(id="figure_2_1_sections_in_order", description="one box per section, in the order of the "
                        "chapter", reference=f"{TEXT}:1152", computed=named, expected=list(self.SECTIONS),
                        passed=named == list(self.SECTIONS), criterion="equality"),
            CheckResult(id="figure_2_1_comparison_box", description="the lower box is the simulation section",
                        reference=f"{TEXT}:1166", computed=figure["comparison"],
                        expected=f"Seção {self.COMPARISON_SECTION}",
                        passed=f"Seção {self.COMPARISON_SECTION}" in figure["comparison"], criterion="contains")]
        report = ValidationReport(name=self.name, checks=checks)
        self.logger.info(report.summary())
        return report


class ProjectionDecompositionValidator(BaseValidator):
    """The vectors drawn in Figure A.1 satisfy equation (A.7) and the properties of P_Z and M_Z."""

    name = "figure A.1 decomposition"

    def validate(self, data, tolerance=1e-12, z=None, **kwargs):
        """data: ProjectionDecomposition; z: the matrix whose columns span col(Z)."""
        def largest(matrix):
            return float(np.max(np.abs(matrix)))

        projector, annihilator = data.projector, data.annihilator
        items = [
            ("w_equals_projection_plus_residual", "W = P_Z W + M_Z W (equation (A.7))", 6107,
             largest(data.vector - data.projection - data.residual)),
            ("residual_orthogonal_to_columns", "Z' M_Z W = 0: the residual is orthogonal to col(Z)", 6111,
             largest(np.asarray(z).T @ data.residual)),
            ("projection_orthogonal_to_residual", "(P_Z W)' (M_Z W) = 0", 6129,
             abs(float(data.projection @ data.residual))),
            ("projector_idempotent", "P_Z P_Z = P_Z", 6105, largest(projector @ projector - projector)),
            ("annihilator_symmetric_idempotent", "M_Z is symmetric and idempotent", 6114,
             max(largest(annihilator - annihilator.T), largest(annihilator @ annihilator - annihilator)))]
        checks = [CheckResult(id=identifier, description=description, reference=f"{TEXT}:{line}", computed=value,
                              expected=0.0, passed=value < tolerance, criterion=f"absolute value below {tolerance:g}")
                  for identifier, description, line, value in items]
        report = ValidationReport(name=self.name, checks=checks)
        if report.failed:
            self.logger.warning("decomposition checks that failed: %s", report.failed)
        self.logger.info(report.summary())
        return report
