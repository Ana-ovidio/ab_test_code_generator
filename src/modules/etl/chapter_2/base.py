"""Base of the pipelines of Chapter 2 (A/B tests without interference) and of Appendix A."""
from src.modules.etl.section_etl import SectionETL
from src.modules.extractors.chapter_2.study_parameters import StudyParametersExtractor


class Chapter2ETL(SectionETL):
    """Extracts the planning values of the chapter, shared by every section."""

    CHAPTER = "chapter_2"

    def __init__(self, profile="quick", config_path=None, output_root=None):
        super().__init__(profile=profile, output_root=output_root)
        self.config_path = config_path
        self.parameters = None

    def extract(self):
        """Read and validate src/configs/chapter_2.toml for the profile."""
        self.parameters = StudyParametersExtractor().extract(profile=self.profile, path=self.config_path)
        self._start_manifest(self.parameters.raw, self.parameters.source)
        return self.parameters
