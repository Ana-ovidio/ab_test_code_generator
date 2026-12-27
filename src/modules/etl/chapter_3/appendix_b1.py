"""Appendix B.1: contrast and period mean. Checks the identity of equation (B.1)."""
import numpy as np

from src.modules.calculators.closed_forms import ClosedForms
from src.modules.etl.chapter_3.base import Chapter3ETL
from src.modules.validators.chapter_3.text_checks import AppendixB1Validator
from src.utils.etl_output import ETLOutput


class ContrastAndPeriodMeanETL(Chapter3ETL):
    CHAPTER = "appendix_b"
    SECTION = "section_b_1"

    def transform(self):
        planning, model = self.planning(), self.parameters.model
        n = planning["plan"]["n_constant"]
        matrix = ClosedForms.contrast_and_mean_matrix(model.treated_fraction)
        covariance = ClosedForms.contrast_and_mean_cov(model.error_sd, model.treated_fraction, n)
        return ETLOutput(json={"section_b_1_contrast_and_mean": dict(
            n=n, transformation=matrix.tolist(), determinant=float(np.linalg.det(matrix)),
            covariance=covariance.tolist())})

    def _reports(self, data):
        return [AppendixB1Validator().validate(self.check_context())]
