"""Section 3.5: sizing with an unknown graph. Figure 3.7 and the planned powers with a candidate graph."""
from src.modules.etl.chapter_3.base import Chapter3ETL
from src.modules.transformers.chapter_3.figures import CandidateGraphFigure
from src.modules.transformers.chapter_3.predicted_power import PredictedPowerTransformer
from src.modules.validators.chapter_3.text_checks import Section35Validator
from src.utils.etl_output import ETLOutput


class UnknownGraphSizingETL(Chapter3ETL):
    SECTION = "section_3_5"

    def transform(self):
        planning, parameters = self.planning(), self.parameters
        plan = planning["plan"]
        candidate_graph = dict(kappa_fine=plan["kappa_fine"], T_robust=plan["T_robust"],
                               worst_case_durations=plan["graph_robust"],
                               predicted_power=PredictedPowerTransformer().process_data(planning, parameters))
        return ETLOutput(
            json={"section_3_5_candidate_graph": candidate_graph},
            figures={"fig_3_7_candidate_graph": CandidateGraphFigure().process_data(parameters)})

    def _reports(self, data):
        return [Section35Validator().validate(self.check_context())]
