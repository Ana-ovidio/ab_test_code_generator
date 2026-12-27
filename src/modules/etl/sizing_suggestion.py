"""Tool: suggestion of n* and T* for a minimum detectable effect (not a section of the dissertation)."""
from src.modules.etl.chapter_3.base import Chapter3ETL
from src.modules.transformers.sizing_suggestion import SizingSuggestionTransformer
from src.utils.base_validator import CheckResult, ValidationReport
from src.utils.etl_output import ETLOutput


class SizingSuggestionETL(Chapter3ETL):
    CHAPTER = "tools"
    SECTION = "sizing_suggestion"

    def __init__(self, profile="quick", config_path=None, output_root=None):
        super().__init__(profile=profile, config_path=config_path, output_root=output_root)
        self.optimum = None

    def transform(self, **options):
        """options: delta, effect ("constant" or "varying"), regions, target, kappa_min, rho_max, max_weeks, n_min.

        Everything not given comes from the planning parameters of the configuration.
        """
        self._require_extracted()
        transformer = SizingSuggestionTransformer()
        rows, self.optimum = transformer.from_parameters(self.parameters, **options)
        text = transformer.as_text(rows, self.optimum)
        self.manifest.note(f"options: {options}")
        return ETLOutput(json={"sizing_suggestion": dict(options=options, rows=[row.as_record() for row in rows])},
                         text={"sizing_suggestion.txt": text + "\n"})

    def _reports(self, data):
        found = self.optimum is not None
        return [ValidationReport(name=self.SECTION, checks=[CheckResult(
            id="feasible_design", description="at least one duration of the grid reaches the power",
            reference="problem (3.15)", computed=found, expected=True, passed=found, criterion="equality")])]
