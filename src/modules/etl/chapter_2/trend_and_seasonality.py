"""Section 2.2: trend and seasonality in the metric. Numerical example of Section 2.2.3 (Frisch-Waugh-Lovell)."""
from src.modules.etl.chapter_2.base import Chapter2ETL
from src.modules.transformers.chapter_2.numerical_examples import FrischWaughLovellExampleTransformer, to_json
from src.modules.validators.chapter_2.example_checks import Section223Validator
from src.utils.etl_output import ETLOutput


class TrendAndSeasonalityETL(Chapter2ETL):
    SECTION = "section_2_2"

    def transform(self):
        self._require_extracted()
        transformer = FrischWaughLovellExampleTransformer()
        self.example = transformer.process_data(self.parameters.linear_examples)
        return ETLOutput(json={"section_2_2_frisch_waugh_lovell_example": to_json(self.example)},
                         text={"section_2_2_frisch_waugh_lovell_example.txt": transformer.printed_text(self.example)})

    def _reports(self, data):
        return [Section223Validator().validate(self.example)]
