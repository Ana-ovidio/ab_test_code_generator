"""Section 3.3: optimization problem and solution method. Table 3.2 and Figures 3.4 and 3.5."""
from src.modules.etl.chapter_3.base import Chapter3ETL
from src.modules.extractors.chapter_3.flowchart_texts import FlowchartTextsExtractor
from src.modules.transformers.chapter_3.figures import FrontierFigure
from src.modules.transformers.chapter_3.flowcharts import AlgorithmFlowchart
from src.modules.transformers.chapter_3.report_rows import FrontierRows
from src.modules.transformers.chapter_3.tables import FrontierTable
from src.modules.validators.chapter_3.flowchart_texts import FlowchartTextsValidator
from src.modules.validators.chapter_3.text_checks import Section33Validator, Section331Validator
from src.utils.etl_output import ETLOutput


class OptimizationProblemETL(Chapter3ETL):
    SECTION = "section_3_3"

    def __init__(self, profile="quick", config_path=None, texts_path=None, output_root=None):
        super().__init__(profile=profile, config_path=config_path, output_root=output_root)
        self.texts_path = texts_path
        self.texts = None

    def extract(self):
        """Read the planning parameters and the texts of the algorithm flowchart."""
        super().extract()
        self.texts = FlowchartTextsExtractor().extract(path=self.texts_path)
        self.manifest.note(f"flowchart texts read from {self.manifest.portable(self.texts.source)}")
        return self.parameters

    def transform(self):
        planning, parameters = self.planning(), self.parameters
        constant, varying = FrontierRows.with_cost(planning, parameters.optimization.period_cost)
        frontiers = dict(
            constant=constant, varying=varying,
            smallest_cost={name: min((row for row in rows if row["feasible"]), key=FrontierRows.cost_and_duration)
                           for name, rows in (("constant", constant), ("varying", varying))})
        return ETLOutput(
            json={"section_3_3_frontiers": frontiers},
            tables={"tab_3_2_frontier": FrontierTable().process_data(planning, parameters)},
            figures={"fig_3_4_frontier": FrontierFigure().process_data(planning, parameters),
                     "fig_3_5_algorithm": AlgorithmFlowchart().process_data(self.texts)})

    def _reports(self, data):
        context = self.check_context()
        return [Section33Validator().validate(context), Section331Validator().validate(context),
                FlowchartTextsValidator().validate(self.texts, figures=("figure_3_5",))]
