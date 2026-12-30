"""Appendix A.3: estimator with trend and seasonality. Figure A.1, the decomposition of equation (A.7)."""
import numpy as np

from src.modules.etl.section_etl import SectionETL
from src.modules.extractors.chapter_2.diagram_data import DiagramDataExtractor
from src.modules.transformers.chapter_2.diagrams import ProjectionDiagram
from src.modules.validators.chapter_2.diagrams import ProjectionDecompositionValidator
from src.utils.etl_output import ETLOutput


class ProjectionDecompositionETL(SectionETL):
    """The figure has no numbers in the text: Z and W are fixed values of the configuration (a choice)."""

    CHAPTER = "appendix_a"
    SECTION = "appendix_a_3"

    def __init__(self, profile="quick", data_path=None, output_root=None):
        super().__init__(profile=profile, output_root=output_root)
        self.data_path = data_path
        self.texts = None
        self.decomposition = None

    def extract(self):
        """Read the texts and the fixed data of the diagram."""
        self.texts = DiagramDataExtractor().extract(path=self.data_path)
        self._start_manifest(self.texts.raw, self.texts.source)
        self.manifest.note("Z and W of Figure A.1 are fixed values chosen for the drawing; the text gives none")
        return self.texts

    def transform(self):
        self._require_extracted()
        figure, self.decomposition = ProjectionDiagram().process_data(self.texts)
        record = {name: getattr(self.decomposition, name).tolist()
                  for name in ("vector", "projection", "residual", "projector", "annihilator")}
        record["z"] = np.array(self.texts.figure_a_1["z_columns"]).T.tolist()
        return ETLOutput(json={"appendix_a_3_projection": record}, figures={"fig_a_1_projection": figure})

    def _reports(self, data):
        figure = self.texts.figure_a_1
        return [ProjectionDecompositionValidator().validate(
            self.decomposition, tolerance=figure["identity_tolerance"], z=np.array(figure["z_columns"]).T)]
