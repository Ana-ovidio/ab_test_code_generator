"""Section 2.5: simulation study. Tables 2.6, 2.7 and 2.8, Figures 2.4 to 2.9 and the numbers of the text.

The tables, figures and checked numbers are built from the four CSV files of the study, read from one of two
sources: "saved", the files of the original run in src/data/chapter_2 (the numbers printed in the text), or
"simulation", the files written by this pipeline. The maximum likelihood estimates change with the compiler of
the filter core, so the redone simulation does not reproduce the saved files bit by bit; when the simulation is
redone, it is compared with the saved files by the acceptance rule of the [comparison] section.

The simulation writes a partial file every few tasks, so an interrupted run resumes where it stopped (same
configuration and profile) without changing any number.
"""
from src.hooks.csv_hook import CsvHook
from src.hooks.json_hook import JsonHook
from src.hooks.text_hook import TextHook
from src.modules.calculators.compiled_kalman_filter import KalmanCoreBuilder
from src.modules.etl.chapter_2.base import Chapter2ETL
from src.modules.extractors.chapter_2.study_results import StudyResultsExtractor
from src.modules.transformers.chapter_2.saved_results_comparison import SavedResultsComparisonTransformer
from src.modules.transformers.chapter_2.simulation_figures import SimulationFigures
from src.modules.transformers.chapter_2.simulation_study import SimulationStudyTransformer
from src.modules.transformers.chapter_2.simulation_tables import (ConstantEffectTable, LastDayEffectTable,
                                                                  LongRunEffectTable, SimulationSummaryText)
from src.modules.validators.chapter_2.saved_results_comparison import SavedResultsComparisonValidator
from src.modules.validators.chapter_2.simulation_text_numbers import SimulationTextNumbersValidator
from src.utils.etl_output import ETLOutput
from src.utils.parallel import ParallelMapper
from src.utils.paths import PROJECT_ROOT


class SimulationStudyETL(Chapter2ETL):
    SECTION = "section_2_5"
    STUDY = "section_2_5_study"
    COMPARISON = "section_2_5_comparison_with_saved_results"

    def __init__(self, profile="quick", config_path=None, output_root=None, source=None):
        """source: "saved" or "simulation"; None uses results_source of the profile in the configuration."""
        super().__init__(profile=profile, config_path=config_path, output_root=output_root)
        self.source = source
        self.results = None
        self.comparison = None
        self.text_numbers = None
        self.json_hook, self.csv_hook, self.text_hook = JsonHook(), CsvHook(), TextHook()

    def extract(self):
        """Read the planning values and settle the source of the results."""
        super().extract()
        self.source = self.source or self.parameters.replicas.results_source
        StudyResultsExtractor.paths(self.parameters, self.source, self.paths.results)     # validates the source
        return self.parameters

    # ------------------------------------------------------------------ partial results
    def _signature(self):
        """What must be equal to reuse a partial result: the whole configuration and the profile."""
        return self.json_hook.normalize(dict(profile=self.profile, configuration=self.parameters.raw))

    def _partial_path(self):
        return self.paths.results / f"{self.STUDY}.partial.json"

    def _read_partial(self, from_scratch):
        path = self._partial_path()
        if from_scratch or not path.exists():
            return {}
        partial = self.json_hook.read(path)
        if partial.get("signature") != self._signature():
            self.logger.warning("partial result in %s was made with another configuration and is ignored", path)
            return {}
        self.manifest.note(f"resumed from {path.name}: {len(partial['results'])} tasks reused")
        return dict(partial["results"])

    # ------------------------------------------------------------------ the simulation
    def _record_filter_core(self):
        settings = self.parameters.filter
        self.manifest.note(f"filter core: {settings.core}")
        if settings.core == "c":
            core = KalmanCoreBuilder.identify(settings)
            self.manifest.note(f"compiler of the C filter: {core.compiler_version}")
            self.manifest.note(f"compile command: {core.command}")
            self.manifest.note(f"library loaded: {core.file}, sha256 {core.sha256}")

    def _simulate(self, n_processes, from_scratch):
        """Run the study and return {file name: CSV text} of its four blocks."""
        parameters, replicas, study = self.parameters, self.parameters.replicas, self.parameters.study
        self.manifest.record_seeds(replica_r=f"{study.base_seed} + r",
                                   drawn_points_in_replica_r=f"{study.drawn_points_seed} + r",
                                   drawn_points_on_day_d=f"{study.drawn_points_seed_daily} + d")
        self.manifest.record_replicas(dynamic_versions=replicas.dynamic_replicas,
                                      constant_effect=replicas.constant_replicas,
                                      state_space_under_novelty=replicas.state_space_novelty_replicas,
                                      check_per_scenario=replicas.check_replicas,
                                      sensitivity=replicas.sensitivity_replicas)
        self._record_filter_core()
        transformer = SimulationStudyTransformer(parameters)
        signature, path, n_tasks = self._signature(), self._partial_path(), len(transformer.tasks())

        def write_partial(results):
            self.json_hook.write(path, dict(signature=signature, results=results))
            self.logger.info("simulation: %d of %d tasks done", len(results), n_tasks)

        with ParallelMapper(n_processes) as mapper:
            results = transformer.process_data(mapper, done=self._read_partial(from_scratch),
                                               on_chunk_done=write_partial)
        return {StudyResultsExtractor.SIMULATION_FILES[block]:
                self.csv_hook.text(transformer.block_rows(results, block), transformer.COLUMNS[block])
                for block in transformer.BLOCKS}

    def _saved_tables(self):
        folder = StudyResultsExtractor.saved_folder(self.parameters)
        return {block: self.csv_hook.read(folder / name) for block, name in StudyResultsExtractor.SAVED_FILES.items()}

    # ------------------------------------------------------------------ steps
    def transform(self, n_processes=1, simulate=None, from_scratch=False):
        """Redo the simulation if asked and build the tables and figures of the section from the chosen source.

        n_processes: worker processes of the simulation; the results do not depend on it.
        simulate: redo the simulation; None redoes it only when the source is "simulation" and its files are
            not in the results folder yet. With the source "saved", a redone simulation is written and compared
            with the saved results, and the tables and figures still come from the saved results.
        from_scratch: ignore the partial result of an interrupted simulation.
        """
        self._require_extracted()
        parameters, extractor = self.parameters, StudyResultsExtractor()
        simulation_paths = extractor.paths(parameters, "simulation", self.paths.results)
        if simulate is None:
            simulate = self.source == "simulation" and not all(path.exists() for path in simulation_paths.values())
        output = ETLOutput()
        if simulate:
            output.text.update(self._simulate(n_processes, from_scratch))
            for file_name, text in output.text.items():       # written now: the report below reads them, and a
                self.text_hook.write(self.paths.results / file_name, text)   # failure later does not lose the run
            simulated = {block: self.csv_hook.read(path) for block, path in simulation_paths.items()}
            self.comparison = SavedResultsComparisonTransformer().process_data(simulated, self._saved_tables(),
                                                                               parameters)
            output.json[self.COMPARISON] = self.comparison
        self.results = results = extractor.extract(parameters, self.source, self.paths.results)
        shown = ", ".join(str(path.relative_to(PROJECT_ROOT)) if path.is_relative_to(PROJECT_ROOT) else path.name
                          for path in results.paths.values())
        self.manifest.note(f"source of the results: {results.source} ({shown})")
        if not results.comparable:
            self.manifest.note("quick profile: the numbers are not those of the dissertation and are not compared "
                               "with the text")
        replicas, daily = results.tables["replicas"], results.tables["daily"]
        output.text["section_2_5_simulation_summary.txt"] = SimulationSummaryText().process_data(
            replicas, results.tables["sensitivity"], parameters)
        output.tables.update({"tab_2_6_constant_effect": ConstantEffectTable().process_data(replicas, parameters),
                              "tab_2_7_last_day_effect": LastDayEffectTable().process_data(replicas, parameters),
                              "tab_2_8_long_run_effect": LongRunEffectTable().process_data(replicas, parameters)})
        output.figures.update(SimulationFigures().process_data(daily, parameters))
        return output

    def _reports(self, data):
        self.text_numbers = SimulationTextNumbersValidator().validate(self.results, self.parameters)
        reports = [self.text_numbers]
        if self.comparison is not None:
            reports.append(SavedResultsComparisonValidator().validate(self.comparison))
        return reports

    def load(self, data):
        """Write the outputs, the table of the numbers of the text and remove the partial file of the simulation."""
        if self.report is None:
            self.validate(data)
        heading = f"`{self.results.source}`, profile `{self.profile}`"
        data.text["section_2_5_text_numbers.md"] = SimulationTextNumbersValidator.as_markdown(self.text_numbers, heading)
        written = super().load(data)
        if self._partial_path().exists():
            self._partial_path().unlink()
        return written
