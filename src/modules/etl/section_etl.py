"""Base of the pipelines that reproduce one section of the dissertation.

It adds to BaseETL what every section needs: output folders by profile, the run manifest, a validate step that
merges the reports of several validators and a load step that writes results, tables, figures, the validation
report and the manifest. Subclasses implement extract and transform and say which validators apply.
"""
from src.modules.loaders.figure_loader import FigureLoader
from src.modules.loaders.results_loader import ResultsLoader
from src.modules.loaders.table_loader import TableLoader
from src.utils.base_etl import BaseETL
from src.utils.base_validator import ValidationReport
from src.utils.paths import OutputPaths
from src.utils.run_manifest import RunManifest


class SectionETL(BaseETL):
    CHAPTER = None          # output subfolder, for example "chapter_3"
    SECTION = None          # prefix of the validation report and of the manifest, for example "section_3_1"

    def __init__(self, profile="quick", output_root=None):
        super().__init__()
        self.profile = profile
        self.paths = OutputPaths.for_profile(profile, self.CHAPTER, output_root)
        self.manifest = None
        self.report = None
        self.written = []

    # ------------------------------------------------------------------ helpers for subclasses
    def _start_manifest(self, configuration, configuration_file):
        self.manifest = RunManifest(type(self).__name__, self.profile, configuration, configuration_file)

    def _require_extracted(self):
        if self.manifest is None:
            raise RuntimeError(f"{type(self).__name__}: call extract() before the other steps")

    def _reports(self, data):
        """ValidationReports of this section. Subclasses override."""
        return []

    # ------------------------------------------------------------------ steps
    def validate(self, data, strict=False):
        """Run the validators of the section and merge their reports.

        strict: raise an error if any check fails (default: log a warning and return the report).
        """
        self._require_extracted()
        report = ValidationReport(name=self.SECTION)
        for partial in self._reports(data):
            report.extend(partial)
        self.report = report
        self.logger.info(report.summary())
        if strict:
            report.raise_if_failed()
        return report

    def load(self, data):
        """Write everything in `data` (an ETLOutput), the validation report and the run manifest."""
        self._require_extracted()
        if self.report is None:
            self.validate(data)
        results = ResultsLoader(self.paths.results)
        tables, figures = TableLoader(self.paths.tables), FigureLoader(self.paths.figures)
        for name, content in data.json.items():
            results.write(content, name)
        for file_name, text in data.text.items():
            results.write_text(text, file_name)
        for name, text in data.tables.items():
            tables.write(text, name)
        for name, figure in data.figures.items():
            figures.write(figure, name)
        results.write(self.report.as_record(), f"{self.SECTION}_checks")
        written = results.written + tables.written + figures.written
        results.write(self.manifest.as_record(written), f"{self.SECTION}_manifest")
        self.written = written + results.written[-1:]
        return self.written
