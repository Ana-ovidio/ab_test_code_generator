"""Rows of the tables and figures of Section 3.6: which result feeds each printed line.

The labels are in Portuguese because they are printed in the dissertation.
"""
from dataclasses import dataclass

from src.utils.logger import get_logger

_logger = get_logger(__name__)

# Figure 3.9: label, (scenario without effect, key), (scenario with effect, key), key of the prediction
FIGURE_ROWS = [
    ("Constante: diferença de médias", ("constant_H0", "diff_means"), ("constant_H1", "diff_means"),
     "constant_diff_means"),
    ("Constante: espaço de estados", ("constant_H0", "ss_constant"), ("constant_H1", "ss_constant"), "constant_ss"),
    ("Variável: efeito suposto constante", ("varying_fluct_H0", "ss_constant"), ("varying_fluct_H1", "ss_constant"),
     None),
    ("Variável: hiperparâmetros conhecidos", ("varying_fluct_H0", "ss_varying"), ("varying_fluct_H1", "ss_varying"),
     "varying_ss"),
    ("Variável: hiperparâmetros estimados", ("varying_fluct_H0_mle", "ss_varying_mle"),
     ("varying_fluct_H1_mle", "ss_varying_mle"), "varying_ss"),
    ("Novidade: efeito suposto constante", ("varying_novelty_H0", "ss_constant"),
     ("varying_novelty_H1", "ss_constant"), None),
    ("Novidade: hiperparâmetros conhecidos", ("varying_novelty_H0", "ss_varying"),
     ("varying_novelty_H1", "ss_varying"), "varying_ss"),
    ("Novidade: hiperparâmetros estimados", ("varying_novelty_H0_mle", "ss_varying_mle"),
     ("varying_novelty_H1_mle", "ss_varying_mle"), "varying_ss"),
    ("Grafo conhecido", ("graph_H0", "global_m10"), ("graph_H1", "global_m10"), "graph_m10"),
    ("Grafo candidato mais fino", ("graph_H0", "global_m5"), ("graph_H1", "global_m5"), "graph_m5"),
    ("Grafo candidato mais grosso", ("graph_H0", "global_m20"), ("graph_H1", "global_m20"), "graph_m20"),
]


@dataclass(frozen=True)
class TableRow:
    """Row of Table 3.6: design in which the rate was measured, where the rates are and the prediction."""

    scenario: str
    analysis: str
    design: str              # "constant", "varying" or "graph": which n of the plan
    duration: str            # "T", "T_graph" or "T_robust": which duration of the plan
    without_effect: tuple | None
    with_effect: tuple
    prediction: str | None
    estimated_hyperparameters: bool = False


TABLE_ROWS = [
    TableRow("Efeito constante", "diferença de médias", "constant", "T", ("constant_H0", "diff_means"),
             ("constant_H1", "diff_means"), "constant_diff_means"),
    TableRow("", "espaço de estados", "constant", "T", ("constant_H0", "ss_constant"),
             ("constant_H1", "ss_constant"), "constant_ss"),
    TableRow("Efeito variável", "efeito suposto constante", "varying", "T", ("varying_fluct_H0", "ss_constant"),
             ("varying_fluct_H1", "ss_constant"), None),
    TableRow("", "hiperparâmetros conhecidos", "varying", "T", ("varying_fluct_H0", "ss_varying"),
             ("varying_fluct_H1", "ss_varying"), "varying_ss"),
    TableRow("", "hiperparâmetros estimados", "varying", "T", ("varying_fluct_H0_mle", "ss_varying_mle"),
             ("varying_fluct_H1_mle", "ss_varying_mle"), "varying_ss", estimated_hyperparameters=True),
    TableRow("Efeito variável com novidade", "efeito suposto constante", "varying", "T",
             ("varying_novelty_H0", "ss_constant"), ("varying_novelty_H1", "ss_constant"), None),
    TableRow("", "hiperparâmetros conhecidos", "varying", "T", ("varying_novelty_H0", "ss_varying"),
             ("varying_novelty_H1", "ss_varying"), "varying_ss"),
    TableRow("", "hiperparâmetros estimados", "varying", "T", ("varying_novelty_H0_mle", "ss_varying_mle"),
             ("varying_novelty_H1_mle", "ss_varying_mle"), "varying_ss", estimated_hyperparameters=True),
    TableRow("Efeito variável, amostra do efeito constante", "hiperparâmetros conhecidos", "constant", "T", None,
             ("varying_fluct_H1_n_constant", "ss_varying"), "varying_n_constant"),
    TableRow("Grafo, metade do efeito pelos vizinhos", "grafo verdadeiro", "graph", "T_graph",
             ("graph_H0", "global_m10"), ("graph_H1", "global_m10"), "graph_m10"),
    TableRow("", "candidato mais fino", "graph", "T_graph", ("graph_H0", "global_m5"), ("graph_H1", "global_m5"),
             "graph_m5"),
    TableRow("", "candidato mais grosso", "graph", "T_graph", ("graph_H0", "global_m20"), ("graph_H1", "global_m20"),
             "graph_m20"),
    TableRow("Grafo, todo o efeito pelos vizinhos", "grafo verdadeiro", "graph", "T_graph", None,
             ("graph_H1_spillover", "global_m10"), "spillover_m10"),
    TableRow("", "candidato mais fino", "graph", "T_graph", None, ("graph_H1_spillover", "global_m5"),
             "spillover_m5"),
    TableRow("", "candidato mais grosso", "graph", "T_graph", None, ("graph_H1_spillover", "global_m20"),
             "spillover_m20"),
    TableRow("", "candidato mais fino, pior caso", "graph", "T_robust", None,
             ("graph_H1_spillover_robust", "global_m5"), "spillover_m5_robust"),
]


class FrontierRows:
    """Frontiers of the formulas with the cost J = n T + c_d T (c_u = 1) at each feasible duration."""

    @staticmethod
    def with_cost(planning, period_cost):
        """Copies of the two frontiers with the key "cost_per_day"; the planning read is not changed."""
        output = []
        for key in ("frontier_constant", "frontier_varying"):
            rows = [dict(row) for row in planning["plan"][key]]
            for row in rows:
                if row["feasible"]:
                    row["cost_per_day"] = row["total"] + period_cost * row["T"]
            output.append(rows)
        return output[0], output[1]

    @staticmethod
    def cost_and_duration(row):
        """Sort key of the optimum of the formulas: smallest cost and, in a tie, shortest duration."""
        return (row["cost_per_day"], row["T"])

    @staticmethod
    def final_cost_and_duration(record):
        """Sort key of the accepted designs: smallest cost and, in a tie, shortest duration."""
        return (record["cost"], record["T_final"])


class ConstraintRows:
    """Rows of Table 3.5 and Figure 3.8: label and where the result is in the constraints results."""

    def __init__(self, parameters):
        self.parameters = parameters

    def rows(self):
        """Each item is (label, ("frontier", name, duration)) or (label, ("scenarios", name))."""
        duration = self.parameters.optimization.example_duration
        rows = [("Efeito constante", ("frontier", "constant", duration)),
                ("Efeito variável", ("frontier", "varying", duration)),
                ("Efeito variável com novidade", ("scenarios", "novelty"))]
        rows += [(f"Hiperparâmetros estimados, $T={mle_duration}$", ("scenarios", f"mle_T{mle_duration}"))
                 for mle_duration in self.parameters.constraints.mle_durations]
        rows += [("Grafo conhecido", ("scenarios", "known_graph")),
                 ("Grafo candidato mais fino, pior caso", ("scenarios", "fine_graph_worst_case")),
                 ("Grafo candidato mais grosso", ("scenarios", "coarse_graph"))]
        return rows

    @staticmethod
    def lookup(constraints, key):
        """Record of the scenario in the constraints results; None if it is not there."""
        if key[0] == "frontier":
            return next((d for d in constraints["frontier"].get(key[1], []) if d["T"] == key[2]), None)
        return constraints["scenarios"].get(key[1])

    def present(self, constraints):
        """Pairs (label, record) of the rows that are in the constraints results.

        A missing scenario is skipped, with a warning: Table 3.5 and Figure 3.8 do not lose rows silently.
        """
        present = []
        for label, key in self.rows():
            data = self.lookup(constraints, key)
            if data is None:
                _logger.warning("expected scenario missing from the constraints results: %s %s; row '%s' of "
                                "Table 3.5 and Figure 3.8 will not be produced", key[0], key[1:], label)
                continue
            present.append((label, data))
        return present
