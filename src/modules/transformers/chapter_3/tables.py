"""Tables 3.2 to 3.6 of Chapter 3, in LaTeX (only the tabular environment).

Headers and labels are in Portuguese because they are printed in the dissertation.
"""
import numpy as np

from src.modules.calculators.sample_sizer import PlannedModel, SampleSizer
from src.modules.transformers.chapter_3.predicted_power import PredictedPowerTransformer
from src.modules.transformers.chapter_3.report_rows import TABLE_ROWS, ConstraintRows, FrontierRows
from src.utils.base_transformer import BaseTransformer
from src.utils.formatting import NumberFormat


class LatexTableTransformer(BaseTransformer):
    """Base of the tables: number formats of the text and assembly of the tabular environment."""

    thousands = staticmethod(NumberFormat.thousands)
    decimal = staticmethod(NumberFormat.decimal_comma)

    @staticmethod
    def _join(lines):
        return "\n".join(lines) + "\n"


class FrontierTable(LatexTableTransformer):
    """Table 3.2: smallest n per duration, total n T and cost J, with an asterisk on the smallest cost of each case."""

    def process_data(self, planning, parameters):
        constant, varying = FrontierRows.with_cost(planning, parameters.optimization.period_cost)
        best_constant = min((row for row in constant if row["feasible"]), key=FrontierRows.cost_and_duration)
        best_varying = min((row for row in varying if row["feasible"]), key=FrontierRows.cost_and_duration)

        def cells(row, best):
            if not row["feasible"]:
                return r"\multicolumn{3}{c}{inviável}"
            return (f"{self.thousands(row['n'])} & {self.thousands(row['total'])} & "
                    f"{self.thousands(row['cost_per_day'])}{'*' if row is best else ''}")

        lines = [r"\begin{tabular}{@{}r rrr rrr@{}}", r"\toprule",
                 r" & \multicolumn{3}{c}{Efeito constante} & \multicolumn{3}{c}{Efeito variável} \\",
                 r"\cmidrule(lr){2-4}\cmidrule(l){5-7}",
                 r"$T$ & $n^{*}(T)$ & $n^{*}T$ & $J$ & $n^{*}(T)$ & $n^{*}T$ & $J$ \\", r"\midrule"]
        for row_constant, row_varying in zip(constant, varying):
            lines.append(f"{row_constant['T']} & {cells(row_constant, best_constant)} & "
                         f"{cells(row_varying, best_varying)} \\\\")
        lines += [r"\bottomrule", r"\end{tabular}"]
        return self._join(lines)


class SimulationTable(LatexTableTransformer):
    """Table 3.6: simulated type I error and power with 1.96, with Monte Carlo standard error, and planned power."""

    def process_data(self, simulation, parameters):
        scenarios, plan = simulation["scenarios"], simulation["plan"]
        predicted = PredictedPowerTransformer().process_data(simulation, parameters)
        units = {"constant": plan["n_constant"], "varying": plan["n_varying"],
                 "graph": simulation["parameters"]["regions"] * simulation["parameters"]["region_size"]}

        def rate(scenario, key):
            value = scenarios[scenario][key]
            return f"{self.decimal(value['rate'])} ({self.decimal(value['se'])})"

        lines = [r"\begin{tabularx}{\textwidth}{@{}>{\raggedright\arraybackslash}p{36mm}"
                 r">{\raggedright\arraybackslash}Xrrccc@{}}", r"\toprule",
                 r"Cenário & Análise & $n$ & $T$ & Erro tipo I & Poder & Planejado \\", r"\midrule"]
        for row in TABLE_ROWS:
            if row.scenario and len(lines) > 4:
                lines.append(r"\addlinespace")
            lines.append(
                f"{row.scenario} & {row.analysis} & {self.thousands(units[row.design])} & "
                f"{plan[row.duration]} & {rate(*row.without_effect) if row.without_effect else '--'} & "
                f"{rate(*row.with_effect)} & "
                f"{self.decimal(predicted[row.prediction]) if row.prediction else '--'} \\\\")
        lines += [r"\bottomrule", r"\end{tabularx}"]
        return self._join(lines)


class ConstrainedFrontierTable(LatexTableTransformer):
    """Table 3.4: designs accepted by the simulated constraints, per duration (n(0), c, n and J)."""

    def _best_accepted(self, frontier, name):
        accepted = [record for record in frontier if record.get("accepted")]
        if not accepted:
            # can happen in the quick profile, with few replicas: the table comes out without an asterisk
            self.logger.warning("frontier %s: no accepted design; the table has no smallest-cost mark", name)
            return None
        return min(accepted, key=FrontierRows.final_cost_and_duration)

    def process_data(self, constraints):
        constant, varying = constraints["frontier"]["constant"], constraints["frontier"]["varying"]
        best_constant = self._best_accepted(constant, "constant")
        best_varying = self._best_accepted(varying, "varying")

        def cells(record, best):
            if not record.get("accepted"):
                return r"\multicolumn{4}{c}{inviável}"
            return (f"{self.thousands(record['initial'][0])} & {self.decimal(record['c'], 2)} & "
                    f"{self.thousands(record['n'])} & {self.thousands(record['cost'])}"
                    f"{'*' if record is best else ''}")

        lines = [r"\begin{tabular}{@{}r rrrr rrrr@{}}", r"\toprule",
                 r" & \multicolumn{4}{c}{Efeito constante} & \multicolumn{4}{c}{Efeito variável} \\",
                 r"\cmidrule(lr){2-5}\cmidrule(l){6-9}",
                 r"$T$ & $n^{(0)}$ & $c$ & $n$ & $J$ & $n^{(0)}$ & $c$ & $n$ & $J$ \\", r"\midrule"]
        for record_constant, record_varying in zip(constant, varying):
            lines.append(f"{record_constant['T']} & {cells(record_constant, best_constant)} & "
                         f"{cells(record_varying, best_varying)} \\\\")
        lines += [r"\bottomrule", r"\end{tabular}"]
        return self._join(lines)


class ConstrainedScenariosTable(LatexTableTransformer):
    """Table 3.5: type I error with 1.96 in the design of the formulas and accepted design, with the limits of (3.17)."""

    def process_data(self, constraints, parameters):
        def rate_and_error(pair):
            return f"{self.decimal(pair[0])} ({self.decimal(pair[1])})"

        lines = [r"\begin{tabularx}{\textwidth}{@{}>{\raggedright\arraybackslash}Xcccccc@{}}", r"\toprule",
                 r" & \multicolumn{2}{c}{Fórmulas, valor crítico 1,96} & \multicolumn{4}{c}{Desenho aceito} \\",
                 r"\cmidrule(lr){2-3}\cmidrule(l){4-7}",
                 r"Cenário & $(n,T)$ & Erro tipo I & $c$ & $(n,T)$ & Erro tipo I & Poder \\", r"\midrule"]
        for label, data in ConstraintRows(parameters).present(constraints):
            if data.get("initial"):
                initial = f"({self.thousands(data['initial'][0])}; {data['initial'][1]})"
            else:
                initial = "--"
            initial_error = rate_and_error(data["initial_error"]) if "initial_error" in data else "--"
            if data.get("accepted"):
                final = (f"{self.decimal(data['c'], 2)} & ({self.thousands(data['n'])}; "
                         f"{data['T_final']}) & {self.decimal(data['error'])} "
                         f"[{self.decimal(data['error_upper'])}] & "
                         f"{self.decimal(data['power'])} [{self.decimal(data['power_lower'])}]")
            else:
                critical = self.decimal(data["c"], 2) if data.get("c") else "--"
                final = f"{critical} & " + r"\multicolumn{3}{c}{nenhum desenho aceito}"
            lines.append(f"{label} & {initial} & {initial_error} & {final} \\\\")
        lines += [r"\bottomrule", r"\end{tabularx}"]
        return self._join(lines)


class GraphStandardErrorsTable(LatexTableTransformer):
    """Table 3.3: planned standard errors of the direct, spillover and global effects, by region size."""

    TARGETS = ("direct", "spillover", "global")

    def rows(self, parameters):
        """Square root of the variance of equation (3.19), with r regions, T periods, sigma_eps and pi of the
        example. The effective number of neighbors is m - 1 (regions of m units with equal weights)."""
        regions, n_periods = parameters.graph.regions, parameters.graph_table.n_periods
        rows = []
        for size in parameters.graph_table.region_sizes:
            n = regions * size
            errors = {}
            for target in self.TARGETS:
                sizer = SampleSizer(PlannedModel.from_parameters(parameters, "constant", target=target,
                                                                 regions=regions))
                errors[target] = float(np.sqrt(sizer.planned_variance(n, n_periods)))
            rows.append(dict(units_per_region=size, n=n, effective_neighbors=size - 1, **errors))
        return rows

    def process_data(self, parameters):
        lines = [r"\begin{tabular}{@{}rrrccc@{}}", r"\toprule",
                 r"Unidades por região & $n$ & $\bar{N}^{\mathrm{ef}}$ & Efeito direto & Efeito de vizinhança & "
                 r"Efeito global \\", r"\midrule"]
        for row in self.rows(parameters):
            lines.append(f"{row['units_per_region']} & {self.thousands(row['n'])} & "
                         f"{row['effective_neighbors']} & {self.decimal(row['direct'])} & "
                         f"{self.decimal(row['spillover'])} & {self.decimal(row['global'])} \\\\")
        lines += [r"\bottomrule", r"\end{tabular}"]
        return self._join(lines)
