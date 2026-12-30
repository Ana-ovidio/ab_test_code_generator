"""Section 2.1: simple A/B tests. Numerical example of Section 2.1.5 (difference in means)."""
from src.modules.etl.chapter_2.base import Chapter2ETL
from src.modules.transformers.chapter_2.numerical_examples import DifferenceInMeansExampleTransformer, to_json
from src.modules.validators.chapter_2.example_checks import Section215Validator
from src.utils.etl_output import ETLOutput


class SimpleAbTestsETL(Chapter2ETL):
    SECTION = "section_2_1"

    def transform(self):
        self._require_extracted()
        transformer = DifferenceInMeansExampleTransformer()
        self.example = transformer.process_data(self.parameters.linear_examples)
        return ETLOutput(json={"section_2_1_difference_in_means_example": to_json(self.example)},
                         text={"section_2_1_difference_in_means_example.txt": transformer.printed_text(self.example)})

    def _reports(self, data):
        return [Section215Validator().validate(self.example)]
