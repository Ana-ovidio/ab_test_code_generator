"""Section 3.1: power, significance and minimum detectable effect. Figure 3.2."""
from scipy.stats import norm

from src.modules.calculators.closed_forms import ClosedForms
from src.modules.calculators.power import ZTest
from src.modules.etl.chapter_3.base import Chapter3ETL
from src.modules.transformers.chapter_3.figures import PowerMdeFigure
from src.modules.validators.chapter_3.text_checks import Section31Validator
from src.utils.etl_output import ETLOutput


class PowerAndMdeETL(Chapter3ETL):
    SECTION = "section_3_1"

    def transform(self):
        self._require_extracted()
        test = self.parameters.test
        quantities = dict(
            alpha=test.alpha, power=test.power,
            alpha_quantile=float(norm.ppf(1 - test.alpha / 2)), power_quantile=float(norm.ppf(test.power)),
            quantile_sum=float(ZTest.quantile_sum(test.alpha, test.power)),
            neglected_term=float(ZTest.neglected_term(test.alpha, test.power)),
            per_group_rule_of_16=float(ClosedForms.per_group_rule_of_16(test.alpha, test.power)))
        return ETLOutput(json={"section_3_1_quantities": quantities},
                         figures={"fig_3_2_power_mde": PowerMdeFigure().process_data(self.parameters)})

    def _reports(self, data):
        return [Section31Validator().validate(self.check_context())]
