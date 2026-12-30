"""Appendix A.5: correction of the filter in the numerical example, period 2 in exact fractions."""
from src.modules.calculators.reduced_model_filter import ExactFractions
from src.modules.etl.chapter_2.base import Chapter2ETL
from src.modules.transformers.chapter_2.filter_example import FilterExampleTransformer
from src.modules.validators.chapter_2.example_checks import AppendixA5Validator
from src.utils.etl_output import ETLOutput


class FilterCorrectionETL(Chapter2ETL):
    CHAPTER = "appendix_a"
    SECTION = "appendix_a_5"

    def transform(self):
        self._require_extracted()
        cfg = self.parameters.filter_example
        self.manifest.record_seeds(example_data=cfg.seed)
        self.manifest.record_replicas(realizations=1)
        transformer = FilterExampleTransformer()
        _, means = transformer.generate_data(cfg)
        mean_variance, level_shock_variance = transformer.variance_fractions(cfg)
        self.exact = ExactFractions.period_two(means, mean_variance, level_shock_variance)
        record = dict(means_of_periods_1_and_2=means[:2].tolist(), mean_variance=str(mean_variance),
                      level_shock_variance=str(level_shock_variance), **transformer.exact_record(self.exact))
        return ETLOutput(json={"appendix_a_5_period_2_fractions": record})

    def _reports(self, data):
        return [AppendixA5Validator().validate(self.exact)]
