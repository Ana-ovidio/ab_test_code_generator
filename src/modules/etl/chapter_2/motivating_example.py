"""Opening of Chapter 2: motivating example (numbers of the running text) and Figure 2.1 (organization)."""
from src.modules.etl.chapter_2.base import Chapter2ETL
from src.modules.extractors.chapter_2.diagram_data import DiagramDataExtractor
from src.modules.transformers.chapter_2.diagrams import ChapterOrganizationFlowchart
from src.modules.transformers.chapter_2.numerical_examples import MotivatingExampleTransformer, to_json
from src.modules.validators.chapter_2.diagrams import ChapterOrganizationValidator
from src.modules.validators.chapter_2.example_checks import MotivatingExampleValidator
from src.utils.etl_output import ETLOutput


class MotivatingExampleETL(Chapter2ETL):
    SECTION = "section_2_0"

    def __init__(self, profile="quick", config_path=None, texts_path=None, output_root=None):
        super().__init__(profile=profile, config_path=config_path, output_root=output_root)
        self.texts_path = texts_path
        self.texts = None

    def extract(self):
        """Read the planning values and the texts of the organization flowchart."""
        super().extract()
        self.texts = DiagramDataExtractor().extract(path=self.texts_path)
        self.manifest.note(f"flowchart texts read from {self.manifest.portable(self.texts.source)}")
        return self.parameters

    def transform(self):
        self._require_extracted()
        transformer = MotivatingExampleTransformer()
        self.example = transformer.process_data(self.parameters.motivating_example)
        return ETLOutput(json={"section_2_0_motivating_example": to_json(self.example)},
                         text={"section_2_0_motivating_example.txt": transformer.printed_text(self.example)},
                         figures={"fig_2_1_chapter_organization": ChapterOrganizationFlowchart().process_data(self.texts)})

    def _reports(self, data):
        return [MotivatingExampleValidator().validate((self.example, self.parameters.motivating_example)),
                ChapterOrganizationValidator().validate(self.texts)]
