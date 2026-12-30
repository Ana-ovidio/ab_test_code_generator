"""Results of the simulation study of Section 2.5: the four CSV files, saved or written by the simulation.

"saved" reads the files of the original run in src/data/chapter_2 (the numbers of the tables of the text);
"simulation" reads the files written by the simulation in the results folder of the profile.
"""
from dataclasses import dataclass
from pathlib import Path

from src.hooks.csv_hook import CsvHook
from src.hooks.toml_hook import ConfigurationError
from src.modules.extractors.chapter_2.study_parameters import RESULT_SOURCES
from src.utils.base_extractor import BaseExtractor
from src.utils.paths import PROJECT_ROOT


@dataclass(frozen=True)
class StudyResults:
    """The four tables of the study, where they came from and whether they compare with the text."""

    tables: dict        # {block: {column: numpy vector}}
    paths: dict         # {block: Path}
    source: str         # "saved" or "simulation"
    comparable: bool    # True if the numbers are those of the full study (saved, or simulation in the full profile)


class StudyResultsExtractor(BaseExtractor):
    BLOCKS = ("daily", "replicas", "check", "sensitivity")
    SAVED_FILES = {"daily": "daily_estimates.csv", "replicas": "replicas.csv", "check": "optimization_check.csv",
                   "sensitivity": "sensitivity.csv"}
    SIMULATION_FILES = {"daily": "section_2_5_daily_estimates.csv", "replicas": "section_2_5_replicas.csv",
                        "check": "section_2_5_optimization_check.csv",
                        "sensitivity": "section_2_5_sensitivity.csv"}

    def __init__(self):
        super().__init__()
        self.hook = CsvHook()

    @staticmethod
    def saved_folder(parameters):
        folder = Path(parameters.sources.saved_results_folder)
        return folder if folder.is_absolute() else PROJECT_ROOT / folder

    @classmethod
    def paths(cls, parameters, source, results_folder=None):
        """Path of the four CSV files of the study, by source ("saved" or "simulation")."""
        if source not in RESULT_SOURCES:
            raise ConfigurationError(f"unknown results source: {source!r}; use one of {RESULT_SOURCES}")
        if source == "saved":
            if parameters.profile != "full":
                raise ConfigurationError(
                    "the saved results require the full profile: they have the replicas of the chapter, and the "
                    "tables use the replicas of the profile")
            folder = cls.saved_folder(parameters)
            return {block: folder / name for block, name in cls.SAVED_FILES.items()}
        if results_folder is None:
            raise ConfigurationError("the source 'simulation' needs the results folder")
        return {block: Path(results_folder) / name for block, name in cls.SIMULATION_FILES.items()}

    @staticmethod
    def is_comparable(parameters, source):
        return source == "saved" or parameters.profile == "full"

    def extract(self, parameters, source=None, results_folder=None, **kwargs):
        """Read the four files. source: None uses the default of the profile (replicas.results_source)."""
        source = source or parameters.replicas.results_source
        paths = self.paths(parameters, source, results_folder)
        tables = {block: self.hook.read(path) for block, path in paths.items()}
        self.logger.info("study results read from %s (%s)", source, paths["replicas"].parent)
        return StudyResults(tables=tables, paths=paths, source=source,
                            comparable=self.is_comparable(parameters, source))
