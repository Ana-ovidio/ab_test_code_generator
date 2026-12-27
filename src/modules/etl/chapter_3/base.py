"""Base of the pipelines of Chapter 3 (experiment sizing)."""
from src.modules.extractors.chapter_3.planning_parameters import PlanningParametersExtractor
from src.modules.transformers.chapter_3.formula_plan import FormulaPlanTransformer
from src.modules.validators.chapter_3.text_checks import CheckContext
from src.modules.etl.section_etl import SectionETL


class Chapter3ETL(SectionETL):
    """Extracts the planning parameters and computes, once, the designs of the formulas shared by the sections."""

    CHAPTER = "chapter_3"

    def __init__(self, profile="quick", config_path=None, output_root=None):
        super().__init__(profile=profile, output_root=output_root)
        self.config_path = config_path
        self.parameters = None
        self._planning_cache = None

    def extract(self):
        """Read and validate src/configs/chapter_3.toml for the profile."""
        self.parameters = PlanningParametersExtractor().extract(profile=self.profile, path=self.config_path)
        self._planning_cache = None
        self._start_manifest(self.parameters.raw, self.parameters.source)
        return self.parameters

    def planning(self):
        """Designs of the formulas and baseline dispersion (deterministic; computed on first use)."""
        self._require_extracted()
        if self._planning_cache is None:
            self._planning_cache = FormulaPlanTransformer().process_data(self.parameters)
            simulation = self.parameters.simulation
            self.manifest.record_seeds(baseline_dispersion=simulation.dispersion_seed)
            self.manifest.record_replicas(dispersion_trajectories=simulation.dispersion_trajectories)
        return self._planning_cache

    def check_context(self):
        return CheckContext.build(self.parameters, self.planning())
