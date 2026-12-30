"""Comparison of the redone simulation with the saved results of the original run (src/data/chapter_2).

Acceptance rule: the columns of the estimators without numerical optimization must match the saved ones, row
by row, within the tolerance; the columns that depend on maximum likelihood (M3 and the state space model with
constant tau) do not reproduce bit by bit outside the original machine and are checked by the measures of the
tables: RMSE equal in the third decimal place and coverage within 1.5 percentage points.
"""
import math

import numpy as np

from src.modules.extractors.chapter_2.study_parameters import CONSTANT_EFFECT_SCENARIOS, SCENARIO_NAMES
from src.modules.transformers.chapter_2.simulation_tables import PerformanceMeasures
from src.utils.base_transformer import BaseTransformer

# Columns that depend neither on the filter nor on the optimizer (generator, simple linear, deterministic, M1,
# M2, M2c).
REPLICA_COLUMNS_WITHOUT_OPTIMIZATION = (
    "tau30", "taumed", "tau_simples", "var_simples", "tau_det", "var_det", "tau_M1", "var_M1", "tau_M2", "var_M2",
    "bar_M2", "varbar_M2", "tau_M2c", "var_M2c", "bar_M2c", "varbar_M2c")
WITHOUT_OPTIMIZATION = {
    "daily": ("tau_t", "tau_M1", "var_M1", "tau_M2", "var_M2", "tau_M2c", "var_M2c", "tau_simples", "var_simples",
              "tau_det", "var_det", "phi_M2"),
    "replicas": REPLICA_COLUMNS_WITHOUT_OPTIMIZATION, "sensitivity": REPLICA_COLUMNS_WITHOUT_OPTIMIZATION,
    "check": ()}
ROW_KEY = {"daily": "dia", "replicas": "rep", "sensitivity": "rep", "check": "rep"}


class SavedResultsComparisonTransformer(BaseTransformer):
    @staticmethod
    def _row_index(table, key):
        return {(scenario, int(value)): position
                for position, (scenario, value) in enumerate(zip(table["cenario"].tolist(), table[key].tolist()))}

    @classmethod
    def compare_block(cls, simulated, saved, block, tolerance):
        """Largest absolute difference per column between the common rows (same scenario and same replica or day).

        Returns the number of common rows, the largest difference of each column (only in the cells present in
        both files), the number of cells present in only one of them and the columns without optimization that
        exceed the tolerance.
        """
        key = ROW_KEY[block]
        simulated_rows, saved_rows = cls._row_index(simulated, key), cls._row_index(saved, key)
        common = sorted(set(simulated_rows) & set(saved_rows))
        positions_a = np.array([simulated_rows[row] for row in common], dtype=int)
        positions_b = np.array([saved_rows[row] for row in common], dtype=int)
        differences, in_only_one = {}, 0
        for column in simulated:
            if column in ("cenario", key) or column not in saved:
                continue
            a, b = simulated[column][positions_a], saved[column][positions_b]
            in_both = ~np.isnan(a) & ~np.isnan(b)
            in_only_one += int((np.isnan(a) != np.isnan(b)).sum())
            differences[column] = float(np.abs(a[in_both] - b[in_both]).max()) if in_both.any() else None
        outside = [column for column in WITHOUT_OPTIMIZATION[block]
                   if differences.get(column) is not None and differences[column] > tolerance]
        return dict(common_rows=len(common), simulated_rows=len(simulated_rows), saved_rows=len(saved_rows),
                    cells_in_only_one_file=in_only_one, largest_difference_by_column=differences,
                    columns_without_optimization_outside_tolerance=outside)

    @staticmethod
    def compare_measures(simulated, saved, parameters):
        """Measures of the tables in the columns with optimization, redone simulation against saved results.

        RMSE and coverage of tau_30 and coverage of tau_bar of M3 (dynamic versions) and RMSE and coverage of
        the state space model with constant tau (scenarios of constant effect). Only meaningful with the full
        replicas. Each comparison carries `matches`.
        """
        measures, cmp, rep = parameters.measures, parameters.comparison, parameters.replicas
        comparisons = []

        def add(scenario, model, measure, simulated_value, saved_value):
            if measure == "rmse":
                matches = (PerformanceMeasures.with_comma(simulated_value, cmp.rmse_places)
                           == PerformanceMeasures.with_comma(saved_value, cmp.rmse_places))
            else:
                matches = abs(simulated_value - saved_value) <= cmp.coverage_tolerance
            if math.isnan(simulated_value) or math.isnan(saved_value):
                matches = None
            comparisons.append(dict(scenario=scenario, model=model, measure=measure, simulated=simulated_value,
                                    saved=saved_value, matches=matches))

        for scenario in SCENARIO_NAMES:
            arguments = (scenario, "M3", measures.interval_quantile, rep.dynamic_replicas)
            new, old = (PerformanceMeasures.last_day(table, *arguments) for table in (simulated, saved))
            add(scenario, "M3", "rmse", new.rmse, old.rmse)
            add(scenario, "M3", "coverage", new.coverage, old.coverage)
            new, old = (PerformanceMeasures.long_run(table, scenario, "M3", measures, rep.dynamic_replicas)
                        for table in (simulated, saved))
            add(scenario, "M3", "long_run_coverage", new.coverage, old.coverage)
        for scenario in CONSTANT_EFFECT_SCENARIOS:
            new, old = (PerformanceMeasures.constant_effect(table, scenario, "ee", measures.interval_quantile)
                        for table in (simulated, saved))
            add(scenario, "ee", "rmse", new.rmse, old.rmse)
            add(scenario, "ee", "coverage", new.coverage, old.coverage)
        return comparisons

    @classmethod
    def _without_nan(cls, data):
        """Replace NaN by None, recursively, to write valid JSON."""
        if isinstance(data, dict):
            return {key: cls._without_nan(value) for key, value in data.items()}
        if isinstance(data, (list, tuple)):
            return [cls._without_nan(value) for value in data]
        if isinstance(data, float) and math.isnan(data):
            return None
        return data

    def process_data(self, simulated_tables, saved_tables, parameters):
        """Comparison of the four files. simulated_tables, saved_tables: {block: table read by CsvHook}.

        The measures of the tables are only compared in the full profile (same replicas as the saved results).
        `divergences` lists what is outside the acceptance rule.
        """
        tolerance = parameters.comparison.tolerance_without_optimization
        blocks = {block: self.compare_block(simulated_tables[block], saved_tables[block], block, tolerance)
                  for block in simulated_tables}
        divergences = [f"{block}: column {column} differs by {data['largest_difference_by_column'][column]:.3g}"
                       for block, data in blocks.items()
                       for column in data["columns_without_optimization_outside_tolerance"]]
        measures = None
        if parameters.profile == "full":
            measures = self.compare_measures(simulated_tables["replicas"], saved_tables["replicas"], parameters)
            divergences += [f"{m['scenario']} {m['model']} {m['measure']}: simulated {m['simulated']:.4f}, saved "
                            f"{m['saved']:.4f}" for m in measures if m["matches"] is False]
        if divergences:
            self.logger.warning("comparison with the saved results, outside the acceptance rule: %s", divergences)
        return self._without_nan(dict(profile=parameters.profile, tolerance_without_optimization=tolerance,
                                      blocks=blocks, measures=measures, divergences=divergences))
