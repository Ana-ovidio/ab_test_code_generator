"""Section 2.3: trend and seasonality as latent variables. Numerical example of the Kalman filter
(Section 2.3.5): Tables 2.2 and 2.3 and Figures 2.2 and 2.3."""
from src.modules.calculators.reduced_model_filter import ReducedModelFilter
from src.modules.etl.chapter_2.base import Chapter2ETL
from src.modules.transformers.chapter_2.example_figures import FilterExampleEffectFigure, FilterExampleSeriesFigure
from src.modules.transformers.chapter_2.example_tables import FilterExampleDataTable, FilterExampleFilterTable
from src.modules.transformers.chapter_2.filter_example import FilterExampleTransformer
from src.modules.validators.chapter_2.example_checks import Section235Validator
from src.utils.etl_output import ETLOutput


class LatentTrendAndSeasonalityETL(Chapter2ETL):
    SECTION = "section_2_3"

    def transform(self):
        self._require_extracted()
        cfg = self.parameters.filter_example
        self.manifest.record_seeds(example_data=cfg.seed, varying_group_sizes=cfg.group_sizes_seed,
                                   previous_periods=cfg.seed + cfg.previous_periods_seed_increment)
        self.manifest.record_replicas(realizations=1)
        transformer = FilterExampleTransformer()
        self.results = results = transformer.process_data(cfg)
        variance, gain_sum, periods = ReducedModelFilter.steady_state(
            cfg.mean_variance, cfg.level_shock_variance, cfg.steady_state_tolerance, cfg.steady_state_maximum_periods)
        record = transformer.as_record(results)
        record["steady_state"] = dict(level_variance=variance, level_gain_sum=gain_sum, periods=periods)
        trajectory = results.trajectory
        return ETLOutput(
            json={"section_2_3_filter_example": record},
            tables={"tab_2_2_filter_example_data": FilterExampleDataTable().process_data(results.level, results.means),
                    "tab_2_3_filter_example_filter": FilterExampleFilterTable().process_data(trajectory)},
            figures={"fig_2_2_filter_example_series": FilterExampleSeriesFigure().process_data(
                         results.level, results.means, trajectory, cfg.effect),
                     "fig_2_3_filter_example_effect_and_variances": FilterExampleEffectFigure().process_data(
                         results.means, trajectory, cfg.effect, cfg.interval_quantile)})

    def _reports(self, data):
        return [Section235Validator().validate((self.results, self.parameters.filter_example))]
