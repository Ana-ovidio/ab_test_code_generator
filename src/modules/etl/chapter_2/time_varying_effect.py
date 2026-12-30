"""Section 2.4: treatment effect that varies in time. Half-life of equation (2.40)."""
from src.modules.calculators.mean_reversion import MeanReversion
from src.modules.etl.chapter_2.base import Chapter2ETL
from src.modules.validators.chapter_2.example_checks import Section24Validator
from src.utils.etl_output import ETLOutput


class TimeVaryingEffectETL(Chapter2ETL):
    SECTION = "section_2_4"

    def transform(self):
        self._require_extracted()
        persistence = self.parameters.text_numbers.half_life_persistence
        self.half_life = MeanReversion.half_life(persistence)
        remaining = [persistence ** periods for periods in (1, 2)]
        return ETLOutput(json={"section_2_4_half_life": dict(persistence=persistence, half_life=self.half_life,
                                                             remaining_after_one_and_two_periods=remaining)})

    def _reports(self, data):
        return [Section24Validator().validate(self.half_life)]
