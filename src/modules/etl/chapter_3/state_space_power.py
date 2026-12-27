"""Section 3.2: power in the state space model without interference. Figure 3.3 and the designs of the example."""
from src.modules.etl.chapter_3.base import Chapter3ETL
from src.modules.transformers.chapter_3.figures import MdeBySampleFigure
from src.modules.validators.chapter_3.text_checks import Section321Validator, Section322Validator
from src.utils.etl_output import ETLOutput


class StateSpacePowerETL(Chapter3ETL):
    SECTION = "section_3_2"

    def transform(self):
        planning = self.planning()
        return ETLOutput(
            json={"section_3_2_planning": planning},
            figures={"fig_3_3_mde_by_sample": MdeBySampleFigure().process_data(planning, self.parameters)})

    def _reports(self, data):
        context, checks = self.check_context(), self.parameters.checks
        self.manifest.record_seeds(drawn_fractions=checks.drawn_fractions_seed)
        self.manifest.record_replicas(drawn_fractions=self.parameters.replicas.drawn_fractions)
        return [Section321Validator().validate(context), Section322Validator().validate(context)]
