"""Section 3.4: sizing with a known graph. Table 3.3 and Figure 3.6."""
from src.modules.etl.chapter_3.base import Chapter3ETL
from src.modules.transformers.chapter_3.figures import KnownGraphFigure
from src.modules.transformers.chapter_3.tables import GraphStandardErrorsTable
from src.modules.validators.chapter_3.text_checks import Section34Validator
from src.utils.etl_output import ETLOutput


class KnownGraphSizingETL(Chapter3ETL):
    SECTION = "section_3_4"

    def transform(self):
        planning, parameters = self.planning(), self.parameters
        table = GraphStandardErrorsTable()
        known_graph = dict(T_graph=planning["plan"]["T_graph"], durations=planning["plan"]["graph"],
                           planned_standard_errors=table.rows(parameters))
        return ETLOutput(
            json={"section_3_4_known_graph": known_graph},
            tables={"tab_3_3_graph_standard_errors": table.process_data(parameters)},
            figures={"fig_3_6_known_graph": KnownGraphFigure().process_data(planning, parameters)})

    def _reports(self, data):
        return [Section34Validator().validate(self.check_context())]
