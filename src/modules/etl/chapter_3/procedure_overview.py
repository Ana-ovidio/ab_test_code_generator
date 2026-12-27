"""Opening of Chapter 3: Figure 3.1, the sizing procedure in seven steps."""
from src.modules.extractors.chapter_3.flowchart_texts import FlowchartTextsExtractor
from src.modules.transformers.chapter_3.flowcharts import ProcedureFlowchart
from src.modules.validators.chapter_3.flowchart_texts import FlowchartTextsValidator
from src.utils.etl_output import ETLOutput
from src.modules.etl.section_etl import SectionETL


class ProcedureOverviewETL(SectionETL):
    CHAPTER = "chapter_3"
    SECTION = "section_3_0"

    def __init__(self, profile="quick", texts_path=None, output_root=None):
        super().__init__(profile=profile, output_root=output_root)
        self.texts_path = texts_path
        self.texts = None

    def extract(self):
        """Read the texts of the flowcharts."""
        self.texts = FlowchartTextsExtractor().extract(path=self.texts_path)
        self._start_manifest(self.texts.raw, self.texts.source)
        return self.texts

    def transform(self):
        self._require_extracted()
        return ETLOutput(figures={"fig_3_1_procedure": ProcedureFlowchart().process_data(self.texts)})

    def _reports(self, data):
        return [FlowchartTextsValidator().validate(self.texts, figures=("figure_3_1",))]
