"""Section 3.6: simulation study. Tables 3.4, 3.5 and 3.6 and Figures 3.8 and 3.9.

Two Monte Carlo runs: the comparison with the critical value of 1.96 in the designs of the formulas and the
algorithm with the two constraints checked by simulation. Both write a partial file after each scenario, so an
interrupted run resumes where it stopped (same configuration and profile) without changing any number.
"""
from src.hooks.json_hook import JsonHook
from src.modules.etl.chapter_3.base import Chapter3ETL
from src.modules.transformers.chapter_3.comparison_simulation import ComparisonSimulationTransformer
from src.modules.transformers.chapter_3.constrained_sizing import ConstrainedSizingTransformer
from src.modules.transformers.chapter_3.figures import ConstraintsFigure, SimulationFigure
from src.modules.transformers.chapter_3.predicted_power import PredictedPowerTransformer
from src.modules.transformers.chapter_3.summaries import SummariesTransformer
from src.modules.transformers.chapter_3.tables import (ConstrainedFrontierTable, ConstrainedScenariosTable,
                                                       SimulationTable)
from src.modules.validators.chapter_3.simulation_results import SimulationResultsValidator
from src.modules.validators.chapter_3.text_checks import Section36Validator
from src.utils.etl_output import ETLOutput
from src.utils.parallel import ParallelMapper


class SimulationStudyETL(Chapter3ETL):
    SECTION = "section_3_6"
    COMPARISON, CONSTRAINTS = "section_3_6_comparison", "section_3_6_constraints"

    def __init__(self, profile="quick", config_path=None, output_root=None):
        super().__init__(profile=profile, config_path=config_path, output_root=output_root)
        self.json_hook = JsonHook()

    # ------------------------------------------------------------------ partial results
    def _signature(self):
        """What must be equal to reuse a partial result: the whole configuration and the profile."""
        return self.json_hook.normalize(dict(profile=self.profile, configuration=self.parameters.raw))

    def _partial_path(self, name):
        return self.paths.results / f"{name}.partial.json"

    def _read_partial(self, name, from_scratch):
        """Partial result of an interrupted run, if it was made with the same configuration; else None."""
        path = self._partial_path(name)
        if from_scratch or not path.exists():
            return None
        partial = self.json_hook.read(path)
        if partial.get("signature") != self._signature():
            self.logger.warning("partial result in %s was made with another configuration and is ignored", path)
            return None
        self.manifest.note(f"resumed from {path.name}")
        return partial

    def _drop_partial(self, name):
        path = self._partial_path(name)
        if path.exists():
            path.unlink()

    # ------------------------------------------------------------------ the two simulations
    def _run_comparison(self, mapper, from_scratch):
        parameters, reps = self.parameters, self.parameters.replicas
        self.manifest.record_seeds(comparison=parameters.simulation.seed)
        self.manifest.record_replicas(comparison_without_graph=reps.simulation,
                                      comparison_estimated_hyperparameters=reps.simulation_mle,
                                      comparison_with_graph=reps.simulation_graph)
        partial = self._read_partial(self.COMPARISON, from_scratch)
        done = dict(partial["scenarios"]) if partial else {}
        signature, path = self._signature(), self._partial_path(self.COMPARISON)

        def write_partial(name, summary):
            done[name] = summary
            self.json_hook.write(path, dict(signature=signature, scenarios=done))

        result = ComparisonSimulationTransformer(parameters).process_data(
            self.planning(), mapper, done=dict(done), on_scenario_done=write_partial)
        return result

    def _run_constraints(self, mapper, from_scratch, only_mle):
        parameters, reps = self.parameters, self.parameters.replicas
        self.manifest.record_seeds(constraints=parameters.constraints.seed,
                                   constraints_estimated_hyperparameters=parameters.constraints.mle_seed)
        self.manifest.record_replicas(constraints_per_sample=reps.constraints,
                                      constraints_mle_calibration=reps.constraints_mle_calibration,
                                      constraints_mle_check=reps.constraints_mle)
        if only_mle:
            previous = self.json_hook.read(self.paths.results / f"{self.CONSTRAINTS}.json")
            self.manifest.note("only_mle: results without estimated hyperparameters kept from the previous run")
        else:
            partial = self._read_partial(self.CONSTRAINTS, from_scratch)
            previous = partial["result"] if partial else None
        signature, path = self._signature(), self._partial_path(self.CONSTRAINTS)

        def write_partial(result):
            self.json_hook.write(path, dict(signature=signature, result=result))

        return ConstrainedSizingTransformer(parameters).process_data(
            mapper, previous=previous, only_mle=only_mle, on_task_done=write_partial)

    # ------------------------------------------------------------------ steps
    def transform(self, n_processes=1, from_scratch=False, only_mle=False):
        """Run the two simulations and build the tables and figures of the section.

        n_processes: worker processes; the results do not depend on it.
        from_scratch: ignore partial results of an interrupted run.
        only_mle: redo only the constraint scenarios with estimated hyperparameters (needs a previous full run).
        """
        self._require_extracted()
        parameters = self.parameters
        with ParallelMapper(n_processes) as mapper:
            comparison = self._run_comparison(mapper, from_scratch)
            constraints = self._run_constraints(mapper, from_scratch, only_mle)
        predicted = PredictedPowerTransformer().process_data(comparison, parameters)
        summaries = SummariesTransformer(parameters).process_data(comparison, constraints, predicted)
        if parameters.profile != "full":
            self.manifest.note("quick profile: the simulated numbers are not comparable with the text")
        return ETLOutput(
            json={self.COMPARISON: comparison, self.CONSTRAINTS: constraints,
                  "section_3_6_predicted_power": predicted, "section_3_6_summaries": summaries},
            text={f"{self.COMPARISON}.csv": ComparisonSimulationTransformer.csv_lines(comparison["scenarios"])},
            tables={"tab_3_4_constrained_frontier": ConstrainedFrontierTable().process_data(constraints),
                    "tab_3_5_constrained_scenarios": ConstrainedScenariosTable().process_data(constraints, parameters),
                    "tab_3_6_simulation": SimulationTable().process_data(comparison, parameters)},
            figures={"fig_3_8_constraints": ConstraintsFigure().process_data(constraints, parameters),
                     "fig_3_9_simulation": SimulationFigure().process_data(comparison, parameters)})

    def _reports(self, data):
        results = dict(comparison=data.json[self.COMPARISON], constraints=data.json[self.CONSTRAINTS])
        return [Section36Validator().validate(self.check_context()),
                SimulationResultsValidator(self.parameters).validate(results)]

    def load(self, data):
        """Write the outputs and remove the partial files of the two simulations."""
        written = super().load(data)
        self._drop_partial(self.COMPARISON)
        self._drop_partial(self.CONSTRAINTS)
        return written
